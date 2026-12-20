#!/bin/bash
# Convertit un ou plusieurs PDF en ODT (LibreOffice).
#
# Deux façons de convertir, au choix pour chaque fichier :
#   - "layout" : garde la mise en page (tableaux, mise en forme), mais
#     LibreOffice reconstruit le texte dans des cadres indépendants -
#     modifiable bloc par bloc, pas un texte qui s'enchaîne normalement.
#   - "plain"  : extrait le texte brut (pdftotext) puis le convertit -
#     perd toute mise en forme/tableaux, mais donne un document
#     réellement éditable en continu, comme un traitement de texte
#     normal.
#
# Dans les deux cas, si le PDF ne contient pas de texte exploitable
# (cas typique d'un scan/photo), on le détecte via pdftotext et, si
# ocrmypdf est disponible, on propose de lancer l'OCR d'abord.
# Fenêtres : « kdialog » sous KDE ; sinon (AppImage de l'éditeur, autre bureau) nos propres fenêtres Qt (qtdialog.py),
# qui acceptent les mêmes options. DOLPHIN_SANS_KDE=1 force les fenêtres Qt.
# LibreOffice est un programme du système : dans l'AppImage, on le lance sans les bibliothèques ni les variables de l'AppImage.
# Langues de la reconnaissance de texte : celles choisies dans l'éditeur (ex. fra+deu), sinon le français.
ocr_langues="${OCR_LANGUES:-}"
[ -z "$ocr_langues" ] && ocr_langues="$(head -c 60 "$HOME/.config/dolphin-scripts/ocr_langues.txt" 2>/dev/null | tr -cd 'a-z_+')"
[ -z "$ocr_langues" ] && ocr_langues="fra"
# Programme LibreOffice : donné par l'éditeur (LIBREOFFICE_BIN), sinon cherché (paquet de la distribution, ou paquets du
# site officiel installés dans /opt, commande « libreoffice25.8 » par exemple).
lo_bin="${LIBREOFFICE_BIN:-}"
if [ -z "$lo_bin" ]; then
    lo_bin="$(command -v libreoffice || command -v soffice || true)"
fi
if [ -z "$lo_bin" ]; then
    lo_bin="$(ls -d /opt/libreoffice*/program/soffice 2>/dev/null | sort -V | tail -n 1)"
fi
if [ -z "$lo_bin" ] && command -v flatpak >/dev/null 2>&1 && \
   { [ -d /var/lib/flatpak/app/org.libreoffice.LibreOffice ] || [ -d "$HOME/.local/share/flatpak/app/org.libreoffice.LibreOffice" ]; }; then
    lo_bin="flatpak:org.libreoffice.LibreOffice"
fi
[ -z "$lo_bin" ] && lo_bin="libreoffice"
# LibreOffice en Flatpak : on ne lui ouvre que les dossiers de cette conversion (document, sortie, profil).
lo_flatpak() {
    acces=()
    for a in "$@"; do
        case "$a" in
            -env:UserInstallation=file://*) d="${a#-env:UserInstallation=file://}"; mkdir -p "$d"; acces+=("--filesystem=$d") ;;
            -*) ;;
            *) if [ -d "$a" ]; then acces+=("--filesystem=$(cd "$a" && pwd)");
               elif [ -e "$a" ]; then acces+=("--filesystem=$(cd "$(dirname "$a")" && pwd)"); fi ;;
        esac
    done
    flatpak run --command=libreoffice "${acces[@]}" "${lo_bin#flatpak:}" "$@"
}

# PATH du système : sans les dossiers de l'éditeur (AppImage ou paquet). Avec son propre python3 en tête du PATH,
# LibreOffice plante au démarrage (« std::bad_alloc »).
path_systeme() {
    local IFS=: p out=""
    for p in $PATH; do
        case "$p" in "$APPDIR_EDITEUR"|"$APPDIR_EDITEUR"/*) ;; *) out="${out:+$out:}$p" ;; esac
    done
    printf '%s' "${out:-/usr/local/bin:/usr/bin:/bin}"
}

lo() {
    if [ "${lo_bin#flatpak:}" != "$lo_bin" ]; then
        if [ -n "${APPDIR_EDITEUR:-}" ]; then
            env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH -u QT_PLUGIN_PATH PATH="$(path_systeme)" \
                bash -c "$(declare -f lo_flatpak); lo_bin='$lo_bin'; lo_flatpak \"\$@\"" lo "$@"
        else
            lo_flatpak "$@"
        fi
    elif [ -n "${APPDIR_EDITEUR:-}" ]; then
        env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH -u QT_PLUGIN_PATH PATH="$(path_systeme)" "$lo_bin" "$@"
    else
        "$lo_bin" "$@"
    fi
}

dlg() {
    # Depuis l'éditeur seul (AppImage ou paquet), jamais kdialog : lancé avec les bibliothèques Qt de l'éditeur, le kdialog
    # du système ne démarre pas et son échec ressemblait à « Annuler » (la conversion s'arrêtait sans rien dire, vu sur Mageia).
    if [ -z "$DOLPHIN_SANS_KDE" ] && [ -z "${APPDIR_EDITEUR:-}" ] && command -v kdialog >/dev/null 2>&1; then kdialog "$@"; return; fi
    for d in "$(dirname "$0")" "$HOME/Logiciels/dolphin-scripts/scripts"; do
        [ -f "$d/qtdialog.py" ] && { python3 "$d/qtdialog.py" "$@"; return; }
    done
    echo "Aucune fenêtre de dialogue disponible (ni kdialog, ni qtdialog.py)." >&2; return 2
}

# Fenêtre « merci de patienter » pendant une étape longue (OCR, conversion) : elle se ferme
# toute seule à la fin, même si le script s'arrête sur une erreur.
WAIT_PID=""
# Lancé par l'éditeur (ODT_DEPUIS_EDITEUR=1) : il affiche déjà sa propre fenêtre de progression, on n'en ouvre pas une deuxième.
wait_start() { [ -n "${ODT_DEPUIS_EDITEUR:-}" ] && return; dlg --title "$1" --msgbox "$2" & WAIT_PID=$!; }
wait_stop() {
    if [ -n "$WAIT_PID" ]; then kill "$WAIT_PID" 2>/dev/null; wait "$WAIT_PID" 2>/dev/null; WAIT_PID=""; fi
}
trap wait_stop EXIT

for file in "$@"; do
    [ -f "$file" ] || continue

    base="${file%.*}"
    # Dossier de l'ODT : à côté du PDF, sauf si ODT_OUTPUT_DIR est défini (l'éditeur PDF s'en sert pour
    # convertir un PDF temporaire et déposer l'ODT directement à son emplacement définitif).
    outdir="${ODT_OUTPUT_DIR:-$(dirname "$file")}"
    output="$outdir/$(basename "$base").odt"
    working_file="$file"

    mode=$(dlg --radiolist "Comment convertir $(basename "$file") en ODT ?" \
        layout "Mise en page conservée (tableaux, mise en forme) - texte modifiable bloc par bloc" on \
        plain "Texte simple, entièrement modifiable - sans mise en forme ni tableaux" off)
    # Annuler (ou fermer la fenêtre) = ne rien faire : kdialog sort alors avec un code d'erreur.
    # Avant, une réponse vide était prise pour « mise en page conservée » et la conversion partait quand même.
    [ -z "$mode" ] && continue

    # Qualité du texte contenu dans le PDF :
    #   scan     : (presque) pas de texte -> page-image
    #   garbled  : du texte existe mais c'est du charabia (symboles au lieu de lettres, cas
    #              d'un PDF imprimé dont la police n'a pas de table Unicode) -> inutilisable
    #   ok       : texte normal. Un tableau de chiffres reste « ok » (les chiffres comptent).
    text=$(pdftotext "$file" - 2>/dev/null)
    text_len=$(printf '%s' "$text" | tr -d '[:space:]' | wc -c)
    alnum_len=$(printf '%s' "$text" | grep -o '[[:alnum:]]' | wc -l)
    status="ok"
    if [ "$text_len" -lt 20 ]; then
        status="scan"
    elif [ $((alnum_len * 100 / text_len)) -lt 25 ]; then
        status="garbled"
    fi

    if [ "$status" != "ok" ]; then
        if [ "$status" = "garbled" ]; then
            why="Le texte caché de ce PDF est inutilisable (des symboles à la place des lettres : il a probablement été imprimé en PDF).\n\nLa reconnaissance de texte (OCR) relit les pages comme des images et redonne un vrai texte."
            ocr_flag="--force-ocr"
            nothing="Le document ODT produit contiendra des symboles illisibles."
        else
            why="Ce PDF ne semble pas contenir de texte exploitable (probablement un scan)."
            ocr_flag="--skip-text"
            nothing="Le document ODT produit ne contiendra pas de texte modifiable."
        fi
        if command -v ocrmypdf > /dev/null 2>&1; then
            if dlg --yesno "$why\n\nLancer l'OCR avant de convertir, pour obtenir un document réellement modifiable ?"; then
                ocr_output="${base}-ocr.pdf"
                wait_start "Reconnaissance de texte (OCR)" "Merci de patienter, la reconnaissance de texte est en cours sur\n$(basename "$file").\n\nCela peut prendre plusieurs minutes pour un long document.\nCette fenêtre se fermera toute seule."
                ocrmypdf --language "$ocr_langues" $ocr_flag "$file" "$ocr_output" 2> ${XDG_RUNTIME_DIR:-/tmp}/pdf-to-odt-ocr-error.log
                wait_stop
                if [ -f "$ocr_output" ]; then
                    working_file="$ocr_output"
                else
                    dlg --error "Échec de l'OCR sur $(basename "$file") - conversion annulée.\nDétail : ${XDG_RUNTIME_DIR:-/tmp}/pdf-to-odt-ocr-error.log"
                    continue
                fi
            fi
        else
            dlg --sorry "$why\n\n$nothing\n\nPour un résultat exploitable, installez la fonctionnalité \"OCR - reconnaissance de texte PDF\" (si votre distribution la propose) puis réessayez."
        fi
    fi

    wait_start "Conversion en ODT" "Merci de patienter, conversion de\n$(basename "$file") en cours.\n\nCela peut prendre un moment pour un long document.\nCette fenêtre se fermera toute seule."
    if [ "$mode" = "plain" ]; then
        text_file="${base}.txt"
        pdftotext "$working_file" "$text_file" > ${XDG_RUNTIME_DIR:-/tmp}/pdf-to-odt-error.log 2>&1
        lo --headless -env:UserInstallation=file://${XDG_RUNTIME_DIR:-/tmp}/pdf-to-odt-profile \
            --convert-to odt "$text_file" --outdir "$outdir" >> ${XDG_RUNTIME_DIR:-/tmp}/pdf-to-odt-error.log 2>&1
        rm -f "$text_file"
        # Le fichier intermédiaire OCR (le cas échéant) n'est plus
        # nécessaire une fois le texte extrait - $output est déjà le
        # bon nom (issu de $text_file = "$base.txt"), rien à renommer.
        [ "$working_file" != "$file" ] && rm -f "$working_file"
    else
        lo --headless -env:UserInstallation=file://${XDG_RUNTIME_DIR:-/tmp}/pdf-to-odt-profile \
            --infilter="writer_pdf_import" --convert-to odt "$working_file" --outdir "$outdir" > ${XDG_RUNTIME_DIR:-/tmp}/pdf-to-odt-error.log 2>&1

        if [ "$working_file" != "$file" ]; then
            # LibreOffice nomme le .odt d'après le fichier intermédiaire
            # issu de l'OCR (suffixe -ocr) - on le renomme d'après le
            # PDF d'origine, plus logique à retrouver, et on nettoie le
            # PDF intermédiaire.
            intermediate_odt="$outdir/$(basename "${working_file%.*}").odt"
            if [ -f "$intermediate_odt" ]; then
                mv -f "$intermediate_odt" "$output"
            fi
            rm -f "$working_file"
        fi
    fi

    wait_stop

    if [ -f "$output" ]; then
        dlg --title "Conversion terminée" --passivepopup "Document ODT créé :\n$output" 5
    else
        dlg --error "Échec de la conversion de $(basename "$file") en ODT.\nDétail : ${XDG_RUNTIME_DIR:-/tmp}/pdf-to-odt-error.log"
    fi
done
