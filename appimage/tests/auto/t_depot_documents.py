"""Documents du dépôt de l'Éditeur de PDF avancé : licence, sources des composants, README, sécurité, historique."""
import os, re, sys
ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.join(ICI, "..", "..")
sys.path.insert(0, os.path.join(RACINE, "scripts"))
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
lire = lambda n: open(os.path.join(RACINE, n), encoding="utf-8").read()
lic = lire("LICENSE")
ok("GNU GENERAL PUBLIC LICENSE" in lic and "Version 3, 29 June 2007" in lic and "END OF TERMS AND CONDITIONS" in lic and len(lic.splitlines()) == 674,
   "LICENSE : texte complet de la GPL version 3")
nt = lire("LICENCES-ET-SOURCES.md")
for c in ("Python", "PyQt6", "Qt ", "PyMuPDF", "pikepdf", "OCRmyPDF", "pypdfium2", "Pillow", "Ghostscript", "Poppler", "qpdf", "ImageMagick", "Tesseract", "Leptonica"):
    ok(nt.count(c) >= 2, f"LICENCES-ET-SOURCES : {c.strip()} listé en français et en anglais")
ok("Où trouver les sources" in nt and "Where to find the sources" in nt, "LICENCES-ET-SOURCES : offre de sources dans les deux langues")
for n in ("README.md", "README.en.md", "SECURITY.md", "CHANGELOG.md"):
    ok(os.path.isfile(os.path.join(RACINE, n)), f"{n} présent")
ok("LICENCES-ET-SOURCES.md" in lire("README.md") and "LICENCES-ET-SOURCES.md" in lire("README.en.md"), "les README renvoient aux licences des composants")
import projet
from pdf_ui import APP_VERSION
ok(projet.DEPOT_GITHUB == "Joffrey-Libre/Editeur-PDF-avance" and projet.NOM_PROJET == "Éditeur de PDF avancé", "signalements : dépôt et nom de l'éditeur (pas de la Boîte à outils)")
ch = lire("CHANGELOG.md")
m = re.search(r"^## (\d+\.\d+\.\d+)", ch, re.M)
ok(m is not None and m.group(1) == APP_VERSION, f"CHANGELOG : première entrée = version de l'éditeur ({APP_VERSION})")
ok(ch.split("## ", 2)[1].count("\n- ") % 2 == 0, "CHANGELOG : lignes par paires français / anglais")
