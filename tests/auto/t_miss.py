import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QDialog
from PyQt6.QtCore import QPointF, Qt, QPoint
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=DATA+"/test_ia.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([w.pdf_path]); QTest.qWait(3000)
eid=list(w.grid_order)[0]
v=m.PageViewer(w,eid); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(500)
calls=[]
m.ask_text = m.pdf_viewer.ask_text = m.pdf_scan_ui.ask_text = lambda *a,**k:(calls.append("ask_text"),("Dupont Jean",True))[1]
seen=[]
QDialog.exec=lambda self:(seen.append(self.windowTitle()),1)[1]
NM=Qt.KeyboardModifier.NoModifier; sc=v._scale()
v.set_annot_tool("text"); v.on_annot("press",QPointF(400*sc,400*sc),NM); v.on_annot("release",QPointF(400*sc,400*sc),NM)
a=v.annots[0]; b=m.annot_bounds(a)
calls.clear()
for dx,dy in ((0,0),(-5,-5),(3,-6),(b.width()+5,b.height()+5)):
    seen.clear(); n=len(v.annots)
    pt=QPoint(int((b.x()+dx)*sc) if dx<=0 else int((b.x()+dx)*sc), int((b.y()+(b.height()/2 if dy==0 else dy))*sc))
    if dx==0: pt=QPoint(int((b.x()+b.width()/2)*sc),pt.y())
    QTest.mouseDClick(v.canvas, Qt.MouseButton.LeftButton, NM, pt); app.processEvents()
    print("OK  " if (seen and seen[0].startswith("Modifier") and len(v.annots)==n and not calls) else "ÉCHEC", (dx,dy), seen, len(v.annots), calls)
