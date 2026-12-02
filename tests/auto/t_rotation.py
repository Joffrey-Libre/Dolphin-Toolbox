import os as _o, tempfile as _t
# Rotation libre des signatures / images : poignée ronde, calage, hit-test, redimensionnement, rendu
import os, sys, tempfile, math
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QFileDialog
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QImage, QColor, QPainter
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m, pdf_annot as A
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
# --- fonctions pures
p=A.rot_point(QPointF(10,0),QPointF(0,0),90); ok(abs(p.x())<1e-9 and abs(p.y()-10)<1e-9,"rot_point 90° (sens horaire à l'écran)")
img=QImage(300,100,QImage.Format.Format_ARGB32); img.fill(QColor(200,0,0))
a={"type":"image","pos":QPointF(100,100),"size":30,"u":1.0,"img":img}
b=A.annot_bounds(a); c=b.center()
rh=A.rotation_handle(a); ok(abs(rh.x()-c.x())<1e-6 and rh.y()<b.top(),"poignée au-dessus du milieu du bord haut")
A.annot_rotate_to(a,QPointF(c.x()+100,c.y()))
ok(abs(a.get("rot",0)-90)<1e-6,"poignée à droite → 90°")
rh=A.rotation_handle(a); ok(rh.x()>c.x() and abs(rh.y()-c.y())<1e-6,"poignée tournée avec l'élément")
A.annot_rotate_to(a,QPointF(c.x()+100,c.y()-3)); ok(a["rot"]==90.0 or abs(a["rot"]-90)<1e-9,"calage à 3° près sur le quart de tour")
A.annot_rotate_to(a,QPointF(c.x()+100,c.y()-40)); ok(abs(a["rot"]-90)>5,"angle libre au-delà de la tolérance")
A.annot_rotate_to(a,QPointF(c.x()+100,c.y()-40),True); ok(a["rot"]==90.0,"Maj : quart de tour")
A.annot_rotate_to(a,QPointF(c.x(),c.y()-80)); ok("rot" not in a,"0° : pas de clé rot")
A.annot_rotate_to(a,QPointF(c.x()-80,c.y())); ok(abs(a["rot"]+90)<1e-6,"-90° (270°)")
# --- hit-test : 300×100 horizontale, tournée de 90° → devient verticale
a["rot"]=90.0; b=A.annot_bounds(a); c=b.center()
ok(A.annot_local_point(a,QPointF(c.x(),c.y()+120)).x()<b.right()+1 and b.contains(A.annot_local_point(a,QPointF(c.x(),c.y()+120))),"point dans la partie tournée = touché")
ok(not b.contains(A.annot_local_point(a,QPointF(c.x()+120,c.y()))),"point dans l'ancienne place = non touché")
# --- poignées de redimensionnement tournées, côté opposé immobile
hs=A.image_handles(a); fixed=hs["tl"]
start=QRectF(A.annot_bounds(a)); A.image_resize(a,"br",QPointF(hs["br"].x()+30,hs["br"].y()+30),start)
ok(math.hypot(A.image_handles(a)["tl"].x()-fixed.x(),A.image_handles(a)["tl"].y()-fixed.y())<1.0,"redimensionnement tourné : coin opposé immobile")
# --- rendu
a={"type":"image","pos":QPointF(100,100),"size":30,"u":1.0,"img":img,"rot":90.0,"color":"#000000"}
out=QImage(600,600,QImage.Format.Format_RGB32); out.fill(QColor("white"))
pp=QPainter(out); A.paint_annots(pp,[a],1.0,a); pp.end()
c=A.annot_bounds(a).center()
ok(QColor(out.pixel(int(c.x()),int(c.y())+100)).red()>150 and QColor(out.pixel(int(c.x())+100,int(c.y()))).green()>200,"rendu tourné : image verticale, ancienne place vide")
# --- visionneuse : geste complet
d=tempfile.mkdtemp(); im=QImage(600,800,QImage.Format.Format_RGB32); im.fill(QColor("white")); im.save(d+"/a.png")
sk=QImage(300,100,QImage.Format.Format_RGB32); sk.fill(QColor(0,0,200)); sk.save(d+"/s.png")
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=d+"/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([d+"/a.png"]); QTest.qWait(2000)
v=m.PageViewer(w,list(w.grid_order)[0]); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(500)
v.tab_text.click(); NM=Qt.KeyboardModifier.NoModifier; SH=Qt.KeyboardModifier.ShiftModifier; sc=v._scale()
QFileDialog.getOpenFileName=staticmethod(lambda *a,**k:(d+"/s.png",""))
v.set_annot_tool("image"); app.processEvents()
pt=QPointF(300*sc,300*sc); v.on_annot("press",pt,NM); v.on_annot("release",pt,NM)
a=v.annots[-1]; v.sel=a; v.set_annot_tool("select"); app.processEvents()
c=A.annot_bounds(a).center(); h=A.rotation_handle(a)
n0=len(v.history)
v.on_annot("press",QPointF(h.x()*sc,h.y()*sc),NM)
ok(getattr(v,"_rdrag",False),"appui sur la poignée = rotation")
tgt=QPointF((c.x()+80)*sc,(c.y()-60)*sc)
v.on_annot("move",tgt,NM); v.on_annot("release",tgt,NM)
exp=math.degrees(math.atan2(-60,80))+90
ok(abs(a.get("rot",0)-exp)<0.5,"angle libre appliqué (%.1f°)"%a.get("rot",0))
ok(len(v.history)==n0+1,"rotation annulable (historique)")
v.on_annot("press",QPointF(A.rotation_handle(a).x()*sc,A.rotation_handle(a).y()*sc),NM); v.on_annot("release",QPointF(0,0),NM)
ok(len(v.history)==n0+1,"simple clic sur la poignée : rien dans l'historique")
v.on_annot("press",QPointF(A.rotation_handle(a).x()*sc,A.rotation_handle(a).y()*sc),NM)
v.on_annot("move",QPointF((c.x()+90)*sc,(c.y()-30)*sc),SH); v.on_annot("release",QPointF(0,0),SH)
ok(a.get("rot")==90.0,"Maj dans la visionneuse : quart de tour")
ok(v._hit(QPointF(c.x(),c.y()+120)) is a and v._hit(QPointF(c.x()+120,c.y())) is None,"sélection par clic sur la partie tournée")
# --- vraie souris, outil Image actif : la signature posée reste sélectionnée, sa poignée est visible et se tire
from PyQt6.QtCore import QPoint
v.annots.clear(); v.sel=None; v.set_annot_tool("image"); app.processEvents()
C=v.canvas; L=Qt.MouseButton.LeftButton
QTest.mouseClick(C,L,pos=QPoint(int(300*sc),int(300*sc))); app.processEvents()
a=v.annots[-1]; ok(v.sel is a,"signature/image posée : reste sélectionnée (outil de pose actif)")
h=A.rotation_handle(a); g=C.grab().toImage(); ok(g.pixelColor(int(h.x()*sc),int(h.y()*sc)).name()=="#2a82da","poignée ronde visible à l'écran")
hp=QPoint(int(h.x()*sc),int(h.y()*sc)); QTest.mousePress(C,L,pos=hp); QTest.mouseMove(C,hp+QPoint(80,60)); QTest.mouseRelease(C,L,pos=hp+QPoint(80,60))
ok(a.get("rot") is not None and abs(a["rot"])>20,"vraie souris : la poignée fait pivoter (%.0f°)"%a.get("rot",0))
ok(v.sel is a,"sélection conservée après la rotation")
