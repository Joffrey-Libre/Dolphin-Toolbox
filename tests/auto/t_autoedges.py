import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile, random
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
os.environ["PATH"]=DATA+"/fakebin3:"+os.environ["PATH"]
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtGui import QImage, QPainter, QColor, QFont
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
def page(streak):
    img=QImage(1275,1754,QImage.Format.Format_RGB32); img.fill(QColor(250,250,250))
    p=QPainter(img); p.setPen(QColor(20,20,20)); p.setFont(QFont("DejaVu Sans",14))
    for i in range(30): p.drawText(120,150+i*45,"Isolation du mur de la chambre : 4,00 m x 3,00 m")
    p.end()
    if streak:
        random.seed(2)
        for y in range(1754):
            if random.random()<0.8:
                for x in range(9,14): img.setPixelColor(x,y,QColor(0,0,0))
    return img
page(True).save("/tmp/streakpage.png"); page(False).save("/tmp/cleanpage.png")
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=DATA+"/test_ia.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.show(); app.processEvents()
QMessageBox.critical=lambda *a,**k:print("ERR",a[2]); QMessageBox.warning=lambda *a,**k:print("WARN",a[2])
ok(w.auto_edges_checkbox.isChecked(),"case cochée par défaut")
n0=len(w.page_entries)
w.perform_scan("hpaio:/net/X","Color",300,"Test"); QTest.qWait(1500)
ids=list(w.page_entries)[n0:]; e=w.page_entries[ids[0]]
sz=QImage(e["source_path"]).size(); print("page avec trait :",sz.width(),sz.height())
ok(sz.width()<1275-14 and sz.width()>1275-60 and sz.height()==1754,"trait retiré, rien d'autre rogné")
ok(ids[0] in w.original_entries and w.restore_original(ids[0]) and QImage(w.page_entries[ids[0]]["source_path"]).width()==1275,"« Restaurer » rend l'original")
os.environ["FAKE_IMG"]="/tmp/cleanpage.png"; n1=len(w.page_entries)
w.perform_scan("hpaio:/net/X","Color",300,"Test"); QTest.qWait(1500)
i2=list(w.page_entries)[n1]; ok(QImage(w.page_entries[i2]["source_path"]).size().width()==1275 and i2 not in w.modified_entries,"page propre : intacte, non marquée modifiée")
w.auto_edges_checkbox.setChecked(False); os.environ["FAKE_IMG"]="/tmp/streakpage.png"; n2=len(w.page_entries)
w.perform_scan("hpaio:/net/X","Color",300,"Test"); QTest.qWait(1500)
i3=list(w.page_entries)[n2]; ok(QImage(w.page_entries[i3]["source_path"]).width()==1275,"case décochée : rien n'est fait")
