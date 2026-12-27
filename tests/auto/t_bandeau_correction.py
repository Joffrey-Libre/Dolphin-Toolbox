#!/usr/bin/env python3
"""« Corriger le texte » : bandeau visible tant que l'outil est actif, éteint à la page suivante ou à une autre fonction."""
import os, shutil, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["HOME"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QFont, QImage, QPainter
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QPushButton
app = QApplication([])
import pdf_page_picker as m
import pdf_viewer
def ok(c, t):
    print(("OK   " if c else "ÉCHEC ") + t)
d = tempfile.mkdtemp()
for n, (x, t) in enumerate(((150, "Montant de la facture"), (500, "Autre page du document"))):
    im = QImage(1240, 1754, QImage.Format.Format_RGB32); im.fill(QColor("white")); p = QPainter(im); f = QFont("Liberation Sans"); f.setPixelSize(44); p.setFont(f); p.drawText(x, 300 + 500 * n, t); p.end(); im.save(f"{d}/{n}.png")
w = m.PdfPagePickerWindow(None, []); w.pdf_path = d + "/x.pdf"; w.work_dir_obj = tempfile.TemporaryDirectory(); w.build_ui(); w.show(); w.import_paths([d + "/0.png", d + "/1.png"]); QTest.qWait(1200)
v = pdf_viewer.PageViewer(w, w.grid_order[0]); v.resize(1500, 850); v.show(); QTest.qWait(300)
if not shutil.which("tesseract"):
    print("OK   (pas d'OCR ici : essai sauté)"); os._exit(0)
b = v.bandeau_fix
v._side_tab(2) if hasattr(v, "_side_tab") else None
ok(not b.isVisible(), "au départ : pas de bandeau")
v.set_annot_tool("fix"); QTest.qWait(200); ok(b.isVisible() and v._fix_a_jour() and len(v._fix_boxes) >= 4, "outil actif : bandeau et mots encadrés"); v.grab().save("/tmp/bandeau.png"); ok(not v.scroll.verticalScrollBar().maximum(), "la page reste ajustée à la fenêtre")
v.go_next(); ok(not b.isVisible() and v.annot_tool == "select", "page suivante : outil éteint, bandeau retiré")
v.set_annot_tool("fix"); ok(v._fix_a_jour() and all(r.y() > 600 for r, _ in v._fix_boxes), "rallumé : ce sont les mots de la nouvelle page")
QTest.mouseClick(b.findChild(QPushButton), Qt.MouseButton.LeftButton); ok(not b.isVisible() and v.annot_tool == "select", "bouton Arrêter")
v.set_annot_tool("fix"); QTest.mouseClick(v.btn_rotate, Qt.MouseButton.LeftButton); ok(not b.isVisible() and v.rotation == 90, "autre fonction (Pivoter) : outil éteint")
v.set_annot_tool("text"); v.go_prev(); ok(v.annot_tool == "text" and not b.isVisible(), "les autres outils restent actifs d'une page à l'autre")
os._exit(0)
