"""Opacité réglable sur toutes les annotations (sauf le masquage, qui reste opaque)."""
import os as _o, sys, tempfile
DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data")
os=_o; os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QImage, QPainter, QColor
from PyQt6.QtCore import QPointF
app=QApplication([]); import pdf_annot as A
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)

def darkest(a):
    img=QImage(300,200,QImage.Format.Format_RGB32); img.fill(QColor("white"))
    p=QPainter(img); A.paint_annots(p,[a]); p.end()
    m=255
    for y in range(img.height()):
        for x in range(img.width()):
            m=min(m,QColor(img.pixel(x,y)).red())
    return m
base={"color":"#000000","size":20,"u":1.0}
mk={
 "pen":   dict(type="pen",pts=[QPointF(20,100),QPointF(250,100)]),
 "line":  dict(type="line",pts=[QPointF(20,100),QPointF(250,100)]),
 "arrow": dict(type="arrow",pts=[QPointF(20,100),QPointF(250,100)]),
 "rect":  dict(type="rect",pts=[QPointF(20,30),QPointF(250,150)]),
 "ellipse":dict(type="ellipse",pts=[QPointF(20,30),QPointF(250,150)]),
 "highlight":dict(type="highlight",pts=[QPointF(20,100),QPointF(250,100)]),
 "text":  dict(type="text",pos=QPointF(20,40),text="HHHH"),
 "stamp": dict(type="stamp",pos=QPointF(40,60),text="PAYÉ"),
 "mark":  dict(type="mark",pos=QPointF(60,40),shape="cross"),
}
base_text={"size":40}
for k,d in mk.items():
    a=dict(base,**d)
    if k in ("text","stamp"): a["size"]=40
    if k=="mark": a["size"]=60
    full=darkest(a); a2=dict(a,alpha=40); half=darkest(a2)
    ok(k in A.ALPHA_TYPES and half>full+60, f"{k} : plein={full}, à 40 % = {half}")
# signature (image)
img=QImage(80,40,QImage.Format.Format_ARGB32); img.fill(QColor(0,0,0,255))
sg=dict(base,type="sign",pos=QPointF(40,60),img=img,size=28)
full=darkest(sg); half=darkest(dict(sg,alpha=40))
ok(half>full+60, f"sign : plein={full}, à 40 % = {half}")
# texte gras (embolden) : opacité uniforme, pas de recouvrement plus foncé
t=dict(base,type="text",pos=QPointF(20,40),text="HHHH",size=40,embolden=3.0,alpha=50)
ok(darkest(t)>100, f"texte épaissi à 50 % reste clair ({darkest(t)})")
# masquage : toujours opaque
r=dict(base,type="redact",pts=[QPointF(20,30),QPointF(250,150)],alpha=10)
ok("redact" not in A.ALPHA_TYPES and darkest(r)==0, "masquage toujours opaque, même avec un alpha réglé")
sys.stdout.flush(); os._exit(0)
