"""Désinstallation : tout ce que le logiciel écrit dans le dossier personnel doit être retiré (ou conservé exprès)."""
import os, re, subprocess, tempfile
ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.join(ICI, "..", "..")
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
inst = open(os.path.join(RACINE, "install.sh"), encoding="utf-8").read()
ok(subprocess.run(["bash", "-n", os.path.join(RACINE, "install.sh")]).returncode == 0, "install.sh : syntaxe correcte")
ok("uninstall_user_data()" in inst and "user_data" in re.search(r"FEATURE_IDS=\(.*\)", inst).group(0), "ligne « réglages et données » déclarée")
ok(re.search(r"^user_data\t.*\tuninstall$", inst, re.M) is not None, "ligne réservée à la désinstallation, jamais cochée d'office")
ok("pdf_desktop_shortcut ai_assistant pdf_fonts user_data; do run_feature uninstall" in inst, "exécutée par run_uninstall")
# Chaque dossier écrit par les scripts doit être traité
for chemin in [".cache/dolphin-scripts", ".config/dolphin-scripts"]:
    ok(chemin in re.search(r"uninstall_user_data\(\) \{.*?\n\}", inst, re.S).group(0) or "$INSTALL_HOME/" + chemin in inst, f"{chemin} : retiré")
# Essai réel des fonctions dans un faux dossier personnel
h = tempfile.mkdtemp()
d = os.path.join(h, "scripts", "dolphin"); os.makedirs(os.path.join(d, "__pycache__"))
os.makedirs(os.path.join(h, ".config", "dolphin-scripts", "signatures")); os.makedirs(os.path.join(h, ".cache", "dolphin-scripts"))
open(os.path.join(d, "__pycache__", "pdf_ui.cpython-313.pyc"), "w").close()
open(os.path.join(d, "__pycache__", "outils_commun.cpython-313.pyc"), "w").close()
open(os.path.join(h, ".config", "dolphin-scripts", "signatures", "a.png"), "w").close()
extrait = "\n".join(re.search(pat, inst, re.S).group(0) for pat in [r"cleanup_dossiers_vides\(\) \{.*?\n\}", r"uninstall_user_data\(\) \{.*?\n\}", r"uninstall_pdf_page_picker\(\) \{.*?\n\}"])
sh = f'INSTALL_HOME="{h}"; REMOVED=""; step_begin(){{ :; }}; progress(){{ :; }}\n{extrait}\nuninstall_pdf_page_picker\ncleanup_dossiers_vides\n'
r = subprocess.run(["bash", "-c", sh], capture_output=True, text=True)
ok(r.returncode == 0, "fonctions exécutées sans erreur " + r.stderr[-200:])
ok(not os.path.exists(os.path.join(h, "scripts")), "~/scripts/dolphin et ~/scripts vides retirés (plus de __pycache__)")
ok(not os.path.exists(os.path.join(h, ".cache", "dolphin-scripts")), "cache retiré avec l'éditeur")
ok(os.path.exists(os.path.join(h, ".config", "dolphin-scripts", "signatures", "a.png")), "signatures conservées par défaut")
subprocess.run(["bash", "-c", sh.replace("uninstall_pdf_page_picker\ncleanup", "uninstall_user_data\ncleanup")], capture_output=True)
ok(not os.path.exists(os.path.join(h, ".config", "dolphin-scripts")), "case cochée : réglages et signatures effacés")
