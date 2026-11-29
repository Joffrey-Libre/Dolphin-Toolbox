import os as _o, tempfile as _t
# « Nettoyer et rogner » : case « Garder la couleur du papier » (netteté sans blanchir le fond)
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QImage, QColor, QPainter, QFont
app=QApplication([]); import pdf_scanclean as sc, pdf_dialogs
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
d=tempfile.mkdtemp()
def page(col):
    im=QImage(1650,2336,QImage.Format.Format_RGB32); im.fill(QColor(*col)); p=QPainter(im)
    f=QFont("DejaVu Sans"); f.setPixelSize(30); p.setFont(f); p.setPen(QColor(25,25,25))
    for i in range(25): p.drawText(120,200+i*80,"Texte du contrat, ligne %d de la page"%i)
    p.end(); return im
def bg(img): c=QColor(img.pixel(1500,2200)); return (c.red(),c.green(),c.blue())
base={"sharp":True,"color":False,"edges":False,"blank":False,"bite":2.0,"fixed":None}
G=(200,246,190)
a=sc.clean_image(page(G),dict(base,keep_paper=False),200,d,"a"); r=bg(a); ok(min(r)>=250,"sans la case : le papier vert devient blanc %s"%(r,))
b=sc.clean_image(page(G),dict(base,keep_paper=True),200,d,"b"); r=bg(b); ok(max(abs(r[i]-G[i]) for i in range(3))<=8,"avec la case : le papier garde sa teinte verte %s ≈ %s"%(r,G))
mn=min(QColor(b.pixel(x,y)).green() for x in range(120,500,2) for y in range(180,215)); ok(mn<110,"le texte reste net et foncé (minimum %d)"%mn)
c=sc.clean_image(page((255,255,255)),dict(base,keep_paper=True),200,d,"c"); r=bg(c); ok(min(r)>=250,"papier blanc : reste blanc avec la case %s"%(r,))
img=page(G); dlg=pdf_dialogs.CleanTrimDialog(None,img,200,1,d,0,single=True)
ok(dlg.options()["keep_paper"] is False and dlg.cb_keep.isEnabled(),"fenêtre : case décochée par défaut")
dlg.cb_keep.setChecked(True); ok(dlg.options()["keep_paper"] is True,"fenêtre : case cochée transmise aux options")
dlg.cb_sharp.setChecked(False); ok(not dlg.cb_keep.isEnabled() and dlg.options()["keep_paper"] is False,"fenêtre : sans netteté, la case est grisée et sans effet")
