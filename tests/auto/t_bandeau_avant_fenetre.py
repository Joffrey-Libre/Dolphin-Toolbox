"""Signalement (Zorin, 0.1.14) : la réponse « mise à jour disponible » arrivait pendant la question de départ, avant que la
fenêtre soit construite → AttributeError '_main_layout'. Le bandeau doit attendre que l'éditeur soit à l'écran."""
import os, sys, tempfile, time
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["HOME"] = tempfile.mkdtemp()
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(ICI, "..", "..", "scripts"))
from PyQt6.QtWidgets import QApplication
app = QApplication([]); import pdf_page_picker as m, miseajour
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
miseajour.actif = lambda: True
miseajour.verifier = lambda v: ("9.9.9", "")
miseajour.bandeau_a_afficher = lambda v: True
erreurs = []
sys.excepthook = lambda *a: erreurs.append(a)
w = m.PdfPagePickerWindow(None, [])
src = open(m.__file__, encoding="utf-8").read()
debut = time.time()
w.start_update_check()
while time.time() - debut < 4:
    app.processEvents(); time.sleep(0.05)
ok(not erreurs and getattr(w, "update_banner", None) is None, "réponse arrivée avant la fenêtre : aucune erreur, bandeau en attente")
w.pdf_path = os.path.join(tempfile.mkdtemp(), "a.pdf"); w.work_dir_obj = tempfile.TemporaryDirectory(); w.build_ui()
debut = time.time()
while time.time() - debut < 3:
    app.processEvents(); time.sleep(0.05)
ok(not erreurs and getattr(w, "update_banner", None) is not None, "fenêtre construite : le bandeau s'affiche")
ok('getattr(self, "_main_layout", None) is None' in src, "le bandeau attend que la fenêtre soit construite")
os._exit(0)
