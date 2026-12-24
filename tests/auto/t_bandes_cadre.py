"""« Effacer les bandes du scan » : la bande noire du bord disparaît, mais un cadre à 12 mm du bord et un caractère proche du bord restent."""
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QColor, QFont, QImage, QPainter, QPen
app = QApplication([])
import pdf_scanclean as S
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
TMP = tempfile.mkdtemp()
for dpi in (150, 200, 300):
    m = lambda v: round(v / 25.4 * dpi)
    img = QImage(m(210), m(297), QImage.Format.Format_RGB32); img.fill(QColor("white"))
    W, H = img.width(), img.height()
    p = QPainter(img); p.setPen(QPen(QColor("#141414"), max(2, m(0.5)))); p.drawRect(m(12), m(12), W - 2 * m(12), H - 2 * m(12))
    p.fillRect(W - m(3), 0, m(3) + 1, H, QColor("#0f0f0f"))
    f = QFont("DejaVu Sans"); f.setPixelSize(m(5)); p.setFont(f); p.setPen(QColor("#1e1e1e")); p.drawText(m(2), m(150), "2"); p.end()
    r = S.clean_image(img, {"erase": True}, dpi, TMP, "t"); r = r[0] if isinstance(r, tuple) else r
    noir = lambda im, x0, y0, x1, y1: sum(QColor(im.pixel(x, y)).lightness() < 120 for x in range(x0, x1) for y in range(y0, y1))
    trait = lambda pts: all(noir(r, x - 2, y - 2, x + 3, y + 3) for x, y in pts)
    ok((r.width(), r.height()) == (W, H) and noir(r, W - m(3), m(100), W, m(110)) == 0, f"{dpi} ppp : bande noire effacée, taille gardée")
    ok(trait([(c, y) for c in (m(12), W - m(12)) for y in range(m(20), m(280), m(5))] + [(x, c) for c in (m(12), H - m(12)) for x in range(m(20), m(190), m(5))]), f"{dpi} ppp : cadre à 12 mm entier")
    zone = (m(1.5), m(144), m(6), m(152)); ok(noir(r, *zone) >= 0.95 * noir(img, *zone) > 0, f"{dpi} ppp : le caractère à 2 mm du bord reste")
