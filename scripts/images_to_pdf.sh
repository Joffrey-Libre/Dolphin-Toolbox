#!/bin/bash
# Combine plusieurs images sélectionnées en un seul PDF multi-pages
# (une image = une page), dans l'ordre de sélection.
# Usage : images_to_pdf.sh image1.jpg image2.png [...]
#
# - Les photos de téléphone sont redressées d'après leur orientation EXIF
#   (sinon elles se retrouvaient couchées dans le PDF).
# - La taille réelle de chaque page est calculée d'après la résolution de
#   l'image (ou 150 ppp à défaut d'information fiable) : plus de pages
#   « géantes » quand l'image porte une résolution de 96 ppp.
# - Case « Mettre toutes les pages au format A4 » (cochée par défaut) :
#   chaque image est placée entière et centrée sur une page A4 (portrait
#   ou paysage selon l'image), sur fond blanc, sans jamais être agrandie.

if [ "$#" -lt 2 ]; then
    kdialog --error "Sélectionne au moins 2 images à combiner."
    exit 1
fi

OUTPUT=$(kdialog --getsavefilename "$(dirname "$1")/document.pdf" "*.pdf" --title "Enregistrer le PDF combiné")

if [ -z "$OUTPUT" ]; then
    exit 0
fi

# Le fichier de sortie ne doit jamais être l'une des images source
OUTPUT_REAL=$(realpath -m "$OUTPUT")
for src in "$@"; do
    if [ "$(realpath -m "$src")" == "$OUTPUT_REAL" ]; then
        kdialog --error "Le fichier de sortie ne peut pas être l'une des images source.\n\nChoisis un autre nom ou un autre dossier."
        exit 1
    fi
done

N_IMAGES=$#
if [ "$N_IMAGES" -eq 2 ]; then
    # Cas particulier utile : le recto et le verso d'une pièce d'identité ou
    # d'un chèque, à mettre sur UNE seule feuille.
    OPTIONS=$(kdialog --title "Combiner en 1 seul PDF" --checklist "Options du PDF (2 images) :" \
        a4 "Mettre la page au format A4 (image centrée sur fond blanc)" on \
        rv "Recto/verso : mettre les 2 images sur UNE seule page" off \
        trim "(recto/verso) Rogner le blanc autour de chaque document" on)
else
    OPTIONS=$(kdialog --title "Combiner en 1 seul PDF" --checklist "Options du PDF ($# images) :" \
        a4 "Mettre toutes les pages au format A4 (image centrée sur fond blanc)" on)
fi
if [ $? -ne 0 ]; then
    exit 0   # fenêtre fermée / annulée
fi
A4=0; RV=0; TRIM=0
case "$OPTIONS" in *a4*) A4=1 ;; esac
[ "$N_IMAGES" -eq 2 ] && case "$OPTIONS" in *rv*) RV=1 ;; esac
[ "$RV" -eq 1 ] && case "$OPTIONS" in *trim*) TRIM=1 ;; esac

LOG=$(mktemp /tmp/images-to-pdf.XXXXXX.log)
WORK=$(mktemp -d /tmp/images-to-pdf.XXXXXX)
trap 'rm -rf "$LOG" "$WORK"' EXIT

if [ "$RV" -eq 1 ]; then
    LAYOUT=$(kdialog --title "Recto/verso" --radiolist "Disposition des deux images sur la page :" \
        stack "L'une au-dessus de l'autre (haut/bas)" on \
        side "Côte à côte (gauche/droite)" off)
    if [ $? -ne 0 ] || [ -z "$LAYOUT" ]; then
        exit 0
    fi
    LAYOUT=${LAYOUT//\"/}
    COMBINED="$WORK/recto-verso.jpg"
    TRIM_MODE=notrim; [ "$TRIM" -eq 1 ] && TRIM_MODE=trim
    EDITOR_PY="$(dirname "$(readlink -f "$0")")/pdf_page_picker.py"
    # Même rognage que le bouton « Combiner » de l'éditeur (si l'éditeur et
    # PyQt6 sont installés) ; sinon, rognage plus simple avec ImageMagick.
    if [ -f "$EDITOR_PY" ] && python3 -c "import PyQt6.QtGui" 2>/dev/null; then
        QT_QPA_PLATFORM=offscreen python3 "$EDITOR_PY" --recto-verso "$COMBINED" "$LAYOUT" "$TRIM_MODE" "$1" "$2" 2>>"$LOG"
    else
        APPEND="-append"; [ "$LAYOUT" = "side" ] && APPEND="+append"
        PARTS=()
        for src in "$1" "$2"; do
            if [ "$TRIM" -eq 1 ]; then
                PARTS+=("(" "${src}[0]" -auto-orient -background white -alpha remove -alpha off \
                        -fuzz 12% -trim +repage -bordercolor white -border 40 ")")
            else
                PARTS+=("(" "${src}[0]" -auto-orient -background white -alpha remove -alpha off ")")
            fi
        done
        convert "${PARTS[@]}" -background white -gravity center "$APPEND" -quality 92 "$COMBINED" 2>>"$LOG"
    fi
    if [ $? -ne 0 ] || [ ! -s "$COMBINED" ]; then
        DETAIL=$(tail -n 5 "$LOG" 2>/dev/null)
        kdialog --error "Impossible de combiner le recto et le verso.\n\n$DETAIL"
        exit 1
    fi
    set -- "$COMBINED"
fi

MAX_PPP=300      # au-delà, l'image est réduite (un PDF à 600 ppp serait inutilement lourd)
DEFAULT_PPP=150  # résolution supposée quand l'image n'en indique pas de fiable

ARGS=(-limit memory 1GiB -limit map 2GiB)
COUNT=0

for f in "$@"; do
    COUNT=$((COUNT + 1))

    # Taille en pixels APRÈS redressement EXIF (1re image seulement pour les GIF animés)
    SIZE=$(convert "${f}[0]" -auto-orient -format '%w %h' info: 2>>"$LOG")
    W=${SIZE% *}
    H=${SIZE#* }
    if ! [[ "$W" =~ ^[0-9]+$ && "$H" =~ ^[0-9]+$ ]] || [ "$W" -lt 1 ] || [ "$H" -lt 1 ]; then
        kdialog --error "Impossible de lire l'image :\n$f"
        exit 1
    fi

    # Résolution annoncée par l'image, en pixels par pouce
    read -r RES UNIT < <(convert "${f}[0]" -format '%x %U' info: 2>/dev/null)
    case "$UNIT" in
        PixelsPerCentimeter) RES=$(awk -v r="${RES:-0}" 'BEGIN { printf "%d", r * 2.54 + 0.5 }') ;;
        PixelsPerInch)       RES=${RES%%.*} ;;
        *)                   RES=0 ;;
    esac
    if ! [[ "$RES" =~ ^[0-9]+$ ]] || [ "$RES" -le 72 ] || [ "$RES" -gt 1200 ]; then
        RES=$DEFAULT_PPP
    fi

    ARGS+=("(" "${f}[0]" -auto-orient -background white -alpha remove -alpha off)

    if [ "$A4" -eq 1 ]; then
        # Densité telle que l'image tienne entière sur l'A4 (fit), plafonnée
        # à MAX_PPP ; le canevas A4 est ensuite posé autour de l'image.
        read -r DENS CW CH < <(awk -v w="$W" -v h="$H" -v max="$MAX_PPP" 'BEGIN {
            if (w > h) { pw = 11.693; ph = 8.2677 } else { pw = 8.2677; ph = 11.693 }
            fw = w / pw; fh = h / ph
            fit = (fw < fh) ? fw : fh
            d = (fit < max) ? fit : max
            if (d < 1) d = 1
            printf "%.4f %d %d\n", d, int(pw * d + 0.5), int(ph * d + 0.5)
        }')
        # Réduction éventuelle (seulement si > MAX_PPP) puis centrage sur fond blanc
        ARGS+=(-resize "${CW}x${CH}>" -gravity center -background white -extent "${CW}x${CH}")
        PPP=$DENS
    else
        PPP=$RES
    fi
    # « -set » agit sur CETTE image seulement (les réglages -density/-compress
    # simples, eux, valent pour toute la commande : la dernière image
    # imposait sa résolution à toutes les autres).
    ARGS+=(-set units PixelsPerInch -set density "${PPP}x${PPP}")

    case "${f,,}" in
        *.png|*.gif|*.bmp) ARGS+=(-set compression Zip) ;;
        *)                 ARGS+=(-set compression JPEG -set quality 92) ;;
    esac
    ARGS+=(")")
done

convert "${ARGS[@]}" -adjoin "$OUTPUT" 2>>"$LOG"
STATUS=$?

if [ $STATUS -eq 0 ] && [ -s "$OUTPUT" ]; then
    if [ "$RV" -eq 1 ]; then MSG="PDF créé (recto/verso sur 1 page) :"; else MSG="PDF créé ($COUNT image(s)) :"; fi
    kdialog --title "Images combinées" --passivepopup "$MSG\n$OUTPUT" 5
else
    DETAIL=$(tail -n 5 "$LOG" 2>/dev/null)
    kdialog --error "Erreur lors de la combinaison des images.\n\n$DETAIL"
    exit 1
fi
