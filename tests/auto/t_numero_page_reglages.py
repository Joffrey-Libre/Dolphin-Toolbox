import os as _o
# Numéro de page : distance du bord (mm) et police réglables dans « Finitions » ; sans ces réglages, rendu identique à avant (24 pt du bord).
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["HOME"] = tempfile.mkdtemp()
sys.path.insert(0, _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), "..", "..", "scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QImage, QColor, QPainter
app = QApplication([])
import pdf_finish as F
echecs = []
def ok(c, t):
    print(("OK  " if c else "ÉCHEC"), t)
    if not c: echecs.append(t)

W, H = 400, 600
def rendu(num):
    im = QImage(W, H, QImage.Format.Format_RGB32); im.fill(QColor("white"))
    p = QPainter(im); F.draw_marks(p, W, H, 3, 10, num, None); p.end(); return im
def boite(im):
    xs, ys = [], []
    for y in range(H):
        for x in range(W):
            if im.pixelColor(x, y).red() < 160: xs.append(x); ys.append(y)
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None

d = F.default_numbering()
ok("margin_mm" in d and "font" in d and d["font"] == "", "réglages par défaut : distance et police présentes")
ancien = {k: v for k, v in d.items() if k not in ("margin_mm", "font")}        # numérotation enregistrée avant la 212
b0 = boite(rendu(ancien)); b1 = boite(rendu(d))
ok(b0 is not None and b1 is not None and abs(b0[3] - b1[3]) <= 1, "sans réglage enregistré : même place qu'avant (%s / %s)" % (b0, b1))
bas = boite(rendu(dict(d, margin_mm=30.0)))
ok(bas[3] < b1[3] - 50, "30 mm : le numéro monte (%d → %d)" % (b1[3], bas[3]))
haut = boite(rendu(dict(d, position="tc", margin_mm=10.0))); haut2 = boite(rendu(dict(d, position="tc", margin_mm=30.0)))
ok(haut2[1] > haut[1] + 40, "numéro en haut : 30 mm descend plus que 10 mm (%d, %d)" % (haut[1], haut2[1]))
g = boite(rendu(dict(d, position="bl", format="{n}", margin_mm=5.0))); g2 = boite(rendu(dict(d, position="bl", format="{n}", margin_mm=25.0)))
ok(g2[0] > g[0] + 30, "numéro à gauche : la distance sert aussi pour le côté (%d, %d)" % (g[0], g2[0]))
dr = boite(rendu(dict(d, position="br", format="{n}", margin_mm=25.0)))
ok(dr[2] < W - 40, "numéro à droite : décalé du bord (%d)" % dr[2])
ok(boite(rendu(dict(d, margin_mm=-5.0))) is not None and boite(rendu(dict(d, margin_mm="x"))) is not None, "valeur absurde : pas de plantage")
a = rendu(dict(d, format="Page {n}", size=30)); b = rendu(dict(d, format="Page {n}", size=30, font="DejaVu Serif"))
c = rendu(dict(d, format="Page {n}", size=30, font="DejaVu Sans Mono"))
ok(a != b and b != c, "la police change le dessin")
ok(boite(rendu(dict(d, font="Police-qui-n-existe-pas"))) is not None, "police absente : dessin quand même")

# fenêtre Finitions : champs lus, aperçu qui réagit en direct
import pdf_dialogs as D
miniature = QImage(120, 160, QImage.Format.Format_RGB32); miniature.fill(QColor("white"))
dlg = D.FinishDialog(None, dict(d), None, [(miniature, 0, 595.0, 842.0)] * 3)
n, _w = dlg._read()
ok(n["margin_mm"] == d["margin_mm"] and n["font"] == "", "fenêtre : valeurs par défaut relues (%s mm)" % n["margin_mm"])
dlg.num_margin.setValue(40.0)
dlg.num_font.setCurrentIndex(dlg.num_font.findData("DejaVu Serif"))
n2, _w = dlg._read()
ok(n2["margin_mm"] == 40.0 and n2["font"] == "DejaVu Serif", "fenêtre : nouvelle distance et police relues")
ancienne = dict(ancien)
dlg2 = D.FinishDialog(None, ancienne, None, [(miniature, 0, 595.0, 842.0)] * 3)
ok(abs(dlg2._read()[0]["margin_mm"] - d["margin_mm"]) < 0.05, "fenêtre : numérotation sans distance enregistrée → valeur par défaut")
print("--- %d échec(s)" % len(echecs)); sys.exit(1 if echecs else 0)
