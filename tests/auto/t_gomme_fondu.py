import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
# Gommer avec le curseur « Fondu avec le papier » : à 0, gommage simple ; en montant, grain recréé dans la zone et bords
# estompés, sans jamais recouvrir une lettre voisine. Séparation page | panneau déplaçable et mémorisée. Pages fictives.
import os, sys, tempfile, random
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtGui import QImage, QPainter, QColor, QFont
from PyQt6.QtCore import Qt, QRectF, QRect
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m, pdf_fixtext as f
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
random.seed(7)
def page():
    im=QImage(1240,1754,QImage.Format.Format_RGB32)
    for y in range(1754):
        for x in range(0,1240,2):
            g=236+random.randint(-9,9); im.setPixelColor(x,y,QColor(g,g,g)); im.setPixelColor(x+1,y,QColor(g,g,g))
    p=QPainter(im); p.setFont(QFont("DejaVu Serif",14)); p.setPen(QColor(20,20,20))
    for i in range(30): p.drawText(120,160+i*50,"Les cotisations d'assurance seront prélevées. "+str(i))
    p.end(); return im
def bruit(img,x0,y0,x1,y1):
    v=[QColor(img.pixel(x,y)).lightness() for y in range(y0,y1) for x in range(x0,x1,2)]
    mu=sum(v)/len(v); return (sum((a-mu)**2 for a in v)/len(v))**0.5

im=page(); rect=QRectF(300,516,500,28)
plain=f.erase_blended(im,rect,0)
ref=QImage(im); p=QPainter(ref); f.paint_erase(p,im,rect); p.end()
ok(all(plain.pixel(x,y)==ref.pixel(x,y) for x in range(280,830,11) for y in range(500,560,5)),"curseur à 0 : identique au gommage simple")
b_orig=bruit(im,320,522,780,538); b_plain=bruit(plain,320,522,780,538)
out=f.erase_blended(im,rect,70); b_blend=bruit(out,320,522,780,538)
ok(b_plain<0.6*b_orig,f"gommage simple : zone lisse (écart-type {b_orig:.1f} → {b_plain:.1f})")
ok(0.5*b_orig<b_blend<1.6*b_orig,f"fondu 70 : grain recréé, proche du papier voisin ({b_blend:.1f} pour {b_orig:.1f})")
ok(all(im.pixel(x,y)==out.pixel(x,y) for x,y in ((50,50),(1100,1500),(300,300),(900,700))),"loin de la zone : rien ne change")
touched=sum(1 for x in range(300,800,3) for y in (512,513,514) if im.pixel(x,y)!=out.pixel(x,y))
ok(touched>20,"bords estompés : des pixels juste au-dessus de la zone sont touchés")
# bord irrégulier : la limite haute du fondu n'est pas une ligne droite (plateau de teinte uni au-dessus de la zone)
u=QImage(900,300,QImage.Format.Format_RGB32); u.fill(QColor(230,230,230))
q=QPainter(u); q.fillRect(0,0,900,120,QColor(244,244,244)); q.end()           # papier plus clair au-dessus, pour que le fondu se voie
o_=f.erase_blended(u,QRectF(100,130,700,30),100)
tops=[]
for x in range(160,740,4):
    for y in range(120,131):        # le papier plus sombre commence à 120 ; le fondu l'éclaircit vers la zone, à une hauteur qui varie
        if QColor(o_.pixel(x,y)).lightness()>=241: tops.append(y); break
ok(len(set(tops))>=6,f"bord du fondu irrégulier : {len(set(tops))} hauteurs différentes sur {len(tops)} colonnes")
# coins arrondis : le coin extérieur est moins touché que le milieu d'un bord
mid=sum(1 for dy in range(1,25) if o_.pixel(450,130-dy)!=u.pixel(450,130-dy)); cor=sum(1 for dy in range(1,25) if o_.pixel(100-dy,130-dy)!=u.pixel(100-dy,130-dy))
ok(cor<=mid,f"coins arrondis : le coin est moins étalé que le milieu du bord ({cor} ≤ {mid})")
# encre voisine : une ligne de texte juste au-dessus (baseline 510) ne doit pas être recouverte
dk0=sum(1 for y in range(494,512) for x in range(300,800) if QColor(im.pixel(x,y)).lightness()<110)
dk1=sum(1 for y in range(494,512) for x in range(300,800) if QColor(out.pixel(x,y)).lightness()<110)
ok(dk1>=0.97*dk0,f"lettre voisine jamais recouverte ({dk1}/{dk0} pixels sombres)")
# texture tirée d'un papier propre : fond uniforme sans grain → pas de grain inventé, mais pas de plantage
w=QImage(400,200,QImage.Format.Format_RGB32); w.fill(QColor(240,240,240))
o=f.erase_blended(w,QRectF(50,50,200,40),80); ok(abs(QColor(o.pixel(100,70)).lightness()-240)<=1,"fond uni : reste uni")
ok(f.erase_blended(im,QRectF(0,0,1240,1754),80).size()==im.size(),"zone énorme : pas de plantage")

# --- fenêtre : curseur, toutes les pages, séparation
d=tempfile.mkdtemp(); P=[page(),page()]
for k in range(2): P[k].save(f"{d}/p{k}.png")
win=m.PdfPagePickerWindow(None,[]); win.pdf_path=d+"/x.pdf"; win.work_dir_obj=tempfile.TemporaryDirectory(); win.build_ui(); win.resize(1300,800); win.show(); app.processEvents()
win.import_paths([f"{d}/p{k}.png" for k in range(2)]); QTest.qWait(2500)
ids=list(win.grid_order)
for e in ids: win.page_entries[e]["dpi"]=150
asked=[]; QMessageBox.question=staticmethod(lambda *a,**k:(asked.append(a[2]),QMessageBox.StandardButton.Yes)[1])
v=m.PageViewer(win,ids[0]); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(600)
ok(v.erase_blend.value()==40 and not hasattr(v,"erase_grain_box"),"curseur à 40 au départ ; plus de cases grain / transparence")
v.btn_erase.click(); app.processEvents(); ok(v.erase_blend.isVisible(),"curseur visible en mode rectangle")
v.erase_blend.setValue(60); ok("60" in v.erase_blend_label.text(),"libellé du curseur suit la valeur")
v.erase_all_box.setChecked(True)
cw,ch=v.canvas.width(),v.canvas.height()
v.on_zone_selected(QRectF(cw*0.25,ch*(516/1754),cw*0.4,ch*(28/1754))); app.processEvents(); QTest.qWait(1200)
ok(len(asked)==0,"zone posée : rien n'est encore appliqué aux autres pages")
v._erase_accept(); app.processEvents(); QTest.qWait(2000)
ok(len(asked)==1 and "fondu" in asked[0],"la confirmation annonce le fondu")
o2=QImage(win.page_entries[ids[1]]["source_path"])
ok(bruit(o2,330,522,760,538)>0.5*bruit(P[1],330,522,760,538),"page 2 : grain recréé dans la zone")
ok(all(o2.pixel(x,y)==P[1].pixel(x,y) for x,y in ((50,50),(1100,1500))),"page 2 : hors zone inchangée")
# séparation déplaçable
ok(v.split_main.orientation()==Qt.Orientation.Horizontal and v.split_main.count()==2,"séparation page | panneau présente")
w0=v._side.width(); ok(w0>=272,f"largeur du panneau au départ : {w0} px")
v.split_main.setSizes([600,500]); app.processEvents(); v.split_main.splitterMoved.emit(600,1); app.processEvents()
ok(v._side.width()>w0+100,f"séparation déplacée : panneau élargi ({v._side.width()} px)")
ok(v._side.width()<=640 and m.pdf_viewer.load_panel_width()==v._side.width(),"largeur mémorisée dans le fichier de réglages")
v.split_main.setSizes([2000,100]); app.processEvents(); ok(v._side.width()>=272,"le panneau ne peut pas devenir plus étroit que le minimum")
v.erase_fold_box.setChecked(True)
ok(not v.erase_blend.isEnabled(), "« Pli ou traits seulement » coché : le curseur de fondu est grisé")
v.erase_fold_box.setChecked(False)
ok(v.erase_blend.isEnabled(), "case décochée : le curseur est de nouveau actif")
sys.stdout.flush(); os._exit(0)
