"""« Vérifier la transparence après le scan » : fenêtre (navigation, avant/après, curseur), attente des traitements, appliquer / garder."""
import os as _o, sys, tempfile
os=_o; os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QDialog, QMessageBox
from PyQt6.QtGui import QImage, QColor, QPainter, QFont, QPen
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m, pdf_dialogs as dg
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
d=tempfile.mkdtemp()
def page(path):
    im=QImage(1000,1400,QImage.Format.Format_RGB32); im.fill(QColor(190,235,170)); p=QPainter(im)
    p.setFont(QFont("DejaVu Sans",40,QFont.Weight.Bold)); p.setPen(QColor(163,202,146)); p.drawText(200,300,"VERSO VU")
    p.setPen(QPen(QColor(155,192,139),3)); p.drawLine(100,900,900,900); p.drawLine(100,900,100,1200)
    p.setPen(QColor(20,20,20)); p.setFont(QFont("DejaVu Sans",24)); p.drawText(100,1300,"Texte du recto"); p.end(); im.save(path)
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=d+"/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.show()
def fake_scan(*a,**k):
    ids=[]
    for i in range(3):
        pth=f"{d}/s{len(w.page_entries)}.png"; page(pth)
        eid=w.next_entry_id; w.next_entry_id+=1
        w.page_entries[eid]={"thumb_path":pth,"source_path":pth,"source_page":None,"is_image":True,"rotation":0,"dpi":300}
        w.add_card_to_grid(eid,pth); ids.append(eid)
    w._last_scan_ids=ids; return True
w.perform_scan=fake_scan
C={"device":"dev","mode":"Color","resolution":300,"label":"X","source":"","size":"","size_option":"","extra":[],"fallbacks":[]}
shown=[]
def fake_exec(self):
    shown.append(self); 
    # navigation
    self.go(1); self.go(2); self.go(5); okp=(self.i==2 and not self.btn_next.isEnabled() and self.btn_prev.isEnabled())
    self.go(0); okp=okp and not self.btn_prev.isEnabled()
    self.slider.setValue(60); QTest.qWait(700)
    self._nav_ok=okp
    b=self.after.pixmap().toImage(); a=self.before.pixmap().toImage()
    self._preview_ok = (a.size()==b.size()) and any(a.pixel(x,y)!=b.pixel(x,y) for x in range(0,a.width(),7) for y in range(0,a.height(),7))
    return QDialog.DialogCode.Accepted
dg.GhostReviewDialog.exec=fake_exec
# 1. case décochée : aucune fenêtre
w._run_scan_choice(dict(C)); ok(not shown,"sans la case, aucune fenêtre")
# 2. case cochée : fenêtre, navigation, aperçu, application à toutes les pages du scan
before=set(w.grid_order); w._run_scan_choice(dict(C,ghost_check=True)); QTest.qWait(3000)
new=[e for e in w.grid_order if e not in before]
ok(len(shown)==1,"avec la case, la fenêtre s'ouvre")
ok(getattr(shown[0],"_nav_ok",False),"Précédente / Suivante : bornes respectées")
ok(getattr(shown[0],"_preview_ok",False),"le résultat diffère de l'original quand le curseur monte")
ok(all(e in w.modified_entries for e in new) and len(new)==3,"les 3 pages du scan sont corrigées")
ok(not any(e in w.modified_entries for e in before),"les pages d'avant ne sont pas touchées")
# 3. attendre les traitements en arrière-plan
shown.clear(); w._orient_running=1
w._run_scan_choice(dict(C,ghost_check=True)); QTest.qWait(1200)
ok(not shown,"tant que l'orientation travaille, la fenêtre attend")
w._orient_running=0; QTest.qWait(1500)
ok(len(shown)==1,"puis s'ouvre quand tout est terminé")
# 4. « Garder tel quel »
shown.clear(); dg.GhostReviewDialog.exec=lambda self:QDialog.DialogCode.Rejected
mod=set(w.modified_entries); w._run_scan_choice(dict(C,ghost_check=True)); QTest.qWait(3000)
new2=[e for e in w.grid_order if e not in set(w.grid_order[:0]) and e not in before and e not in new]
ok(not any(e in w.modified_entries for e in new2[-3:]),"« Garder tel quel » ne change rien")
import os as _x; _x._exit(0)
