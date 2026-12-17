import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, random, time
os.environ["QT_QPA_PLATFORM"]="offscreen"
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtGui import QGuiApplication, QImage, QPainter, QColor, QFont
app=QGuiApplication([]); import pdf_page_picker as m
from pdf_scanclean import scan_edge_rect
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
def page(x=0,w_=2,gray=60,dropout=0.5,textx=120,W=1275,H=1754):
    img=QImage(W,H,QImage.Format.Format_RGB32); img.fill(QColor(252,252,252))
    p=QPainter(img); p.setPen(QColor(20,20,20)); p.setFont(QFont("DejaVu Sans",14))
    for i in range(30): p.drawText(textx,150+i*45,"Isolation du mur de la chambre : 4,00 m x 3,00 m")
    p.end()
    if x is not None:
        random.seed(3); y=0
        while y<H:
            run=random.randint(10,60); on=random.random()>dropout
            if on:
                for yy in range(y,min(H,y+run)):
                    for xx in range(x,x+w_): img.setPixelColor(xx,yy,QColor(gray,gray,gray))
            y+=run
    return img
for name,img,minx in (("trait fin gris au bord, 50 % interrompu",page(0,2,70,0.5),3),("même, 1 px très pâle",page(0,1,150,0.3),2),("trait à 6 px du bord",page(6,2,60,0.4),9),("trait 300 dpi",page(0,3,70,0.5,W=2480,H=3508,textx=240),4)):
    t=time.time(); r=scan_edge_rect(img,dpi=300 if img.width()>2000 else 150,bite_mm=0.0); print(name,r,round(time.time()-t,2),"s"); ok(r is not None and r[0]>=minx,name)
r=scan_edge_rect(page(None),dpi=150,bite_mm=0.0); print("propre",r); ok(r is None,"page propre : rien")
r=scan_edge_rect(page(None,textx=14),dpi=150,bite_mm=0.0); print("texte à 14 px",r); ok(r is None or r[0]<8,"texte collé (14 px) : pas coupé")
