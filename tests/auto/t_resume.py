import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
# Mise en forme du résumé : points regroupés par thème, doublons fusionnés (pages réunies), chiffres différents jamais fusionnés,
# chiffres clés relevés, lignes mal lues écartées.
import os, sys
os.environ["QT_QPA_PLATFORM"]="offscreen"
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
import pdf_ai
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
P=lambda g,t:{"page":g,"texte":t}
res={"essentiel":"Deux certificats.","points":[P(2,"Le taux annuel d'assurance (TAEA) est de 0,24 %."),P(6,"Le taux annuel d'assurance (TAEA) est de 0.20 %."),
 P(2,"La cotisation est variable en fonction du capital restant dû et de l'âge de l'assuré."),P(6,"La cotisation est variable en fonction du capital restant dû et de l'âge de l'assuré."),
 P(1,"Les garanties prennent effet le 14/08/2026."),P(2,"Le coût total est de 283,56 €.")],
 "petites_lignes":[P(6,"La cotisation est variable en fonction du capital restant dû et de l'âge de l'assuré."),P(6,"Le contrat peut être résilié sans préavis par l'assureur.")]}
risk=[{"page":2,"mot":"frais","texte":"Prêt 002 50% Décès/ Perte 3,54 € 262.44 € 283,56 €* 0,24 %%% Itréversible"},{"page":1,"mot":"sous réserve","texte":"Vos garanties prennent effet sous réserve du paiement de votre première cotisation."}]
lay=pdf_ai.summary_layout(res,risk)
pts=[p for _t,g in lay["groupes"] for p in g]
ok(len(pts)==5,f"clause répétée fusionnée : 5 points au lieu de 6 ({len(pts)})")
ok(any(p["pages"]==[2,6] for p in pts),"pages réunies (p. 2, 6)")
ok(sum(1 for p in pts if "TAEA" in p["texte"])==2,"deux taux différents : jamais fusionnés")
ok(len(lay["petites"])==1 and "résilié" in lay["petites"][0]["texte"],"petite ligne déjà dite retirée, l'autre gardée")
taux=dict(lay["chiffres"]).get("Taux",[]); ok(len(taux)==2,f"deux taux dans les chiffres clés ({taux})")
ok(any(v.startswith("283,56") for v,_p in dict(lay["chiffres"]).get("Montants",[])),"montant relevé")
ok(len(lay["risque"])==1 and lay["risque"][0]["page"]==1,"ligne mal lue écartée, phrase lisible gardée")
txt=pdf_ai.summary_to_text(res,"Résumé : x","contrat",8,risk)
ok("CHIFFRES CLÉS" in txt and "[p. 2, 6]" in txt and "%%%" not in txt,"version texte cohérente")
# anomalies : deux numéros presque identiques → à contrôler, points marqués
res2={"essentiel":"x","points":[P(1,"Le numéro de police est GBA0010018545846."),P(5,"Le numéro de police est GBAG010018545845."),P(2,"Autre référence ABC1234567 sans rapport.")],"petites_lignes":[]}
lay2=pdf_ai.summary_layout(res2,[])
ok(len(lay2["anomalies"])==1 and lay2["anomalies"][0]["pages"]==[1,5],"deux numéros proches signalés « à contrôler »")
flagged=[p for _t,g in lay2["groupes"] for p in g if p.get("alerte")]; ok(len(flagged)==2,f"les deux points concernés sont marqués ({len(flagged)})")
ok("À CONTRÔLER" in pdf_ai.summary_to_text(res2,"x","contrat",8,[]),"signalé aussi dans la version texte")
