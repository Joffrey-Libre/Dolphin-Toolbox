import os as _o, tempfile as _t
# « Couleur du fond » : Conserver / Uniformiser / Blanc (fenêtre Transparence et fond des pages)
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QImage, QColor, QPainter, QFont, QPixmap
app=QApplication([]); import pdf_annot, pdf_dialogs
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
d=tempfile.mkdtemp()
def page(col,name):
    im=QImage(900,1270,QImage.Format.Format_RGB32); im.fill(QColor(*col)); p=QPainter(im)
    f=QFont("DejaVu Sans"); f.setPixelSize(22); p.setFont(f); p.setPen(QColor(20,20,20))
    for i in range(12): p.drawText(60,120+i*60,"Texte du contrat, ligne %d"%i)
    p.fillRect(60,900,400,120,QColor(120,150,230)); p.end()
    im.save(d+"/"+name); return d+"/"+name
A=(200,246,190); B=(214,232,185)
pa,pb=page(A,"a.png"),page(B,"b.png")
def bg(img):
    c=QColor(img.pixel(800,1200)); return (c.red(),c.green(),c.blue())
def run(path,paper):
    return pdf_annot.render_pipeline(QPixmap(path),dict(pdf_annot.DEFAULT_PARAMS,paper=paper),d,"t").toImage()
ok(pdf_annot.params_are_default(dict(pdf_annot.DEFAULT_PARAMS)),"sans réglage : rien à faire")
ok(not pdf_annot.params_are_default(dict(pdf_annot.DEFAULT_PARAMS,paper="white")),"le fond blanc compte comme un réglage")
cons=run(pb,None); ok(bg(cons)==B,"Conserver : la couleur du papier n'est pas touchée %s"%(bg(cons),))
w=run(pb,"white"); r=bg(w); ok(min(r)>=250,"Blanc : le papier devient blanc %s"%(r,))
ref=pdf_annot.paper_color(QPixmap(pa))
u=bg(run(pb,ref)); ok(max(abs(u[i]-A[i]) for i in range(3))<=4,"Uniformiser : la page jaunâtre prend la couleur de la page modèle %s ≈ %s"%(u,A))
mn=min(QColor(w.pixel(x,y)).red() for x in range(60,300,2) for y in range(100,125)); ok(mn<120,"le texte reste foncé (minimum %d)"%mn)
bl=QColor(w.pixel(200,950)); ok(bl.blue()>bl.red()+40,"un encadré bleu reste bleu après le fond blanc (%d,%d,%d)"%(bl.red(),bl.green(),bl.blue()))
dlg=pdf_dialogs.GhostReviewDialog(None,[(1,pa,0),(2,pb,0)],d)
ok(dlg.params()["paper"] is None,"fenêtre : Conserver par défaut")
dlg.cmb_paper.setCurrentIndex(2); ok(dlg.params()["paper"]=="white","fenêtre : Blanc")
dlg.cmb_paper.setCurrentIndex(1); ok(dlg.cmb_ref.isEnabled() and dlg.params()["paper"] is not None,"fenêtre : Uniformiser donne une couleur modèle")
dlg.cmb_ref.setCurrentIndex(1); c2=dlg.params()["paper"]; ok(max(abs(c2[i]-B[i]) for i in range(3))<=3,"fenêtre : le modèle choisi (page 2) est pris en compte %s"%(c2,))
# Papier MARBRÉ (taches plus sombres ou teintées, comme un scan de papier recyclé) : Blanc et Uniformiser aplatissent le fond
import math
def marbre(col):
    im=QImage(900,1270,QImage.Format.Format_RGB32)
    for y in range(1270):
        for x in range(0,900):
            v=0.06*math.sin(x/70.0+y/110.0)*math.cos(y/90.0-x/130.0)
            im.setPixel(x,y,QColor(int(col[0]*(1+v)),int(col[1]*(1+0.7*v)),int(col[2]*(1-v))).rgb())
    p=QPainter(im); f=QFont("DejaVu Sans"); f.setPixelSize(22); p.setFont(f); p.setPen(QColor(20,20,20))
    for i in range(12): p.drawText(60,120+i*60,"Texte du contrat, ligne %d"%i)
    p.end(); im.save(d+"/m.png"); return d+"/m.png"
def etendue(img):
    vals=[]
    for by in range(0,1170,150):
        for bx in range(0,800,150):
            g=[min(QColor(img.pixel(x,y)).red(),QColor(img.pixel(x,y)).green(),QColor(img.pixel(x,y)).blue()) for x in range(bx,bx+100,7) for y in range(by+110,by+140,5)]
            vals.append(sorted(g)[int(len(g)*0.8)])
    return max(vals)-min(vals)
pm=marbre((222,236,214))
e0=etendue(QPixmap(pm).toImage()); e1=etendue(run(pm,"white"))
ok(e0>=8 and e1<=3,"papier marbré : l'écart de teinte du fond passe de %d à %d niveaux avec « Blanc »"%(e0,e1))
ref=pdf_annot.paper_color(QPixmap(pa)); u=run(pm,ref); e2=etendue(u); c=QColor(u.pixel(800,1200))
ok(e2<=3 and abs(c.red()-A[0])<=6 and abs(c.green()-A[1])<=6,"papier marbré : « Uniformiser » donne un fond plat de la couleur modèle (écart %d, %d,%d,%d)"%(e2,c.red(),c.green(),c.blue()))
