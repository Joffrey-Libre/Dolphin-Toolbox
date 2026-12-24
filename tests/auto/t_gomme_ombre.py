"""Gomme rectangle : le dégradé d'un papier ombré est suivi (même près d'un gros trait noir) ; une zone à cheval sur un aplat gris et le papier blanc devient blanche."""
import os, sys
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QColor, QFont, QImage, QLinearGradient, QPainter
from PyQt6.QtCore import QRectF
app = QApplication([])
import pdf_fixtext as F
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
W, H = 1240, 1754


def page(c0="#ffffff", c1="#ffffff", vertical=False):
    img = QImage(W, H, QImage.Format.Format_RGB32)
    p = QPainter(img)
    g = QLinearGradient(0, 0, 0 if vertical else W, H if vertical else 0)
    g.setColorAt(0, QColor(c0)); g.setColorAt(1, QColor(c1))
    p.fillRect(0, 0, W, H, g); p.end()
    return img


def dessine(img, *rects, texte=None):
    p = QPainter(img)
    for x, y, w, h, c in rects:
        p.fillRect(x, y, w, h, QColor(c))
    if texte:
        p.setFont(QFont("DejaVu Sans", 18)); p.setPen(QColor("#1e1e1e")); p.drawText(*texte)
    p.end()
    return img


def gomme(img, zone):
    res = QImage(img); p = QPainter(res); F.paint_erase(p, img, QRectF(*zone)); p.end()
    return res


def ecart(res, fond, zone, marge=6):
    x, y, w, h = zone
    return max(abs(QColor(res.pixel(a, b)).lightness() - QColor(fond.pixel(a, b)).lightness())
               for a in range(x + marge, min(x + w, W) - marge, 9) for b in range(y + marge, y + h - marge, 9))


for nom, vertical, zone, trait in (("zone large", False, (100, 600, 900, 60), None), ("zone haute et large (deux textes)", False, (110, 300, 1130, 460), (120, 768, 600, 18, "#0a0a0a")),
                                   ("près d'un trait noir dessous", False, (150, 600, 300, 40), (80, 641, 960, 14, "#0a0a0a")), ("près d'un trait noir au-dessus", False, (150, 600, 300, 40), (80, 585, 960, 14, "#0a0a0a")),
                                   ("dégradé vertical, zone haute", True, (500, 300, 80, 1000), None), ("ombre près d'un trait vertical", True, (500, 300, 80, 1000), (582, 200, 14, 1300, "#0a0a0a"))):
    fond = page("#c4c4c4", "#ffffff", vertical)
    img = QImage(fond)
    dessine(img, *([trait] if trait else []), texte=(zone[0] + 20, zone[1] + 34, "TEXTE A EFFACER"))
    e = ecart(gomme(img, zone), fond, zone)
    ok(e <= 8, f"papier ombré, {nom} : le dégradé est suivi (écart maximal {e})")

for nom, rect, zone in (("bord droit de l'aplat", (0, 300, 900, 160, "#c0c0c0"), (800, 340, 220, 60)), ("bord gauche", (300, 300, 900, 160, "#c0c0c0"), (200, 340, 220, 60)),
                        ("bord bas", (100, 300, 900, 160, "#c0c0c0"), (300, 420, 220, 90)), ("coin", (100, 300, 900, 160, "#c0c0c0"), (900, 420, 220, 90)),
                        ("bout de l'aplat entier", (0, 300, 900, 40, "#c0c0c0"), (800, 280, 220, 80)), ("aplat pâle", (0, 300, 900, 160, "#d6d6d6"), (800, 340, 220, 60))):
    img = dessine(page(), rect, texte=(zone[0] + 20, zone[1] + 40, "EFFACER"))
    res, blanc = gomme(img, zone), page()
    e = ecart(res, blanc, zone)
    ok(e <= 3, f"zone à cheval sur l'aplat gris et le blanc, {nom} : blanche, sans voile gris (écart maximal {e})")

img = dessine(page(), (0, 300, 900, 160, "#c0c0c0"), texte=(320, 380, "EFFACER"))
e = ecart(gomme(img, (300, 340, 220, 60)), dessine(page(), (0, 300, 900, 160, "#c0c0c0")), (300, 340, 220, 60))
ok(e <= 3, f"zone entièrement dans l'aplat gris : reste grise (écart maximal {e})")
