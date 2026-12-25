"""Visionneuse : les pastilles de couleur sont peintes dès l'ouverture, sans attendre le choix d'un outil."""
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["HOME"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from PyQt6.QtGui import QColor, QImage
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
app = QApplication([]); ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
import pdf_page_picker as m
d = tempfile.mkdtemp(); im = QImage(600, 800, QImage.Format.Format_RGB32); im.fill(QColor("white")); im.save(d + "/a.png")
w = m.PdfPagePickerWindow(None, []); w.pdf_path = d + "/x.pdf"; w.work_dir_obj = tempfile.TemporaryDirectory(); w.build_ui(); w.show()
w.import_paths([d + "/a.png"]); QTest.qWait(1500)
v = m.PageViewer(w, list(w.grid_order)[0]); v.resize(1700, 900); v.show(); QTest.qWait(500)
def fausses():
    vues = [(b, h) for b, h in v.color_buttons if b.isVisible()]
    return len(vues), [h for b, h in vues if b.grab().toImage().pixelColor(12, 12).name() != h.lower()]
n, f = fausses(); ok(n > 0 and not f, f"onglet Annoter à l'ouverture : {n} pastilles, mal peintes {f}")
v.grab().save("/tmp/demain/pastilles.png")
v.set_side_tab(2); app.processEvents(); n, f = fausses(); ok(not f, f"onglet Texte : {n} pastilles, mal peintes {f}")
v.set_annot_tool("highlight"); v.set_side_tab(1); app.processEvents(); n, f = fausses(); ok(not f, f"Surligneur : {n} pastilles, mal peintes {f}")
v.close(); w.close()
