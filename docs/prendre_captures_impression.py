#!/usr/bin/env python3
"""Captures du volet d'impression (aperçu), de l'étalonnage (mire déjà numérisée) et des petites fenêtres de scan (pages FICTIVES).
Usage : python3 prendre_captures_impression.py [dossier]"""
import os, sys, tempfile, random
os.environ["QT_QPA_PLATFORM"] = "offscreen"
ICI = os.path.dirname(os.path.abspath(__file__))
SORTIE = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(ICI, "captures")
HOME = tempfile.mkdtemp(); os.environ["HOME"] = HOME
sys.path.insert(0, os.path.join(os.path.dirname(ICI), "scripts"))
from PyQt6.QtGui import QImage, QColor, QPainter, QFont, QPen, QPixmap
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QFileDialog, QMessageBox
app = QApplication([]); import pdf_page_picker as m, pdf_print as pp, printer_calibration as pc
def attendre(ms=300): QTest.qWait(ms); app.processEvents()
def photo(widget, nom):
    attendre(250); widget.grab().save(os.path.join(SORTIE, nom + ".png")); print("  capture :", nom, flush=True)
d = tempfile.mkdtemp()
# trois pages fictives, un peu plus larges que l'A4 (pour que le rognage se voie)
def page(n):
    im = QImage(1500, 1754, QImage.Format.Format_RGB32); im.fill(QColor(190, 235, 170)); p = QPainter(im)
    p.setPen(QColor(25, 25, 25)); p.setFont(QFont("DejaVu Sans", 30, QFont.Weight.Bold)); p.drawText(120, 200, f"SAMPLE CONTRACT: page {n}" if os.environ.get("DOLPHIN_LANG") == "en" else f"CONTRAT EXEMPLE : page {n}")
    p.setFont(QFont("DejaVu Sans", 20))
    for y in range(300, 1560, 46): p.drawText(110, y, "Fictional demonstration text, unrelated to any real document." if os.environ.get("DOLPHIN_LANG") == "en" else "Texte fictif de démonstration, sans rapport avec un vrai document.")
    p.setPen(QPen(QColor(60, 60, 60), 5)); p.drawRect(10, 10, 1480, 1734)       # le cadre montre ce qui est rogné
    p.end(); return QPixmap.fromImage(im)
pages = {n: page(n) for n in (1, 2, 3)}
HP = ("PageSize/Media Size: *A4 A4.Duplex A5 A4.FB\nDuplex/Double-Sided Printing: DuplexNoTumble DuplexTumble *None\n"
      "MediaType/Media Type: *Plain Glossy CoatedMatte\nOutputMode/Print Quality: *Normal Best Photo\n")
pp.queue_options = lambda q: pp.parse_lpoptions(HP); pp.queue_supports_duplex = lambda q: True
def volet(fit, duplex_index):
    pan = pp.PrintPanel(None, 3, True, "Imprimer les pages de « Ordre final »", pages=lambda n: pages[n])
    pan.printer_combo.addItem("Imprimante exemple — réseau", "Q"); pan.printer_combo.setCurrentIndex(pan.printer_combo.count() - 1)
    pan._on_printer(); pan.duplex_combo.setEnabled(True); pan.duplex_combo.setCurrentIndex(duplex_index)
    pan.fit_combo.setCurrentIndex(fit); pan.show(); attendre(500); return pan
pan = volet(1, 0); photo(pan, "34-impression-apercu-sans-bordure"); pan.close()
pan = volet(0, 1); photo(pan, "23-impression"); pan.close()
# étalonnage : première fenêtre (bouton « J'ai déjà la feuille numérisée… »), puis feuille refusée
w = m.PdfPagePickerWindow(None, []); w.pdf_path = os.path.join(HOME, "Dossier-exemple.pdf"); w.work_dir_obj = tempfile.TemporaryDirectory()
w.build_ui(); w.resize(1100, 760); w.show(); attendre(300)
chart = pc.make_chart(300); bandes = QImage(chart); k = 300 / 25.4
for i in range(48):
    x, y, s = pc.patch_rect_mm(i)
    for yy in range(int(y * k), int((y + s) * k)):
        for xx in range(int(x * k), int((x + s) * k)):
            c = QColor(bandes.pixel(xx, yy)); dv = 70 if (xx // 14) % 2 else 0
            bandes.setPixelColor(xx, yy, QColor(*[max(0, min(255, v + dv)) for v in (c.red(), c.green(), c.blue())]))
fichier = os.path.join(d, "mire-numerisee.png"); bandes.save(fichier)
QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: (fichier, ""))
pp.send_with_lp = lambda *a, **k: (True, "")
etat = {"n": 0}
def faux_exec(self):
    etat["n"] += 1; titre = self.windowText = self.text()
    if etat["n"] == 1:
        photo(self, "36-etalonnage-mire-deja-numerisee")
        [b for b in self.buttons() if b.text().startswith(("J'ai déjà", "I already"))][0].click()
    else:
        photo(self, "37-etalonnage-feuille-refusee")
        [b for b in self.buttons() if b.text() in ("Annuler", "Cancel")][0].click()
    return 0
QMessageBox.exec = faux_exec
m.QProgressDialog.show = lambda s: None
w.run_calibration("Q", None, None)
# fenêtres d'attente et de consigne du scan au chargeur
def faux_exec2(self):
    self.resize(1180, 200); attendre(300); photo(self, "38-chargeur-vide"); [b for b in self.buttons() if b.text() in ("Annuler", "Cancel")][0].click(); return 0
QMessageBox.exec = faux_exec2
w._ask_reload_feeder()
m.QProgressDialog.show = QProgressShow = m.QProgressDialog.show
from PyQt6.QtWidgets import QProgressDialog
QProgressDialog.show = lambda s: QProgressDialog.setVisible(s, True)
dlg = w._small_wait("Finition des pages numérisées…\n(bords, sens, redressement)\nLa vérification de la transparence suivra.")
dlg.resize(420, 180); photo(dlg, "39-scan-attente-finition"); dlg.close()
print("terminé", flush=True); os._exit(0)
