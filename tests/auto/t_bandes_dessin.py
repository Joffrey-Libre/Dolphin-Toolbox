"""« Effacer les bandes du scan » : un dessin ou une lettre qui touche le bord reste entier, une vraie bande part toujours."""
import math, os, random, sys
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QImage, QPainter, QPen, QPolygonF
from PyQt6.QtWidgets import QApplication
app = QApplication([]); ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
from pdf_scanclean import erase_dark_corners
def essai(w, h, dessin):
    img = QImage(w, h, QImage.Format.Format_RGB32); img.fill(QColor("white"))
    p = QPainter(img); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(70, 90, 105)); dessin(p, w, h); p.end()
    noir = lambda i: sum(i.pixelColor(x, y).red() < 180 for x in range(0, w, 3) for y in range(0, h, 3))
    return noir(erase_dark_corners(img)) / noir(img)
def roue(cx, cy, r):
    def f(p, w, h):
        p.translate(cx, cy)
        for _ in range(8):
            p.drawRect(QRectF(-r * .2, -r, r * .4, r)); p.rotate(45)
        p.drawEllipse(QPointF(0, 0), r * .75, r * .75); p.setBrush(QColor("white")); p.drawEllipse(QPointF(0, 0), r * .4, r * .4)
    return f
def lettre(p, w, h):
    p.setBrush(Qt.BrushStyle.NoBrush); p.setPen(QPen(QColor(20, 20, 20), 5)); p.drawLine(w // 2, h // 2 - 15, w // 2, h); p.drawEllipse(w // 2, h // 2 - 15, 26, 22)
for nom, w, h, d in (("roue en haut", 512, 512, roue(200, 150, 150)), ("roue en bas", 512, 512, roue(300, 380, 132)), ("roue à gauche", 512, 512, roue(130, 250, 130)),
                     ("« p » qui touche le bas", 316, 60, lettre), ("demi-disque au bord", 500, 500, lambda p, w, h: p.drawEllipse(QPointF(250, 0), 90, 90)),
                     ("cuillère en biais", 474, 416, lambda p, w, h: (p.translate(80, 90), p.rotate(45), p.drawEllipse(QPointF(0, 0), 100, 70), p.drawRect(80, -18, 120, 36)))):
    v = essai(w, h, d); ok(v > .98, f"{nom} : reste entier ({v:.0%})")
poly = lambda *pts: QPolygonF([QPointF(*q) for q in pts])
random.seed(1)
for deg in (1, 2, 4, 7):
    d = 1754 * math.tan(math.radians(deg)); v = essai(1240, 1754, lambda p, w, h: p.drawPolygon(poly((0, 0), (d, 0), (0, h))))
    ok(v < .06, f"page de travers de {deg}° : bande en biseau effacée ({v:.0%} restant)")
for nom, d in (("coin plié", lambda p, w, h: p.drawPolygon(poly((w, 0), (w - 160, 0), (w, 160)))),
               ("bande droite", lambda p, w, h: p.drawRect(w - 40, 0, 40, h)),
               ("bande sur la moitié du bas", lambda p, w, h: p.drawRect(300, h - 45, 620, 45)),
               ("cadre sombre complet", lambda p, w, h: [p.drawRect(*r) for r in ((0, 0, w, 30), (0, h - 50, w, 50), (0, 0, 25, h), (w - 35, 0, 35, h))]),
               ("bande au bord irrégulier", lambda p, w, h: [p.drawRect(0, y, 30 + random.randint(0, 14), 7) for y in range(0, h, 7)])):
    v = essai(1240, 1754, d); ok(v < .06, f"{nom} : effacé ({v:.0%} restant)")
