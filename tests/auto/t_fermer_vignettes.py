#!/usr/bin/env python3
"""« Fermer le document » : les vignettes disparaissent vraiment de l'écran, et on peut rouvrir puis refermer un document."""
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["HOME"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from PyQt6.QtGui import QColor, QImage
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
app = QApplication([])
import pdf_page_picker as m
from pdf_grid import PageCard
def ok(c, t):
    print(("OK   " if c else "ÉCHEC ") + t)
d = tempfile.mkdtemp()
for n, c in (("a", "#f0f0f0"), ("b", "#d0e0f0")):
    im = QImage(600, 850, QImage.Format.Format_RGB32); im.fill(QColor(c)); im.save(d + "/%s.png" % n)
w = m.PdfPagePickerWindow(None, []); w.pdf_path = d + "/x.pdf"; w.work_dir_obj = tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1200, 800); w.show(); app.processEvents()
vignettes = lambda: [c for c in w.findChildren(PageCard) if c.isVisible()]
for tour in (1, 2):
    w.import_paths([d + "/a.png", d + "/b.png"]); QTest.qWait(1200)
    ok(len(vignettes()) == 2 and not w.grid_hint.isVisible(), "tour %d : deux vignettes, pas de message « grille vide »" % tour)
    list(w.cards.values())[1].checkbox.setChecked(True)
    w.has_unsaved_work = lambda: False          # sans la question « Fermer sans enregistrer ? »
    w.close_document(); QTest.qWait(200); del w.has_unsaved_work
    ok(not w.findChildren(PageCard) and w.grid_hint.isVisible() and not w.page_entries, "tour %d : document fermé, plus aucune vignette" % tour)
os._exit(0)
