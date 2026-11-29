"""Assemble scripts/i18n_en.py à partir de tools/traductions/fr_NN.json (textes) et en_NN.json (traductions, même ordre).
Une traduction vide = texte volontairement non traduit (clé interne). Vérifie que les parties variables ({}, %s, %d)
sont les mêmes des deux côtés. Usage : python3 tools/construire_catalogue.py"""
import glob, json, os, re, sys
ICI = os.path.dirname(os.path.abspath(__file__))
PH = re.compile(r"\{\}|%[sd]")
cat, erreurs = {}, 0
for ff in sorted(glob.glob(os.path.join(ICI, "traductions", "fr_*.json"))):
    nn = os.path.basename(ff)[3:-5]
    fr = list(json.load(open(ff, encoding="utf-8")))
    en = json.load(open(os.path.join(ICI, "traductions", f"en_{nn}.json"), encoding="utf-8"))
    if len(fr) != len(en):
        print(f"ERREUR bloc {nn} : {len(fr)} textes, {len(en)} traductions"); erreurs += 1; continue
    for a, b in zip(fr, en):
        if not b:
            continue
        if PH.findall(a) != PH.findall(b):
            print(f"ERREUR bloc {nn} : parties variables différentes : {a[:60]!r} -> {b[:60]!r}"); erreurs += 1; continue
        cat[a] = b
out = os.path.join(ICI, "..", "scripts", "i18n_en.py")
with open(out, "w", encoding="utf-8") as fh:
    fh.write('"""Catalogue français → anglais (voir i18n.py). Généré par tools/construire_catalogue.py : ne pas modifier à la main.\n« {} », « %s », « %d » = parties variables."""\nCATALOGUE = {\n')
    for k, v in cat.items():
        fh.write(f"    {k!r}: {v!r},\n")
    fh.write("}\n")
print(len(cat), "textes ;", erreurs, "erreur(s)")
sys.exit(1 if erreurs else 0)
