#!/usr/bin/env python3
"""Tampon et texte en gras : lisibles à tous les zooms, y compris avec une police « variable » (Ubuntu, Noto…)."""
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["HOME"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from PyQt6.QtCore import QPointF
from PyQt6.QtGui import QFont, QFontDatabase, QImage, QPainter
from PyQt6.QtWidgets import QApplication
app = QApplication([])
import pdf_annot
def ok(c, t):
    print(("OK   " if c else "ÉCHEC ") + t)

def encre(echelle, **a):
    """Quantité d'encre du texte, ramenée à la taille réelle : la même à tous les zooms si le dessin est juste."""
    im = QImage(1500, 260, QImage.Format.Format_Grayscale8); im.fill(255); p = QPainter(im)
    pdf_annot.paint_annots(p, [dict({"pos": QPointF(60, 60), "color": "#000000", "size": 18, "u": 3.508, "text": "PAYÉ 467,45 €"}, **a)], echelle); p.end()
    b = im.constBits(); b.setsize(im.sizeInBytes())
    return sum(255 - x for x in bytes(b)) / echelle ** 2

for famille in [f for f in ("Ubuntu", "Ubuntu Sans", "Noto Sans", "Inter", "Liberation Sans") if f in QFontDatabase.families()]:
    app.setFont(QFont(famille))
    for nom, a in (("tampon", {"type": "stamp"}), ("texte gras", {"type": "text", "bold": True, "family": famille})):
        grand = encre(1.0, **a)
        ecarts = [encre(z, **a) / grand for z in (0.13, 0.2, 0.4)]
        ok(all(0.9 < e < 1.1 for e in ecarts), "%s, %s : même épaisseur à tous les zooms (%s)" % (famille, nom, ", ".join("%.2f" % e for e in ecarts)))
