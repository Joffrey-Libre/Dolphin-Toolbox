"""Visionneuse : bouton « Fond et transparence » (transparence + couleur du fond : conserver, uniformiser, blanc)."""
import os as _o, sys, tempfile
os=_o; os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtGui import QImage, QColor, QPainter, QFont
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m, pdf_annot as an
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
d=tempfile.mkdtemp()
A=(200,246,190); B=(214,232,185)
def page(path,col):
    im=QImage(1240,1754,QImage.Format.Format_RGB32); im.fill(QColor(*col)); p=QPainter(im)
    p.setPen(QColor(20,20,20)); p.setFont(QFont("DejaVu Sans",22)); p.drawText(100,300,"Vrai texte noir"); p.end(); im.save(path)
page(d+"/p1.png",A); page(d+"/p2.png",B)
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=d+"/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.show()
ids=[]
for i in (1,2):
    eid=w.next_entry_id; w.next_entry_id+=1
    w.page_entries[eid]={"thumb_path":f"{d}/p{i}.png","source_path":f"{d}/p{i}.png","source_page":None,"is_image":True,"rotation":0,"dpi":300}
    w.add_card_to_grid(eid,f"{d}/p{i}.png"); ids.append(eid)
v=m.PageViewer(w,ids[1]); v.resize(1000,800); v.show(); QTest.qWait(800)
ok(hasattr(v,"btn_paper") and v.btn_paper.isEnabled(),"le bouton « Fond et transparence » existe et est actif")
ok(not hasattr(v.adjust_win,"sl_ghost") and v.sl_ghost.parent() is v.paper_win,"le curseur de transparence est dans la nouvelle fenêtre")
v.toggle_paper_window(); QTest.qWait(200)
ok(v.paper_win.isVisible() and v.paper_ref.count()==2,"la fenêtre s'ouvre et liste les deux pages")
ok(v.params.get("paper") is None,"Conserver par défaut")
v.paper_combo.setCurrentIndex(v.paper_combo.findData("white")); QTest.qWait(500)
ok(v.params["paper"]=="white","Blanc : réglage pris en compte")
v.sl_ghost.setValue(0)
img=v.display_pix.toImage() if hasattr(v,"display_pix") and v.display_pix is not None else None
ok(v.btn_undo.isEnabled(),"réglage annulable")
v.paper_combo.setCurrentIndex(v.paper_combo.findData("match")); QTest.qWait(500)
c=v.params["paper"]; ok(c and max(abs(c[i]-A[i]) for i in range(3))<=4,"Uniformiser : couleur de la page 1 par défaut %s"%(c,))
v.paper_ref.setCurrentIndex(1); QTest.qWait(300)
c=v.params["paper"]; ok(c and max(abs(c[i]-B[i]) for i in range(3))<=4,"Uniformiser : page modèle changée %s"%(c,))
v.paper_combo.setCurrentIndex(v.paper_combo.findData("white")); QTest.qWait(300)
QMessageBox.question=staticmethod(lambda *a,**k:QMessageBox.StandardButton.Yes)
v.apply_paper_everywhere(); QTest.qWait(1500)
out=QImage(w.page_entries[ids[0]]["source_path"]); cc=QColor(out.pixel(1200,1700))
ok(ids[0] in w.modified_entries and min(cc.red(),cc.green(),cc.blue())>=250,"Appliquer à toutes les pages : l'autre page passe en blanc (%d,%d,%d)"%(cc.red(),cc.green(),cc.blue()))
v.reset_paper(); QTest.qWait(300)
ok(v.params["paper"] is None and v.paper_combo.currentData()=="keep","Réinitialiser : Conserver")
import os as _x; _x._exit(0)
