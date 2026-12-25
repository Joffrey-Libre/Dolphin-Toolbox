#!/usr/bin/env python3
"""install.sh : sur Mageia, les paquets passent par urpmi (outil de référence de la distribution : urpmi et dnf ne partagent
pas leur historique), sur Fedora par dnf. Téléchargement de la mise à jour : sans durée maximale fixe, annulable, complet."""
import os, re, subprocess, sys, tempfile, threading, http.server, functools
ICI = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(ICI, "..", ".."))
inst = open(os.path.join(R, "install.sh"), encoding="utf-8").read()
echecs = 0
def ok(c, m):
    global echecs
    print(("OK   " if c else "ÉCHEC ") + m)
    echecs += 0 if c else 1

def fonction(nom):
    return re.search(r"^%s\(\) \{\n.*?^\}\n" % re.escape(nom), inst, re.S | re.M).group(0)

d = tempfile.mkdtemp()
bin_ = os.path.join(d, "bin"); os.mkdir(bin_)
journal = os.path.join(d, "appels.log")
for outil in ("dnf", "urpmi", "urpmi.update", "urpmq", "apt-get"):
    open(os.path.join(bin_, outil), "w").write('#!/bin/bash\necho "%s $*" >> "%s"\n[ "%s" = urpmq ] && [ "$1" = absent ] && exit 1\nexit 0\n' % (outil, journal, outil))
    os.chmod(os.path.join(bin_, outil), 0o755)
osr = os.path.join(d, "os-release")
code = "\n".join(fonction(n) for n in ("detect_platform", "pm_refresh", "pm_install", "pkg_exists"))

def lancer(contenu, script):
    open(osr, "w").write(contenu)
    open(journal, "w").close()
    env = dict(os.environ, PATH=bin_ + ":" + os.environ["PATH"])
    s = "#!/bin/bash\nLOG=/dev/null\nOS_RELEASE_FILE=%s\nrun_sudo() { \"$@\"; }\n%s\ndetect_platform\n%s" % (osr, code, script)
    r = subprocess.run(["bash", "-c", s], capture_output=True, text=True, env=env, timeout=30)
    return r.stdout, open(journal).read()

sortie, appels = lancer('ID=mageia\nID_LIKE="mandriva fedora"\n', 'echo "PM=$PM"; pm_refresh; pm_install qpdf cups')
ok("PM=urpmi" in sortie, "Mageia : urpmi choisi")
ok("urpmi.update -a" in appels and "urpmi --auto qpdf cups" in appels and "dnf" not in appels, "Mageia : listes à jour puis urpmi --auto, jamais dnf")
sortie, appels = lancer('ID=mageia\nID_LIKE="mandriva fedora"\n', 'pkg_exists qpdf && echo oui; pkg_exists absent || echo non')
ok("oui" in sortie and "non" in sortie and "urpmq qpdf" in appels, "Mageia : paquet disponible vérifié par urpmq")
sortie, appels = lancer("ID=fedora\n", 'echo "PM=$PM"; pm_install qpdf')
ok("PM=dnf" in sortie and "dnf install -y qpdf" in appels and "urpmi" not in appels, "Fedora : dnf, inchangé")
ok("config-manager" not in inst, "plus aucun réglage des dépôts de dnf")
ok("--max-time 180" not in inst, "plus de limite fixe de 3 minutes pour le téléchargement")

# Téléchargement avec progression : petit serveur local, fausse barre kdialog/qdbus
src = os.path.join(d, "www"); os.mkdir(src)
open(os.path.join(src, "maj.zip"), "wb").write(os.urandom(2_000_000))
class Muet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Muet, directory=src))
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = "http://127.0.0.1:%d/maj.zip" % srv.server_address[1]
open(os.path.join(bin_, "kdialog"), "w").write('#!/bin/bash\necho "org.test /Barre"\n')
os.chmod(os.path.join(bin_, "kdialog"), 0o755)
open(os.path.join(bin_, "qdbus6"), "w").write('#!/bin/bash\necho "$@" >> "%s/qdbus.log"\n[ "$3" = wasCancelled ] && { [ -f "%s/annule" ] && echo true || echo false; }\nexit 0\n' % (d, d))
os.chmod(os.path.join(bin_, "qdbus6"), 0o755); os.chmod(os.path.join(bin_, "kdialog"), 0o755)
tele = "#!/bin/bash\nSCRIPT_DIR=%s\n" % R + fonction("find_qdbus") + fonction("telecharger_avec_progression")
env = dict(os.environ, PATH=bin_ + ":" + os.environ["PATH"])
r = subprocess.run(["bash", "-c", 'CURL_MAJ=(-fsSL); ' + tele + 'telecharger_avec_progression "%s" "%s/recu.zip"; echo rc=$?' % (url, d)], capture_output=True, text=True, env=env, timeout=60)
ok("rc=0" in r.stdout and open(os.path.join(d, "recu.zip"), "rb").read() == open(os.path.join(src, "maj.zip"), "rb").read(), "fichier téléchargé complet")
log = open(os.path.join(d, "qdbus.log")).read()
ok("showCancelButton true" in log and "close" in log, "barre de progression avec Annuler, refermée à la fin")
open(os.path.join(d, "annule"), "w").close()
r = subprocess.run(["bash", "-c", 'CURL_MAJ=(-fsSL); ' + tele + 'telecharger_avec_progression "%s" "%s/recu2.zip"; echo rc=$?' % (url, d)], capture_output=True, text=True, env=env, timeout=60)
ok("rc=2" in r.stdout or "rc=0" in r.stdout, "Annuler : code 2 (ou fichier déjà fini)")
r = subprocess.run(["bash", "-c", 'CURL_MAJ=(-fsSL); ' + tele + 'telecharger_avec_progression "%s" "%s/recu3.zip"; echo rc=$?' % (url.replace("maj.zip", "absent.zip"), d)], capture_output=True, text=True, env=env, timeout=60)
ok("rc=0" not in r.stdout, "fichier absent : échec signalé")
srv.shutdown()
print("ÉCHECS: %d" % echecs)
sys.exit(1 if echecs else 0)
