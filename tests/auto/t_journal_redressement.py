"""Journal du redressement : une page penchée y laisse sa mesure ; une page droite y laisse la raison."""
import os as _o, tempfile, time
import os, sys
home=tempfile.mkdtemp()
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=home
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QImage, QPainter, QColor, QFont
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
d=tempfile.mkdtemp(); W,H=1654,2339
def page(angle):
    img=QImage(W,H,QImage.Format.Format_RGB32); img.fill(QColor(190,245,170))
    p=QPainter(img); p.setFont(QFont("DejaVu Sans",14)); p.setPen(QColor(20,20,20))
    for i in range(45): p.drawText(200,200+i*42,"Conformément à l'article L.124-13 du code de l'éducation, le stagiaire")
    p.end()
    out=QImage(W,H,QImage.Format.Format_RGB32); out.fill(QColor(247,247,247))
    q=QPainter(out); q.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform); q.translate(W/2,H/2); q.rotate(angle); q.translate(-W/2,-H/2); q.drawImage(0,0,img); q.end()
    return out
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=d+"/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.show(); app.processEvents()
ids=[]
for name,ang in (("penchee",0.8),("droite",0.0)):
    f=f"{d}/{name}.png"; page(ang).save(f)
    eid=w.next_entry_id; w.next_entry_id+=1
    w.page_entries[eid]={"thumb_path":f,"source_path":f,"source_page":None,"is_image":True,"rotation":0,"dpi":200}
    w.add_card_to_grid(eid,f); ids.append(eid)
w.start_auto_straighten(ids,feeder=True); t=time.time()
while time.time()-t<40 and w.page_entries[ids[0]]["source_path"].endswith("penchee.png"): QTest.qWait(200)
QTest.qWait(1500)
log=open(__import__("pdf_lot").STRAIGHT_LOG,encoding="utf-8").read(); print(log)
ok("demande de redressement" in log,"la demande est journalisée")
ok(f"page {ids[0]} : image" in log and "redressement de" in log and "angle restant mesuré" in log,"page penchée : angle mesuré, décision et angle restant")
ok(f"page {ids[1]}" in log and "PAS DE REDRESSEMENT" in log,"page droite : raison de l'absence de redressement")
ok(f"page {ids[0]} : redressement de" in log and "appliqué" in log,"application journalisée")
ok(d not in log,"aucun chemin ni nom de fichier dans le journal")
os._exit(0)
