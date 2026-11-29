import os, re, sys
# Catalogue de l'installeur : une catégorie = un seul bloc ; chaque outil est présent partout où il doit l'être.
ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.join(ICI, "..", "..")
sys.path.insert(0, os.path.join(RACINE, "scripts"))
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
texte = open(os.path.join(RACINE, "install.sh"), encoding="utf-8").read()
m = re.search(r"CATALOG_EOF'?\n(.*?)\nCATALOG_EOF", texte, re.S); cat = m.group(1)
lignes = [l.split("\t") for l in cat.split("\n") if l.strip()]
groupes = [l[1] for l in lignes]
blocs = [g for i, g in enumerate(groupes) if i == 0 or g != groupes[i - 1]]
ok(len(blocs) == len(set(blocs)), "catalogue : chaque catégorie forme un seul bloc %s" % ("" if len(blocs) == len(set(blocs)) else blocs))
import install_choice as ic
tmp = os.path.join(os.environ.get("TMPDIR", "/tmp"), "cat_test.tsv")
open(tmp, "w", encoding="utf-8").write("a\tX\ti\tA\td\t-\toff\nb\tY\ti\tB\td\t-\toff\nc\tX\ti\tC\td\t-\toff\n")
r = ic.load_catalog(tmp); ok([i["id"] for i in r] == ["a", "c", "b"], "chargeur : une catégorie mal placée est regroupée")
open(tmp, "w", encoding="utf-8").write(cat); r = ic.load_catalog(tmp)
g = [i["group"] for i in r]; ok(len([1 for k, x in enumerate(g) if k == 0 or x != g[k - 1]]) == len(set(g)), "assistant : aucun titre de catégorie en double")
ids = [l[0] for l in lignes if l[6] != "uninstall"]
bloc = texte[texte.index("FONT_ENTRY=()"):][:4000]
for i in ids:
    if i in ("pdf_fonts",): continue
    ok(re.search(r"^\s+%s \"" % i, bloc, re.M) is not None, f"{i} : dans la liste de désinstallation")
for i in ids:
    if i in ("pdf_desktop_shortcut", "ai_assistant", "pdf_fonts", "cups_pdf", "convert_pdf_odt", "dolphin_convert", "pdf_page_picker", "ocr"):
        continue
    ok(re.search(r"^uninstall_%s\(\)" % i, texte, re.M) is not None, f"{i} : fonction de désinstallation")
    ok(re.search(r"^\s+%s\) echo " % i, texte, re.M) is not None or i in ("video", "audio", "checksum", "clean_filenames", "find_duplicates", "advanced_rename", "open_krename", "contact_sheet", "compare_folders", "format_removable", "resize"), f"{i} : paquets déclarés")
