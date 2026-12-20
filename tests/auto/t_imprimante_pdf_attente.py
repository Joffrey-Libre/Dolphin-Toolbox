# Imprimante virtuelle PDF : le fichier écrit par CUPS-PDF est mis de côté (caché) pendant la boîte « Enregistrer le PDF »
import os
import re
import subprocess
import tempfile
ici = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(ici, "..", "..", "install.sh"), encoding="utf-8").read()
m = re.search(r'cat > "\$NOTIFY_TMP" << SCRIPT_NOTIFY\n(.*?)\nSCRIPT_NOTIFY\n', src, re.S)
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
ok(m is not None, "script de notification trouvé dans install.sh")
home = tempfile.mkdtemp(); os.makedirs(home + "/PDF")
gen = subprocess.run(["bash", "-c", f'INSTALL_HOME="{home}"; INSTALL_UID=1000; CAPTURED_DISPLAY=:0; CAPTURED_WAYLAND_DISPLAY=; CAPTURED_XDG_SESSION_TYPE=x11\ncat << SCRIPT_NOTIFY\n{m.group(1)}\nSCRIPT_NOTIFY'],
                     capture_output=True, text=True).stdout
script = home + "/notify.sh"; open(script, "w").write(gen); os.chmod(script, 0o755)
fake = home + "/bin"; os.makedirs(fake); log = home + "/kdialog.log"
open(fake + "/kdialog", "w").write(f'''#!/bin/bash
echo "ARGS: $*" >> {log}
echo "VISIBLE: $(ls {home}/PDF | tr '\\n' ' ')" >> {log}
if [ "$1" = "--getsavefilename" ]; then echo "$(cat {home}/choix 2>/dev/null)"; fi
exit 0
''')
os.chmod(fake + "/kdialog", 0o755)
def lancer(choix):
    f = home + "/PDF/doc-test.pdf"; open(f, "w").write("%PDF-1.4 test")
    open(home + "/choix", "w").write(choix)
    if os.path.exists(log): os.remove(log)
    subprocess.run(["bash", script, f], env={"PATH": fake + ":" + os.environ["PATH"], "HOME": home}, capture_output=True)
    return open(log).read() if os.path.exists(log) else ""
# 1) enregistrement sous un autre nom
dest = home + "/PDF/mon-constat.pdf"
j = lancer(dest)
vis = [l for l in j.splitlines() if l.startswith("VISIBLE")][0]
ok("doc-test.pdf" not in vis, "pendant la boîte : le PDF n'est pas visible dans le dossier PDF")
ok(os.path.isfile(dest) and open(dest).read().startswith("%PDF"), "enregistré sous le nom choisi")
ok(sorted(os.listdir(home + "/PDF")) == ["mon-constat.pdf"], "rien d'autre ne reste dans le dossier PDF : %s" % sorted(os.listdir(home + "/PDF")))
os.remove(dest)
# 2) le nom proposé d'origine : pas d'alerte « existe déjà » sur lui-même
j = lancer(home + "/PDF/doc-test.pdf")
ok("existe déjà" not in j and os.path.isfile(home + "/PDF/doc-test.pdf"), "nom d'origine accepté sans fausse alerte d'écrasement")
os.remove(home + "/PDF/doc-test.pdf")
# 3) annulation : rien ne reste
j = lancer("")
ok(os.listdir(home + "/PDF") == [], "annulation : aucun fichier ne reste (même caché) : %s" % os.listdir(home + "/PDF"))
