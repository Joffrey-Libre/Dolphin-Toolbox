import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
# Gommer : « garder le texte » (pli) et « sur toutes les pages » : le pli disparaît partout, le texte reste.
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtGui import QImage, QPainter, QColor, QFont, QPen
from PyQt6.QtCore import Qt, QRectF
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
def page(seed):
    im=QImage(1240,1754,QImage.Format.Format_RGB32); im.fill(QColor(252,252,250)); p=QPainter(im); p.setFont(QFont("DejaVu Serif",14)); p.setPen(QColor(20,20,20))
    for i in range(30): p.drawText(120,160+i*50,"Les cotisations d'assurance seront prélevées selon l'échéancier. "+str(i+seed))
    # pli : bande grise légère + fin trait sombre irrégulier, sur toute la largeur, traversant une ligne de texte
    p.setPen(QPen(QColor(235,235,235),9)); p.drawLine(0,828+seed,1240,830+seed)
    p.setPen(QPen(QColor(90,90,90),2)); p.drawLine(0,829+seed,600,830+seed); p.drawLine(640,830+seed,1240,831+seed)
    p.end(); return im
d=tempfile.mkdtemp()
for k in range(3): page(k*3).save(f"{d}/p{k}.png")
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=d+"/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([f"{d}/p{k}.png" for k in range(3)]); QTest.qWait(2500)
ids=list(w.grid_order); orig=[QImage(w.page_entries[e]["source_path"]) for e in ids]
for e in ids: w.page_entries[e]["dpi"]=150
asked=[]; QMessageBox.question=staticmethod(lambda *a,**k:(asked.append(a[2]),QMessageBox.StandardButton.Yes)[1])
v=m.PageViewer(w,ids[0]); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(600)
ok(v.erase_fold_box.isChecked()==False and v.erase_all_box.isChecked()==False,"cases décochées au départ")
v.btn_erase.click(); app.processEvents(); ok(v.erase_rect_opts.isVisible(),"options visibles en mode rectangle")
v.erase_fold_box.setChecked(True); v.erase_all_box.setChecked(True)
cw,ch=v.canvas.width(),v.canvas.height()
zone=QRectF(0,ch*(790/1754),cw,ch*(70/1754))
v.on_zone_selected(zone); app.processEvents(); v._erase_accept(); app.processEvents(); QTest.qWait(500)
ok(len(asked)==1 and "2 autre" in asked[0],"confirmation demandée pour les 2 autres pages")
def sombre(img,y0,y1,x0=0,x1=1240): return sum(1 for y in range(y0,y1) for x in range(x0,x1,1) if QColor(img.pixel(x,y)).lightness()<100)
res=[QImage(w.page_entries[e]["source_path"]) for e in ids]
for k in range(3):
    s=3*k; fold_before=sum(1 for x in range(0,1240,3) if QColor(orig[k].pixel(x,830+s)).lightness()<150)
    fold_after=sum(1 for x in range(0,1240,3) if QColor(res[k].pixel(x,830+s)).lightness()<200)
    ok(fold_before>100 and fold_after<8,f"page {k+1} : pli effacé ({fold_before} → {fold_after} points sombres)")
# texte de la zone gardé : ligne de texte à y≈860 traversée par le pli (page 1)
t_before=sombre(orig[1],795,822); t_after=sombre(res[1],795,822)
ok(t_after>=0.93*t_before,f"texte de la zone gardé sur la page 2 ({t_after}/{t_before} pixels sombres)")
ok(sombre(res[2],300,500)==sombre(orig[2],300,500),"hors zone : rien ne change")
ok(all(e in w.modified_entries for e in ids[1:]),"pages marquées modifiées")
# gommage simple « toutes les pages » : zone remplie
w.restore_original(ids[1]); v.load_entry(ids[0]); asked.clear()
v.erase_fold_box.setChecked(False); v.on_zone_selected(QRectF(cw*0.1,ch*0.05,cw*0.3,ch*0.03)); app.processEvents(); v._erase_accept(); app.processEvents(); QTest.qWait(500)
r1=QImage(w.page_entries[ids[1]]["source_path"]); ok(sombre(r1,int(1754*0.05),int(1754*0.08),int(1240*0.1),int(1240*0.4))==0,"gommage simple appliqué aussi à la page 2")
sys.stdout.flush(); os._exit(0)
