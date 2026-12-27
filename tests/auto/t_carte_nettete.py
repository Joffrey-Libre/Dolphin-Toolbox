"""Pièce d'identité numérisée : la netteté reconnaît la carte (ou la photo) posée sur la page et ne force pas ses couleurs ; un
encadré, un logo, un code-barres ou un tableau ne sont pas pris pour une carte."""
import os
import sys
import tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from PyQt6.QtCore import QRect, Qt
from PyQt6.QtGui import QColor, QImage, QLinearGradient, QPainter
from PyQt6.QtWidgets import QApplication
app = QApplication([])
from pdf_photo import zones_photo
from pdf_scanclean import clean_image

echecs = 0
dossier = tempfile.mkdtemp()


def ok(nom, vrai):
    global echecs
    echecs += not vrai
    print("OK " if vrai else "ÉCHEC", nom)


def page(dessin):
    img = QImage(1240, 1754, QImage.Format.Format_RGB32)
    p = QPainter(img)
    fond = QLinearGradient(0, 0, 1240, 0)                   # papier voilé, un peu ombré
    fond.setColorAt(0, QColor(236, 234, 228))
    fond.setColorAt(1, QColor(208, 206, 200))
    p.fillRect(img.rect(), fond)
    dessin(p)
    p.end()
    return img


def carte(p):
    p.fillRect(QRect(350, 450, 508, 319), QColor(170, 205, 190))
    p.fillRect(QRect(350, 450, 508, 45), QColor(40, 60, 150))


def facture(p):
    p.fillRect(QRect(80, 80, 180, 90), QColor(240, 220, 30))      # logo
    for i in range(0, 200, 7):                                      # code-barres
        p.fillRect(QRect(900 + i, 90, 3 + i % 3, 60), Qt.GlobalColor.black)
    p.fillRect(QRect(80, 500, 1080, 50), QColor(60, 80, 140))      # tableau
    p.fillRect(QRect(80, 550, 1080, 500), QColor(190, 205, 235))
    p.fillRect(QRect(80, 1200, 500, 200), QColor(225, 200, 90))    # encadré


img = page(carte)
z = zones_photo(img, dossier, "a")
ok("carte reconnue, à sa place", len(z) == 1 and abs(z[0][0] - 350 / 1240) < 0.02 and abs(z[0][2] - 508 / 1240) < 0.03)
ok("facture non prise pour une carte", not zones_photo(page(facture), dossier, "b"))
ok("page vide", not zones_photo(page(lambda p: None), dossier, "c"))
net = clean_image(img, {"sharp": True, "color": "auto"}, 150, dossier, "d")
for nom, x, y in (("bandeau", 600, 455), ("fond de la carte", 600, 650)):
    a, b = img.pixelColor(x, y), net.pixelColor(x, y)
    ok(f"couleur gardée : {nom}", max(abs(a.red() - b.red()), abs(a.green() - b.green()), abs(a.blue() - b.blue())) <= 45)
for coin, x, y in (("gauche", 40, 1500), ("droite", 1200, 1500), ("près de la carte", 900, 600)):
    ok(f"papier blanc {coin}", min(net.pixelColor(x, y).getRgb()[:3]) >= 250)

# Recto/verso : après la netteté, le vide autour de la carte est rogné (le papier resté gris à droite l'empêchait)
from pdf_scanclean import content_crop_geometry
net.save(os.path.join(dossier, "net.png"))
g = content_crop_geometry(os.path.join(dossier, "net.png"), 150)
ok(f"recto/verso : seule la carte est gardée ({g})", g and int(g.split("x")[0]) < 680 and int(g.split("x")[1].split("+")[0]) < 480)


def pale(p):                                                    # texte pâle, logo et encadré sur papier jauni
    p.setPen(QColor(140, 132, 118))
    f = p.font()
    f.setPixelSize(26)
    p.setFont(f)
    for n in range(8):
        p.drawText(100, 400 + 60 * n, "Ligne pâle d'une vieille photocopie rangée au grenier")
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(190, 40, 45))
    p.drawEllipse(120, 1000, 220, 220)
    p.fillRect(QRect(500, 1000, 500, 200), QColor(215, 180, 70))


net = clean_image(page(pale), {"sharp": True, "color": "auto"}, 150, dossier, "e")
gris = net.convertToFormat(QImage.Format.Format_Grayscale8)
noir = min(gris.pixelColor(x, y).red() for y in range(375, 405) for x in range(100, 500))
ok(f"texte pâle devenu foncé ({noir})", noir <= 70)
ok("papier blanc à droite", min(net.pixelColor(1200, 900).getRgb()[:3]) >= 250)
teintes = [net.pixelColor(x, y).red() - net.pixelColor(x, y).blue() for x, y in ((150, 1110), (230, 1020), (230, 1110), (310, 1110))]
ok(f"logo uni, sans tache {teintes}", max(teintes) - min(teintes) <= 12)
print("ÉCHECS :", echecs)
sys.exit(1 if echecs else 0)
