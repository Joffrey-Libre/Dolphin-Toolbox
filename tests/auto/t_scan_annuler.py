import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
# Annuler une numérisation au chargeur : scanimage est prévenu (SIGTERM) pour que le scanner arrête le lot ; s'il ne répond pas, il est tué.
import os, sys, tempfile, time
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
LOG=tempfile.mktemp(); os.environ["FAKE_LOG"]=LOG
os.environ["PATH"]=DATA+"/fakeadf:"+os.environ["PATH"]
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QProgressDialog
from PyQt6.QtCore import QTimer
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=tempfile.mkdtemp()+"/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.show(); app.processEvents()
def annuler():
    for pd in w.findChildren(QProgressDialog):
        if pd.isVisible():
            from PyQt6.QtWidgets import QPushButton
            pd.findChild(QPushButton).click(); return
def lancer(ignore):
    open(LOG,"w").close(); os.environ["FAKE_IGNORE_TERM"]="1" if ignore else "0"
    QTimer.singleShot(1500,annuler); t=time.time()
    r=w._scan_run("fake",["-d","x"],lambda:True,"Chargeur","Numérisation…"); return r[0],time.time()-t
m.SCAN_CANCEL_GRACE_MS=m.pdf_scan_ui.SCAN_CANCEL_GRACE_MS=1500
st,dt=lancer(False); log=open(LOG).read()
ok(st=="annule","statut « annulé »")
ok("CANCEL" in log,"scanimage a reçu la demande d'arrêt propre (le scanner est prévenu)")
ok(dt<4,f"arrêt rapide ({dt:.1f} s)")
n1=log.count("feuille"); QTest.qWait(1500); ok(open(LOG).read().count("feuille")==n1,"plus de feuille numérisée après l'annulation")
st,dt=lancer(True)
ok(st=="annule" and dt<6,f"scanimage qui ne répond pas : tué après le délai ({dt:.1f} s)")
n2=open(LOG).read().count("feuille"); QTest.qWait(1500); ok(open(LOG).read().count("feuille")==n2,"plus rien après le kill")
sys.stdout.flush(); os._exit(0)
