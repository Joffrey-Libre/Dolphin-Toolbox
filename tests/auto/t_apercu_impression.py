"""Aperçu d'impression : une image par page, PDF préparé réutilisé, nettoyage ; volet sans aperçu si la préparation échoue."""
import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data")
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtGui import QPixmap
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=DATA+"/test_ia.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([w.pdf_path]); QTest.qWait(6000)
for c in w.cards.values(): c.checkbox.setChecked(True)
order=w.get_visible_order(); n=len(order)
job=os.path.join(w.work_dir_obj.name,"impression.pdf")
paths=w._preview_pngs(order,job)
ok(len(paths)==n and n>0,f"une image d'aperçu par page ({len(paths)}/{n})")
ok(os.path.isfile(job) and not QPixmap(paths[0]).isNull(),"PDF préparé gardé pour l'impression, images lisibles")
# le volet reçoit les pages dans l'ordre
captured={}
def fake_setup(parent,total,with_range,title,landscape=False,sample=None,preview=None):
    captured["fn"]=preview; captured["pix"]=[preview(i) for i in (1,n)] if preview else None; return None
w._print_setup=fake_setup
QMessageBox.warning=lambda *a,**k:None
w.print_final()
ok(captured.get("fn") is not None and all(p is not None and not p.isNull() for p in captured["pix"]),"print_final fournit l'aperçu du volet (première et dernière page)")
ok(not os.path.isfile(job) and not any(f.startswith("apercu-page") for f in os.listdir(w.work_dir_obj.name)),"annuler le volet nettoie le PDF et les images")
# préparation impossible : le volet s'ouvre sans aperçu
w._preview_pngs=lambda order,job:[]
captured.clear(); w.print_final()
ok(captured.get("fn") is None and "fn" in captured,"échec de l'aperçu : volet sans aperçu, l'impression reste possible")
import os as _x; _x._exit(0)
