#!/bin/bash
# Convertit les fichiers sélectionnés en PDF, à côté de l'original :
#  - documents (docx, odt, txt) avec LibreOffice ;
#  - images (jpg, png) avec ImageMagick ;
#  - pages HTML avec WeasyPrint (A4 paysage, pour les rapports larges).
# Un fichier sans extension (ou à l'extension inconnue) est reconnu par son contenu.
# Usage : convert_to_pdf.sh fichier1 [fichier2 ...]
created=()      # PDF créés (noms)
failed_names=() # fichiers dont la conversion a échoué
unsupported=()  # fichiers de type non pris en charge

# Type d'un fichier : son extension si elle est connue, sinon son contenu (un export sans « .html », par exemple).
file_kind() {
    local f="$1" name ext mime
    name="$(basename "$f")"
    ext=""
    case "$name" in *.*) ext="${name##*.}"; ext="${ext,,}" ;; esac
    case "$ext" in
        docx|odt|txt|jpg|jpeg|png|html|htm) echo "$ext"; return ;;
    esac
    mime="$(file -b --mime-type -- "$f" 2>/dev/null)"
    case "$mime" in
        text/html|application/xhtml+xml) echo html ;;
        application/vnd.openxmlformats-officedocument.wordprocessingml.document) echo docx ;;
        application/vnd.oasis.opendocument.text) echo odt ;;
        text/plain) [ -z "$ext" ] && echo txt || echo "?" ;;
        image/jpeg) echo jpg ;;
        image/png) echo png ;;
        *) echo "?" ;;
    esac
}

for file in "$@"; do
    dir="$(dirname "$file")"
    name="$(basename "$file")"
    case "$name" in *.*) stem="${name%.*}" ;; *) stem="$name" ;; esac
    out="$dir/$stem.pdf"
    kind="$(file_kind "$file")"
    case "$kind" in
        docx|odt|txt)
            # LibreOffice a besoin d'une extension : on convertit une copie nommée correctement.
            work="$(mktemp -d)"
            cp -- "$file" "$work/$stem.$kind"
            libreoffice --headless --convert-to pdf "$work/$stem.$kind" --outdir "$work" >/dev/null 2>&1
            if [ -s "$work/$stem.pdf" ]; then
                mv -f -- "$work/$stem.pdf" "$out"
                created+=("$stem.pdf")
            else
                failed_names+=("$name")
            fi
            rm -rf "$work"
            ;;
        jpg|jpeg|png)
            if magick "$file" "$out"; then created+=("$stem.pdf"); else failed_names+=("$name"); fi
            ;;
        html|htm)
            tmpfile=$(mktemp --suffix=.html)
            cp "$file" "$tmpfile"
            STYLE_FILE=$(mktemp --suffix=.css.html)
            cat > "$STYLE_FILE" << 'EOF'
<style>
@page { size: A4 landscape; margin: 10mm; }
body { font-size: 14px; }
table { width: 100%; }
</style>
EOF
            if grep -qi '</head>' "$tmpfile"; then
                # Insère juste avant la fermeture de <head> - le bon
                # endroit standard pour une feuille de style, plutôt
                # que de l'ajouter après la fin du document.
                # Les chemins sont passés en arguments (sys.argv), jamais
                # collés dans le code Python.
                python3 -c '
import re, sys
page, css = sys.argv[1], sys.argv[2]
content = open(page, encoding="utf-8").read()
style = open(css, encoding="utf-8").read()
content = re.sub(r"(?i)</head>", lambda m: style + m.group(0), content, count=1)
open(page, "w", encoding="utf-8").write(content)
' "$tmpfile" "$STYLE_FILE"
            else
                # Pas de <head> trouvé dans ce fichier - on garde
                # l'ancien comportement (ajout en fin de fichier),
                # que WeasyPrint accepte quand même.
                cat "$STYLE_FILE" >> "$tmpfile"
            fi
            rm -f "$STYLE_FILE"
            if weasyprint "$tmpfile" "$out"; then created+=("$stem.pdf"); else failed_names+=("$name"); fi
            rm "$tmpfile"
            ;;
        *)
            unsupported+=("$name")
            ;;
    esac
done

if [ "${#unsupported[@]}" -gt 0 ]; then
    list="$(printf '%s\n' "${unsupported[@]}")"
    kdialog --error "Type de fichier non pris en charge (conversion en PDF) :\n$list"
fi
if [ "${#failed_names[@]}" -gt 0 ]; then
    list="$(printf '%s\n' "${failed_names[@]}")"
    kdialog --error "La conversion a échoué pour :\n$list"
fi
# Message de fin : seulement ce qui a vraiment été créé.
if [ "${#created[@]}" -eq 1 ]; then
    kdialog --title "Conversion" --passivepopup "PDF créé : ${created[0]}" 4
elif [ "${#created[@]}" -gt 1 ]; then
    kdialog --title "Conversion" --passivepopup "${#created[@]} PDF créés" 4
fi
[ "${#failed_names[@]}" -eq 0 ] && [ "${#unsupported[@]}" -eq 0 ]
