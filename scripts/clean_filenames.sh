#!/bin/bash
# Nettoie les noms des fichiers sélectionnés : supprime les accents,
# remplace les espaces par des tirets, retire les caractères spéciaux
# problématiques. Ne touche jamais à la casse (majuscules/minuscules
# conservées telles quelles).
# Usage : clean_filenames.sh fichier1 [fichier2 ...]

if [ "$#" -eq 0 ]; then
    kdialog --error "Aucun fichier sélectionné."
    exit 1
fi

clean_name() {
    local name="$1"
    local is_dir="$2"
    local base ext
    if [ "$is_dir" == "1" ]; then
        # Un dossier n'a pas d'extension au sens propre - un point
        # dans son nom en fait partie intégrante, on nettoie donc le
        # nom complet plutôt que d'en préserver la fin telle quelle.
        base="$name"
        ext=""
    else
        # Sépare le nom et l'extension pour ne pas toucher à cette dernière
        base="${name%.*}"
        ext="${name##*.}"
        if [ "$base" == "$name" ]; then
            ext=""
        else
            ext=".$ext"
        fi
    fi

    # Supprime les accents (table de correspondance explicite, fiable
    # indépendamment de la configuration régionale du système — on force
    # une locale UTF-8 pour que sed traite bien chaque caractère accentué
    # comme une seule unité, pas comme plusieurs octets)
    base=$(LC_ALL=C.utf8 sed \
        -e 'y/àáâãäåāăą/aaaaaaaaa/' \
        -e 'y/èéêëēĕėęě/eeeeeeeee/' \
        -e 'y/ìíîïĩīĭįı/iiiiiiiii/' \
        -e 'y/òóôõöøōŏő/ooooooooo/' \
        -e 'y/ùúûüũūŭůűų/uuuuuuuuuu/' \
        -e 'y/çćĉċč/ccccc/' \
        -e 'y/ñńņňŉ/nnnnn/' \
        -e 'y/ýÿŷ/yyy/' \
        -e 'y/ÀÁÂÃÄÅĀĂĄ/AAAAAAAAA/' \
        -e 'y/ÈÉÊËĒĔĖĘĚ/EEEEEEEEE/' \
        -e 'y/ÌÍÎÏĨĪĬĮİ/IIIIIIIII/' \
        -e 'y/ÒÓÔÕÖØŌŎŐ/OOOOOOOOO/' \
        -e 'y/ÙÚÛÜŨŪŬŮŰŲ/UUUUUUUUUU/' \
        -e 'y/ÇĆĈĊČ/CCCCC/' \
        -e 'y/ÑŃŅŇ/NNNN/' \
        -e 'y/ÝŸŶ/YYY/' <<< "$base" 2>/dev/null)

    # Remplace espaces et underscores par des tirets
    base=$(echo "$base" | tr ' _' '--')

    # Retire tout ce qui n'est pas lettre/chiffre/tiret/point
    base=$(echo "$base" | sed 's/[^a-zA-Z0-9.-]//g')

    # Réduit les tirets multiples consécutifs à un seul
    base=$(echo "$base" | sed 's/-\{2,\}/-/g')

    # Retire les tirets en début/fin de nom
    base=$(echo "$base" | sed 's/^-*//;s/-*$//')

    echo "${base}${ext}"
}

RENAME_LIST=""
COUNT=0

for filepath in "$@"; do
    [ -e "$filepath" ] || continue
    dir=$(dirname "$filepath")
    oldname=$(basename "$filepath")
    if [ -d "$filepath" ]; then
        newname=$(clean_name "$oldname" "1")
    else
        newname=$(clean_name "$oldname" "")
    fi

    if [ "$oldname" != "$newname" ] && [ -n "$newname" ]; then
        RENAME_LIST+="$oldname → $newname\n"
        COUNT=$((COUNT + 1))
    fi
done

if [ "$COUNT" -eq 0 ]; then
    kdialog --msgbox "Aucun nom à nettoyer : tous les fichiers sélectionnés ont déjà un nom propre."
    exit 0
fi

if ! kdialog --title "Confirmer le nettoyage" --yesno \
"$COUNT fichier(s) vont être renommés ainsi :

$(echo -e "$RENAME_LIST")

Continuer ?"; then
    exit 0
fi

RENAMED=0
ERRORS=""

for filepath in "$@"; do
    [ -e "$filepath" ] || continue
    dir=$(dirname "$filepath")
    oldname=$(basename "$filepath")
    if [ -d "$filepath" ]; then
        newname=$(clean_name "$oldname" "1")
    else
        newname=$(clean_name "$oldname" "")
    fi

    if [ "$oldname" != "$newname" ] && [ -n "$newname" ]; then
        newpath="$dir/$newname"
        if [ -e "$newpath" ]; then
            ERRORS+="$oldname : un fichier '$newname' existe déjà, ignoré.\n"
            continue
        fi
        if mv "$filepath" "$newpath" 2>/dev/null; then
            RENAMED=$((RENAMED + 1))
        else
            ERRORS+="$oldname : échec du renommage.\n"
        fi
    fi
done

if [ -n "$ERRORS" ]; then
    kdialog --title "Nettoyage terminé (avec avertissements)" --msgbox \
"$RENAMED fichier(s) renommé(s) avec succès.

Avertissements :
$(echo -e "$ERRORS")"
else
    kdialog --title "Nettoyage terminé" --msgbox "$RENAMED fichier(s) renommé(s) avec succès."
fi
