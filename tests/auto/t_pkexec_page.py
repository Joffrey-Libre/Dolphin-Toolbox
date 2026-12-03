"""Page d'information « pkexec absent » de l'assistant (Debian) : affichée avant le mot de passe, on peut continuer."""
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["DOLPHIN_ROOT_AUTH"] = "password"
os.environ["DOLPHIN_PKEXEC_HINT"] = "sudo apt install pkexec"
ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.abspath(os.path.join(ICI, "..", ".."))
SCRIPTS = os.path.join(RACINE, "scripts"); sys.path.insert(0, SCRIPTS)
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
from PyQt6.QtWidgets import QApplication, QLineEdit
from PyQt6.QtTest import QTest
app = QApplication.instance() or QApplication([])
import install_choice as ic, install_wizard as iw
d = tempfile.mkdtemp(); cat = d + "/cat.tsv"
open(cat, "w", encoding="utf-8").write("resize\tImages\tresize\tRedimensionner\tTaille des images\tQt\ton\n")
for n in ("cmd", "res"): os.mkfifo(os.path.join(d, n))
lecteur = os.open(d + "/res", os.O_RDONLY | os.O_NONBLOCK)
w = iw.Wizard(ic.load_catalog(cat), d + "/cmd", d + "/res", "Debian 13 · apt", "")
w.show(); QTest.qWait(150)
w.show_page(1); w.next(); QTest.qWait(50)
ok(w.page == 7, "page pkexec affichée après le choix, avant le mot de passe")
champs = [e.text() for e in w.stack.widget(7).findChildren(QLineEdit)]
ok("sudo apt install pkexec" in champs, "la commande à copier est affichée")
w.next(); QTest.qWait(50)
ok(w.page == 2 and not w.pw.isHidden(), "« Suivant » continue vers la saisie du mot de passe")
w.back(); QTest.qWait(50)
ok(w.page == 7, "« Précédent » depuis le mot de passe revient à la page d'information")
w.back(); QTest.qWait(50)
ok(w.page == 1, "« Précédent » depuis la page d'information revient au choix")
sys.stdout.flush(); os._exit(0)
