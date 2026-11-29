"""Détection des versos vraiment blancs : un numéro de page, un tampon ou du texte comptent comme « remplie »."""
import os as _o, random
import os, sys
os.environ["QT_QPA_PLATFORM"]="offscreen"
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtGui import QGuiApplication, QImage, QPainter, QColor, QFont
app=QGuiApplication([]); import pdf_scanclean as sc
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
W,H=2480,3508
def page(bg=(252,252,250),noise=True,number=None,text=False,stamp=False,show=False,shadow=False):
    img=QImage(W,H,QImage.Format.Format_RGB32); img.fill(QColor(*bg))
    p=QPainter(img)
    random.seed(4)
    if noise:
        for _ in range(25):                                  # poussière du papier
            p.fillRect(random.randint(100,W-100),random.randint(100,H-100),2,2,QColor(150,150,150))
    if shadow: p.fillRect(0,0,30,H,QColor(120,120,120))      # ombre du bord
    if show:                                                  # transparence du recto : texte très pâle
        p.setPen(QColor(bg[0]-18,bg[1]-18,bg[2]-18)); p.setFont(QFont("DejaVu Sans",16))
        for i in range(40): p.drawText(300,300+i*60,"Texte du recto qui transparait un peu")
    if number: p.setPen(QColor(30,30,30)); p.setFont(QFont("DejaVu Sans",18)); p.drawText(W//2-20,H-260,str(number))
    if text:
        p.setPen(QColor(30,30,30)); p.setFont(QFont("DejaVu Sans",16))
        for i in range(30): p.drawText(300,300+i*60,"Conformément à l'article L.124-13 du code")
    if stamp: p.setPen(QColor(200,30,30)); p.setFont(QFont("DejaVu Sans",30)); p.drawText(1500,500,"REÇU")
    p.end(); return img
ok(sc.page_is_blank(page()),"papier blanc avec poussière : vide")
ok(sc.page_is_blank(page(bg=(190,245,170))),"papier vert uni : vide")
ok(sc.page_is_blank(page(shadow=True)),"ombre le long du bord : vide")
ok(sc.page_is_blank(page(show=True)),"texte du recto qui transparaît très pâle : vide")
ok(not sc.page_is_blank(page(number=12)),"verso avec seulement un numéro de page : rempli (gardé)")
def small_number(txt,px):
    img=page(); p=QPainter(img); p.setPen(QColor(40,40,40)); f=QFont("DejaVu Sans"); f.setPixelSize(px); p.setFont(f); p.drawText(W//2,H-200,txt); p.end(); return img
ok(not sc.page_is_blank(small_number("12",30)),"petit numéro de page « 12 » (30 px de haut à 300 ppp) : rempli")
ok(not sc.page_is_blank(small_number("3",30)),"un seul chiffre « 3 » (30 px) : rempli")
ok(not sc.page_is_blank(small_number("Page 7",28)),"« Page 7 » (28 px) : rempli")
ok(not sc.page_is_blank(page(stamp=True)),"verso avec un tampon : rempli")
ok(not sc.page_is_blank(page(text=True)),"verso avec du texte : rempli")
ok(not sc.page_is_blank(QImage()),"image vide : jamais « vide »")
os._exit(0)
