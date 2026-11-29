import os as _o, tempfile as _t
# Outil « Image » (croquis PNG dans le PDF) + « Corriger avec Antidote » dans le clic droit des saisies de texte
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QFileDialog, QPlainTextEdit, QLineEdit
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QImage, QColor, QPainter
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m, pdf_ui, pdf_annot
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
d=tempfile.mkdtemp(); im=QImage(600,800,QImage.Format.Format_RGB32); im.fill(QColor("white")); im.save(d+"/a.png")
sk=QImage(300,200,QImage.Format.Format_RGB32); sk.fill(QColor("white")); p=QPainter(sk); p.fillRect(100,50,60,100,QColor(200,0,0)); p.end(); sk.save(d+"/croquis.png")
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=d+"/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([d+"/a.png"]); QTest.qWait(2000)
v=m.PageViewer(w,list(w.grid_order)[0]); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(500)
v.tab_text.click(); NM=Qt.KeyboardModifier.NoModifier; sc=v._scale()
ok("image" in v.ANNOT_TAB_TOOLS[2],"outil Image dans l'onglet Texte")
QFileDialog.getOpenFileName=staticmethod(lambda *a,**k:(d+"/croquis.png",""))
v.set_annot_tool("image"); app.processEvents()
ok(v.image_box.isVisibleTo(v),"panneau Image visible")
pt=QPointF(300*sc,300*sc); v.on_annot("press",pt,NM); v.on_annot("release",pt,NM)
a=v.annots[-1] if v.annots else None
ok(a is not None and a["type"]=="image","image posée")
b=pdf_annot.annot_bounds(a); ok(abs(b.width()/b.height()-1.5)<0.02,"proportions conservées")
w0=b.width(); a["size"]*=2; ok(abs(pdf_annot.annot_bounds(a).width()-2*w0)<1,"redimensionnable par la taille")
out=QImage(v.base_pix.width(),v.base_pix.height(),QImage.Format.Format_RGB32); out.fill(QColor("white"))
pp=QPainter(out); pdf_annot.paint_annots(pp,v.annots,1.0,None); pp.end()
c=pdf_annot.annot_bounds(a).center(); ok(QColor(out.pixel(int(c.x()),int(c.y()))).red()>150 and QColor(out.pixel(int(c.x()),int(c.y()))).green()<80,"image dessinée dans la page")
# transparence du fond blanc
v.image_transp.setChecked(True); r=v._image_made(); ok(QColor.fromRgba(r.pixel(5,5)).alpha()==0 and QColor.fromRgba(r.pixel(130,100)).alpha()==255,"fond blanc transparent, dessin intact")
# Antidote
ed=QPlainTextEdit(); pdf_ui.ajouter_antidote(ed); ok(ed.contextMenuPolicy()==Qt.ContextMenuPolicy.CustomContextMenu,"menu Antidote branché")
import pdf_ui as U
opened=[]
from PyQt6.QtGui import QDesktopServices
QDesktopServices.openUrl=staticmethod(lambda u:opened.append(u.toString()) or True)
ed.setPlainText("Bonjour le monde"); r=U.corriger_avec_antidote(ed)
ok(app.clipboard().text()=="Bonjour le monde" and r in("web","local"),"texte copié puis Antidote ouvert ("+r+")")
# bouton « Insérer » de la barre du haut
import pdf_viewer as PV
n=len(v.annots); v.btn_insert.click(); app.processEvents()
ok(len(v.annots)==n+1 and v.annots[-1]["type"]=="image" and v.sel is v.annots[-1] and v.annot_tool=="select","bouton Insérer : image posée et sélectionnée")
ok("PNG" in v.btn_insert.toolTip() and "JPG" in v.btn_insert.toolTip(),"info-bulle : formats acceptés")
bb=pdf_annot.annot_bounds(v.annots[-1]); ok(bb.width()>20 and bb.height()>20,"image visible")
# poignées : les 4 côtés et les 4 coins
im_=v.annots[-1]; v.sel=im_; v.set_annot_tool("select", keep_selection=True); v.sel=im_; sc=v._scale()
def drag(name,dx,dy):
    h=pdf_annot.image_handles(im_)[name]; P=lambda p:QPointF(p.x()*sc,p.y()*sc)
    v.on_annot("press",P(h),NM); v.on_annot("move",P(QPointF(h.x()+dx,h.y()+dy)),NM); v.on_annot("release",P(QPointF(h.x()+dx,h.y()+dy)),NM)
b0=pdf_annot.annot_bounds(im_)
drag("r",40,0); b1=pdf_annot.annot_bounds(im_); ok(abs(b1.width()-b0.width()-40)<1.5 and abs(b1.height()-b0.height())<0.5 and abs(b1.left()-b0.left())<0.5,"côté droit : seule la largeur change, côté gauche fixe")
drag("l",-30,0); b2=pdf_annot.annot_bounds(im_); ok(abs(b2.width()-b1.width()-30)<1.5 and abs(b2.right()-b1.right())<1.5,"côté gauche : s'agrandit vers la gauche, côté droit fixe")
drag("b",0,25); b3=pdf_annot.annot_bounds(im_); ok(abs(b3.height()-b2.height()-25)<1.5 and abs(b3.top()-b2.top())<0.5 and abs(b3.width()-b2.width())<0.5,"bas : seule la hauteur change")
drag("t",0,-20); b4=pdf_annot.annot_bounds(im_); ok(abs(b4.height()-b3.height()-20)<1.5 and abs(b4.bottom()-b3.bottom())<1.5,"haut : s'agrandit vers le haut, bas fixe")
drag("br",60,0); b5=pdf_annot.annot_bounds(im_); ok(abs(b5.width()/b5.height()-b4.width()/b4.height())<0.02 and b5.width()>b4.width()+50 and abs(b5.left()-b4.left())<1,"coin : proportions gardées, coin opposé fixe")
drag("tl",-30,0); b6=pdf_annot.annot_bounds(im_); ok(b6.width()>b5.width() and abs(b6.right()-b5.right())<1.5 and abs(b6.bottom()-b5.bottom())<1.5,"coin haut-gauche : agrandi vers le haut-gauche")
n=len(v.history); v.undo(); QTest.qWait(100); ok(abs(pdf_annot.annot_bounds(v.annots[-1]).width()-b5.width())<1.5,"Ctrl+Z : revient à l'étape d'avant")
