import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
# Gommer sur un fond qui change de teinte (bandes verticales, ombre d'un pli) : la zone effacée doit reprendre la teinte de
# ses voisines, colonne par colonne, et pas un aplat unique qui se voit. Images entièrement fictives.
import os, sys
os.environ["QT_QPA_PLATFORM"]="offscreen"
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QImage, QPainter, QColor, QFont
from PyQt6.QtCore import QRectF, QRect
app=QApplication([])
import pdf_fixtext as f
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
BANDS=[(0,100,238),(100,200,222),(200,300,246),(300,400,230)]       # gris de fond par bande verticale
def make(text=False):
    img=QImage(400,120,QImage.Format.Format_RGB32)
    p=QPainter(img)
    for x0,x1,g in BANDS: p.fillRect(x0,0,x1-x0,120,QColor(g,g,g))
    if text:
        p.setPen(QColor("black")); p.setFont(QFont("DejaVu Sans",11)); p.drawText(20,18,"LIGNE DU HAUT"); p.drawText(20,112,"LIGNE DU BAS")
    p.end(); return img
def gray(img,x,y): return QColor(img.pixel(x,y)).lightness()
def erase(img,rect):
    out=QImage(img); p=QPainter(out); f.paint_erase(p,img,rect); p.end(); return out

img=make(); rect=QRect(10,50,380,14)
out=erase(img,rect)
worst=max(abs(gray(out,x,57)-gray(img,x,30)) for x in range(10,390,5))
ok(worst<=3,f"fond à bandes : chaque colonne gommée garde la teinte de sa bande (écart max {worst})")
flat=f.erase_fill_color(img,QRectF(rect)).lightness()
ok(max(abs(flat-gray(img,x,30)) for x in range(10,390,5))>8,"(l'aplat unique, lui, s'écartait nettement des bandes)")
ok(all(gray(out,x,y)==gray(img,x,y) for x,y in ((5,57),(395,57),(50,40),(50,80))),"rien n'est modifié hors de la zone")

# dégradé vertical (ombre d'un pli) : le milieu doit être entre le haut et le bas
img=QImage(300,100,QImage.Format.Format_RGB32); p=QPainter(img)
for y in range(100): g=250-y//2; p.fillRect(0,y,300,1,QColor(g,g,g))
p.end(); out=erase(img,QRect(20,30,260,40))
ok(abs(gray(out,150,50)-gray(img,150,50))<=3,"dégradé vertical prolongé au milieu de la zone")

# lettre voisine : le texte juste au bord de la zone ne teinte pas la pièce
img=make(True); out=erase(img,QRect(10,24,380,82))
dark=[x for x in range(10,390,3) if gray(out,x,60)<150]
ok(not dark,"encre voisine (lignes du haut et du bas) jamais reprise dans la pièce")

# fond uniforme : aplat identique à l'ancienne méthode
w=QImage(200,100,QImage.Format.Format_RGB32); w.fill(QColor(240,240,240))
ok(f.erase_patch(w,QRectF(20,20,100,30)) is None,"fond uniforme : aplat (comportement inchangé)")
# case blanche cernée de couleur : on garde la couleur de la case
g=QImage(400,200,QImage.Format.Format_RGB32); g.fill(QColor(150,205,160)); p=QPainter(g); p.fillRect(100,60,200,50,QColor("white")); p.end()
ok(f.erase_patch(g,QRectF(104,64,196,44)) is None,"case blanche sur fond vert : aplat blanc comme avant")
ok(f.erase_patch(img,QRectF(0,0,400,120)) is None,"zone énorme (toute la page) : aplat")
sys.stdout.flush(); os._exit(0)
