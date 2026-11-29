import os as _o, tempfile as _t
# L'historique d'annulation ne garde pas des Go de pages : réserve de mémoire, 3 pas minimum
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QImage, QColor, QPixmap
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
d=tempfile.mkdtemp(); im=QImage(600,800,QImage.Format.Format_RGB32); im.fill(QColor("white")); im.save(d+"/a.png")
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=d+"/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([d+"/a.png"]); QTest.qWait(1500)
v=m.PageViewer(w,list(w.grid_order)[0]); v.show(); app.processEvents()
for i in range(10):                                  # 10 pages distinctes de ~140 Mo (7000x5000 x 4 octets)
    big=QImage(7000,5000,QImage.Format.Format_RGB32); big.fill(QColor(i*20,0,0)); v.base_pix=QPixmap.fromImage(big); v.push_history()
ok(3<=len(v.history)<=9,"historique de pages géantes réduit à %d pas"%len(v.history))
v.base_pix=QPixmap.fromImage(QImage(100,100,QImage.Format.Format_RGB32)); v.history.clear()
for i in range(20): v.push_history()
ok(len(v.history)==v.MAX_UNDO,"petites pages : %d pas conservés"%len(v.history))
