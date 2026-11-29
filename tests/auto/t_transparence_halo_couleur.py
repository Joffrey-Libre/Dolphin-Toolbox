import os as _o, tempfile as _t
# Transparence du papier sur un papier COLORÉ (vert) : pas de halo clair en dégradé autour du texte (liseré clair du scanner)
import os, sys, subprocess, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage, QColor, QPainter, QPixmap, QFont, QPen
app=QApplication([]); import pdf_annot
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
W,H=2470,3498
im=QImage(W,H,QImage.Format.Format_RGB32); im.fill(QColor(200,246,190)); p=QPainter(im); p.setRenderHint(QPainter.RenderHint.Antialiasing)
f=QFont("DejaVu Sans"); f.setPixelSize(36); p.setFont(f)
p.setPen(QColor(215,238,205))
for i in range(40): p.drawText(220,200+i*80,"texte du verso qui transparait un peu sur la page recto du contrat")
p.setPen(QPen(QColor(40,50,40),3,Qt.PenStyle.DotLine)); p.drawRect(150,600,2170,900)
p.setPen(QColor(20,25,20))
for i in range(9): p.drawText(200,680+i*95,"Nom de l'entreprise (ou de l'organisme d'accueil) : Domaines d'activités")
p.end()
d=tempfile.mkdtemp(); im.save(d+"/g.png")
# scan réaliste : léger flou, renforcement du scanner (liseré clair), bruit, JPEG 4:2:0
subprocess.run(["convert",d+"/g.png","-blur","0x1.1","-unsharp","0x3+4+0","-attenuate","0.15","+noise","Gaussian","-quality","82","-sampling-factor","4:2:0",d+"/g.jpg"],check=True)
src=QPixmap(d+"/g.jpg")
out=pdf_annot.render_pipeline(src,{"filter":"none","brightness":0,"contrast":0,"angle":0.0,"ghost":37,"denoise":0},d,"t").toImage()
def moy(x0,y0,x1,y1):
    r=g=b=n=0
    for y in range(y0,y1,4):
        for x in range(x0,x1,4):
            c=QColor(out.pixel(x,y)); r+=c.red(); g+=c.green(); b+=c.blue(); n+=1
    return r/n,g/n,b/n
loin=moy(200,2300,2200,2400)
bandes=[moy(200,y,2200,y+8) for y in range(630,1470,8)]   # lignes de texte (hors bord du cadre pointillé)
pire=max(bandes,key=lambda c:c[0]+c[2])
ecart=max(pire[0]-loin[0],pire[2]-loin[2])
ok(abs(loin[0]-200)<15 and loin[1]>235,"le papier vert reste vert loin du texte (%d,%d,%d)"%loin)
ok(ecart<20,"autour du texte, le fond ne vire pas au blanc (écart maximal %.0f niveaux sur rouge/bleu)"%ecart)
