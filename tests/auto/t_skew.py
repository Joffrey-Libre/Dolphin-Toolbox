import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, subprocess, tempfile, time, glob
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QImage
app=QApplication([]); import pdf_page_picker as m
from pdf_scanclean import detect_skew
d=tempfile.mkdtemp()
subprocess.run(["pdftoppm","-r","150","-f","1","-l","1","-png",DATA+"/test_ia.pdf",d+"/p"],check=True)
base=glob.glob(d+"/p*.png")[0]
bad=0
def rot(src,a,out): subprocess.run(["convert",src,"-background","white","-rotate",str(a),"+repage",out],check=True)
for a in (0,0.5,1,-1,2.5,-2.5,4,-6,8,-9,12):
    out=f"{d}/r{a}.png"; rot(base,a,out)
    t=time.time(); r=detect_skew(QImage(out)); dt=time.time()-t
    exp=(-a+0.35) if abs(a)<10 else None   # la page de test a déjà 0,35° d'inclinaison d'origine
    good=(r is None and exp is None) or (r is not None and exp is not None and abs(r-exp)<=0.25)
    bad+=not good
    print(f"{'OK  ' if good else 'ÉCHEC'} page tournée de {a:+5}° → correction détectée {r} (attendu {exp}) {dt:.1f}s")
# vérification de bout en bout : appliquer la correction redresse la page
out=f"{d}/r3.png"; rot(base,3,out); r=detect_skew(QImage(out)); fixed=f"{d}/f.png"; rot(out,r,fixed); r2=detect_skew(QImage(fixed))
print("bout en bout : après correction, reste",r2); bad+= r2 is None or abs(r2)>0.3
# lettre réelle de l'utilisateur, redressée et penchée
src=base
for a in (0,2,-3):
    out=f"{d}/u{a}.png"; rot(src,a,out); r=detect_skew(QImage(out)); print("page d'essai tournée de",a,"→",r); bad+= r is None or abs(r-(-a+0.3))>0.45
# page vide / bruit / photo
blank=QImage(800,1100,QImage.Format.Format_RGB32); blank.fill(0xffffff); print("page vide →",detect_skew(blank))
import random; random.seed(1); noise=QImage(800,1100,QImage.Format.Format_RGB32)
for y in range(0,1100):
    for x in range(0,800): noise.setPixel(x,y,0xffffff if random.random()>0.15 else 0)
print("bruit →",detect_skew(noise))
print("ÉCHECS:",bad)
