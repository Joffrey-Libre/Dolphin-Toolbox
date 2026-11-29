import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=DATA+"/test_ia.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.show(); app.processEvents()
w.import_paths([w.pdf_path]); QTest.qWait(2500)
asked=[]; QMessageBox.exec=lambda self:asked.append(1) or 0
seen={}
w.run_viewer=lambda dlg: seen.update(title=dlg.windowTitle(), path=dlg.pdf_path, origin=dlg.origin_path)
w.open_form_dialog(w.form_source_for(list(w.grid_order)[0]))
print("question posée:",bool(asked),"|",seen)
from PyQt6.QtWidgets import QFileDialog; QFileDialog.getOpenFileName=staticmethod(lambda *a,**k:('','')); QFileDialog.getOpenFileNames=staticmethod(lambda *a,**k:([],''))
w.open_form_dialog(False); print("clic bouton (bool) -> question posée:",bool(asked))

sys.stdout.flush(); os._exit(0)   # le processus ne se termine pas seul (fenêtre laissée ouverte)
