"""Annuler la première question de « PDF vers ODT » ne doit rien créer ; valider la mise en page convertit."""
import os
import subprocess
import tempfile
import shutil
HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "..", "scripts", "convert_pdf_to_odt.sh")
DATA = os.path.join(HERE, "data")
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)

def run(kdialog_body, libre_marker):
    d = tempfile.mkdtemp(); bindir = os.path.join(d, "bin"); os.makedirs(bindir)
    pdf = os.path.join(d, "doc.pdf"); shutil.copy(os.path.join(DATA, "test_ia.pdf"), pdf)
    for name, body in (("kdialog", kdialog_body),
                       ("libreoffice", f'#!/bin/bash\necho appel >> "{libre_marker}"\nexit 0\n')):
        p = os.path.join(bindir, name); open(p, "w").write(body); os.chmod(p, 0o755)
    env = dict(os.environ, PATH=bindir + ":" + os.environ["PATH"], XDG_RUNTIME_DIR=d)
    subprocess.run(["bash", SCRIPT, pdf], env=env, capture_output=True, text=True, timeout=120)
    left = sorted(os.listdir(d)); shutil.rmtree(d, ignore_errors=True); return left

m1 = os.path.join(tempfile.gettempdir(), "odt_annul_marker"); 
if os.path.exists(m1): os.remove(m1)
left = run('#!/bin/bash\nexit 1\n', m1)          # kdialog : Annuler
ok(not os.path.exists(m1), "annuler la question : LibreOffice n'est pas lancé")
ok([f for f in left if f not in ("bin", "doc.pdf")] == [], f"annuler : rien de créé à côté du PDF ({left})")
m2 = os.path.join(tempfile.gettempdir(), "odt_ok_marker")
if os.path.exists(m2): os.remove(m2)
run('#!/bin/bash\ncase "$*" in *radiolist*) echo layout;; *) exit 0;; esac\n', m2)   # OK sur « mise en page »
ok(os.path.exists(m2), "valider : la conversion démarre")
for f in (m1, m2):
    if os.path.exists(f): os.remove(f)
