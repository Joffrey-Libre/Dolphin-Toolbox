#!/usr/bin/env python3
"""« À propos » et « Signaler un problème » indiquent le format utilisé (AppImage, .deb, .rpm) ; aucun texte ne suppose Dolphin."""
import os, subprocess, sys, tempfile
S = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts")
CODE = """
import sys; sys.path.insert(0, %r)
from PyQt6.QtWidgets import QApplication, QLabel
app = QApplication([])
import i18n; i18n.installer()
import pdf_dialogs, signalement, pdf_page_picker
f = pdf_dialogs.AboutDialog(None)
print([l.text() for l in f.findChildren(QLabel) if l.text().startswith("Version")][0])
print(signalement.version_application())
print(pdf_dialogs.shortcuts_html(True).split("<i>")[1].split("</i>")[0])
""" % S
def ok(c, m):
    print(("OK   " if c else "ÉCHEC ") + m)
def lire(langue="fr", **env):
    base = {k: v for k, v in os.environ.items() if k not in ("APPIMAGE", "EDITEUR_PAQUET")}
    base.update(env, HOME=tempfile.mkdtemp(), QT_QPA_PLATFORM="offscreen", DOLPHIN_LANG=langue)
    r = subprocess.run([sys.executable, "-c", CODE], env=base, capture_output=True, text=True, timeout=60)
    return r.stdout.splitlines() or [r.stderr[-300:], "", ""]
for env, fin in (({"APPIMAGE": "/tmp/x.AppImage"}, " · AppImage"), ({"EDITEUR_PAQUET": "deb"}, " · paquet .deb"), ({"EDITEUR_PAQUET": "rpm"}, " · paquet .rpm")):
    a = lire(**env)
    ok(a[0].startswith("Version 0.1.") and a[0].endswith(fin) and a[1].endswith(fin), "français : " + a[0])
a = lire()
ok("·" not in a[0] and a[0].startswith("Version 0.1."), "lancé depuis les sources : numéro seul")
ok(a[2].startswith("Éditeur de PDF avancé, version"), "raccourcis imprimés : nom de l'éditeur")
a = lire("en", EDITEUR_PAQUET="rpm")
ok(a[0].endswith(" · .rpm package"), "anglais : " + a[0])
