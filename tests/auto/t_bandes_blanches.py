"""Feuille de couleur un peu penchée sur le fond blanc de la vitre : les bandes blanches des côtés sont retirées."""
import os as _o, sys
import os
os.environ["QT_QPA_PLATFORM"]="offscreen"
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtGui import QGuiApplication, QImage, QPainter, QColor, QFont, QTransform
from PyQt6.QtCore import QPointF
app=QGuiApplication([]); import pdf_page_picker as m
from pdf_scanclean import scan_edge_rect
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
W,H=1654,2339
def scan(bg=(190,245,170),angle=0.3,side=(12,38)):
    img=QImage(W,H,QImage.Format.Format_RGB32); img.fill(QColor(247,247,247))
    p=QPainter(img); p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.translate(W/2,H/2); p.rotate(angle); p.translate(-W/2,-H/2)
    p.fillRect(side[0],0,W-side[0]-side[1],H,QColor(*bg))
    p.setPen(QColor(20,20,20)); p.setFont(QFont("DejaVu Sans",14))
    for i in range(45): p.drawText(220,200+i*42,"Conformément à l'article L.124-13 du code de l'éducation, le stagiaire")
    p.end(); return img
def pale_count(o):
    n=0
    for y in range(int(o.height()*0.06),int(o.height()*0.94),9):
        for x in (0,1,2,o.width()-1,o.width()-2,o.width()-3):
            c=QColor(o.pixel(x,y)); n+= (c.blue()>225 and c.green()>225)
    return n
for name,img in (("feuille verte penchée de 0,3°",scan()),("feuille verte droite",scan(angle=0.0))):
    r=scan_edge_rect(img,dpi=200,bite_mm=0.0); print(name,r)
    ok(r is not None,f"{name} : bandes détectées")
    out=img.copy(r[0],r[1],r[2]-r[0]+1,r[3]-r[1]+1)
    ok(pale_count(out)==0,f"{name} : plus de bande blanche sur les côtés")
    ok(r[0]<80 and W-1-r[2]<110,f"{name} : on ne rogne pas plus que la bande ({r[0]} à gauche, {W-1-r[2]} à droite)")
# papier blanc : inchangé
img=scan(bg=(252,252,252)); r=scan_edge_rect(img,dpi=200,bite_mm=0.0); print("blanc",r); ok(r is None,"papier blanc : rien rogné")
os._exit(0)
