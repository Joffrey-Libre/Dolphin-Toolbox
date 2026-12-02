"""Droits d'administration par le système (pkexec) : le mot de passe n'est jamais vu par l'installeur.
Courtier (root_broker.py) essayé avec un faux pkexec ; assistant graphique en mode pkexec, puis avec repli sur le mot de passe."""
import base64, os, shutil, subprocess, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.abspath(os.path.join(ICI, "..", ".."))
SCRIPTS = os.path.join(RACINE, "scripts")
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)

# ---------- courtier ----------
if os.geteuid() == 0:
    d = tempfile.mkdtemp()
    os.makedirs(d + "/bin")
    open(d + "/bin/pkexec", "w").write('''#!/bin/bash
case "${FAKE_PKEXEC:-ok}" in
  cancel) echo "Error executing command as another user: Request dismissed" >&2; exit 126 ;;
  noagent) echo "Error getting authority: Could not connect" >&2; echo "No authentication agent found." >&2; exit 127 ;;
  denied) echo "Error executing command as another user: Not authorized" >&2; exit 127 ;;
esac
export PKEXEC_UID=$(id -u)
exec "$@"
''')
    os.chmod(d + "/bin/pkexec", 0o755)
    script = f'''
export PATH={d}/bin:$PATH
ROOT_SESSION_DIR={SCRIPTS}
source {SCRIPTS}/root_session.sh
root_pkexec_possible && echo POSSIBLE
root_pkexec_start; echo "START=$?"
echo "UID=$(root_pkexec_run id -u)"
root_pkexec_run sh -c 'echo sortie; echo erreur >&2; exit 7' >{d}/o 2>{d}/e; echo "RC7=$?"
echo "OUT=$(cat {d}/o)"; echo "ERR=$(cat {d}/e)"
root_pkexec_run commande-inexistante >/dev/null 2>&1; echo "RC127=$?"
echo "SOUSSHELL=$(root_pkexec_run echo ok-sous-shell)"
pid=$ROOT_BROKER_PID; root_pkexec_stop; sleep 1
kill -0 $pid 2>/dev/null && echo "VIVANT" || echo "ARRETE"
for m in cancel noagent denied; do FAKE_PKEXEC=$m root_pkexec_start; echo "$m=$?"; done
'''
    r = subprocess.run(["bash", "-c", script], capture_output=True, text=True, timeout=90).stdout
    ok("POSSIBLE" in r and "START=0" in r, "courtier : pkexec détecté et autorisation obtenue")
    ok("UID=0" in r, "courtier : les commandes s'exécutent en administrateur")
    ok("RC7=7" in r and "OUT=sortie" in r and "ERR=erreur" in r, "courtier : code de sortie, sortie et erreurs séparés")
    ok("RC127=127" in r, "courtier : commande introuvable = 127")
    ok("SOUSSHELL=ok-sous-shell" in r, "courtier : utilisable dans $(…) et les tubes")
    ok("ARRETE" in r, "courtier : arrêté à la fin")
    ok("cancel=1" in r and "noagent=2" in r and "denied=1" in r, "autorisation : refus/annulation = 1, pas de fenêtre système = 2")
    # un autre utilisateur est refusé
    if shutil.which("setpriv"):
        script2 = f'''
export PATH={d}/bin:$PATH; ROOT_SESSION_DIR={SCRIPTS}; source {SCRIPTS}/root_session.sh
root_pkexec_start >/dev/null; chmod 755 "$ROOT_BROKER_DIR"; chmod 666 "$DOLPHIN_ROOT_SOCK"
DOLPHIN_ROOT_SOCK=$DOLPHIN_ROOT_SOCK setpriv --reuid=65534 --regid=65534 --clear-groups python3 {SCRIPTS}/root_run.py id -u >{d}/x 2>&1; echo "AUTRE=$?"
root_pkexec_stop
'''
        r2 = subprocess.run(["bash", "-c", script2], capture_output=True, text=True, timeout=60).stdout
        ok("AUTRE=125" in r2, "courtier : refuse un autre utilisateur du système")
    # le courtier s'arrête si l'installeur disparaît
    script3 = f'''
export PATH={d}/bin:$PATH
bash -c 'ROOT_SESSION_DIR={SCRIPTS}; source {SCRIPTS}/root_session.sh; root_pkexec_start; echo $ROOT_BROKER_PID > {d}/pid; sleep 60' &
sleep 3; kill -9 $!; sleep 3
kill -0 $(cat {d}/pid) 2>/dev/null && echo VIVANT || echo ARRETE
'''
    r3 = subprocess.run(["bash", "-c", script3], capture_output=True, text=True, timeout=60).stdout
    ok("ARRETE" in r3, "courtier : s'arrête quand l'installeur disparaît")
else:
    print("OK   (courtier : tests réservés à un compte administrateur, ignorés)")

# ---------- assistant graphique ----------
os.environ["DOLPHIN_ROOT_AUTH"] = "pkexec"
sys.path.insert(0, SCRIPTS)
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
app = QApplication.instance() or QApplication([])
import install_choice as ic, install_wizard as iw
d2 = tempfile.mkdtemp(); cat = d2 + "/cat.tsv"
open(cat, "w", encoding="utf-8").write("resize\tImages\tresize\tRedimensionner\tTaille des images\tQt\ton\n")
for n in ("cmd", "res"): os.mkfifo(os.path.join(d2, n))
lecteur = os.open(d2 + "/res", os.O_RDONLY | os.O_NONBLOCK)
w = iw.Wizard(ic.load_catalog(cat), d2 + "/cmd", d2 + "/res", "Debian 13 · apt", "")
w.show(); QTest.qWait(150)
def lire():
    try: return os.read(lecteur, 4096).decode()
    except BlockingIOError: return ""
ok(not w.pw.isVisible() or w.pw.isHidden(), "assistant : pas de champ mot de passe en mode pkexec")
ok("système" in w.hero_pw.sub.text() and "ne le voit jamais" in w.hero_pw.sub.text(), "assistant : explique que la fenêtre du système demande le mot de passe")
ok(iw.STEPS_INSTALL[2] == "Autorisation", "assistant : l'étape s'appelle « Autorisation »")
w.show_page(2); w.next(); QTest.qWait(100)
envoi = lire()
ok("ACTION" in envoi and "PASS\tPKEXEC" in envoi, "assistant : envoie PKEXEC, aucun mot de passe")
w._handle("BADPASS"); QTest.qWait(50)
ok(w.b_next.isEnabled() and "refusée" in w.pw_msg.text() and w.pw.isHidden(), "assistant : autorisation refusée, on peut réessayer sans champ de mot de passe")
w.next(); lire()
w._handle("NOAGENT"); QTest.qWait(50)
ok(not w.pw.isHidden() and "saisissez le mot de passe" in w.pw_msg.text(), "assistant : sans fenêtre système, repli sur le champ mot de passe")
w.pw.setText("secret"); w.next(); QTest.qWait(100)
envoi = lire()
ok("PASS\t" + base64.b64encode(b"secret").decode() in envoi, "assistant : en repli, le mot de passe saisi est envoyé")

# ---------- câblage dans l'installeur ----------
inst = open(RACINE + "/install.sh", encoding="utf-8").read()
fmt = open(SCRIPTS + "/format_removable.sh", encoding="utf-8").read()
ok("root_pkexec_start" in inst and "ROOT_AUTH_MODE=pkexec" in inst and 'DOLPHIN_ROOT_AUTH="$ROOT_AUTH_MODE"' in inst, "installeur : pkexec préféré, mode transmis à l'assistant")
ok('[ "$WIZ_ARG" = "PKEXEC" ]' in inst and "NOAGENT" in inst, "installeur : message PKEXEC et repli NOAGENT gérés")
ok("root_pkexec_run" in inst and "root_pkexec_stop" in inst, "installeur : commandes transmises au courtier, arrêt à la fin")
ok("root_pkexec_start" in fmt and "root_pkexec_run" in fmt, "formatage rapide : pkexec préféré aussi")
ok(all(os.path.isfile(SCRIPTS + "/" + f) for f in ("root_broker.py", "root_run.py", "root_session.sh")), "fichiers du courtier présents")
ok("root_session.sh" in inst and "root_broker.py" in inst and "root_run.py" in inst.split("uninstall_format_removable()")[1].split("}")[0], "désinstallation du formatage : retire aussi le courtier")
sys.stdout.flush(); os._exit(0)
