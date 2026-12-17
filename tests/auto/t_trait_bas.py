"""Trait sombre en morceaux tout au bord du bas (feuille penchée dans le chargeur) : retiré, sans toucher au pied de page."""
import os as _o, sys
import os
os.environ["QT_QPA_PLATFORM"]="offscreen"
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtGui import QGuiApplication, QImage, QPainter, QColor, QFont
app=QGuiApplication([]); import pdf_page_picker as m
from pdf_scanclean import scan_edge_rect
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
W,H=1654,2339
def page(bg=(190,245,170),dy=4,frag=True):
    img=QImage(W,H,QImage.Format.Format_RGB32); img.fill(QColor(*bg))
    p=QPainter(img); p.setPen(QColor(20,20,20)); p.setFont(QFont("DejaVu Sans",14))
    for i in range(45): p.drawText(200,200+i*42,"Conformément à l'article L.124-13 du code de l'éducation, le stagiaire")
    ry=int(H*0.935); p.fillRect(int(W*0.1),ry,int(W*0.8),6,QColor(30,30,30)); p.drawText(int(W*0.84),ry+60,"Page 3")
    if frag:
        for x0,x1 in ((120,330),(640,780)): p.fillRect(x0,H-1-dy,x1-x0,2,QColor(40,40,40))
    p.end(); return img
for name,bg in (("fond vert",(190,245,170)),("fond blanc",(252,252,252))):
    img=page(bg); r=scan_edge_rect(img,dpi=200,bite_mm=0.0); print(name,r)
    ok(r is not None and r[3]<H-1-dy if (dy:=4) else False,f"{name} : trait du bas retiré")
    ok(r is not None and r[3]>int(H*0.935)+80,f"{name} : le pied de page (trait + « Page 3 ») est gardé")
img=page(frag=False); r=scan_edge_rect(img,dpi=200,bite_mm=0.0)
ok(r is None or r[3]>=H-1-8,"sans trait : bas intact")
os._exit(0)
