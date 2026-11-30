#!/bin/bash
# Convertit les images sélectionnées dans un autre format (PNG, JPG, WEBP, ICO...).
# Usage : convert_image.sh FORMAT fichier1 [fichier2 ...]   (ex. convert_image.sh png photo.jpg)
#  - vers ICO : image réduite à 256 x 256 (taille maximale d'une icône) ;
#  - depuis ICO : on garde la plus grande des images contenues dans l'icône.
# Le fichier converti est créé à côté de l'original (même nom, nouvelle extension).
target="$1"
shift
if [ -z "$target" ]; then
    kdialog --error "Aucun format cible spécifié."
    exit 1
fi
failed=""
for file in "$@"; do
    if [ -f "$file" ]; then
        newname="${file%.*}.${target}"
        src_ext="${file##*.}"
        src_ext="${src_ext,,}"
        if [ "$target" == "ico" ]; then
            magick "$file" -resize 256x256 "$newname"
        elif [ "$src_ext" == "ico" ]; then
            best_index=0
            best_area=0
            while IFS=: read -r idx wh; do
                w="${wh%x*}"
                h="${wh#*x}"
                area=$((w * h))
                if [ "$area" -gt "$best_area" ]; then
                    best_area=$area
                    best_index="$idx"
                fi
            done < <(magick identify -format "%p:%wx%h\n" "$file")
            magick "${file}[$best_index]" -resize '256x256>' "$newname"
        else
            magick "$file" "$newname"
        fi
        [ -s "$newname" ] || failed+="$(basename "$file")\n"
    fi
done
if [ -n "$failed" ]; then
    kdialog --error "La conversion en .$target a échoué pour :\n$failed"
else
    kdialog --title "Conversion" --passivepopup "Conversion en .$target terminée" 3
fi
