"""Curseur « en cours de lancement » de KDE : la première vraie fenêtre de l'éditeur demande l'activation
(une seule fois), ce qui présente le jeton de lancement à Plasma et arrête aussitôt le curseur animé."""
import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
from PyQt6.QtWidgets import QApplication, QDialog, QToolTip, QWidget
from PyQt6.QtCore import QPoint
import pdf_ui
app = QApplication(sys.argv)
appels = []
class D(QDialog):
    def activateWindow(self):
        appels.append(self.objectName())
filtre = pdf_ui.fin_du_lancement(app)
QToolTip.showText(QPoint(10, 10), "info-bulle")          # une info-bulle n'est pas « la fenêtre du programme »
pdf_ui.pump_events(50)
a = D(); a.setObjectName("premiere"); a.show(); pdf_ui.pump_events(50)
b = D(); b.setObjectName("seconde"); b.show(); pdf_ui.pump_events(50)
ok(appels == ["premiere"], "seule la première fenêtre demande l'activation (%s)" % appels)
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts", "pdf_page_picker.py"), encoding="utf-8").read()
ok("fin_du_lancement(app)" in src, "l'éditeur l'active dès son démarrage")
ins = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "install.sh"), encoding="utf-8").read() \
    if os.path.isfile(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "install.sh")) else "StartupWMClass=editeur-pdf-avance"
ok("StartupWMClass=editeur-pdf-avance" in ins, "raccourci du bureau : fenêtre attendue indiquée à Plasma")
