#!/usr/bin/env python3
"""Captures du recto-verso semi-automatique (pages FICTIVES) : fenêtre « Personnalisé… » avec la case, message
« retournez la pile », fenêtre de progression, grille intercalée. Usage : python3 prendre_captures_scan.py [dossier]"""
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
ICI = os.path.dirname(os.path.abspath(__file__))
SORTIE = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(ICI, "captures")
HOME = tempfile.mkdtemp(); os.environ["HOME"] = HOME
sys.path.insert(0, os.path.join(os.path.dirname(ICI), "scripts"))
from PyQt6.QtGui import QImage, QColor, QPainter, QFont
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QDialog, QMessageBox, QProgressDialog
app = QApplication([]); import pdf_page_picker as m
def attendre(ms=300): QTest.qWait(ms); app.processEvents()
def photo(widget, nom):
    attendre(250); widget.grab().save(os.path.join(SORTIE, nom + ".png")); print("  capture :", nom, flush=True)
d = tempfile.mkdtemp()
def fausse_page(chemin, titre, lignes):
    im = QImage(1240, 1754, QImage.Format.Format_RGB32); im.fill(QColor("white"))
    p = QPainter(im); p.setPen(QColor("#222")); p.setFont(QFont("DejaVu Sans", 90, QFont.Weight.Bold)); p.drawText(100, 480, titre)
    p.setFont(QFont("DejaVu Sans", 26))
    for i in range(lignes): p.drawLine(100, 620 + i * 70, 1140, 620 + i * 70)
    p.end(); im.save(chemin)
w = m.PdfPagePickerWindow(None, []); w.pdf_path = os.path.join(HOME, "Dossier-exemple.pdf"); w.work_dir_obj = tempfile.TemporaryDirectory()
w.build_ui(); w.resize(1280, 820); w.show(); attendre(300)
# faux scanimage : chargeur sans recto-verso
fb = tempfile.mkdtemp(); fs = os.path.join(fb, "scanimage")
open(fs, "w").write("""#!/bin/bash
if [ "$1" = "-L" ]; then
echo "device \\`hpaio:/net/Smart_Tank_7300_series?ip=192.168.1.49' is a Hewlett-Packard Smart_Tank_7300_series all-in-one"
exit 0; fi
printf '    --mode Lineart|Gray|Color [Color]\\n    --source Flatbed|ADF [Flatbed]\\n    --resolution 75|100|150|200|300|600|1200dpi [75]\\n'
""")
os.chmod(fs, 0o755); os.environ["PATH"] = fb + os.pathsep + os.environ["PATH"]
# 1. fenêtre « Personnalisé… » avec la case cochée
def avant(dlg):
    attendre(1200)
    for c in dlg.findChildren(m.QComboBox):
        for i in range(c.count()):
            if "chargeur" in c.itemText(i).lower() or c.itemData(i) in ("ADF", "adf"): c.setCurrentIndex(i)
    attendre(500)
    for c in dlg.findChildren(m.QCheckBox):
        if "semi" in c.text(): c.setChecked(True)
    photo(dlg, "24-scanner-personnalise")
orig_exec = QDialog.exec
QDialog.exec = lambda self: (avant(self), QDialog.DialogCode.Rejected)[1]
m.QProgressDialog.show = lambda s: None
w.scan_and_add(); attendre(300)
QDialog.exec = orig_exec
# 2. fenêtre de progression (passe 2)
w._scan_pass = 2
pr = QProgressDialog(w._scan_mode_line(True) + "\n\nNumérisation des feuilles du chargeur en cours...\nLa page suivante s'ajoutera d'elle-même.", __import__("i18n").tr("Annuler"), 0, 0, w)
pr.setWindowTitle("Numériser - HP Smart Tank 7300 series — réseau"); pr.setMinimumDuration(0)
QProgressDialog.show(pr); pr.resize(460, 280); attendre(400); photo(pr, "28-scan-progression"); pr.close(); w._scan_pass = None
# 3. message « retournez la pile » + grille intercalée
def fausse_passe(lots):
    def f(*a, **k):
        ids = []
        for nom, titre in lots.pop(0):
            pth = f"{d}/{nom}.png"; fausse_page(pth, titre, 14 if not titre.startswith(("Verso", "Back")) else 8)
            eid = w.next_entry_id; w.next_entry_id += 1
            w.page_entries[eid] = {"thumb_path": pth, "source_path": pth, "source_page": None, "is_image": True, "rotation": 0, "dpi": 300}
            w.add_card_to_grid(eid, pth); ids.append(eid)
        w._last_scan_ids = ids; return True
    return f
EN = os.environ.get("DOLPHIN_LANG", "") == "en"
R, V = ("Front", "Back") if EN else ("Recto", "Verso")
w.perform_scan = fausse_passe([[(f"r{i}", f"{R} {i}") for i in range(1, 5)], [(f"v{i}", f"{V} {i}") for i in range(4, 0, -1)]])
def ex(self):
    if self.windowTitle() == "Recto-verso semi-automatique": self.resize(960, 220); attendre(300); photo(self, "27-recto-verso-retourner")
    for b in self.buttons():
        if b.text() == "Numériser les versos": self._c = b; return 0
    self._c = None; return 0
QMessageBox.exec = ex; QMessageBox.clickedButton = lambda self: getattr(self, "_c", None)
w.scan_semi_duplex("dev", "Color", 300, "HP", source="ADF"); attendre(900)
w.header_label.setText("📄 Dossier-exemple.pdf")
w.resize(1280, 900)
try: w.size_slider.setValue(m.THUMB_W_MIN + 20); w.size_slider.sliderReleased.emit()
except Exception: pass
attendre(500)
photo(w, "29-recto-verso-resultat")
os._exit(0)
