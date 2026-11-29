import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=DATA+"/test_ia.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([w.pdf_path]); QTest.qWait(2500)
eid=list(w.grid_order)[0]
v=m.PageViewer(w,eid); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(500)
ok(not hasattr(v,"tab_adjust"),"onglet Réglages supprimé")
ok(v.tab_annot.isChecked() and not v.tab_text.isChecked() and v.canvas.annot_mode and v.annot_tool=="select","départ : onglet Annoter, outil Sélection")
ok(v.btn_filters.isEnabled(),"bouton Filtres et luminosité actif")
# fenêtre filtres
v.toggle_adjust_window(); app.processEvents(); ok(v.adjust_win.isVisible(),"fenêtre Filtres et luminosité ouverte")
ok(v.adjust_win.isVisible() and v.isVisible(),"visionneuse toujours utilisable (fenêtre non bloquante)")
i=[k for k,_ in m.FILTER_CHOICES].index("gray") if any(k=="gray" for k,_ in m.FILTER_CHOICES) else 1
v.filter_combo.setCurrentIndex(i); QTest.qWait(300)
ok(v.params["filter"]!="none" and len(v.history)>=1,f"filtre appliqué ({v.params['filter']}) avec annulation")
v.sl_brightness.setValue(20); QTest.qWait(300); ok(v.params["brightness"]==20,"luminosité en direct")
v.params["angle"]=-2.0
v.reset_params(); ok(v.params["filter"]=="none" and v.params["brightness"]==0 and v.params["angle"]==-2.0,"Réinitialiser : filtres remis à zéro, redressement gardé")
v.undo(); ok(True,"annulation sans erreur")
v.toggle_adjust_window(); ok(not v.adjust_win.isVisible(),"fenêtre refermée par le bouton")
# onglets
v.tab_text.click(); ok(v._side_n==2 and v.tab_text.isChecked() and not v.tab_annot.isChecked(),"onglet Texte")
v.tab_text.click(); ok(v.tab_text.isChecked(),"recliquer sur l'onglet actif ne le décoche pas")
# gommer : zone mode
v.btn_erase.click(); app.processEvents()
ok(v._side_n==0 and not v.tab_annot.isChecked() and not v.tab_text.isChecked() and not v.canvas.annot_mode,"Gommer : aucun onglet, mode zone")
ok(v.erase_box.isVisibleTo(v.erase_box.parentWidget()),"options du gommage visibles")
v.btn_erase.click(); app.processEvents()
ok(v._side_n==2 and v.tab_text.isChecked() and v.canvas.annot_mode,"fin de Gommer : retour à l'onglet Texte")
v.btn_capture.click(); app.processEvents(); ok(v._side_n==0 and v.tool=="capture","Capturer : mode zone")
v.tab_annot.click(); app.processEvents(); ok(v._side_n==1 and not v.btn_capture.isChecked() and v.tool is None,"clic sur un onglet : Capturer s'arrête")
# changement de page : fenêtre synchronisée
v.go_next(); QTest.qWait(400); ok(v.filter_combo.currentData()==v.params["filter"],"changement de page : réglages synchronisés")
v.go_prev(); QTest.qWait(300); v.toggle_adjust_window(); app.processEvents()
v.resize(1127,943); app.processEvents(); QTest.qWait(300)
v.grab().save("/tmp/viewer_new.png"); v.adjust_win.grab().save("/tmp/adjust_win.png")
