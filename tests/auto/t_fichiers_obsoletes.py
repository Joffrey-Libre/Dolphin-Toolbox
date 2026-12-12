"""0.13.211 : la copie permanente retire les fichiers d'une version précédente qui n'existent plus, sans toucher au reste."""
import os, subprocess, tempfile
ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.abspath(os.path.join(ICI, "..", ".."))
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
src = open(os.path.join(RACINE, "install.sh"), encoding="utf-8").read()
a = src.index("FICHIERS_OBSOLETES_RETIRES=\"\"\nretirer_fichiers_obsoletes() {")
b = src.index("\n}\n", a) + 3
fonction = src[a:b]

def ecrire(chemin, texte="x"):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    open(chemin, "w").write(texte)

def lancer(script_dir, persist):
    code = fonction + '\nretirer_fichiers_obsoletes\nprintf "%s" "$FICHIERS_OBSOLETES_RETIRES"'
    r = subprocess.run(["bash", "-c", code], capture_output=True, text=True, env=dict(os.environ, SCRIPT_DIR=script_dir, PERSIST_DIR=persist))
    return r.returncode, r.stdout

d = tempfile.mkdtemp(); v1 = d + "/v1"; v2 = d + "/v2"; persist = d + "/persist"
for n in ("a.py", "b.py", "sous/c.py"):
    ecrire(f"{v1}/scripts/{n}"); ecrire(f"{persist}/scripts/{n}")
# --- première installation avec liste : rien n'est retiré, la liste est écrite
rc, sortie = lancer(v1, persist)
liste = open(persist + "/fichiers-installes.txt").read().split()
ok(rc == 0 and sortie == "" and liste == ["scripts/a.py", "scripts/b.py", "scripts/sous/c.py"], f"première liste écrite, rien retiré : {liste}")
# --- version suivante : b.py et sous/c.py disparaissent, d.py arrive ; un fichier à la personne et un lien restent
for n in ("a.py", "d.py"):
    ecrire(f"{v2}/scripts/{n}"); ecrire(f"{persist}/scripts/{n}")
ecrire(persist + "/scripts/perso.txt", "à la personne")
ecrire(d + "/hors.txt", "ne doit jamais être effacé")
rc, sortie = lancer(v2, persist)
ok(not os.path.exists(persist + "/scripts/b.py") and not os.path.exists(persist + "/scripts/sous/c.py"), "les fichiers disparus de la version sont retirés")
ok(sorted(sortie.split()) == ["scripts/b.py", "scripts/sous/c.py"], f"ils sont signalés pour le journal : {sortie.split()}")
ok(os.path.exists(persist + "/scripts/a.py") and os.path.exists(persist + "/scripts/d.py"), "les fichiers de la nouvelle version restent")
ok(open(persist + "/scripts/perso.txt").read() == "à la personne", "un fichier absent des listes n'est jamais touché")
ok(open(persist + "/fichiers-installes.txt").read().split() == ["scripts/a.py", "scripts/d.py"], "la liste est remplacée par celle de la nouvelle version")
# --- liste piégée : chemins hors scripts/, avec « .. », lien symbolique : rien d'autre n'est supprimé
os.symlink(d + "/hors.txt", persist + "/scripts/lien.py")
open(persist + "/fichiers-installes.txt", "w").write("scripts/lien.py\nscripts/../../hors.txt\ninstall.sh\n../hors.txt\n/etc/passwd\nscripts/a.py\n")
ecrire(persist + "/install.sh", "installeur")
rc, sortie = lancer(v2, persist)
ok(open(d + "/hors.txt").read() == "ne doit jamais être effacé" and os.path.islink(persist + "/scripts/lien.py"), "liste piégée : lien symbolique et chemins extérieurs ignorés")
ok(os.path.exists(persist + "/install.sh") and sortie == "", "liste piégée : seul scripts/ est concerné, rien retiré")
# --- dossier source illisible : on ne touche à rien
vide = d + "/vide"; os.makedirs(vide)
avant = open(persist + "/fichiers-installes.txt").read()
rc, sortie = lancer(vide, persist)
ok(rc == 0 and sortie == "" and open(persist + "/fichiers-installes.txt").read() == avant and os.path.exists(persist + "/scripts/a.py"), "source sans scripts/ : liste et fichiers inchangés")
# --- cohérence : l'appel suit la copie permanente et le journal de session le dit
ok(src.index("cp -rf \"$SCRIPT_DIR/scripts\" \"$PERSIST_DIR/\"\n    retirer_fichiers_obsoletes") > 0, "l'installeur appelle le nettoyage juste après la copie de scripts/")
ok("fichier obsolète retiré de la copie permanente" in src, "le journal de session mentionne chaque fichier retiré")
i = src.index('--yesno "Pour afficher l\'assistant d\'installation')
ok("Une fenêtre vous demande d'installer les composants Qt" in src[i - 700:i], "composants Qt : le terminal dit qu'une fenêtre attend une réponse, avant de l'ouvrir")
print("fin")
