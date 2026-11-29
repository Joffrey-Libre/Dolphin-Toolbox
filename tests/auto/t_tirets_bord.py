"""Petit tiret sombre resté sur la dernière ligne d'un bord (après redressement) : retiré, sans toucher au contenu."""
import os as _o
import os, sys
os.environ["QT_QPA_PLATFORM"]="offscreen"
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtGui import QGuiApplication, QImage, QPainter, QColor, QFont
app=QGuiApplication([]); import pdf_scanclean as sc
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
W,H=2415,3453
def page(bg=(190,245,170)):
    img=QImage(W,H,QImage.Format.Format_RGB32); img.fill(QColor(*bg))
    p=QPainter(img); p.setFont(QFont("DejaVu Sans",16)); p.setPen(QColor(20,20,20))
    for i in range(60): p.drawText(300,300+i*50,"Conformément à l'article L.124-13 du code de l'éducation, le stagiaire")
    p.drawText(2000,H-120,"Page 3")                       # pied de page tout près du bord : à garder
    return img,p
for name,bg in (("fond vert",(190,245,170)),("fond blanc",(252,252,252))):
    img,p=page(bg); p.fillRect(100,H-1,190,1,QColor(40,40,40)); p.fillRect(900,H-2,80,2,QColor(60,60,60)); p.end()
    out,cut=sc.trim_edge_dashes(img); print(name,cut,out.width(),out.height())
    ok(cut["bottom"]>0 and out.height()<H,f"{name} : tirets du bas retirés")
    ok(out.height()>H-30,f"{name} : on ne mange que quelques pixels ({H-out.height()} px)")
    ok(cut["left"]==0 and cut["right"]==0 and cut["top"]==0,f"{name} : les autres bords ne bougent pas")
img,p=page(); p.fillRect(325,H-8,370,8,QColor(40,45,40)); p.end(); out,cut=sc.trim_edge_dashes(img)
ok(cut["bottom"]>=8 and out.height()>H-30,f"tiret épais (8 px, 370 px de long, comme sur la page 4) : retiré ({cut['bottom']} px)")
img,p=page(); p.end(); out,cut=sc.trim_edge_dashes(img); ok(not any(cut.values()) and out.height()==H,"page propre : rien retiré")
img,p=page(); p.fillRect(0,0,W,40,QColor(30,30,60)); p.end(); out,cut=sc.trim_edge_dashes(img)
ok(cut["top"]==0 and out.height()==H,"bandeau sombre collé en haut : gardé (c'est du contenu)")
img,p=page(); p.fillRect(0,0,W,H,QColor(30,30,30)); p.end(); out,cut=sc.trim_edge_dashes(img); ok(not any(cut.values()),"page sombre : jamais touchée")
os._exit(0)
