"""Mise à jour simple : seules les fonctions déjà installées sont reprises (sans imprimante ni IA), pas d'assistant,
téléchargement de la version annoncée, détection de l'ancien lanceur, nettoyage du dossier temporaire."""
import os as _os_garde, sys as _sys_garde
if not _os_garde.path.isfile(_os_garde.path.join(_os_garde.path.dirname(_os_garde.path.abspath(__file__)), "..", "..", "install.sh")):
    _sys_garde.exit(0)                  # éditeur seul (AppImage) : pas d'installeur, test sans objet
import os
import re
import subprocess
import tempfile
import zipfile
ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.abspath(os.path.join(ICI, "..", ".."))
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
src = open(os.path.join(RACINE, "install.sh"), encoding="utf-8").read()
ok(subprocess.run(["bash", "-n", os.path.join(RACINE, "install.sh")]).returncode == 0, "install.sh : syntaxe correcte")
# --- détection du mode (variable, ou ancien lanceur reconnu à son dossier temporaire)
debut = src[src.index("MAJ_SIMPLE=false"):src.index('# Imprimante virtuelle')]
def mode(sd, var=""):
    r = subprocess.run(["bash", "-c", 'SCRIPT_DIR="%s"; %s\n%s\necho $MAJ_SIMPLE' % (sd, ("export DOLPHIN_MAJ_SIMPLE=%s" % var) if var else "", debut)], capture_output=True, text=True)
    return r.stdout.strip()
ok(mode("/home/u/Téléchargements/Boite-a-outils-Dolphin-0.13.190") == "false", "lancement normal : installeur complet")
ok(mode("/home/u/x", "1") == "true", "variable DOLPHIN_MAJ_SIMPLE=1 : mise à jour simple")
ok(mode("/tmp/tmp.AbC123/x/Joffrey-Libre-Dolphin-Toolbox-37e5e80") == "true", "ancien lanceur (zip téléchargé en dossier temporaire) reconnu")
# --- sélection : fonctions installées seulement
bloc = re.search(r'(MAJ_SELECTION="".*?\n)fi\n\n', src[src.index("bootstrap_qt || true"):], re.S).group(1) + "fi\n"
home = tempfile.mkdtemp(); os.makedirs(home + "/.local/share/dolphin-scripts")
open(home + "/.local/share/dolphin-scripts/features-installed.txt", "w").write("ocr\ncups_pdf\nai_assistant\npdf_page_picker\ninconnue\npdf_fonts\nresize\n")
cat = re.search(r"FEATURE_CATALOG=\$\(cat <<'CATALOG_EOF'\n(.*?)\nCATALOG_EOF", src, re.S).group(1)
open(home + "/cat.tsv", "w", encoding="utf-8").write(cat + "\n")
def selection():
    code = ('MAJ_SIMPLE=true; slog(){ :; }; track_dir(){ echo "%s/.local/share/dolphin-scripts"; }; FEATURE_CATALOG=$(cat %s/cat.tsv)\n%s\n'
            'echo "$MAJ_SIMPLE"; printf "%%s" "$MAJ_SELECTION" | tr "\\n" " "') % (home, home, bloc)
    return subprocess.run(["bash", "-c", code], capture_output=True, text=True).stdout.split("\n")
o = selection()
ok(o[0] == "true" and o[1].split() == ["ocr", "pdf_page_picker", "resize"], "sélection = fonctions installées, sans imprimante, IA, polices, ni inconnues : " + str(o))
os.remove(home + "/.local/share/dolphin-scripts/features-installed.txt")
o = selection()
ok(o[0] == "false", "sans liste : retour à l'installeur normal")
# --- téléchargement : étiquette transmise, installeur téléchargé lancé en mode simple, dossier temporaire supprimé
w = tempfile.mkdtemp(); fb = w + "/bin"; os.makedirs(fb)
open(fb + "/curl", "w").write('#!/bin/bash\necho "$@" >> %s/curl.log\ncase " $* " in *" -w "*) printf %%s "${ADRESSE:-https://release-assets.githubusercontent.com/x}";; esac\nout=""; while [ $# -gt 0 ]; do [ "$1" = "-o" ] && out="$2"; shift; done\ncase "$out" in *.sha256) cp %s/maj.sha256 "$out"; exit 0;; esac\n[ -n "$out" ] && cp %s/maj.zip "$out"\nexit 0\n' % (w, w, w))
open(fb + "/kdialog", "w").write("#!/bin/bash\nexit 0\n")
for f in ("curl", "kdialog"): os.chmod(fb + "/" + f, 0o755)
with zipfile.ZipFile(w + "/maj.zip", "w") as z:
    z.writestr("Joffrey-Libre-Dolphin-Toolbox-abc/install.sh", '#!/bin/bash\necho "MAJ=$DOLPHIN_MAJ_SIMPLE" > %s/vu.txt\nexit 0\n' % w)
import hashlib
open(w + "/maj.sha256", "w").write(hashlib.sha256(open(w + "/maj.zip", "rb").read()).hexdigest() + "  Boite-a-outils-Dolphin-9.9.9.zip\n")
tmp = tempfile.mkdtemp(); env = dict(os.environ, PATH=fb + ":" + os.environ["PATH"], TMPDIR=tmp, HOME=tempfile.mkdtemp())
r = subprocess.run(["bash", os.path.join(RACINE, "install.sh"), "--mise-a-jour", "v9.9.9"], capture_output=True, text=True, env=env, timeout=60)
log = open(w + "/curl.log").read() if os.path.exists(w + "/curl.log") else ""
ok("releases/download/v9.9.9/Boite-a-outils-Dolphin-9.9.9.zip" in log, "télécharge la version annoncée (étiquette) et non la branche principale")
ok("zipball" not in log, "aucun repli sur l'archive automatique de GitHub (non vérifiable)")
ok(os.path.exists(w + "/vu.txt") and open(w + "/vu.txt").read().strip() == "MAJ=1", "l'installeur téléchargé est lancé en mise à jour simple")
ok(os.listdir(tmp) == [], "dossier temporaire supprimé après la mise à jour")
os.remove(w + "/vu.txt")
r = subprocess.run(["bash", os.path.join(RACINE, "install.sh"), "--mise-a-jour", "v9.9.9"], capture_output=True, text=True, env=dict(env, ADRESSE="https://exemple.org/x"), timeout=60)
ok(r.returncode == 1 and not os.path.exists(w + "/vu.txt") and os.listdir(tmp) == [], "redirection hors de GitHub : rien n'est installé")
# --- fin : deux boutons, relance de l'éditeur seulement si choisi
ok('--yes-label "Relancer l\'éditeur" --no-label "Plus tard"' in src, "fin : boutons « Relancer l'éditeur » et « Plus tard »")
ok(src.count("ask_admin_password \"la mise à jour") == 1 and "MAJ_NEED_ROOT=true" in src, "mot de passe demandé seulement si un paquet manque")
# --- côté éditeur : l'étiquette de la version est transmise, les nouveautés sont gardées
import sys; sys.path.insert(0, os.path.join(RACINE, "scripts"))
import miseajour
vus = []
miseajour.INSTALLEUR_PERMANENT = os.path.join(RACINE, "install.sh")
miseajour.subprocess.Popen = lambda cmd, **k: vus.append(cmd)
ok(miseajour.lancer_mise_a_jour("0.13.190") and vus[-1][-2:] == ["--mise-a-jour", "v0.13.190"], "l'éditeur transmet l'étiquette de la version à installer")
miseajour.FICHIER_ETAT = os.path.join(tempfile.mkdtemp(), "maj.json"); miseajour.CONFIG = os.path.dirname(miseajour.FICHIER_ETAT)
miseajour.interroger = lambda *a, **k: ("0.99.0", "https://x/y", "Une nouveauté")
miseajour.verifier("0.1", force=True)
ok(miseajour.nouveautes() == "Une nouveauté", "nouveautés de la version mémorisées pour la fenêtre de proposition")
# --- l'éditeur s'arrête vraiment quand la mise à jour démarre
dl = open(os.path.join(RACINE, "scripts", "pdf_dialogs.py"), encoding="utf-8").read()
ok("QApplication.quit()" in dl and "os._exit(0)" in dl.split("lancer_mise_a_jour(version)")[1][:900], "arrêt forcé de l'éditeur en secours quand la mise à jour démarre")
# --- nouveautés bilingues : le texte de la langue de l'interface
import i18n
miseajour._ecrire({"derniere": 0, "version": "0.99.0", "url": "", "notes": "Texte français\r\n\r\n---\r\n\r\nEnglish text"})
i18n.langue = lambda: "fr"; ok(miseajour.nouveautes() == "Texte français", "nouveautés en français pour une interface française")
i18n.langue = lambda: "en"; ok(miseajour.nouveautes() == "English text", "nouveautés en anglais pour une interface anglaise")
miseajour._ecrire({"derniere": 0, "version": "0.99.0", "url": "", "notes": "Un seul texte"}); ok(miseajour.nouveautes() == "Un seul texte", "texte sans séparateur rendu tel quel")
# --- vérification des paquets : le mot de passe n'est pas demandé pour un paquet fourni sous un autre nom
ok("rpm -q --whatprovides" in src and "dpkg -s" in src and "paquet absent" in src, "paquet présent reconnu aussi par ce qu'il fournit ; paquet manquant journalisé")
ok("Système : $(platform_text)" not in src.split("start_session_log()")[1][:700] and "version $(sed" in src.split("start_session_log()")[1][:700], "en-tête du journal : version lisible, plus de « Système : · ? »")
