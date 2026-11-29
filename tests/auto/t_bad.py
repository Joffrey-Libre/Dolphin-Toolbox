import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, json, threading, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["DOLPHIN_AI"]="1"
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts")); os.environ["HOME"]=tempfile.mkdtemp()
from PyQt6.QtWidgets import QApplication, QMessageBox, QDialog
from PyQt6.QtTest import QTest
from http.server import BaseHTTPRequestHandler, HTTPServer
app=QApplication([]); import pdf_page_picker as m, pdf_ai, pdf_ai_review as rv
MODE={"m":"fence"}; n=[0]
class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def _s(self,o): b=json.dumps(o).encode(); self.send_response(200); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self): self._s({"version":"0.99"} if self.path=="/api/version" else {"models":[{"name":"gemma4:12b"}]})
    def do_POST(self):
        d=json.loads(self.rfile.read(int(self.headers["Content-Length"]))); user=d["messages"][1]["content"]; n[0]+=1
        good='{"corrections":[{"avant":"fevrier","apres":"février"}]}'
        c={"fence":"```json\n"+good+"\n```","trunc":'{"corrections":[{"avant":"fevrier","apres":"février"},{"avant":"Cess','garbage':"Je ne peux pas.",
           "halves":("blabla" if len(user)>400 else good)}[MODE["m"]]
        self._s({"message":{"content":c}})
srv=HTTPServer(("127.0.0.1",11996),H); threading.Thread(target=srv.serve_forever,daemon=True).start()
orig=pdf_ai.OllamaClient.__init__
pdf_ai.OllamaClient.__init__=lambda self,url="http://127.0.0.1:11996",model="gemma4:12b": orig(self,url,model)
msgs=[]
QMessageBox.warning=staticmethod(lambda p,t,txt,*a,**k:msgs.append(("warn",txt[:90])))
QMessageBox.information=staticmethod(lambda p,t,txt,*a,**k:msgs.append(("info",txt[:90])))
seen={}
rv.ReviewDialog.exec=lambda self: (seen.update(n=len(self.changes)), 0)[1]
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=DATA+"/test_ia.pdf"
w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
try: w.load_pdf(w.pdf_path)
except Exception as e: print("load?",e); w.import_paths([w.pdf_path])
QTest.qWait(3000)
v=m.PageViewer(w,list(w.grid_order)[0]); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(500)
for mode in ["fence","trunc","garbage","halves"]:
    MODE["m"]=mode; msgs.clear(); seen.clear()
    v.ai_proofread(); print(mode,"->",seen or msgs)
