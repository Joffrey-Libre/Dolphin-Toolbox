"""Import d'un long PDF : la barre avance page par page et la fenêtre reste réactive (minuteur qui continue de tourner)."""
import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data")
import os, sys, tempfile, subprocess
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QProgressDialog
from PyQt6.QtCore import QTimer
app=QApplication([]); import pdf_page_picker as m, pdf_import
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
src=_t.mkdtemp(); long_pdf=os.path.join(src,"long.pdf")
subprocess.run(["qpdf","--empty","--pages"]+[DATA+"/test_ia.pdf"]*40+["--",long_pdf],check=True)   # 80 pages
valeurs=[]; labels=[]
class Barre(QProgressDialog):
    def setValue(self,v): valeurs.append(v); super().setValue(v)
    def setLabelText(self,t): labels.append(t); super().setLabelText(t)
pdf_import.QProgressDialog=Barre
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=long_pdf; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.show(); app.processEvents()
battements=[]; t=QTimer(); t.setInterval(30); t.timeout.connect(lambda: battements.append(1)); t.start()
w.import_paths([long_pdf]); t.stop()
ok(len(w.page_entries)==80,f"80 pages importées ({len(w.page_entries)})")
ok(valeurs==sorted(valeurs),"la barre ne recule jamais")
ok(len(set(valeurs))>5,f"la barre avance par étapes ({len(set(valeurs))} valeurs différentes)")
ok(any("Page " in l and " sur 80" in l for l in labels),"le texte indique « Page N sur 80 »")
ok(len(battements)>5,f"la fenêtre reste réactive pendant l'import ({len(battements)} battements du minuteur)")
ok(valeurs[-1]==1000,"la barre finit à 100 %")
sys.stdout.flush(); os._exit(0)
