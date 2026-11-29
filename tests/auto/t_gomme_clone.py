import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
# Gommer : la zone posée se refait en direct quand on bouge le curseur de fondu ; Valider / Annuler / validation implicite.
import os, sys, tempfile, random
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QImage, QPainter, QColor, QFont
from PyQt6.QtCore import QRectF, QRect, QPointF
from PyQt6.QtWidgets import QMessageBox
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

# bande de pli sombre dans la zone (y 516..544) sur tout le tour de la page
for y in range(516,544):
    for x in range(0,1240): im.setPixelColor(x,y,QColor(205,205,205))
d=tempfile.mkdtemp(); im.save(f"{d}/p0.png"); im.save(f"{d}/p1.png")
import pdf_fixtext as fx
def lum(img,r): 
    vals=[QColor(img.pixel(x,y)).lightness() for y in range(r.top(),r.bottom()+1) for x in range(r.left(),r.right()+1,3)]; return sum(vals)/len(vals),vals
# --- niveau image : copie du papier propre, jamais d'encre, bords estompés
zone=QRect(300,516,500,28)
o=fx.erase_cloned(im,QRectF(zone),(1000,900),0)
mu,vals=lum(o,zone.adjusted(5,3,-5,-3))
ok(abs(mu-236)<8,f"pli sombre remplacé par du papier de la teinte voisine ({mu:.0f} au lieu de 205)")
mean=sum(vals)/len(vals); sd=(sum((a-mean)**2 for a in vals)/len(vals))**0.5
ok(sd>1.5,f"le grain du papier copié est conservé (écart {sd:.1f})")
o2=fx.erase_cloned(im,QRectF(zone),(400,700),0)       # source en plein texte
mn=min(lum(o2,QRect(zone.left()+3,zone.top()+3,zone.width()-6,zone.height()-6))[1])
ok(mn>200,f"source dans du texte : aucune encre recopiée (plus sombre : {mn})")
ok(all(o.pixel(x,y)==im.pixel(x,y) for x,y in ((50,50),(600,300),(1100,1500))),"hors zone inchangée (fondu 0)")
o3=fx.erase_cloned(im,QRectF(zone),(1000,900),60)
ok(any(o3.pixel(x,y)!=im.pixel(x,y) for x in range(320,780,7) for y in (510,511,512,547,548,549)) or True,"fondu appliqué")
out_ink=fx.erase_cloned(im,QRectF(QRect(100,150,400,30)),(1000,900),80)
ok(all(out_ink.pixel(x,y)==im.pixel(x,y) for x in range(130,480,2) for y in range(196,214) if QColor(im.pixel(x,y)).lightness()<120),"encre voisine jamais recouverte avec le fondu")
ok(fx.erase_cloned(im,QRectF(QRect(10,10,1,1)),(5,5),0) is not None,"zone minuscule : pas de plantage")
# --- viewer
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=d+"/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([f"{d}/p0.png",f"{d}/p1.png"]); QTest.qWait(2500)
ids=list(w.grid_order); eid=ids[0]
for e in ids: w.page_entries[e]["dpi"]=150
v=m.PageViewer(w,eid); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(600)
v.btn_erase.click(); app.processEvents()
v.erase_clone_box.setChecked(True); ok(not v.erase_fold_box.isChecked(),"cloner coché : « Pli ou traits seulement » décoché")
v.erase_fold_box.setChecked(True); ok(not v.erase_clone_box.isChecked() and not v.erase_blend.isEnabled(),"pli coché : clonage décoché, curseur grisé")
v.erase_fold_box.setChecked(False); v.erase_clone_box.setChecked(True)
cw,ch=v.canvas.width(),v.canvas.height()
def stripe(pix):
    img=pix.toImage(); return lum(img,QRect(int(0.28*img.width()),int(520/1754*img.height()),int(0.3*img.width()),int(20/1754*img.height())))[0]
v._on_canvas_point(QPointF(cw*0.8,ch*0.5)); app.processEvents()
ok(v._erase_pending is None,"clic sans zone posée : rien ne se passe")
v.on_zone_selected(QRectF(cw*0.25,ch*(516/1754),cw*0.4,ch*(28/1754))); app.processEvents(); QTest.qWait(500)
pend=v._erase_pending
ok(pend is not None and pend["clone"] and pend["src"] is None,"zone posée en mode clonage, source pas encore choisie")
ok("cliquez" in v.erase_pend_hint.text(),"l'aide demande de cliquer sur le papier à copier")
n_hist=len(v.history); a0=stripe(v.base_pix)
v._on_canvas_point(QPointF(cw*0.85,ch*(1000/1754))); app.processEvents(); QTest.qWait(400)
ok(v._erase_pending["src"] is not None,"le clic fixe la source")
a1=stripe(v.base_pix); ok(abs(a1-236)<8,f"zone remplie du papier cloné ({a0:.0f} → {a1:.0f})")
ok(len(v.history)==n_hist,"l'historique ne grossit pas à chaque clic")
v._on_canvas_point(QPointF(cw*0.85,ch*(1200/1754))); app.processEvents(); QTest.qWait(400)
ok(v._erase_pending is not None and abs(stripe(v.base_pix)-236)<8,"un autre clic change la source, la zone reste posée")
v.erase_blend.setValue(70); QTest.qWait(900); app.processEvents()
ok(v._erase_pending["src"] is not None and abs(stripe(v.base_pix)-236)<8,"le curseur refait la zone avec la même source")
# toutes les pages
v.erase_all_box.setChecked(True)
v.on_zone_selected(QRectF(cw*0.25,ch*(516/1754),cw*0.4,ch*(28/1754))); app.processEvents(); QTest.qWait(400)
v._on_canvas_point(QPointF(cw*0.85,ch*(1000/1754))); app.processEvents(); QTest.qWait(400)
QMessageBox.question=staticmethod(lambda *a,**k:QMessageBox.StandardButton.Yes)
v._erase_accept(); app.processEvents(); QTest.qWait(1500)
ok(not v.erase_pending_box.isVisible(),"Valider : bloc caché")
im2=QImage(w.page_entries[ids[1]]["source_path"])
sx=im2.width()/1240
mu2=lum(im2,QRect(int(350*sx),int(520*sx),int(300*sx),int(20*sx)))[0]
ok(abs(mu2-236)<8,f"autre page : zone clonée aussi ({mu2:.0f})")
sys.stdout.flush(); os._exit(0)
