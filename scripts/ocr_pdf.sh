#!/bin/bash
# Fenêtre « merci de patienter » pendant une étape longue (OCR, conversion) : elle se ferme
# toute seule à la fin, même si le script s'arrête sur une erreur.
WAIT_PID=""
wait_start() { kdialog --title "$1" --msgbox "$2" & WAIT_PID=$!; }
wait_stop() {
    if [ -n "$WAIT_PID" ]; then kill "$WAIT_PID" 2>/dev/null; wait "$WAIT_PID" 2>/dev/null; WAIT_PID=""; fi
}
trap wait_stop EXIT

for file in "$@"; do
    if [ -f "$file" ]; then
        base="${file%.*}"
        output="${base}-ocr.pdf"
        # --skip-text laisse intactes les pages qui ont déjà du texte : inutile si ce texte est du
        # charabia (PDF imprimé dont la police n'a pas de table Unicode). On le détecte
        # (moins de 25 % de lettres et de chiffres) et on refait alors l'OCR avec --force-ocr.
        text=$(pdftotext "$file" - 2>/dev/null)
        text_len=$(printf '%s' "$text" | tr -d '[:space:]' | wc -c)
        alnum_len=$(printf '%s' "$text" | grep -o '[[:alnum:]]' | wc -l)
        ocr_flag="--skip-text"
        if [ "$text_len" -ge 20 ] && [ $((alnum_len * 100 / text_len)) -lt 25 ]; then
            ocr_flag="--force-ocr"
        fi
        wait_start "Reconnaissance de texte (OCR)" "Merci de patienter, la reconnaissance de texte est en cours sur\n$(basename "$file").\n\nCela peut prendre plusieurs minutes pour un long document.\nCette fenêtre se fermera toute seule."
        ocrmypdf --language fra $ocr_flag "$file" "$output" 2> ${XDG_RUNTIME_DIR:-/tmp}/ocr-error.log
        wait_stop
        if [ -f "$output" ]; then
            kdialog --title "OCR terminé" --passivepopup "PDF cherchable créé :\n$output" 5
        else
            kdialog --error "Échec de l'OCR sur $(basename "$file").\nDétail : ${XDG_RUNTIME_DIR:-/tmp}/ocr-error.log"
        fi
    fi
done
