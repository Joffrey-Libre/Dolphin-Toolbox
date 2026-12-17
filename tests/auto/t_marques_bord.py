import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
# Petites marques noires isolées près du bord : effacées ; contenu, texte coupé par le bord et traits longs : jamais touchés.
import os, sys
os.environ["QT_QPA_PLATFORM"]="offscreen"
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtGui import QGuiApplication, QImage, QPainter, QColor, QFont
app=QGuiApplication([]); import pdf_page_picker as m
from pdf_scanclean import clean_edge_marks
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
def base():
    im=QImage(1240,1754,QImage.Format.Format_RGB32); im.fill(QColor(250,250,248)); p=QPainter(im); p.setFont(QFont("DejaVu Sans",14)); p.setPen(QColor(10,10,10))
    for i in range(25): p.drawText(150,200+i*50,"Texte du document numéroté "+str(i))
    p.end(); return im
def n_dark(im,x0,y0,x1,y1): return sum(1 for y in range(y0,y1) for x in range(x0,x1) if QColor(im.pixel(x,y)).lightness()<80)
dpi=150
im=base(); p=QPainter(im); p.fillRect(900,22,95,6,QColor(0,0,0)); p.fillRect(1233,700,3,40,QColor(0,0,0)); p.end()   # barre courte à 3 mm du haut + trait fin près du bord droit
out,n=clean_edge_marks(im,dpi); ok(n==2,f"deux marques trouvées ({n})")
ok(n_dark(out,890,15,1005,35)==0,"barre du haut effacée"); ok(n_dark(out,1225,690,1240,750)==0,"trait du bord droit effacé")
ok(n_dark(out,140,180,700,900)==n_dark(im,140,180,700,900),"texte du document intact")
# texte coupé par le bord du bas : jamais effacé
im2=base(); p=QPainter(im2); p.setFont(QFont("DejaVu Sans",14)); p.setPen(QColor(10,10,10)); p.drawText(150,1762,"Ligne coupée par le bord de la page"); p.end()
out2,n2=clean_edge_marks(im2,dpi); ok(n_dark(out2,100,1730,900,1754)==n_dark(im2,100,1730,900,1754),f"texte coupé par le bord conservé (marques effacées : {n2})")
# trait long (> 35 % du côté) : laissé au rognage
im3=base(); p=QPainter(im3); p.fillRect(100,20,900,5,QColor(0,0,0)); p.end()
out3,n3=clean_edge_marks(im3,dpi); ok(n3==0,"trait long non traité ici")
# contenu collé au bord (cadre d'un tableau) : touché seulement s'il est fin, court et isolé
im4=base(); p=QPainter(im4); p.fillRect(60,24,400,3,QColor(0,0,0)); p.fillRect(60,24,3,300,QColor(0,0,0)); p.end()
out4,n4=clean_edge_marks(im4,dpi); ok(n_dark(out4,50,20,480,340)==n_dark(im4,50,20,480,340),"coin de cadre relié au contenu : intact")
# page sombre (photo) : rien
dark=QImage(1240,1754,QImage.Format.Format_RGB32); dark.fill(QColor(60,60,60)); out5,n5=clean_edge_marks(dark,dpi); ok(n5==0,"page sombre : rien")
