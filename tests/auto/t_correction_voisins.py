"""Correction d'un mot que l'OCR n'a pas détecté (rectangle tracé à la main) : le texte prend la taille et la ligne de
base des mots voisins de la ligne, au lieu de la hauteur du rectangle (souvent plus haut que les chiffres)."""
import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data")
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
from PyQt6.QtCore import QRectF
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
tmp=tempfile.mkdtemp(); src=os.path.join(tmp,"t.pdf")
from PyQt6.QtGui import QPdfWriter, QPainter, QPageSize, QFont
wr=QPdfWriter(src); wr.setPageSize(QPageSize(QPageSize.PageSizeId.A4)); pt=QPainter(wr); pt.setFont(QFont("DejaVu Sans",11))
pt.drawText(600,1500,"Compte Joint LCL        6891,41        6891,41")
pt.end()
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=src; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([src]); QTest.qWait(3000)
v=m.PageViewer(w,list(w.grid_order)[0]); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(500)
v._ensure_fix_boxes(quiet=True)
words=v._fix_boxes; ok(len(words)>=5,f"{len(words)} mots détectés sur la ligne")
hts=sorted(r.height() for r,_t in words); h=hts[len(hts)//2]
last=max(words,key=lambda x:x[0].right())[0]
# un « mot manqué » : rectangle tracé dans le blanc, à droite de la ligne, deux fois plus haut que le texte
box=QRectF(last.right()+40, last.top()-h*0.5, last.width()*1.2, h*2.0)
ref=v._fix_ref_words(box); ok(len(ref)>=2 and all(not r.intersects(box) for r,_t in ref),"mots voisins trouvés sur la même ligne")
made=v._fix_build(box,"58000,00",old="")
txt=[a for a in made if a["type"]=="text"][0]
size_px=txt["size"]*txt["u"]
ok(abs(size_px-h*0.9)/(h*0.9)<0.5,f"taille du texte ≈ celle des voisins ({size_px:.1f} px pour des mots de {h:.1f} px de haut)")
ok(size_px < box.height()*0.8,f"plus petit que la hauteur du rectangle tracé ({size_px:.1f} < {box.height()*0.8:.1f})")
ok(txt["pos"].y()>box.top() and txt["pos"].y()<box.bottom(),"le texte est posé sur la ligne des voisins")
ok(made[0]["type"]=="redact","la zone tracée est toujours effacée")
sys.stdout.flush(); os._exit(0)
