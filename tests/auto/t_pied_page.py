"""Pied de page (gros trait + « Page N ») sur fond coloré : le rognage automatique des bords ne le coupe pas."""
import os as _o
import os, sys
os.environ["QT_QPA_PLATFORM"]="offscreen"
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtGui import QGuiApplication, QImage, QPainter, QColor, QFont
app=QGuiApplication([]); import pdf_page_picker as m
from pdf_scanclean import scan_edge_rect
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
def page(bg=(190,245,170),W=1654,H=2339,rule_y=0.935,rule_h=6,foot=True):
    img=QImage(W,H,QImage.Format.Format_RGB32); img.fill(QColor(*bg))
    p=QPainter(img); p.setPen(QColor(20,20,20)); p.setFont(QFont("DejaVu Sans",14))
    for i in range(45): p.drawText(200,200+i*42,"Conformément à l'article L.124-13 du code de l'éducation, le stagiaire")
    ry=int(H*rule_y); p.fillRect(int(W*0.1),ry,int(W*0.8),rule_h,QColor(30,30,30))
    if foot: p.drawText(int(W*0.84),ry+60,"Page 3")
    p.end(); return img
for name,bg in (("fond vert",(190,245,170)),("fond blanc",(252,252,252))):
    img=page(bg); r=scan_edge_rect(img,dpi=200,bite_mm=2.0); print(name,r)
    ok(r is None or r[3]>=img.height()-1-8,f"{name} : le pied de page (trait + numéro) n'est pas coupé")
# vrai trait de scanner fin au bord du bas : toujours retiré
img=page((252,252,252),foot=False); img.fill(QColor(252,252,252)) if False else None
p=QPainter(img); p.fillRect(0,img.height()-3,img.width(),3,QColor(60,60,60)); p.end()
r=scan_edge_rect(img,dpi=200,bite_mm=0.0); print("trait scanner",r); ok(r is not None and r[3]<img.height()-3,"trait fin collé au bord : retiré")
os._exit(0)
