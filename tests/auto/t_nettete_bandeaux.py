"""Netteté en gris : les bandeaux gris d'un tableau gardent leur teinte, même fins ; un titre gras, un gros chiffre gris ou une ombre de pli ne sont pas pris pour un bandeau."""
import os, random, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QColor, QFont, QImage, QLinearGradient, QPainter, QPixmap
from PyQt6.QtCore import Qt
app = QApplication([])
import pdf_scanclean as S
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
TMP = tempfile.mkdtemp()


def page(dpi, papier="#ffffff"):
    img = QImage(round(8.27 * dpi), round(11.69 * dpi), QImage.Format.Format_RGB32)
    img.fill(QColor(papier))
    return img


def police(dpi, mm, gras=False):
    f = QFont("DejaVu Sans"); f.setPixelSize(round(mm / 25.4 * dpi)); f.setBold(gras)
    return f


def clarte(img, x, y, r=3):
    v = [QColor(img.pixel(a, b)).lightness() for a in range(x - 60, x + 61, 5) for b in range(y - r, y + r + 1)]
    return sum(v) / len(v)


def nettete(img, dpi):
    res = S.clean_image(img, {"sharp": True, "color": "auto"}, dpi, TMP, "t")
    return res[0] if isinstance(res, tuple) else res


for dpi in (150, 200, 300):
    for papier, gris in (("#ffffff", "#c8c8c8"), ("#ffffff", "#dedede"), ("#f4f0e6", "#c4c0b8")):
        img, m, milieux = page(dpi, papier), lambda v: round(v / 25.4 * dpi), {}
        p, y = QPainter(img), 50
        for h in (5, 6, 8, 10, 14):
            p.fillRect(m(20), m(y), m(170), m(h), QColor(gris)); milieux[h] = m(y + h / 2)
            p.setPen(QColor("#1e1e1e")); p.setFont(police(dpi, 3, True)); p.drawText(m(23), m(y + h / 2 + 1), "Désignation        Quantité")
            p.setFont(police(dpi, 3)); p.drawText(m(23), m(y + h + 6), "Article fictif        2        45,00"); y += h + 18
        p.end()
        voulu = 255 * QColor(gris).lightness() / QColor(papier).lightness()
        res = nettete(img, dpi)
        ecarts = {h: round(clarte(res, m(150), c) - voulu) for h, c in milieux.items()}
        ok(all(abs(e) <= 8 for e in ecarts.values()), f"{dpi} ppp, papier {papier}, gris {gris} : bandeaux de 5 à 14 mm conservés (écarts {ecarts})")
        ok(clarte(res, m(150), m(40)) > 250, f"{dpi} ppp : le papier reste blanc")

dpi = 200; m = lambda v: round(v / 25.4 * dpi)
img = page(dpi); p = QPainter(img)
p.setPen(QColor("#888888")); p.setFont(police(dpi, 12, True)); p.drawText(m(20), m(60), "FACTURE 2026")
p.setPen(QColor("#1e1e1e")); p.setFont(police(dpi, 3)); [p.drawText(m(20), m(90 + 6 * k), "Ligne de texte fictive, montant 45,00 euros.") for k in range(20)]
g = QLinearGradient(m(170), 0, img.width(), 0); g.setColorAt(0, QColor(0, 0, 0, 0)); g.setColorAt(1, QColor(0, 0, 0, 110)); p.fillRect(m(170), 0, img.width(), img.height(), g); p.end()
ok(S.flat_tints_map(img, TMP, "n") is None, "gros titre gris gras, texte et ombre de pli : aucun aplat trouvé")

# Aperçu (page réduite à 700 points, comme dans « Nettoyer et rogner ») : même rendu que le résultat, et pas de halo gris autour d'un titre
dpi = 300; m = lambda v: round(v / 25.4 * dpi)
img = page(dpi); p = QPainter(img)
p.setPen(QColor("#1e1e1e")); p.setFont(police(dpi, 5.3, True)); p.drawText(m(20), m(21), "Page 3 - Netteté : bandeaux gris")
p.fillRect(m(20), m(50), m(170), m(5), QColor("#c8c8c8")); p.setFont(police(dpi, 3)); [p.drawText(m(20), m(70 + 6 * k), "Ligne de texte fictive.") for k in range(20)]; p.end()
petit = img.scaledToHeight(700, Qt.TransformationMode.SmoothTransformation)
ap = S.clean_image(petit, {"sharp": True, "color": "auto"}, dpi * 700 / img.height(), TMP, "pv", ref=QPixmap.fromImage(img))
for nom, res in (("aperçu", ap[0] if isinstance(ap, tuple) else ap), ("résultat", nettete(img, dpi))):
    k = res.width() / img.width()
    ok(abs(clarte(res, round(m(150) * k), round(m(52.5) * k), 1) - 200) <= 8, f"{nom} : le bandeau de 5 mm reste gris")
    haut = min(QColor(res.pixel(x, round(m(v) * k))).lightness() for v in (11, 13, 15) for x in range(round(m(18) * k), round(m(125) * k)))
    ok(haut >= 253, f"{nom} : pas de halo gris au-dessus du titre (plus sombre : {haut})")
