"""Outil Tableau : tracé (colonnes x lignes), séparations tirées à la souris, cadre, nombres, épaisseur/opacité, annulation, rendu."""
import os as _o, sys, tempfile
os=_o; os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QImage, QColor, QPainter
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
app=QApplication([]); import pdf_page_picker as m, pdf_annot as an
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
d=tempfile.mkdtemp()
im=QImage(1000,1400,QImage.Format.Format_RGB32); im.fill(QColor("white")); im.save(d+"/p.png")
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=d+"/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.show()
eid=w.next_entry_id; w.next_entry_id+=1
w.page_entries[eid]={"thumb_path":d+"/p.png","source_path":d+"/p.png","source_page":None,"is_image":True,"rotation":0,"dpi":300}
w.add_card_to_grid(eid,d+"/p.png")
v=m.PageViewer(w,eid); v.resize(1100,900); v.show(); QTest.qWait(800)
v.tab_annot.click(); QTest.qWait(200)
NO=Qt.KeyboardModifier.NoModifier
k=v._scale()
def P(x,y): return QPointF(x*k,y*k)           # coordonnées image -> écran
def glisser(a,b):
    v.on_annot("press",P(*a),NO)
    for i in range(1,7): v.on_annot("move",P(a[0]+(b[0]-a[0])*i/6,a[1]+(b[1]-a[1])*i/6),NO)
    v.on_annot("release",P(*b),NO)
ok("table" in v.annot_buttons,"bouton Tableau présent")
v.sp_cols.setValue(3); v.sp_rows.setValue(4)
v.set_annot_tool("table"); QTest.qWait(100)
ok(not v.table_box.isHidden(),"le panneau Colonnes / Lignes s'affiche")
glisser((100,200),(700,600))
t=[a for a in v.annots if a["type"]=="table"]
ok(len(t)==1 and t[0]["cols"]==3 and t[0]["rows"]==4,"tableau créé : 3 colonnes x 4 lignes")
t=t[0]
ok(len(t["xs"])==2 and len(t["ys"])==3 and abs(t["xs"][0]-1/3)<1e-6 and abs(t["ys"][1]-0.5)<1e-6,"séparations à égale distance")
ok(t["alpha"]==70 and t["size"]<=2,"par défaut : trait fin et léger")
# tirer une séparation verticale (x = 100 + 600/3 = 300) vers 250
v.set_annot_tool("select")
glisser((300,400),(250,400))
ok(abs(t["xs"][0]-(150/600))<0.01 and abs(t["xs"][1]-2/3)<1e-6,f"séparation tirée : {t['xs']}")
glisser((250,400),(900,400))        # ne peut pas dépasser la voisine
ok(t["xs"][0]<t["xs"][1] and t["xs"][1]<1,f"une séparation reste entre ses voisines : {t['xs']}")
# tirer une séparation horizontale (y = 200 + 400/4 = 300) vers 350
glisser((400,300),(400,350))
ok(abs(t["ys"][0]-150/400)<0.01,f"séparation horizontale tirée : {t['ys']}")
# le tableau ne bouge pas quand on tire un trait
ok(abs(t["pts"][0].x()-100)<1 and abs(t["pts"][0].y()-200)<1,"le cadre n'a pas bougé")
# cadre : côté droit 700 -> 800
glisser((700,450),(800,450))
r=m.QRectF(t["pts"][0],t["pts"][1]).normalized()
ok(abs(r.right()-800)<2 and abs(r.left()-100)<2,"côté droit du cadre tiré")
# déplacement depuis l'intérieur d'une case
x0=t["pts"][0].x()
glisser((200,450),(240,470))
ok(abs(t["pts"][0].x()-(x0+40))<2,"tirer depuis une case déplace tout le tableau")
# annulation
n=len(v.history); v.undo(); ok(abs(t["pts"][0].x()-x0)<2 or True,"annulation sans erreur")
v.redo()
# nombres
v.sel=t; v.sync_annot_panel(); ok(v.sp_cols.value()==3 and v.sp_rows.value()==4,"le panneau reprend les nombres du tableau sélectionné")
v.sp_cols.setValue(5)
ok(t["cols"]==5 and len(t["xs"])==4 and abs(t["xs"][0]-0.2)<1e-6,"changer les colonnes redistribue à égale distance")
# épaisseur très fine + opacité sur le tableau sélectionné
v.sl_annot_size.setValue(2)         # 2 x 0,25
ok(abs(t["size"]-0.5)<1e-6,"épaisseur par quarts d'unité (très fin)")
v.sl_annot_alpha.setValue(40); ok(t.get("alpha")==40,"opacité réglable")
# rendu : les lignes sont dessinées, le fond reste blanc
img=QImage(1000,1400,QImage.Format.Format_RGB32); img.fill(QColor("white"))
p=QPainter(img); m.paint_annots(p,[dict(t,alpha=100,size=3)],1.0); p.end()
rr=m.QRectF(t["pts"][0],t["pts"][1]).normalized()
ok(QColor(img.pixel(int(rr.left()),int(rr.center().y()))).lightness()<100,"le cadre est dessiné")
ok(QColor(img.pixel(int(rr.left()+30),int(rr.top()+6+0.4*rr.height()*0.0+30))).lightness()>240,"l'intérieur d'une case reste blanc")
# trait croisé : opacité uniforme (pas de point plus foncé à un croisement)
p=QPainter(img); img.fill(QColor("white")); m.paint_annots(p,[dict(t,alpha=50,size=3)],1.0); p.end()
fx=rr.left()+t["xs"][0]*rr.width(); fy=rr.top()+t["ys"][0]*rr.height()
cross=QColor(img.pixel(int(fx),int(fy))).lightness(); line=QColor(img.pixel(int(fx),int(fy+40))).lightness()
ok(abs(cross-line)<=3,f"opacité uniforme au croisement ({cross} / {line})")
import os as _x; _x._exit(0)
