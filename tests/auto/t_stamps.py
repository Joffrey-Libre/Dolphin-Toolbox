import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile, datetime
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QImage, QColor
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
d=tempfile.mkdtemp(); im=QImage(600,800,QImage.Format.Format_RGB32); im.fill(QColor("white")); im.save(d+"/a.png")
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=d+"/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([d+"/a.png"]); QTest.qWait(2000)
v=m.PageViewer(w,list(w.grid_order)[0]); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(500)
v.tab_text.click(); v.set_annot_tool("stamp"); NM=Qt.KeyboardModifier.NoModifier; sc=v._scale()
asked=[]; m.ask_text = m.pdf_viewer.ask_text = m.pdf_scan_ui.ask_text = lambda p,t,l,text="",**k:(asked.append((t,text)),("12/11/2026",True))[1]
today=datetime.date.today().strftime("%d/%m/%Y")
items=[v.stamp_combo.itemText(i) for i in range(v.stamp_combo.count())]; print(items)
def put(name,x):
    v.stamp_combo.setCurrentIndex(items.index(name)); v.on_annot("press",QPointF(x*sc,(200+x/3)*sc),NM); v.on_annot("release",QPointF(x*sc,(200+x/3)*sc),NM); return v.annots[-1]["text"]
ok(put("PAYÉ",150)=="PAYÉ","PAYÉ tout court conservé")
t=put("PAYÉ le… (date à saisir)",300); ok(t=="PAYÉ le 12/11/2026" and asked[-1][1]==today,"PAYÉ le : date saisie (préremplie avec aujourd'hui) -> "+t)
ok(put("NUMÉRISÉ",450)=="NUMÉRISÉ","NUMÉRISÉ")
t=put("NUMÉRISÉ le (date du jour)",520); ok(t=="NUMÉRISÉ le "+today,"NUMÉRISÉ le + date du jour -> "+t)
t=put("NUMÉRISÉ ET ENVOYÉ le (date du jour)",380); ok(t=="NUMÉRISÉ ET ENVOYÉ le "+today,"NUMÉRISÉ ET ENVOYÉ le + date du jour -> "+t)
