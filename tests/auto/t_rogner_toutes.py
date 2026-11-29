"""Rogner : case « Appliquer le même cadre à toutes les pages »."""
import os as _o, tempfile
import os, sys
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QDialog, QCheckBox, QMessageBox
from PyQt6.QtCore import QRect
from PyQt6.QtGui import QImage, QColor
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
d=tempfile.mkdtemp()
for n in "abc":
    im=QImage(900,1200,QImage.Format.Format_RGB32); im.fill(QColor("white")); im.save(f"{d}/{n}.png")
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=d+"/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([d+"/a.png",d+"/b.png",d+"/c.png"]); QTest.qWait(3000)
ids=list(w.grid_order); ok(len(ids)==3,"trois pages")
v=m.PageViewer(w,ids[0]); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(500)
seen={"box":False}
def ex(self):
    if self.windowTitle()=="Rogner la page":
        for c in self.findChildren(QCheckBox):
            if "toutes les pages" in c.text(): seen["box"]=True; c.setChecked(True)
        return QDialog.DialogCode.Accepted
    return 0
QDialog.exec=ex
QMessageBox.question=staticmethod(lambda *a,**k:QMessageBox.StandardButton.Yes)
v.btn_capture.click(); QTest.qWait(300)
c=v.canvas; v.on_zone_selected(QRect(c.width()//10,c.height()//10,c.width()*8//10,c.height()*8//10)); QTest.qWait(2500)
ok(seen["box"],"la case est proposée dans la fenêtre « Rogner la page »")
sizes=[QImage(w.page_entries[e]["source_path"]).size() for e in ids[1:]]
print(sizes)
ok(all(s.width()<900 and s.height()<1200 and s.width()>600 for s in sizes),"les deux autres pages sont rognées aussi")
ok(all(e in w.modified_entries for e in ids[1:]),"marquées modifiées (Restaurer possible)")
ok(abs(sizes[0].width()-sizes[1].width())<=1,"même cadre sur les deux pages")
os._exit(0)
