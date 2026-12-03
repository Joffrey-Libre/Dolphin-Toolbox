#!/bin/bash
# Copie les fichiers listés (un chemin absolu par ligne) depuis un dossier
# source vers un dossier destination, en respectant l'arborescence relative.
# Demande toujours confirmation avant d'agir.
# Usage : copy_missing.sh <fichier_liste> <dossier_source> <dossier_dest> <libelle_dest>

LIST_FILE="$1"
SRC_ROOT="${2%/}"
DEST_ROOT="${3%/}"
DEST_LABEL="$4"

if [ ! -f "$LIST_FILE" ]; then
    kdialog --error "Liste de fichiers introuvable."
    exit 1
fi

COUNT=$(grep -c . "$LIST_FILE")
if [ "$COUNT" -eq 0 ]; then
    kdialog --msgbox "Rien à copier."
    exit 0
fi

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

TOTAL_BYTES=0
while IFS= read -r f; do
    [ -f "$f" ] || continue
    b=$(stat -c '%s' "$f" 2>/dev/null)
    TOTAL_BYTES=$((TOTAL_BYTES + b))
done < "$LIST_FILE"

SIZE_HUMAN=$(human_size "$TOTAL_BYTES")

if ! kdialog --title "Confirmer la copie" --yesno "Copier $COUNT fichier(s) ($SIZE_HUMAN) vers :\n$DEST_LABEL\n$DEST_ROOT\n\nLes fichiers déjà présents à destination ne seront pas écrasés\nsauf s'ils sont strictement identiques en nom et chemin.\n\nContinuer ?"; then
    exit 0
fi

QDBUS_CMD=""
for candidate in qdbus6 qdbus-qt6 qdbus; do
    if command -v "$candidate" &> /dev/null; then
        QDBUS_CMD="$candidate"
        break
    fi
done

DBUS_REF=$(kdialog --title "Copie en cours" --progressbar "Copie de $COUNT fichier(s) vers $DEST_LABEL...\nMerci de patienter." 100)
DBUS_SERVICE=$(echo "$DBUS_REF" | cut -d' ' -f1)
DBUS_PATH=$(echo "$DBUS_REF" | cut -d' ' -f2)

ERROR_LOG=$(mktemp /tmp/copy-missing-error-XXXXXX.log)
SKIPPED_LOG=$(mktemp /tmp/copy-missing-skipped-XXXXXX.log)

(
    while IFS= read -r f; do
        [ -f "$f" ] || continue
        rel="${f#"$SRC_ROOT"}"
        rel="${rel#/}"
        dest="$DEST_ROOT/$rel"
        if [ -e "$dest" ]; then
            # Garantie réelle de non-écrasement, pas seulement une
            # promesse dans le texte : la liste de fichiers a été
            # construite plus tôt, la destination a pu changer entre
            # temps (autre processus, nouvelle copie manuelle...).
            echo "$dest" >> "$SKIPPED_LOG"
            continue
        fi
        mkdir -p "$(dirname "$dest")" 2>> "$ERROR_LOG"
        cp -a "$f" "$dest" 2>> "$ERROR_LOG"
    done < "$LIST_FILE"
) &
COPY_PID=$!

while kill -0 "$COPY_PID" 2>/dev/null; do
    sleep 0.3
done
wait "$COPY_PID"

if [ -n "$QDBUS_CMD" ]; then
    "$QDBUS_CMD" "$DBUS_SERVICE" "$DBUS_PATH" Set "" value 100 &> /dev/null || true
    "$QDBUS_CMD" "$DBUS_SERVICE" "$DBUS_PATH" close &> /dev/null || true
fi

SKIPPED_COUNT=0
[ -f "$SKIPPED_LOG" ] && SKIPPED_COUNT=$(wc -l < "$SKIPPED_LOG")

if [ -s "$ERROR_LOG" ]; then
    kdialog --title "Copie terminée avec des erreurs" --msgbox "Copie terminée, mais des erreurs sont survenues.\n\nDétail : $ERROR_LOG"
elif [ "$SKIPPED_COUNT" -gt 0 ]; then
    kdialog --title "Copie terminée" --msgbox "Copie terminée.\n\n$SKIPPED_COUNT fichier(s) déjà présent(s) à destination ont été ignorés (non écrasés).\nDétail : $SKIPPED_LOG"
else
    kdialog --title "Copie terminée" --msgbox "$COUNT fichier(s) copié(s) avec succès vers $DEST_LABEL."
    rm -f "$ERROR_LOG" "$SKIPPED_LOG"
fi
