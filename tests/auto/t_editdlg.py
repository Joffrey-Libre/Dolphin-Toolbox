import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QDialog, QPlainTextEdit
from PyQt6.QtCore import QPointF, Qt, QTimer, QPoint
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=DATA+"/test_ia.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([w.pdf_path]); QTest.qWait(3000)
eid=list(w.grid_order)[0]
v=m.PageViewer(w,eid); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(500)
m.ask_text = m.pdf_viewer.ask_text = m.pdf_scan_ui.ask_text = lambda *a,**k:("Dupont Jean",True)
NM=Qt.KeyboardModifier.NoModifier; sc=v._scale()
v.set_annot_tool("text"); v.on_annot("press",QPointF(400*sc,400*sc),NM); v.on_annot("release",QPointF(400*sc,400*sc),NM)
a=v.annots[0]; c=m.annot_bounds(a).center()
res={}
def probe():
    print("probe",[type(d).__name__+str(d.isVisible()) for d in app.topLevelWidgets()],flush=True)
    for d in app.topLevelWidgets():
        if isinstance(d,QDialog) and d.isVisible() and d.windowTitle().startswith("Modifier"):
            e=d.findChild(QPlainTextEdit)
            print("dlg",d.windowTitle(),e,flush=True)
            if e is None: continue
            res["txt"]=e.toPlainText()
            d.grab().save(TMP+"/dlg.png"); d.reject(); return
    QTimer.singleShot(100,probe)
QTimer.singleShot(300,probe)
QTest.mouseDClick(v.canvas, Qt.MouseButton.LeftButton, NM, QPoint(int(c.x()*sc),int(c.y()*sc)))
print(res, len(v.annots), [x.get("text") for x in v.annots])
