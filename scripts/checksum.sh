#!/bin/bash
# Empreintes de fichiers (MD5, SHA-1, SHA-256, SHA-512).
# Usage : checksum.sh generate fichier1 [fichier2 ...]
#           -> calcule l'empreinte et l'enregistre dans fichier.sha256 (etc.) à côté
#         checksum.sh verify fichier
#           -> compare avec une empreinte collée (l'algorithme est reconnu à sa longueur)
action="$1"
shift

if [ -z "$action" ]; then
    kdialog --error "Aucune action spécifiée."
    exit 1
fi

case "$action" in

    generate)
        ALGO=$(kdialog --title "Générer une empreinte" --radiolist \
            "Choisissez l'algorithme :" \
            sha256 "SHA-256 (recommandé)" on \
            sha1 "SHA-1" off \
            md5 "MD5 (rapide, moins sûr)" off \
            sha512 "SHA-512 (le plus robuste)" off)

        if [ -z "$ALGO" ]; then
            exit 0
        fi

        RESULT=""
        SKIPPED=""
        for file in "$@"; do
            if [ -f "$file" ]; then
                CHECKSUM_FILE="${file}.${ALGO}"
                if [ -e "$CHECKSUM_FILE" ]; then
                    SKIPPED+="$(basename "$file")\n"
                    continue
                fi
                HASH=$("${ALGO}sum" "$file" | cut -d' ' -f1)
                echo "$HASH  $(basename "$file")" > "$CHECKSUM_FILE"
                RESULT+="$(basename "$file") :\n$HASH\n\n"
            fi
        done

        if [ -n "$SKIPPED" ]; then
            RESULT+="Ignoré(s) - fichier .${ALGO} déjà présent :\n${SKIPPED}\n"
        fi

        kdialog --title "Empreinte ${ALGO^^} générée" --msgbox "${RESULT}(Sauvegardée aussi dans un fichier .${ALGO} à côté de chaque fichier)"
        ;;

    verify)
        if [ "$#" -ne 1 ]; then
            kdialog --error "Sélectionne un seul fichier à la fois pour la vérification."
            exit 1
        fi
        file="$1"

        EXPECTED=$(kdialog --title "Vérifier une empreinte" --inputbox "Collez ici l'empreinte attendue (MD5, SHA-1, SHA-256 ou SHA-512) :")
        if [ -z "$EXPECTED" ]; then
            exit 0
        fi

        EXPECTED=$(echo "$EXPECTED" | tr -d '[:space:]' | tr '[:upper:]' '[:lower:]')
        LEN=${#EXPECTED}

        case "$LEN" in
            32)  ALGO="md5" ;;
            40)  ALGO="sha1" ;;
            64)  ALGO="sha256" ;;
            128) ALGO="sha512" ;;
            *)
                kdialog --error "Longueur d'empreinte non reconnue ($LEN caractères).\nVérifiez que vous avez bien copié l'empreinte complète, sans texte en plus."
                exit 1
                ;;
        esac

        ACTUAL=$("${ALGO}sum" "$file" | cut -d' ' -f1)

        if [ "$ACTUAL" == "$EXPECTED" ]; then
            kdialog --title "Vérification réussie" --msgbox "Le fichier correspond exactement.\n\nAlgorithme détecté : ${ALGO^^}\nEmpreinte : $ACTUAL"
        else
            kdialog --title "Vérification échouée" --msgbox "Le fichier NE correspond PAS.\n\nAlgorithme détecté : ${ALGO^^}\nAttendue : $EXPECTED\nObtenue  : $ACTUAL"
        fi
        ;;

    *)
        kdialog --error "Action inconnue : $action"
        exit 1
        ;;
esac
