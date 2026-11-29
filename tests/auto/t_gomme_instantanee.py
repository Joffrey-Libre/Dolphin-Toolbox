import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
# Gommer : avec le fondu par défaut, la zone s'efface TOUT DE SUITE (gommage simple, pas de rectangle qui attend) puis le fondu est appliqué.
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
cw,ch=v.canvas.width(),v.canvas.height()
zone=QRectF(cw*0.25,ch*(516/1754),cw*0.4,ch*(28/1754))
def grain(pix):
    img=pix.toImage(); sx=img.width()/cw; sy=img.height()/ch
    y0,y1=int(522/1754*img.height()),int(538/1754*img.height()); x0,x1=int(0.28*img.width()),int(0.6*img.width())
    vals=[QColor(img.pixel(x,y)).lightness() for y in range(y0,y1) for x in range(x0,x1,2)]
    mu=sum(vals)/len(vals); return (sum((a-mu)**2 for a in vals)/len(vals))**0.5

import time
v.erase_blend.setValue(40)
g_avant=grain(v.base_pix)
t=time.time(); v.on_zone_selected(zone); dt=time.time()-t
ok(v._erase_pending is not None and v._erase_idle.isActive() and len(v._erase_batch)==1,"fondu : la zone est posée aussitôt, le fondu est programmé juste après")
ok(grain(v.base_pix)<g_avant*0.5,"fondu : la page est déjà gommée (gommage simple) avant le calcul du fondu (%.2f s)"%dt)
n_hist=len(v.history)
QTest.qWait(3500); app.processEvents()
ok(not v._erase_idle.isActive() and not v._erase_batch and grain(v.base_pix)>g_avant*0.2 and len(v.history)==n_hist,"puis le fondu est appliqué, une seule action annulable")
v.btn_erase.click(); app.processEvents()

# Enchaînement : 4 zones à la suite, chacune instantanée (aucun calcul de fondu entre deux), fondu appliqué à toutes quand on s'arrête
v.btn_erase.click(); app.processEvents()
h0=len(v.history); times=[]
for i in range(4):
    z=QRectF(cw*0.25,ch*((516+i*50)/1754),cw*0.4,ch*(28/1754))
    t=time.time(); v.on_zone_selected(z); times.append(time.time()-t); QTest.qWait(30)
ok(max(times)<0.6,"enchaînement : chaque zone est instantanée (%s)"%", ".join("%.2f"%x for x in times))

ok(len(v._erase_batch)==4 and v._erase_idle.isActive() and len(v.history)==h0+4,"enchaînement : 4 zones en attente de fondu, 4 actions annulables")
QTest.qWait(6000); app.processEvents()
ok(not v._erase_batch and len(v.history)==h0+4,"enchaînement : fondu appliqué à toutes après la pause, historique inchangé")
for i in range(4): v.undo() if hasattr(v,"undo") else None
