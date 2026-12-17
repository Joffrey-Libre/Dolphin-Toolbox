"""Chaque module Python local utilisé (même indirectement) par l'éditeur de PDF doit être copié par install.sh
(installation ET mise à jour) et retiré à la désinstallation. Oubli = l'éditeur ne démarre plus après installation."""
import os as _os_garde, sys as _sys_garde
if not _os_garde.path.isfile(_os_garde.path.join(_os_garde.path.dirname(_os_garde.path.abspath(__file__)), "..", "..", "install.sh")):
    _sys_garde.exit(0)                  # éditeur seul (AppImage) : pas d'installeur, test sans objet
import ast, os, re
ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.join(ICI, "..", "..")
SCRIPTS = os.path.join(RACINE, "scripts")
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
locaux = {f[:-3] for f in os.listdir(SCRIPTS) if f.endswith(".py")}
vus, pile = set(), ["pdf_page_picker"]
while pile:
    nom = pile.pop()
    if nom in vus: continue
    vus.add(nom)
    for n in ast.walk(ast.parse(open(os.path.join(SCRIPTS, nom + ".py"), encoding="utf-8").read())):
        mods = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module] if isinstance(n, ast.ImportFrom) and n.module else []
        for mod in mods:
            mod = mod.split(".")[0]
            if mod in locaux and mod not in vus: pile.append(mod)
inst = open(os.path.join(RACINE, "install.sh"), encoding="utf-8").read()
print("modules utilisés par l'éditeur :", sorted(vus))
for mod in sorted(vus - {"pdf_page_picker"}):   # le point d'entrée est installé à part
    fichier = mod + ".py"
    copies = len(re.findall(r'cp "\$SCRIPT_DIR/scripts/' + re.escape(fichier) + '"', inst))
    ok(copies >= 2, f"{fichier} : copié à l'installation et à la mise à jour ({copies} copies)")
    ok(("/" + fichier + '"') in inst and re.search(r'rm -f[^\n]*/' + re.escape(fichier), inst) is not None,
       f"{fichier} : retiré à la désinstallation")
