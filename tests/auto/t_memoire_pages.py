import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
# Visionneuse : l'outil choisi (Gommer, Rogner, texte…) reste actif d'une page à l'autre, et un texte posé reste modifiable au retour.
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QImage, QColor
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
d=tempfile.mkdtemp()
for n in "ab":
    im=QImage(600,800,QImage.Format.Format_RGB32); im.fill(QColor("white")); im.save(f"{d}/{n}.png")
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=d+"/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([d+"/a.png",d+"/b.png"]); QTest.qWait(2500)
ids=list(w.grid_order); ok(len(ids)==2,"deux pages")
v=m.PageViewer(w,ids[0]); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(500)
NM=Qt.KeyboardModifier.NoModifier
# --- Gommer reste actif ---
v.btn_erase.click(); app.processEvents(); ok(v.btn_erase.isChecked() and v.canvas.select_mode,"Gommer actif sur la page 1")
v.go_next(); QTest.qWait(400); app.processEvents()
ok(v.entry_id==ids[1],"page 2 affichée")
ok(v.btn_erase.isChecked(),"Gommer toujours actif sur la page 2")
ok(v.canvas.select_mode,"et la zone d'image est bien en mode gomme")
v.btn_erase.click(); app.processEvents(); ok(not v.btn_erase.isChecked(),"on peut le désactiver")
# --- texte modifiable au retour ---
v.tab_text.click(); v.set_annot_tool("text"); sc=v._scale()
m.ask_text = m.pdf_viewer.ask_text = m.pdf_scan_ui.ask_text = lambda p,t,l,text="",**k:("Bonjour",True)
v.on_annot("press",QPointF(100*sc,100*sc),NM); v.on_annot("release",QPointF(100*sc,100*sc),NM)
texts=[a for a in v.annots if a["type"]=="text"]; ok(len(texts)==1 and texts[0]["text"]=="Bonjour","texte posé sur la page 2")
v.go_prev(); QTest.qWait(400); app.processEvents(); ok(v.entry_id==ids[0],"retour page 1")
v.go_next(); QTest.qWait(600); app.processEvents(); ok(v.entry_id==ids[1],"retour page 2")
texts=[a for a in v.annots if a["type"]=="text"]
ok(len(texts)==1 and texts[0]["text"]=="Bonjour","le texte est de nouveau modifiable (annotation, pas image)")
ok(v.annot_tool=="text","et l'outil Texte est resté actif")
# déplacer le texte ensuite : il doit encore bouger sans trace de l'ancien
v.set_annot_tool("select"); v.on_annot("press",QPointF(105*sc,105*sc),NM); v.on_annot("move",QPointF(205*sc,305*sc),NM); v.on_annot("release",QPointF(205*sc,305*sc),NM)
v.ensure_flat(); img=v.base_pix.toImage()
sombre=lambda x0,y0,x1,y1:sum(1 for y in range(y0,y1,2) for x in range(x0,x1,2) if QColor(img.pixel(x,y)).lightness()<128)
ok(sombre(90,90,200,130)==0,"plus rien à l'ancien emplacement")
ok(sombre(190,290,320,340)>0,"texte au nouvel emplacement")
# l'historique est cohérent : Annuler défait
sys.stdout.flush(); os._exit(0)
