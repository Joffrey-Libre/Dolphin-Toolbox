"""Glisser-déposer de fichiers sur la fenêtre : mêmes pages que « Ajouter » ; dossiers et types inconnus ignorés."""
import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data")
import os, sys, tempfile, shutil
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import QMimeData, QUrl, QPointF, Qt
from PyQt6.QtGui import QDragEnterEvent, QDropEvent, QImage, QColor
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
src=_t.mkdtemp(); pdf=os.path.join(src,"a.pdf"); shutil.copy(DATA+"/test_ia.pdf",pdf)
txt=os.path.join(src,"b.xyz"); open(txt,"w").write("x"); sub=os.path.join(src,"dossier"); os.mkdir(sub)
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=pdf; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.show(); app.processEvents()
ok(w.acceptDrops(),"la fenêtre accepte les dépôts")
KEEP=[]
def mime(paths):
    d=QMimeData(); d.setUrls([QUrl.fromLocalFile(p) for p in paths]); KEEP.append(d); return d
good,skipped=w._dropped_files(mime([pdf,txt,sub]))
ok(good==[pdf] and sorted(skipped)==["b.xyz","dossier"],"seul le PDF est retenu ; le dossier et le type inconnu sont ignorés")
ev=QDragEnterEvent(QPointF(50,50).toPoint(),Qt.DropAction.CopyAction,mime([pdf]),Qt.MouseButton.LeftButton,Qt.KeyboardModifier.NoModifier)
w.dragEnterEvent(ev); ok(ev.isAccepted(),"entrée acceptée pour un PDF")
ev=QDragEnterEvent(QPointF(50,50).toPoint(),Qt.DropAction.CopyAction,mime([txt]),Qt.MouseButton.LeftButton,Qt.KeyboardModifier.NoModifier)
w.dragEnterEvent(ev); ok(not ev.isAccepted(),"entrée refusée pour un type inconnu")
infos=[]; QMessageBox.information=staticmethod(lambda *a,**k: infos.append(a[2] if len(a)>2 else ""))
n0=len(w.page_entries)
ev=QDropEvent(QPointF(50,50),Qt.DropAction.CopyAction,mime([pdf,txt]),Qt.MouseButton.LeftButton,Qt.KeyboardModifier.NoModifier)
w.dropEvent(ev); QTest.qWait(6000); app.processEvents()
ok(len(w.page_entries)>n0 and len(w.cards)==len(w.page_entries),f"pages ajoutées à la grille ({len(w.page_entries)-n0})")
ok(len(infos)==1 and "b.xyz" in infos[0],"message pour le fichier ignoré")
ok(not w._drop_busy,"verrou libéré après l'import")
# Ctrl+V : fichiers copiés dans le presse-papiers
n1=len(w.page_entries); infos.clear()
app.clipboard().setMimeData(mime([pdf])); w.paste_files(); QTest.qWait(6000); app.processEvents()
ok(len(w.page_entries)>n1,"Ctrl+V : le fichier copié est ajouté")
n2=len(w.page_entries); app.clipboard().setText("du texte"); w.paste_files()
ok(len(w.page_entries)==n2 and len(infos)==1 and "Rien à coller" in infos[0] or "Rien à coller" in "".join(infos),"Ctrl+V sans fichier copié : message explicatif, rien d'ajouté")
# Ctrl+V : une image copiée (capture d'écran) devient une page
img=QImage(320,200,QImage.Format.Format_RGB32); img.fill(QColor("#c0392b"))
n3=len(w.page_entries); app.clipboard().setImage(img); w.paste_files(); QTest.qWait(1500); app.processEvents()
new=[e for e in list(w.page_entries.values())[n3:]]
ok(len(new)==1 and new[0]["is_image"] and os.path.isfile(new[0]["source_path"]),"Ctrl+V : l'image copiée devient une page (PNG enregistré)")
ok(not w._drop_busy,"verrou libéré après le collage d'image")
from PyQt6.QtGui import QShortcut
ok(any(sc.key().toString()=="Ctrl+V" for sc in w.findChildren(QShortcut)),"raccourci Ctrl+V présent dans la fenêtre")
sys.stdout.flush(); os._exit(0)
