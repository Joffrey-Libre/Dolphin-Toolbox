import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QDialog, QPlainTextEdit
from PyQt6.QtCore import QPointF, QRectF, QRect, Qt
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
from PyQt6.QtGui import QPixmap
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=DATA+"/test_ia.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([w.pdf_path]); QTest.qWait(3000)
eid=list(w.grid_order)[0]
v=m.PageViewer(w,eid); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(500)
v._ensure_fix_boxes()
print("source",v._fix_source,len(v._fix_boxes), [t for r,t in v._fix_boxes[:8]])
shown={}
def fake_exec(self):
    shown["title"]=self.windowTitle()
    e=self.findChild(QPlainTextEdit); shown["text"]=e.toPlainText()
    return 1
QDialog.exec=fake_exec
# zone autour des 4 premiers mots (en coordonnées canvas)
kx=v.canvas.width()/v.base_pix.width(); ky=v.canvas.height()/v.base_pix.height()
ws=v._fix_boxes[:4]
r=ws[0][0]
for rr,_t in ws: r=r.united(rr)
zone=QRect(int(r.x()*kx)-2,int(r.y()*ky)-2,int(r.width()*kx)+4,int(r.height()*ky)+4)
v.btn_copytext.setChecked(True); ok(v.btn_copytext.isChecked() and not v.btn_capture.isChecked(),"bouton actif seul")
v.on_zone_selected(zone)
print(repr(shown.get("text")))
ok(shown.get("title")=="Copier le texte" and shown["text"].strip()!="","dialogue montré avec texte")
ok(QApplication.clipboard().text()==shown["text"].strip(),"presse-papiers")
ok(w._copied_text_once==shown["text"].strip(),"mémorisé pour l'outil Texte")
ok(not v.btn_copytext.isChecked(),"outil relâché")
# collage one-shot
got={}
m.ask_text = m.pdf_viewer.ask_text = m.pdf_scan_ui.ask_text = lambda p,t,l,text="",multiline=False,width=440:(got.update(pre=text),(text,True))[1]
v.set_annot_tool("text"); NM=Qt.KeyboardModifier.NoModifier; sc=v._scale()
v.on_annot("press",QPointF(300*sc,300*sc),NM); v.on_annot("release",QPointF(300*sc,300*sc),NM)
ok(got.get("pre")==shown["text"].strip(),"pré-rempli au clic")
got.clear(); v.on_annot("press",QPointF(350*sc,350*sc),NM); v.on_annot("release",QPointF(350*sc,350*sc),NM)
ok(got.get("pre","")=="","une seule fois (pré-rempli absent) %r"%got)
# OCR fallback
import shutil
if shutil.which("tesseract"):
    from PyQt6.QtGui import QImage, QPainter, QColor, QFont
    img=QImage(600,120,QImage.Format.Format_RGB32); img.fill(QColor("white")); p=QPainter(img); p.setFont(QFont("DejaVu Sans",30)); p.drawText(20,80,"1 85 04 75 123 456"); p.end()
    v.base_pix=QPixmap.fromImage(img)
    print("ocr:",repr(v._ocr_zone_text(QRectF(0,0,600,120))))
