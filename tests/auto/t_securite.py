"""0.13.204 : journaux sans lien piégé, mise à jour vérifiée par empreinte SHA-256 (obligatoire depuis la 0.13.211), plus d'eval."""
import hashlib, os, shutil, subprocess, sys, tempfile, zipfile
ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.abspath(os.path.join(ICI, "..", ".."))
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
ok("eval " not in open(os.path.join(RACINE, "scripts", "merge_pdf.sh"), encoding="utf-8").read().replace("# eval", ""), "merge_pdf.sh : plus d'eval")
for n in ("copy_missing.sh", "export_pdf.sh", "format_removable.sh"):
    t = open(os.path.join(RACINE, "scripts", n), encoding="utf-8").read()
    ok("-$$.log" not in t, n + " : plus de nom de journal prévisible (PID)")
if not os.path.isfile(os.path.join(RACINE, "install.sh")):
    sys.exit(0)                         # éditeur seul (AppImage) : pas d'installeur, la suite ne le concerne pas
src = open(os.path.join(RACINE, "install.sh"), encoding="utf-8").read()
# --- safe_log_file extraite de install.sh
a = src.index("safe_log_file() {"); b = src.index("\n}\n", a) + 3
d = tempfile.mkdtemp()
def sl(chemin):
    r = subprocess.run(["bash", "-c", src[a:b] + '\nsafe_log_file "$1"', "x", chemin], capture_output=True, text=True)
    return r.stdout
victime = d + "/victime.txt"; open(victime, "w").write("précieux")
lien = d + "/j.log"; os.symlink(victime, lien)
p = sl(lien); open(p, "a").write("x\n")
ok(open(victime).read() == "précieux", "journal : le lien piégé n'écrase pas le fichier visé")
ok(p == lien and not os.path.islink(lien) and os.path.isfile(lien), "journal : le lien est remplacé par un vrai fichier")
q = d + "/neuf.log"; ok(sl(q) == q and os.path.isfile(q), "journal : création normale")
open(q, "w").write("ancien"); ok(sl(q) == q and open(q).read() == "", "journal : fichier à nous réutilisé et vidé")
# --- mise à jour : faux curl / faux kdialog / faux dépôt
bin_ = d + "/bin"; os.makedirs(bin_)
srv = d + "/srv"; os.makedirs(srv)
open(bin_ + "/kdialog", "w").write('#!/bin/sh\necho "KDIALOG $*" >> "$TESTLOG"\nexit 0\n'); os.chmod(bin_ + "/kdialog", 0o755)
open(bin_ + "/curl", "w").write('''#!/bin/bash
out=""; url=""; fin=""
while [ $# -gt 0 ]; do case "$1" in -w) fin=1; shift 2;; -o) out="$2"; shift 2;; -*) shift;; *) url="$1"; shift;; esac; done
echo "CURL $url" >> "$TESTLOG"
f="$SRV/$(echo "$url" | sed 's#^https://##; s#/#_#g')"
[ -f "$f" ] || exit 22
[ -n "$fin" ] && printf %s "$url"
cp "$f" "$out"
''')
os.chmod(bin_ + "/curl", 0o755)
def faire_zip(chemin, racine="Boite-a-outils-Dolphin-0.13.204"):
    with zipfile.ZipFile(chemin, "w") as z:
        z.writestr(racine + "/install.sh", '#!/bin/bash\necho "INSTALLEUR-NOUVEAU $DOLPHIN_MAJ_SIMPLE" >> "$TESTLOG"\n')
def essai(avec_sha, sha_ok=True, avec_asset=True, ref="v0.13.204", empreinte_texte=None):
    shutil.rmtree(srv); os.makedirs(srv)
    log = d + "/log.txt"; open(log, "w").close()
    z = d + "/asset.zip"; faire_zip(z)
    nom = "Boite-a-outils-Dolphin-0.13.204.zip"
    base = "github.com_Joffrey-Libre_Dolphin-Toolbox_releases_download_v0.13.204_"
    if avec_asset:
        shutil.copy(z, srv + "/" + base + nom)
        if avec_sha:
            h = hashlib.sha256(open(z, "rb").read()).hexdigest()
            texte = empreinte_texte if empreinte_texte is not None else (h if sha_ok else "0" * 64)
            open(srv + "/" + base + nom + ".sha256", "w").write(texte + "  " + nom + "\n")
    else:
        shutil.copy(z, srv + "/api.github.com_repos_Joffrey-Libre_Dolphin-Toolbox_zipball_v0.13.204")
    env = dict(os.environ, PATH=bin_ + ":" + os.environ["PATH"], TESTLOG=log, SRV=srv, HOME=d, DOLPHIN_LANG="fr")
    r = subprocess.run(["bash", os.path.join(RACINE, "install.sh"), "--mise-a-jour", ref], capture_output=True, text=True, env=env, timeout=120)
    return r.returncode, open(log).read()
rc, lg = essai(True, True); ok(rc == 0 and "INSTALLEUR-NOUVEAU 1" in lg, "mise à jour : empreinte correcte → installeur lancé")
rc, lg = essai(True, False); ok(rc == 1 and "INSTALLEUR-NOUVEAU" not in lg and "empreinte" in lg, "mise à jour : empreinte fausse → refusée, rien n'est lancé")
rc, lg = essai(False, True); ok(rc == 1 and "INSTALLEUR-NOUVEAU" not in lg and "empreinte" in lg, "mise à jour : pas d'empreinte publiée → refusée, rien n'est lancé (obligatoire depuis la 0.13.211)")
rc, lg = essai(False, True, avec_asset=False); ok(rc == 1 and "INSTALLEUR-NOUVEAU" not in lg and "zipball" not in lg, "mise à jour : plus de repli sur l'archive automatique, rien n'est lancé")
rc, lg = essai(True, True, empreinte_texte="pas-une-empreinte"); ok(rc == 1 and "INSTALLEUR-NOUVEAU" not in lg, "mise à jour : fichier d'empreinte illisible → refusée")
rc, lg = essai(True, True, empreinte_texte=hashlib.sha256(b"x").hexdigest().upper()); ok(rc == 1 and "INSTALLEUR-NOUVEAU" not in lg, "mise à jour : empreinte en majuscules d'un autre fichier → refusée")
rc, lg = essai(True, True, ref="v0.13.204;rm -rf x"); ok("INSTALLEUR-NOUVEAU" not in lg or "rm -rf" not in lg, "mise à jour : étiquette piégée jamais utilisée telle quelle")
