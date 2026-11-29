import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile, subprocess, json
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
os.environ["PATH"]=DATA+"/fakelp:"+DATA+"/fakebin2:"+os.environ["PATH"]
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QMessageBox, QDialog, QPushButton
from PyQt6.QtPrintSupport import QPrinterInfo
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m, pdf_print as P, printer_calibration as pc
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
open("/tmp/fake_lp.args","w").close()
LP="device for Smart_Tank_7300-HP: hp:/net/Smart_Tank_7300_series?ip=192.168.1.49\n"
o=P._run; P._run=lambda cmd,timeout=6:(0,LP) if cmd[:2]==["lpstat","-v"] else (0,"Duplex/Double-Sided Printing: DuplexNoTumble *None\n") if cmd[:1]==["lpoptions"] else o(cmd,timeout)
QPrinterInfo.availablePrinterNames=staticmethod(lambda:["Smart_Tank_7300-HP"])
QPrinterInfo.defaultPrinterName=staticmethod(lambda:"Smart_Tank_7300-HP")
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=DATA+"/test_ia.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.show(); app.processEvents()
w.import_paths([w.pdf_path]); QTest.qWait(4000)
for c in w.cards.values(): c.checkbox.setChecked(True)
shown=[]
def mbox_exec(self):
    shown.append(self.text())
    for b in self.buttons():
        if self.buttonRole(b)==QMessageBox.ButtonRole.AcceptRole: b.click(); return 0
    return 0
QMessageBox.exec=mbox_exec
QMessageBox.warning=lambda *a,**k:(shown.append("WARN "+str(a[2])),0)[1]
QDialog_exec=QDialog.exec
calls={"panel":0}
def dexec(self):
    n=type(self).__name__
    if n=="PrintPanel":
        calls["panel"]+=1
        QTest.qWait(300)
        if calls["panel"]==1:
            print("1er volet : niveaux",[self.color_combo.itemData(i) for i in range(self.color_combo.count())]); self._on_calibrate(); return 1
        print("2e volet : niveaux",[self.color_combo.itemData(i) for i in range(self.color_combo.count())],"choisi:",self.color_combo.currentData(),"|",self.cal_label.text())
        calls["lvl"]=self.color_combo.currentData(); calls["cfg"]=self.settings()
        self.btn_ok.click(); return 1
    if self.windowTitle()=="Étalonner l'imprimante":
        calls["preview"]=True; self.accept(); return 1
    return QDialog_exec(self)
QDialog.exec=dexec
page=w.print_final()
print([s[:50] for s in shown])
ok(calls["panel"]==2,"volet rouvert après étalonnage")
ok(calls.get("preview"),"avant/après montré")
ok(calls.get("lvl")=="calibrated" and calls["cfg"]["calibration"],"niveau « Étalonnée » proposé et choisi, données fournies")
prefs=json.load(open(P.CONFIG_FILE)); ok(pc.load_for(prefs,"Smart_Tank_7300-HP") is not None,"étalonnage mémorisé pour la file")
print(open("/tmp/fake_lp.args").read())
print(open(P.LOG_FILE).read()[-900:])
