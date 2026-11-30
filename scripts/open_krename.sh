#!/bin/bash
# Ouvre KRename directement avec les fichiers sélectionnés dans
# Dolphin, sans avoir à les re-choisir manuellement dans l'appli.
# Usage : open_krename.sh fichier1 [fichier2 ...]

if ! command -v krename &> /dev/null; then
    kdialog --title "KRename non installé" --error \
"KRename n'est pas installé sur ce système.

Installe le paquet « krename » avec le gestionnaire de logiciels
de votre distribution (ou relance install.sh), puis réessaie."
    exit 1
fi

krename "$@" &
disown
