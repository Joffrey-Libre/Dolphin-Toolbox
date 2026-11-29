import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile, subprocess
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QImage
from PyQt6.QtPrintSupport import QPrinter
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=DATA+"/test_ia.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([w.pdf_path]); QTest.qWait(6000)
t=tempfile.mkdtemp()
from PyQt6.QtWidgets import QMessageBox
QMessageBox.warning=lambda *a,**k:print("WARN",a[1:])
for c in w.cards.values(): c.checkbox.setChecked(True)
print("order",len(w.get_visible_order()))
def run(level, tag):
    out=os.path.join(t,tag+".pdf")
    def setup(parent,total,with_range,title,landscape=False,sample=None,preview=None):
        p=QPrinter(QPrinter.PrinterMode.HighResolution); p.setOutputFormat(QPrinter.OutputFormat.PdfFormat); p.setOutputFileName(out)
        return p,{"level":level,"test":False,"copies":1,"first":1,"last":total,"printer":"","duplex":"none","more":False}
    w._print_setup=setup
    w.print_final()
    subprocess.run(["pdftoppm","-png","-r","50","-f","1","-l","1",out,os.path.join(t,tag)],check=True)
    f=[x for x in os.listdir(t) if x.startswith(tag+"-") and x.endswith(".png")][0]
    im=QImage(os.path.join(t,f)).convertToFormat(QImage.Format.Format_RGB32)
    s=[0,0,0];n=0
    for y in range(0,im.height(),3):
        for x in range(0,im.width(),3):
            c=im.pixelColor(x,y); s[0]+=c.red();s[1]+=c.green();s[2]+=c.blue();n+=1
    return [v/n for v in s], out
a,pa=run("none","a"); b,pb=run("strong","b")
print(a,b)
ok(os.path.getsize(pa)>1000 and os.path.getsize(pb)>1000,"PDF produits")
ok(abs(a[2]-b[2])>0.5 or abs(a[1]-b[1])>0.5,"niveau fort change les couleurs")
# print_image
eid=list(w.grid_order)[0]; v=m.PageViewer(w,eid); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(500)
from PyQt6.QtGui import QPixmap
pix=QPixmap(400,300); pix.fill(__import__("PyQt6.QtGui",fromlist=["QColor"]).QColor(205,229,208))
w._print_setup=lambda *a,**k:(lambda p:(p,{"level":"strong","test":False}))(([x for x in [QPrinter(QPrinter.PrinterMode.HighResolution)]][0]))
pr=QPrinter(QPrinter.PrinterMode.HighResolution); pr.setOutputFormat(QPrinter.OutputFormat.PdfFormat); pr.setOutputFileName(os.path.join(t,"c.pdf"))
w._print_setup=lambda *a,**k:(pr,{"level":"strong","test":False})
w.print_image(pix,v)
ok(os.path.isfile(os.path.join(t,"c.pdf")) and os.path.getsize(os.path.join(t,"c.pdf"))>500,"print_image écrit un PDF")
# repli sans pdf_print
m.pdf_print=m.pdf_print_ui.pdf_print=None
pr2=QPrinter(); pr2.setOutputFormat(QPrinter.OutputFormat.PdfFormat); pr2.setOutputFileName(os.path.join(t,"d.pdf"))
import PyQt6.QtWidgets as QW
QW.QDialog.exec=lambda s:1
m.QPrintDialog.exec=lambda s:1
r=type(w)._print_setup(w,w,1,False,"x")
ok(r is not None and r[1]["level"]=="none","repli sans pdf_print")
ok(w._print_colored_pix(pix,"strong") is pix,"sans pdf_print : image inchangée")
