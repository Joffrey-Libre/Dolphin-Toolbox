import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=DATA+"/test_ia.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([DATA+"/test_ia.pdf"]); QTest.qWait(3000)
eid=list(w.grid_order)[0]
v=m.PageViewer(w,eid); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(500)
m.ask_text = m.pdf_viewer.ask_text = m.pdf_scan_ui.ask_text = lambda *a,**k:("Dupont",True)
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
NM=Qt.KeyboardModifier.NoModifier
sc=v._scale()
def P(ix,iy): # image coords -> écran
    return v.canvas.mapFromParent(QPointF(0,0)) if False else QPointF(ix*sc, iy*sc)
v.set_annot_tool("text")
v.on_annot("press",P(300,300),NM); v.on_annot("release",P(300,300),NM)
ok(len(v.annots)==1,"1 texte posé")
a=v.annots[0]; b=m.annot_bounds(a); c=b.center()
# clic sur le texte : pas de nouveau texte, sélection
v.on_annot("press",P(c.x(),c.y()),NM); v.on_annot("release",P(c.x(),c.y()),NM)
ok(len(v.annots)==1 and v.sel is None,"clic sur le texte : pas de doublon, pas de cadre bleu qui reste")
# glisser
x0=a["pos"].x(); y0=a["pos"].y()
v.on_annot("press",P(c.x(),c.y()),NM); v.on_annot("move",P(c.x()+120,c.y()+80),NM); v.on_annot("release",P(c.x()+120,c.y()+80),NM)
ok(v.sel is None and len(v.annots)==1 and abs(a["pos"].x()-x0-120)<2 and abs(a["pos"].y()-y0-80)<2,f"glissé : déplacé de ({a['pos'].x()-x0:.0f},{a['pos'].y()-y0:.0f})")
ok(v.annot_tool=="text","outil Texte toujours actif")
v.undo(); a=v.annots[0]; ok(abs(a["pos"].x()-x0)<2,"Annuler remet le texte en place")
# ailleurs : nouveau texte
v.on_annot("press",P(900,900),NM); v.on_annot("release",P(900,900),NM)
ok(len(v.annots)==2,"clic ailleurs : nouveau texte posé")
# double-clic : édition
called=[]; v.edit_text_annot=lambda x: called.append(x)
v.on_annot("double",P(c.x(),c.y()),NM)
ok(len(called)==1 and called[0] is v.annots[0],"double-clic : fenêtre de modification")
# coche et tampon
v.set_annot_tool("mark"); v.on_annot("press",P(500,1200),NM); mk=v.annots[-1]; n=len(v.annots)
v.on_annot("press",P(500,1200),NM); v.on_annot("move",P(560,1230),NM); v.on_annot("release",P(560,1230),NM)
ok(len(v.annots)==n and abs(mk["pos"].x()-560)<2,"coche : se déplace sans doublon")
# texte : le milieu de la première ligne tombe sur le clic
v.annots.clear(); v.set_annot_tool("text"); v.on_annot("press",P(700,700),NM); v.on_annot("release",P(700,700),NM)
b=m.annot_bounds(v.annots[0]); fm=m.QFontMetricsF(m.annot_font(v.annots[0]))
ok(abs(v.annots[0]["pos"].x()-700)<1 and abs(b.y()+fm.height()/2-700)<1,f"texte posé : milieu de ligne à y={b.y()+fm.height()/2:.1f} (clic 700), bord gauche x={v.annots[0]['pos'].x():.0f}")
# croix : on la pose puis le curseur de taille agit sur elle, sans cadre bleu
v.annots.clear(); v.set_annot_tool("mark"); v.on_annot("press",P(300,300),NM); v.on_annot("release",P(300,300),NM)
mk=v.annots[0]; s0=mk["size"]; v.on_annot_size(s0+25)
ok(mk["size"]==s0+25 and v.sel is None,f"croix posée puis curseur : taille {s0} → {mk['size']}, pas de cadre")
v.undo(); ok(v.annots and v.annots[0]["size"]==s0,"Annuler remet la taille d'avant")
v.on_annot("press",P(600,600),NM); v.on_annot("release",P(600,600),NM); n=len(v.annots); big=v.annots[-1]["size"]
v.on_annot_size(big+10); ok(v.annots[-1]["size"]==big+10 and v.annots[0]["size"]==s0,"2e croix ajustée seule, la 1re ne bouge pas")
v.set_annot_tool("select"); v.on_annot_size(big+30); ok(v.annots[-1]["size"]==big+10,"outil Sélection sans sélection : rien n'est modifié")
# gomme : cadre de sélection visible
from PyQt6.QtGui import QImage
from PyQt6.QtCore import QRect, QPoint
v.btn_erase.setChecked(True); app.processEvents(); QTest.qWait(200)
cv=v.canvas; QTest.mousePress(cv, Qt.MouseButton.LeftButton, NM, QPoint(100,100)); QTest.mouseMove(cv, QPoint(260,200)); app.processEvents()
img=cv.grab().toImage(); red=sum(1 for x in range(100,262,2) for y in (100,101,199,200) if (lambda c:c.red()>180 and c.green()<90)(img.pixelColor(x,y)))
ok(red>20,f"gomme : cadre rouge visible pendant le tracé ({red} points)")
QTest.mouseRelease(cv, Qt.MouseButton.LeftButton, NM, QPoint(260,200))
