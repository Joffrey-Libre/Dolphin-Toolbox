#!/usr/bin/env python3
"""Clic sur une vignette : choisit la page sans la décocher. Visionneuse : la rangée de pages ouvre et coche n'importe quelle page."""
import os, sys, tempfile, time
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["HOME"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtGui import QColor, QImage, QPainter, QPixmap
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
app = QApplication([])
import pdf_page_picker as m
import pdf_viewer
G, MAJ, CTRL = Qt.MouseButton.LeftButton, Qt.KeyboardModifier.ShiftModifier, Qt.KeyboardModifier.ControlModifier
def ok(c, t):
    print(("OK   " if c else "ÉCHEC ") + t)
d = tempfile.mkdtemp(); fichiers = []
for n in range(22):
    im = QImage(500, 700, QImage.Format.Format_RGB32); im.fill(QColor("white")); fichiers.append(f"{d}/{n:02d}.png"); im.save(fichiers[-1])
w = m.PdfPagePickerWindow(None, []); w.pdf_path = d + "/x.pdf"; w.work_dir_obj = tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300, 850); w.show()
w.import_paths(fichiers); QTest.qWait(1500); w.select_all_pages(); w.mark_saved()
o = w.grid_order; coche = lambda i: w.cards[o[i]].checkbox.isChecked(); milieu = lambda c: QPoint(c.width() // 2, c.height() - 12)
ouvertes = []; w.show_preview = ouvertes.append
for i in range(len(o)):
    w.cards[o[i]].on_preview = ouvertes.append
c = w.cards[o[2]]
QTest.mouseClick(c, G, pos=milieu(c)); ok(coche(2) and c._highlighted and w.order_list.currentRow() == 2, "clic : page choisie, toujours cochée")
w.open_viewer_from_toolbar(); ok(ouvertes == [o[2]] and coche(2), "bouton Visionneuse : ouvre la page choisie")
QTest.mouseClick(w.cards[o[4]], G, pos=milieu(c)); QTest.mouseDClick(w.cards[o[4]], G, pos=milieu(c)); ok(ouvertes[-1] == o[4] and coche(4), "double-clic : ouvre la page sans la décocher")
QTest.mouseClick(w.cards[o[4]].checkbox, G); ok(not coche(4) and w.cards[o[4]]._highlighted, "clic sur la case : décochée, page toujours choisie")
w.open_viewer_from_toolbar(); ok(ouvertes[-1] == o[4], "page non cochée : s'ouvre aussi")
w.deselect_all_pages(); QTest.mouseClick(w.cards[o[1]], G, pos=milieu(c)); QTest.mouseClick(w.cards[o[5]], G, MAJ, milieu(c)); ok([coche(i) for i in range(8)] == [False] + [True] * 5 + [False] * 2, "Maj + clic : série cochée")
w.deselect_all_pages(); [QTest.mouseClick(w.cards[o[i]], G, CTRL, milieu(c)) for i in (3, 6, 7, 6)]; ok([i for i in range(22) if coche(i)] == [3, 7], "Ctrl + clic : coche ou décoche la page, une par une")
w.select_all_pages(); w.order_list.setCurrentRow(3); ok(w.page_choisie == o[3], "choix dans « Ordre final » suivi")
w.move_down(); ok(w.grid_order.index(w.page_choisie) == 4 and w.order_list.currentRow() == 4, "▼ : la page choisie reste choisie")
o = w.grid_order
v = pdf_viewer.PageViewer(w, o[0]); v.resize(1300, 800); v.show(); QTest.qWait(400)
r = v.rangee_pages; p = r.pages
def clic(i, case): QTest.mouseClick(p, G, pos=QPoint(i * p.pas + (12 if case else p.pas - 16), 15)); QTest.qWait(80)
q = QPixmap(v.base_pix); a = QPainter(q); a.fillRect(50, 50, 200, 200, QColor("black")); a.end(); v.push_history(); v.base_pix = q; v.pixel_dirty = True
clic(12, False); ok(v.entry_id == o[12] and o[0] in w.modified_entries, "clic sur 13 : page 13 ouverte, retouche de la page 1 gardée")
ok("13 / 22" in v.page_label.text() and coche(12), "page 13 affichée et toujours cochée")
clic(7, True); ok(not coche(7) and v.entry_id == o[12], "case de la page 8 : décochée sans changer de page")
v.grab().save("/tmp/rangee.png")
clic(7, True); ok(coche(7), "case de la page 8 : recochée")
v.go_next(); ok(p.rang_affiche() == 13, "Suivante : la rangée suit")
v.resize(900, 700); QTest.qWait(200); v._goto(o[21]); QTest.qWait(100); ok(r.horizontalScrollBar().value() > 0, "fenêtre étroite : la rangée défile jusqu'à la page")
v.accept(); ok(all(coche(i) for i in range(22)), "à la fin : aucune page décochée")
os._exit(0)
