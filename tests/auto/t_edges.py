import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile, time
os.environ["QT_QPA_PLATFORM"]="offscreen"
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts")); os.environ["HOME"]=tempfile.mkdtemp()
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QImage, QPainter, QColor, QFont, QPolygon
from PyQt6.QtCore import Qt, QPoint
app=QApplication([]); import pdf_page_picker as m
from pdf_scanclean import scan_edge_rect
W,H=1654,2339   # A4 200 dpi
def page(left=0,top=0,right=0,bottom=0,band=(0,0,0),text_margin=120,wedge=0,paper=(250,250,248),dark=False):
    img=QImage(W,H,QImage.Format.Format_RGB32); img.fill(QColor(*band))
    p=QPainter(img); p.fillRect(left,top,W-left-right,H-top-bottom,QColor(*paper))
    if wedge:   # bande triangulaire à droite (scan de travers)
        p.setBrush(QColor(*band)); p.setPen(Qt.PenStyle.NoPen)
        p.drawPolygon(QPolygon([QPoint(W-right-wedge,top),QPoint(W-right,top),QPoint(W-right,top+H//2)]))
    p.setPen(QColor(20,20,20)); f=QFont("DejaVu Sans",14); p.setFont(f)
    y=top+text_margin
    while y<H-bottom-text_margin:
        p.drawText(left+text_margin,y,"Madame, Monsieur, je vous écris pour candidater à ce poste de conducteur"); y+=60
    p.end(); return img
def run(label,img,exp,bite=2.0):
    t=time.time(); r=scan_edge_rect(img,200,bite); dt=time.time()-t
    print(f"{label:38s} -> {r}  ({dt*1000:.0f} ms)  attendu: {exp}")
    return r
run("feuille propre, sans bande",page(),"léger grignotage 2 mm (~16 px) de chaque côté")
run("bande noire gauche 60 / haut 40",page(left=60,top=40),"x0≈60+16, y0≈40+16")
run("bandes noires 4 côtés (50)",page(50,50,50,50),"≈66 des 4 côtés")
run("bande grise (150) gauche 70",page(left=70,band=(150,150,150)),"x0≈70+16")
run("grignotage 0 mm",page(left=60,top=40),"x0≈60, y0≈40",bite=0)
r=run("grignotage 5 mm, texte à 120 px du bord",page(left=60,top=40),"bord ≤ 120 - garde 5 px",bite=5)
run("texte collé au bord (marge 10 px)",page(left=60,top=40,text_margin=10),"ne coupe pas le texte (x0 ≈ 60, pas plus)")
run("coin triangulaire (scan de travers)",page(right=0,wedge=90),"coupe ≥ ~ partie de la bande à droite")
run("page sombre / photo",page(paper=(60,60,60)),"None")
run("bande énorme (30 %)",page(left=500),"None (douteux)")
# Bord flou de la bande : le curseur « Rogner en plus » agit quand même, sur chaque bord et à chaque résolution
for dpi in (150, 200, 299, 300, 600):
    f = dpi / 25.4; w, h = round(210 * f), round(297 * f); im = QImage(w * 2, h * 2, QImage.Format.Format_RGB32); im.fill(QColor("white"))
    p = QPainter(im); p.fillRect(2 * w - round(8.13 * f), 0, 2 * w, 2 * h, QColor(28, 28, 30)); p.fillRect(0, 2 * h - round(12.21 * f), 2 * w, 2 * h, QColor(120, 120, 122)); p.end()
    im = im.scaled(w, h, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
    r0, r3 = scan_edge_rect(im, dpi, 0.0), scan_edge_rect(im, dpi, 3.0); dx, dy = (r0[2] - r3[2]) / f, (r0[3] - r3[3]) / f
    print("OK  " if abs(dx - 3) < .5 and abs(dy - 3) < .5 else "ÉCHEC", f"{dpi} ppp : 3 mm demandés, {dx:.1f} à droite et {dy:.1f} en bas")
