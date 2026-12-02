#!/usr/bin/env python3
"""Capture du bandeau « nouvelle version disponible » de l'éditeur (document fictif, rien de réel, aucun accès au réseau).
Usage : python3 prendre_captures_maj.py [dossier]. Nécessite PyQt6."""
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
ICI = os.path.dirname(os.path.abspath(__file__))
SORTIE = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(ICI, "captures")
os.environ["HOME"] = tempfile.mkdtemp()
sys.path.insert(0, ICI); sys.path.insert(0, os.path.join(os.path.dirname(ICI), "scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
import documents_demo
app = QApplication([])
import pdf_page_picker as m
d = documents_demo.tout(tempfile.mkdtemp())
w = m.PdfPagePickerWindow(None, []); w.pdf_path = os.path.join(os.environ["HOME"], "Dossier-exemple.pdf"); w.work_dir_obj = tempfile.TemporaryDirectory()
w.build_ui(); w.resize(1280, 820); w.show(); QTest.qWait(300)
w.import_paths([d["Courrier.pdf"], d["Facture.pdf"]]); QTest.qWait(3000); app.processEvents()
w.show_update_banner("0.13.198"); QTest.qWait(300); app.processEvents()
img = w.grab(); haut = img.copy(0, 0, img.width(), 230)
haut.save(os.path.join(SORTIE, "53-bandeau-mise-a-jour.png")); print("  capture : 53-bandeau-mise-a-jour")
