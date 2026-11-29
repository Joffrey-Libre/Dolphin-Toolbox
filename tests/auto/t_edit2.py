import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QDialog
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=DATA+"/test_ia.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([w.pdf_path]); QTest.qWait(3000)
eid=list(w.grid_order)[0]
v=m.PageViewer(w,eid); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(500)
m.ask_text = m.pdf_viewer.ask_text = m.pdf_scan_ui.ask_text = lambda *a,**k:("Dupont Jean\nsecond",True)
NM=Qt.KeyboardModifier.NoModifier; sc=v._scale(); P=lambda x,y:QPointF(x*sc,y*sc)
v.set_annot_tool("text"); v.on_annot("press",P(400,400),NM); v.on_annot("release",P(400,400),NM)
a=v.annots[0]; print("annot:",{k:a[k] for k in a if k!="img"})
n=[0]
def fake_exec(self):
    n[0]+=1; self.show(); app.processEvents(); self.grab().save(f"{TMP}/edit_dlg{n[0]}.png"); print("dialog",self.windowTitle(),self.size()); return 1
QDialog.exec=fake_exec
v.set_annot_tool("select")
c=m.annot_bounds(a).center()
v.on_annot("double",QPointF(c.x()*sc,c.y()*sc),NM)
