import os as _o, tempfile as _t
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts")); os.environ["HOME"]=tempfile.mkdtemp()
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QImage, QPainter, QColor, QFont
app=QApplication([]); import pdf_scanclean as sc
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
W,H=1654,2339
def page(left=60,top=40,right=0,bottom=0,band=(0,0,0),paper=(250,250,248)):
    img=QImage(W,H,QImage.Format.Format_RGB32); img.fill(QColor(*band))
    p=QPainter(img); p.fillRect(left,top,W-left-right,H-top-bottom,QColor(*paper))
    p.setPen(QColor(20,20,20)); p.setFont(QFont("DejaVu Sans",14)); y=top+120
    while y<H-bottom-120:
        p.drawText(left+120,y,"Madame, Monsieur, je vous écris pour candidater à ce poste"); y+=60
    p.end(); return img
img=page()
info={}; out=sc.clean_image(img,{"erase":True},200,tempfile.mkdtemp(),"t",info=info)
ok((out.width(),out.height())==(W,H),"effacer : la taille de la page ne change pas")
ok(info.get("erased") is True and info.get("offset")==(0,0),"effacer : bandes détectées, aucun décalage")
c=QColor(out.pixel(20,500)); ok(min(c.red(),c.green(),c.blue())>235,"bande gauche repeinte en couleur du papier : %s"%c.name())
c=QColor(out.pixel(500,10)); ok(min(c.red(),c.green(),c.blue())>235,"bande haute repeinte")
same=all(out.pixel(x,y)==img.pixel(x,y) for x in range(200,1500,7) for y in range(200,2200,11))
ok(same,"le contenu de la feuille n'est pas touché")
info={}; out2=sc.clean_image(page(left=0,top=0),{"erase":True},200,tempfile.mkdtemp(),"t",info=info)
ok((out2.width(),out2.height())==(W,H),"page sans bande : taille inchangée")
out3=sc.clean_image(img,{"erase":True,"edges":True,"bite":2.0},200,tempfile.mkdtemp(),"t")
ok(out3.width()<W and out3.height()<H,"rogner coché : la page est bien rognée (l'effacement devient inutile)")
sc_none=sc.clean_image(img,{},200,tempfile.mkdtemp(),"t"); ok(sc_none.pixel(20,500)==img.pixel(20,500),"aucune option : page intacte")
# coins en triangle (scan de travers) : repeints aussi
from PyQt6.QtGui import QPolygon
from PyQt6.QtCore import QPoint, Qt
g=page(left=0,top=0); pp=QPainter(g); pp.setBrush(QColor(0,0,0)); pp.setPen(Qt.PenStyle.NoPen)
pp.drawPolygon(QPolygon([QPoint(W-120,0),QPoint(W,0),QPoint(W,300)])); pp.drawPolygon(QPolygon([QPoint(0,H-300),QPoint(0,H),QPoint(120,H)])); pp.end()
res=sc.clean_image(g,{"erase":True},200,tempfile.mkdtemp(),"t")
ok(QColor(res.pixel(W-20,40)).lightness()>200 and QColor(res.pixel(20,H-40)).lightness()>200,"coins triangulaires d'un scan de travers repeints")
ok(all(res.pixel(x,y)==g.pixel(x,y) for x in range(200,1500,13) for y in range(200,2200,17)),"le texte reste intact (non relié au bord)")
dark=page(paper=(60,60,60)); ok(sc.clean_image(dark,{"erase":True},200,tempfile.mkdtemp(),"t").pixel(800,1000)==dark.pixel(800,1000),"page sombre : rien touché")
# interface en anglais : les nouvelles cases et leurs aides sont traduites (processus séparé, comme t_traduction_en)
import subprocess, json
SCR=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts")
code = r'''
import sys, os, json, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["DOLPHIN_LANG"]="en"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0, %r)
import i18n; i18n.installer()
from PyQt6.QtWidgets import QApplication, QLabel, QCheckBox
from PyQt6.QtGui import QImage, QColor
app=QApplication([]); import pdf_dialogs as D
img=QImage(900,1200,QImage.Format.Format_RGB32); img.fill(QColor(250,250,248))
dlg=D.CleanTrimDialog(None,img,150,1,tempfile.mkdtemp(),single=True); dlg.show(); app.processEvents()
print(json.dumps([w.text() for w in dlg.findChildren(QLabel)]+[c.text() for c in dlg.findChildren(QCheckBox)], ensure_ascii=False))
''' % SCR
r=subprocess.run([sys.executable,"-c",code],capture_output=True,text=True,timeout=120)
txts=json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else []
ok("Erase the scan bands" in txts and "Crop the scan edges" in txts,"anglais : cases « Erase the scan bands » et « Crop the scan edges » traduites")
ok(any(t.startswith("Repaints the black or grey bands") for t in txts) and any(t.startswith("Removes the black or grey bands") and "page becomes smaller" in t for t in txts),"anglais : aides des deux cases traduites")
ok(any("Page size unchanged" in t or "No band detected" in t for t in txts),"anglais : message sous l'aperçu traduit")
# identité KDE de l'éditeur (barre des tâches)
src=open(_o.path.join(SCR,"pdf_page_picker.py"),encoding="utf-8").read()
ok('app.setDesktopFileName("editeur-pdf-avance")' in src,"éditeur : identité KDE propre (plus de regroupement sous « python3 »)")
