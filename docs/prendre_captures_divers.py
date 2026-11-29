#!/usr/bin/env python3
"""Captures du choix de langue, de la fenêtre « Signaler un problème » et de la fenêtre « Soutenir le projet » (rien de réel : liens et texte fictifs).
Usage : python3 prendre_captures_divers.py [dossier]. Nécessite PyQt6."""
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
ICI = os.path.dirname(os.path.abspath(__file__))
SORTIE = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(ICI, "captures")
os.environ["HOME"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(ICI), "scripts"))
from PyQt6.QtWidgets import QApplication, QDialog
from PyQt6.QtTest import QTest
app = QApplication([])
def photo(w, nom):
    w.show(); QTest.qWait(300); app.processEvents()
    w.grab().save(os.path.join(SORTIE, nom + ".png")); print("  capture :", nom, flush=True)
import install_langue
photo(install_langue.Choix(), "50-choix-langue")
import signalement
photo(signalement.creer_fenetre(None, "", "Exemple : le masquage de la page 2 n'a pas été appliqué."), "51-signaler-probleme")
import projet
projet.LIENS_DONS = [("Liberapay", "https://liberapay.com/exemple")]
import pdf_dialogs
QDialog.exec = lambda self: (photo(self, "52-soutenir-projet"), 0)[1]
pdf_dialogs.soutenir_projet(None)
