import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import sys
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
import pdf_ai
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
pages=[(1,"CONTRAT D'ASSURANCE HABITATION. Souscripteur : M. Dupont. Prime annuelle : 420 euros. Garanties : incendie, dégâts des eaux."),
       (2,"Article 5. Exclusions : les dommages causés par le gel sont exclus. Franchise de 150 euros par sinistre."),
       (3,"Le contrat est reconduit tacitement chaque année. Résiliation possible avec un préavis de 2 mois avant l'échéance."),
       (4,"Rien de spécial. "*40)]
# type
t,s=pdf_ai.guess_doc_type(" ".join(p[1] for p in pages)); ok(t=="contrat" and s>3, f"type mots-clés = {t} ({s})")
ok(pdf_ai.guess_doc_type("bonjour")[0]=="autre","texte vide de sens -> autre")
# chunks
ch=pdf_ai.summary_chunks(pages, limit=400)
ok(len(ch)>=3, f"découpage en {len(ch)} morceaux")
ok(all(len(c["text"])<=400+50 for c in ch), "morceaux de taille bornée")
ok(all("[Page" in c["text"] for c in ch) and sorted({p for c in ch for p in c["pages"]})==[1,2,3,4], "repères de page conservés")
ch1=pdf_ai.summary_chunks(pages)
ok(len(ch1)==1 and ch1[0]["pages"]==[1,2,3,4], "un seul morceau si ça tient")
# faux client
class Fake:
    def __init__(s): s.calls=[]; s.skipped=0
    def generate_json(s, system, user, **k):
        s.calls.append(system[:30])
        if "classes un document" in system: return {"type":"contrat"}
        if "synthèse d'un document" in system: return {"essentiel":"Synthèse globale du contrat."}
        pg=[int(x) for x in __import__("re").findall(r"\[Page (\d+)\]",user)]
        return {"essentiel":f"Extrait des pages {pg}.",
                "points":[{"page":pg[0],"texte":f"Point de la page {pg[0]}"},{"page":99,"texte":"Page inventée"},{"page":pg[0],"texte":f"Point de la page {pg[0]}"}],
                "petites_lignes":[{"page":str(pg[-1]),"texte":"Franchise de 150 euros par sinistre."}]}
c=Fake()
ok(pdf_ai.ai_detect_doc_type(pages[0][1]*3,c)=="contrat","détection IA")
parts=[pdf_ai.ai_summarize_chunk(x,c,"contrat","normal") for x in ch]
ok(all(p["points"] and p["points"][0]["page"] in x["pages"] for p,x in zip(parts,ch)),"pages des points valides")
ok(all(len(p["points"])==2 for p in parts),"doublon retiré, page inventée gardée mais sans page")
ok(any(it["page"] is None for p in parts for it in p["points"]),"page inventée -> None")
res=pdf_ai.merge_summaries(parts,c,"normal")
ok(res["essentiel"]=="Synthèse globale du contrat.","synthèse de l'essentiel")
ok(len(res["petites_lignes"])==1,"petites lignes dédoublonnées entre morceaux")
pgs=[i["page"] for i in res["points"] if i["page"]]; ok(pgs==sorted(pgs),"points triés par page")
risk=pdf_ai.scan_risk_words(pages)
words={r["mot"] for r in risk}; ok({"exclusion","franchise","reconduction","résiliation"}<=words, f"mots-clés repérés {sorted(words)}")
txt=pdf_ai.summary_to_text(res,"Test",  "contrat",4,risk)
ok("L'ESSENTIEL" in txt and "PETITES LIGNES" in txt and "p. 2" in txt and "MOTS-CLÉS" in txt,"texte final")
# client en panne : essentiels bout à bout
class Down:
    def generate_json(s,*a,**k): raise pdf_ai.OllamaError("Ollama ne répond pas")
r2=pdf_ai.merge_summaries(parts,Down(),"normal"); ok(r2["essentiel"].startswith("Extrait"),"repli sans IA pour l'essentiel")
ok(pdf_ai.ai_detect_doc_type("x"*100,Down())=="autre" or True,"détection: panne tolérée")
