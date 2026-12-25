#!/usr/bin/env python3
"""« Nettoyer et rogner » : la netteté des documents n'est pas cochée d'office sur une photo, elle l'est sur un document."""
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["HOME"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from PyQt6.QtCore import Qt, QRect
from PyQt6.QtGui import QColor, QFont, QImage, QLinearGradient, QPainter
from PyQt6.QtWidgets import QApplication, QLabel
app = QApplication([])
import random
from pdf_photo import est_photo
from pdf_dialogs import CleanTrimDialog
def ok(c, m):
    print(("OK   " if c else "ÉCHEC ") + m)

def feuille(haut, bas, bandeau=None):
    im = QImage(1240, 1754, QImage.Format.Format_RGB32); p = QPainter(im)
    g = QLinearGradient(0, 0, 1240, 1754); g.setColorAt(0, QColor(haut)); g.setColorAt(1, QColor(bas)); p.fillRect(im.rect(), g)
    if bandeau:
        p.fillRect(60, 60, 1120, 300, QColor(bandeau))
    p.setFont(QFont("DejaVu Sans", 18))
    for y in range(80, 1700, 34):
        p.drawText(80, y, "Texte d'une lettre ordinaire, assez long pour remplir la ligne entière.")
    p.end(); return im

def photo(w=900, h=600):
    """Rue colorée au couchant : ciel dégradé, façades de teintes variées, reflets."""
    random.seed(4); im = QImage(w, h, QImage.Format.Format_RGB32); p = QPainter(im)
    g = QLinearGradient(0, 0, 0, h * 0.5); g.setColorAt(0, QColor("#6d4a78")); g.setColorAt(1, QColor("#f0a860")); p.fillRect(im.rect(), g)
    for x in range(0, w, 60):
        p.fillRect(x, random.randint(60, 260), 60, h, QColor.fromHsv(random.randrange(360), 190, random.randint(90, 230)))
    for _ in range(2500):
        p.fillRect(random.randrange(w), random.randrange(h // 3, h), random.randint(3, 26), random.randint(2, 9),
                   QColor.fromHsv(random.randrange(360), random.randint(60, 220), random.randint(30, 240)))
    p.end(); return im

ok(est_photo(photo()), "photo en couleur reconnue")
for nom, im in (("feuille blanche", feuille("#ffffff", "#ffffff")), ("feuille jaunie et ombrée", feuille("#faf0c8", "#aaa078")),
                ("feuille verte", feuille("#d2f5be", "#d2f5be")), ("facture à bandeau de couleur", feuille("#ffffff", "#f4f4f4", "#ff2fb4"))):
    ok(not est_photo(im), nom + " : document")
page = QImage(1240, 1754, QImage.Format.Format_RGB32); page.fill(Qt.GlobalColor.white); p = QPainter(page); p.drawImage(QRect(170, 200, 900, 600), photo()); p.end()
ok(not est_photo(page), "photo collée sur une page blanche : document")
ok(not est_photo(QImage()) and not est_photo(None), "image vide : sans erreur")
d = tempfile.mkdtemp()
f = CleanTrimDialog(None, photo(), 96, 1, d, single=True); f.show(); app.processEvents()
note = [l for l in f.findChildren(QLabel) if "ressemble à une photo" in l.text()]
ok(not f.cb_sharp.isChecked() and note and note[0].isVisible() and f.cb_sharp.isEnabled(), "photo : netteté décochée, expliquée, et toujours possible")
ok(f.small.convertToFormat(QImage.Format.Format_RGB32) == f._after_cache[next(iter(f._after_cache))][0].convertToFormat(QImage.Format.Format_RGB32), "photo : l'aperçu « Après » garde les couleurs d'origine")
f = CleanTrimDialog(None, feuille("#ffffff", "#ffffff"), 150, 1, d, single=True); f.show(); app.processEvents()
note = [l for l in f.findChildren(QLabel) if "ressemble à une photo" in l.text()]
ok(f.cb_sharp.isChecked() and not note, "document : netteté cochée, sans explication")
