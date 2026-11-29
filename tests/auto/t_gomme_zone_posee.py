import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
# Gommer : la zone posée se refait en direct quand on bouge le curseur de fondu ; Valider / Annuler / validation implicite.
import os, sys, tempfile, random
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QImage, QPainter, QColor, QFont
from PyQt6.QtCore import QRectF
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
random.seed(11)
im=QImage(1240,1754,QImage.Format.Format_RGB32)
for y in range(1754):
    for x in range(0,1240,2):
        g=236+random.randint(-9,9); im.setPixelColor(x,y,QColor(g,g,g)); im.setPixelColor(x+1,y,QColor(g,g,g))
p=QPainter(im); p.setFont(QFont("DejaVu Serif",14)); p.setPen(QColor(20,20,20))
for i in range(30): p.drawText(120,160+i*50,"Les cotisations d'assurance seront prélevées. "+str(i))
p.end()
d=tempfile.mkdtemp(); im.save(f"{d}/p0.png")
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=d+"/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([f"{d}/p0.png"]); QTest.qWait(2000)
eid=list(w.grid_order)[0]; w.page_entries[eid]["dpi"]=150
v=m.PageViewer(w,eid); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(600)
v.btn_erase.click(); app.processEvents()
ok(not v.erase_pending_box.isVisible(),"avant la zone : bloc « Valider / Annuler » caché")
cw,ch=v.canvas.width(),v.canvas.height()
zone=QRectF(cw*0.25,ch*(516/1754),cw*0.4,ch*(28/1754))
def grain(pix):
    img=pix.toImage(); sx=img.width()/cw; sy=img.height()/ch
    y0,y1=int(522/1754*img.height()),int(538/1754*img.height()); x0,x1=int(0.28*img.width()),int(0.6*img.width())
    vals=[QColor(img.pixel(x,y)).lightness() for y in range(y0,y1) for x in range(x0,x1,2)]
    mu=sum(vals)/len(vals); return (sum((a-mu)**2 for a in vals)/len(vals))**0.5
v.erase_blend.setValue(0); v.on_zone_selected(zone); app.processEvents(); QTest.qWait(500)
ok(v.erase_pending_box.isVisible() and v._erase_pending is not None,"zone posée : bloc « Valider / Annuler » visible")
n_hist=len(v.history); g0=grain(v.base_pix)
v.erase_blend.setValue(70); QTest.qWait(900); app.processEvents()
g1=grain(v.base_pix)
ok(g1>g0*1.5,f"curseur à 70 : le rendu change en direct sur la page (grain {g0:.1f} → {g1:.1f})")
ok(len(v.history)==n_hist,"l'historique ne grossit pas à chaque mouvement du curseur (une seule action annulable)")
v.erase_blend.setValue(0); QTest.qWait(900); app.processEvents()
ok(abs(grain(v.base_pix)-g0)<0.6,"curseur remis à 0 : retour au gommage simple")
v.erase_blend.setValue(50); QTest.qWait(900); app.processEvents(); g2=grain(v.base_pix)
v._erase_accept(); app.processEvents()
ok(not v.erase_pending_box.isVisible() and v._erase_pending is None,"Valider : bloc caché, zone figée")
v.erase_blend.setValue(90); QTest.qWait(700); app.processEvents()
ok(abs(grain(v.base_pix)-g2)<0.01,"après validation, le curseur ne touche plus la zone")
# annuler
v.on_zone_selected(QRectF(cw*0.25,ch*(916/1754),cw*0.4,ch*(28/1754))); app.processEvents(); QTest.qWait(500)
before=v.base_pix.toImage()
ok(v._erase_pending is not None,"deuxième zone posée")
v._erase_cancel(); app.processEvents()
after=v.base_pix.toImage()
ok(v._erase_pending is None and not v.erase_pending_box.isVisible(),"Annuler : bloc caché")
diff=sum(1 for x in range(380,980,7) for y in range(920,960,3) if before.pixel(x,y)!=after.pixel(x,y))
ok(diff>20,"Annuler : la zone revient comme avant")
# validation implicite : tracer une autre zone fige la précédente
v.erase_blend.setValue(30)
v.on_zone_selected(QRectF(cw*0.25,ch*(616/1754),cw*0.4,ch*(28/1754))); app.processEvents(); QTest.qWait(400)
first=v._erase_pending["rect"]
v.on_zone_selected(QRectF(cw*0.25,ch*(716/1754),cw*0.4,ch*(28/1754))); app.processEvents(); QTest.qWait(400)
ok(v._erase_pending["rect"]!=first,"une nouvelle zone fige la précédente et devient la zone posée")
v.erase_blend.setValue(80); QTest.qWait(700); app.processEvents()
ok(v._erase_pending is not None,"la nouvelle zone reste ajustable")
# annuler (Ctrl+Z) pendant la zone posée : le bloc se referme sans casser
v.undo(); app.processEvents(); v.erase_blend.setValue(10); QTest.qWait(600); app.processEvents()
ok(v._erase_pending is None and not v.erase_pending_box.isVisible(),"après un « Annuler » classique, la zone posée est abandonnée proprement")
sys.stdout.flush(); os._exit(0)
