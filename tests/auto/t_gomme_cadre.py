import os as _o, tempfile as _t
# Gommer une zone collée à des traits de cadre (formulaire : constat, cases) : la zone prend la couleur du PAPIER, pas celle du trait ni de l'encre voisine
import os, sys, tempfile, time
os.environ["QT_QPA_PLATFORM"]="offscreen"
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QImage, QPainter, QColor, QFont, QPen
from PyQt6.QtCore import QRectF
app=QApplication([]); import pdf_fixtext as F
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
img=QImage(2480,700,QImage.Format.Format_RGB32); img.fill(QColor(250,250,248))
p=QPainter(img); p.setRenderHint(QPainter.RenderHint.Antialiasing)
p.setPen(QPen(QColor(20,20,20),5)); p.drawRect(100,60,1200,160)
p.setPen(QPen(QColor(30,30,30),3)); p.drawLine(100,160,1300,160)
p.setFont(QFont("DejaVu Serif",44,QFont.Weight.Normal,True)); p.setPen(QColor(40,40,70)); p.drawText(130,205,"05/01/2026  l'étang")
p.end()
r=QRectF(120,166,440,50)                          # à 4 pixels du trait du bas, à 6 du trait du haut, sur de l'écriture
for s in (0,40):
    F._CACHE_ECHANTILLONS.clear()
    t=time.time(); out=F.erase_blended(img,r,s); dt=time.time()-t
    cl=[QColor(out.pixel(x,y)).lightness() for x in range(130,540,13) for y in range(172,212,6)]
    ok(min(cl)>200, f"fondu {s} : zone collée aux traits remplie de papier clair (plus sombre trouvé : {min(cl)})")
    ok(dt<1.5, f"fondu {s} : {dt:.2f} s")
# papier uniforme sans trait : inchangé (zone blanche)
img2=QImage(800,400,QImage.Format.Format_RGB32); img2.fill(QColor(240,240,240))
out=F.erase_blended(img2,QRectF(100,100,300,40),0)
ok(QColor(out.pixel(200,120)).lightness()>=238,"papier uniforme : zone gommée de la couleur du papier")
# fond sombre à texte clair : la zone reprend le fond sombre
img3=QImage(800,400,QImage.Format.Format_RGB32); img3.fill(QColor(30,40,60))
p=QPainter(img3); p.setPen(QColor(240,240,240)); p.setFont(QFont("DejaVu Sans",30)); p.drawText(110,135,"Texte clair"); p.end()
F._CACHE_ECHANTILLONS.clear()
out=F.erase_blended(img3,QRectF(100,100,300,50),0)
ok(QColor(out.pixel(200,125)).lightness()<90,"fond sombre : la zone reprend le fond sombre")
# pointillés gris juste sous la zone (« Lieu : ........ ») : pas de rayures verticales dans la zone gommée
import random, statistics
random.seed(5)
img4=QImage(2480,500,QImage.Format.Format_RGB32)
for y in range(500):
    for x in range(2480):
        g=244+random.randint(-5,5); img4.setPixel(x,y,(0xFF<<24)|(g<<16)|(g<<8)|(g-3))
p=QPainter(img4); p.setPen(QPen(QColor(150,150,150),4))
for x in range(100,1300,9): p.drawLine(x,254,x+3,254); p.drawLine(x,256,x+3,256)
p.setPen(QColor(40,40,90)); p.setFont(QFont("DejaVu Serif",40,QFont.Weight.Normal,True)); p.drawText(150,235,"écriture manuscrite")
p.end()
for s in (0,40):
    F._CACHE_ECHANTILLONS.clear(); out=F.erase_blended(img4,QRectF(140,170,700,80),s)
    cm=[statistics.mean(QColor(out.pixel(x,y)).lightness() for y in range(180,240,3)) for x in range(150,830,2)]
    d=[abs(cm[i+1]-cm[i]) for i in range(len(cm)-1)]
    ok(max(d)<4 and min(cm)>235, f"fondu {s} : pointillés voisins, zone gommée sans rayures (variation max {max(d):.1f}, plus sombre {min(cm):.0f})")
