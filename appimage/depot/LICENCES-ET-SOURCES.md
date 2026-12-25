# Licences et sources / Licenses and sources

Français d'abord, English below.

## Français

**L'Éditeur de PDF avancé** est un logiciel libre, publié sous licence **GNU GPL version 3** (fichier `LICENSE`). Son code source est celui du dépôt GitHub du projet : <https://github.com/Joffrey-Libre/Editeur-PDF-avance>.

L'AppImage embarque aussi des logiciels libres d'autres auteurs, chacun sous sa propre licence. Tous sont compatibles avec la GPL version 3.

| Composant | Version | Licence |
|---|---|---|
| Python | 3.13 | Licence PSF |
| PyQt6 | 6.12.2 | GPL v3 |
| Qt (bibliothèques fournies avec PyQt6) | 6.12.1 | LGPL v3 |
| PyMuPDF | 2.3 | AGPL v3 (licence double, version AGPL utilisée) |
| pikepdf | 10.19 | MPL 2.0 |
| OCRmyPDF | 17.16 | MPL 2.0 |
| pypdfium2 | 5.16 | BSD-3-Clause et Apache 2.0 |
| Pillow | 13.0 | MIT-CMU |
| Ghostscript | 10.02.1 | AGPL v3 ou ultérieure |
| Poppler (pdftotext, pdftoppm…) | 24.02 | GPL v2 ou v3 |
| qpdf | 11.9 | Apache 2.0 |
| ImageMagick | 7.1.2-38 | Licence ImageMagick |
| Tesseract | 5.3.4 | Apache 2.0 |
| Leptonica | 1.82 | Licence Leptonica (de type BSD) |
| Données de langues de Tesseract | 4.1.0 | Apache 2.0 |

Les autres bibliothèques Python embarquées (cryptography, lxml, pydantic, fontTools, img2pdf, pdfminer.six, psutil, Pygments…) sont chacune sous leur propre licence libre ; le détail se lit dans la fiche de chaque paquet sur <https://pypi.org>.

### Où trouver les sources

- **Ghostscript, Poppler, qpdf, Tesseract, Leptonica et les données de langues** viennent des paquets d'Ubuntu 24.04 (« noble »). Leurs sources sont dans les archives d'Ubuntu : <https://archive.ubuntu.com/ubuntu/pool/> (recherche par nom de paquet source : <https://packages.ubuntu.com/source/noble/>).
- **ImageMagick** : compilé sans modification à partir de <https://github.com/ImageMagick/ImageMagick> (étiquette 7.1.2-38), avec le script `construire_imagemagick.sh` du dépôt.
- **Python** : <https://www.python.org/downloads/source/>.
- **Les bibliothèques Python** (PyQt6, PyMuPDF, pikepdf, OCRmyPDF, pypdfium2, Pillow…) : sur <https://pypi.org>, qui renvoie au dépôt de chaque projet.
- **Si vous ne trouvez pas le source d'un composant**, demandez-le dans un ticket du dépôt du projet : il sera mis à disposition.

LibreOffice, SANE et CUPS ne sont **pas** inclus : l'assistant du premier lancement peut les installer depuis les dépôts de votre distribution.

Ce logiciel est distribué dans l'espoir qu'il soit utile, mais **sans aucune garantie**.

## English

**Advanced PDF Editor** is free software, released under the **GNU GPL version 3** (file `LICENSE`). Its source code is the project's GitHub repository: <https://github.com/Joffrey-Libre/Editeur-PDF-avance>.

The AppImage also bundles free software by other authors, each under its own license. All of them are compatible with the GPL version 3.

| Component | Version | License |
|---|---|---|
| Python | 3.13 | PSF License |
| PyQt6 | 6.12.2 | GPL v3 |
| Qt (libraries shipped with PyQt6) | 6.12.1 | LGPL v3 |
| PyMuPDF | 2.3 | AGPL v3 (dual license, the AGPL version is used) |
| pikepdf | 10.19 | MPL 2.0 |
| OCRmyPDF | 17.16 | MPL 2.0 |
| pypdfium2 | 5.16 | BSD-3-Clause and Apache 2.0 |
| Pillow | 13.0 | MIT-CMU |
| Ghostscript | 10.02.1 | AGPL v3 or later |
| Poppler (pdftotext, pdftoppm…) | 24.02 | GPL v2 or v3 |
| qpdf | 11.9 | Apache 2.0 |
| ImageMagick | 7.1.2-38 | ImageMagick License |
| Tesseract | 5.3.4 | Apache 2.0 |
| Leptonica | 1.82 | Leptonica license (BSD-like) |
| Tesseract language data | 4.1.0 | Apache 2.0 |

The other bundled Python libraries (cryptography, lxml, pydantic, fontTools, img2pdf, pdfminer.six, psutil, Pygments…) are each under their own free license; the details are on each package's page on <https://pypi.org>.

### Where to find the sources

- **Ghostscript, Poppler, qpdf, Tesseract, Leptonica and the language data** come from Ubuntu 24.04 ("noble") packages. Their sources are in the Ubuntu archive: <https://archive.ubuntu.com/ubuntu/pool/> (search by source package name: <https://packages.ubuntu.com/source/noble/>).
- **ImageMagick**: built without changes from <https://github.com/ImageMagick/ImageMagick> (tag 7.1.2-38), with the `construire_imagemagick.sh` script of the repository.
- **Python**: <https://www.python.org/downloads/source/>.
- **The Python libraries** (PyQt6, PyMuPDF, pikepdf, OCRmyPDF, pypdfium2, Pillow…): on <https://pypi.org>, which links to each project's repository.
- **If you cannot find the source of a component**, ask for it in an issue on the project's repository: it will be made available.

LibreOffice, SANE and CUPS are **not** included: the first-launch assistant can install them from your distribution's repositories.

This software is distributed in the hope that it will be useful, but **without any warranty**.
