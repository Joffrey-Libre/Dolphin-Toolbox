"""Barre d'outils de la visionneuse : aucun bouton ne déborde ni ne se superpose, même avec une police plus large."""
import os as _o, sys, tempfile
os=_o; os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QToolButton
from PyQt6.QtGui import QImage, QColor, QFont, QFontMetricsF
from PyQt6.QtTest import QTest
app=QApplication([]); ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
import pdf_page_picker as m
d=tempfile.mkdtemp(); im=QImage(600,800,QImage.Format.Format_RGB32); im.fill(QColor("white")); im.save(d+"/a.png")
for taille in (10,13,16):
    f=QFont("DejaVu Sans"); f.setPointSize(taille); app.setFont(f)
    w=m.PdfPagePickerWindow(None,[]); w.pdf_path=d+"/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.show(); app.processEvents()
    w.import_paths([d+"/a.png"]); QTest.qWait(1500)
    v=m.PageViewer(w,list(w.grid_order)[0]); v.resize(1000,700); v.show(); app.processEvents(); QTest.qWait(300)
    from PyQt6.QtWidgets import QFrame
    bar=v.toolbar_scroll.widget(); btns=[b for b in bar.findChildren(QToolButton) if b.isVisible() and b.text()]
    sb=v.toolbar_scroll.horizontalScrollBar()
    ok(v.width()<bar.width() or sb.maximum()==0,f"police {taille} pt : fenêtre {v.width()} px, barre {bar.width()} px, défilement {'oui' if sb.maximum()>0 else 'non'}")
    bad=[]
    for b in btns:
        fm=QFontMetricsF(b.font())
        for line in b.text().split("\n"):
            if fm.horizontalAdvance(line)+4>b.width(): bad.append((b.text(),b.width()))
    btns.sort(key=lambda b:b.mapTo(bar,b.rect().topLeft()).x())
    for a2,b2 in zip(btns,btns[1:]):
        if a2.mapTo(bar,a2.rect().topRight()).x()>b2.mapTo(bar,b2.rect().topLeft()).x()+1: bad.append((a2.text(),b2.text(),"superposés"))
    ok(len(btns)>=10 and not bad,f"police {taille} pt : {len(btns)} boutons, aucun texte coupé ni bouton superposé {bad[:3]}")
    v.resize(2400,700); app.processEvents(); QTest.qWait(200); ok(sb.maximum()==0,"fenêtre large : pas de barre de défilement")
    v.resize(1100,700); app.processEvents(); QTest.qWait(200); v.grab().save(f"/tmp/barre_{taille}.png")
    v.close(); w.close()
sys.stdout.flush(); os._exit(0)
