"""Fin de scan : une petite fenêtre d'attente s'affiche pendant la finition des pages et la préparation de la transparence."""
import os as _o, sys, tempfile
os=_o; os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QDialog, QProgressDialog
from PyQt6.QtGui import QImage, QColor
from PyQt6.QtCore import QTimer
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
w=m.PdfPagePickerWindow(None,[]); w.pdf_path="/tmp/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.show()
state={"busy":True,"review":0}
w._scan_post_busy=lambda:state["busy"]
w.review_ghost=lambda ids:state.__setitem__("review",state["review"]+1)
w._review_ghost_when_ready([1,2])
ok(getattr(w,"_ghost_wait",None) is not None and w._ghost_wait.isVisible(),"traitements en cours : petite fenêtre d'attente affichée")
ok("Finition" in w._ghost_wait.labelText(),"elle dit ce qui se passe")
dlg=w._ghost_wait
state["busy"]=False
w._review_ghost_when_ready([1,2],tries=1)
ok(state["review"]==1 and getattr(w,"_ghost_wait",None) is None and not dlg.isVisible(),"fin des traitements : fenêtre fermée puis la vérification s'ouvre")
# préparation de la fenêtre de transparence : fenêtre d'attente pendant la construction
del w.review_ghost
im=QImage(300,400,QImage.Format.Format_RGB32); im.fill(QColor("white")); path=os.path.join(w.work_dir_obj.name,"p.png"); im.save(path)
w.page_entries[5]={"thumb_path":path,"source_path":path,"source_page":None,"is_image":True,"rotation":0,"dpi":300}
w.get_highres_path_for_entry=lambda e:path
seen={}
orig=m.GhostReviewDialog.__init__
def spy(self,*a,**k):
    seen["wait"]=[d.isVisible() for d in w.findChildren(QProgressDialog)]
    orig(self,*a,**k)
m.GhostReviewDialog.__init__=spy
m.GhostReviewDialog.exec=lambda self:QDialog.DialogCode.Rejected
w.review_ghost([5])
ok(any(seen.get("wait",[])),"construction de la fenêtre de transparence : attente visible")
ok(not any(d.isVisible() for d in w.findChildren(QProgressDialog)),"l'attente est fermée ensuite")
import os as _x; _x._exit(0)
