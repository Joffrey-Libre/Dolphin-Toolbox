import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile, json, threading
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["DOLPHIN_AI"]="1"; os.environ["DOLPHIN_AI_MODEL"]="gemma4:12b"
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts")); HOME=tempfile.mkdtemp(); os.environ["HOME"]=HOME
from PyQt6.QtWidgets import QApplication, QMessageBox, QDialog
from PyQt6.QtTest import QTest
from http.server import BaseHTTPRequestHandler, HTTPServer
app=QApplication([]); import pdf_page_picker as m, pdf_ai
msgs=[]
QMessageBox.information=staticmethod(lambda p,t,txt,*a,**k:msgs.append(txt[:150]))
class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def _s(self,o): b=json.dumps(o).encode(); self.send_response(200); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self): self._s({"version":"0.99"} if self.path=="/api/version" else {"models":[{"name":"gemma4:12b"}]})
    def do_POST(self): self.rfile.read(int(self.headers["Content-Length"])); self._s({"message":{"content":json.dumps({"items":[{"text":"Jean Dupont","kind":"nom"}]})}})
srv=HTTPServer(("127.0.0.1",11998),H); threading.Thread(target=srv.serve_forever,daemon=True).start()
pdf_ai.OLLAMA_URL="http://127.0.0.1:11998"
orig=pdf_ai.OllamaClient.__init__
pdf_ai.OllamaClient.__init__=lambda self,url="http://127.0.0.1:11998",model=pdf_ai.MODEL_DEFAULT: orig(self,url,model)
# PDF de test avec texte
from PyQt6.QtGui import QPdfWriter
import subprocess
open("/tmp/mask.html","w").write("<html><body style='font-size:20px'><p>Monsieur Jean Dupont</p><p>IBAN FR76 3000 6000 0112 3456 7890 189</p><p>Tel 06 12 34 56 78 mail jean@free.fr</p></body></html>")
subprocess.run(["soffice","--headless","--convert-to","pdf","--outdir","/tmp","/tmp/mask.html"],capture_output=True,timeout=120) if False else None
import shutil
pdf=DATA+"/mask.pdf"
w=m.PdfPagePickerWindow(None,[]); w.pdf_path="/tmp/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.show(); app.processEvents()
w.import_paths([pdf]); app.processEvents(); QTest.qWait(500)
eids=list(w.grid_order); print("pages",len(eids))
v=m.PageViewer(w,eids[0]); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(400)
# remplace le dialogue : accepte tout
seen={}
def fake_exec(self):
    seen["n"]=len(self.items); seen["kinds"]=sorted({i["kind"] for i in self.items})
    for i in range(min(self.listw.count(),3)): self.listw.setCurrentRow(i)
    seen["preview"]=len(v._mask_preview)
    return QDialog.DialogCode.Accepted
m.AutoMaskDialog.exec=fake_exec

v.auto_mask(True); app.processEvents()
print("toutes pages ->",seen,"| page affichée:",v.win.grid_order.index(v.entry_id)+1)
v.commit()
from PyQt6.QtGui import QImage
for k,eid in enumerate(w.grid_order):
    e=w.page_entries[eid]; img=QImage(e["thumb_path"]); print("page",k+1,"image:",e["is_image"],img.width(),"x",img.height(),"modifiée:",eid in w.modified_entries)
    # proportion de pixels noirs
    blk=sum(1 for y in range(0,img.height(),4) for x in range(0,img.width(),4) if img.pixelColor(x,y).lightness()<30)
    print("   pixels noirs (échantillon):",blk)
# sans IA
os.environ.pop("DOLPHIN_AI"); msgs.clear()
v.load_entry(w.grid_order[0],keep_zoom=True); v.annots=[]
seen.clear(); v.auto_mask(False); print("sans IA ->",seen, msgs)
v.close(); w.close()
