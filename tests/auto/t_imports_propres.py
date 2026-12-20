"""Les gros fichiers de l'éditeur ne gardent plus d'imports inutilisés (liste recopiée à chaque découpage), et rien n'est
appelé sans être défini. Les imports « sondes » placés dans un try (PyMuPDF, QtSvg, QtPrintSupport) sont permis."""
import os
import subprocess
import sys
SCRIPTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts")
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
FILES = ["pdf_page_picker", "pdf_viewer", "pdf_dialogs", "pdf_finish", "pdf_scan_ui", "pdf_print_ui", "pdf_calib_ui", "pdf_create", "pdf_import", "pdf_accounts", "file_rights", "file_crypt", "cd_rip", "cd_burn"]
SONDES = ("pymupdf", "fitz", "QtSvg.QSvgRenderer", "QtPrintSupport.QPrinter", "QtGui.QFont")
# Pyflakes est un PRÉREQUIS de ce test : absent, il échoue franchement au lieu d'afficher des OK sans rien avoir analysé.
dispo = subprocess.run([sys.executable, "-c", "import pyflakes"], capture_output=True).returncode == 0
ok(dispo, "Pyflakes est installé (prérequis de ce test ; sinon : python3 -m pip install --break-system-packages pyflakes)")
for f in FILES if dispo else []:
    res = subprocess.run([sys.executable, "-m", "pyflakes", os.path.join(SCRIPTS, f + ".py")], capture_output=True, text=True)
    out = res.stdout
    ok(res.returncode in (0, 1) and not res.stderr.strip(), f"{f} : l'analyse s'est bien exécutée (code {res.returncode})")
    bad = [l for l in out.splitlines() if "imported but unused" in l and not any(s in l for s in SONDES)]
    undefined = [l for l in out.splitlines() if "undefined name" in l]
    ok(not bad, f"{f} : aucun import inutilisé" + (f" ({len(bad)} : {bad[0][-70:]})" if bad else ""))
    ok(not undefined, f"{f} : aucun nom indéfini" + (f" ({undefined[:2]})" if undefined else ""))
