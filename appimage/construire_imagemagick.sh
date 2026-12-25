#!/bin/bash
# Compile l'ImageMagick embarqué dans l'AppImage, avec les seuls formats d'image utiles à l'éditeur (JPEG, PNG, TIFF, WebP et
# les formats intégrés). Le paquet d'Ubuntu ne reçoit pas les corrections de sécurité publiées par le projet ImageMagick.
# Usage : bash construire_imagemagick.sh DOSSIER_SORTIE   (reprendre la dernière version publiée à chaque nouvelle AppImage)
# Paquets nécessaires : git, gcc, make, pkg-config, libjpeg-dev, libpng-dev, libtiff-dev, libwebp-dev, liblcms2-dev,
# libfreetype-dev, libfontconfig-dev
set -euo pipefail
VERSION="7.1.2-38"
COMMIT="66f4398441a0cdc08324962a98b0c472f7df0cee"
SORTIE="$(mkdir -p "$1" && cd "$1" && pwd)"
TRAVAIL="$(mktemp -d)"
trap 'rm -rf "${TRAVAIL:?}"' EXIT
git clone --quiet --depth 1 --branch "$VERSION" https://github.com/ImageMagick/ImageMagick "$TRAVAIL/source"
cd "$TRAVAIL/source"
[ "$(git rev-parse HEAD)" = "$COMMIT" ] || { echo "ERREUR : le code reçu n'est pas celui attendu." >&2; exit 1; }
CFLAGS="-O3" ./configure --quiet --prefix=/usr --disable-hdri --disable-static --enable-shared --disable-docs \
    --without-modules --without-perl --without-x --without-magick-plus-plus --without-gslib --without-djvu \
    --without-openexr --without-raqm --without-pango --without-rsvg --without-wmf --without-xml --without-jbig \
    --without-jxl --without-fftw --without-lqr --without-raw --without-uhdr --without-zip --without-heic \
    --without-openjp2 --without-lzma --without-bzlib --without-zstd
make -s -j"$(nproc)"
make -s install DESTDIR="$SORTIE"
