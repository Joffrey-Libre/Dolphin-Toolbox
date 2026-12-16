"""Enregistrement : retrait des actions automatiques dangereuses (lancer un programme, script à l'ouverture…),
sans toucher aux scripts des champs de formulaire, aux liens cliquables ni à l'ouverture sur une page."""
import json, os, subprocess, sys, tempfile
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(ICI, "..", "..", "scripts"))
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
import pdf_finish

D = tempfile.mkdtemp()


def fabriquer(nom, objets):
    """PDF brut à partir d'une liste d'objets (texte), réparé par qpdf (table des objets)."""
    brut = os.path.join(D, nom + ".brut.pdf")
    with open(brut, "w", encoding="latin-1") as f:
        f.write("%PDF-1.7\n")
        for i, o in enumerate(objets, 1):
            f.write(f"{i} 0 obj\n{o}\nendobj\n")
        f.write(f"trailer\n<< /Root 1 0 R /Size {len(objets) + 1} >>\n%%EOF\n")
    sortie = os.path.join(D, nom + ".pdf")
    subprocess.run(["qpdf", "--object-streams=disable", brut, sortie], capture_output=True)
    return sortie


def objets(pdf):
    r = subprocess.run(["qpdf", "--json=2", "--json-stream-data=none", pdf], capture_output=True, text=True)
    return json.dumps(json.loads(r.stdout)["qpdf"][1])


PAGE = "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] {extra} >>"
# --- 1. document piégé, sans formulaire
piege = fabriquer("piege", [
    "<< /Type /Catalog /Pages 2 0 R /OpenAction << /S /JavaScript /JS (app.alert\\(1\\)) >>"
    " /AA << /WC << /S /Launch /F (calc.exe) >> >> /Names << /JavaScript 6 0 R >> >>",
    "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
    PAGE.format(extra="/AA << /O << /S /URI /URI (http://piege.example) >> >> /Annots [4 0 R 5 0 R]"),
    "<< /Type /Annot /Subtype /Link /Rect [0 0 50 50] /A << /S /Launch /F (/bin/sh) >> >>",
    "<< /Type /Annot /Subtype /Link /Rect [60 0 110 50] /A << /S /URI /URI (https://exemple.fr) >> >>",
    "<< /Names [(init) << /S /JavaScript /JS (this.print\\(\\)) >>] >>",
])
avant = objets(piege)
ok("/Launch" in avant and "/JavaScript" in avant, "document piégé fabriqué")
sortie = os.path.join(D, "piege-propre.pdf")
n = pdf_finish.neutralize_actions(piege, sortie)
apres = objets(sortie)
ok(n >= 5, f"actions retirées : {n}")
ok("/Launch" not in apres, "aucun lancement de programme ne reste")
ok("app.alert" not in apres and "this.print" not in apres, "scripts automatiques et généraux retirés (pas de formulaire)")
ok("piege.example" not in apres, "ouverture automatique d'une adresse à l'affichage de la page retirée")
ok("https://exemple.fr" in apres, "lien cliquable vers une adresse gardé")
chk = subprocess.run(["qpdf", "--check", sortie], capture_output=True)
ok(chk.returncode in (0, 3), "fichier valide (qpdf --check)")

# --- 2. formulaire avec calculs : rien d'utile ne doit disparaître
form = fabriquer("formulaire", [
    "<< /Type /Catalog /Pages 2 0 R /AcroForm << /Fields [4 0 R] >> /Names << /JavaScript 5 0 R >>"
    " /OpenAction [3 0 R /Fit] >>",
    "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
    PAGE.format(extra="/Annots [4 0 R]"),
    "<< /Type /Annot /Subtype /Widget /FT /Tx /T (total) /Rect [10 10 100 30] /P 3 0 R"
    " /AA << /C << /S /JavaScript /JS (AFSimple_Calculate\\(\"SUM\"\\)) >>"
    " /PO << /S /JavaScript /JS (app.launchURL\\(\"http://x\"\\)) >>"
    " /Fo << /S /Launch /F (prog) >> >> >>",
    "<< /Names [(outils) << /S /JavaScript /JS (function AFSimple_Calculate\\(\\){}) >>] >>",
])
sortie2 = os.path.join(D, "formulaire-propre.pdf")
n2 = pdf_finish.neutralize_actions(form, sortie2)
apres2 = objets(sortie2)
ok(n2 == 2, f"formulaire : seulement 2 éléments retirés ({n2})")
ok("AFSimple_Calculate(\\\"SUM\\\")" in apres2 or "AFSimple_Calculate" in apres2, "script de calcul du champ gardé")
ok("function AFSimple_Calculate" in apres2, "scripts généraux d'un formulaire gardés (outils de calcul)")
ok("launchURL" not in apres2 and "/Launch" not in apres2, "script à l'apparition du champ et lancement retirés")
ok("/Fit" in apres2, "ouverture sur la première page gardée")

# --- 3. action anodine qui cache un lancement dans sa suite
cache = fabriquer("cache", [
    "<< /Type /Catalog /Pages 2 0 R /OpenAction 4 0 R >>",
    "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
    PAGE.format(extra=""),
    "<< /S /GoTo /D [3 0 R /Fit] /Next << /S /Launch /F (prog) >> >>",
])
sortie3 = os.path.join(D, "cache-propre.pdf")
n3 = pdf_finish.neutralize_actions(cache, sortie3)
apres3 = objets(sortie3)
ok(n3 == 1 and "/Launch" not in apres3 and "/GoTo" in apres3, "lancement caché derrière un « aller à la page » retiré, le reste gardé")

# --- 4. document sain : copie identique
sain = fabriquer("sain", ["<< /Type /Catalog /Pages 2 0 R >>", "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
                          PAGE.format(extra="")])
sortie4 = os.path.join(D, "sain-copie.pdf")
ok(pdf_finish.neutralize_actions(sain, sortie4) == 0 and open(sain, "rb").read() == open(sortie4, "rb").read(),
   "document sans action : simple copie, rien de modifié")
