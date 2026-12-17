"""Images de la fenêtre « Boîte à outils Dolphin » de l'AppImage (carrousel), en français et en anglais.

Uniquement de vraies captures, aucune image redessinée :
- menus du clic droit de Dolphin : captures de l'auteur (docs/sources_boite/, extraits déjà recadrés),
  reprises telles quelles en français et en anglais (exemples réels) ;
- assistant IA, extraction de CD, installeur : captures du mode d'emploi de la Boîte à outils (haut de la fenêtre,
  pour rester lisible à la taille du carrousel).
Usage :
    python3 appimage/docs/captures_boite_outils.py <dossier docs de la Boîte à outils> <dossier de sortie>"""
import os
import shutil
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt6.QtCore import QRect, Qt
from PyQt6.QtGui import QGuiApplication, QImage

ICI = os.path.dirname(os.path.abspath(__file__))
SOURCES = os.path.join(ICI, "sources_boite")
# capture du mode d'emploi -> (image du carrousel, hauteur gardée en haut de la fenêtre ; 0 = tout)
REPRISES = (("21-resume-ia", "boite-ia", 440), ("45-extraction-cd", "boite-cd", 380),
            ("48-installeur-sans-lecteur", "boite-installeur", 0))


def menus(sortie):
    for nom in ("boite-menu-pdf", "boite-menu-image"):
        for langue in ("fr", "en"):
            shutil.copyfile(os.path.join(SOURCES, nom + ".jpg"), os.path.join(sortie, f"{nom}-{langue}.jpg"))


def reprendre(docs, sortie):
    for langue, dossier in (("fr", "captures"), ("en", "captures_en")):
        for nom, cible, hauteur in REPRISES:
            src = os.path.join(docs, dossier, nom + ".png")
            if not os.path.isfile(src):
                src = os.path.join(docs, "captures", nom + ".png")
            im = QImage(src)
            if im.width() > 900:
                im = im.scaledToWidth(900, Qt.TransformationMode.SmoothTransformation)
            if hauteur and im.height() > hauteur:
                im = im.copy(QRect(0, 0, im.width(), hauteur))
            im.save(os.path.join(sortie, f"{cible}-{langue}.jpg"), "JPG", 90)


if __name__ == "__main__":
    app = QGuiApplication(sys.argv)
    docs, sortie = sys.argv[1], sys.argv[2]
    os.makedirs(sortie, exist_ok=True)
    for ancien in ("boite-menu-video-fr.jpg", "boite-menu-video-en.jpg"):
        if os.path.exists(os.path.join(sortie, ancien)):
            os.remove(os.path.join(sortie, ancien))
    menus(sortie)
    reprendre(docs, sortie)
    print("images :", sorted(os.listdir(sortie)))
