import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import subprocess, glob, os, sys, json, threading, tempfile, re
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["DOLPHIN_AI"]="1"; os.environ["DOLPHIN_AI_MODEL"]="gemma4:12b"
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts")); os.environ["HOME"]=tempfile.mkdtemp()
from PyQt6.QtWidgets import QApplication, QMessageBox, QDialog, QFileDialog
from PyQt6.QtTest import QTest
from http.server import BaseHTTPRequestHandler, HTTPServer
app=QApplication([]); import pdf_page_picker as m, pdf_ai, pdf_ai_review as rv
LANG={"code":"de"}
calls=[]
class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def _s(self,o): b=json.dumps(o).encode(); self.send_response(200); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self): self._s({"version":"0.99"} if self.path=="/api/version" else {"models":[{"name":"gemma4:12b"}]})
    def do_POST(self):
        d=json.loads(self.rfile.read(int(self.headers["Content-Length"]))); sysm=d["messages"][0]["content"]; user=d["messages"][1]["content"]
        calls.append(sysm[:30])
        if "relis" in sysm:        # relecture OCR
            words=[w for w in re.findall(r"[A-Za-zÀ-ÿ]{6,}",user)]
            cs=[]
            if words: cs.append({"avant":words[0],"apres":words[0][:-1]+"é"})                 # valable
            nums=re.findall(r"\S*\d\S*",user)
            if nums: cs.append({"avant":nums[0],"apres":nums[0].replace("2","3",1) if "2" in nums[0] else nums[0]+"x"})  # chiffre : à vérifier
            cs.append({"avant":"phrase inventée absente","apres":"autre"})                    # introuvable : rejetée
            if len(words)>3: cs.append({"avant":words[3],"apres":"complètement différent"})   # reformulation : rejetée
            self._s({"message":{"content":json.dumps({"corrections":cs})}})
        elif "langue principale" in sysm:
            self._s({"message":{"content":json.dumps({"code":LANG["code"]})}})
        else:                       # traduction
            paras=json.loads(user)["paragraphes"]
            self._s({"message":{"content":json.dumps({"paragraphes":["[TRAD] "+p for p in paras]})}})
srv=HTTPServer(("127.0.0.1",11997),H); threading.Thread(target=srv.serve_forever,daemon=True).start()
pdf_ai.OLLAMA_URL="http://127.0.0.1:11997"
orig=pdf_ai.OllamaClient.__init__
pdf_ai.OllamaClient.__init__=lambda self,url="http://127.0.0.1:11997",model=pdf_ai.MODEL_DEFAULT: orig(self,url,model)
msgs=[]
QMessageBox.information=staticmethod(lambda p,t,txt,*a,**k:msgs.append(("info",txt[:120])))
QMessageBox.warning=staticmethod(lambda p,t,txt,*a,**k:msgs.append(("warn",txt[:120])))
# ---- logique seule
txt="Madame, je souhaitais effectuer mon stage du 8 au 27 juin 2026.\nCordialement"
c=pdf_ai.ai_ocr_corrections(txt,pdf_ai.OllamaClient())
print("corrections retenues:",[(x['orig'],x['new'],x['check']) for x in c])
print("langue:",pdf_ai.ai_detect_language("Das ist ein deutscher Text über das Praktikum in einer Krippe.",pdf_ai.OllamaClient()))
print("paragraphes:",pdf_ai.split_paragraphs("Ligne un\nsuite\n\nDeux"), pdf_ai.translation_chunks(["a"*1000,"b"*600,"c"*50]))
# ---- fenêtre
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=tempfile.mkdtemp()+"/lettre.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
_d=tempfile.mkdtemp(); subprocess.run(["pdftoppm","-r","150","-f","1","-l","1","-png",DATA+"/test_ia.pdf",_d+"/p"],check=True)
w.import_paths(glob.glob(_d+"/p*.png")); QTest.qWait(3000)
eid=list(w.grid_order)[0]
v=m.PageViewer(w,eid); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(500)
print("boutons:", v.btn_ai is not None, v.btn_ai.isEnabled())
out_dir=os.path.dirname(w.pdf_path); saved={}
def fake_save(parent,title,start,flt): 
    p=saved["next"]; return p,flt
QFileDialog.getSaveFileName=staticmethod(fake_save)
seen={}
def fake_review(self):
    seen["n"]=len(self.changes); seen["segs"]=[(s["orig"],s["new"],s["state"],s["check"]) for s in self.segs if s["kind"]=="change"]
    seen["before"]=self.result_text()[:200]
    self.btn_scan.setChecked(True); self.select(0); seen["scan_pm"]=self.scan_label.pixmap() is not None and not self.scan_label.pixmap().isNull()
    self.go(1); self.go(-1)
    self.grab().save("/tmp/review_dlg.png")
    if self.changes:
        self.set_state(self.changes[0],"hand","MAINA")
        seen["hand"]=self.result_text()[:120]
        self.set_state(self.changes[0],"ai"); self.accept_all()
    seen["after"]=self.result_text()[:200]; seen["stats"]=self.stats()
    return QDialog.DialogCode.Accepted
rv.ReviewDialog.exec=fake_review
saved["next"]=out_dir+"/relu.txt"
v.ai_proofread(False); app.processEvents()
print("relecture:",seen.get("n"),seen.get("stats"),"| scan:",seen.get("scan_pm"))
for x in seen.get("segs",[]): print("   ",x)
print("   hand:",repr(seen.get("hand")))
print("   avant:",repr(seen.get("before","")[:100])); print("   après:",repr(seen.get("after","")[:100]))
print("fichier txt:",os.path.exists(saved["next"]) and len(open(saved["next"],encoding="utf-8").read()),"| msgs",msgs)
import shutil
if shutil.which("soffice"):
    for ext in ("odt","pdf"):
        saved["next"]=f"{out_dir}/relu.{ext}"; v.ai_proofread(False)
        print(ext,"créé:",os.path.exists(saved["next"]), os.path.getsize(saved["next"]) if os.path.exists(saved["next"]) else 0)
# ---- traduction
trd={}
def fake_tr(self):
    trd["src"]=self.source; trd["combo"]=self.combo.currentData(); trd["n"]=len(self.paragraphs)
    self.grab().save("/tmp/trans_dlg0.png")
    self.start(); trd["res"]=self.edR.toPlainText()[:160]; trd["status"]=self.status.text(); trd["save_en"]=self.btn_save.isEnabled()
    saved["next"]=out_dir+"/trad.odt" if shutil.which("soffice") else out_dir+"/trad.txt"; self.save(); trd["saved"]=os.path.exists(saved["next"])
    self.grab().save("/tmp/trans_dlg1.png")
    return QDialog.DialogCode.Rejected
m_exec=m.QMessageBox.exec
rv.TranslateDialog.exec=fake_tr
LANG["code"]="fr"; v.ai_translate(False); print("trad (document français):",trd)
trd.clear(); LANG["code"]="de"
class B:  # boîte de question : on clique « Traduire en français »
    pass
orig_exec=QMessageBox.exec
def box_exec(self):
    for b in self.buttons():
        if "Traduire en français" in b.text(): self._yes=b
    return 0
QMessageBox.exec=box_exec; QMessageBox.clickedButton=lambda self: self._yes
v.ai_translate(False); print("trad (document allemand, auto):",{k:trd.get(k) for k in ('src','combo','n')})
v.close(); w.close()
