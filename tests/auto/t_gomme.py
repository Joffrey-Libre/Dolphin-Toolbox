import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys
os.environ["QT_QPA_PLATFORM"]="offscreen"
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QImage, QPainter, QColor, QFont
from PyQt6.QtCore import QRectF, Qt
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
def case(zone_inside_white, draw_border):
    img=QImage(400,200,QImage.Format.Format_RGB32); img.fill(QColor(150,205,160))
    p=QPainter(img); p.fillRect(100,60,200,50,QColor("white"))
    if draw_border: p.setPen(QColor(60,120,80)); p.drawRect(100,60,200,50)
    p.setPen(QColor("black")); p.setFont(QFont("DejaVu Sans",14)); p.drawText(110,95,"DUPONT Jean"); p.end()
    return img
img=case(1,True)
c=m.erase_fill_color(img,QRectF(96,56,208,58)); ok(c.lightness()>240,f"zone calée sur la case blanche cernée de vert → {c.name()} (blanc attendu)")
c=m.erase_fill_color(img,QRectF(104,64,196,44)); ok(c.lightness()>240,f"zone dans la case → {c.name()}")
c=m.erase_fill_color(img,QRectF(10,10,80,30)); ok(abs(c.green()-205)<10,f"zone sur le fond vert vide → {c.name()}")
img2=QImage(400,200,QImage.Format.Format_RGB32); img2.fill(QColor(150,205,160)); p=QPainter(img2); p.setPen(QColor("black")); p.setFont(QFont("DejaVu Sans",14)); p.drawText(20,100,"TEXTE SUR VERT"); p.end()
c=m.erase_fill_color(img2,QRectF(15,80,170,30)); ok(abs(c.green()-205)<10,f"texte sur fond vert → reste vert {c.name()}")
w=QImage(400,200,QImage.Format.Format_RGB32); w.fill(QColor("white")); p=QPainter(w); p.setPen(QColor("black")); p.drawText(20,100,"Bonjour"); p.end()
c=m.erase_fill_color(w,QRectF(15,85,100,25)); ok(c.lightness()>250,"texte sur blanc → blanc")
