"""Scanner « occupé » entre les deux passes : on réessaie le même nom, sans chercher d'autres noms ni bloquer la fenêtre."""
import os as _o, sys, tempfile
os=_o; os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtGui import QImage, QColor
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
w=m.PdfPagePickerWindow(None,[]); w.pdf_path="/tmp/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.show()
calls={"run":0,"related":0,"wait":0}
def fake_run(self, dev, args, check, label, text, accept_nonzero=False):
    calls["run"]+=1
    if calls["run"]<=3: return "echec","hpaio:/net/x\nScanning page 1\nscanimage: sane_start: Device busy\nBatch terminated, 0 pages scanned"
    prefix=[a for a in args if "-lot" in a]
    base=[a.split("=",1)[1] for a in args if a.startswith("--batch=")]
    pref=base[0].replace("%d","1") if base else os.path.join(w.work_dir_obj.name,f"scan-{w.next_entry_id}-lot-1.png")
    if "%" in pref: pref=pref%1
    im=QImage(300,400,QImage.Format.Format_RGB32); im.fill(QColor("white")); im.save(pref); return "ok",""
m.PdfPagePickerWindow._scan_run=fake_run
m.PdfPagePickerWindow._related_scanner_ids=lambda self,d:(calls.__setitem__("related",calls["related"]+1),[])[1]
orig=m.PdfPagePickerWindow._wait_scanner_ready
m.PdfPagePickerWindow._wait_scanner_ready=lambda self,n,t,seconds=3:(calls.__setitem__("wait",calls["wait"]+1),True)[1]
errs=[]; QMessageBox.critical=staticmethod(lambda *a,**k:errs.append(a))
r=w.perform_scan("dev","Color",300,"X",source="ADF")
ok(r is not False and calls["run"]==4,f"3 réponses « occupé » puis succès (essais : {calls['run']})")
ok(calls["related"]==0,"aucune recherche d'autres noms (qui bloquait la fenêtre)")
ok(calls["wait"]==3 and not errs,"attente entre les essais, pas de message d'échec")
# toujours occupé : abandonne après 10 essais avec le message
calls.update(run=-1000,related=0,wait=0)
r=w.perform_scan("dev","Color",300,"X",source="ADF")
ok(r is False and errs and calls["wait"]==10,f"après 10 essais, message d'échec ({calls['wait']} attentes)")
# annulation pendant l'attente
m.PdfPagePickerWindow._wait_scanner_ready=lambda self,n,t,seconds=3:False
errs.clear(); r=w.perform_scan("dev","Color",300,"X",source="ADF")
ok(r is False and not errs,"annuler pendant l'attente arrête sans message")
import os as _x; _x._exit(0)
