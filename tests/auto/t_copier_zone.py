import os as _o, tempfile as _t
# « Copier la zone » + « Coller » : une partie d'une page est copiée comme image, puis posée sur une autre page (redimensionnable)
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QImage, QColor, QPainter
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m, pdf_annot
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
d=tempfile.mkdtemp()
A=QImage(800,1000,QImage.Format.Format_RGB32); A.fill(QColor("white")); p=QPainter(A); p.fillRect(40,900,720,14,QColor(0,0,0)); p.end(); A.save(d+"/a.png")
B=QImage(800,1000,QImage.Format.Format_RGB32); B.fill(QColor("white")); B.save(d+"/b.png")
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=d+"/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([d+"/a.png",d+"/b.png"]); QTest.qWait(2500)
order=list(w.grid_order)
va=m.PageViewer(w,order[0]); va.resize(1300,800); va.show(); app.processEvents(); QTest.qWait(500)
ok(va.btn_copyzone.isEnabled() and va.btn_paste.isEnabled(),"boutons Copier la zone / Coller présents")
ok("copiée" in va.btn_copyzone.toolTip() and "Coller" in va.btn_copyzone.toolTip(),"info-bulle")
va.btn_copyzone.click(); app.processEvents(); ok(va.tool=="copyzone" and va.btn_copyzone.isChecked(),"outil actif")
cw,ch=va.canvas.width(),va.canvas.height(); kx,ky=cw/800.0,ch/1000.0
va.on_zone_selected(QRectF(30*kx,890*ky,740*kx,34*ky)); app.processEvents()
clip=getattr(w,"_zone_clip",None)
ok(clip is not None and abs(clip["img"].width()-740)<6 and abs(clip["img"].height()-34)<6,"zone copiée à la bonne taille ("+(str(clip["img"].size()) if clip else "-")+")")
ok(not va.btn_copyzone.isChecked(),"outil désactivé après la copie")
ok(not app.clipboard().image().isNull(),"image aussi dans le presse-papiers")
# coller sur l'autre page
va.close(); app.processEvents()
vb=m.PageViewer(w,order[1]); vb.resize(1300,800); vb.show(); app.processEvents(); QTest.qWait(500)
n=len(vb.annots); vb.btn_paste.click(); app.processEvents()
a=vb.annots[-1] if vb.annots else None
ok(len(vb.annots)==n+1 and a["type"]=="image" and vb.sel is a,"zone collée, sélectionnée")
bd=pdf_annot.annot_bounds(a)
ok(abs(bd.width()-740)<12 and abs(bd.height()-34)<6,"même taille que sur la page d'origine ("+str(round(bd.width()))+"x"+str(round(bd.height()))+")")
# redimensionnable par les poignées
sc=vb._scale(); NM=Qt.KeyboardModifier.NoModifier
vb.set_annot_tool("select", keep_selection=True); vb.sel=a
h=pdf_annot.image_handles(a)["b"]; P=lambda q:QPointF(q.x()*sc,q.y()*sc)
vb.on_annot("press",P(h),NM); vb.on_annot("move",P(QPointF(h.x(),h.y()+20)),NM); vb.on_annot("release",P(QPointF(h.x(),h.y()+20)),NM)
ok(pdf_annot.annot_bounds(a).height()>bd.height()+15,"redimensionnable (poignée du bas)")
# pixels : le trait noir est bien dessiné dans la page
out=QImage(vb.base_pix.width(),vb.base_pix.height(),QImage.Format.Format_RGB32); out.fill(QColor("white"))
pp=QPainter(out); pdf_annot.paint_annots(pp,vb.annots,1.0,None); pp.end()
c=pdf_annot.annot_bounds(a); y=int(c.center().y()); x=int(c.center().x())
ok(QColor(out.pixel(x,y)).red()<60,"trait noir visible sur la page")
vb.undo(); QTest.qWait(100); vb.undo(); QTest.qWait(100)
ok(not any(q["type"]=="image" for q in vb.annots),"Annuler retire la zone collée")
# rien à coller
w._zone_clip=None; app.clipboard().clear(); n=len(vb.annots); vb.btn_paste.click(); app.processEvents()
ok(len(vb.annots)==n,"rien dans le presse-papiers : rien n'est posé")
