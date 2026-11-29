import os, re, subprocess, sys, tempfile
# Installeur : détection d'un lecteur de CD/DVD ; sans lecteur, l'extraction de CD est grisée avec l'explication,
# mais peut être installée quand même (case « Installer quand même »).
os.environ["QT_QPA_PLATFORM"] = "offscreen"
ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.abspath(os.path.join(ICI, "..", ".."))
sys.path.insert(0, os.path.join(RACINE, "scripts"))
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
texte = open(os.path.join(RACINE, "install.sh"), encoding="utf-8").read()
m = re.search(r"^lecteur_optique_present\(\) \{\n.*?^\}\n", texte, re.S | re.M); assert m
def lect(env):
    return subprocess.run(["bash", "-c", m.group(0) + "\nlecteur_optique_present"], capture_output=True, text=True, env=dict(os.environ, **env)).returncode
ok(lect({"DOLPHIN_LECTEUR_OPTIQUE": "non"}) == 1 and lect({"DOLPHIN_LECTEUR_OPTIQUE": "oui"}) == 0, "détection : réponse forcée (oui / non)")
ok(lect({"DOLPHIN_LECTEUR_OPTIQUE": ""}) in (0, 1), "détection : sans réponse forcée, ne plante pas")
# la ligne du catalogue est transformée en « bloquée, forçable » quand il n'y a pas de lecteur
bloc = texte[texte.index("# Extraction de CD : case grisée"):][:900]
ok('$1=="cd_rip"{$7="blocked"; $8=r; $9="force"}' in bloc and "lecteur_optique_present" in bloc and "aucun lecteur de CD/DVD" in bloc, "catalogue : cd_rip grisée avec raison et marque « force »")
ok("cd_rip.py" in bloc.split("then")[0], "déjà installée : jamais grisée")
cat = re.search(r"CATALOG_EOF'?\n(.*?)\nCATALOG_EOF", texte, re.S).group(1)
ligne = [l for l in cat.split("\n") if l.startswith("cd_rip\t")][0]
tsv = tempfile.mktemp(suffix=".tsv")
sortie = subprocess.run(["bash", "-c", 'printf "%s\\n" "$1" | awk -F"\\t" -v OFS="\\t" -v r="aucun lecteur de CD/DVD n\'a été détecté" \'$1=="cd_rip"{$7="blocked"; $8=r; $9="force"} {print}\'', "x", ligne], capture_output=True, text=True).stdout
open(tsv, "w", encoding="utf-8").write(sortie + "autre\tX\ti\tAutre\td\t-\toff\n")
import install_choice as ic
items = ic.load_catalog(tsv)
cd = [i for i in items if i["id"] == "cd_rip"][0]
ok(cd["blocked"] and cd["force"] and "aucun lecteur" in cd["reason"], "chargeur : colonne « force » lue")
from PyQt6.QtWidgets import QApplication, QCheckBox
app = QApplication.instance() or QApplication(sys.argv)
d = ic.ChoiceDialog(items)
cb = [c for c in d.boxes if c.property("fid") == "cd_rip"][0]
ok(not cb.isEnabled() and not cb.isChecked(), "fenêtre : case d'extraction grisée et décochée")
forces = [c for c in d.findChildren(QCheckBox) if c.text() == "Installer quand même"]
ok(len(forces) == 1 and not forces[0].isChecked(), "fenêtre : case « Installer quand même » proposée (une seule, pour cette ligne)")
ok("cd_rip" not in d.selected(), "fenêtre : non installée tant qu'on ne force pas")
forces[0].setChecked(True)
ok(cb.isEnabled() and cb.isChecked() and "cd_rip" in d.selected(), "fenêtre : « Installer quand même » dégrise, coche et sélectionne")
forces[0].setChecked(False)
ok(not cb.isEnabled() and "cd_rip" not in d.selected(), "fenêtre : décocher « Installer quand même » regrise")
# une ligne bloquée sans « force » (assistant IA) n'a pas la case de forçage
open(tsv, "w", encoding="utf-8").write("ai_assistant\tPDF\tai\tIA\td\t-\tblocked\tpas assez de mémoire\n")
d2 = ic.ChoiceDialog(ic.load_catalog(tsv)); ok(not [c for c in d2.findChildren(QCheckBox) if c.text() == "Installer quand même"], "assistant IA : pas de forçage")
# l'assistant d'installation (install_wizard) utilise la même ligne
src = open(os.path.join(RACINE, "scripts", "install_wizard.py"), encoding="utf-8").read()
ok("ic.ajouter_forcage(v, cb, it)" in src, "assistant d'installation : même case de forçage")
# liste kdialog de secours : la ligne forçable reste proposée
ok('[ "$force" = "force" ] || continue' in texte, "liste de secours : ligne forçable proposée, les autres ignorées")
sys.stdout.flush(); os._exit(0)
