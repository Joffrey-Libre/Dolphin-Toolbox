"""AppImage : Ghostscript embarqué trouve ses fichiers de démarrage dans le dossier à son numéro de version, même quand la
distribution a une autre version (signalé sur Fedora : « Can't find initialization file gs_init.ps », OCR en échec)."""
import os
import subprocess
import tempfile
ICI = os.path.dirname(os.path.abspath(__file__))
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
racine = os.path.dirname(os.path.dirname(ICI))
modele = next(p for p in (os.path.join(racine, "AppRun.modele"), os.path.join(racine, "appimage", "AppRun.modele")) if os.path.isfile(p))
src = open(modele, encoding="utf-8").read()
bloc = src[src.index('for d in "$ICI"/usr/share/ghostscript'):src.index("\nfi\n") + 4]
t = tempfile.mkdtemp()
os.makedirs(t + "/usr/share/ghostscript/10.02.1/Resource/Init"); os.makedirs(t + "/usr/share/ghostscript/fonts")
r = subprocess.run(["bash", "-c", 'ICI="$1"\n' + bloc + 'echo "$GS_LIB"; echo "$GS_OPTIONS"', "x", t], capture_output=True, text=True)
lib, opts = (r.stdout.splitlines() + ["", ""])[:2]
v = t + "/usr/share/ghostscript/10.02.1"
ok(lib.split(":")[:3] == [v + "/Resource/Init", v + "/lib", v + "/Resource"], "GS_LIB pointe vers les fichiers de démarrage de la version embarquée")
ok(opts == "-sICCProfilesDir=%s/iccprofiles/" % v, "profils de couleur de la version embarquée")
ok('export GS_LIB="$ICI/usr/share/ghostscript"\n' not in src, "plus l'ancien chemin sans numéro de version")
