"""Visionneuse : Rogner, Gommer et les deux Copier s'éteignent dès qu'on clique sur une autre fonction de la barre."""
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["HOME"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from PyQt6.QtGui import QColor, QImage
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QDialog
app = QApplication([]); ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
import pdf_page_picker as m
import pdf_viewer
d = tempfile.mkdtemp(); im = QImage(600, 800, QImage.Format.Format_RGB32); im.fill(QColor("white")); im.save(d + "/a.png")
w = m.PdfPagePickerWindow(None, []); w.pdf_path = d + "/x.pdf"; w.work_dir_obj = tempfile.TemporaryDirectory(); w.build_ui(); w.show()
w.import_paths([d + "/a.png"]); QTest.qWait(1200)
QDialog.exec = lambda self: QDialog.DialogCode.Rejected       # les fenêtres ouvertes par les boutons se referment aussitôt
v = pdf_viewer.PageViewer(w, list(w.grid_order)[0]); v.show(); QTest.qWait(300)
outils = {"Rogner": v.btn_capture, "Gommer": v.btn_erase, "Copier le texte": v.btn_copytext, "Copier la zone": v.btn_copyzone}
for nom, b in outils.items():
    b.click(); ok(b.isChecked() and v.tool, f"{nom} allumé")
    v.btn_trim.click(); ok(not b.isChecked() and v.tool is None and v.canvas.annot_mode, f"{nom} éteint par « Nettoyer et rogner »")
for nom, b in (("Pivoter", v.btn_rotate), ("Redresser", v.btn_straighten), ("Inverser", v.btn_flip), ("Filtres", v.btn_filters), ("Fond", v.btn_paper)):
    v.btn_capture.click(); b.click(); ok(not v.btn_capture.isChecked() and v.tool is None, f"Rogner éteint par « {nom} »")
v.btn_capture.click(); v.zoom_step(1); ok(v.btn_capture.isChecked(), "le zoom n'éteint pas l'outil")
v.close(); w.close()
