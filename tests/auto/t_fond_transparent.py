"""Image à fond transparent ajoutée comme page : posée sur du blanc, et ses couleurs résistent à la netteté."""
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["HOME"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QColor, QImage, QPainter
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
app = QApplication([]); ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
import pdf_page_picker as m
from pdf_scanclean import clean_image
d = tempfile.mkdtemp(); src = d + "/logo.png"; opaque = d + "/opaque.png"
img = QImage(400, 400, QImage.Format.Format_ARGB32); img.fill(0); img.setDotsPerMeterX(7874); img.setDotsPerMeterY(7874)
p = QPainter(img); p.setPen(Qt.PenStyle.NoPen)
for x, y, c in ((110, 110, "#678090"), (290, 110, "#ffa016"), (200, 290, "#ff4646")):
    p.setBrush(QColor(c)); p.drawEllipse(QPointF(x, y), 80, 80)
p.end(); img.save(src); avant = open(src, "rb").read()
img.convertToFormat(QImage.Format.Format_RGB32).save(opaque)
w = m.PdfPagePickerWindow(None, []); w.pdf_path = d + "/x.pdf"; w.work_dir_obj = tempfile.TemporaryDirectory(); w.build_ui(); w.show()
w.import_paths([src, opaque]); QTest.qWait(1200)
a, b = [w.page_entries[e] for e in list(w.grid_order)[:2]]
page = QImage(a["source_path"])
ok(not page.hasAlphaChannel() and page.pixelColor(5, 5) == QColor("white"), "fond transparent devenu blanc")
ok(a["source_path"] != src and open(src, "rb").read() == avant, "fichier d'origine intact")
ok(b["source_path"] == opaque, "image opaque utilisée telle quelle")
ok(a["dpi"] == 200, f"résolution gardée ({a['dpi']})")
net = clean_image(page, {"sharp": True, "color": "auto"}, 200, d, "t")
for x, y in ((110, 110), (290, 110), (200, 290), (5, 5)):
    u, v = page.pixelColor(x, y), net.pixelColor(x, y)
    ecart = max(abs(u.red() - v.red()), abs(u.green() - v.green()), abs(u.blue() - v.blue()))
    ok(ecart <= 12, f"{u.name()} après netteté : {v.name()}")
w.close()
