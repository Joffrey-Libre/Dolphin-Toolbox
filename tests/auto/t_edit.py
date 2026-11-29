import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile, traceback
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
m.ask_text = m.pdf_viewer.ask_text = m.pdf_scan_ui.ask_text = lambda *a,**k:("Dupont",True)
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
NM=Qt.KeyboardModifier.NoModifier; sc=v._scale()
P=lambda x,y:QPointF(x*sc,y*sc)
seen={}
orig_exec=QDialog.exec
def fake_exec(self):
    seen["dlg"]=type(self).__name__; return 1
QDialog.exec=fake_exec
for tool in ("select","text"):
    v.annots.clear(); v.set_annot_tool("text"); v.on_annot("press",P(400,400),NM); v.on_annot("release",P(400,400),NM)
    a=v.annots[0]; c=m.annot_bounds(a).center()
    v.set_annot_tool(tool); seen.clear()
    try:
        v.canvas.on_annot("double",QPointF(c.x()*sc,c.y()*sc),NM)
        v.on_annot("double",QPointF(c.x()*sc,c.y()*sc),NM)
    except Exception: traceback.print_exc()
    ok(seen.get("dlg") is not None, f"outil {tool} : double-clic ouvre une fenêtre ({seen.get('dlg')})")
from PyQt6.QtCore import QPoint
for tool in ("select","text"):
    v.annots.clear(); v.set_annot_tool("text"); v.on_annot("press",P(400,400),NM); v.on_annot("release",P(400,400),NM)
    a=v.annots[0]; c=m.annot_bounds(a).center(); v.set_annot_tool(tool); seen.clear()
    pt=QPoint(int(c.x()*sc),int(c.y()*sc))
    QTest.mouseDClick(v.canvas, Qt.MouseButton.LeftButton, NM, pt)
    app.processEvents()
    ok(seen.get("dlg") is not None, f"[vrais événements] outil {tool} : double-clic ouvre une fenêtre ({seen.get('dlg')}) annots={len(v.annots)}")
