"""Le numéro de version figure dans la barre de titre de l'éditeur et de la visionneuse."""
import os as _o, tempfile
import os, sys
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QImage, QColor
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
from pdf_ui import APP_VERSION
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
d=tempfile.mkdtemp(); im=QImage(600,800,QImage.Format.Format_RGB32); im.fill(QColor("white")); im.save(d+"/a.png")
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=d+"/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.show(); app.processEvents()
ok(APP_VERSION in w.windowTitle(),f"titre de l'éditeur : {w.windowTitle()}")
w.import_paths([d+"/a.png"]); QTest.qWait(2000); w.refresh_title(); app.processEvents()
ok(APP_VERSION in w.windowTitle() and "Éditeur de PDF avancé" in w.windowTitle(),f"après import : {w.windowTitle()}")
v=m.PageViewer(w,list(w.grid_order)[0]); v.show(); app.processEvents()
ok(APP_VERSION in v.windowTitle(),f"titre de la visionneuse : {v.windowTitle()}")
import projet
if projet.APPIMAGE:                     # éditeur seul : le CHANGELOG du dépôt de l'AppImage a une entrée pour sa version
    jn=open(_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","CHANGELOG.md"),encoding="utf-8").read()
    ok(f"## {APP_VERSION}\n" in jn,"le CHANGELOG a une entrée pour la version de l'éditeur")
else:
    ins=open(_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","install.sh"),encoding="utf-8").read()
    ok(f"# VERSION {APP_VERSION}" in ins,"install.sh et l'éditeur ont le même numéro")
os._exit(0)
