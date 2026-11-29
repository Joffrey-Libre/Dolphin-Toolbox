"""Nettoyage des bords après un scan : en arrière-plan (la fenêtre ne se fige pas), puis orientation/redressement."""
import os as _o, tempfile, time
import os, sys
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QImage, QPainter, QColor, QFont
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
d=tempfile.mkdtemp(); W,H=2480,3508; paths=[]
for n in range(6):
    img=QImage(W,H,QImage.Format.Format_RGB32); img.fill(QColor(190,245,170))
    p=QPainter(img); p.setFont(QFont("DejaVu Sans",16))
    for i in range(60): p.drawText(300,300+i*50,"Conformément à l'article L.124-13 du code de l'éducation")
    p.fillRect(0,H-40,W,40,QColor(20,20,20))          # bande noire du bas à retirer
    p.end(); f=f"{d}/p{n}.png"; img.save(f); paths.append(f)
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=d+"/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
ids=[]
for f in paths:
    eid=w.next_entry_id; w.next_entry_id+=1
    w.page_entries[eid]={"thumb_path":f,"source_path":f,"source_page":None,"is_image":True,"rotation":0,"dpi":300}
    w.add_card_to_grid(eid,f); ids.append(eid)
called=[]
t=time.time(); w.auto_clean_edges(ids,then=lambda:called.append(time.time()))
blocked=time.time()-t
ok(blocked<0.5,f"l'appel rend la main tout de suite ({blocked:.2f} s pour 6 pages en 300 ppp)")
# la fenêtre reste réactive pendant le calcul
ticks=0; t0=time.time()
while not called and time.time()-t0<60:
    app.processEvents(); QTest.qWait(20); ticks+=1
ok(bool(called),f"traitement terminé en {time.time()-t0:.1f} s, suite (orientation/redressement) lancée ensuite")
ok(ticks>10,f"la fenêtre est restée réactive pendant le calcul ({ticks} tours d'événements)")
ok(all(e in w.modified_entries for e in ids),"toutes les pages nettoyées et marquées modifiées")
sizes=[QImage(w.page_entries[e]["source_path"]).height() for e in ids]
ok(all(h<H-20 for h in sizes),f"bande noire du bas retirée ({sizes[0]} px au lieu de {H})")
# sans la case : la suite est lancée directement
w.auto_edges_checkbox.setChecked(False); c2=[]
w.auto_clean_edges(ids,then=lambda:c2.append(1)); ok(c2==[1],"case décochée : suite lancée tout de suite")
os._exit(0)
