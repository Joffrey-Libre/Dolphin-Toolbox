import os as _o, tempfile as _t
# « Nettoyer les bords du scan » ne coupe pas un pied de page (gros trait + numéro de page GRIS CLAIR) à 4 % du bord ;
# l'aperçu de « Nettoyer et rogner » situe le résultat dans la page (info["offset"]).
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QImage, QColor, QPainter, QFont
app=QApplication([]); import pdf_scanclean as sc
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
W,H=1650,2336
def page(foot=True, band=False):
    im=QImage(W,H,QImage.Format.Format_RGB32); im.fill(QColor(214,244,198)); p=QPainter(im)
    f=QFont("DejaVu Sans"); f.setPixelSize(30); p.setFont(f); p.setPen(QColor(25,25,25))
    for i in range(20): p.drawText(120,200+i*80,"Texte du contrat, ligne %d de la page"%i)
    if foot:
        p.fillRect(60,H-103,W-120,8,QColor(80,90,80))                 # gros trait de pied de page
        p.setPen(QColor(150,165,150)); f.setPixelSize(26); p.setFont(f); p.drawText(W-260,H-50,"Page 7")   # numéro gris clair
    if band: p.fillRect(0,H-14,W,14,QColor(60,60,60))                # vraie bande noire du scanner, collée au bord
    p.end(); return im
r=sc.scan_edge_rect(page(),200,2.0)
ok(r is None or r[3]>=H-1-6,"pied de page (trait + numéro gris) : le bas n'est pas coupé (%s)"%(r,))
r=sc.scan_edge_rect(page(foot=False,band=True),200,2.0)
ok(r is not None and r[3]<H-12,"une vraie bande noire au bord est toujours retirée (%s)"%(r,))
inf={}; out=sc.clean_image(page(),{"edges":False,"blank":False,"sharp":False,"fixed":{"top":10,"bottom":20,"left":30,"right":5}},200,tempfile.mkdtemp(),"t",info=inf)
ok(inf.get("offset")==(sc.fixed_margin_rect(W,H,200,10,20,30,5)[0],sc.fixed_margin_rect(W,H,200,10,20,30,5)[1]),"info : position du résultat dans la page %s"%(inf.get("offset"),))
# Même pied de page sur l'APERÇU RÉDUIT de « Nettoyer et rogner » (page A4 à 300 ppp réduite à 700 px) : « Page 2 » ne couvre
# plus que 0,5 % de la largeur d'une ligne et doit pourtant être reconnu comme du contenu (le trait du bas n'est pas coupé).
from PyQt6.QtCore import Qt
W2,H2=2473,3497
big=QImage(W2,H2,QImage.Format.Format_RGB32); big.fill(QColor(255,255,255)); p=QPainter(big)
f=QFont("DejaVu Sans"); f.setPixelSize(44); p.setFont(f); p.setPen(QColor(25,25,25))
for i in range(30): p.drawText(180,300+i*95,"Texte du contrat, ligne %d de la page numéro deux"%i)
p.fillRect(100,H2-250,W2-200,12,QColor(20,20,20))
f.setPixelSize(26); p.setFont(f); p.setPen(QColor(185,185,185)); p.drawText(W2-330,H2-190,"Page 2")
p.fillRect(1000,H2-16,260,5,QColor(30,30,30))                                    # petite trace près du bord, comme sur le scan
p.end()
k=700/H2; sm=big.scaled(round(W2*k),700,Qt.AspectRatioMode.IgnoreAspectRatio,Qt.TransformationMode.SmoothTransformation)
r=sc.scan_edge_rect(sm,300*k,2.0)
ok(r is None or r[3]>=sm.height()-1-int(0.03*sm.height()),"aperçu réduit : le pied de page (trait + « Page 2 » minuscule) n'est pas coupé (%s sur %d)"%(r,sm.height()))
# Même situation avec une page FICTIVE réduite comme l'aperçu (495 x 700 px, 60 ppp) : trait épais du pied de page et « Page 2 »
# très clair près du bord du bas. Avant la 0.13.160, 52 lignes du bas étaient coupées.
img=QImage(495,700,QImage.Format.Format_RGB32); img.fill(QColor(255,255,255)); p=QPainter(img)
f=QFont("DejaVu Sans"); f.setPixelSize(8); p.setFont(f); p.setPen(QColor(60,60,60))
for i in range(62): p.drawText(28,26+i*10,("Texte du contrat exemple, ligne %d de la page. Annexe fictive, sans valeur."%i)[:(64 if i%7 else 50)])
p.fillRect(27,653,441,4,QColor(20,20,20))                                    # trait épais du pied de page
f.setPixelSize(9); p.setFont(f); p.setPen(QColor(140,140,140)); p.drawText(442,667,"Page 2")   # numéro très clair
p.end()
r=sc.scan_edge_rect(img,60.0,2.0)
ok(r is None or r[3]>=img.height()-1-14,"page fictive (aperçu réduit) : le pied de page n'est pas coupé (%s sur %d)"%(r,img.height()))
