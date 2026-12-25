# Construction de l'AppImage de l'Éditeur de PDF avancé (branche editeur-pdf-avance)

État : le dossier AppDir/ contient l'application (scripts, icône, .desktop, AppRun, mode d'emploi).
Reste à y mettre : un Python autonome + PyQt6 + PyMuPDF, les outils (Tesseract et ses langues, Poppler, qpdf, Ghostscript, ImageMagick),
ImageMagick est compilé à part, avec `bash construire_imagemagick.sh outils/imagemagick`, et ses règles de sécurité sont dans
`imagemagick-policy.xml`. Il reste ensuite à empaqueter avec appimagetool (programme à télécharger depuis GitHub : AppImage/appimagetool).
