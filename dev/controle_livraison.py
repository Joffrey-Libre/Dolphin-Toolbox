#!/usr/bin/env python3
"""Contrôle avant livraison de la Boîte à outils Dolphin.

Usage :  python3 dev/controle_livraison.py [--zip fichier.zip] [--precedent dossier_version_precedente]

Vérifie ce qui peut l'être par script (le reste est listé à la fin, pour ne rien oublier) :
  - le numéro de version est le même partout (install.sh, éditeur, CHANGELOG) ;
  - le CHANGELOG a une entrée pour cette version, en français puis en anglais ;
  - les scripts shell et Python sont syntaxiquement corrects ;
  - le zip : dossier racine nommé comme la version, empreinte .sha256 correcte, aucun fichier parasite ;
  - (option) la liste des fichiers changés depuis la version précédente ;
  - (option) aucun mot de la liste personnelle des mots interdits dans les fichiers publiés.
    Cette liste n'est PAS dans le dépôt : indiquez son chemin avec la variable DOLPHIN_MOTS_INTERDITS
    (un mot par ligne, comparaison sans tenir compte des majuscules).
Code de sortie : 0 si tout est bon, 1 sinon.
"""
import argparse, ast, hashlib, os, re, subprocess, sys, zipfile

RACINE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
problemes = []


def ok(cond, texte):
    print(("OK    " if cond else "ÉCHEC ") + texte)
    if not cond:
        problemes.append(texte)
    return cond


def lire(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return f.read()


def fichiers_publies():
    for dossier, dirs, noms in os.walk(RACINE):
        dirs[:] = [d for d in dirs if d not in ("__pycache__", ".git")]
        for n in noms:
            if n.endswith((".py", ".sh", ".md", ".desktop", ".txt", ".json", ".html", ".sha256")) or n in ("install.sh", "LICENSE"):
                yield os.path.join(dossier, n)


# --- 1. Version
m = re.search(r"^# VERSION (\S+)", lire("install.sh"), re.M)
version = m.group(1) if m else None
ok(bool(version), f"install.sh : en-tête de version trouvé ({version})")
m2 = re.search(r'APP_VERSION\s*=\s*"([^"]+)"', lire("scripts/pdf_ui.py"))
ok(bool(m2) and m2.group(1) == version, f"éditeur (pdf_ui.py) : même version ({m2.group(1) if m2 else '?'})")
chg = lire("CHANGELOG.md")
m3 = re.search(r"^## (\S+)", chg, re.M)
ok(bool(m3) and m3.group(1) == version, f"CHANGELOG : première entrée = {m3.group(1) if m3 else '?'}")
if m3:
    bloc = chg.split("## ", 2)[1] if chg.startswith("#") else ""
    lignes = [l for l in re.split(r"\n## ", chg)[1].splitlines()[1:] if l.startswith("- ")]
    ok(len(lignes) >= 2 and len(lignes) % 2 == 0, f"CHANGELOG : lignes en paires français / anglais ({len(lignes)} lignes)")
    ok(sum(len(l) for l in lignes) < 900, "CHANGELOG : notes courtes")

# --- 2. Syntaxe
for dossier, dirs, noms in os.walk(RACINE):
    dirs[:] = [d for d in dirs if d not in ("__pycache__", ".git")]
    for n in noms:
        chemin = os.path.join(dossier, n); rel = os.path.relpath(chemin, RACINE)
        if n.endswith(".py"):
            try:
                ast.parse(open(chemin, encoding="utf-8").read())
            except SyntaxError as e:
                ok(False, f"syntaxe Python : {rel} ({e})")
        elif n.endswith(".sh") or n == "install.sh":
            r = subprocess.run(["bash", "-n", chemin], capture_output=True, text=True)
            if r.returncode != 0:
                ok(False, f"syntaxe shell : {rel} ({r.stderr.strip()[:120]})")
ok(not [p for p in problemes if p.startswith("syntaxe")], "syntaxe : tous les scripts Python et shell se lisent")

# --- 3. Mots interdits (liste personnelle, hors dépôt)
liste = os.environ.get("DOLPHIN_MOTS_INTERDITS")
if liste and os.path.isfile(liste):
    mots = [l.strip().lower() for l in open(liste, encoding="utf-8") if l.strip()]
    trouves = []
    for chemin in fichiers_publies():
        if os.path.relpath(chemin, RACINE).startswith("tests/"):
            continue
        t = open(chemin, encoding="utf-8", errors="ignore").read().lower()
        trouves += [f"{os.path.relpath(chemin, RACINE)} : « {w} »" for w in mots if w in t]
    ok(not trouves, "mots interdits : aucun dans les fichiers publiés" + ("" if not trouves else " → " + "; ".join(trouves[:5])))
else:
    print("PASSÉ mots interdits : DOLPHIN_MOTS_INTERDITS non renseigné")

# --- 4. Zip
ap = argparse.ArgumentParser()
ap.add_argument("--zip"); ap.add_argument("--precedent")
args = ap.parse_args()
if args.zip:
    nom = os.path.basename(args.zip)
    attendu = f"Boite-a-outils-Dolphin-{version}"
    ok(nom == attendu + ".zip", f"zip : nom du fichier = {attendu}.zip")
    with zipfile.ZipFile(args.zip) as z:
        noms = z.namelist()
        racines = {n.split("/")[0] for n in noms}
        ok(racines == {attendu}, f"zip : un seul dossier racine, nommé {attendu} (trouvé : {sorted(racines)})")
        ok(not [n for n in noms if "__pycache__" in n or n.endswith((".pyc", "~", ".swp"))], "zip : aucun fichier parasite (cache, sauvegardes)")
        ok(f"{attendu}/install.sh" in noms and f"{attendu}/scripts/pdf_ui.py" in noms, "zip : install.sh et l'éditeur présents")
        info = z.getinfo(f"{attendu}/install.sh")
        ok((info.external_attr >> 16) & 0o111 != 0, "zip : install.sh est exécutable")
    sha = args.zip + ".sha256"
    if ok(os.path.isfile(sha), "zip : fichier .sha256 présent (obligatoire pour la mise à jour)"):
        ligne = open(sha, encoding="utf-8").read().split()
        vrai = hashlib.sha256(open(args.zip, "rb").read()).hexdigest()
        ok(bool(ligne) and ligne[0].lower() == vrai, "zip : l'empreinte .sha256 correspond au zip")
        ok(len(ligne) > 1 and ligne[1] == nom, "zip : le fichier .sha256 cite le bon nom de zip")

# --- 5. Différences avec la version précédente
if args.precedent:
    r = subprocess.run(["diff", "-rq", "-x", "__pycache__", args.precedent, RACINE], capture_output=True, text=True)
    print("\nFichiers changés depuis la version précédente :")
    for l in r.stdout.splitlines():
        print("  " + l.replace(args.precedent, "<précédente>").replace(RACINE, "<nouvelle>"))
    print("  → vérifiez que chaque ligne correspond à une note du CHANGELOG et à une ligne « Textes : … » de la livraison.")

# --- 6. Ce qu'un script ne peut pas vérifier
print("""
À vérifier à la main (non contrôlable par script) :
  - vos essais de la version sur votre machine ;
  - les retours lus sur les forums depuis la dernière version ;
  - le carnet : points à reporter ou à traiter ;
  - les captures d'écran : pages fictives uniquement, jamais de vrais documents ;
  - les textes publiés : prénom seulement, vouvoiement dans les fenêtres, notes de version courtes.""")
print("\nRésultat :", "tout est bon." if not problemes else f"{len(problemes)} problème(s).")
sys.exit(1 if problemes else 0)
