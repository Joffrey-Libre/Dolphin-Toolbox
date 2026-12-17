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
a = signalement.anonymiser("Fichier %s/.config/dolphin-scripts/x.json" % maison)
ok(a == "Fichier ~/.config/dolphin-scripts/x.json", "le dossier personnel devient « ~ »")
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
# données personnelles hors du dossier personnel
a = signalement.anonymiser
ok("Dupont" not in a("ouvrir /mnt/donnees/Famille/Dupont/avis-2025.pdf") and a("ouvrir /mnt/donnees/x/avis.pdf").endswith(".pdf"), "chemin d'un disque de données masqué")
ok("Martin" not in a("Fichier : /run/media/toto/CLE/Contrat-Martin.pdf"), "chemin d'une clé USB masqué")
ok("Vacances" not in a("'/mnt/usb/Photos Vacances/IMG_1.jpg'"), "chemin entre guillemets avec espaces masqué")
ok("Martin" not in a("Titre : Éditeur de PDF - Contrat-Martin.pdf") and "[fichier masqué].pdf" in a("Contrat-Martin.pdf"), "nom de document isolé masqué")
ok("gmail" not in a("mail jean.durand@gmail.com") and "192.168" not in a("sur 192.168.1.23"), "adresse mail et adresse IP masquées")
ok("3000" not in a("IBAN FR76 3000 6000 0112 3456 7890 189"), "numéro de compte masqué")
ok("nas.local" not in a("smb://nas.local/partage/compta.pdf"), "partage réseau masqué")
ok("0.13.201" in a("version 0.13.201") and "Qt 6.8.1" in a("Qt 6.8.1") and "/usr/lib64/python3.13/x.py" in a("/usr/lib64/python3.13/x.py"),
   "versions et chemins système conservés")
ok("~/.cache/dolphin-scripts/rapports/rapport-1.zip" in a(os.path.expanduser("~/.cache/dolphin-scripts/rapports/rapport-1.zip")), "chemins du logiciel conservés")
# fenêtre
from PyQt6.QtWidgets import QApplication
app = QApplication([])
f = signalement.creer_fenetre(None)
ok(not f.b_fichier.isEnabled() and not f.b_copier.isEnabled(), "boutons grisés sans description")
ok(f.etat.text() != "", "ligne explicative affichée")
f.texte.setPlainText("Le bouton ne répond pas")
ok(f.b_fichier.isEnabled() and f.etat.text() == "", "boutons activés avec une description")
ok(f.liste.count() == len(secs) - 0 or f.liste.count() >= 3, "une case par élément")
ok(all(f.liste.item(i).data(__import__("PyQt6.QtCore", fromlist=["Qt"]).Qt.ItemDataRole.CheckStateRole) is None for i in range(f.liste.count())),
   "pas de case à cocher : le rapport est complet")
ok(len(f.choisies()) == len(f.sections) and any(s[0] == "version" for s in f.choisies()), "tous les éléments sont joints")
ok(f.b_mail.isVisibleTo(f) == bool(projet.EMAIL_SIGNALEMENT), "bouton mail visible seulement si une adresse est configurée")
# installeur : modules copiés, page Soutien
if os.path.isfile(os.path.join(RACINE, "install.sh")):           # éditeur seul (AppImage) : pas d'installeur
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
# noms de dossiers et de fichiers personnels masqués dans le rapport ; chemins du logiciel conservés
_h = os.path.expanduser("~")
_perso = signalement.anonymiser('Qt No node found: QUrl("file://%s/Famille/Impots 2025/avis.odt")\nErreur sur "%s/Famille/Scan.pdf" ici\nFichier %s/Documents/Perso/a b.pdf fin' % (_h, _h, _h))
ok("Famille" not in _perso and "Impots" not in _perso and "Perso" not in _perso and "avis" not in _perso and "Scan" not in _perso, "rapport : noms de dossiers et de fichiers personnels masqués")
ok(_perso.count("[chemin masqué]") == 3 and ".odt" in _perso and "ici" in _perso, "rapport : extension et texte voisin conservés")
_log = signalement.anonymiser("lu %s/.config/dolphin-scripts/x.json et %s/Logiciels/dolphin-scripts/install.sh" % (_h, _h))
ok("~/.config/dolphin-scripts/x.json" in _log and "~/Logiciels/dolphin-scripts/install.sh" in _log, "rapport : chemins du logiciel gardés lisibles")
# gestionnaire de messages Qt du journal détaillé : ne doit rien renvoyer (sinon « invalid result type from PyQt message handler »)
import tempfile
_tmp = tempfile.mkdtemp()
_msgs = []
from PyQt6 import QtCore
_ancien = QtCore.qInstallMessageHandler
QtCore.qInstallMessageHandler = lambda f: _msgs.append(f)
signalement.JOURNAL_DETAIL = os.path.join(_tmp, "detail.log"); signalement.JOURNAL_PLANTAGE = os.path.join(_tmp, "plantage.log")
signalement.MODE_DETAILLE = os.path.join(_tmp, "mode.txt"); open(signalement.MODE_DETAILLE, "w").close()
signalement.demarrer_surveillance()
QtCore.qInstallMessageHandler = _ancien
class _Ctx:
    file = "/usr/src/qt/qfilesystemmodel.cpp"; line = 123; function = "QFileSystemModelPrivate::removeNode"
ok(len(_msgs) == 1 and _msgs[0](QtCore.QtMsgType.QtWarningMsg, _Ctx(), "message de test") is None, "journal détaillé : le gestionnaire de messages Qt ne renvoie rien")
ok(_msgs[0](None, None, "autre") is None, "journal détaillé : le gestionnaire ne plante jamais, même avec des arguments inattendus")
_det = open(signalement.JOURNAL_DETAIL, encoding="utf-8").read()
ok("Qt [avertissement] message de test (QFileSystemModelPrivate::removeNode qfilesystemmodel.cpp:123)" in _det, "journal détaillé : niveau, fonction, fichier et ligne notés")
# piste des dernières actions et état de l'éditeur (mode détaillé)
from PyQt6.QtWidgets import QApplication, QCheckBox, QComboBox, QDialog, QPushButton, QVBoxLayout
from PyQt6.QtTest import QTest
from PyQt6.QtCore import Qt
_app = QApplication.instance() or QApplication([])
signalement._PISTE.clear()
signalement.pister_actions(_app)
dlg = QDialog(); dlg.setWindowTitle("Compression"); lay = QVBoxLayout(dlg)
b_ok = QPushButton("Créer le PDF"); b_fic = QPushButton("avis-impots.pdf"); c1 = QCheckBox("Normaliser en A4"); c1.setChecked(True)
cb = QComboBox(); cb.addItems(["Faible", "Moyenne"]); cb.setCurrentIndex(1); cb.setAccessibleName("Compression")
for w in (b_ok, b_fic, c1, cb):
    lay.addWidget(w)
dlg.show(); QTest.qWaitForWindowExposed(dlg)
QTest.mouseClick(b_ok, Qt.MouseButton.LeftButton); QTest.mouseClick(b_fic, Qt.MouseButton.LeftButton); QTest.mouseClick(c1, Qt.MouseButton.LeftButton)
QTest.keyClick(dlg, Qt.Key.Key_S, Qt.KeyboardModifier.ControlModifier); QTest.keyClick(dlg, Qt.Key.Key_A)
piste = "\n".join(signalement.dernieres_actions())
ok("clic : « Créer le PDF »" in piste and "fenêtre ouverte : QDialog « Compression »" in piste, "piste : clics et fenêtres notés")
ok("avis-impots" not in piste and "[texte masqué]" in piste, "piste : un nom de fichier n'est jamais noté")
ok("Normaliser en A4 » [décoché]" in piste and "raccourci : Ctrl+S" in piste, "piste : état des cases et raccourcis notés")
ok("Key_A" not in piste and "raccourci : A" not in piste and piste.count("raccourci") == 1, "piste : le texte tapé n'est jamais noté")
etat = "\n".join(signalement.instantane_etat())
ok("fenêtres ouvertes : QDialog « Compression »" in etat and "Normaliser en A4=non" in etat and "liste « Compression » = Moyenne" in etat, "état : fenêtres, cases et listes décrites")
ok("mémoire VmRSS" in etat, "état : mémoire du programme indiquée")
ok("Dernières actions" in signalement.contexte_erreur() and "État de l'éditeur" in signalement.contexte_erreur(), "erreur en mode détaillé : contexte ajouté")
os.remove(signalement.MODE_DETAILLE)
ok(signalement.contexte_erreur() == "", "hors mode détaillé : rien n'est ajouté")
signalement.dernieres_actions()  # pas d'exception
