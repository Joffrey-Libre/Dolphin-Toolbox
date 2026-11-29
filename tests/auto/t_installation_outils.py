"""Installation et désinstallation des deux nouveaux outils (droits, chiffrement) dans un faux dossier personnel :
fichiers copiés, menus Dolphin valides, éléments communs, rien d'oublié après désinstallation."""
import os, re, subprocess, tempfile, stat, sys
ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.abspath(os.path.join(ICI, "..", ".."))
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
texte = open(os.path.join(RACINE, "install.sh"), encoding="utf-8").read()
def fonction(nom):
    m = re.search(r"^%s\(\) \{\n.*?^\}\n" % re.escape(nom), texte, re.S | re.M)
    assert m, nom
    return m.group(0)
NOMS = ("install_logo", "install_file_rights", "install_file_crypt", "uninstall_file_rights", "uninstall_file_crypt", "install_cd_rip", "uninstall_cd_rip", "cleanup_commun")
CODE = "\n".join(fonction(n) for n in NOMS)
home = tempfile.mkdtemp()
for d in (".local/share/kio/servicemenus", "scripts/dolphin"): os.makedirs(os.path.join(home, d))
def sh(cmds):
    pre = 'SCRIPT_DIR="%s"; INSTALL_HOME="%s"; REMOVED=""; step_begin(){ :; }; progress(){ :; }; slog(){ :; }\n' % (RACINE, home)
    r = subprocess.run(["bash", "-c", pre + CODE + "\n" + cmds + '\nprintf "%s" "$REMOVED" >&2'], capture_output=True, text=True)
    return r
def existe(rel): return os.path.exists(os.path.join(home, rel))
def ls():
    out = []
    for r, ds, fs in os.walk(home):
        out += [os.path.relpath(os.path.join(r, f), home) for f in fs]
    return sorted(out)
SM = ".local/share/kio/servicemenus/"; SC = "scripts/dolphin/"
# --- installation
r = sh("install_logo; install_file_rights; install_file_crypt"); ok(r.returncode == 0, "installation sans erreur " + r.stderr[:200])
for f in (SC + "file_rights.py", SC + "file_crypt.py", SC + "outils_commun.py", SM + "file-rights.desktop", SM + "file-crypt.desktop", SM + "file-decrypt.desktop"):
    ok(existe(f), f"présent : {f}")
for f in (SC + "file_rights.py", SC + "file_crypt.py", SM + "file-rights.desktop", SM + "file-crypt.desktop", SM + "file-decrypt.desktop"):
    ok(os.stat(os.path.join(home, f)).st_mode & stat.S_IXUSR, f"exécutable : {f}")
# menus : la commande Exec pointe vers un script réellement installé, et le fichier est un menu Dolphin valide
for f in ("file-rights.desktop", "file-crypt.desktop", "file-decrypt.desktop"):
    d = open(os.path.join(home, SM + f), encoding="utf-8").read()
    exe = re.search(r"^Exec=(\S+)", d, re.M).group(1)
    ok(os.path.isfile(exe) and os.access(exe, os.X_OK), f"{f} : Exec vers un script installé ({os.path.basename(exe)})")
    ok("ServiceTypes=KonqPopupMenu/Plugin" in d and re.search(r"^Actions=\w+", d, re.M) and "[Desktop Action" in d, f"{f} : structure de menu Dolphin")
# les outils installés démarrent depuis le faux dossier (importent outils_commun sans le dossier des sources)
env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
for outil in ("file_rights", "file_crypt"):
    r = subprocess.run([sys.executable, "-I", "-c", "import sys; sys.path.insert(0, %r); import %s" % (os.path.join(home, "scripts/dolphin"), outil)],
                       capture_output=True, text=True, env=env)
    ok(r.returncode == 0, f"{outil} s'importe depuis le dossier installé" + ("" if r.returncode == 0 else " : " + r.stderr[-200:]))
# --- désinstallation d'un seul outil : l'autre garde ses éléments communs
r = sh("uninstall_file_rights; cleanup_commun")
ok(not existe(SC + "file_rights.py") and not existe(SM + "file-rights.desktop"), "droits désinstallé : script et menu retirés")
ok(existe(SC + "file_crypt.py") and existe(SM + "file-crypt.desktop") and existe(SM + "file-decrypt.desktop"), "chiffrement intact")
ok(existe(SC + "outils_commun.py"), "outils_commun.py conservé tant que le chiffrement s'en sert")
# --- désinstallation du second : plus rien d'inutile ne reste
r = sh("uninstall_file_crypt; cleanup_commun")
ok(not existe(SC + "file_crypt.py") and not existe(SM + "file-crypt.desktop") and not existe(SM + "file-decrypt.desktop"), "chiffrement désinstallé : script et deux menus retirés")
ok(not existe(SC + "outils_commun.py"), "outils_commun.py retiré quand plus aucun outil ne s'en sert")
reste = [f for f in ls() if "dolphin-scripts-installer" not in f]
ok(reste == [], "plus aucun fichier des outils après désinstallation" + ("" if not reste else " : " + str(reste)))
ok("dolphin-scripts-installer.png" in " ".join(ls()), "logo de l'assistant conservé (il sert aussi à l'installeur)")
# --- les données de l'utilisateur ne sont jamais touchées
os.makedirs(os.path.join(home, ".gnupg")); open(os.path.join(home, ".gnupg/secret"), "w").write("x")
open(os.path.join(home, "Bureau.txt.gpg"), "w").write("x")
sh("install_logo; install_file_crypt; uninstall_file_crypt; cleanup_commun")
ok(existe(".gnupg/secret") and existe("Bureau.txt.gpg"), "clés GnuPG et fichiers chiffrés jamais touchés")
# --- compatibilité : le script reste présent dans le catalogue, la liste des menus et la désinstallation
for fid in ("file_rights", "file_crypt"):
    ok(re.search(r"MENU_FEATURES=\([^)]*\b%s\b" % fid, texte) is not None, f"{fid} : listé dans MENU_FEATURES")
    ok(re.search(r"^%s\t" % fid, texte, re.M) is not None, f"{fid} : présent dans le catalogue")
    ok("uninstall_%s()" % fid in texte and "install_%s()" % fid in texte, f"{fid} : fonctions d'installation et de désinstallation")

# --- extraction de CD : installation, deux modes de lancement, importable, désinstallation propre
sh("uninstall_cd_rip; cleanup_commun")
r = sh("install_logo; install_cd_rip"); ok(r.returncode == 0, "cd_rip : installation sans erreur " + r.stderr[:200])
SOL = ".local/share/solid/actions/dolphin-cd-rip.desktop"; APP = ".local/share/applications/dolphin-cd-rip.desktop"
ok(existe(SC + "cd_rip.py") and os.access(os.path.join(home, SC + "cd_rip.py"), os.X_OK), "cd_rip : script installé et exécutable")
sol = open(os.path.join(home, SOL)).read(); app_ = open(os.path.join(home, APP)).read()
ok("SolidDevice" in sol and "OpticalDisc.availableContent & 'Audio'" in sol and "cd_rip.py %d" in sol, "cd_rip : action Plasma à l'insertion d'un CD audio")
ok("cd_rip.py" in app_ and "Type=Application" in app_ and "%d" not in app_, "cd_rip : entrée du menu des applications")
ok(existe(SC + "cd_burn.py") and os.access(os.path.join(home, SC + "cd_burn.py"), os.X_OK) and "cd_burn.py %F" in open(os.path.join(home, ".local/share/applications/dolphin-cd-burn.desktop"), encoding="utf-8").read(), "cd_burn : script installé et entrée « Graver un CD audio » du menu")
r = subprocess.run([sys.executable, "-I", "-c", "import sys; sys.path.insert(0, %r); import cd_rip" % os.path.join(home, "scripts/dolphin")], capture_output=True, text=True, env=env)
r2 = subprocess.run([sys.executable, "-I", "-c", "import sys; sys.path.insert(0, %r); import cd_burn" % os.path.join(home, "scripts/dolphin")], capture_output=True, text=True, env=env)
ok(r2.returncode == 0, "cd_burn s'importe depuis le dossier installé" + ("" if r2.returncode == 0 else " : " + r2.stderr[-200:]))
ok(r.returncode == 0, "cd_rip s'importe depuis le dossier installé" + ("" if r.returncode == 0 else " : " + r.stderr[-200:]))
sh("uninstall_cd_rip; cleanup_commun")
ok(not existe(SC + "cd_rip.py") and not existe(SC + "cd_burn.py") and not existe(".local/share/applications/dolphin-cd-burn.desktop") and not existe(SOL) and not existe(APP), "cd_rip désinstallé : scripts, action et menus retirés (gravure comprise)")
ok(re.search(r"MENU_FEATURES=\([^)]*\bcd_rip\b", texte) is not None and re.search(r"^cd_rip\t", texte, re.M), "cd_rip : dans MENU_FEATURES et le catalogue")
