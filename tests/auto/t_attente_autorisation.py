"""Attente de la fenêtre d'autorisation du système : Annuler, Réessayer et « Saisir le mot de passe ici » doivent fonctionner."""
import os
import re
import subprocess
import sys
import tempfile
import time
ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.abspath(os.path.join(ICI, "..", ".."))
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
inst = open(os.path.join(RACINE, "install.sh"), encoding="utf-8").read()
ok(subprocess.run(["bash", "-n", os.path.join(RACINE, "install.sh")]).returncode == 0, "install.sh : syntaxe correcte")
# --- côté script : faux pkexec qui n'ouvre jamais de fenêtre, crochet qui demande 3 / 4 / 5 ---
d = tempfile.mkdtemp(); os.makedirs(d + "/bin")
open(d + "/bin/pkexec", "w").write("#!/bin/bash\nexec sleep 60\n"); os.chmod(d + "/bin/pkexec", 0o755)
for code, nom in ((3, "abandon"), (4, "nouvel essai"), (5, "mot de passe")):
    sh = f'''export PATH="{d}/bin:$PATH"; ROOT_SESSION_DIR="{RACINE}/scripts"; . "$ROOT_SESSION_DIR/root_session.sh"
n=0; root_wait_hook() {{ n=$((n+1)); [ $n -ge 3 ] && return {code}; return 0; }}
root_pkexec_start; echo "rc=$?"; pgrep -f "{d}/bin/pkexec|sleep 60" >/dev/null && echo "pkexec encore vivant" || echo "pkexec arrêté"'''
    t0 = time.time(); r = subprocess.run(["bash", "-c", sh], capture_output=True, text=True, timeout=30)
    ok(f"rc={code}" in r.stdout and time.time() - t0 < 10, f"crochet {nom} : code {code} rendu sans attendre 3 minutes")
# --- côté script : traitement des codes dans root_auth et run_wizard ---
ok(re.search(r"3\) return 3 ;;\s+4\) return 4 ;;\s+5\)", inst) is not None, "root_auth transmet 3 et 4, et 5 devient la saisie du mot de passe")
ok("while [ $_wiz_rc = 4 ]; do root_auth" in inst, "run_wizard relance l'autorisation sur « Réessayer »")
ok("AUTHRETRY" in inst and "AUTHPASS" in inst and "CANCEL)    slog" in inst, "crochet d'attente : Annuler, Réessayer, mot de passe")
# --- côté assistant (hors écran) ---
code = r"""
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["DOLPHIN_ROOT_AUTH"] = "pkexec"
sys.path.insert(0, "scripts")
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
app = QApplication([])
import install_choice as ic, install_wizard as iw
def neuf():
    d = tempfile.mkdtemp(); cat = d + "/cat.tsv"
    open(cat, "w", encoding="utf-8").write("resize\tImages\tresize\tRedimensionner\tTaille\tQt\ton\n")
    for n in ("cmd", "res"): os.mkfifo(os.path.join(d, n))
    lecteur = os.open(d + "/res", os.O_RDONLY | os.O_NONBLOCK)
    w = iw.Wizard(ic.load_catalog(cat), d + "/cmd", d + "/res", "x", "")
    w.show(); QTest.qWait(100)
    w.show_page(1); w.show_page(2)
    return w, lecteur
def lu(l):
    try: return os.read(l, 65536).decode()
    except BlockingIOError: return ""
w, l = neuf()
w.selected = lambda: ["resize"]
w.next(); QTest.qWait(50); lu(l)
print("attente", w.busy and w.waiting_system, "aide_cachee", not w.auth_help.isVisible())
w.auth_help_show(w.auth_token); QTest.qWait(30)
print("aide_visible", w.auth_help.isVisible())
w.b_retry.click(); QTest.qWait(30)
print("retry", "AUTHRETRY" in lu(l), "aide_recachee", not w.auth_help.isVisible())
w.auth_help_show(w.auth_token); w.b_pwd.click(); QTest.qWait(30)
print("pwd", "AUTHPASS" in lu(l))
w._handle("NOAGENT"); QTest.qWait(30)
print("noagent_champ", w.pw.isVisible() and not w.pw.isReadOnly() and not w.auth_help.isVisible())
w2, l2 = neuf(); w2.selected = lambda: ["resize"]
w2.next(); QTest.qWait(30); lu(l2)
w2.b_cancel.click(); QTest.qWait(30)
print("cancel", "CANCEL" in lu(l2), "ferme", w2.finished)
sys.stdout.flush(); os._exit(0)
"""
r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=RACINE)
o = r.stdout
ok("attente True aide_cachee True" in o, "pendant l'attente : état d'attente, aide encore cachée " + r.stderr[-300:])
ok("aide_visible True" in o, "l'aide (Réessayer / mot de passe) apparaît après le délai")
ok("retry True aide_recachee True" in o, "Réessayer envoie AUTHRETRY et rearme l'attente")
ok("pwd True" in o, "« Saisir le mot de passe ici » envoie AUTHPASS")
ok("noagent_champ True" in o, "puis le champ du mot de passe est proposé")
ok("cancel True ferme True" in o, "Annuler pendant l'attente envoie CANCEL et ferme l'assistant")
