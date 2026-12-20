import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
os.environ["PATH"]=DATA+"/fakebin3:"+os.environ["PATH"]
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtGui import QImage, QColor
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
def img(col,path): i=QImage(300,400,QImage.Format.Format_RGB32); i.fill(QColor(*col)); i.save(path)
img((200,40,40),"/tmp/scanA.png"); img((40,40,200),"/tmp/scanB.png")
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=DATA+"/test_ia.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.show(); app.processEvents()
w.auto_edges_checkbox.setChecked(False)
QMessageBox.question=lambda *a,**k:QMessageBox.StandardButton.Yes
m.ask_text = m.pdf_viewer.ask_text = m.pdf_scan_ui.ask_text = lambda *a,**k:("essai",True)
os.environ["FAKE_IMG"]="/tmp/scanA.png"
w.perform_scan("hpaio:/net/X","Color",300,"T"); QTest.qWait(800)
for c in w.cards.values(): c.checkbox.setChecked(True)
w.refresh_order_list(); QTest.qWait(300)
def order_color():
    it=w.order_list.item(0); pm=it.icon().pixmap(100,130).toImage(); c=pm.pixelColor(pm.width()//2,pm.height()//2); return c.red(),c.blue()
print("avant",order_color())
w.has_unsaved_work = lambda: False; w.close_document()
os.environ["FAKE_IMG"]="/tmp/scanB.png"
w.perform_scan("hpaio:/net/X","Color",300,"T"); QTest.qWait(800)
for c in w.cards.values(): c.checkbox.setChecked(True)
w.refresh_order_list(); QTest.qWait(300)
r,b=order_color(); print("après",r,b); ok(b>r,"« Ordre final » montre le NOUVEAU scan (bleu)")
