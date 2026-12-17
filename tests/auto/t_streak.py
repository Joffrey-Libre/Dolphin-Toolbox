import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, random
os.environ["QT_QPA_PLATFORM"]="offscreen"
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtGui import QGuiApplication, QImage, QPainter, QColor, QFont
app=QGuiApplication([]); import pdf_page_picker as m
from pdf_scanclean import scan_edge_rect
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
def page(streak_x=None, w_=5, density=0.75, gray=0, textx=120):
    img=QImage(1275,1754,QImage.Format.Format_RGB32); img.fill(QColor(250,250,250))
    p=QPainter(img); p.setPen(QColor(20,20,20)); p.setFont(QFont("DejaVu Sans",14))
    for i in range(30): p.drawText(textx,150+i*45,"Isolation du mur de la chambre : 4,00 m x 3,00 m")
    p.end()
    if streak_x is not None:
        random.seed(2)
        for y in range(1754):
            if random.random()<density:
                for x in range(streak_x,streak_x+w_): img.setPixelColor(x,y,QColor(gray,gray,gray))
    return img
for name,img in (("trait noir à 9 px du bord",page(9)),("trait gris",page(14,4,0.7,90)),("trait pointillé 55 %",page(20,3,0.55,10))):
    r=scan_edge_rect(img,dpi=150); print(name,r); ok(r is not None and r[0]>=img.width()*0 and r[0]>=(9+5 if "9 px" in name else 14),name+" : coupé")
r=scan_edge_rect(page(None),dpi=150); print("sans trait",r); ok(r is None or r[0]<40,"page propre : peu rogné")
r=scan_edge_rect(page(None,textx=45),dpi=150); print("texte près du bord",r); ok(r is None or r[0]<35,"texte à 45 px : intact")
