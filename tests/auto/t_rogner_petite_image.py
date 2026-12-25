"""« Nettoyer et rogner » sur une petite image : couleurs gardées (même après deux passages), dessin et écriture collés au
bord jamais rognés, vrai trait de scanner toujours retiré ; la fenêtre explique quand il n'y a rien à rogner."""
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["HOME"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import QApplication
app = QApplication([]); ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
from pdf_dialogs import CleanTrimDialog
from pdf_scanclean import clean_image, scan_edge_rect
d = tempfile.mkdtemp()
def roues(n=225, trait=False):
    img = QImage(n, n, QImage.Format.Format_RGB32); img.fill(QColor("white")); p = QPainter(img); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.scale(n / 225, n / 225)
    for cx, cy, r, c in ((67, 61, 60, "#678090"), (175, 65, 42, "#ffa016"), (137, 164, 60, "#ff4646")):
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(c)); p.save(); p.translate(cx, cy)
        for _ in range(8):
            p.drawRect(QRectF(-r * .18, -r, r * .36, r)); p.rotate(45)
        p.drawEllipse(QPointF(0, 0), r * .75, r * .75); p.setBrush(QColor("white")); p.drawEllipse(QPointF(0, 0), r * .42, r * .42); p.restore()
    p.resetTransform()
    if trait:
        p.fillRect(QRectF(n - 4, 0, 2, n), QColor(60, 60, 60))
    p.end(); return img
def accord():
    img = QImage(316, 60, QImage.Format.Format_RGB32); img.fill(QColor("white")); p = QPainter(img); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setPen(QPen(QColor(90, 90, 90), 2))
    ch = QPainterPath(QPointF(230, 40)); ch.cubicTo(250, 10, 270, 60, 290, 30); ch.cubicTo(295, 0, 300, 60, 316, 42); p.drawPath(ch); p.drawLine(130, 30, 126, 60); p.end(); return img
img = roues(); o = {"sharp": True, "color": "auto", "edges": True, "bite": 2.0}
un = clean_image(img, o, 96, d, "a"); deux = clean_image(un, o, 96, d, "b")
for nom, x, y in (("grise", 34, 61), ("orange", 153, 65), ("rouge", 104, 164)):
    for tour, res in (("un passage", un), ("deux passages", deux)):
        a, b = img.pixelColor(x, y), res.pixelColor(x, y); e = max(abs(a.red() - b.red()), abs(a.green() - b.green()), abs(a.blue() - b.blue()))
        ok(e <= 16, f"roue {nom}, {tour} : {a.name()} → {b.name()}")
ok(un.size() == img.size(), "roues au bord : rien de rogné")
ok(scan_edge_rect(roues(1000), 150, 2.0) is None, "même dessin en grand : rien de rogné")
r = scan_edge_rect(roues(1000, trait=True), 150, 0.0); ok(r is not None and r[2] < 996 and r[1] == 0, f"dessin au bord + vrai trait de scanner à droite : seul le trait est retiré {r}")
ok(scan_edge_rect(accord(), 96, 2.0) is None, "écriture qui touche le bord : rien de rogné")
dlg = CleanTrimDialog(None, img, 96, 1, d, single=True); dlg.cb_edges.setChecked(True)
from PyQt6.QtWidgets import QLabel
raison = lambda x: any(l.text().startswith("Curseur grisé") for l in x.findChildren(QLabel))
ok(not dlg.bite.isEnabled() and raison(dlg), "sans bande : curseur gris, avec la raison dessous")
av = CleanTrimDialog(None, roues(1000, trait=True), 150, 1, d, single=True); av.cb_edges.setChecked(True)
ok(av.bite.isEnabled() and not raison(av), "avec une bande : curseur actif, pas de message")
lot = CleanTrimDialog(None, img, 96, 5, d); lot.cb_edges.setChecked(True)
ok(lot.bite.isEnabled() and not raison(lot), "plusieurs pages : curseur toujours actif")
dlg.show(); app.processEvents()
if len(sys.argv) > 1:
    dlg.grab().save(sys.argv[1])
dlg.cb_fixed.setChecked(True); app.processEvents()
av, ap = dlg.pre_before.pixmap().toImage(), dlg.pre_after.pixmap().toImage()
ok(ap.width() < av.width() and av.pixelColor(1, av.height() // 2).green() < 200 and "rouge" in dlg.info.text(), "partie coupée en rouge sur « Avant », « Après » plus petit")
