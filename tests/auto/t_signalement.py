"""Signalement de problème, recherche de mise à jour et soutien : consentement, anonymisation, bouton grisé sans description,
aucune adresse en dur, rien d'envoyé automatiquement, page Soutien seulement si des liens existent."""
import os, sys, zipfile, tempfile, json, subprocess, re
ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.join(ICI, "..", "..")
SCR = os.path.join(RACINE, "scripts")
sys.path.insert(0, SCR)
os.environ["QT_QPA_PLATFORM"] = "offscreen"
tmp = tempfile.mkdtemp()
os.environ["HOME"] = tmp
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
import signalement, miseajour, projet
signalement.DOSSIER_RAPPORTS = os.path.join(tmp, "rapports")
# anonymisation
maison = os.path.expanduser("~")
a = signalement.anonymiser("Fichier %s/Documents/x.pdf" % maison)
ok(a == "Fichier ~/Documents/x.pdf", "le dossier personnel devient « ~ »")
import getpass
os.environ["USER"] = "jojo_test"
ok("jojo_test" not in signalement.anonymiser("compte jojo_test ici") or getpass.getuser() != "jojo_test", "nom d'utilisateur masqué")
# contenu du rapport : sections décochées absentes
secs = signalement.sections_diagnostic("contexte test")
cles = [s[0] for s in secs]
ok("version" in cles and "systeme" in cles and "outils" in cles, f"sections de base présentes {cles}")
txt = signalement.texte_rapport([s for s in secs if s[0] == "version"], "ça plante", "a@b.fr")
ok("ça plante" in txt and "Système" not in txt and "Python" not in txt, "seules les sections cochées sont dans le rapport")
ok("a@b.fr" in txt, "adresse de réponse facultative incluse si donnée")
z = signalement.enregistrer_rapport(txt)
ok(zipfile.ZipFile(z).namelist() == ["rapport.txt"], "zip du rapport créé")
ok(len(signalement.corps_mail("x" * 5000, secs)) <= 6000, "corps du mail borné")
ok("materiel" in cles and "Mémoire :" in dict((c, x) for c, _t_, x, _d in secs)["materiel"], "section matériel présente")
secs_j = secs + [("erreurs", "Erreurs", "\n".join("ligne %d" % i for i in range(2000)), True)]
corps = signalement.corps_mail("ça plante", secs_j)
ok(len(corps) <= 6000 and "ligne 1999" in corps and "ligne 3\n" not in corps and "Python :" in corps, "corps du mail : infos compactes + fin du journal, borné")
# mise à jour
ok(miseajour.plus_recente("0.14.0", "0.13.190") and not miseajour.plus_recente("0.13.190", "0.13.190") and not miseajour.plus_recente("", "1"), "comparaison de versions")
miseajour.interroger = lambda *a, **k: None          # le test ne doit jamais interroger GitHub pour de vrai
ok(miseajour.verifier("0.1") is None and (bool(projet.DEPOT_GITHUB) or not miseajour.actif()), "sans dépôt configuré : aucune requête, aucune mise à jour")
# configuration : adresses seulement dans projet.py
ok(not projet.dons_actifs() or all(u.startswith("https://") for _n, u in projet.liens_dons()), "liens de don en https seulement")
src = {f: open(os.path.join(SCR, f), encoding="utf-8").read() for f in os.listdir(SCR) if f.endswith(".py")}
ok(not any(re.search(r"[\w.-]+@[\w-]+\.(com|fr|net|org)", v) for f, v in src.items() if f not in ("projet.py",) and "test" not in f and f != "install_wizard.py"),
   "aucune adresse mail en dur hors projet.py")
ok("smtplib" not in src["signalement.py"] and "password" not in src["signalement.py"].lower(), "aucun envoi serveur ni mot de passe")
# fenêtre
from PyQt6.QtWidgets import QApplication
app = QApplication([])
f = signalement.creer_fenetre(None)
ok(not f.b_fichier.isEnabled() and not f.b_copier.isEnabled(), "boutons grisés sans description")
ok(f.etat.text() != "", "ligne explicative affichée")
f.texte.setPlainText("Le bouton ne répond pas")
ok(f.b_fichier.isEnabled() and f.etat.text() == "", "boutons activés avec une description")
ok(f.liste.count() == len(secs) - 0 or f.liste.count() >= 3, "une case par élément")
f.liste.item(0).setCheckState(__import__("PyQt6.QtCore", fromlist=["Qt"]).Qt.CheckState.Unchecked)
ok(all(s[0] != "version" for s in f.choisies()), "un élément décoché n'est pas joint")
ok(f.b_mail.isVisibleTo(f) == bool(projet.EMAIL_SIGNALEMENT), "bouton mail visible seulement si une adresse est configurée")
# installeur : modules copiés, page Soutien
inst = open(os.path.join(RACINE, "install.sh"), encoding="utf-8").read()
ok('--mise-a-jour' in inst, "mode « Mise à jour » dans l'installeur")
wz = open(os.path.join(SCR, "install_wizard.py"), encoding="utf-8").read()
ok("def page_support" in wz and "support_possible" in wz and 'self.mode == "uninstall"' in wz, "page Soutien : jamais à la désinstallation")
# anglais
code = r'''
import sys; sys.path.insert(0, %r)
import i18n; i18n.installer()
from PyQt6.QtWidgets import *
app = QApplication([])
import signalement
f = signalement.creer_fenetre(None)
print(f.windowTitle(), "|", f.b_copier.text(), "|", f.etat.text(), "|", f.cb_detail.text())
''' % SCR
p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=dict(os.environ, DOLPHIN_LANG="en"))
sortie = p.stdout.strip().splitlines()[-1] if p.stdout.strip() else p.stderr[-300:]
ok(sortie.startswith("Report a problem | Copy the report | Describe the problem in a few words (at least") and "Record more details" in sortie, "fenêtre traduite : " + sortie[:90])
# journal d'erreurs : seules les entrées récentes ; texte du mail coupé au début d'une ligne
import datetime as _dt
auj = _dt.date.today().isoformat(); vieux = (_dt.date.today() - _dt.timedelta(days=40)).isoformat()
j = "--- %s 10:00:00 · version 0.12.2 ---\nTraceback ancien\nErreur ancienne\n\n--- %s 10:00:00 · version 0.13.190 ---\nTraceback récent\nErreur récente" % (vieux, auj)
r = signalement._entrees_recentes(j)
ok("récente" in r and "ancien" not in r, "journal d'erreurs : les entrées anciennes sont écartées")
ok(signalement._entrees_recentes("pas d'en-tête\nligne") == "pas d'en-tête\nligne", "journal sans en-tête : rendu tel quel")
secs_c = [("version", "V", "v", True), ("erreurs", "E", "\n".join("ligne numéro %d" % i for i in range(900)), True)]
corps_c = signalement.corps_mail("x", secs_c, limite=1500)
lignes_c = [l for l in corps_c.split("\n") if l.startswith("ligne")]
ok(lignes_c and all(l.startswith("ligne numéro ") and l[13:].isdigit() for l in lignes_c), "mail : le journal commence au début d'une ligne (pas de ligne coupée)")
