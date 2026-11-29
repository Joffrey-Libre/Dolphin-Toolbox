import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile, subprocess
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp(); os.environ["PATH"]=DATA+"/fakelp:"+os.environ["PATH"]
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QMessageBox, QDialog
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m, pdf_print as P
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=DATA+"/test_ia.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.show(); app.processEvents()
w.import_paths([w.pdf_path]); QTest.qWait(5000)
for c in w.cards.values(): c.checkbox.setChecked(True)
msgs=[]; QMessageBox.warning=lambda *a,**k:msgs.append(a[2])
cfg={"printer":"Smart_Tank_7300-HP","duplex":"long","level":"strong","quality":"high","copies":2,"first":1,"last":2,"more":False,"test":False,"test_path":""}
class FP:
    def __init__(s,*a): pass
    def exec(s): return QDialog.DialogCode.Accepted
    def settings(s): return dict(cfg)
    was_accepted=True
P.PrintPanel=FP
w.print_final()
args=open("/tmp/fake_lp.args").read()
print(args.strip()); print(msgs)
ok("-d Smart_Tank_7300-HP" in args and "-n 2" in args and "two-sided-long-edge" in args and "print-quality=5" in args,"lp reçoit file, copies, recto-verso, qualité")
n=int(subprocess.run(["pdfinfo","/tmp/fake_lp.pdf"],capture_output=True,text=True).stdout.split("Pages:")[1].split()[0]); ok(n==2,f"PDF envoyé : {n} pages")
cfg.update(first=2,last=2); w.print_final(); n=int(subprocess.run(["pdfinfo","/tmp/fake_lp.pdf"],capture_output=True,text=True).stdout.split("Pages:")[1].split()[0]); ok(n==1,"plage 2-2 : 1 page")
ok(not os.path.exists(os.path.join(w.work_dir_obj.name,"impression-envoi.pdf")),"fichier temporaire supprimé")
ok("lp" in open(P.LOG_FILE).read(),"journal écrit")
