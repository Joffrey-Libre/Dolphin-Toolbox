import os as _o, tempfile as _t
# Gommer par-dessus un texte posé : un seul Ctrl+Z redonne le texte modifiable ; taille de police réglable dans « Modifier le texte »
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QImage, QColor
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m, pdf_annot, pdf_ui
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
d=tempfile.mkdtemp(); im=QImage(1200,800,QImage.Format.Format_RGB32); im.fill(QColor(250,250,248)); im.save(d+"/a.png")
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=d+"/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([d+"/a.png"]); QTest.qWait(1500)
v=m.PageViewer(w,list(w.grid_order)[0]); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(500)
sc=v._scale()
a={"type":"text","pos":QPointF(500,170),"color":"#000000","size":14,"u":v._u(),"text":"Av du Général Leclerc"}
v.push_history(); v.annots.append(a); n0=len(v.history)
b=pdf_annot.annot_bounds(a)
v._erase_zone(QRectF(b.x()*sc-5,b.y()*sc-5,b.width()*sc+10,b.height()*sc+10)); QTest.qWait(1500)
ok(len(v.annots)==0 and len(v.history)==n0+1,"gomme : une seule entrée d'historique")
v.undo(); QTest.qWait(300)
ok(len(v.annots)==1 and v.annots[0]["text"]=="Av du Général Leclerc","un Ctrl+Z : le texte posé revient, modifiable")
# taille de police dans la fenêtre de modification
seen=[]
orig=pdf_ui.ask_edit_text
def fake(parent,a,on_change,on_size=None):
    on_size(30); seen.append(a["size"]); return a["text"],False,False
import pdf_viewer_texte; pdf_viewer_texte.ask_edit_text=fake
t=v.annots[0]; v.edit_text_annot(t)
ok(seen==[30] and v.annots[0]["size"]==30,"taille de police changée depuis la fenêtre de modification")
v.undo(); QTest.qWait(200); ok(v.annots[0]["size"]==14,"Ctrl+Z remet l'ancienne taille")
# vraie fenêtre : le champ existe
from PyQt6.QtWidgets import QSpinBox, QDialog
from PyQt6.QtCore import QTimer
def close():
    for wd in app.topLevelWidgets():
        if isinstance(wd,QDialog) and wd.isVisible():
            sp=wd.findChildren(QSpinBox); seen.append(len(sp)); wd.reject()
QTimer.singleShot(400,close); pdf_ui.ask_edit_text(v,{"type":"text","text":"x","size":14},lambda *a:None,lambda n:None)
ok(seen[-1]>=1,"champ « Taille de la police » présent")
# fermer puis rouvrir la visionneuse : le texte posé reste modifiable et Annuler marche
import pdf_viewer as PV
PV.ask_text=lambda *a,**k:("Av du Général Leclerc",True)
from PyQt6.QtCore import QPointF, Qt as _Qt
NM=_Qt.KeyboardModifier.NoModifier
eid=list(w.grid_order)[0]
v.close(); app.processEvents()
va=m.PageViewer(w,eid); va.resize(1300,800); va.show(); app.processEvents(); QTest.qWait(500)
va.tab_text.click(); va.set_annot_tool("text"); sc2=va._scale()
pt=QPointF(300*sc2,500*sc2); va.on_annot("press",pt,NM); va.on_annot("release",pt,NM)
n_a=len(va.annots); va.close(); app.processEvents()
vb=m.PageViewer(w,eid); vb.resize(1300,800); vb.show(); app.processEvents(); QTest.qWait(500)
ok(vb.btn_undo.isEnabled() and len(vb.annots)==n_a,"page rouverte : le texte posé est modifiable et Annuler est disponible")
vb.undo(); ok(len(vb.annots)==n_a-1,"Ctrl+Z retire le texte posé avant la fermeture")
vb._discard=True; vb.close()
# texte posé puis autre outil (Gommer) : un seul Ctrl+Z retire le texte
from PyQt6.QtCore import QRectF
vc=m.PageViewer(w,eid); vc.resize(1300,800); vc.show(); app.processEvents(); QTest.qWait(500)
vc.tab_text.click(); vc.set_annot_tool("text"); s3=vc._scale(); img0=vc.base_pix.toImage()
pt=QPointF(300*s3,200*s3); vc.on_annot("press",pt,NM); vc.on_annot("release",pt,NM); base_a=len(vc.annots)
vc.btn_erase.click(); app.processEvents()
ok(len(vc.annots)==0,"changement d'outil : texte fondu dans la page")
vc.undo(); QTest.qWait(200)
img1=vc.base_pix.toImage()
diff=sum(1 for x in range(250,700,5) for y in range(150,260,3) if img0.pixel(x,y)!=img1.pixel(x,y))
ok(base_a>=1 and len(vc.annots)==0 and diff==0,"un Ctrl+Z : le texte est retiré de la page (pixels identiques à l'avant, %d écarts)"%diff)
vc.redo(); QTest.qWait(200)
vc._discard=True; vc.close()
