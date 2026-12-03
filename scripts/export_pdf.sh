#!/bin/bash
# Convertit un rapport HTML de comparaison en PDF, avec la même mise en page.
# Usage : export_pdf.sh <fichier.html>

HTML_FILE="$1"

if [ ! -f "$HTML_FILE" ]; then
    kdialog --error "Rapport introuvable."
    exit 1
fi

OUTPUT=$(kdialog --getsavefilename "$HOME/comparaison-dossiers.pdf" "*.pdf" --title "Exporter en PDF")
if [ -z "$OUTPUT" ]; then
    exit 0
fi

ERROR_LOG=$(mktemp /tmp/export-pdf-error-XXXXXX.log)

if weasyprint "$HTML_FILE" "$OUTPUT" 2> "$ERROR_LOG"; then
    kdialog --title "Export réussi" --passivepopup "PDF créé :\n$OUTPUT" 5
    xdg-open "$OUTPUT" &
    disown
    rm -f "$ERROR_LOG"
else
    kdialog --error "Échec de l'export PDF.\nDétail : $ERROR_LOG"
fi
