"""Anglais : les boutons standard (OK, Annuler…) passent en anglais à l'affichage, mais un texte choisi par le programme
sur un bouton standard (« Désinstaller » sur le bouton OK) n'est jamais remplacé par « OK »."""
import os, subprocess, sys
ICI = os.path.dirname(os.path.abspath(__file__))
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
code = r'''
import sys, json
sys.path.insert(0, %r)
import i18n; i18n.installer()
from PyQt6.QtWidgets import QApplication, QDialog, QDialogButtonBox, QVBoxLayout
from PyQt6.QtTest import QTest
app = QApplication([])
d = QDialog(); bb = QDialogButtonBox(); QVBoxLayout(d).addWidget(bb)
B = QDialogButtonBox.StandardButton
bb.addButton(B.Ok).setText("Désinstaller"); bb.addButton(B.Cancel)
d.show(); QTest.qWait(150)
print(json.dumps([bb.button(B.Ok).text(), bb.button(B.Cancel).text().replace("&", "")]))
''' % os.path.join(ICI, "..", "..", "scripts")
env = dict(os.environ, QT_QPA_PLATFORM="offscreen", DOLPHIN_LANG="en")
r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env)
import json
v = json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else ["?", "?"]
ok(v[0] == "Uninstall", "texte choisi sur un bouton standard : traduit, pas remplacé par « OK » (%s)" % v[0])
ok(v[1] == "Cancel", "bouton standard sans texte choisi : en anglais (%s)" % v[1])
