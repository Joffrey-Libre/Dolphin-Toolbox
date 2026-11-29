import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile, re, subprocess
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QDialog, QMenu
from PyQt6.QtCore import QUrl
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m, pdf_ai, pdf_ai_review
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
pdf_ai.ai_enabled=lambda: True
class Fake:
    model="fake"; skipped=0
    def generate_json(s, system, user, **k):
        if "classes un document" in system: return {"type":"contrat"}
        if "synthèse d'un document" in system: return {"essentiel":"Synthèse du contrat de test."}
        pg=[int(x) for x in re.findall(r"\[Page (\d+)\]",user)] or [1]
        return {"essentiel":"Extrait.","points":[{"page":pg[0],"texte":"Point important de la page %d"%pg[0]}],
                "petites_lignes":[{"page":pg[-1],"texte":"Résiliation avec un préavis de deux mois (page %d)"%pg[-1]}]}
tmp=tempfile.mkdtemp(); src=os.path.join(tmp,"mon-contrat.pdf")
import shutil; shutil.copy(DATA+"/test_ia.pdf",src)
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=src; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([src]); QTest.qWait(3000)
eid=list(w.grid_order)[0]
v=m.PageViewer(w,eid); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(500)
ok(v.btn_ai is not None and v.btn_ai.text()=="IA","bouton IA présent")
menu=v.btn_ai.menu(); labels=[a.text() for a in menu.actions()]
ok("Masquer les données personnelles" in labels and "Traduire" in labels and "Résumer le document…" in labels, f"menu : {labels}")
ok(v.btn_proof is None and v.btn_translate is None and v.btn_automask is None,"anciens boutons retirés")
v._ai_client=lambda:(Fake(),"")
pdf_ai_review.SummaryOptionsDialog.exec=lambda self:1
v.ai_summarize(); QTest.qWait(300)
d=getattr(v,"_summary_dlg",None); ok(d is not None,"fenêtre du résumé ouverte")
for _ in range(60):
    QTest.qWait(200)
    if d.result is not None and not d._busy: break
ok(d.result and d.result["essentiel"]=="Extrait." and d.result["points"], f"résultat : {d.result['essentiel'] if d.result else None}")
ok("Terminé" in d.status.text(), d.status.text())
ok("page:1" in d.view.toHtml() or "p. 1" in d.view.toPlainText(), "pages citées affichées")
out=os.path.join(tmp,"r.pdf"); ok(d.write_pdf(out) and os.path.getsize(out)>1000,"export PDF créé")
import unicodedata
t=unicodedata.normalize("NFKC",subprocess.run(["pdftotext",out,"-"],capture_output=True,text=True).stdout)   # certaines polices fusionnent « fi » en une ligature
ok("Extrait." in t and "Petites lignes" in t and "à vérifier" in t, "PDF contient l'essentiel, les petites lignes et la mention")
import shutil as _sh; _sh.copy(out,TMP+"/resume-test.pdf")
p=d.save_beside(); ok(p and os.path.basename(p)=="mon-contrat-resume.pdf" and os.path.isfile(p),f"enregistré à côté : {p}")
p2=d.save_beside(); ok(p2 and os.path.basename(p2)=="mon-contrat-resume-2.pdf","pas d'écrasement")
ok("Résumé automatique" in d.text(),"texte copiable")
# clic sur un numéro de page
called=[]; d.goto=lambda n:called.append(n); d._link(QUrl("page:2")); ok(called==[2],"clic sur page:2 -> goto(2)")
# IA absente
v._ai_client=lambda:(None,"Assistant indisponible."); shown=[]
from PyQt6.QtWidgets import QMessageBox
QMessageBox.information=lambda *a,**k:shown.append(a[2]); v._summary_dlg=None; v.ai_summarize(); ok(shown and v._summary_dlg is None,"IA absente : message, rien d'ouvert")
