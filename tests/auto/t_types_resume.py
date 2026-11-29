import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
# Nouveaux types de résumé : mode d'emploi, personnalisé (rubriques de la personne), rapport de comptes (chiffres calculés par le programme).
# Données entièrement fictives.
import os, sys
os.environ["QT_QPA_PLATFORM"]="offscreen"
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
import pdf_ai, pdf_accounts
from PyQt6.QtWidgets import QApplication
app=QApplication([])
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)

# --- comptes : lecture et contrôle des totaux
good="""Actif
Compte courant 1 000,00 1 000,00
Livret A 2 500,50 2 500,50
Épargne 3 000,00 3 000,00
Total Actif 6 500,50 6 500,50
Passif
Prêt voiture -1 200,00 -1 200,00
Carte -300,00 -300,00
Total Passif -1 500,00 -1 500,00
Total général 5 000,50 5 000,50"""
rows=pdf_accounts.parse_rows([(1,good)])
ok(len(rows)==8 and rows[0]["vals"]==[1000.0,1000.0],f"lignes lues avec format français ({len(rows)})")
ok(rows[1]["vals"][0]==2500.5,"2 500,50 lu 2500.5")
issues,checked=pdf_accounts.check_totals(rows)
ok(issues==[] and checked==3,f"totaux justes : aucun écart, 3 contrôlés ({issues},{checked})")
bad=good.replace("Total Actif 6 500,50 6 500,50","Total Actif 9 200,50 9 200,50")
issues,checked=pdf_accounts.check_totals(pdf_accounts.parse_rows([(1,bad)]))
ok(any(i["label"]=="Total Actif" and abs(i["ecart"]-2700)<0.01 for i in issues),f"total faux détecté, écart 2 700 ({issues})")
ok(pdf_accounts.looks_like_accounts(good) and not pdf_accounts.looks_like_accounts("Bonjour,\nVoici mon courrier.\nCordialement"),"reconnaissance d'un tableau de comptes")
ok(pdf_accounts.parse_rows([(1,"Année 2015\nPage 3\nTotal 2 015")])[0]["vals"]==[2015.0] and len(pdf_accounts.parse_rows([(1,"Année 2015\nPage 3")]))==0,"année et page ne sont pas des lignes de comptes")

# commentaire de l'IA : refusé s'il invente un chiffre
class C:
    def __init__(s,t): s.t=t
    def generate_json(s,sy,u): return {"commentaire":s.t}
res=pdf_accounts.build_result([(1,bad)],C("Le plus gros poste est l'épargne de 3 000,00."))
ok(res["comment"] and "épargne" in res["essentiel"],"commentaire sans chiffre inventé : gardé")
res2=pdf_accounts.build_result([(1,bad)],C("Vous avez 77 777,00 de patrimoine."))
ok(not res2["comment"] and "77 777" not in res2["essentiel"],"commentaire avec chiffre inventé : refusé")
ok(any("Total Actif" in x["texte"] for x in res["petites_lignes"]),"écart rangé dans « Contrôles des totaux »")
lay=pdf_ai.summary_layout(res,[],"comptes")
ok(lay["chiffres"]==[],"pas de « chiffres clés » pour un rapport de comptes")
txt=pdf_ai.summary_to_text(res,"Résumé : x","comptes",1,[])
ok("CONTRÔLES DES TOTAUX" in txt and "PETITES LIGNES" not in txt,"titre propre au type dans la version texte")
good_res=pdf_accounts.build_result([(1,good)],None)
ok("concordent" in good_res["essentiel"] and good_res["petites_lignes"]==[],"totaux justes : message « concordent »")

ok(len(res["lignes_lues"])==8 and res["lignes_lues"][0]["page"]==1,"liste des lignes lues fournie (8 lignes)")
lay=pdf_ai.summary_layout(res,[],"comptes")
ok(len(lay["lignes"])==8,"lignes lues dans la mise en page")
txt=pdf_ai.summary_to_text(res,"x","comptes",1,[])
ok("LIGNES LUES PAR LE PROGRAMME" in txt and "Livret A : 2\u202f500,50" in txt,"lignes lues dans la version texte, montants au format français")

# --- détection du type
class Boom:
    def generate_json(s,*a): raise AssertionError("l'IA ne doit pas être appelée")
ok(pdf_ai.ai_detect_doc_type(good,Boom())=="comptes","tableau de comptes reconnu sans l'IA")
ok(pdf_ai.guess_doc_type("Mode d'emploi. Consignes de sécurité. Ne jamais utiliser. Entretien. Voyant. Dépannage.")[0]=="manuel","mode d'emploi reconnu par mots-clés")
ok({"manuel","comptes","perso"}<=set(pdf_ai.DOC_TYPES),"trois nouveaux types proposés")

# --- rubriques personnalisées
ok(pdf_ai.parse_rubriques("Dates limites\n Montants ; Pièces à fournir, Montants\n\n")==["Dates limites","Montants","Pièces à fournir"],"rubriques : séparées, sans doublon")
ok(len(pdf_ai.parse_rubriques("\n".join(f"R{i}" for i in range(30))))==12,"12 rubriques au plus")
seen={}
class Cl:
    def generate_json(s,sy,u):
        seen["sys"]=sy
        return {"essentiel":"Un courrier.","points":[{"page":1,"rubrique":"dates limites","texte":"À répondre avant le 3 mars."},
                {"page":1,"rubrique":"Inconnue","texte":"Un autre point."},{"page":1,"rubrique":"Montants","texte":"Somme due : 40 €."}],"petites_lignes":[]}
ch={"text":"[Page 1]\nblabla","pages":[1]}
r=pdf_ai.ai_summarize_chunk(ch,Cl(),"perso","normal",["Dates limites","Montants"])
ok("Dates limites | Montants" in seen["sys"],"rubriques données au modèle")
ok([p["rubrique"] for p in r["points"]]==["Dates limites","","Montants"],"rubrique inconnue → vide, casse corrigée")
m=pdf_ai.merge_summaries([r],None,"normal"); m["rubriques"]=["Dates limites","Montants"]
lay=pdf_ai.summary_layout(m,[],"perso")
ok([g[0] for g in lay["groupes"]]==["Dates limites","Montants","Autres points"],f"groupes dans l'ordre de la personne ({[g[0] for g in lay['groupes']]})")

# --- mode d'emploi : thèmes propres, titre des avertissements
mm={"essentiel":"Notice d'une perceuse.","points":[{"page":4,"texte":"Ne jamais utiliser l'appareil sous la pluie : risque de choc."},
    {"page":9,"texte":"Remplacer le filtre tous les 6 mois."},{"page":12,"texte":"Si le voyant clignote, débrancher."}],"petites_lignes":[]}
lay=pdf_ai.summary_layout(mm,[],"manuel")
names=[g[0] for g in lay["groupes"]]
ok("Sécurité et avertissements" in names and "Entretien et pièces" in names and "Pannes et urgences" in names,f"thèmes de manuel ({names})")
t=pdf_ai.summary_to_text(mm,"x","manuel",12,[]); ok("AVERTISSEMENTS À NE PAS MANQUER" in t,"titre « Avertissements à ne pas manquer »")
ok("manuel" not in pdf_ai.RISK_SCAN_TYPES and "comptes" not in pdf_ai.RISK_SCAN_TYPES,"pas de repérage « mots de contrat » sur un manuel ou des comptes")

# --- fenêtre : parcours « comptes » complet avec faux client
import pdf_ai_review
calls=[]
def runner(fn,*a): calls.append(fn.__name__); return fn(*a)
d=pdf_ai_review.SummaryDialog(None,[(1,bad)],"comptes","normal",C("Le plus gros poste est l'épargne."),runner,"bilan","",None,1)
d.start()
ok(calls==["build_result"],f"comptes : aucune lecture par morceaux ({calls})")
h=d.html(link=True,title=False)
ok("Contrôles des totaux" in h and "Total Actif" in h and "écart" in h,"écran : contrôle affiché avec l'écart")
ok("Lignes lues par le programme" in h and "Livret A" in h,"écran : tableau des lignes lues")
ok(d.btn_pdf.isEnabled(),"export disponible")
# options : rubriques visibles seulement pour « perso »
o=pdf_ai_review.SummaryOptionsDialog(None,"autre","x",3)
o.show(); app.processEvents()
ok(not o.rub_edit.isVisible() and o.rubriques()==[],"zone des rubriques cachée hors « perso »")
o.type_combo.setCurrentIndex(o.type_combo.findData("perso")); app.processEvents()
o.rub_edit.setPlainText("Dates\nMontants")
ok(o.rub_edit.isVisible() and o.rubriques()==["Dates","Montants"],"zone des rubriques visible pour « perso »")
import sys; sys.stdout.flush(); os._exit(0)
