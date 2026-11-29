"""Chargeur vu vide : on demande de recaler la pile et on réessaie le même nom (pas d'autre nom USB) ; journal des scans."""
import os as _o, sys, tempfile
os=_o; os.environ["QT_QPA_PLATFORM"]="offscreen"; HOME=tempfile.mkdtemp(); os.environ["HOME"]=HOME
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtGui import QImage, QColor
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
w=m.PdfPagePickerWindow(None,[]); w.pdf_path="/tmp/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.show()
calls={"run":0,"devs":[],"ask":0,"related":0}
NODOC="hpaio:/net/x\nScanning page 1\nscanimage: sane_start: Document feeder out of documents\nBatch terminated, 0 pages scanned"
def fake_run(self, dev, args, check, label, text, accept_nonzero=False):
    calls["run"]+=1; calls["devs"].append(dev)
    if calls["run"]<=2: return "echec",NODOC
    pref=os.path.join(w.work_dir_obj.name,f"scan-{w.next_entry_id}-lot-1.png")
    im=QImage(300,400,QImage.Format.Format_RGB32); im.fill(QColor("white")); im.save(pref); return "ok",""
m.PdfPagePickerWindow._scan_run=fake_run
m.PdfPagePickerWindow._related_scanner_ids=lambda self,d:(calls.__setitem__("related",calls["related"]+1),["usb"])[1]
answers=[True,True]
m.PdfPagePickerWindow._ask_reload_feeder=lambda self:(calls.__setitem__("ask",calls["ask"]+1),answers.pop(0) if answers else False)[1]
errs=[]; QMessageBox.critical=staticmethod(lambda *a,**k:errs.append(a))
r=w.perform_scan("dev","Color",300,"X",source="ADF",fallbacks=("usb",))
ok(r is not False and calls["run"]==3,f"chargeur vide deux fois, puis succès ({calls['run']} essais)")
ok(set(calls["devs"])=={"dev"},"toujours le même nom : l'USB n'est pas essayé")
ok(calls["ask"]==2 and not errs,"la pile est redemandée à chaque fois, pas de message d'échec confus")
calls.update(run=0,devs=[],ask=0); answers[:]=[False]
r=w.perform_scan("dev","Color",300,"X",source="ADF",fallbacks=("usb",))
ok(r is False and calls["run"]==1 and not errs,"« Annuler » arrête net, sans autre essai")
# pas de chargeur (vitre) : l'ancien comportement (autres noms) reste
calls.update(run=-5,devs=[],ask=0)
m.PdfPagePickerWindow._scan_run=lambda self,dev,args,check,label,text,accept_nonzero=False:(calls["devs"].append(dev),("echec","scanimage: open of device failed: Error during device I/O"))[1]
r=w.perform_scan("dev","Color",300,"X",source="Flatbed",fallbacks=("usb",))
ok(r is False and "usb" in calls["devs"] and calls["ask"]==0,"vitre : on essaie bien les autres noms")
ok(m.PdfPagePickerWindow._is_no_documents("sane_start: Document feeder out of documents"),"détection du message « out of documents »")
m.scan_log("essai du journal")
log=open(os.path.join(HOME,".config","dolphin-scripts","scan.log"),encoding="utf-8").read()
ok("essai du journal" in log,"journal ~/.config/dolphin-scripts/scan.log écrit")
import os as _x; _x._exit(0)
