import os as _o, tempfile as _t
# Signature importée : les petites taches isolées sont retirées, les traits (et un point de « i ») restent
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; d=tempfile.mkdtemp(); os.environ["HOME"]=d
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QImage, QColor, QPainter, QPen
from PyQt6.QtCore import Qt
app=QApplication([]); import pdf_annot as A
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
im=QImage(300,140,QImage.Format.Format_RGB32); im.fill(QColor("white")); p=QPainter(im); p.setRenderHint(QPainter.RenderHint.Antialiasing)
p.setPen(QPen(QColor(10,10,10),5,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap))
p.drawArc(60,40,80,80,0,16*300); p.drawLine(150,50,150,110); p.drawLine(150,80,230,60)     # traits de la signature
p.setBrush(QColor(10,10,10)); p.drawEllipse(176,28,9,9)                                    # point de « i » : à garder
p.setPen(Qt.PenStyle.NoPen); p.drawRect(30,20,2,2); p.drawRect(40,28,2,3); p.drawRect(270,110,3,2)  # poussière : à retirer
p.end(); im.save(d+"/sig.png")
assert A._save_signature_from_file(d+"/sig.png",True,"Test")
out=A.load_signature("Test"); a=out.convertToFormat(QImage.Format.Format_ARGB32)
ink=[(x,y) for y in range(a.height()) for x in range(a.width()) if QColor.fromRgba(a.pixel(x,y)).alpha()>128]
xs=[q[0] for q in ink]; ys=[q[1] for q in ink]
# l'image est rognée : on retrouve les éléments par leur position relative (poussière à gauche/en bas à droite hors de la boîte)
ok(max(xs)-min(xs)>=150,"largeur de la signature gardée ("+str(max(xs)-min(xs))+" px)")
ok(min(xs)>=0 and a.width()<=190,"poussière à gauche et en bas à droite rognée (image %dx%d)"%(a.width(),a.height()))
ok(min(ys)<=3,"point du « i » conservé en haut")
