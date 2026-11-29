import os as _o, tempfile as _t
# Netteté (filtre « couleurs choisies automatiquement ») : pas d'ombre grise autour des cases à cocher et du gras d'un scan flou
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage, QColor, QPainter, QPixmap, QFont
app=QApplication([]); import pdf_annot
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
# page d'origine petite, agrandie en lissé : trait flou comme un scan
sm=QImage(550,733,QImage.Format.Format_RGB32); sm.fill(QColor(250,250,248)); p=QPainter(sm); p.setRenderHint(QPainter.RenderHint.Antialiasing)
f=QFont("DejaVu Sans"); f.setPixelSize(15); f.setBold(True); p.setFont(f); p.setPen(QColor(25,25,25))
for i in range(3):
    y=200+i*18; p.fillRect(100,y-10,10,10,QColor(25,25,25)); p.fillRect(102,y-8,6,6,QColor(250,250,248)); p.drawText(116,y,"Frais de restauration :")
p.end()
big=sm.scaled(1650,2200,Qt.AspectRatioMode.IgnoreAspectRatio,Qt.TransformationMode.SmoothTransformation)
d=tempfile.mkdtemp()
out=pdf_annot.render_pipeline(QPixmap.fromImage(big),{"filter":"autocolor","brightness":0,"contrast":0,"angle":0.0},d,"t").toImage()
# papier à côté du texte (sous et au-dessus des lignes) : doit rester blanc
def darkest(x0,y0,x1,y1):
    return min(QColor(out.pixel(x,y)).red() for y in range(y0,y1) for x in range(x0,x1))
above=darkest(280,470,1000,545)        # au-dessus des lignes
below=darkest(280,735,1000,800)
ok(above>=240,"papier au-dessus du texte resté blanc (plus sombre : %d)"%above)
ok(below>=240,"papier sous le texte resté blanc (plus sombre : %d)"%below)
ok(darkest(340,600,1000,720)<60,"le texte reste noir")
