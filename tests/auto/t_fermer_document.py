"""« Fermer le document » (Ctrl+W) : la grille se vide sur place, sans quitter ni rouvrir l'éditeur ; question seulement s'il y a
du travail non enregistré ; « Non, continuer » ne touche à rien. LibreOffice trouvé aussi dans /opt (paquets du site officiel)."""
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["HOME"] = tempfile.mkdtemp()
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(ICI, "..", "..", "scripts"))
from PyQt6.QtWidgets import QApplication, QMessageBox
app = QApplication([]); import pdf_page_picker as m
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
d = tempfile.mkdtemp()
w = m.PdfPagePickerWindow(None, []); w.pdf_path = os.path.join(d, "facture.pdf"); w.work_dir_obj = tempfile.TemporaryDirectory(); w.build_ui()
w.page_entries = {1: {"page": 1}}; w.grid_order = [1]; w.mark_saved()
questions = []
QMessageBox.exec = lambda self: questions.append(self.windowTitle())   # aucun bouton choisi = « Non, continuer »
w.has_unsaved_work = lambda: True
w.close_document()
ok(questions == ["Fermer sans enregistrer ?"] and w.grid_order == [1] and w.pdf_path.endswith("facture.pdf"),
   "travail non enregistré : question posée, « Non, continuer » ne touche à rien")
fermee = []; m.QDialog.reject = lambda self: fermee.append(1)
w.has_unsaved_work = lambda: False; questions.clear()
w.close_document()
ok(not questions and not fermee and w.grid_order == [] and not w.page_entries, "rien à perdre : grille vidée sur place, sans question, fenêtre gardée")
ok(w.pdf_path == os.path.join(d, m.NOM_DEFAUT + ".pdf") and w._auto_name, "nouveau document sans nom, dans le dossier du document fermé")
src = open(os.path.join(ICI, "..", "..", "scripts", "pdf_page_picker.py"), encoding="utf-8").read()
ok("execv" not in src and "--document-vide" not in src, "plus aucune relance de l'éditeur")
ok('QKeySequence("Ctrl+W"), self, activated=self.close_document' in src, "raccourci Ctrl+W")
import office
r = tempfile.mkdtemp()
def exe(p):
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write("#!/bin/sh\n"); os.chmod(p, 0o755)
exe(r + "/opt/libreoffice24.8/program/soffice"); exe(r + "/opt/libreoffice25.8/program/soffice")
vide = tempfile.mkdtemp()
ok(office.chemin_libreoffice(path=vide, racine=r) == r + "/opt/libreoffice25.8/program/soffice", "LibreOffice du site officiel trouvé dans /opt (version la plus récente)")
os._exit(0)
