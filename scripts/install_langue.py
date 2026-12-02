#!/usr/bin/env python3
"""Choix de la langue au lancement de l'installeur (drapeaux). Écrit ~/.config/dolphin-scripts/langue.txt et affiche
« fr » ou « en » ; code de retour 1 si la fenêtre est fermée sans choix.
Usage : install_langue.py [--si-absent | --maj]
  --si-absent : ne demande rien si une langue est déjà enregistrée
  --maj       : mise à jour, ne demande jamais rien : langue enregistrée, sinon langue du système"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import i18n

if "--maj" in sys.argv:
    print(i18n.langue())
    sys.exit(0)

if "--si-absent" in sys.argv and (os.path.isfile(i18n.LANG_FILE) or "DOLPHIN_LANG" in os.environ):
    print(i18n.langue())
    sys.exit(0)

from PyQt6.QtCore import Qt, QByteArray, QSize
from PyQt6.QtGui import QPixmap, QPainter, QIcon
from PyQt6.QtSvg import QSvgRenderer
from PyQt6.QtWidgets import QApplication, QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

DRAPEAUX = {
    "fr": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 90 60"><rect width="30" height="60" fill="#0055a4"/>'
          '<rect x="30" width="30" height="60" fill="#ffffff"/><rect x="60" width="30" height="60" fill="#ef4135"/></svg>',
    "en": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 60 40"><rect width="60" height="40" fill="#012169"/>'
          '<path d="M0,0 L60,40 M60,0 L0,40" stroke="#ffffff" stroke-width="8"/>'
          '<path d="M0,0 L60,40 M60,0 L0,40" stroke="#c8102e" stroke-width="3"/>'
          '<path d="M30,0 V40 M0,20 H60" stroke="#ffffff" stroke-width="13"/>'
          '<path d="M30,0 V40 M0,20 H60" stroke="#c8102e" stroke-width="8"/></svg>',
}


def drapeau(code, largeur=96, hauteur=64):
    pm = QPixmap(largeur, hauteur)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    QSvgRenderer(QByteArray(DRAPEAUX[code].encode())).render(p)
    p.end()
    return pm


class Choix(QDialog):
    def __init__(self):
        super().__init__()
        self.code = None
        self.setWindowTitle("Boîte à outils Dolphin — Language / Langue")
        ico = os.path.expanduser("~/.local/share/icons/dolphin-scripts-installer.png")
        here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "installer-icon.png")
        for f in (ico, here):
            if os.path.isfile(f):
                self.setWindowIcon(QIcon(f))
                break
        lay = QVBoxLayout(self)
        titre = QLabel("<span style='font-size:19px;font-weight:600'>Choose your language<br>Choisissez votre langue</span>")
        titre.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(titre)
        ligne = QHBoxLayout()
        for code, nom in (("fr", "Français"), ("en", "English")):
            b = QPushButton(nom)
            b.setIcon(QIcon(drapeau(code)))
            b.setIconSize(QSize(96, 64))
            b.setMinimumSize(190, 110)
            b.setStyleSheet("QPushButton { font-size:16px; padding:10px; }")
            b.setToolTip("Utiliser le français" if code == "fr" else "Use English")
            b.clicked.connect(lambda _=False, c=code: self.choisir(c))
            ligne.addWidget(b)
        lay.addLayout(ligne)
        note = QLabel("<small>You can change it later in the editor. / Vous pourrez la changer plus tard dans l'éditeur.</small>")
        note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(note)

    def choisir(self, code):
        self.code = code
        self.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv[:1])
    d = Choix()
    if d.exec() != QDialog.DialogCode.Accepted or not d.code:
        sys.exit(1)
    i18n.set_langue(d.code)
    print(d.code)
