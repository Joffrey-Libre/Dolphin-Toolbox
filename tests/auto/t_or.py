import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts")); os.environ["HOME"]=tempfile.mkdtemp()
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QImage, QPainter, QColor, QFont, QPolygon
from PyQt6.QtCore import Qt
app=QApplication([]); import pdf_page_picker as m
from pdf_scanclean import detect_page_rotation
exec(open(DATA+"/../t_edges.py").read().split("def run(")[0].split("app=QApplication([]); import pdf_page_picker as m")[1])
d=tempfile.mkdtemp()
for label,kw in [("propre",dict()),("bande gauche+haut",dict(left=60,top=40)),("4 bandes",dict(left=50,top=50,right=50,bottom=50)),("bande grise",dict(left=70,band=(150,150,150)))]:
    f=f"{d}/x.png"; page(**kw).save(f)
    print(label, detect_page_rotation(f, d, "t"))
