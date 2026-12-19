"""Le mode d'emploi (français et anglais) reprend bien la liste des raccourcis de l'éditeur (liste unique de pdf_dialogs.py)."""
import os, sys
ICI = os.path.dirname(os.path.abspath(__file__)); DOCS = os.path.join(ICI, "..", "..", "docs")
sys.path.insert(0, DOCS); sys.path.insert(0, os.path.join(ICI, "..", "..", "scripts"))
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
import contenu_guide
fr = contenu_guide._tables_raccourcis()
ok("Ctrl + W" in fr and "Imprimer la page affichée" in fr and fr.count("<table") >= 3, "guide français : tableaux des raccourcis présents et à jour")
if os.path.exists(os.path.join(DOCS, "contenu_guide_en.py")):
    import contenu_guide_en
    en = contenu_guide_en._tables_raccourcis()
    ok("Ctrl + W" in en and "Print the page shown" in en, "guide anglais : raccourcis traduits et à jour")
