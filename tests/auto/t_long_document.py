"""Très long document : pages calculées sur plusieurs cœurs (même résultat), barre qui avance, vignettes lues à l'écran seulement, grille rapide."""
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["HOME"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from PyQt6.QtWidgets import QApplication, QProgressDialog
from PyQt6.QtTest import QTest
app = QApplication([])
import pymupdf
import pdf_page_picker as m, pdf_render as R
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
D = tempfile.mkdtemp(); N = 260
d = pymupdf.open()
for i in range(N):
    d.new_page(width=200, height=280).insert_text((20, 100), f"Page {i + 1}", fontsize=30)
d.save(D + "/long.pdf")

# --- découpage selon la machine
vrai = os.cpu_count
def avec(coeurs, libre_mo):
    import io
    os.cpu_count = lambda: coeurs
    R.open = lambda *a, **k: io.StringIO(f"MemTotal: 1 kB\nMemAvailable: {libre_mo * 1024} kB\n")
    try:
        return R._tranches(N)
    finally:
        os.cpu_count = vrai; del R.open
ok([len(avec(c, 16000)) for c in (1, 2, 4, 16, 64)] == [1, 1, 2, 8, 8], "moitié des cœurs, 8 au plus")
ok([len(avec(16, mo)) for mo in (300, 1000, 3000)] == [1, 2, 6], "peu de mémoire libre : moins de calculs en même temps")
t = avec(16, 16000); bornes = [(int(x[1]), int(x[3])) for x in t]
ok(bornes[0][0] == 1 and bornes[-1][1] == N and all(a[1] + 1 == b[0] for a, b in zip(bornes, bornes[1:])), "aucune page oubliée ni en double")
ok(R._tranches(20) == [[]] and R._tranches(None) == [[]], "petit document : un seul calcul")

# --- même résultat, barre qui avance
os.cpu_count = lambda: 8
a, b, vues = tempfile.mkdtemp(), tempfile.mkdtemp(), []
x, y = R.render_pages(D + "/long.pdf", a, pages=N, tick=vues.append), R.render_pages(D + "/long.pdf", b)
os.cpu_count = vrai
ok(len(x) == len(y) == N and all(open(p, "rb").read() == open(q, "rb").read() for p, q in zip(x, y)), "plusieurs cœurs : images identiques et dans l'ordre")
ok(vues == sorted(vues), "la barre ne recule jamais")

# --- ouverture dans la fenêtre
etiquettes = []; vrai_label = QProgressDialog.setLabelText
QProgressDialog.setLabelText = lambda self, t: (etiquettes.append((t, self.maximum())), vrai_label(self, t))[1]
w = m.PdfPagePickerWindow(D + "/long.pdf", []); w._afficher_editeur = lambda: (w._fermer_relais(), w.resize(1200, 800), w.show())
poses = []; vrai_relayout = w.relayout_grid; w.relayout_grid = lambda: (poses.append(1), vrai_relayout())[1]
w.load_and_show(); QTest.qWait(400)
ok(any(f" sur {N}" in t and mx == N for t, mx in etiquettes), "ouverture : la barre avance page par page")
ok(len(w.cards) == N and len(poses) <= 4, f"grille posée d'un coup ({len(poses)} fois pour {N} pages)")
lues = lambda: sum(not c._a_charger for c in w.cards.values())
n0 = lues(); ok(0 < n0 < N // 2, f"vignettes lues à l'écran seulement ({n0} sur {N})")
der = w.cards[w.grid_order[-1]]; ok(der._a_charger and der.number_label.text() == str(N), "dernière page : en attente, bon numéro")
der.set_rotation(90)
barre = w.grid_scroll.verticalScrollBar(); barre.setValue(barre.maximum()); QTest.qWait(300)
ok(not der._a_charger and not der.thumb.pixmap().isNull(), "en défilant, elle se charge")
ok(der.thumb.pixmap().width() > der.thumb.pixmap().height(), "et garde la rotation décidée avant")
w.select_all_pages(); QTest.qWait(300)
liste = w.order_list; attente = lambda: sum(bool(liste.item(i).data(m.Qt.ItemDataRole.UserRole + 1)) for i in range(liste.count()))
a0 = attente(); ok(liste.count() == N and 0 < a0 < N, f"« Ordre final » : icônes préparées à l'écran seulement ({N - a0} sur {N})")
liste.scrollToBottom(); QTest.qWait(200)
ok(not liste.item(N - 1).data(m.Qt.ItemDataRole.UserRole + 1) and attente() < a0, "elles se préparent en défilant")
w.insert_entry(w.grid_order[N - 1], 0); ok(w.cards[w.grid_order[0]].number_label.text() == "1" and w.get_visible_order()[0] == w.grid_order[0], "déplacer la dernière page au début")

# --- hauteur : un QGridLayout écrasait les cartes au-delà de 524 287 points
g = w.grid; tailles = {c.height() for c in w.cards.values()}
ok(len(tailles) == 1 and w.cards[w.grid_order[0]].height() == w.cards[w.grid_order[0]].sizeHint().height(), "cartes à leur vraie hauteur")
g.mesurer(der, 10000, 2); g.placer(der, 9999, 2)
ok(g.minimumHeight() > 1500000 and der.height() == der.sizeHint().height() and der.geometry().bottom() < g.minimumHeight(), "10 000 pages sur 2 colonnes : cartes non écrasées")
w.relayout_grid(); r = [w.cards[e].geometry() for e in w.grid_order]
ok(not any(a.intersects(b) for a, b in zip(r, r[1:])), "aucune carte ne recouvre la suivante")
w.work_dir_obj.cleanup()
