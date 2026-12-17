"""Résumer un long PDF numérique : le texte est lu directement dans le PDF, sans afficher chaque page dans la
visionneuse ni ouvrir une petite fenêtre par page (clignotement, focus volé, ralentissement)."""
import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data")
import os, sys, tempfile, subprocess
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m, pdf_ai, pdf_ai_review, pdf_viewer
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
pdf_ai.ai_enabled=lambda: True
class Fake:
    model="fake"; skipped=0
    def generate_json(s, system, user, **k): return {"type":"contrat"}
tmp=tempfile.mkdtemp(); src=os.path.join(tmp,"long.pdf")
from PyQt6.QtGui import QPdfWriter, QPainter, QPageSize, QFont      # PDF NUMÉRIQUE (vrai texte), 12 pages
wr=QPdfWriter(src); wr.setPageSize(QPageSize(QPageSize.PageSizeId.A4)); pt=QPainter(wr); pt.setFont(QFont("DejaVu Sans",11))
for pg in range(12):
    if pg: wr.newPage()
    for ln in range(30): pt.drawText(400,600+ln*300,f"Page {pg+1} ligne {ln+1} : le contrat se renouvelle chaque année sauf résiliation avec préavis.")
pt.end()
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=src; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([src]); QTest.qWait(8000)
n=len(w.grid_order); ok(n>=10,f"{n} pages chargées")
v=m.PageViewer(w,list(w.grid_order)[0]); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(500)
v._ai_client=lambda:(Fake(),"")
loads=[]; real=v.load_entry; v.load_entry=lambda *a,**k:(loads.append(a),real(*a,**k))[1]
busies=[]; RB=pdf_viewer.Busy
class B(RB):
    def show(self,text):
        busies.append(text); return super().show(text)
pdf_viewer.Busy=__import__("pdf_viewer_ia").Busy=B
seen={}
pdf_ai_review.SummaryOptionsDialog.exec=lambda self:0          # on s'arrête avant la fenêtre du résumé
orig=pdf_ai.ai_detect_doc_type
pdf_ai.ai_detect_doc_type=lambda sample,client:(seen.__setitem__("sample",sample),"contrat")[1]
v.ai_summarize(); QTest.qWait(300)
ok(len(loads)<=1,f"aucune page affichée dans la visionneuse pendant la lecture ({len(loads)} chargement(s))")
ok(not any("Détection du texte" in t for t in busies),"aucune petite fenêtre « Détection du texte » par page")
ok(any("Lecture du texte" in t for t in busies),"la fenêtre de progression « Lecture du texte » est bien là")
ok(len(seen.get("sample",""))>200,"le texte des pages a bien été lu")
sys.stdout.flush(); os._exit(0)
