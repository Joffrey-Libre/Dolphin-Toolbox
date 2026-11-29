"""Fenêtre « Numériser » : quand le chargeur est choisi, la fenêtre grandit et aucun texte n'est coupé."""
import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data")
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
os.environ["PATH"]=DATA+"/fakebin:"+os.environ["PATH"]
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QDialog, QComboBox, QLabel
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
open("/tmp/fake_scan.log","w").close()
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=DATA+"/test_ia.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.show(); app.processEvents()
res={}
def cut(d):
    out=[]
    for l in d.findChildren(QLabel):
        if l.isVisible() and l.wordWrap() and l.text():
            need=l.heightForWidth(l.width())
            if l.height()<need-1: out.append((l.text()[:30],l.height(),need))
    return out
def fake_exec(self):
    if self.windowTitle()=="Numériser" and self.findChild(QComboBox):
        self.show(); QTest.qWait(150)
        combos=self.findChildren(QComboBox)
        res["avant"]=cut(self)
        if combos[1].findData("ADF")>=0: combos[1].setCurrentIndex(combos[1].findData("ADF"))
        QTest.qWait(300); app.processEvents()
        res["adf"]=not combos[1].isHidden() and combos[1].currentData()=="ADF"
        res["apres"]=cut(self)
        return 0
    return 0
QDialog.exec=fake_exec
m.QProgressDialog.show=lambda s:None
w.scan_and_add(); app.processEvents()
ok(res.get("adf"),"chargeur choisi dans la fenêtre")
ok(res.get("avant")==[],f"à l'ouverture, aucun texte coupé {res.get('avant')}")
ok(res.get("apres")==[],f"avec le chargeur (note « vitre vide »), aucun texte coupé {res.get('apres')}")
sys.stdout.flush(); os._exit(0)
