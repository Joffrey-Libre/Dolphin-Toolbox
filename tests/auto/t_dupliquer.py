"""Clic droit sur une vignette : « Dupliquer la page »."""
import os as _o, sys, tempfile
os=_o; os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QMenu
from PyQt6.QtGui import QImage, QColor
from PyQt6.QtCore import QPoint
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
d=tempfile.mkdtemp()
for n in "abc":
    im=QImage(600,800,QImage.Format.Format_RGB32); im.fill(QColor("white")); im.save(f"{d}/{n}.png")
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=d+"/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([d+"/a.png",d+"/b.png",d+"/c.png"]); QTest.qWait(2500)
ids=list(w.grid_order); ok(len(ids)==3,"trois pages")
w.mark_saved()
# entrée du menu
seen={}
def fake_exec(self,*a,**k):
    seen["actions"]=[x.text() for x in self.actions()]
    for x in self.actions():
        if x.text()=="Dupliquer la page": return x
    return None
QMenu.exec=fake_exec
w.card_menu(w.cards[ids[1]],QPoint(10,10))
ok("Dupliquer la page" in seen["actions"],f"le menu propose « Dupliquer la page » ({seen['actions']})")
order=list(w.grid_order); ok(len(order)==4 and order[0]==ids[0] and order[1]==ids[1] and order[3]==ids[2],"la copie est placée juste après l'original")
new=order[2]; ok(new not in ids and new in w.cards and new in w.page_entries,"nouvelle page créée avec sa vignette")
ok(w.page_entries[new]["source_path"]==w.page_entries[ids[1]]["source_path"] and w.page_entries[new] is not w.page_entries[ids[1]],"même contenu, entrée indépendante")
# indépendance : tourner la copie ne touche pas l'original
w.page_entries[new]["rotation"]=90
ok(w.page_entries[ids[1]].get("rotation",0)==0,"changer la copie ne change pas l'original")
# case cochée comme l'original
w.cards[ids[1]].checkbox.setChecked(True); n2=w.duplicate_entry(ids[1])
ok(w.cards[n2].checkbox.isChecked(),"la copie est cochée comme l'original")
w.cards[ids[0]].checkbox.setChecked(False); n3=w.duplicate_entry(ids[0]); ok(not w.cards[n3].checkbox.isChecked(),"décochée si l'original l'est")
ok(w.has_unsaved_work(),"le travail est signalé comme non enregistré")
# retouche d'une page déjà retouchée : la copie sait revenir à l'original
w.original_entries[ids[2]]={"thumb_path":"x","source_path":"orig"}; n4=w.duplicate_entry(ids[2])
ok(w.original_entries.get(n4,{}).get("source_path")=="orig","la copie garde l'« original » de la page retouchée")
ok(len(set(w.grid_order))==len(w.grid_order)==7,"aucun doublon d'identifiant dans l'ordre")
# bout en bout : un vrai PDF de 5 pages, une page dupliquée -> 6 pages dans le PDF créé, la copie au bon endroit
import subprocess
from PyQt6.QtWidgets import QMessageBox
QMessageBox.information=staticmethod(lambda *a,**k:0); QMessageBox.warning=staticmethod(lambda *a,**k:0)
src=DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data","test_ia.pdf")
w2=m.PdfPagePickerWindow(None,[]); w2.pdf_path=src; w2.work_dir_obj=tempfile.TemporaryDirectory(); w2.build_ui(); w2.show(); app.processEvents()
w2.import_paths([src]); QTest.qWait(4000)
i2=list(w2.grid_order); n0=len(i2)
for c in w2.cards.values(): c.checkbox.setChecked(True)
cp=w2.duplicate_entry(i2[0]); QTest.qWait(300)
w2._confirm_create=lambda v:True
out=tempfile.mkdtemp()+"/sortie.pdf"
w2._skip_open_after_save=True; w2.create_pdf(quick=True,target=out); QTest.qWait(4000)
pages=int(subprocess.run(["pdfinfo",out],capture_output=True,text=True).stdout.split("Pages:")[1].split()[0]) if os.path.isfile(out) else -1
ok(pages==n0+1,f"PDF créé : {n0} pages + 1 copie = {pages} pages")
import hashlib
def vue(n):
    root=out+f".p{n}"; subprocess.run(["pdftoppm","-r","40","-f",str(n),"-l",str(n),"-png","-singlefile",out,root],capture_output=True)
    data=open(root+".png","rb").read(); return hashlib.md5(data).hexdigest(), len(data)
v1,v2,v3=vue(1),vue(2),vue(3)
ok(v1==v2 and v1[1]>500,"les pages 1 et 2 du PDF sont identiques (original et copie)")
ok(v2!=v3,"la page suivante reste différente")
sys.stdout.flush(); os._exit(0)
