"""Traduction anglaise : le moteur remplace les textes affichés, laisse le français intact, et les listes déroulantes
rendent toujours le texte d'origine (le code compare ces textes)."""
import os, subprocess, sys, json, tempfile
ICI = os.path.dirname(os.path.abspath(__file__))
SCR = os.path.join(ICI, "..", "..", "scripts")
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
code = r'''
import sys, json
sys.path.insert(0, %r)
import i18n; i18n.installer()
from PyQt6.QtWidgets import *
from PyQt6.QtGui import QAction
app = QApplication([])
r = {}
b = QPushButton("Annuler"); r["bouton"] = b.text()
l = QLabel("<b>5 fichier(s) sélectionné(s)</b>"); r["modele"] = l.text()
w = QWidget(); w.setWindowTitle("Renommage avancé"); r["titre"] = w.windowTitle()
b.setToolTip("Valider"); r["bulle"] = b.toolTip()
c = QComboBox(); c.addItems(["Conserver", "Blanc"]); c.addItem("Uniformiser", "match")
r["combo_affiche"] = QComboBox.itemText.__wrapped__(c, 0) if hasattr(QComboBox.itemText, "__wrapped__") else c.view().model().index(0, 0).data()
c.setCurrentIndex(1); r["combo_code"] = c.currentText(); r["combo_donnee"] = c.itemData(2)
r["inconnu"] = QLabel("Texte absent du catalogue").text()
mb = QMessageBox(); b2 = mb.addButton("Nouveau document", QMessageBox.ButtonRole.ActionRole); r["boite"] = b2.text()
m = QMenu(); r["menu"] = m.addAction("Fermer").text()
print(json.dumps(r, ensure_ascii=False))
''' % SCR
def lancer(lang):
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", DOLPHIN_LANG=lang)
    p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env)
    return json.loads(p.stdout.strip().splitlines()[-1]) if p.stdout.strip() else {"erreur": p.stderr[-300:]}
en, fr = lancer("en"), lancer("fr")
ok(en.get("bouton") == "Cancel", f"bouton traduit ({en.get('bouton')})")
ok(en.get("modele") == "<b>5 file(s) selected</b>", "texte à partie variable traduit")
ok(en.get("titre") == "Advanced rename", "titre de fenêtre traduit")
ok(en.get("bulle") == "OK", "info-bulle traduite")
ok(en.get("combo_affiche") == "Keep", f"liste déroulante affichée en anglais ({en.get('combo_affiche')})")
ok(en.get("combo_code") == "Blanc", "currentText() rend le texte d'origine (le code compare ces textes)")
ok(en.get("combo_donnee") == "match", "données de la liste intactes")
ok(en.get("inconnu") == "Texte absent du catalogue", "texte absent du catalogue : reste en français")
ok(en.get("menu") == "Close", "menu traduit")
ok(en.get("boite") == "New document", f"bouton ajouté à une boîte de message traduit ({en.get('boite')})")
ok(fr.get("bouton") == "Annuler" and fr.get("combo_affiche") == "Conserver", "français : rien ne change")

import re, importlib
sys.path.insert(0, SCR)
import i18n_en
PH = re.compile(r"\{\}|%[sd]")
mauvais = [k for k, v in i18n_en.CATALOGUE.items() if PH.findall(k) != PH.findall(v)]
ok(not mauvais, "catalogue : parties variables ({}, %s, %d) identiques des deux côtés " + str(mauvais[:2]))
ok(len(i18n_en.CATALOGUE) > 1500, f"catalogue : {len(i18n_en.CATALOGUE)} textes")
r = subprocess.run([sys.executable, os.path.join(ICI, "..", "..", "tools", "construire_catalogue.py")], capture_output=True, text=True)
ok(r.returncode == 0, "catalogue : reconstruction sans erreur " + r.stdout[-80:])

# assistant d'installation : étapes, boutons, symboles + nbsp, fonctions du catalogue
code = ("import sys,json;sys.path.insert(0,%r);import i18n;i18n.installer();"
        "print(json.dumps([i18n.tr(x) for x in [\"<b style='color:#308cc6'>●&nbsp;&nbsp;Bienvenue</b>\",'Continuer ›','Patienter…',"
        "'Ce qui a été retiré','Impression virtuelle en PDF','Installation du script OCR...']]))") % SCR
env = dict(os.environ, DOLPHIN_LANG="en")
p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env)
w = json.loads(p.stdout.strip().splitlines()[-1]) if p.stdout.strip() else []
ok(w == ["<b style='color:#308cc6'>●&nbsp;&nbsp;Welcome</b>", "Continue ›", "Please wait…", "What was removed",
         "Virtual PDF printing", "Installing the OCR script..."], f"assistant d'installation traduit {w}")

# info-bulles HTML longues réelles (30 échantillons) : traduites d'un bloc, aucune partie française
echant = [k for k in i18n_en.CATALOGUE if "<b>" in k and len(k) > 100 and "{}" not in k and "%" not in k][:30]
_code2 = ("import sys,json;sys.path.insert(0,%r);import i18n;i18n.installer();"
          "print(json.dumps([i18n.tr('<table width=\"300\"><tr><td>' + k + '</td></tr></table>') for k in json.loads(sys.argv[1])]))") % SCR
_p = subprocess.run([sys.executable, "-c", _code2, json.dumps(echant)], capture_output=True, text=True, env=dict(os.environ, DOLPHIN_LANG="en"))
_res = json.loads(_p.stdout.strip().splitlines()[-1]) if _p.stdout.strip() else []
_att = ['<table width="300"><tr><td>' + i18n_en.CATALOGUE[k] + '</td></tr></table>' for k in echant]
ok(_res == _att and len(echant) > 10, "info-bulles HTML longues traduites d'un bloc (%d échantillons)" % len(echant))

# boîtes kdialog de l'installeur : texte entier, paragraphes et parties variables
r = subprocess.run([sys.executable, os.path.join(SCR, "i18n.py"), "--kd",
                    "Vous avez coché l'assistant IA local.\\n\\nOllama (le moteur d'IA) et le modèle gemma4:12b sont déjà installés sur votre ordinateur : rien à télécharger.",
                    "Échec de l'étape : Installation du script OCR...\n\nConsultez le journal pour le détail :\n/tmp/install-dolphin-cups.log",
                    "--yesno"], capture_output=True, text=True, env=dict(os.environ, DOLPHIN_LANG="en"))
kd = r.stdout.split("\0")
ok(kd[0].startswith("You have ticked the local AI assistant.") and "gemma4:12b model are already installed" in kd[0] and "Ollama (le" not in kd[0], "kdialog : confirmation IA traduite")
ok("Step failed: Installing the OCR script..." in kd[1], "kdialog : partie variable (étape) traduite")
ok(kd[2] == "--yesno", "kdialog : options intactes")

# langue lue par l'enveloppe kdialog de l'installeur, et script de l'imprimante virtuelle bilingue
r = subprocess.run([sys.executable, os.path.join(SCR, "i18n.py"), "--lang"], capture_output=True, text=True, env=dict(os.environ, DOLPHIN_LANG="en"))
ok(r.stdout == "en", "i18n.py --lang rend la langue")
if os.path.isfile(os.path.join(ICI, "..", "..", "install.sh")):  # éditeur seul (AppImage) : pas d'installeur
    _inst = open(os.path.join(ICI, "..", "..", "install.sh"), encoding="utf-8").read()
    ok("L_TITLE_SAVE" in _inst and "Save the PDF" in _inst and "Overwrite the old one" in _inst, "script de l'imprimante virtuelle : textes anglais présents")
    ok(_inst.index('kdialog() {') < _inst.index("bootstrap_qt || true"), "enveloppe kdialog définie avant les premières fenêtres")

# résumé final de l'installeur (HTML) et noms des entrées de menu
_h = ("<table><tr><td><b>Où la trouver</b></td></tr><tr><td><b>Sur un PDF</b></td><td>Reconnaître le texte du PDF (OCR)</td></tr>"
      "<tr><td><b>Assistant IA activé (Ollama + modèle gemma4:12b)</b></td><td>x</td></tr></table>")
_c = ("import sys;sys.path.insert(0,%r);import i18n;i18n.installer();print(i18n.tr(sys.argv[1]))") % SCR
_t = subprocess.run([sys.executable, "-c", _c, _h], capture_output=True, text=True, env=dict(os.environ, DOLPHIN_LANG="en")).stdout
ok("Where to find it" in _t and "On a PDF" in _t and "Recognize the PDF text (OCR)" in _t and "AI assistant enabled (Ollama + gemma4:12b model)" in _t, "résumé final HTML traduit")
_d = os.path.join(tempfile.mkdtemp(), "a.desktop"); open(_d, "w", encoding="utf-8").write("[Desktop Action x]\nName=Détecter les doublons...\nExec=x %F\n")
subprocess.run([sys.executable, os.path.join(SCR, "i18n.py"), "--desktop", _d], env=dict(os.environ, DOLPHIN_LANG="en"))
_s = open(_d, encoding="utf-8").read()
ok("Name=Find duplicates..." in _s and "Exec=x %F" in _s, "entrée de menu écrite en anglais, le reste intact")

# boutons standard (Annuler, Oui…) remis en anglais à l'affichage + nom par défaut d'un nouveau document
_code = '''
import sys, os, json
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, %r)
import i18n; i18n.installer()
from PyQt6.QtWidgets import QApplication, QDialogButtonBox
app = QApplication([])
b = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
b.button(QDialogButtonBox.StandardButton.Cancel).setText("Annuler")      # ce que fait le thème KDE en français
b.show(); app.processEvents()
print(json.dumps([b.button(QDialogButtonBox.StandardButton.Cancel).text(), os.environ.get("LANGUAGE"), i18n.tr("nouveau-document")]))
''' % SCR
_o = subprocess.run([sys.executable, "-c", _code], capture_output=True, text=True, env=dict(os.environ, DOLPHIN_LANG="en"))
_v = json.loads(_o.stdout.strip().splitlines()[-1]) if _o.stdout.strip() else []
ok(_v == ["Cancel", "en", "new-document"], f"boutons standard en anglais, nom par défaut traduit {_v} {_o.stderr[-150:]}")
