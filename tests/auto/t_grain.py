"""Atténuer le grain : le papier devient plus lisse, les lettres et les traits fins restent nets."""
import os as _o, sys, tempfile, random
os=_o; os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QImage, QColor, QPainter, QFont
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m, pdf_annot as an
from PyQt6.QtGui import QPixmap
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
d=tempfile.mkdtemp(); random.seed(3)
W,H=1200,1700
im=QImage(W,H,QImage.Format.Format_RGB32); im.fill(QColor(190,235,170))
for _ in range(120000):                       # grain : points un peu plus clairs ou sombres
    x,y=random.randrange(W),random.randrange(H); v=random.randint(-9,9); c=im.pixelColor(x,y)
    im.setPixelColor(x,y,QColor(max(0,min(255,c.red()+v)),max(0,min(255,c.green()+v)),max(0,min(255,c.blue()+v))))
p=QPainter(im); p.setPen(QColor(25,25,25)); p.setFont(QFont("DejaVu Sans",22)); p.drawText(100,300,"Nom, Prénom de l'élève : 1ere ASSP"); p.drawLine(100,400,1000,400); p.end()
pm=QPixmap.fromImage(im)
def std(img,x,y,w,h):
    vals=[img.pixelColor(i,j).green() for i in range(x,x+w,2) for j in range(y,y+h,2)]; mu=sum(vals)/len(vals); return (sum((v-mu)**2 for v in vals)/len(vals))**.5
out=an.render_pipeline(pm,dict(an.DEFAULT_PARAMS,denoise=60),d,"g").toImage()
s0,s1=std(im,600,900,400,400),std(out,600,900,400,400)
ok(s1<s0*0.55,f"le grain du papier baisse nettement ({s0:.1f} -> {s1:.1f})")
def dark(img): return sum(1 for i in range(100,700) for j in range(270,310) if img.pixelColor(i,j).lightness()<90)
ok(dark(out)>0.8*dark(im),f"les lettres restent noires ({dark(im)} -> {dark(out)} pixels sombres)")
ok(out.pixelColor(500,400).lightness()<90 and out.pixelColor(500,399).lightness()>60,"le trait fin reste net")
ok(an.params_are_default(an.DEFAULT_PARAMS) and not an.params_are_default(dict(an.DEFAULT_PARAMS,denoise=5)),"le grain compte comme un réglage")
# fenêtre
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=d+"/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.show()
im.save(d+"/p.png"); eid=w.next_entry_id; w.next_entry_id+=1
w.page_entries[eid]={"thumb_path":d+"/p.png","source_path":d+"/p.png","source_page":None,"is_image":True,"rotation":0,"dpi":300}; w.add_card_to_grid(eid,d+"/p.png")
v=m.PageViewer(w,eid); v.resize(1000,800); v.show(); QTest.qWait(700)
v.sl_denoise.setValue(40); QTest.qWait(300); ok(v.params["denoise"]==40,"le curseur règle le grain")
v.reset_params(); QTest.qWait(200); ok(v.params["denoise"]==0 and v.sl_denoise.value()==0,"Réinitialiser remet le grain à 0")
import os as _x; _x._exit(0)
