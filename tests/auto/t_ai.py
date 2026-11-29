import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import sys, json, threading
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
import pdf_ai as ai
from http.server import BaseHTTPRequestHandler, HTTPServer
txt=("Monsieur Jean Dupont, 12 rue des Lilas 75011 Paris.\nIBAN FR76 3000 6000 0112 3456 7890 189 BIC AGRIFRPP\n"
"Tel 06 12 34 56 78 ou +33 1 23 45 67 89, mail jean.dupont@free.fr\nPlaque AB-123-CD, sécu 1 85 05 78 006 084 91\n"
"Carte 4970 1012 3456 7899 ; montant 12345 euros ; ref 1234 5678 9012 3456\n")
for s,e,k in ai.find_patterns(txt): print(k, repr(txt[s:e]))
print("iban faux:", ai.iban_ok("FR76 3000 6000 0112 3456 7890 180"))
# faux Ollama
class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def _send(self,o): b=json.dumps(o).encode(); self.send_response(200); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        self._send({"version":"0.99"} if self.path=="/api/version" else {"models":[{"name":"gemma4:12b"}]})
    def do_POST(self):
        n=int(self.headers["Content-Length"]); self.rfile.read(n)
        self._send({"message":{"content":json.dumps({"items":[{"text":"Jean Dupont","kind":"nom"},{"text":"12 rue des Lilas 75011 Paris","kind":"adresse"},{"text":"Inventé Personne","kind":"nom"}]})}})
srv=HTTPServer(("127.0.0.1",11999),H); threading.Thread(target=srv.serve_forever,daemon=True).start()
c=ai.OllamaClient("http://127.0.0.1:11999"); c.check(); print("version",c.version())
# mots simulés
words=[]; y=0
for line in txt.split("\n"):
    x=0
    for w in line.split(" "):
        if w: words.append(((x,y,len(w)*10,18),w)); x+=len(w)*10+8
    y+=30
items,err=ai.detect_page(words,c)
print("err",err)
for it in items: print(it["kind"],"|",it["text"],"|",len(it["boxes"]),"boîte(s)")
c2=ai.OllamaClient("http://127.0.0.1:1"); 
try: c2.check()
except ai.OllamaError as e: print("hors ligne ->",e)
items,err=ai.detect_page(words,c2); print("sans IA:",len(items),"éléments, erreur IA:",err)
