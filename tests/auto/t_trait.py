import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
# Outil « Trait » (annoter) : épaisseur réglable, redressement des traits presque droits, déplacement, fusion dans l'image.
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QImage, QColor
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
d=tempfile.mkdtemp(); im=QImage(600,800,QImage.Format.Format_RGB32); im.fill(QColor("white")); im.save(d+"/a.png")
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=d+"/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([d+"/a.png"]); QTest.qWait(2000)
v=m.PageViewer(w,list(w.grid_order)[0]); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(500)
v.tab_annot.click(); NM=Qt.KeyboardModifier.NoModifier; SH=Qt.KeyboardModifier.ShiftModifier; sc=v._scale()
ok("line" in v.annot_buttons,"bouton « Trait » présent dans l'onglet Annoter")
v.set_annot_tool("line"); ok(v.lb_size_name.text()=="Épaisseur :","le curseur s'appelle « Épaisseur »")
def tracer(x0,y0,x1,y1,mods=NM):
    v.on_annot("press",QPointF(x0*sc,y0*sc),mods); v.on_annot("move",QPointF(x1*sc,y1*sc),mods); v.on_annot("release",QPointF(x1*sc,y1*sc),mods); return v.annots[-1] if v.annots else None
a=tracer(100,200,400,203)
ok(a is not None and a["type"]=="line","un trait est créé")
ok(abs(a["pts"][-1].y()-a["pts"][0].y())<0.01,"trait presque horizontal : redressé")
a2=tracer(100,300,103,500); ok(abs(a2["pts"][-1].x()-a2["pts"][0].x())<0.01,"trait presque vertical : redressé")
a3=tracer(100,400,300,500); ok(abs(a3["pts"][-1].y()-a3["pts"][0].y())>50,"trait oblique : laissé tel quel")
a4=tracer(100,600,300,630,SH); ok(abs((a4["pts"][-1].y()-a4["pts"][0].y())-0)<0.01 or abs(abs(a4["pts"][-1].y()-a4["pts"][0].y())-abs(a4["pts"][-1].x()-a4["pts"][0].x()))<0.5,"Maj : angle de 0° ou 45°")
n=len(v.annots); tracer(50,50,51,50); ok(len(v.annots)==n,"un simple clic ne laisse pas de trait")
# épaisseur
v.annots=[]; v.sl_annot_size.setValue(40); a=tracer(100,200,400,200); ok(a["size"]==10,"épaisseur 10 retenue (curseur par quarts)")
v.sl_annot_size.setValue(8); b=tracer(100,300,400,300); ok(b["size"]==2,"épaisseur 2 pour le suivant")
# sélection puis changement d'épaisseur
v.set_annot_tool("select"); v.on_annot("press",QPointF(250*sc,200*sc),NM); v.on_annot("release",QPointF(250*sc,200*sc),NM)
ok(v.sel is not None and v.sel["type"]=="line","trait sélectionnable")
v.sl_annot_size.setValue(20); ok(v.sel["size"]==5,"épaisseur du trait sélectionné modifiable")
# réglage juste après le tracé (sans passer par Sélection) : épaisseur fine (quarts) et opacité
v.annots=[]; v.set_annot_tool("line"); v.sl_annot_size.setValue(12); z=tracer(100,500,400,500)
ok(abs(z["size"]-3.0)<0.01,"curseur 12 → épaisseur 3 (quarts d'unité)")
v.sl_annot_size.setValue(1); ok(abs(z["size"]-0.25)<0.01,"épaisseur minimale : un quart d'unité, juste après le tracé")
ok(v.sl_annot_alpha.isVisibleTo(v) and v.lb_size_name.text()=="Épaisseur :","curseur d'opacité visible pour le trait")
v.sl_annot_alpha.setValue(40); ok(z.get("alpha")==40,"opacité 40 % appliquée au dernier trait")
z2=tracer(100,600,400,600); ok(z2.get("alpha")==40,"les traits suivants gardent l'opacité choisie")
v.sl_annot_alpha.setValue(100); ok("alpha" not in z2,"100 % = trait plein")
# la sélection garde ses propres valeurs
v.annots=[]; v.sl_annot_alpha.setValue(40); a=tracer(100,200,400,200); b=tracer(100,300,400,300); v.set_annot_tool("select")
v.on_annot("press",QPointF(250*sc,200*sc),NM); v.on_annot("release",QPointF(250*sc,200*sc),NM); ok(v.sel is a and v.sl_annot_alpha.value()==40,"sélection : le curseur reprend l'opacité du trait")
v.sl_annot_alpha.setValue(80); ok(a["alpha"]==80 and b["alpha"]==40,"seul le trait sélectionné change")
v.annots=[]
v.set_annot_tool("line"); v.sl_annot_alpha.setValue(100); v.sl_annot_size.setValue(40); a=tracer(100,200,400,200); b=tracer(100,300,400,300); b["size"]=2.0
v.set_annot_tool("select"); v.on_annot("press",QPointF(250*sc,200*sc),NM); v.on_annot("release",QPointF(250*sc,200*sc),NM)
v.sl_annot_size.setValue(20)
# fusion dans l'image
v.ensure_flat(); img=v.base_pix.toImage()
def noir(x,y): return QColor(img.pixel(int(x),int(y))).lightness()<80
ok(noir(250,200),"trait fondu dans l'image")
ok(not noir(250,250),"rien entre les traits")
# plus épais qu'un trait de 2 : compte les pixels sombres d'une colonne
col=lambda x:sum(1 for y in range(180,220) if QColor(img.pixel(x,y)).lightness()<128)
col2=lambda x:sum(1 for y in range(280,320) if QColor(img.pixel(x,y)).lightness()<128)
ok(col(250)>col2(250),f"le trait épais ({col(250)} px) est plus large que le fin ({col2(250)} px)")
sys.stdout.flush(); os._exit(0)
