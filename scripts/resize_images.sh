#!/bin/bash
# Redimensionne les images sélectionnées à une largeur maximale (800, 1280,
# 1920 px ou valeur personnalisée). Une image plus petite n'est jamais agrandie.
# Le résultat est créé à côté de l'original : nom-redimensionne.ext
# Usage : resize_images.sh image1 [image2 ...]
CHOICE=$(kdialog --title "Redimensionner les images" --radiolist \
"Choisissez une taille cible (largeur maximale) :" \
petit "Petit - 800px (email)" off \
moyen "Moyen - 1280px (partage web)" on \
grand "Grand - 1920px (Full HD)" off \
perso "Personnalisé..." off)
if [ -z "$CHOICE" ]; then
    exit 0
fi
case "$CHOICE" in
    petit) WIDTH=800 ;;
    moyen) WIDTH=1280 ;;
    grand) WIDTH=1920 ;;
    perso)
        while true; do
            WIDTH=$(kdialog --inputbox "Largeur maximale souhaitée (en pixels) :" "1920")
            if [ -z "$WIDTH" ]; then
                exit 0
            fi
            if [[ "$WIDTH" =~ ^[0-9]+$ ]] && [ "$WIDTH" -gt 0 ]; then
                break
            fi
            kdialog --error "Largeur invalide : \"$WIDTH\".\nEntre un nombre entier positif (ex : 1920)."
        done
        ;;
esac
for file in "$@"; do
    if [ -f "$file" ]; then
        base="${file%.*}"
        ext="${file##*.}"
        output="${base}-redimensionne.${ext}"
        magick "$file" -resize "${WIDTH}x${WIDTH}>" "$output"
    fi
done
kdialog --title "Redimensionnement" --passivepopup "Images redimensionnées (largeur max ${WIDTH}px)" 4
