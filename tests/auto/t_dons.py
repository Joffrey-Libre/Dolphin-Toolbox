"""Soutenir le projet : message affiché une seule fois (tout de suite après une mise à jour, à la 10e ouverture sinon)."""
import os, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ICI = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(ICI, "..", "..", "scripts"); sys.path.insert(0, S)
os.environ["HOME"] = tempfile.mkdtemp()
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
import dons, projet
ok(dons.a_montrer(True) and not any(dons.a_montrer(True) for _ in range(30)), "déjà utilisateur : une fois tout de suite, puis plus jamais")
os.remove(dons.FICHIER)
ok([dons.a_montrer(i > 0) for i in range(30)].index(True) == 9, "nouvel utilisateur : à la 10e ouverture")
ok(open(dons.FICHIER).read().strip() == "vu", "noté comme vu")
os.remove(dons.FICHIER); os.mkdir(dons.FICHIER)
ok(not dons.a_montrer(True), "rien ne peut être noté : pas de message (il reviendrait sans cesse)")
os.rmdir(dons.FICHIER)
page = projet.PAGE_DON; projet.PAGE_DON = ""
ok(not dons.a_montrer(True) and not os.path.exists(dons.FICHIER), "sans page de don : rien")
projet.PAGE_DON = page
from PyQt6.QtWidgets import QApplication, QLabel, QPushButton
from PyQt6.QtGui import QDesktopServices
app = QApplication([])
d = dons.fenetre()
ouverts = []; QDesktopServices.openUrl = staticmethod(lambda u: ouverts.append(u.toString()) or True)
[b for b in d.findChildren(QPushButton) if "PayPal" in b.text()][0].click()
ok(ouverts == [projet.lien_don("fr")], "le bouton ouvre la page de don")
ok(all(b.toolTip() for b in d.findChildren(QPushButton)), "info-bulle sur chaque bouton")
ok(any(not l.pixmap().isNull() and l.pixmap().width() == 196 for l in d.findChildren(QLabel)), "QR code affiché")
try:
    import cv2
    for l in ("fr", "en"):
        f = os.path.join(os.environ["HOME"], l + ".png"); dons.qr_code(l, 6).save(f)
        lu = cv2.QRCodeDetector().detectAndDecode(cv2.imread(f))[0]
        ok(lu.startswith(projet.PAGE_DON) and lu.endswith(projet.lien_don(l)[-5:]), "QR code lisible : " + l)
except ImportError:
    pass
os._exit(0)
