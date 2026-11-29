"""Impression « Remplir la page » : plus de bandes blanches (page de forme différente de la feuille) ; « Page entière » garde tout."""
import os as _o, sys, tempfile, subprocess
os=_o; os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QImage, QColor, QPainter, QPixmap, QPageSize
from PyQt6.QtPrintSupport import QPrinter
app=QApplication([]); import pdf_page_picker as m, pdf_print as pp
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
d=tempfile.mkdtemp()
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=d+"/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui()
# page verte un peu plus large que l'A4 (forme 0,66 au lieu de 0,707), repère noir au centre
img=QImage(660,1000,QImage.Format.Format_RGB32); img.fill(QColor(190,235,170))
p=QPainter(img); p.fillRect(300,480,60,40,QColor("black")); p.end(); pix=QPixmap.fromImage(img)
def rendre(cfg,name):
    pdf=f"{d}/{name}.pdf"
    pr=QPrinter(QPrinter.PrinterMode.HighResolution); pr.setOutputFormat(QPrinter.OutputFormat.PdfFormat); pr.setOutputFileName(pdf)
    pr.setPageSize(QPageSize(QPageSize.PageSizeId.A4)); pr.setResolution(150)
    w._fill_margins(pr,cfg)
    pa=QPainter(pr); w._paint_fitted(pa,pr,pix,fill=cfg.get("fit")=="fill"); pa.end()
    subprocess.run(["pdftoppm","-png","-r","50","-singlefile",pdf,f"{d}/{name}"],check=True)
    return QImage(f"{d}/{name}.png")
def is_green(c): return abs(c.red()-190)<12 and abs(c.green()-235)<12
for name,cfg in (("fit",{"fit":"fit"}),("fill",{"fit":"fill"})):
    im=rendre(cfg,name); W,H=im.width(),im.height()
    corners=[im.pixelColor(x,y) for x in (2,W-3) for y in (2,H-3)]
    edges=[im.pixelColor(2,H//2),im.pixelColor(W-3,H//2),im.pixelColor(W//2,2),im.pixelColor(W//2,H-3)]
    if name=="fill":
        ok(all(is_green(c) for c in corners+edges),"remplir : les quatre coins et les bords sont verts (aucune bande blanche)")
        ok(im.pixelColor(W//2,H//2).lightness()<60,"remplir : le centre est resté centré")
    else:
        ok(any(c.lightness()>240 for c in edges+corners),"page entière : des marges blanches restent (comme avant)")
# panneau d'impression : le choix existe, est mémorisé
pan=pp.PrintPanel(None,1,False,"t")
ok(pan.fit_combo.count()==2 and pan.settings()["fit"]=="fit","panneau : choix « Taille sur la feuille », « Page entière » par défaut")
pan.fit_combo.setCurrentIndex(1); ok(pan.settings()["fit"]=="fill","panneau : « Remplir la page » transmis dans les réglages")
import os as _x; _x._exit(0)
