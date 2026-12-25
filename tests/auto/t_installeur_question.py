#!/usr/bin/env python3
"""La question « Assistant IA local » est posée DANS l'assistant (jamais derrière) et la réponse revient à install.sh."""
import os, sys, re, base64, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["HOME"] = tempfile.mkdtemp(); os.environ["DOLPHIN_LANG"] = "en"
ICI = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(ICI, "..", "..")
sys.path.insert(0, os.path.join(R, "scripts"))
def ok(c, m):
    print(("OK   " if c else "ÉCHEC ") + m)
inst = open(os.path.join(R, "install.sh"), encoding="utf-8").read()
ok("wiz_ask()" in inst and 'wiz_ask "Assistant IA local"' in inst, "install.sh pose la question par l'assistant")
import i18n; i18n.installer()
cat = re.search(r"FEATURE_CATALOG=\$\(cat <<'CATALOG_EOF'\n(.*?)\nCATALOG_EOF", inst, re.S).group(1)
d = tempfile.mkdtemp(); open(d + "/cat.tsv", "w", encoding="utf-8").write(cat + "\n")
os.mkfifo(d + "/cmd"); os.mkfifo(d + "/res")
from PyQt6.QtWidgets import QApplication, QMessageBox
app = QApplication([])
import install_choice as ic, install_wizard as w
res = os.open(d + "/res", os.O_RDWR | os.O_NONBLOCK); cmd = os.open(d + "/cmd", os.O_RDWR)
win = w.Wizard(ic.load_catalog(d + "/cat.tsv"), d + "/cmd", d + "/res", "Fedora", ""); win.show_page(3)
vu = {}
def faux(self):
    vu["titre"] = self.windowTitle(); vu["texte"] = self.text(); return QMessageBox.StandardButton.No
QMessageBox.exec = faux
b = lambda s: base64.b64encode(s.encode()).decode()
os.write(cmd, ("ASK\t%s\t%s\n" % (b("Assistant IA local"), b("Vous avez coché l'assistant IA local.\\n\\nContinuer avec l'assistant IA ?"))).encode())
win._poll()
ok(vu.get("titre") == "Local AI assistant" and "\n\n" in vu.get("texte", "") and "ticked" in vu.get("texte", ""), "question affichée, traduite, sauts de ligne réels")
ok(os.read(res, 100) == b"ANSWER\tno\n", "réponse renvoyée à install.sh")
# page « Soutenir le projet » : le message affiché ici ne revient pas à l'ouverture de l'éditeur
import dons
ok(not os.path.exists(dons.FICHIER), "avant la page de don : rien de noté")
win.show_page(6); ok(not dons.a_montrer(True) and not any(dons.a_montrer(False) for _ in range(15)), "vu dans l'installation : l'éditeur ne le remontre pas")
