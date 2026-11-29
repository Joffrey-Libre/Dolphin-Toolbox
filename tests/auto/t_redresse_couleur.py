"""Redressement d'une page à papier coloré : pas de bandes blanches en biseau sur les côtés ; papier blanc inchangé."""
import os as _o, sys, tempfile, subprocess
import os
os.environ["QT_QPA_PLATFORM"]="offscreen"
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtGui import QGuiApplication, QImage, QColor
app=QGuiApplication([]); import pdf_annot as a
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
d=tempfile.mkdtemp()
def run(bg):
    img=QImage(1654,2339,QImage.Format.Format_RGB32); img.fill(QColor(*bg)); img.save(d+"/in.png")
    ang=0.5
    cmd=["convert",d+"/in.png"]+a.straighten_args(img.width(),img.height(),ang,a.coloured_paper(img))+[d+"/out.png"]
    subprocess.run(cmd,check=True); return QImage(d+"/out.png"),a.coloured_paper(img)
out,col=run((190,245,170)); ok(col,"papier vert reconnu comme coloré")
# aucun pixel blanc sur les 4 bords
def whites(o):
    n=0
    for x in range(0,o.width(),7):
        for y in (0,1,o.height()-1,o.height()-2): n+= QColor(o.pixel(x,y)).blue()>225
    for y in range(0,o.height(),7):
        for x in (0,1,o.width()-1,o.width()-2): n+= QColor(o.pixel(x,y)).blue()>225
    return n
ok(whites(out)==0,f"aucun coin blanc après redressement ({out.width()}x{out.height()})")
ok(out.width()>1550 and out.height()>2200,"la page garde presque toute sa taille")
out2,col2=run((252,252,252)); ok(not col2,"papier blanc : pas considéré coloré (comportement inchangé)")
ok(out2.width()>1654,"papier blanc : grand canevas comme avant")
os._exit(0)
