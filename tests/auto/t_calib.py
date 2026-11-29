import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, math, random, time
os.environ["QT_QPA_PLATFORM"]="offscreen"
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtGui import QGuiApplication, QImage, QColor, QPainter, QTransform
from PyQt6.QtCore import Qt
app=QGuiApplication([]); import printer_calibration as pc
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
W=(235,232,214); K=(25,25,36); GAM=(1.25,1.1,0.9)
def printer(v,c): return K[c]+(W[c]-K[c])*((v/255.0)**GAM[c])
def sim_scan(angle=1.5, shift=(30,45), noise=2, cut=False, dpi=300):
    chart=pc.make_chart(dpi)
    # impression simulée : réponse par canal
    lut=[[int(round(printer(v,c))) for v in range(256)] for c in range(3)]
    img=QImage(chart.size(),QImage.Format.Format_RGB32)
    for y in range(chart.height()):
        for x in range(chart.width()):
            q=QColor(chart.pixel(x,y)); img.setPixelColor(x,y,QColor(lut[0][q.red()],lut[1][q.green()],lut[2][q.blue()]))
    # vitre : fond gris clair du couvercle, feuille tournée
    S=max(chart.width(),chart.height())+160; canvas=QImage(S,S,QImage.Format.Format_RGB32); canvas.fill(QColor(250,250,250))
    p=QPainter(canvas); p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    p.translate(S/2+shift[0]-60,S/2+shift[1]-60); p.rotate(angle); p.translate(-chart.width()/2,-chart.height()/2)
    p.drawImage(0,0,img); p.end()
    if cut:
        p=QPainter(canvas); p.fillRect(0,0,canvas.width(),160,QColor(250,250,250)); p.end()
    if noise:
        random.seed(1)
        for _ in range(60000):
            x=random.randrange(canvas.width()); y=random.randrange(canvas.height()); c=QColor(canvas.pixel(x,y))
            d=random.randint(-noise,noise); canvas.setPixelColor(x,y,QColor(max(0,min(255,c.red()+d)),max(0,min(255,c.green()+d)),max(0,min(255,c.blue()+d))))
    return canvas
t0=time.time(); scan=sim_scan(); print("sim",round(time.time()-t0,1),"s")
t0=time.time(); res=pc.read_chart(scan); print("lecture",round(time.time()-t0,1),"s",res["problems"],res["paper"],res["scale_ratio"])
ok(res["ok"],"mire repérée (tournée 1,5°, décalée)")
corr=pc.compute_correction(res); print("sat",corr["sat"],corr["stats"],pc.describe(corr))
# vérification : ce que donnerait l'impression corrigée
errs=[]; before=[]
for v in range(8,248,8):
    for c in range(3):
        sent=corr["curves"]["RGB"[c]][v]
        got=printer(sent,c); want=K[c]+(v/255.0)*(W[c]-K[c])
        errs.append(abs(got-want)); before.append(abs(printer(v,c)-want))
print("erreur moyenne avant %.1f après %.1f ; max après %.1f"%(sum(before)/len(before),sum(errs)/len(errs),max(errs)))
ok(sum(errs)/len(errs)<3 and sum(errs)/len(errs)<sum(before)/len(before)/3,"courbes ramènent la réponse vers la cible")
# rotation 180 / travers
for ang in (180,90):
    r=pc.read_chart(sim_scan(angle=ang+1)); ok(r["ok"],f"feuille posée à {ang}°")
r=pc.read_chart(sim_scan(cut=True)); print(r["problems"]); ok(not r["ok"],"feuille coupée refusée")
white=QImage(1000,1400,QImage.Format.Format_RGB32); white.fill(QColor("white")); r=pc.read_chart(white); ok(not r["ok"] and r["problems"],"page blanche refusée")
r=pc.read_chart(sim_scan(dpi=150),dpi=300); print(r["problems"]); ok(not r["ok"],"mauvaise résolution signalée")
# stockage
prefs=pc.save_for({}, "Brother", corr, "Scanner X"); ok(pc.load_for(prefs,"Brother")["sat"]==corr["sat"] and pc.load_for(prefs,"Autre") is None,"stockage par imprimante")
# clut ImageMagick
import subprocess; pc.make_clut(corr,"/tmp/clut.png"); sc=QImage(40,10,QImage.Format.Format_RGB32); sc.fill(QColor(128,128,128)); sc.save("/tmp/in.png")
subprocess.run(["convert","/tmp/in.png","/tmp/clut.png","-clut","-modulate","100,%d,100"%corr["sat"],"/tmp/out.png"],check=True)
o=QColor(QImage("/tmp/out.png").pixel(5,5)); print("gris 128 ->",o.red(),o.green(),o.blue(),"attendu",[corr["curves"][c][128] for c in "RGB"])
