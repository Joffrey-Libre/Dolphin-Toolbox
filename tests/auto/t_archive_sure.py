"""Mise à jour : un zip anormal (bombe, chemin qui sort du dossier, lien, trop de fichiers) est refusé sans rien laisser."""
import os as _os_garde, sys as _sys_garde
if not _os_garde.path.isfile(_os_garde.path.join(_os_garde.path.dirname(_os_garde.path.abspath(__file__)), "..", "..", "install.sh")):
    _sys_garde.exit(0)                  # éditeur seul (AppImage) : pas d'installeur, test sans objet
import os
import struct
import subprocess
import sys
import tempfile
import zipfile
S = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"); sys.path.insert(0, S)
import archive_sure as A
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
d = tempfile.mkdtemp(); n = [0]
def zip_(ecrire):
    n[0] += 1; p = os.path.join(d, "%d.zip" % n[0])
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
        ecrire(z)
    return p
def refuse(p):
    x = os.path.join(d, "x")
    try:
        A.extraire(p, x)
    except (A.ArchiveRefusee, zipfile.BadZipFile):
        return not os.path.exists(x)
    return False
p = zip_(lambda z: (z.writestr("V/install.sh", "#!/bin/bash\n"), z.writestr("V/scripts/a.py", "a = 1\n"), z.writestr("V/vide/", "")))
A.extraire(p, d + "/bon"); ok(open(d + "/bon/V/scripts/a.py").read() == "a = 1\n" and os.path.isdir(d + "/bon/V/vide"), "archive normale extraite")
ok(refuse(zip_(lambda z: z.writestr("../dehors.txt", "x"))) and not os.path.exists(d + "/dehors.txt"), "chemin avec .. refusé")
ok(refuse(zip_(lambda z: z.writestr("/tmp/absolu-dolphin.txt", "x"))), "chemin absolu refusé")
def lien(z):
    i = zipfile.ZipInfo("V/lien"); i.external_attr = 0o120777 << 16; z.writestr(i, "/etc/passwd")
ok(refuse(zip_(lien)), "lien symbolique refusé")
A.FICHIERS_MAX = 20; ok(refuse(zip_(lambda z: [z.writestr("f%d" % i, "") for i in range(21)])), "trop de fichiers refusé"); A.FICHIERS_MAX = 5000
A.TAILLE_MAX = 5 * 1024 * 1024
bombe = zip_(lambda z: z.writestr("V/zeros", b"\0" * (20 * 1024 * 1024)))
ok(os.path.getsize(bombe) < 100_000 and refuse(bombe), "bombe de décompression refusée (%d Ko pour 20 Mo)" % (os.path.getsize(bombe) // 1024))
brut = bytearray(open(bombe, "rb").read()); c = brut.rindex(b"PK\x01\x02"); brut[c + 24:c + 28] = struct.pack("<I", 1000)      # taille annoncée mensongère
open(d + "/menteur.zip", "wb").write(brut); ok(refuse(d + "/menteur.zip"), "taille annoncée fausse : refusée aussi")
open(d + "/casse.zip", "wb").write(b"PK\x03\x04pas un zip"); ok(refuse(d + "/casse.zip"), "fichier abîmé refusé")
r = subprocess.run([sys.executable, os.path.join(S, "archive_sure.py"), d + "/casse.zip", d + "/y"], capture_output=True, text=True)
ok(r.returncode != 0 and "refusée" in r.stderr and not os.path.exists(d + "/y"), "en ligne de commande : code d'erreur et message")
