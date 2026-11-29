"""Grille vide : message d'aide visible ; clic droit sur le fond : menu Ajouter / Coller ; message masqué dès qu'il y a des pages."""
import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data")
import os, sys, tempfile, shutil
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QMenu, QMessageBox
from PyQt6.QtCore import QMimeData, QUrl, QPoint
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
src=_t.mkdtemp(); pdf=os.path.join(src,"a.pdf"); shutil.copy(DATA+"/test_ia.pdf",pdf)
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=pdf; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
ok(not w.cards and w.grid_hint.isVisible() and "Ctrl + V" in w.grid_hint.text(),"grille vide : message d'aide visible")
c=w.grid_scroll.widget(); ok(w.grid_hint.width()>200 and w.grid_hint.height()>100,"le message occupe la grille")
seen=[]; chosen=[0]
def fake_exec(self,*a):
    seen.append([(x.text(),x.isEnabled()) for x in self.actions() if x.text()]); return self.actions()[chosen[0]] if chosen[0]>=0 else None
QMenu.exec=fake_exec
called=[]; w.import_files=lambda: called.append("add"); 
KEEP=[]
app.clipboard().setText("rien"); chosen[0]=-1; fake_none=True
w.grid_menu(QPoint(60,60))
ok(len(seen)==1 and seen[0][0][0]=="Ajouter des fichiers…" and seen[0][1][1] is False,"menu : « Ajouter » actif, « Coller » grisé sans fichier copié")
chosen[0]=0; w.grid_menu(QPoint(60,60)); ok(called==["add"],"« Ajouter des fichiers… » lance l'import")
d=QMimeData(); d.setUrls([QUrl.fromLocalFile(pdf)]); app.clipboard().setMimeData(d)
chosen[0]=1; n0=len(w.page_entries); w.grid_menu(QPoint(60,60))
ok(seen[-1][1][1] is True,"« Coller » actif quand un fichier est copié")
QTest.qWait(6000); app.processEvents()
ok(len(w.page_entries)>n0,"« Coller les fichiers copiés » ajoute les pages")
from PyQt6.QtGui import QImage, QColor
im=QImage(100,80,QImage.Format.Format_RGB32); im.fill(QColor("#2980b9")); app.clipboard().setImage(im)
bg=QPoint(c.width()-6,c.height()-6); chosen[0]=-1; w.grid_menu(bg); ok("image copiée" in seen[-1][1][0] and seen[-1][1][1] is True,"image copiée : le menu propose « Coller l'image copiée »")
ok(w.cards and not w.grid_hint.isVisible(),"le message disparaît dès qu'il y a des pages")
sys.stdout.flush(); os._exit(0)
