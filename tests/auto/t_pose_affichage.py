#!/usr/bin/env python3
"""Texte, coche et tampons : ce qui est posé sur la page s'affiche tout de suite, même quand une fenêtre de saisie s'est ouverte."""
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["HOME"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from PyQt6.QtCore import QEvent, QObject, QPoint, Qt
from PyQt6.QtGui import QColor, QImage
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
app = QApplication([])
import pdf_page_picker as m, pdf_viewer
def ok(c, t):
    print(("OK   " if c else "ÉCHEC ") + t)
d = tempfile.mkdtemp(); im = QImage(1240, 1754, QImage.Format.Format_RGB32); im.fill(QColor("white")); im.save(d + "/a.png")
w = m.PdfPagePickerWindow(None, []); w.pdf_path = d + "/x.pdf"; w.work_dir_obj = tempfile.TemporaryDirectory(); w.build_ui(); w.show(); app.processEvents()
w.import_paths([d + "/a.png"]); QTest.qWait(1200)
v = m.PageViewer(w, list(w.grid_order)[0]); v.resize(1300, 800); v.show(); QTest.qWait(500); v.tab_text.click()

class Compte(QObject):
    n = 0
    def eventFilter(self, _o, e):
        self.n += e.type() == QEvent.Type.Paint
        return False
compte = Compte(); v.canvas.installEventFilter(compte)

def saisie(*_a, **_k):
    QTest.qWait(100); compte.n = 0            # la page se dessine pendant la fenêtre ; on compte seulement ce qui vient APRÈS
    return "Bonjour", True
pdf_viewer.ask_text = saisie
y = 60
for nom, outil, cle in (("texte", "text", None), ("coche", "mark", None), ("tampon simple", "stamp", "received"),
                        ("tampon « Payé le »", "stamp", "paid_on"), ("tampon au choix", "stamp", "custom")):
    v.set_annot_tool(outil)
    if cle:
        v.stamp_combo.setCurrentIndex(v.stamp_combo.findData(cle))
    QTest.qWait(150); compte.n = 0; avant = len(v.annots); y += 60
    QTest.mousePress(v.canvas, Qt.MouseButton.LeftButton, pos=QPoint(200, y)); QTest.qWait(200)
    ok(len(v.annots) == avant + 1 and compte.n > 0, "%s : affiché dès qu'il est posé" % nom)
    QTest.mouseRelease(v.canvas, Qt.MouseButton.LeftButton, pos=QPoint(200, y)); QTest.qWait(100)
v._discard = True; v.close()
os._exit(0)
