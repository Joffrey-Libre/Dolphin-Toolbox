"""Désinstallation : l'assistant reste ouvert jusqu'au résumé final ; boutons Tout sélectionner/désélectionner des paquets."""
import os, re, subprocess, sys, tempfile
ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.abspath(os.path.join(ICI, "..", ".."))
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
inst = open(os.path.join(RACINE, "install.sh"), encoding="utf-8").read()
ok(re.search(r"^run_uninstall\(\) \{\nRUN_MODE=uninstall$", inst, re.M) is not None, "run_uninstall renseigne RUN_MODE=uninstall")
ok(re.search(r"^run_install\(\) \{\nRUN_MODE=install$", inst, re.M) is not None, "run_install renseigne RUN_MODE=install")
# close_progress réel : en désinstallation, aucun ordre CLOSE ne doit partir
extrait = re.search(r"close_progress\(\) \{.*?\n\}", inst, re.S).group(0)
for mode, attendu in (("uninstall", ""), ("install", "CLOSE")):
    d = tempfile.mkdtemp(); f = os.path.join(d, "out")
    sh = f'keep_wizard_log(){{ :; }}; wizard_cleanup(){{ :; }}; QDBUS_CMD=""\n{extrait}\nUI_QT=true; RUN_MODE={mode}; UI_PID=""; PROGRESS_FIFO=/nonexistent\nexec 9>"{f}"\nclose_progress\n'
    subprocess.run(["bash", "-c", sh], capture_output=True, text=True)
    ok(open(f).read().strip() == attendu, f"mode {mode} : ordre envoyé = {attendu!r}")
# Filet de sécurité : fenêtre absente -> kdialog
ok("WIZ_LOST=true" in inst and "résumé affiché par kdialog" in inst, "résumé de secours par kdialog si l'assistant a disparu")
# Boutons de la page Paquets : essai réel de l'assistant hors écran (sous-processus)
code = r"""
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, "scripts")
from PyQt6.QtWidgets import QApplication, QPushButton
from PyQt6.QtTest import QTest
app = QApplication([])
import install_choice as ic, install_wizard as iw
d = tempfile.mkdtemp(); cat = d + "/cat.tsv"
open(cat, "w", encoding="utf-8").write("resize\tImages\tresize\tRedimensionner\tTaille\tQt\ton\n")
for n in ("cmd", "res"): os.mkfifo(os.path.join(d, n))
lecteur = os.open(d + "/res", os.O_RDONLY | os.O_NONBLOCK)
w = iw.Wizard(ic.load_catalog(cat), d + "/cmd", d + "/res", "x", "")
w.fill_packages("a§A|b§B|c§C")
page = w.stack.widget(5)
b = {x.text(): x for x in page.findChildren(QPushButton)}
b["\u2611  Tout s\u00e9lectionner"].click()
print("tous", all(c.isChecked() for c in w.pk_boxes), len(w.pk_boxes))
b["\u2610  Tout d\u00e9s\u00e9lectionner"].click()
print("aucun", not any(c.isChecked() for c in w.pk_boxes))
sys.stdout.flush(); os._exit(0)
"""
r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=RACINE)
ok("tous True 3" in r.stdout, "Tout sélectionner coche tous les paquets " + r.stderr[-200:])
ok("aucun True" in r.stdout, "Tout désélectionner les décoche")
