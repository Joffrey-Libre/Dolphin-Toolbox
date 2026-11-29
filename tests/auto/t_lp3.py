import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile, subprocess
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp(); os.environ["PATH"]=DATA+"/fakelp:"+os.environ["PATH"]
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QMessageBox, QDialog
from PyQt6.QtPrintSupport import QPrinterInfo
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m, pdf_print as P
open("/tmp/fake_lp.args","w").close()
LP="device for Smart_Tank_7300-HP: hp:/net/Smart_Tank_7300_series?ip=192.168.1.49\ndevice for HP_Smart_Tank_7300_series_0195F6: ipps://HPE070EA0195F6.local:631/ipp/print\n"
o=P._run; P._run=lambda cmd,timeout=6:(0,LP) if cmd[:2]==["lpstat","-v"] else (0,"Duplex/Double-Sided Printing: DuplexNoTumble *None\n") if cmd[:1]==["lpoptions"] else o(cmd,timeout)
QPrinterInfo.availablePrinterNames=staticmethod(lambda:["Smart_Tank_7300-HP","HP_Smart_Tank_7300_series_0195F6"])
QPrinterInfo.defaultPrinterName=staticmethod(lambda:"Smart_Tank_7300-HP")
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=DATA+"/test_ia.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.show(); app.processEvents()
w.import_paths([w.pdf_path]); QTest.qWait(5000)
for c in w.cards.values(): c.checkbox.setChecked(True)
msgs=[]; QMessageBox.warning=lambda *a,**k:msgs.append(a[2])
def ex(self):
    if type(self).__name__=="PrintPanel":
        QTest.qWait(300); print("combo:",self.printer_combo.currentData()); self.btn_ok.click(); return QDialog.DialogCode.Accepted
    print("autre dialogue:",type(self).__name__); return 0
from PyQt6.QtCore import QTimer
def clicker():
    for wd in app.topLevelWidgets():
        if type(wd).__name__=='PrintPanel' and wd.isVisible(): wd.btn_ok.click(); return
    QTimer.singleShot(300,clicker)
QTimer.singleShot(1500,clicker)
w.print_final()
print("msgs",msgs); print(open("/tmp/fake_lp.args").read()); print(open(P.LOG_FILE).read() if os.path.exists(P.LOG_FILE) else "PAS DE LOG")
