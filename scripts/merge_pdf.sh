#!/bin/bash
# Fusionne plusieurs fichiers PDF sélectionnés en un seul.
# Usage : merge_pdf.sh fichier1.pdf fichier2.pdf [...]
#
# Cas particulier : 2 PDF d'une page chacun -> option « Recto/verso » (les
# deux sur une seule feuille A4, haut/bas ou côte à côte, avec rognage).
#
# Deux options (décochées par défaut : la fusion se comporte alors
# exactement comme avant) :
#  - « Normaliser en A4 » : toutes les pages sont mises au format A4 exact
#    (orientation de chaque page conservée)
#    (utile quand les PDF fusionnés ont des tailles de page différentes) ;
#  - « Compresser » : allège le PDF final (4 niveaux au choix), ignoré si
#    le résultat n'est pas plus petit.
# Ce sont les mêmes réglages Ghostscript que l'éditeur de PDF avancé.

if [ "$#" -lt 2 ]; then
    kdialog --error "Sélectionne au moins 2 fichiers PDF à fusionner."
    exit 1
fi

OUTPUT=$(kdialog --getsavefilename "$(dirname "$1")/fusion.pdf" "*.pdf" --title "Enregistrer le PDF fusionné")

if [ -z "$OUTPUT" ]; then
    exit 0
fi

# Le fichier de sortie ne doit jamais être l'un des fichiers source
# (écraserait un fichier en cours de lecture par gs, résultat
# imprévisible) - comparaison sur le chemin réel pour détecter aussi
# les cas de liens symboliques ou de chemins relatifs différents
# pointant vers le même fichier.
OUTPUT_REAL=$(realpath -m "$OUTPUT")
for src in "$@"; do
    if [ "$(realpath -m "$src")" == "$OUTPUT_REAL" ]; then
        kdialog --error "Le fichier de sortie ne peut pas être l'un des fichiers source.\n\nChoisis un autre nom ou un autre dossier."
        exit 1
    fi
done

# Cas particulier utile : 2 PDF d'une seule page chacun (recto/verso d'une
# pièce d'identité, deux pages de passeport...) -> option pour les mettre
# toutes les deux sur UNE seule page A4, comme le bouton « Combiner » de
# l'éditeur.
RV_POSSIBLE=0
if [ "$#" -eq 2 ] && command -v pdfinfo >/dev/null 2>&1; then
    P1=$(pdfinfo "$1" 2>/dev/null | awk '/^Pages:/{print $2}')
    P2=$(pdfinfo "$2" 2>/dev/null | awk '/^Pages:/{print $2}')
    if [ "$P1" = "1" ] && [ "$P2" = "1" ] && command -v pdftoppm >/dev/null 2>&1 \
       && command -v convert >/dev/null 2>&1; then
        RV_POSSIBLE=1
    fi
fi

if [ "$RV_POSSIBLE" -eq 1 ]; then
    OPTIONS=$(kdialog --title "Fusionner en PDF" --checklist "Options de la fusion (2 PDF d'une page) :" \
        rv "Recto/verso : mettre les 2 pages sur UNE seule page A4" off \
        trim "(recto/verso) Rogner le blanc autour de chaque document" on \
        a4 "Normaliser toutes les pages en A4 (portrait/paysage conservé)" off \
        compress "Compresser le PDF final (plus léger)" off)
else
    OPTIONS=$(kdialog --title "Fusionner en PDF" --checklist "Options de la fusion ($# fichiers) :" \
        a4 "Normaliser toutes les pages en A4 (portrait/paysage conservé)" off \
        compress "Compresser le PDF final (plus léger)" off)
fi
if [ $? -ne 0 ]; then
    exit 0   # fenêtre fermée / annulée
fi
A4=0; COMPRESS=0; RV=0; TRIM=0
case "$OPTIONS" in *a4*) A4=1 ;; esac
case "$OPTIONS" in *compress*) COMPRESS=1 ;; esac
case "$OPTIONS" in *rv*) RV=1 ;; esac
case "$OPTIONS" in *trim*) TRIM=1 ;; esac
[ "$RV_POSSIBLE" -eq 1 ] || RV=0

LAYOUT=stack
if [ "$RV" -eq 1 ]; then
    LAYOUT=$(kdialog --title "Recto/verso" --radiolist "Disposition des deux pages sur la feuille A4 :" \
        stack "L'une au-dessus de l'autre (haut/bas)" on \
        side "Côte à côte (gauche/droite)" off)
    if [ $? -ne 0 ] || [ -z "$LAYOUT" ]; then
        exit 0
    fi
    LAYOUT=${LAYOUT//\"/}
fi

# Niveau de compression (seulement si « Compresser » est coché)
LEVEL=moyenne
if [ "$COMPRESS" -eq 1 ]; then
    LEVEL=$(kdialog --title "Fusionner en PDF" --radiolist "Niveau de compression des images :" \
        legere   "Légère - 300 ppp, perte invisible, gain modeste" off \
        moyenne  "Moyenne - 200 ppp, texte et écriture restent nets" on \
        forte    "Forte - 150 ppp, lisible, moins fin en zoom" off \
        maximale "Maximale - 100 ppp, très léger, flou en zoom (envoi par mail)" off)
    if [ $? -ne 0 ]; then
        exit 0   # annulé
    fi
fi

LOG=$(mktemp /tmp/merge-pdf.XXXXXX.log)
WORK=$(mktemp -d /tmp/merge-pdf.XXXXXX)
trap 'rm -rf "$LOG" "$WORK"' EXIT

fail() {
    DETAIL=$(tail -n 5 "$LOG" 2>/dev/null)
    kdialog --error "Erreur lors de la fusion des PDF.\n\n$DETAIL"
    exit 1
}

# 1. Fusion (travail dans un dossier temporaire : le fichier de sortie
#    n'est écrit qu'une fois tout réussi, jamais à moitié)
CURRENT="$WORK/fusion.pdf"
if [ "$RV" -eq 1 ]; then
    # Chaque page est rastérisée (définition ~3000 px sur le grand côté,
    # entre 150 et 600 ppp), puis combinée sur une seule feuille A4.
    for i in 1 2; do
        eval "SRC=\${$i}"
        LONG=$(pdfinfo "$SRC" 2>>"$LOG" | awk '/^Page size:/{ if ($3+0>$5+0) print $3; else print $5 }')
        DPI=$(awk -v l="${LONG:-842}" 'BEGIN{ d=int(3000/(l/72)); if(d<150)d=150; if(d>600)d=600; print d }')
        pdftoppm -jpeg -jpegopt quality=95 -r "$DPI" -f 1 -l 1 -singlefile "$SRC" "$WORK/page$i" 2>>"$LOG" || fail
    done
    COMBINED="$WORK/recto-verso.jpg"
    TRIM_MODE=notrim; [ "$TRIM" -eq 1 ] && TRIM_MODE=trim
    EDITOR_PY="$(dirname "$(readlink -f "$0")")/pdf_page_picker.py"
    if [ -f "$EDITOR_PY" ] && python3 -c "import PyQt6.QtGui" 2>/dev/null; then
        QT_QPA_PLATFORM=offscreen python3 "$EDITOR_PY" --recto-verso "$COMBINED" "$LAYOUT" "$TRIM_MODE" "$WORK/page1.jpg" "$WORK/page2.jpg" 2>>"$LOG"
    else
        APPEND="-append"; [ "$LAYOUT" = "side" ] && APPEND="+append"
        PARTS=()
        for i in 1 2; do
            if [ "$TRIM" -eq 1 ]; then
                PARTS+=("(" "$WORK/page$i.jpg" -fuzz 12% -trim +repage -bordercolor white -border 40 ")")
            else
                PARTS+=("(" "$WORK/page$i.jpg" ")")
            fi
        done
        convert "${PARTS[@]}" -background white -gravity center "$APPEND" -quality 92 "$COMBINED" 2>>"$LOG"
    fi
    [ -s "$COMBINED" ] || fail
    # Feuille A4 (portrait ou paysage selon la forme), image centrée, 300 ppp max
    read -r CW CH < <(convert "$COMBINED" -format '%w %h' info: 2>>"$LOG")
    if [ "${CW:-0}" -gt "${CH:-1}" ]; then PW=3508; PH=2480; else PW=2480; PH=3508; fi
    convert "$COMBINED" -background white -alpha remove -alpha off \
        -resize "$((PW - 160))x$((PH - 160))>" -gravity center -extent "${PW}x${PH}" \
        -units PixelsPerInch -density 300 -compress jpeg -quality 92 "$CURRENT" 2>>"$LOG" || fail
    A4=0   # déjà au format A4
else
    gs -dBATCH -dNOPAUSE -q -sDEVICE=pdfwrite -sOutputFile="$CURRENT" "$@" 2>>"$LOG" || fail
fi
[ -s "$CURRENT" ] || fail

# 2. Normalisation A4 (facultative) : toutes les pages en A4 EXACT, en gardant
#    l'orientation de chaque page (portrait -> A4 portrait, paysage -> A4
#    paysage), contenu mis à l'échelle sans déformation et centré.
if [ "$A4" -eq 1 ]; then
    if command -v pdftocairo >/dev/null 2>&1 \
       && pdftocairo -pdf -paper A4 -expand "$CURRENT" "$WORK/a4.pdf" 2>>"$LOG" && [ -s "$WORK/a4.pdf" ]; then
        CURRENT="$WORK/a4.pdf"
    elif gs -o "$WORK/a4.pdf" -sDEVICE=pdfwrite -dFIXEDMEDIA -dPDFFitPage -sPAPERSIZE=a4 \
          -dNOPAUSE -dBATCH -dQUIET "$CURRENT" 2>>"$LOG" && [ -s "$WORK/a4.pdf" ]; then
        CURRENT="$WORK/a4.pdf"   # repli : les pages paysage y sont tournées en portrait
    else
        fail
    fi
fi

# 3. Compression (facultative) - conservée seulement si le fichier est plus petit
NOTE=""
if [ "$COMPRESS" -eq 1 ]; then
    SIZE_BEFORE=$(stat -c %s "$CURRENT")
    HELPER="$(dirname "$(readlink -f "$0")")/pdf_compress.py"
    if [ -f "$HELPER" ] && command -v python3 >/dev/null 2>&1; then
        # niveaux Légère/Moyenne/Forte/Maximale (définition calculée pour un A4)
        if python3 "$HELPER" "$CURRENT" "$WORK/small.pdf" "$LEVEL" >/dev/null 2>>"$LOG" \
           && [ -s "$WORK/small.pdf" ]; then
            SIZE_AFTER=$(stat -c %s "$WORK/small.pdf")
            CURRENT="$WORK/small.pdf"
            NOTE="\nCompression $LEVEL : $((SIZE_BEFORE / 1024)) Ko → $((SIZE_AFTER / 1024)) Ko"
        else
            NOTE="\nCompression sans effet (document déjà léger) : version d'origine conservée."
        fi
    elif gs -sDEVICE=pdfwrite -dCompatibilityLevel=1.4 -dPDFSETTINGS=/ebook \
          -dNOPAUSE -dBATCH -dQUIET -sOutputFile="$WORK/small.pdf" "$CURRENT" 2>>"$LOG" \
       && [ -s "$WORK/small.pdf" ]; then
        SIZE_AFTER=$(stat -c %s "$WORK/small.pdf")
        if [ "$SIZE_AFTER" -lt "$SIZE_BEFORE" ]; then
            CURRENT="$WORK/small.pdf"
            NOTE="\nTaille : $((SIZE_BEFORE / 1024)) Ko → $((SIZE_AFTER / 1024)) Ko"
        else
            NOTE="\nCompression sans effet (document déjà léger) : version d'origine conservée."
        fi
    else
        NOTE="\nCompression impossible : version non compressée conservée."
    fi
fi

# 4. Mise en place du résultat
cp -f "$CURRENT" "$OUTPUT" || { echo "Impossible d'écrire $OUTPUT" >> "$LOG"; fail; }

kdialog --title "Fusion PDF" --passivepopup "PDF fusionné créé :\n$OUTPUT$NOTE" 5
