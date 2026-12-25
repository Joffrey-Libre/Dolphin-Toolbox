"""« Ordre final » à gauche ou à droite : bouton, choix mémorisé, largeur gardée ; fenêtre jamais plus grande que l'écran."""
import os, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(ICI, "..", "..", "scripts"))
os.environ["HOME"] = tempfile.mkdtemp()
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
import pdf_page_picker as pp, pdf_grid
app = pp.QApplication([])
w = pp.PdfPagePickerWindow("/tmp/x.pdf", []); w.build_ui(); w.show(); app.processEvents()
s = w.main_split
ok(s.indexOf(w.order_panel) == 1 and "gauche" in w.order_side_btn.text(), "à droite par défaut")
w.order_side_btn.click(); app.processEvents()
ok(s.count() == 2 and s.indexOf(w.order_panel) == 0 and "droite" in w.order_side_btn.text(), "le bouton le passe à gauche")
ok(pdf_grid.load_order_side() == "gauche", "choix mémorisé")
ok(s.widget(1).width() > w.order_panel.width(), "la grille garde la plus grande place")
s.moveSplitter(300, 1); w.on_split_moved(300, 1)
ok(pdf_grid.load_order_width() == w.order_panel.width(), "largeur mémorisée du bon côté")
w2 = pp.PdfPagePickerWindow("/tmp/x.pdf", []); w2.build_ui()
ok(w2.main_split.indexOf(w2.order_panel) == 0, "retrouvé à gauche à l'ouverture suivante")
w.order_side_btn.click()
ok(s.indexOf(w.order_panel) == 1 and pdf_grid.load_order_side() == "droite", "retour à droite")
z = app.primaryScreen().availableGeometry()
ok(w.width() <= z.width() and w.height() <= z.height(), f"fenêtre dans l'écran ({w.width()}x{w.height()} pour {z.width()}x{z.height()})")
barre = w.auto_straight_checkbox.parentWidget()
while barre.objectName() != "toolbar":
    barre = barre.parentWidget()
ok(barre.parentWidget().height() >= barre.sizeHint().height(), "barre d'outils entière (dernière case non coupée)")
os._exit(0)
