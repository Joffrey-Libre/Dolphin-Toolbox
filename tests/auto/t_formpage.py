import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=DATA+"/test_ia.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.show(); app.processEvents()
w.import_paths([w.pdf_path]); QTest.qWait(2500)
e2=list(w.grid_order)[1]; seen={}
def rv(dlg):
    dlg.resize(900,700); dlg.show(); QTest.qWait(1200); seen["scroll"]=dlg.scroll.verticalScrollBar().value(); seen["p2y"]=dlg.pages[1].y()
w.run_viewer=rv
w.open_form_dialog(w.form_source_for(e2), w.page_entries[e2]["source_page"])
print("défilement:",seen, "OK" if seen.get("scroll",0)>0 and abs(seen["scroll"]-seen["p2y"])<40 else "ÉCHEC")
