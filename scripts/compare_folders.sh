#!/bin/bash
# Compare le dossier sélectionné avec un second dossier choisi librement
# (même sur un autre disque) et affiche un rapport HTML clair des différences,
# regroupé par sous-dossier, avec miniatures pour les images.
# Usage : compare_folders.sh dossier1 [dossier2]
# Si dossier2 est fourni (ex: via le bouton "Actualiser"), le sélecteur
# de dossier n'est pas redemandé.

# Échappe les caractères spéciaux HTML - nécessaire pour tout nom de
# fichier/dossier avant insertion dans le rapport, puisque le rapport
# s'affiche via un vrai moteur de rendu web (QWebEngineView) : un nom
# de fichier contenant par exemple <script> serait sinon interprété
# comme du vrai code, pas juste affiché comme texte.
html_escape() {
    printf '%s' "$1" | sed \
        -e 's/&/\&amp;/g' \
        -e 's/</\&lt;/g' \
        -e 's/>/\&gt;/g' \
        -e 's/"/\&quot;/g' \
        -e "s/'/\\&#39;/g"
}

DIR1="${1%/}"

if [ ! -d "$DIR1" ]; then
    kdialog --error "Sélectionne un dossier."
    exit 1
fi

if [ -n "$2" ]; then
    DIR2="${2%/}"
else
    DIR2=$(kdialog --title "Comparer avec..." --getexistingdirectory "$HOME")
    if [ -z "$DIR2" ]; then
        exit 0
    fi
    DIR2="${DIR2%/}"
fi

if [ ! -d "$DIR1" ] || [ ! -d "$DIR2" ]; then
    kdialog --error "Les deux éléments sélectionnés doivent être des dossiers."
    exit 1
fi

# ============================================================
# Libellés lisibles (nom de dossier, + nom de disque si ambigu)
# ============================================================
get_disk_name() {
    local p="$1"
    local disk
    disk=$(echo "$p" | grep -oP '/run/media/[^/]+/\K[^/]+' || echo "")
    if [ -z "$disk" ]; then
        disk=$(echo "$p" | grep -oP '/media/[^/]+/\K[^/]+' || echo "")
    fi
    if [ -z "$disk" ]; then
        echo "local"
    else
        echo "$disk"
    fi
}

DIR1_LABEL=$(basename "$DIR1")
DIR2_LABEL=$(basename "$DIR2")

DISK1_NAME=$(get_disk_name "$DIR1")
DISK2_NAME=$(get_disk_name "$DIR2")

if [ "$DIR1_LABEL" == "$DIR2_LABEL" ]; then
    if [ "$DISK1_NAME" == "$DISK2_NAME" ]; then
        DISK1_NAME=$(basename "$(dirname "$DIR1")")
        DISK2_NAME=$(basename "$(dirname "$DIR2")")
    fi
    DIR1_LABEL="$DIR1_LABEL ($DISK1_NAME)"
    DIR2_LABEL="$DIR2_LABEL ($DISK2_NAME)"
fi

# ============================================================
# Détection du thème clair/sombre du système
# ============================================================
detect_dark_theme() {
    local result
    result=$(gdbus call --session --dest org.freedesktop.portal.Desktop \
        --object-path /org/freedesktop/portal/desktop \
        --method org.freedesktop.portal.Settings.Read \
        org.freedesktop.appearance color-scheme 2>/dev/null)

    if echo "$result" | grep -q "uint32 1"; then
        echo "dark"
        return
    elif echo "$result" | grep -q "uint32 2"; then
        echo "light"
        return
    fi

    local scheme
    scheme=$(kreadconfig6 --file kdeglobals --group General --key ColorScheme 2>/dev/null)
    if [ -z "$scheme" ]; then
        scheme=$(kreadconfig5 --file kdeglobals --group General --key ColorScheme 2>/dev/null)
    fi
    case "${scheme,,}" in
        *dark*) echo "dark" ;;
        *) echo "light" ;;
    esac
}

THEME=$(detect_dark_theme)
BODY_CLASS=""
[ "$THEME" == "dark" ] && BODY_CLASS=" class=\"theme-dark\""

WORKDIR="/tmp/compare-folders-$$"
mkdir -p "$WORKDIR/thumbs"
REPORT="$WORKDIR/rapport.html"

QDBUS_CMD=""
for candidate in qdbus6 qdbus-qt6 qdbus; do
    if command -v "$candidate" &> /dev/null; then
        QDBUS_CMD="$candidate"
        break
    fi
done

# ============================================================
# Fenêtre d'attente (persistante, fermée automatiquement à la fin)
# ============================================================
DBUS_REF=$(kdialog --title "Comparaison de dossiers" --progressbar "Analyse en cours...\n$DIR1_LABEL vs $DIR2_LABEL\n\nCela peut prendre un moment selon la taille des dossiers." 100)
DBUS_SERVICE=$(echo "$DBUS_REF" | cut -d' ' -f1)
DBUS_PATH=$(echo "$DBUS_REF" | cut -d' ' -f2)

# ============================================================
# Tout le travail lourd s'exécute en arrière-plan pendant que
# la fenêtre d'attente reste affichée.
# ============================================================
(
    MAX_THUMBS=60
    THUMB_COUNT=0

    update_wait_text() {
        local text="${1//\\n/$'\n'}"
        if [ -n "$QDBUS_CMD" ]; then
            "$QDBUS_CMD" "$DBUS_SERVICE" "$DBUS_PATH" setLabelText "$text" &> /dev/null || true
        fi
    }

    update_wait_percent() {
        if [ -n "$QDBUS_CMD" ]; then
            "$QDBUS_CMD" "$DBUS_SERVICE" "$DBUS_PATH" Set "" value "$1" &> /dev/null || true
        fi
    }

    is_image() {
        case "${1,,}" in
            *.jpg|*.jpeg|*.png|*.gif|*.webp|*.bmp) return 0 ;;
            *) return 1 ;;
        esac
    }

    RESULT_THUMB=""
    generate_thumb_if_image() {
        local src="$1"
        RESULT_THUMB=""
        if [ "$THUMB_COUNT" -ge "$MAX_THUMBS" ]; then
            return
        fi
        if is_image "$src"; then
            local dest="$WORKDIR/thumbs/thumb_${THUMB_COUNT}.jpg"
            if magick "$src" -thumbnail 150x150 "$dest" 2>/dev/null; then
                RESULT_THUMB="$dest"
                THUMB_COUNT=$((THUMB_COUNT + 1))
            fi
        fi
    }

    human_size() {
        local b="$1"
        if [ -z "$b" ]; then
            echo ""
        elif [ "$b" -lt 1024 ]; then
            echo "${b} o"
        elif [ "$b" -lt 1048576 ]; then
            awk "BEGIN{printf \"%.1f Ko\", $b/1024}"
        elif [ "$b" -lt 1073741824 ]; then
            awk "BEGIN{printf \"%.1f Mo\", $b/1048576}"
        else
            awk "BEGIN{printf \"%.1f Go\", $b/1073741824}"
        fi
    }

    get_file_meta() {
        local f="$1"
        local bytes mtime d t yyyy mm dd
        bytes=$(stat -c '%s' "$f" 2>/dev/null)
        mtime=$(stat -c '%y' "$f" 2>/dev/null | cut -d'.' -f1)
        if [ -n "$mtime" ]; then
            d="${mtime%% *}"
            t="${mtime##* }"
            t="${t%:*}"
            IFS='-' read -r yyyy mm dd <<< "$d"
            mtime="${dd}/${mm}/${yyyy} ${t}"
        fi
        if [ -n "$bytes" ]; then
            echo "$(human_size "$bytes") • $mtime"
        else
            echo ""
        fi
    }

    # ---- Taille et nombre de fichiers de chaque dossier ----
    update_wait_text "Étape 1/3 : calcul de la taille des dossiers...\n$DIR1_LABEL vs $DIR2_LABEL"
    update_wait_percent 5
    DIR1_SIZE_BYTES=$(du -sb "$DIR1" 2>/dev/null | cut -f1)
    DIR2_SIZE_BYTES=$(du -sb "$DIR2" 2>/dev/null | cut -f1)
    DIR1_SIZE_HUMAN=$(human_size "$DIR1_SIZE_BYTES")
    DIR2_SIZE_HUMAN=$(human_size "$DIR2_SIZE_BYTES")
    DIR1_FILE_COUNT=$(find "$DIR1" -type f 2>/dev/null | wc -l)
    DIR2_FILE_COUNT=$(find "$DIR2" -type f 2>/dev/null | wc -l)
    update_wait_percent 15

    # ---- Analyse avec diff (forcé en anglais pour un parsing fiable) ----
    update_wait_text "Étape 2/3 : analyse des différences...\n$DIR1_LABEL vs $DIR2_LABEL\n\nCela peut prendre plusieurs minutes pour de très grands dossiers,\nsans possibilité d'indiquer un pourcentage précis à ce stade."
    DIFF_OUTPUT=$(LC_MESSAGES=C diff -rq "$DIR1" "$DIR2" 2>&1)
    update_wait_percent 60

    declare -A SECTIONS_A
    declare -A SECTIONS_B
    declare -A SECTIONS_DIFF
    COUNT_A=0
    COUNT_B=0
    COUNT_DIFF=0

    TOTAL_DIFF_LINES=$(grep -c . <<< "$DIFF_OUTPUT")
    [ "$TOTAL_DIFF_LINES" -eq 0 ] && TOTAL_DIFF_LINES=1
    LINES_DONE=0
    update_wait_text "Étape 3/3 : génération des miniatures..."

    strip_quotes() {
        local s="$1"
        s="${s#\'}"
        s="${s%\'}"
        s="${s#\"}"
        s="${s%\"}"
        echo "$s"
    }

    : > "$WORKDIR/only_a_paths.txt"
    : > "$WORKDIR/only_b_paths.txt"

    declare -A PDF_SECTIONS_A
    declare -A PDF_SECTIONS_B
    declare -A PDF_SECTIONS_DIFF

    while IFS= read -r line; do
        [ -z "$line" ] && continue

        case "$line" in
            "Only in "*": "*)
                rest="${line#Only in }"
                dirpath="${rest%: *}"
                filename="${rest##*: }"
                dirpath=$(strip_quotes "$dirpath")
                filename=$(strip_quotes "$filename")
                filename_html=$(html_escape "$filename")

                if [[ "$dirpath" == "$DIR1"* ]]; then
                    relsub="${dirpath#"$DIR1"}"
                    relsub="${relsub#/}"
                    [ -z "$relsub" ] && relsub="(racine)"
                    fullpath="$dirpath/$filename"
                    generate_thumb_if_image "$fullpath"; thumb="$RESULT_THUMB"
                    meta=$(get_file_meta "$fullpath")
                    SECTIONS_A["$relsub"]+="<div class='item'><div class='thumb'>$( [ -n "$thumb" ] && echo "<img src='file://$thumb'>" || echo "<span class='noicon'>📄</span>" )</div><div class='name'>$filename_html</div><div class='meta'>$meta</div></div>"
                    COUNT_A=$((COUNT_A + 1))
                    echo "$fullpath" >> "$WORKDIR/only_a_paths.txt"
                    size_part="${meta%% • *}"
                    date_part="${meta#* • }"
                    PDF_SECTIONS_A["$relsub"]+="<tr><td class='thumbcell'>$( [ -n "$thumb" ] && echo "<img src='file://$thumb'>" || echo "<span class='noicon'>📄</span>" )</td><td>$filename_html</td><td>$size_part</td><td>$date_part</td><td>$DISK1_NAME</td><td class='arrow'>$DISK1_NAME ➜ $DISK2_NAME</td></tr>"
                elif [[ "$dirpath" == "$DIR2"* ]]; then
                    relsub="${dirpath#"$DIR2"}"
                    relsub="${relsub#/}"
                    [ -z "$relsub" ] && relsub="(racine)"
                    fullpath="$dirpath/$filename"
                    generate_thumb_if_image "$fullpath"; thumb="$RESULT_THUMB"
                    meta=$(get_file_meta "$fullpath")
                    SECTIONS_B["$relsub"]+="<div class='item'><div class='thumb'>$( [ -n "$thumb" ] && echo "<img src='file://$thumb'>" || echo "<span class='noicon'>📄</span>" )</div><div class='name'>$filename_html</div><div class='meta'>$meta</div></div>"
                    COUNT_B=$((COUNT_B + 1))
                    echo "$fullpath" >> "$WORKDIR/only_b_paths.txt"
                    size_part="${meta%% • *}"
                    date_part="${meta#* • }"
                    PDF_SECTIONS_B["$relsub"]+="<tr><td class='thumbcell'>$( [ -n "$thumb" ] && echo "<img src='file://$thumb'>" || echo "<span class='noicon'>📄</span>" )</td><td>$filename_html</td><td>$size_part</td><td>$date_part</td><td>$DISK2_NAME</td><td class='arrow'>$DISK2_NAME ➜ $DISK1_NAME</td></tr>"
                fi
                ;;

            "Files "*" and "*" differ")
                rest="${line#Files }"
                path1="${rest%% and *}"
                rest2="${rest#* and }"
                path2="${rest2% differ}"
                path1=$(strip_quotes "$path1")
                path2=$(strip_quotes "$path2")

                relsub=$(dirname "${path1#"$DIR1"}")
                relsub="${relsub#/}"
                [ -z "$relsub" ] && relsub="(racine)"
                filename=$(basename "$path1")
                filename_html=$(html_escape "$filename")

                generate_thumb_if_image "$path1"; thumb="$RESULT_THUMB"
                meta=$(get_file_meta "$path1")
                SECTIONS_DIFF["$relsub"]+="<div class='item'><div class='thumb'>$( [ -n "$thumb" ] && echo "<img src='file://$thumb'>" || echo "<span class='noicon'>📄</span>" )</div><div class='name'>$filename_html</div><div class='meta'>$meta</div></div>"
                COUNT_DIFF=$((COUNT_DIFF + 1))
                size_part="${meta%% • *}"
                date_part="${meta#* • }"
                PDF_SECTIONS_DIFF["$relsub"]+="<tr><td class='thumbcell'>$( [ -n "$thumb" ] && echo "<img src='file://$thumb'>" || echo "<span class='noicon'>📄</span>" )</td><td>$filename_html</td><td>$size_part</td><td>$date_part</td><td>—</td><td class='arrow'>À vérifier manuellement</td></tr>"
                ;;
        esac
        LINES_DONE=$((LINES_DONE + 1))
        PERCENT=$(awk -v d="$LINES_DONE" -v t="$TOTAL_DIFF_LINES" 'BEGIN { p=60+((d/t)*35); if (p>95) p=95; printf "%d", p }')
        update_wait_percent "$PERCENT"
    done <<< "$DIFF_OUTPUT"

    build_sections() {
        local -n arr=$1
        for sub in "${!arr[@]}"; do
            local count
            count=$(grep -o "class='item'" <<< "${arr[$sub]}" | wc -l)
            echo "<details open><summary>📁 $sub ($count fichier$( [ "$count" -gt 1 ] && echo "s" ))</summary><div class='grid'>${arr[$sub]}</div></details>"
        done
    }

    build_pdf_sections() {
        local -n arr=$1
        for sub in "${!arr[@]}"; do
            local count
            count=$(grep -o "<tr>" <<< "${arr[$sub]}" | wc -l)
            echo "<div class='subfolder-title'>📁 $sub ($count fichier$( [ "$count" -gt 1 ] && echo "s" ))</div>"
            echo "<table class='filetable'><thead><tr><th></th><th>Nom</th><th>Taille</th><th>Date</th><th>Disque</th><th>Sens de copie proposé</th></tr></thead><tbody>${arr[$sub]}</tbody></table>"
        done
    }

    SECTIONS_A_HTML=""
    SECTIONS_B_HTML=""
    SECTIONS_DIFF_HTML=""
    PDF_SECTIONS_A_HTML=""
    PDF_SECTIONS_B_HTML=""
    PDF_SECTIONS_DIFF_HTML=""

    if [ "${#SECTIONS_A[@]}" -gt 0 ]; then
        SECTIONS_A_HTML=$(build_sections SECTIONS_A)
        PDF_SECTIONS_A_HTML=$(build_pdf_sections PDF_SECTIONS_A)
    fi
    if [ "${#SECTIONS_B[@]}" -gt 0 ]; then
        SECTIONS_B_HTML=$(build_sections SECTIONS_B)
        PDF_SECTIONS_B_HTML=$(build_pdf_sections PDF_SECTIONS_B)
    fi
    if [ "${#SECTIONS_DIFF[@]}" -gt 0 ]; then
        SECTIONS_DIFF_HTML=$(build_sections SECTIONS_DIFF)
        PDF_SECTIONS_DIFF_HTML=$(build_pdf_sections PDF_SECTIONS_DIFF)
    fi

    # ---- Écriture des résultats pour le script principal ----
    echo "$SECTIONS_A_HTML" > "$WORKDIR/sections_a.html"
    echo "$SECTIONS_B_HTML" > "$WORKDIR/sections_b.html"
    echo "$SECTIONS_DIFF_HTML" > "$WORKDIR/sections_diff.html"
    echo "$PDF_SECTIONS_A_HTML" > "$WORKDIR/pdf_sections_a.html"
    echo "$PDF_SECTIONS_B_HTML" > "$WORKDIR/pdf_sections_b.html"
    echo "$PDF_SECTIONS_DIFF_HTML" > "$WORKDIR/pdf_sections_diff.html"

    cat > "$WORKDIR/results.sh" << VAREOF
COUNT_A=$COUNT_A
COUNT_B=$COUNT_B
COUNT_DIFF=$COUNT_DIFF
THUMB_COUNT=$THUMB_COUNT
MAX_THUMBS=$MAX_THUMBS
DIR1_SIZE_HUMAN="$DIR1_SIZE_HUMAN"
DIR2_SIZE_HUMAN="$DIR2_SIZE_HUMAN"
DIR1_FILE_COUNT=$DIR1_FILE_COUNT
DIR2_FILE_COUNT=$DIR2_FILE_COUNT
VAREOF

    touch "$WORKDIR/done"
) &
WORK_PID=$!

while kill -0 "$WORK_PID" 2>/dev/null; do
    sleep 0.4
done
wait "$WORK_PID"

if [ -n "$QDBUS_CMD" ]; then
    "$QDBUS_CMD" "$DBUS_SERVICE" "$DBUS_PATH" Set "" value 100 &> /dev/null || true
    "$QDBUS_CMD" "$DBUS_SERVICE" "$DBUS_PATH" close &> /dev/null || true
fi

if [ ! -f "$WORKDIR/done" ]; then
    kdialog --error "L'analyse a échoué de manière inattendue."
    exit 1
fi

source "$WORKDIR/results.sh"
SECTIONS_A_HTML=$(cat "$WORKDIR/sections_a.html")
SECTIONS_B_HTML=$(cat "$WORKDIR/sections_b.html")
SECTIONS_DIFF_HTML=$(cat "$WORKDIR/sections_diff.html")
PDF_SECTIONS_A_HTML=$(cat "$WORKDIR/pdf_sections_a.html")
PDF_SECTIONS_B_HTML=$(cat "$WORKDIR/pdf_sections_b.html")
PDF_SECTIONS_DIFF_HTML=$(cat "$WORKDIR/pdf_sections_diff.html")

# ============================================================
# Construction du HTML
# ============================================================
cat > "$REPORT" << HTMLEOF
<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<title>Comparaison de dossiers</title>
<style>
    * { box-sizing: border-box; }
    :root {
        --bg1: #f4f6fb; --bg2: #eef1f8;
        --text: #2e3440;
        --path-text: #5c677d;
        --code-bg: #e9ecf5; --code-text: #4c6ef5; --code-border: #d7dcec;
        --h1-grad1: #4c6ef5; --h1-grad2: #ae3ec9;
        --card-shadow: rgba(50,60,120,0.10); --card-border: rgba(0,0,0,0.04);
        --card-red-1: #fff0f3; --card-red-2: #ffe3ea; --card-red-text: #d6336c;
        --card-blue-1: #eef3ff; --card-blue-2: #e3ecff; --card-blue-text: #3b5bdb;
        --card-orange-1: #fff6e8; --card-orange-2: #ffedd1; --card-orange-text: #e8590c;
        --details-bg: #ffffff; --details-border: #e3e7f1; --details-shadow: rgba(50,60,120,0.06);
        --summary-color: #3b5bdb;
        --thumb-border: #e3e7f1; --thumb-shadow: rgba(50,60,120,0.10); --thumb-hover: #4c6ef5;
        --noicon-bg: #f1f3fa;
        --name-color: #495266;
        --section-title-color: #2e3440; --section-title-border: #4c6ef5;
        --empty-bg: #ebfbee; --empty-border: #d3f9d8; --empty-text: #2f9e44;
        --thumbnote-color: #5c677d;
        --cat-red-bg: #fff8f9; --cat-red-border: #f6c6d4;
        --cat-blue-bg: #f7faff; --cat-blue-border: #c6d8f6;
        --cat-orange-bg: #fffaf3; --cat-orange-border: #f6dfb8;
    }
    body.theme-dark {
        --bg1: #1a1b26; --bg2: #24273a;
        --text: #cad3f5;
        --path-text: #939ab7;
        --code-bg: #1e2030; --code-text: #b7bdf8; --code-border: #363a4f;
        --h1-grad1: #8aadf4; --h1-grad2: #c6a0f6;
        --card-shadow: rgba(0,0,0,0.25); --card-border: rgba(255,255,255,0.06);
        --card-red-1: #3a2130; --card-red-2: #452230; --card-red-text: #f5a3c7;
        --card-blue-1: #1e2c42; --card-blue-2: #1e2f45; --card-blue-text: #8caaee;
        --card-orange-1: #3a2e1e; --card-orange-2: #453322; --card-orange-text: #f5a97f;
        --details-bg: #1e2030; --details-border: #363a4f; --details-shadow: rgba(0,0,0,0.15);
        --summary-color: #b7bdf8;
        --thumb-border: #363a4f; --thumb-shadow: rgba(0,0,0,0.2); --thumb-hover: #8aadf4;
        --noicon-bg: #181926;
        --name-color: #a5adcb;
        --section-title-color: #cad3f5; --section-title-border: #8aadf4;
        --empty-bg: #1e2030; --empty-border: #363a4f; --empty-text: #a6da95;
        --thumbnote-color: #939ab7;
        --cat-red-bg: #241a20; --cat-red-border: #4a2635;
        --cat-blue-bg: #1a1f2e; --cat-blue-border: #26385a;
        --cat-orange-bg: #241f1a; --cat-orange-border: #4a3a26;
    }
    body {
        font-family: -apple-system, "Segoe UI", "Noto Sans", sans-serif;
        background: linear-gradient(160deg, var(--bg1) 0%, var(--bg2) 100%);
        color: var(--text);
        margin: 0;
        padding: 30px 35px;
        min-height: 100vh;
    }
    h1 {
        font-size: 26px;
        font-weight: 800;
        margin: 0 0 15px 0;
        background: linear-gradient(90deg, var(--h1-grad1), var(--h1-grad2));
        -webkit-background-clip: text;
        background-clip: text;
        color: transparent;
        display: inline-block;
    }
    .paths { font-size: 13px; color: var(--path-text); margin-bottom: 28px; line-height: 1.8; }
    .paths code { background: var(--code-bg); padding: 3px 8px; border-radius: 6px; color: var(--code-text); border: 1px solid var(--code-border); }
    .paths .stats { font-size: 12px; opacity: 0.85; }
    .cards { display: flex; gap: 16px; margin-bottom: 30px; flex-wrap: wrap; }
    .card { flex: 1; min-width: 170px; border-radius: 14px; padding: 20px; text-align: center; box-shadow: 0 8px 20px var(--card-shadow); border: 1px solid var(--card-border); }
    .card .icon { font-size: 24px; margin-bottom: 6px; }
    .disk-badge { display: inline-block; font-size: 10.5px; font-weight: 700; padding: 3px 10px; border-radius: 20px; background: rgba(0,0,0,0.06); margin-bottom: 10px; letter-spacing: 0.3px; }
    body.theme-dark .disk-badge { background: rgba(255,255,255,0.08); }
    .card .num { font-size: 38px; font-weight: 800; line-height: 1; }
    .card .label { font-size: 12.5px; margin-top: 6px; opacity: 0.85; letter-spacing: 0.3px; font-weight: 600; }
    .card.red { background: linear-gradient(145deg, var(--card-red-1), var(--card-red-2)); color: var(--card-red-text); }
    .card.blue { background: linear-gradient(145deg, var(--card-blue-1), var(--card-blue-2)); color: var(--card-blue-text); }
    .card.orange { background: linear-gradient(145deg, var(--card-orange-1), var(--card-orange-2)); color: var(--card-orange-text); }
    details { background: var(--details-bg); border: 1px solid var(--details-border); border-radius: 12px; margin-bottom: 14px; padding: 16px 20px; box-shadow: 0 4px 14px var(--details-shadow); }
    details[open] summary { margin-bottom: 12px; }
    summary { cursor: pointer; font-weight: 700; font-size: 14.5px; padding: 4px 0; color: var(--summary-color); list-style: none; }
    summary::-webkit-details-marker { display: none; }
    summary::before { content: "▸ "; display: inline-block; transition: transform 0.15s; }
    details[open] summary::before { transform: rotate(90deg); }
    .grid { display: flex; flex-wrap: wrap; gap: 18px; margin-top: 8px; }
    .item { width: 170px; text-align: center; }
    .thumb img { width: 150px; height: 150px; object-fit: cover; border-radius: 10px; border: 2px solid var(--thumb-border); box-shadow: 0 4px 10px var(--thumb-shadow); transition: transform 0.15s, border-color 0.15s; }
    .thumb img:hover { transform: scale(1.05); border-color: var(--thumb-hover); }
    .noicon { font-size: 54px; display: flex; align-items: center; justify-content: center; width: 150px; height: 150px; background: var(--noicon-bg); border-radius: 10px; border: 2px solid var(--thumb-border); margin: 0 auto; }
    .name { font-size: 12px; word-break: break-word; margin-top: 8px; color: var(--name-color); font-weight: 600; }
    .meta { font-size: 10.5px; color: var(--path-text); margin-top: 2px; }
    .section-title { font-size: 16px; font-weight: 800; margin: 0 0 14px 0; }
    .category-block { border-radius: 14px; padding: 20px 22px; margin: 22px 0; border: 1px solid; }
    .category-block.cat-red { background: var(--cat-red-bg); border-color: var(--cat-red-border); }
    .category-block.cat-blue { background: var(--cat-blue-bg); border-color: var(--cat-blue-border); }
    .category-block.cat-orange { background: var(--cat-orange-bg); border-color: var(--cat-orange-border); }
    .card-link { text-decoration: none; flex: 1; display: block; min-width: 170px; }
    .card-link .card { transition: transform 0.15s; cursor: pointer; }
    .card-link:hover .card { transform: translateY(-2px); }
    .empty { color: var(--empty-text); font-size: 17px; padding: 30px; text-align: center; background: var(--empty-bg); border-radius: 12px; border: 1px solid var(--empty-border); }
</style>
</head>
<body$BODY_CLASS>
<h1>Comparaison de dossiers</h1>
<div class="paths">
    $DIR1_LABEL : <code>$DIR1</code> <span class="stats">— $DIR1_SIZE_HUMAN, $DIR1_FILE_COUNT fichier(s)</span><br>
    $DIR2_LABEL : <code>$DIR2</code> <span class="stats">— $DIR2_SIZE_HUMAN, $DIR2_FILE_COUNT fichier(s)</span>
</div>

<div class="cards">
    <a href="#cat-a" class="card-link"><div class="card red"><div class="disk-badge">📍 $DISK1_NAME</div><div class="icon">❌</div><div class="num">$COUNT_A</div><div class="label">SEULEMENT DANS ${DIR1_LABEL^^}</div></div></a>
    <a href="#cat-b" class="card-link"><div class="card blue"><div class="disk-badge">📍 $DISK2_NAME</div><div class="icon">➕</div><div class="num">$COUNT_B</div><div class="label">SEULEMENT DANS ${DIR2_LABEL^^}</div></div></a>
    <a href="#cat-diff" class="card-link"><div class="card orange"><div class="icon">🔄</div><div class="num">$COUNT_DIFF</div><div class="label">DIFFÉRENTS (LES DEUX)</div></div></a>
</div>
HTMLEOF

if [ "$COUNT_A" -eq 0 ] && [ "$COUNT_B" -eq 0 ] && [ "$COUNT_DIFF" -eq 0 ]; then
    echo "<div class='empty'>Les deux dossiers sont strictement identiques.</div>" >> "$REPORT"
fi

if [ "$COUNT_A" -gt 0 ]; then
    echo "<div id='cat-a' class='category-block cat-red'><div class='section-title'>❌ Seulement dans $DIR1_LABEL</div>$SECTIONS_A_HTML</div>" >> "$REPORT"
fi
if [ "$COUNT_B" -gt 0 ]; then
    echo "<div id='cat-b' class='category-block cat-blue'><div class='section-title'>➕ Seulement dans $DIR2_LABEL</div>$SECTIONS_B_HTML</div>" >> "$REPORT"
fi
if [ "$COUNT_DIFF" -gt 0 ]; then
    echo "<div id='cat-diff' class='category-block cat-orange'><div class='section-title'>🔄 Fichiers différents</div>$SECTIONS_DIFF_HTML</div>" >> "$REPORT"
fi

if [ "$THUMB_COUNT" -ge "$MAX_THUMBS" ]; then
    echo "<p style='color:var(--thumbnote-color, #5c677d);font-size:12px;'>(Aperçus limités aux $MAX_THUMBS premiers fichiers image, pour la rapidité.)</p>" >> "$REPORT"
fi

echo "</body></html>" >> "$REPORT"

# ============================================================
# Rapport dédié à l'export PDF : couleurs fixes (pas de dégradés
# ni variables CSS fragiles à l'impression), optimisé pagination,
# format tableau compact (miniature, nom, taille, date, disque,
# sens de copie proposé).
# ============================================================
REPORT_PDF="$WORKDIR/rapport-pdf.html"
GENERATED_ON=$(date +"%d/%m/%Y à %H:%M")

cat > "$REPORT_PDF" << HTMLPDFEOF
<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<title>Comparaison de dossiers</title>
<style>
    @page {
        size: A4;
        margin: 15mm;
        @bottom-right { content: "Page " counter(page) " / " counter(pages); font-size: 8px; color: #999999; }
    }
    * { box-sizing: border-box; }
    body { font-family: sans-serif; background: #ffffff; color: #2e3440; margin: 0; padding: 0; font-size: 10px; }
    h1 { font-size: 20px; font-weight: 800; color: #4c6ef5; margin: 0 0 4px 0; }
    .generated { font-size: 9px; color: #999999; margin-bottom: 10px; }
    .paths { font-size: 10px; color: #5c677d; margin-bottom: 14px; line-height: 1.6; }
    .paths code { background: #eef1f8; padding: 2px 6px; border-radius: 4px; color: #4c6ef5; }
    .paths .stats { font-size: 9px; }
    .cards { display: flex; gap: 8px; margin-bottom: 16px; }
    .card { flex: 1; border-radius: 8px; padding: 8px; text-align: center; border: 2px solid; }
    .card .symbol { font-size: 16px; font-weight: 900; margin-bottom: 2px; }
    .card .num { font-size: 22px; font-weight: 800; line-height: 1; }
    .card .label { font-size: 8px; font-weight: 700; margin-top: 2px; }
    .card.red { background: #fff0f3; border-color: #f3a8bf; color: #c2255c; }
    .card.blue { background: #eef3ff; border-color: #a9c3f5; color: #3b5bdb; }
    .card.orange { background: #fff6e8; border-color: #f3c98a; color: #e8590c; }
    .category-block { border-radius: 8px; padding: 10px 12px; margin: 10px 0; border: 2px solid; page-break-inside: avoid; }
    .category-block.cat-red { background: #fff8f9; border-color: #f6c6d4; }
    .category-block.cat-blue { background: #f7faff; border-color: #c6d8f6; }
    .category-block.cat-orange { background: #fffaf3; border-color: #f6dfb8; }
    .section-title { font-size: 12px; font-weight: 800; margin: 0 0 8px 0; }
    .subfolder-title { font-size: 10px; font-weight: 700; color: #3b5bdb; margin: 8px 0 4px 0; }
    table.filetable { width: 100%; border-collapse: collapse; margin-bottom: 10px; font-size: 8.5px; page-break-inside: avoid; }
    table.filetable th { text-align: left; background: #f1f3fa; padding: 3px 5px; font-size: 7.5px; font-weight: 700; color: #5c677d; border-bottom: 1px solid #e3e7f1; }
    table.filetable td { padding: 3px 5px; border-bottom: 1px solid #f1f3fa; vertical-align: middle; }
    td.thumbcell { width: 42px; }
    td.thumbcell img { width: 36px; height: 36px; object-fit: cover; border-radius: 4px; border: 1px solid #cccccc; }
    td.thumbcell .noicon { width: 36px; height: 36px; display: flex; align-items: center; justify-content: center; background: #f1f3fa; border-radius: 4px; border: 1px solid #cccccc; font-size: 14px; }
    td.arrow { font-weight: 700; color: #3b5bdb; white-space: nowrap; }
    .empty { background: #ebfbee; border: 2px solid #d3f9d8; color: #2f9e44; border-radius: 8px; padding: 16px; text-align: center; font-size: 12px; }
</style>
</head>
<body>
<h1>Comparaison de dossiers</h1>
<div class="generated">Généré le $GENERATED_ON</div>
<div class="paths">
    $DIR1_LABEL : <code>$DIR1</code> <span class="stats">— $DIR1_SIZE_HUMAN, $DIR1_FILE_COUNT fichier(s)</span><br>
    $DIR2_LABEL : <code>$DIR2</code> <span class="stats">— $DIR2_SIZE_HUMAN, $DIR2_FILE_COUNT fichier(s)</span>
</div>

<div class="cards">
    <div class="card red"><div class="symbol">✕</div><div class="num">$COUNT_A</div><div class="label">SEULEMENT DANS ${DIR1_LABEL^^}</div></div>
    <div class="card blue"><div class="symbol">+</div><div class="num">$COUNT_B</div><div class="label">SEULEMENT DANS ${DIR2_LABEL^^}</div></div>
    <div class="card orange"><div class="symbol">⇄</div><div class="num">$COUNT_DIFF</div><div class="label">DIFFÉRENTS (LES DEUX)</div></div>
</div>
HTMLPDFEOF

if [ "$COUNT_A" -eq 0 ] && [ "$COUNT_B" -eq 0 ] && [ "$COUNT_DIFF" -eq 0 ]; then
    echo "<div class='empty'>Les deux dossiers sont strictement identiques.</div>" >> "$REPORT_PDF"
fi

if [ "$COUNT_A" -gt 0 ]; then
    echo "<div class='category-block cat-red'><div class='section-title'>✕ Seulement dans $DIR1_LABEL</div>$PDF_SECTIONS_A_HTML</div>" >> "$REPORT_PDF"
fi
if [ "$COUNT_B" -gt 0 ]; then
    echo "<div class='category-block cat-blue'><div class='section-title'>+ Seulement dans $DIR2_LABEL</div>$PDF_SECTIONS_B_HTML</div>" >> "$REPORT_PDF"
fi
if [ "$COUNT_DIFF" -gt 0 ]; then
    echo "<div class='category-block cat-orange'><div class='section-title'>⇄ Fichiers différents</div>$PDF_SECTIONS_DIFF_HTML</div>" >> "$REPORT_PDF"
fi

echo "</body></html>" >> "$REPORT_PDF"

SCRIPT_DIR="$(dirname "$0")"
VIEWER="$SCRIPT_DIR/html_viewer.py"
COPY_SCRIPT="$SCRIPT_DIR/copy_missing.sh"

# Joint les arguments avec le caractère de contrôle \x1f (jamais
# présent dans un vrai chemin de fichier) plutôt que de reconstruire
# une chaîne de commande shell - html_viewer.py lance ensuite chaque
# programme directement avec sa liste d'arguments, sans jamais
# repasser par un shell qui pourrait mal interpréter un caractère
# spécial présent dans un chemin.
join_argv() {
    local IFS=$'\x1f'
    echo "$*"
}

BUTTON_ARGS=()
if [ "$COUNT_A" -gt 0 ]; then
    CMD_A=$(join_argv "$COPY_SCRIPT" "$WORKDIR/only_a_paths.txt" "$DIR1" "$DIR2" "$DIR2_LABEL")
    BUTTON_ARGS+=(--button "Copier vers $DIR2_LABEL|$CMD_A")
fi
if [ "$COUNT_B" -gt 0 ]; then
    CMD_B=$(join_argv "$COPY_SCRIPT" "$WORKDIR/only_b_paths.txt" "$DIR2" "$DIR1" "$DIR1_LABEL")
    BUTTON_ARGS+=(--button "Copier vers $DIR1_LABEL|$CMD_B")
fi
CMD_REFRESH=$(join_argv "$0" "$DIR1" "$DIR2")
BUTTON_ARGS+=(--button "Actualiser|$CMD_REFRESH|close")

CMD_EXPORT=$(join_argv "$SCRIPT_DIR/export_pdf.sh" "$REPORT_PDF")
BUTTON_ARGS+=(--button "Exporter en PDF|$CMD_EXPORT")

python3 "$VIEWER" "$REPORT" "Comparaison de dossiers" "${BUTTON_ARGS[@]}" 2>${XDG_RUNTIME_DIR:-/tmp}/html-viewer-error.log
if [ $? -ne 0 ]; then
    kdialog --error "Impossible d'afficher le rapport.\n\nCette fonctionnalité nécessite le paquet python3-pyqt6-webengine.\nRelancez install.sh (il installe ce qui manque).\n\nDétail : ${XDG_RUNTIME_DIR:-/tmp}/html-viewer-error.log"
fi
