import os as _o, tempfile as _t
# Surligneur rectangle : un clic-glissé pose un aplat fluo droit, le texte dessous reste lisible ; sélectionnable, annulable
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QImage, QColor, QPainter
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m, pdf_annot
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
d=tempfile.mkdtemp()
A=QImage(800,1000,QImage.Format.Format_RGB32); A.fill(QColor("white")); p=QPainter(A); p.fillRect(100,200,300,16,QColor(0,0,0)); p.end(); A.save(d+"/a.png")
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=d+"/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([d+"/a.png"]); QTest.qWait(2000)
v=m.PageViewer(w,list(w.grid_order)[0]); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(500)
v.tab_annot.click() if hasattr(v,"tab_annot") else None
ok("highlight" in v.annot_buttons and "hlbox" not in v.annot_buttons,"un seul outil Surligneur")
ok("rectangle" in v.annot_buttons["highlight"].toolTip().lower(),"info-bulle cite le rectangle")
v.set_annot_tool("highlight"); NM=Qt.KeyboardModifier.NoModifier; app.processEvents()
ok(v.hl_combo.currentData()=="box" and not v.hl_box.isHidden(),"liste Forme visible, rectangle par défaut")
ok(not v.fluo_colors.isHidden() and v.std_colors.isHidden(),"couleurs fluo affichées pour le surligneur")
cols=[h for b,h in v.color_buttons]; ok(len({"#39ff14","#00e5ff","#ff2fb4","#ff9d00"}&set(cols))==4,"plusieurs couleurs fluo")
v.set_color("#39ff14")
sc=v._scale(); P=lambda x,y:QPointF(x*sc,y*sc)
v.on_annot("press",P(90,190),NM); v.on_annot("move",P(300,205),NM); v.on_annot("move",P(420,230),NM); v.on_annot("release",P(420,230),NM)
a=v.annots[-1] if v.annots else None
ok(a is not None and a["type"]=="highlight" and a.get("shape")=="box" and len(a["pts"])==2,"un rectangle posé (2 coins)")
out=QImage(800,1000,QImage.Format.Format_RGB32); out.fill(QColor("white")); pp=QPainter(out); pdf_annot.paint_annots(pp,v.annots,1.0,None); pp.end()
c=QColor(out.pixel(95,195)); ok(c.green()>240 and c.red()<80 and c.blue()<40,"aplat vert fluo sur la zone (%d,%d,%d)"%(c.red(),c.green(),c.blue()))
ok(QColor(out.pixel(430,240)).blue()==255,"rien en dehors")
# multiplication : sur du noir, le noir reste noir
base=QImage(A); pp=QPainter(base); pdf_annot.paint_annots(pp,v.annots,1.0,None); pp.end()
ok(QColor(base.pixel(200,208)).red()<40,"le texte noir dessous reste lisible")
# trop petit = rien
n=len(v.annots); v.on_annot("press",P(500,500),NM); v.on_annot("release",P(501,501),NM); ok(len(v.annots)==n,"un simple clic ne pose rien")
v.undo(); QTest.qWait(50)
ok(not any(q["type"]=="highlight" for q in v.annots),"Annuler retire le surlignage")
# forme « trait à main levée » toujours disponible
v.hl_combo.setCurrentIndex(0); v.on_annot("press",P(100,300),NM); v.on_annot("move",P(200,310),NM); v.on_annot("move",P(300,300),NM); v.on_annot("release",P(300,300),NM)
b=v.annots[-1]; ok(b["type"]=="highlight" and b.get("shape") is None and len(b["pts"])>=3,"trait à main levée toujours possible")
# changement de forme d'un surlignage sélectionné
v.set_annot_tool("select"); v.sel=b; v.sync_annot_panel(); ok(v.hl_combo.currentData()=="free","liste Forme reflète la sélection")
v.hl_combo.setCurrentIndex(1); ok(b.get("shape")=="box" and len(b["pts"])==2,"la sélection passe en rectangle")
ok(pdf_annot.ANNOT_DEFAULT_COLOR["highlight"]=="#ffff00","jaune fluo pur par défaut")
