"""Fenêtre « Ce qui change » : une seule fois après une mise à jour, jamais pour une première utilisation."""
import os, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ICI = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(ICI, "..", "..", "scripts"); sys.path.insert(0, S)
os.environ["HOME"] = tempfile.mkdtemp()
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
import nouveautes as n
H = os.environ["HOME"]
n.FICHIER_VU = H + "/.config/dolphin-scripts/nouveautes-vues.txt"; n.TEMOIN = H + "/.cache/dolphin-scripts/plantage.log"
ok(not n.deja_utilise(), "compte neuf : éditeur jamais lancé")
ok(not n.a_montrer(False), "première utilisation : pas d'annonce")
ok(not n.a_montrer(True), "… et l'annonce est notée comme vue (elle ne reviendra pas)")
os.remove(n.FICHIER_VU)
os.makedirs(os.path.dirname(n.TEMOIN)); open(n.TEMOIN, "w").close()
ok(n.deja_utilise(), "lancement précédent détecté (témoin du démarrage)")
ok(n.a_montrer(True), "mise à jour : l'annonce est à montrer")
from PyQt6.QtWidgets import QApplication, QDialog, QLabel, QPushButton
app = QApplication([])
vues = []
QDialog.exec = lambda self: vues.append(self) or 1
n.au_demarrage(True); n.au_demarrage(True)
ok(len(vues) == 1, "montrée une seule fois")
textes = " ".join(l.text() for l in vues[0].findChildren(QLabel))
ok(all(l in textes for l in n.ANNONCE["lignes"]), "les lignes de l'annonce sont affichées")
ok(any(not l.pixmap().isNull() and l.pixmap().width() > 200 for l in vues[0].findChildren(QLabel)), "capture affichée")
b = [b for b in vues[0].findChildren(QPushButton) if b.text() == "Compris"]
ok(bool(b) and b[0].toolTip(), "bouton « Compris » avec info-bulle")
ok(not vues[0].windowIcon().isNull() or not any(os.path.isfile(p) for p in n.LOGOS), "logo sur la fenêtre")
sauve = n.ANNONCE; n.ANNONCE = None
ok(not n.a_montrer(True), "sans annonce (ANNONCE = None) : rien")
n.ANNONCE = dict(sauve, id="autre")
ok(n.a_montrer(True), "nouvelle annonce (nouvel identifiant) : montrée à son tour")
n.ANNONCE = sauve
for f in ("nouveautes.png", "nouveautes_en.png"):
    ok(os.path.isfile(os.path.join(S, f)), f + " présent")
import i18n_en
ok(all(l in i18n_en.CATALOGUE for l in n.ANNONCE["lignes"] + ["Ce qui change", "Ce qui change dans l'éditeur", "Compris"]), "traduction anglaise")
src = open(os.path.join(S, "pdf_page_picker.py"), encoding="utf-8").read()
ok(src.index("nouveautes.deja_utilise()") < src.index("signalement.demarrer_surveillance()"), "témoin lu avant que le lancement crée le sien")
inst = os.path.join(ICI, "..", "..", "install.sh")
if os.path.isfile(inst):
    t = open(inst, encoding="utf-8").read()
    ok(t.count('cp "$SCRIPT_DIR/scripts/nouveautes.png" "$SCRIPT_DIR/scripts/nouveautes_en.png"') >= 2 and "dolphin/nouveautes_en.png" in t,
       "captures installées (installation et mise à jour) et retirées à la désinstallation")
os._exit(0)
