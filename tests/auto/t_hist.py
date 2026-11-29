import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QImage
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=DATA+"/test_ia.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([w.pdf_path]); QTest.qWait(3000)
e1,e2=list(w.grid_order)[:2]
v=m.PageViewer(w,e1); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(500)
print("budget:",v.history_budget())
NM=Qt.KeyboardModifier.NoModifier
def dark(eid):
    img=QImage(w.page_entries[eid]["source_path"]); n=0
    for x in range(0,img.width(),3):
        for y in range(0,img.height(),3):
            if img.pixelColor(x,y).lightness()<100: n+=1
    return n
base1=dark(e1) if not w.page_entries[e1].get("is_image") else None
v.set_annot_tool("mark"); v.on_annot("press",QPointF(300,300),NM); v.on_annot("press",QPointF(500,300),NM)
ok(len(v.annots)==2 and len(v.history)==2,f"page 1 : 2 coches, historique {len(v.history)}")
v.go_next(); QTest.qWait(500)
ok(v.entry_id==e2 and e1 in v._page_hist,"page 2 affichée, historique de la page 1 gardé")
ok(w.page_entries[e1]["is_image"],"page 1 enregistrée dans la grille")
v.set_annot_tool("text"); m.ask_text = m.pdf_viewer.ask_text = m.pdf_scan_ui.ask_text = lambda *a,**k:("Bonjour",True); v.on_annot("press",QPointF(300,400),NM)
ok(len(v.history)==1 and len(v.annots)==1,"page 2 : son propre historique")
v.go_prev(); QTest.qWait(500)
ok(v.entry_id==e1 and len(v.history)>=1 and v._revisit,f"retour page 1 : historique rendu ({len(v.history)} pas)")
d_with=dark(e1)
ok(len(v.annots)==2,f"au retour, les coches sont directement modifiables ({len(v.annots)})")
v.undo(); ok(len(v.annots)==1,f"Ctrl+Z #1 : une coche en moins ({len(v.annots)})")
v.undo(); QTest.qWait(200)
ok(len(v.annots)==0 and v.pixel_dirty,"Ctrl+Z jusqu'au bout : page sans coches, réécriture forcée")
v.go_next(); QTest.qWait(500)
d_without=dark(e1)
ok(d_without<d_with,f"la page 1 de la grille n'a plus les coches ({d_with} → {d_without} pixels sombres)")
v.go_prev(); QTest.qWait(300)
v.redo(); QTest.qWait(100); ok(len(v.redo_stack)>=0,"rétablir sans erreur")
# budget : plafond de pages
v.hist_pages=1; v._page_hist={}; v.history=[v.snapshot()]; v._stash_history(); v.entry_id=e2; v.history=[v.snapshot()]; v._stash_history()
ok(len(v._page_hist)==1,"plafond de pages respecté")
# fermeture par la croix : retouches gardées
v.entry_id=e1; v.load_entry(e1); v.set_annot_tool("mark"); v.on_annot("press",QPointF(350,450),NM); n0=dark(e1)
print('annots avant:',len(v.annots),v.annot_tool,v.entry_id==e1,v.has_changes()); v.reject(); QTest.qWait(200); print('visible:',v.isVisible(), w.page_entries[e1]['source_path'])
ok(dark(e1)>n0,f"croix de la fenêtre : retouches gardées ({n0} → {dark(e1)})")
