import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m, pdf_forms_ui as fu
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=DATA+"/test_ia.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.show(); app.processEvents()
w.import_paths([w.pdf_path]); QTest.qWait(2500)
QMessageBox.exec=lambda self:0
box={}
w.run_viewer=lambda dlg: box.update(d=dlg)
w.open_form_dialog(w.form_source_for(list(w.grid_order)[0])); d=box["d"]; d.show(); app.processEvents(); QTest.qWait(500)
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
view=d.pages[0]
d.set_mode("cross"); ok(d.size_slider.value()==11,"curseur synchronisé avec la case (11)")
it=fu.FreeItem(view,"cross",100.0,100.0,11); view.items.append(it); d.select_item(it)
cx,cy=it.x+it.size/2,it.y+it.size/2
d.size_slider.setValue(31)
ok(it.size==31 and d.size_spin.value()==31,f"curseur → taille 31")
ok(abs(it.x+it.size/2-cx)<0.01 and abs(it.y+it.size/2-cy)<0.01,"la croix grandit autour de son centre")
d.size_spin.setValue(9); ok(abs(it.x+it.size/2-cx)<0.01 and it.size==9 and d.size_slider.value()==9,"case → taille 9, centre gardé, curseur suivi")
d.set_mode("sign"); ok(d.size_slider.maximum()==400,"signature : curseur jusqu'à 400")
d.set_mode("text"); t=fu.FreeItem(view,"text",50.0,80.0,11,text="Dupont"); view.items.append(t); d.select_item(t)
mid=t.y+t.size*0.75; d.size_spin.setValue(21); ok(abs(t.y+t.size*0.75-mid)<0.01,"texte : milieu de ligne gardé")
