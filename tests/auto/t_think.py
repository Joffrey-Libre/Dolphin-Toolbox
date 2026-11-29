import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import sys, json, threading, http.server
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
import pdf_ai
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
LOG=[]; MODE={"m":"good"}
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_POST(self):
        pl=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        LOG.append(pl); user=json.loads(pl["messages"][1]["content"]) if pl["messages"][1]["content"].startswith("{") else {}
        paras=user.get("paragraphes",[])
        if MODE["m"]=="nothink" and "think" in pl:
            self.send_response(400); self.end_headers(); self.wfile.write(json.dumps({"error":"model does not support think"}).encode()); return
        if MODE["m"]=="copy" and not pl.get("think"): out=paras
        elif MODE["m"]=="garbage" and not pl.get("think"): out=None
        else: out=["[EN] "+p for p in paras]
        body=json.dumps({"message":{"content":json.dumps({"paragraphes":out}) if out is not None else "bla bla pas du json"}}).encode()
        self.send_response(200); self.end_headers(); self.wfile.write(body)
srv=http.server.HTTPServer(("127.0.0.1",0),H); threading.Thread(target=srv.serve_forever,daemon=True).start()
c=pdf_ai.OllamaClient(url=f"http://127.0.0.1:{srv.server_port}",model="x")
P=["Madame, je souhaiterais effectuer mon stage du 8 au 27 juin 2026 au sein de votre crèche.","Cordialement."]
r=pdf_ai.ai_translate_chunk(P,c,"Anglais"); l=LOG[-1]
ok(r==["[EN] "+x for x in P] and len(LOG)==1,"rapide : 1 seul appel")
ok(l["think"] is False and l["keep_alive"]=="10m" and l["options"]["num_predict"]==4096 and l["options"]["num_ctx"]==8192,"réglages rapides (think off, 10 min, 4096, ctx 8192)")
LOG.clear(); r=pdf_ai.ai_translate_chunk(P,c,"Anglais",careful=True)
ok(LOG[-1]["think"] is True and LOG[-1]["options"]["num_predict"]==12288 and len(LOG)==1,"soigné : think on, limite élargie")
LOG.clear(); MODE["m"]="copy"; r=pdf_ai.ai_translate_chunk(P,c,"Anglais")
ok(r[0].startswith("[EN]") and r[1]=="[EN] Cordialement." or r[1]=="Cordialement." ,f"copie suspecte refaite en soigné : {r}")
ok(any(x["think"] for x in LOG) and not LOG[0]["think"],f"1er appel rapide puis soigné ({len(LOG)} appels)")
LOG.clear(); MODE["m"]="garbage"; r=pdf_ai.ai_translate_chunk([P[0]],c,"Anglais")
ok(r==["[EN] "+P[0]] and LOG[-1]["think"] is True,"réponse illisible → repli soigné")
LOG.clear(); MODE["m"]="nothink"; r=pdf_ai.ai_translate_chunk(P,c,"Anglais")
ok(r==["[EN] "+x for x in P] and "think" not in LOG[-1],"modèle sans mode réflexion : réessai sans ce réglage")
ok(pdf_ai._suspect_translation("a"*100,"")and not pdf_ai._suspect_translation("Oui.","Yes.") and pdf_ai._suspect_translation("a"*100,"b"*5),"détection de suspect")
# --- 0.12.10 : bloc multi-lignes rendu ligne par ligne, et paragraphe irrécupérable laissé tel quel
class H2(H):
    def do_POST(self):
        pl=json.loads(self.rfile.read(int(self.headers["Content-Length"]))); user=json.loads(pl["messages"][1]["content"])
        paras=user["paragraphes"]
        if MODE["m"]=="lines": out=["L1","L2","L3"]
        elif MODE["m"]=="str": out="X"
        else: out=None
        body=json.dumps({"message":{"content":json.dumps({"paragraphes":out}) if out is not None else "pas du json"}}).encode()
        self.send_response(200); self.end_headers(); self.wfile.write(body)
srv2=http.server.HTTPServer(("127.0.0.1",0),H2); threading.Thread(target=srv2.serve_forever,daemon=True).start()
c2=pdf_ai.OllamaClient(url=f"http://127.0.0.1:{srv2.server_port}",model="x")
MODE["m"]="lines"; r=pdf_ai.ai_translate_chunk(["a\nb\nc"],c2,"Espagnol"); ok(r==["L1\nL2\nL3"],f"bloc multi-lignes recollé : {r}")
MODE["m"]="str"; r=pdf_ai.ai_translate_chunk(["a"],c2,"Espagnol"); ok(r==["X"],"réponse texte simple acceptée")
MODE["m"]="bad"; c2.skipped=0; r=pdf_ai.ai_translate_chunk(["a b c d e f g h i j k l m n o p q r s t u v w x y z a b c d e f g h"],c2,"Espagnol")
ok(r[0].startswith("a b c") and c2.skipped==1,"paragraphe irrécupérable : gardé tel quel, compté")
r=pdf_ai.ai_translate_chunk(["p1 "*20,"p2 "*20],c2,"Espagnol"); ok(len(r)==2 and c2.skipped==3,f"lot illisible : chaque paragraphe repris ({c2.skipped})")
ok("accents manquants" in pdf_ai._SYS_OCR and "plusieurs lignes" in pdf_ai._SYS_PERSONAL,"consignes relecture/adresses à jour")
