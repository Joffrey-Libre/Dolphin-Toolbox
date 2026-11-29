"""Étalonnage : mire déjà numérisée (bouton « J'ai déjà la feuille ») ; trame de l'imprimante tolérée ; vraies rayures refusées."""
import os as _o, sys, tempfile, random
os=_o; os.environ["QT_QPA_PLATFORM"]="offscreen"; HOME=tempfile.mkdtemp(); os.environ["HOME"]=HOME
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QMessageBox, QFileDialog
from PyQt6.QtGui import QImage, QColor
app=QApplication([]); import pdf_page_picker as m, printer_calibration as pc, pdf_print
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
d=tempfile.mkdtemp()
chart=pc.make_chart(300)
def altered(amp, stripes):
    img=QImage(chart); random.seed(5); k=300/25.4
    for i in range(48):
        x,y,s=pc.patch_rect_mm(i)
        for yy in range(int(y*k),int((y+s)*k)):
            for xx in range(int(x*k),int((x+s)*k)):
                c=QColor(img.pixel(xx,yy)); dv=(random.choice((-amp,amp)) if random.random()<.5 else 0) if not stripes else (70 if (xx//14)%2 else 0)
                img.setPixelColor(xx,yy,QColor(*[max(0,min(255,v+dv)) for v in (c.red(),c.green(),c.blue())]))
    return img
grain=d+"/grain.png"; altered(32,False).save(grain)
bands=d+"/bandes.png"; altered(0,True).save(bands)
w=m.PdfPagePickerWindow(None,[]); w.pdf_path="/tmp/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui()
calls={"print":0,"preview":0,"files":[],"titles":[],"btns":[]}
pdf_print.send_with_lp=lambda *a,**k:(calls.__setitem__("print",calls["print"]+1),(True,""))[1]
QFileDialog.getOpenFileName=staticmethod(lambda *a,**k:(calls["files"].pop(0),""))
m.QProgressDialog.show=lambda s:None
m.PdfPagePickerWindow._calibration_preview=lambda self,parent,corr,sample:(calls.__setitem__("preview",calls["preview"]+1),False)[1]
def fake_exec(self):
    texts=[b.text() for b in self.buttons()]
    calls["btns"].append(texts)
    for want in ("J'ai déjà","Annuler"):
        for b in self.buttons():
            if b.text().startswith(want): b.click(); return 0
    return 0
QMessageBox.exec=fake_exec
calls["files"]=[grain]
r=w.run_calibration("Q",None,None)
ok(calls["print"]==0,"mire déjà numérisée : rien n'est imprimé")
ok(calls["preview"]==1,"la mire du fichier est lue et acceptée malgré la trame de l'imprimante")
ok(any("J'ai déjà la feuille numérisée…" in t for t in calls["btns"][0]),"bouton présent dans la première fenêtre")
calls.update(preview=0,btns=[],files=[bands])
r=w.run_calibration("Q",None,None)
ok(calls["preview"]==0,"de vraies bandes sont refusées")
bad=[t for t in calls["btns"] if "Choisir un autre fichier…" in t]
ok(bool(bad),"fenêtre de refus : « Choisir un autre fichier… » proposé")
keep=os.path.join(HOME,".config","dolphin-scripts","etalonnage-derniere-mire.png")
ok(os.path.isfile(keep),"la mire refusée est gardée pour être montrée")
log=open(os.path.join(HOME,".config","dolphin-scripts","impression.log"),encoding="utf-8").read()
ok("mire refusée" in log and "dispersions" in log,"le journal note les dispersions mesurées")
import os as _x; _x._exit(0)
