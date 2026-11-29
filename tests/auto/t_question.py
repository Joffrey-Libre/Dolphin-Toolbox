import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
# Question libre sur le document (fenêtre du résumé) : reformulation, passages retrouvés, citations revérifiées, interface.
import os, sys, tempfile, re
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_ai, pdf_ai_review
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
pages=[(1,"Le contrat est souscrit par la banque X. Vos garanties prennent effet le 14/08/2026."),
       (2,"La cotisation est de 283,56 € pour une durée de 156 mois. Le préavis de résiliation est de deux mois."),
       (3,"Texte sans rapport. "*5)]
log=[]
class Fake:
    model="fake"
    def generate_json(s, system, user, **k):
        log.append((system[:30],user))
        if "Reformule" in system: return {"question":"Quel est le délai de préavis pour résilier le contrat ?","cherche":"durée","mots_cles":["résiliation","préavis","résilier"]}
        return {"trouve":True,"reponse":"Le préavis est de deux mois.","citations":[{"page":2,"extrait":"Le préavis de résiliation est de deux mois."},{"page":1,"extrait":"Phrase inventée qui n'est pas dans le texte."}]}
r=pdf_ai.ask_document("c'est quoi le délai pour partir ?",pages,Fake())
ok(r["comprise"].startswith("Quel est le délai de préavis"),"la question est reformulée avant la réponse")
ok("[Page 2]" in log[1][1] and "Quel est le délai de préavis" in log[1][1],"la réponse reçoit la question reformulée et le texte")
ok(r["trouve"] and r["citations"][0]["verifie"] and r["citations"][0]["page"]==2,"citation exacte vérifiée dans la page 2")
ok(not r["citations"][1]["verifie"],"extrait inventé : signalé comme non retrouvé")
# long document : seuls les passages utiles sont envoyés
big=[(n,("Paragraphe banal numéro %d sans intérêt pour la question. "%n)*40+"\n\n") for n in range(1,12)]+[(12,"Le préavis de résiliation est de deux mois.\n\n"+"Autre texte banal. "*30)]
txt,shown=pdf_ai.qa_passages(big,pdf_ai._qa_keys(["résiliation","préavis"]))
ok(len(txt)<=7000 and 12 in shown,f"gros document : le passage utile (p. 12) est retrouvé ({len(txt)} caractères)")
ok(pdf_ai._qa_keys(["résilier"])==pdf_ai._qa_keys(["résiliation"]),"« résilier » et « résiliation » se retrouvent")
class NoAnswer(Fake):
    def generate_json(s, system, user, **k):
        if "Reformule" in system: return {"question":"Quelle est la couleur du toit ?","mots_cles":["toit"]}
        return {"trouve":False,"reponse":"","citations":[]}
r2=pdf_ai.ask_document("toit ?",pages,NoAnswer()); ok(not r2["trouve"],"réponse absente du document : « introuvable »")
# interface
d=pdf_ai_review.SummaryDialog(None,pages,"contrat","normal",Fake(),lambda f,*a:f(*a),"doc","",goto=lambda n:log.append(("goto",n)),total=3)
ok(not d.btn_ask.isEnabled(),"question désactivée avant la fin du résumé")
d._set_ask_enabled(True); ok(d.btn_ask.isEnabled(),"activée ensuite")
d.show(); d.ask_edit.setText("c'est quoi le délai pour partir ?"); d.ask(); app.processEvents()
ok(d.qa_view.isVisible() and "deux mois" in d.qa_view.toPlainText() and "J'ai compris" in d.qa_view.toPlainText(),"réponse et reformulation affichées")
ok("non retrouvé" in d.qa_view.toPlainText(),"extrait douteux signalé à l'écran")
ok("page:2" in d.qa_view.toHtml(),"page citée cliquable")
d2=pdf_ai_review.SummaryDialog(None,pages,"contrat","normal",None,lambda f,*a:f(*a),"doc","",total=3)
d2._set_ask_enabled(True); ok(not d2.btn_ask.isEnabled(),"sans assistant IA : question désactivée")
# non mentionné : réponse utile malgré tout, affichée comme « non mentionné »
class Absent(Fake):
    def generate_json(s, system, user, **k):
        if "Reformule" in system: return {"question":"Suis-je couvert en cas de perte d'emploi ?","mots_cles":["emploi"]}
        return {"trouve":False,"reponse":"Le document ne mentionne pas la perte d'emploi. Il liste le décès et l'invalidité.","citations":[{"page":2,"extrait":"Le préavis de résiliation est de deux mois."}]}
r3=pdf_ai.ask_document("perte de travail ?",pages,Absent()); ok(not r3["trouve"] and "ne mentionne pas" in r3["reponse"],"non mentionné : réponse utile gardée")
d3=pdf_ai_review.SummaryDialog(None,pages,"contrat","normal",Absent(),lambda f,*a:f(*a),"doc","",total=3); d3._set_ask_enabled(True); d3.show()
d3.ask_edit.setText("perte de travail ?"); d3.ask(); app.processEvents()
ok("Non mentionné dans le document" in d3.qa_view.toPlainText() and "liste le décès" in d3.qa_view.toPlainText(),"affiché « Non mentionné » + ce que dit le document")
# avis de l'assistant
class Avis(Fake):
    def generate_json(s, system, user, **k):
        return {"favorable":[{"page":1,"texte":"Aucun frais de dossier."}],"vigilance":[{"page":2,"texte":"La cotisation est variable."},{"page":2,"texte":"La cotisation est variable !"}],"questions":["La cotisation peut-elle augmenter ?"]}
op=pdf_ai.ai_opinion(pages,Avis(),"contrat")
ok(len(op["favorable"])==1 and len(op["vigilance"])==1 and op["questions"],f"avis : favorable/vigilance dédoublonnés ({len(op['vigilance'])})")
d4=pdf_ai_review.SummaryDialog(None,pages,"contrat","normal",Avis(),lambda f,*a:f(*a),"doc","",total=3); d4._set_ask_enabled(True); d4.show()
d4.give_opinion(); app.processEvents(); tx=d4.qa_view.toPlainText()
ok("Avis de l'assistant" in tx and "Un avis, pas un fait" in tx and "Points de vigilance" in tx and "Questions à poser" in tx,"avis affiché avec son avertissement")
# doublon singulier/pluriel
a="La cotisation est prélevée indépendamment de la mensualité de prêt."; b="Les cotisations sont prélevées indépendamment de la mensualité de prêt."
ok(pdf_ai._sum_similar(a,b),"« cotisation prélevée » et « cotisations prélevées » : même point")
ok(not pdf_ai._sum_similar("Le taux est de 0,24 %.","Le taux est de 0,20 %."),"deux taux : toujours séparés")
# questions collées d'un coup : séparées ; extraits tolérants ; chiffre introuvable signalé ; avis : questions en objets
ok(pdf_ai.split_questions("Quelle est la durée ? Y a-t-il des frais ?  Et la date ?")==["Quelle est la durée ?","Y a-t-il des frais ?","Et la date ?"],"trois questions collées → trois questions")
ok(pdf_ai.split_questions("durée du prêt")==["durée du prêt"],"une seule question sans point d'interrogation")
pg2=[(6,"Taux Annuel Effectif de l'Assurance (TAEA) 0,20 %**  Coût total : 236,28 €* sur 156 mois.")]
class Tol(Fake):
    def generate_json(s, system, user, **k):
        if "Reformule" in system: return {"question":"Durée et taux ?","mots_cles":["taux"]}
        return {"trouve":True,"reponse":"Le prêt dure 8 ans, le taux est de 0,20 % et le coût de 236,28 €.","citations":[{"page":6,"extrait":"Taux Annuel Effectif de l'Assurance (TAEA) 0,20 %"},{"page":6,"extrait":"Coût total : 236,28 €"}]}
r4=pdf_ai.ask_document("durée ?",pg2,Tol())
ok(all(c["verifie"] for c in r4["citations"]),"extraits avec « ** », « * » : retrouvés (comparaison tolérante)")
ok(r4["suspects"]==["8 an"],f"« 8 ans » absent du texte : signalé ({r4['suspects']}) ; 0,20 % et 236,28 € reconnus")
d5=pdf_ai_review.SummaryDialog(None,pg2,"contrat","normal",Tol(),lambda f,*a:f(*a),"doc","",total=1); d5._set_ask_enabled(True); d5.show()
d5.ask_edit.setText("durée ? taux ?"); d5.ask(); app.processEvents()
ok(d5.qa_view.toPlainText().count("❓")==2 and "introuvable" in d5.qa_view.toPlainText(),"deux questions → deux réponses, alerte chiffre affichée")
class AvisObj(Fake):
    def generate_json(s, system, user, **k):
        return {"favorable":[],"vigilance":[{"page":2,"texte":"La cotisation est variable et révisable."},{"page":3,"texte":"La cotisation est révisable et variable selon le capital."}],"questions":[{"page":2,"texte":"Comment est calculé le capital restant dû ?"},"Quels sont les exclusions ?"]}
op=pdf_ai.ai_opinion(pages,AvisObj(),"contrat","Taux : 0,24 % (p. 2) ; 0.20 % (p. 6)")
ok(op["questions"][0]=="Comment est calculé le capital restant dû ?","questions reçues en objets : texte extrait (plus de {'page': …})")
ok(len(op["vigilance"])==1 and op["vigilance"][0]["pages"]==[2,3],"deux formulations de la même vigilance : fusionnées")
# vérification des extraits : points de suspension, cellules de tableau, extrait « recomposé »
page=("Taux Annuel Effectif de l'Assurance (TAEA) 0,24 % Coût total de l'assurance Garanties Décès Invalidité 236,28 €* "
      "Cette cotisation est variable. Durée du prêt 156 mois. Âge 50 ans. Autre paragraphe sur 8 ans de travaux.")
ok(pdf_ai._qa_extract_ok("Taux Annuel Effectif de l'Assurance (TAEA) ... 0,24 %",page),"extrait avec « ... » entre deux morceaux : accepté")
ok(pdf_ai._qa_extract_ok("Coût total de l'assurance : 236,28 €*",page),"libellé et chiffre séparés par des cellules : accepté")
ok(not pdf_ai._qa_extract_ok("durée du prêt : (TAEA) 8 ans",page),"extrait recomposé (mots pris çà et là) : refusé")
# fenêtre : résumé en haut, discussion réglable en bas
d6=pdf_ai_review.SummaryDialog(None,pg2,"contrat","normal",Tol(),lambda f,*a:f(*a),"doc","",total=1); d6._set_ask_enabled(True); d6.show(); app.processEvents()
ok(d6.split.orientation().name=="Vertical" and d6.split.count()==2,"séparateur réglable entre résumé et discussion")
d6.ask_edit.setText("durée ?"); d6.ask(); app.processEvents()
sz=d6.split.sizes(); ok(sz[1]>=0.35*sum(sz),f"zone de discussion agrandie par défaut ({sz})")
d6.split.setSizes([100,sum(sz)-100]); app.processEvents(); ok(d6.split.sizes()[1]>sz[1],"la poignée peut être déplacée")
ok("Réponse peu sûre" in pdf_ai_review.SummaryDialog.qa_html(d6,{"comprise":"x","reponse":"y","trouve":True,"citations":[{"page":1,"extrait":"zz","verifie":False}],"suspects":[]}),"réponse à extrait douteux : bandeau « peu sûre »")
import sys as _s; _s.stdout.flush(); os._exit(0)
