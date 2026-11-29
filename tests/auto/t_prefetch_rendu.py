import os as _o, tempfile as _t
# Les pages PDF sont rendues en arrière-plan : à l'ouverture de la visionneuse, le rendu est déjà prêt
import os, sys, tempfile, time, glob
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
from PIL import Image
app=QApplication([]); import pdf_page_picker as m, pdf_render as R
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
d=tempfile.mkdtemp(); Image.new("RGB",(1500,2100),(240,240,240)).save(d+"/a.pdf",resolution=200)
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=d+"/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([d+"/a.pdf"]); QTest.qWait(4500)
fl=glob.glob(w.work_dir_obj.name+"/preview-*.jpg")
ok(len(fl)==1,"rendu haute résolution préparé en arrière-plan : %s"%[os.path.basename(f) for f in fl])
ok(not glob.glob(w.work_dir_obj.name+"/preview-*.tmp*"),"aucun fichier temporaire oublié")
eid=list(w.grid_order)[0]; t=time.time(); p=w.get_highres_path_for_entry(w.page_entries[eid]); dt=time.time()-t
ok(p in fl and dt<0.05,"ouverture : rendu déjà prêt (%.3f s)"%dt)
# clic pendant la préparation : la visionneuse attend le rendu en cours, sans en refaire un second
w2=m.PdfPagePickerWindow(None,[]); w2.pdf_path=d+"/y.pdf"; w2.work_dir_obj=tempfile.TemporaryDirectory(); w2.build_ui(); w2.show(); app.processEvents()
w2.import_paths([d+"/a.pdf"]); QTest.qWait(500)
e2=list(w2.grid_order)[0]; p2=w2.get_highres_path_for_entry(w2.page_entries[e2])
ok(p2 and os.path.isfile(p2) and len(glob.glob(w2.work_dir_obj.name+"/preview-*.jpg"))==1 and not glob.glob(w2.work_dir_obj.name+"/preview-*.tmp*"),"clic pendant la préparation : un seul rendu, fichier complet")
