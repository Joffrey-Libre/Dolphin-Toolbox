"""Transparence du papier : curseur, aperçu, annulation, application à toutes les pages ; traits de tableau gardés."""
import os as _o, sys, tempfile
os=_o; os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtGui import QImage, QColor, QPainter, QFont, QPen
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m, pdf_annot as an
from PyQt6.QtGui import QPixmap
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
d=tempfile.mkdtemp()
def page(path):
    im=QImage(1240,1754,QImage.Format.Format_RGB32); im.fill(QColor(190,235,170)); p=QPainter(im)
    p.setFont(QFont("DejaVu Sans",30,QFont.Weight.Bold)); p.setPen(QColor(163,202,146)); p.drawText(300,300,"VERSO VU A TRAVERS")   # fantôme
    p.setPen(QPen(QColor(155,192,139),3))
    for y in range(1000,1400,60): p.drawLine(100,y,1100,y)
    for x in range(100,1101,250): p.drawLine(x,1000,x,1360)
    p.setPen(QColor(20,20,20)); p.setFont(QFont("DejaVu Sans",22)); p.drawText(100,1600,"Vrai texte noir")
    p.end(); im.save(path)
def lum(img,x,y): c=img.pixelColor(x,y); return c.red()+c.green()+c.blue()
# 1. moteur
for i in (1,2): page(f"{d}/p{i}.png")
pm=QPixmap(f"{d}/p1.png")
a=an.render_pipeline(pm,dict(an.DEFAULT_PARAMS,ghost=60),d,"t").toImage()
b=QImage(f"{d}/p1.png")
ghost_px=[(x,300+dy) for x in range(300,700,2) for dy in range(-30,0,2) if lum(b,x,300+dy)<lum(b,50,50)-30]
gone=sum(1 for (x,y) in ghost_px if lum(a,x,y)>=lum(a,50,50)-6)
ok(ghost_px and gone/len(ghost_px)>0.9,f"le verso fantôme disparaît ({gone}/{len(ghost_px)})")
ok(lum(a,300,1000)<lum(a,50,50)-60 and lum(a,350,1100)<lum(a,50,50)-60,"les traits du tableau sont gardés")
black=[(x,y) for x in range(100,300) for y in range(1570,1605) if lum(b,x,y)<150]
ok(black and all(lum(a,x,y)<200 for x,y in black[:50]),"le vrai texte noir est gardé")
ok(an.params_are_default(an.DEFAULT_PARAMS) and not an.params_are_default(dict(an.DEFAULT_PARAMS,ghost=10)),"ghost compte comme un réglage")
# 2. traits de tableau en auto
t=an.render_pipeline(pm,dict(an.DEFAULT_PARAMS,filter="auto"),d,"u").toImage()
ok(lum(t,50,50)>700 and lum(t,300,1000)<500 and lum(t,350,1100)<500,"filtre auto : papier blanc, traits du tableau bien visibles")
# 3. fenêtre : curseur, annulation, toutes les pages
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=d+"/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.show()
ids=[]
for i in (1,2):
    eid=w.next_entry_id; w.next_entry_id+=1
    w.page_entries[eid]={"thumb_path":f"{d}/p{i}.png","source_path":f"{d}/p{i}.png","source_page":None,"is_image":True,"rotation":0,"dpi":300}
    w.add_card_to_grid(eid,f"{d}/p{i}.png"); ids.append(eid)
v=m.PageViewer(w,ids[0]); v.resize(1000,800); v.show(); QTest.qWait(800)
v.sl_ghost.setValue(60); QTest.qWait(300)
ok(v.params["ghost"]==60,"le curseur règle la transparence")
v.sl_ghost.sliderReleased.emit(); QTest.qWait(100)
ok(v.btn_undo.isEnabled(),"réglage annulable")
v.reset_params(); QTest.qWait(200)
ok(v.params["ghost"]==0 and v.sl_ghost.value()==0,"Réinitialiser remet la transparence à 0")
v.sl_ghost.setValue(60)
QMessageBox.question=staticmethod(lambda *a,**k:QMessageBox.StandardButton.Yes)
n=w.apply_params_to_pages(dict(an.DEFAULT_PARAMS,ghost=60),ids[0])
ok(n==1 and ids[1] in w.modified_entries and ids[0] not in w.modified_entries,"appliqué aux autres pages seulement")
out=QImage(w.page_entries[ids[1]]["source_path"])
ok(not out.isNull() and lum(out,300,1000)<lum(out,50,50)-60,"l'autre page garde son tableau et est nettoyée")
import os as _x; _x._exit(0)
