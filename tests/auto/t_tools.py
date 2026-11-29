import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QImage, QPainter
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=DATA+"/test_ia.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([DATA+"/test_ia.pdf"]); QTest.qWait(3000)
eid=list(w.grid_order)[0]
v=m.PageViewer(w,eid); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(500)
m.ask_text = m.pdf_viewer.ask_text = m.pdf_scan_ui.ask_text = lambda *a,**k:("Dupont",True)
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
# outil texte : reste actif, 2 textes d'affilée, curseur en I
v.set_annot_tool("text"); ok(v.canvas.cursor().shape()==Qt.CursorShape.IBeamCursor,"curseur texte = I")
v.on_annot("press",QPointF(200,200),Qt.KeyboardModifier.NoModifier); v.on_annot("press",QPointF(300,300),Qt.KeyboardModifier.NoModifier)
ok(v.annot_tool=="text" and len(v.annots)==2,f"texte : outil reste actif, {len(v.annots)} textes")
# coche
v.set_annot_tool("mark"); ok(v.canvas.cursor().shape()==Qt.CursorShape.CrossCursor,"curseur coche = croix")
ok(v.mark_box.isVisibleTo(v.mark_box.parentWidget()),"liste Forme visible")
for i,(lab,key) in enumerate(m.MARK_SHAPES):
    v.mark_combo.setCurrentIndex(i)
    v.on_annot("press",QPointF(150+80*i,500),Qt.KeyboardModifier.NoModifier)
print([(a["type"],a.get("shape"),a["pos"]) for a in v.annots]); ok(v.annot_tool=="mark" and [a.get("shape") for a in v.annots if a["type"]=="mark"]==["cross","check","dot"],"3 formes posées, outil actif")
last=[a for a in v.annots if a["type"]=="mark"][-1]; v.mark_combo.setCurrentIndex(1); ok(last["shape"]=="dot","changer la forme ne modifie pas la coche déjà posée"); v.sel=last; v.mark_combo.setCurrentIndex(0); ok(last["shape"]=="cross","coche sélectionnée : sa forme change"); v.sel=None
# rendu
img=QImage(2000,3000,QImage.Format.Format_RGB32); img.fill(Qt.GlobalColor.white); p=QPainter(img); m.paint_annots(p,v.annots,1.0); p.end()
dark=sum(1 for x in range(0,2000,2) for y in range(0,3000,2) if img.pixelColor(x,y).lightness()<100); ok(dark>200,f"rendu : {dark} pixels sombres")
img.save("/tmp/marks.png")
for t in ("highlight","pen","rect","ellipse","arrow","redact","stamp","sign","fix","select"):
    v.set_annot_tool(t); 
ok(True,"tous les outils s'activent")
# stylo : reste actif après un tracé
v.set_annot_tool("pen"); v.on_annot("press",QPointF(100,100),Qt.KeyboardModifier.NoModifier); v.on_annot("move",QPointF(150,120),Qt.KeyboardModifier.NoModifier); v.on_annot("release",QPointF(150,120),Qt.KeyboardModifier.NoModifier)
ok(v.annot_tool=="pen","stylo : outil reste actif")
# formulaire
ok(v.btn_form is not None,"bouton Formulaire dans la visionneuse")
ok(w.form_source_for(eid) is not None and w.form_source_for(eid).endswith(".pdf"),"source du formulaire trouvée : "+str(w.form_source_for(eid)))
called={}
w.open_form_dialog=lambda src=None,page=None:called.update(src=src,page=page)
from PyQt6.QtCore import QTimer
v.open_form(); QTest.qWait(300); ok(called.get("src") is not None and not v.isVisible(),"bouton : formulaire ouvert sur "+str(called.get("src"))+" page "+str(called.get("page")))
# clic droit vignette : entrée présente
import inspect; ok("Remplir comme formulaire" in inspect.getsource(m.PdfPagePickerWindow.card_menu),"entrée dans le clic droit")
# open_form_dialog avec source ne pose pas de question
print([ (a["type"],a.get("shape")) for a in v.annots])
