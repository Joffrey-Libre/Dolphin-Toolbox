"""Scan « Personnalisé... » demandé une seule fois ; question Okular après « Enregistrer »."""
import os as _o, sys, tempfile
os=_o; os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtGui import QImage, QColor
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
d=tempfile.mkdtemp()
im=QImage(600,800,QImage.Format.Format_RGB32); im.fill(QColor("white")); im.save(f"{d}/a.png")
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=d+"/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
# --- scan perso
calls={"dialog":0,"scan":[]}
def fake_scan_and_add():
    calls["dialog"]+=1; w._scan_started=True
    w._scan_custom={"device":"dev","fallbacks":[],"label":"X","mode":"Color","resolution":300,"source":"chargeur","size":"","size_option":"","extra":[]}
    w._update_scan_tooltip()
w.scan_and_add=fake_scan_and_add
w.perform_scan=lambda *a,**k:calls["scan"].append((a,k))
cb=w.scan_profile_combo; last=cb.count()-1
cb.setCurrentIndex(last); w._on_scan_profile_chosen(last)
ok(calls["dialog"]==1,"« Personnalisé... » ouvre la fenêtre une fois")
w.quick_scan(); w.quick_scan()
ok(calls["dialog"]==1 and len(calls["scan"])==2,"les clics suivants numérisent sans redemander")
ok("chargeur" in cb.toolTip() and "300" in cb.toolTip(),"l'info-bulle résume les réglages")
cb.setCurrentIndex(0); w._on_scan_profile_chosen(0)
ok(w._scan_custom is None,"changer de choix oublie les réglages")
cb.setCurrentIndex(last); w._on_scan_profile_chosen(last)
ok(calls["dialog"]==2,"retour sur « Personnalisé... » : redemandé")
# --- Okular
w.import_paths([d+"/a.png"]); QTest.qWait(2500)
boxes=[]
def fake_exec(self):
    boxes.append([b.text() for b in self.buttons()])
    if self.checkBox() is not None: self.checkBox().setChecked(True)
    for b in self.buttons():
        if b.text()=="Continuer à travailler": self.clickedbtn=b
    return 0
QMessageBox.exec=fake_exec
QMessageBox.clickedButton=lambda self:getattr(self,"clickedbtn",None)
for c in w.cards.values(): c.checkbox.setChecked(True)
w._confirm_create=lambda v:True
out=d+"/out.pdf"
w.create_pdf(quick=True,target=out); QTest.qWait(3000)
ok(len(boxes)==1 and "Continuer à travailler" in boxes[0] and "Fermer" in boxes[0],f"boîte après Enregistrer ({boxes})")
w.create_pdf(quick=True,target=out); QTest.qWait(3000)
ok(len(boxes)==1,"case « ne plus proposer » respectée pour la session")
os._exit(0)
