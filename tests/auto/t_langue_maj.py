#!/usr/bin/env python3
"""Langue lors d'une mise à jour : reprise automatique, jamais de question."""
import os, subprocess, sys, tempfile
ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.dirname(os.path.dirname(ICI))
ok = lambda c, t: print(("OK   " if c else "ÉCHEC ") + t)

def lancer(option, env_extra):
    home = tempfile.mkdtemp()
    env = {k: v for k, v in os.environ.items() if k not in ("DOLPHIN_LANG", "LC_ALL", "LC_MESSAGES", "LANG")}
    env.update({"HOME": home, "QT_QPA_PLATFORM": "offscreen"}); env.update(env_extra.get("env", {}))
    if "fichier" in env_extra:
        os.makedirs(home + "/.config/dolphin-scripts"); open(home + "/.config/dolphin-scripts/langue.txt", "w").write(env_extra["fichier"])
    r = subprocess.run([sys.executable, RACINE + "/scripts/install_langue.py", option], capture_output=True, text=True, env=env, timeout=30)
    return r.returncode, r.stdout.strip()

ok(lancer("--maj", {"fichier": "en", "env": {"LANG": "fr_FR.UTF-8"}}) == (0, "en"), "mise à jour : la langue enregistrée est reprise sans fenêtre")
ok(lancer("--maj", {"fichier": "fr", "env": {"LANG": "en_US.UTF-8"}}) == (0, "fr"), "mise à jour : l'enregistrée l'emporte sur la langue du système")
ok(lancer("--maj", {"env": {"LANG": "en_US.UTF-8"}}) == (0, "en"), "mise à jour sans choix : langue du système (anglais)")
ok(lancer("--maj", {"env": {"LANG": "fr_FR.UTF-8"}}) == (0, "fr"), "mise à jour sans choix : langue du système (français)")
ok(lancer("--si-absent", {"fichier": "en"}) == (0, "en"), "installation : choix déjà enregistré, pas redemandé")
s = open(RACINE + "/install.sh", encoding="utf-8").read()
ok('_opt_langue="--si-absent"; $MAJ_SIMPLE && _opt_langue="--maj"' in s, "l'installeur passe --maj en mise à jour et --si-absent sinon")
