"""AppImage : si Qt ne voit aucune imprimante (module d'impression absent), la liste reprend les files du système (lpstat),
avec la file par défaut choisie ; et la construction de l'AppImage garde le module d'impression de Qt."""
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["HOME"] = tempfile.mkdtemp()
ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ICI, "..", "..", "scripts"))
from PyQt6.QtWidgets import QApplication
app = QApplication([]); import pdf_print as pp
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
pp.real_queues = lambda: {"HP_LaserJet_1012": "hp:/usb/HP_LaserJet_1012?serial=X", "Bureau": "ipp://192.168.1.5/ipp/print"}
pp.default_queue = lambda: "HP_LaserJet_1012"
pp.queue_supports_duplex = lambda q: False
pp.PrintPanel._qt_names = lambda self: []
pan = pp.PrintPanel(None, 1, False, "t")
noms = [pan.printer_combo.itemData(i) for i in range(pan.printer_combo.count())]
ok(sorted(noms) == ["Bureau", "HP_LaserJet_1012"], "sans Qt : les deux files du système sont proposées")
ok(pan.current_queue() == "HP_LaserJet_1012", "sans Qt : la file par défaut du système est choisie")
ok("LaserJet 1012" in pan.printer_combo.currentText(), "nom lisible affiché")
c = os.path.join(ICI, "..", "..", "appimage", "construire_appimage.py")
if os.path.exists(c):
    ok('"printsupport"' in open(c, encoding="utf-8").read(), "construction de l'AppImage : module d'impression de Qt gardé")
import miseajour
miseajour._etat = lambda: {"notes": "- **BUG** : liste vide."}
ok(miseajour.nouveautes() == "- BUG : liste vide.", "fenêtre de mise à jour : le gras GitHub (**) n'apparaît pas en texte brut")
src = open(os.path.join(ICI, "..", "..", "scripts", "pdf_viewer.py"), encoding="utf-8").read()
ok('QKeySequence("Ctrl+P"), self, activated=self.print_page' in src, "visionneuse : Ctrl+P imprime la page affichée")
os._exit(0)
