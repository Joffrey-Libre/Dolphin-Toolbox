import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
# Occultation : un mot gommé doit avoir disparu du PDF final (texte et image), pas seulement être masqué.
import os, sys, tempfile, subprocess
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QRectF, QRect, QPoint
from PyQt6.QtGui import QPdfWriter, QPainter, QFont, QPageSize
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
d=tempfile.mkdtemp(); src=d+"/src.pdf"
wr=QPdfWriter(src); wr.setPageSize(QPageSize(QPageSize.PageSizeId.A4)); p=QPainter(wr)
p.setFont(QFont("DejaVu Sans",20)); p.drawText(500,1000,"Bonjour public"); p.drawText(500,2000,"SECRETXYZ confidentiel"); p.drawText(500,3000,"Fin public"); p.end()
def txt(f): return subprocess.run(["pdftotext",f,"-"],capture_output=True,text=True).stdout
ok("SECRETXYZ" in txt(src),"PDF de départ : le mot secret est dans le texte")
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=src; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([src]); QTest.qWait(1500)
v=m.PageViewer(w,list(w.grid_order)[0]); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(500)
# repère la ligne secrète : on gomme une bande à la hauteur de y=2000/(résolution du PDF 1200 dpi) soit ~ 1/6 de pouce*… → via proportions de la page
pix=v.canvas.pixmap(); W,H=pix.width(),pix.height()
pdfH=11.69*1200; y=2000/pdfH*H; band=QRectF(0,y-60*H/pdfH*1.0-H*0.02,W,H*0.05)
v.tool="erase"; v.on_zone_selected(band); app.processEvents(); v.commit()
for e in w.grid_order: w.cards[e].checkbox.setChecked(True)
out=d+"/out.pdf"
w._confirm_create=lambda order:True; w._confirm_protected_overwrite=lambda p:True
from PyQt6.QtWidgets import QMessageBox
msgs=[]; w._pdf_failure=lambda t,e=None:msgs.append(t)
QMessageBox.information=staticmethod(lambda *a,**k:msgs.append(a[2] if len(a)>2 else ""))
w._skip_open_after_save=True; w.create_pdf(quick=True,target=out); print("messages:",msgs,os.listdir(d)); QTest.qWait(1500); app.processEvents()
ok(os.path.exists(out),"PDF final créé")
t=txt(out); raw=open(out,"rb").read()
ok("SECRETXYZ" not in t,"le mot gommé n'est plus dans le texte du PDF final")
ok(b"SECRETXYZ" not in raw,"le mot gommé n'apparaît nulle part dans les octets du fichier")
ok("Bonjour" in t or "public" in t or len(t.strip())==0,f"(info) texte restant : {t.strip()[:60]!r}")
# Le texte disparaît parce que la page entière devient une image : on vérifie donc aussi, à l'image,
# que la ligne gommée est vide alors que les autres lignes sont toujours là.
subprocess.run(["pdftoppm","-r","50","-png","-singlefile",out,d+"/r"])
from PyQt6.QtGui import QImage
im=QImage(d+"/r.png"); Wi,Hi=im.width(),im.height()
def noir(y0,y1): return sum(1 for y in range(int(y0*Hi),int(y1*Hi)) for x in range(Wi) if im.pixelColor(x,y).lightness()<120)
yb=1000/pdfH; ys=2000/pdfH; yf=3000/pdfH
ok(noir(yb-0.02,yb+0.005)>20,"la ligne « Bonjour public » est toujours visible")
ok(noir(yf-0.02,yf+0.005)>20,"la ligne « Fin public » est toujours visible")
ok(noir(ys-0.02,ys+0.005)==0,"la ligne gommée est bien vide à l'image")
