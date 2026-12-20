"""Le bouton qui ferme l'éditeur s'appelle « Quitter » (et non « Annuler », qui laissait croire à une annulation)."""
import os, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(ICI, "..", "..", "scripts")); os.environ["HOME"] = tempfile.mkdtemp()
from PyQt6.QtWidgets import QApplication, QPushButton
app = QApplication([]); import pdf_page_picker as m
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
w = m.PdfPagePickerWindow(None, []); w.pdf_path = "/tmp/x.pdf"; w.work_dir_obj = tempfile.TemporaryDirectory(); w.build_ui()
textes = [b.text() for b in w.findChildren(QPushButton)]
ok("Quitter" in textes, "bouton « Quitter » présent")
b = [b for b in w.findChildren(QPushButton) if b.text() == "Quitter"]
ok(bool(b) and "Quitte l'éditeur" in b[0].toolTip(), "info-bulle : quitte l'éditeur")
ok(not any(b.text() == "Annuler" and "Quitte" in b.toolTip() for b in w.findChildren(QPushButton)), "plus de bouton « Annuler » qui quitte (celui qui reste défait la dernière action)")
import i18n_en
ok(i18n_en.CATALOGUE.get("Quitter") == "Quit", "traduction anglaise")
os._exit(0)
