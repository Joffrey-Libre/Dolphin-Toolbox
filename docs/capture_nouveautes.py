#!/usr/bin/env python3
"""Captures de la fenêtre « Ce qui change » (scripts/nouveautes.png et nouveautes_en.png), hors écran, éditeur vide.
Usage : python3 docs/capture_nouveautes.py   À adapter (zones ZONES) pour chaque nouvelle annonce."""
import os, subprocess, sys, tempfile
ICI = os.path.dirname(os.path.abspath(__file__)); SCRIPTS = os.path.join(ICI, "..", "scripts")
# Zones à montrer, dans la fenêtre de 1440 x 860 : (x, y, largeur, hauteur), empilées l'une sous l'autre
ZONES = [(8, 8, 445, 84), (1250, 812, 190, 40)]

CODE = r'''
import os, sys, tempfile
sys.path.insert(0, %r)
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QPainter, QPixmap, QColor
from PyQt6.QtCore import QRect
from PyQt6.QtTest import QTest
app = QApplication([])
import pdf_page_picker as m
from pdf_ui import apply_theme_mode
apply_theme_mode(app, "light")
w = m.PdfPagePickerWindow(None, []); w.pdf_path = "/tmp/x.pdf"; w.work_dir_obj = tempfile.TemporaryDirectory()
w.build_ui(); w.resize(1440, 860); w.show(); QTest.qWait(600)
vue = w.grab(); zones = %r; marge = 10
largeur = max(z[2] for z in zones); hauteur = sum(z[3] for z in zones) + marge * (len(zones) - 1)
img = QPixmap(largeur, hauteur); img.fill(w.palette().color(w.palette().ColorRole.Window))
p = QPainter(img); y = 0
for x0, y0, l, h in zones:
    p.drawPixmap(0, y, vue.copy(QRect(x0, y0, l, h))); y += h + marge
p.end(); img.save(%r)
os._exit(0)
'''
for langue, nom in (("fr", "nouveautes.png"), ("en", "nouveautes_en.png")):
    sortie = os.path.abspath(os.path.join(SCRIPTS, nom))
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", DOLPHIN_LANG=langue, HOME=tempfile.mkdtemp())
    subprocess.run([sys.executable, "-c", CODE % (os.path.abspath(SCRIPTS), ZONES, sortie)], env=env, check=True)
    print(sortie)
