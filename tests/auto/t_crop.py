import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QDialog, QDoubleSpinBox
from PyQt6.QtCore import QRect
from PyQt6.QtGui import QImage, QColor
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
d=tempfile.mkdtemp(); im=QImage(900,1200,QImage.Format.Format_RGB32); im.fill(QColor("white")); im.save(d+"/a.png")
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=d+"/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([d+"/a.png"]); QTest.qWait(2000)
eid=list(w.grid_order)[0]
v=m.PageViewer(w,eid); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(500)
ok(v.btn_capture.text().replace("\n"," ")=="Rogner","bouton renommé Rogner")
seen={}
def ex(self):
    if self.windowTitle()=="Rogner la page":
        sp=self.findChildren(QDoubleSpinBox); seen["vals"]=[s.value() for s in sp]
        sp[0].setValue(sp[0].value()+5)   # haut +5 mm
        seen["after"]=[s.value() for s in sp]; seen["pm"]=True
        return QDialog.DialogCode.Accepted
    return 0
QDialog.exec=ex
v.btn_capture.click(); QTest.qWait(300)
c=v.canvas
# rectangle tracé en coordonnées canvas : un quart central
r=QRect(c.width()//4,c.height()//4,c.width()//2,c.height()//2)
w0=v.base_pix.width(); h0=v.base_pix.height()
v.on_zone_selected(r); QTest.qWait(500)
print(seen)
ok(seen.get("pm"),"fenêtre de réglage fin ouverte")
npx=v.baked_full()
print("taille après :",npx.width(),npx.height(),"avant",w0,h0)
ok(abs(npx.width()-w0/2)<w0*0.03 and npx.height()<h0/2,"rogné : largeur ≈ moitié, hauteur réduite de 5 mm de plus")
