"""Noms de paquets des deux nouveaux outils (droits, chiffrement) selon la distribution : Fedora, Debian/Ubuntu, Mageia.
Un nom faux ferait échouer toute l'installation ; les paquets facultatifs absents doivent être ignorés, pas bloquer."""
import os
import subprocess
import tempfile
ICI = os.path.dirname(os.path.abspath(__file__))
INSTALL = os.path.join(ICI, "..", "..", "install.sh")
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
texte = open(INSTALL, encoding="utf-8").read()
import re
def fonction(nom):
    m = re.search(r"^%s\(\) \{\n.*?^\}\n" % re.escape(nom), texte, re.S | re.M)
    assert m, nom
    return m.group(0)
CODE = "\n".join(fonction(n) for n in ("pkg_exists", "first_pkg", "map_pkg", "feature_pkgs_fedora", "feature_pkgs"))
bac = tempfile.mkdtemp()
def faux(nom, corps):
    p = os.path.join(bac, nom); open(p, "w").write("#!/bin/bash\n" + corps); os.chmod(p, 0o755)
# apt-cache et dnf factices : seuls les paquets listés dans $DISPO existent
faux("apt-cache", 'for p in $DISPO; do [ "$p" = "$2" ] && { echo "$p:"; echo "  Candidate: 1.0"; exit 0; }; done; echo "$2:"; echo "  Candidate: (none)"')
faux("dnf", 'for p in $DISPO; do [ "$p" = "$4" ] && exit 0; done; exit 1')
faux("urpmq", 'for p in $DISPO; do [ "$p" = "$1" ] && exit 0; done; exit 1')
faux("rpm", 'exit 1')
def paquets(famille, pm, dispo, feature):
    env = dict(os.environ, PATH=bac + ":" + os.environ["PATH"], DISPO=" ".join(dispo))
    r = subprocess.run(["bash", "-c", CODE + '\nDIST_FAMILY=%s; PM=%s; feature_pkgs %s' % (famille, pm, feature)],
                       capture_output=True, text=True, env=env)
    return r.stdout.split()
DEB12 = ["python3-pyqt6", "python3-pyqt6.qtsvg", "pkexec", "polkitd", "policykit-1", "gnupg", "gnupg2", "pinentry-qt", "kleopatra", "tar"]
DEB_VIEUX = ["python3-pyqt6", "python3-pyqt6.qtsvg", "policykit-1", "gnupg", "pinentry-qt", "tar"]        # sans pkexec ni kleopatra
MGA = ["python3-qt6", "polkit", "gnupg2", "pinentry-qt5", "kleopatra", "tar"]
# Fedora : inchangé
ok(paquets("fedora", "dnf", [], "file_rights") == ["python3-pyqt6", "polkit"], "Fedora : droits = python3-pyqt6 polkit")
ok(paquets("fedora", "dnf", [], "file_crypt") == ["python3-pyqt6", "gnupg2", "pinentry-qt", "tar", "kleopatra"], "Fedora : chiffrement inchangé")
# Debian récent
p = paquets("debian", "apt", DEB12, "file_rights"); ok("pkexec" in p and "polkit" not in p and "python3-pyqt6" in p, f"Debian 12+ : droits → pkexec ({p})")
p = paquets("debian", "apt", DEB12, "file_crypt"); ok(p == ["python3-pyqt6", "python3-pyqt6.qtsvg", "gnupg", "pinentry-qt", "tar", "kleopatra"], f"Debian 12+ : chiffrement ({p})")
# Debian ancien : pas de pkexec -> policykit-1 ; pas de kleopatra -> ignoré (l'installation ne s'arrête pas)
p = paquets("debian", "apt", DEB_VIEUX, "file_rights"); ok("policykit-1" in p and "pkexec" not in p, f"Debian ancien : droits → policykit-1 ({p})")
p = paquets("debian", "apt", DEB_VIEUX, "file_crypt"); ok("kleopatra" not in p and "gnupg" in p, f"Debian sans Kleopatra : ignoré, reste ({p})")
# Mageia
p = paquets("mageia", "urpmi", MGA, "file_rights"); ok(p == ["python3-qt6", "polkit"], f"Mageia : droits ({p})")
p = paquets("mageia", "urpmi", MGA, "file_crypt"); ok(p == ["python3-qt6", "gnupg2", "pinentry-qt5", "tar", "kleopatra"], f"Mageia : chiffrement ({p})")
p = paquets("mageia", "urpmi", [x for x in MGA if x != "kleopatra"], "file_crypt"); ok("kleopatra" not in p, f"Mageia sans Kleopatra : ignoré ({p})")
p = paquets("mageia", "urpmi", MGA + ["pinentry-qt6"], "file_crypt"); ok("pinentry-qt6" in p and "pinentry-qt5" not in p, f"Mageia avec pinentry-qt6 : préféré ({p})")
# Aucun paquet vide ni doublon
for fam, pm, dispo in (("debian", "apt", DEB12), ("mageia", "dnf", MGA)):
    for f in ("file_rights", "file_crypt"):
        p = paquets(fam, pm, dispo, f); ok(p and len(p) == len(set(p)), f"{fam} {f} : liste non vide, sans doublon")

# --- extraction de CD : cdparanoia, eject ; ffmpeg est géré à part (RPM Fusion)
ok(paquets("fedora", "dnf", [], "cd_rip") == ["python3-pyqt6", "cdparanoia", "ffmpeg", "eject", "cdrdao"], "Fedora : CD = python3-pyqt6 cdparanoia ffmpeg eject cdrdao")
p = paquets("debian", "apt", DEB12 + ["cdparanoia", "ffmpeg", "eject", "cdrdao"], "cd_rip"); ok(p == ["python3-pyqt6", "python3-pyqt6.qtsvg", "cdparanoia", "ffmpeg", "eject", "cdrdao"], f"Debian : CD ({p})")
p = paquets("mageia", "urpmi", MGA + ["cdparanoia", "ffmpeg", "eject", "cdrdao"], "cd_rip"); ok(p == ["python3-qt6", "cdparanoia", "ffmpeg", "cdrdao"], f"Mageia : CD, eject fourni par util-linux ({p})")
ok("DO_VIDEO || $DO_AUDIO || $DO_CD_RIP" in texte, "ffmpeg (RPM Fusion) aussi installé pour l'extraction de CD")
