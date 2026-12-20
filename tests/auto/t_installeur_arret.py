#!/usr/bin/env python3
"""Fermer l'assistant PENDANT l'installation : confirmation, puis arrêt de install.sh et de ses commandes en cours."""
import os
import re
import subprocess
import tempfile
import time
ICI = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(ICI, "..", ".."))
def ok(c, m):
    print(("OK   " if c else "ÉCHEC ") + m)
inst = open(os.path.join(R, "install.sh"), encoding="utf-8").read()
ok("USER_STOP=true; exit 143" in inst and "Opération arrêtée" in inst, "install.sh : arrêt demandé géré (trap TERM + message)")
ok(inst.index("kill \"$WIZ_PID\"") < inst.index('kdialog --title "Opération interrompue"'), "assistant fermé avant la boîte d'erreur")
d = tempfile.mkdtemp()
cat = re.search(r"FEATURE_CATALOG=\$\(cat <<'CATALOG_EOF'\n(.*?)\nCATALOG_EOF", inst, re.S).group(1)
open(d + "/cat.tsv", "w", encoding="utf-8").write(cat + "\n")
os.mkfifo(d + "/cmd"); os.mkfifo(d + "/res")
fils = d + "/wiz.py"
open(fils, "w").write('''
import os, sys
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=%r
sys.path.insert(0, %r)
from PyQt6.QtWidgets import QApplication, QMessageBox
app = QApplication([])
import install_choice as ic, install_wizard as w
win = w.Wizard(ic.load_catalog(%r), %r, %r, "Fedora", "")
win.mode = "install"; win.show_page(3); win.busy = True
QMessageBox.exec = lambda self: QMessageBox.StandardButton.Yes
win.reject()
''' % (d, os.path.join(R, "scripts"), d + "/cat.tsv", d + "/cmd", d + "/res"))
fake = d + "/install_fake.sh"          # le nom contient « install » : c'est ce que l'assistant vérifie
open(fake, "w").write('''#!/bin/bash
trap 'echo STOP > %s/out; exit 143' TERM
sleep 60 &
python3 %s &
wait
''' % (d, fils))
os.chmod(fake, 0o755)
t = time.time()
p = subprocess.run(["bash", fake], capture_output=True, text=True, timeout=40)
time.sleep(0.5)
ok(os.path.exists(d + "/out"), "le trap TERM de l'installeur a été déclenché")
ok(time.time() - t < 30, "arrêt rapide (pas d'attente de la commande en cours)")
r = subprocess.run(["pgrep", "-f", "^sleep 60$"], capture_output=True, text=True)
ok(r.stdout.strip() == "", "la commande en cours (sleep) a été arrêtée aussi")
