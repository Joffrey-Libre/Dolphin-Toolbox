import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QDialog
from PyQt6.QtGui import QImage, QColor, QPainter
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
d=tempfile.mkdtemp(); paths=[]
for i in range(4):
    im=QImage(600,800,QImage.Format.Format_RGB32); im.fill(QColor("white")); p=QPainter(im); p.fillRect(100,100,300,40,QColor(30*i+20,30,30)); p.end(); pth=f"{d}/s{i}.png"; im.save(pth); paths.append(pth)
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=d+"/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths(paths); QTest.qWait(2500)
for c in w.cards.values(): c.checkbox.setChecked(True)
w.refresh_order_list(); QTest.qWait(300)
def snap(i): 
    it=w.order_list.item(i); return it.icon().pixmap(100,130).toImage()
before=[snap(i) for i in range(4)]
last=w.grid_order[-1]
def _ex(self): self.slider.setValue(-50); return QDialog.DialogCode.Accepted
m.StraightenDialog.exec=_ex
v=m.PageViewer(w,last); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(500)
v.rotate(); QTest.qWait(300)
v.accept(); QTest.qWait(800)
after=[snap(i) for i in range(4)]
for i in range(4): print(i,"changée" if before[i]!=after[i] else "identique", w.page_entries[w.grid_order[i]]["thumb_path"][-30:])
ok(after[3].width()>after[3].height() or after[3]!=before[3],"vignette pivotée suivie dans Ordre final: %dx%d -> %dx%d"%(before[3].width(),before[3].height(),after[3].width(),after[3].height()))
