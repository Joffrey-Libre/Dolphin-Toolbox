#!/usr/bin/env python3
"""Captures de la transparence du papier et de l'outil Tableau (page FICTIVE). Usage : python3 prendre_captures_tableau.py [dossier]"""
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
ICI = os.path.dirname(os.path.abspath(__file__))
SORTIE = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(ICI, "captures")
HOME = tempfile.mkdtemp(); os.environ["HOME"] = HOME
sys.path.insert(0, os.path.join(os.path.dirname(ICI), "scripts"))
from PyQt6.QtCore import QPointF, Qt, QRect
from PyQt6.QtGui import QImage, QColor, QPainter, QFont, QPen
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
app = QApplication([]); import pdf_page_picker as m, pdf_annot as an
def attendre(ms=300): QTest.qWait(ms); app.processEvents()
def photo(widget, nom):
    attendre(250); widget.grab().save(os.path.join(SORTIE, nom + ".png")); print("  capture :", nom, flush=True)
d = tempfile.mkdtemp()
# page fictive : papier vert, verso qui se voit, tableau pâle, texte
W, H = 1240, 1754
im = QImage(W, H, QImage.Format.Format_RGB32); im.fill(QColor(190, 235, 170)); p = QPainter(im)
p.setFont(QFont("DejaVu Sans", 46, QFont.Weight.Bold)); p.setPen(QColor(168, 207, 150))
p.drawText(180, 250, "SAMPLE CONTRACT" if os.environ.get("DOLPHIN_LANG") == "en" else "CONTRAT EXEMPLE"); p.drawText(120, 420, "FICTIONAL APPENDIX" if os.environ.get("DOLPHIN_LANG") == "en" else "ANNEXE FICTIVE")
p.setFont(QFont("DejaVu Sans", 17)); p.setPen(QColor(172, 210, 154))
for y in range(480, 760, 34): p.drawText(110, y, "text from the back showing through the sheet" if os.environ.get("DOLPHIN_LANG") == "en" else "texte du verso vu par transparence à travers la feuille")
p.setPen(QColor(25, 25, 25)); p.setFont(QFont("DejaVu Sans", 24, QFont.Weight.Bold)); p.drawText(100, 880, "Daily timetable" if os.environ.get("DOLPHIN_LANG") == "en" else "Horaires journaliers")
p.setFont(QFont("DejaVu Sans", 21))
for i, j in enumerate(("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday") if os.environ.get("DOLPHIN_LANG") == "en" else ("Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi")): p.drawText(110, 1000 + i * 60, j)
for x, t in (((460, "Morning"), (700, "Break"), (940, "Afternoon")) if os.environ.get("DOLPHIN_LANG") == "en" else ((460, "Matin"), (700, "Pause"), (940, "Après-midi"))): p.drawText(x, 940, t)
p.setPen(QPen(QColor(168, 205, 152), 2))                 # tableau très pâle, presque effacé
for y in range(900, 1300, 60): p.drawLine(90, y, 1150, y)
for x in (90, 400, 640, 880, 1150): p.drawLine(x, 900, x, 1260)
p.setPen(QColor(25, 25, 25)); p.setFont(QFont("DejaVu Sans", 20))
for y in range(1400, 1700, 42): p.drawText(100, y, "It has been agreed as follows: front-side text, clear and sharp." if os.environ.get("DOLPHIN_LANG") == "en" else "Il a été convenu ce qui suit : texte du recto, bien lisible et net.")
p.end(); im.save(d + "/p.png")
# 30 : avant / après transparence (rendu réel)
from PyQt6.QtGui import QPixmap
pm = QPixmap(d + "/p.png")
apres = an.render_pipeline(pm, dict(an.DEFAULT_PARAMS, ghost=45), d, "c").toImage()
crop = QRect(60, 150, 1120, 1180)
out = QImage(crop.width() * 2 + 30, crop.height() + 60, QImage.Format.Format_RGB32); out.fill(QColor("white")); q = QPainter(out)
q.drawImage(0, 60, im.copy(crop)); q.drawImage(crop.width() + 30, 60, apres.copy(crop))
q.setPen(QColor("#222")); q.setFont(QFont("DejaVu Sans", 22, QFont.Weight.Bold))
EN = os.environ.get("DOLPHIN_LANG") == "en"
q.drawText(10, 40, "Before: the back shows through" if EN else "Avant : le verso se voit"); q.drawText(crop.width() + 40, 40, "After: transparency 45%" if EN else "Après : transparence 45 %"); q.end()
out.scaled(out.width() // 2, out.height() // 2, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation).save(os.path.join(SORTIE, "30-transparence-avant-apres.png"))
print("  capture : 30-transparence-avant-apres")
w = m.PdfPagePickerWindow(None, []); w.pdf_path = os.path.join(HOME, "Dossier-exemple.pdf"); w.work_dir_obj = tempfile.TemporaryDirectory()
w.build_ui(); w.resize(1280, 820); w.show(); attendre(300)
eid = w.next_entry_id; w.next_entry_id += 1
w.page_entries[eid] = {"thumb_path": d + "/p.png", "source_path": d + "/p.png", "source_page": None, "is_image": True, "rotation": 0, "dpi": 300}
w.add_card_to_grid(eid, d + "/p.png")
v = m.PageViewer(w, eid); v.resize(1280, 860); v.show(); attendre(900)
# 31 : fenêtre Filtres et luminosité avec le curseur de transparence
v.sl_ghost.setValue(45); v.toggle_adjust_window(); attendre(800); photo(v.adjust_win, "31-filtres-transparence")
v.adjust_win.hide(); v.reset_params(); attendre(300)
# 32 : outil Tableau
v.tab_annot.click(); attendre(200)
k = v._scale(); NO = Qt.KeyboardModifier.NoModifier
P = lambda x, y: QPointF(x * k, y * k)
v.sp_cols.setValue(4); v.sp_rows.setValue(7); v.set_annot_tool("table")
a, b = (90, 900), (1150, 1320)
v.on_annot("press", P(*a), NO)
for i in range(1, 7): v.on_annot("move", P(a[0] + (b[0] - a[0]) * i / 6, a[1] + (b[1] - a[1]) * i / 6), NO)
v.on_annot("release", P(*b), NO)
v.set_annot_tool("select")
t = [x for x in v.annots if x["type"] == "table"][0]
v.sel = t; v.sync_annot_panel(); v.set_annot_tool("table", keep_selection=True); v.sel = t; v.sync_annot_panel()
v.zoom_to_fit(); attendre(600)
photo(v, "32-outil-tableau")
# 33 : fenêtre « Vérifier la transparence après le scan » (page fictive)
import pdf_dialogs as dg
dlg = dg.GhostReviewDialog(w, [(eid, d + "/p.png", 0), (eid, d + "/p.png", 0), (eid, d + "/p.png", 0)], d)
dlg.resize(1040, 900); dlg.show(); attendre(600); dlg.slider.setValue(45); attendre(1500)
photo(dlg, "33-verifier-transparence")
os._exit(0)
