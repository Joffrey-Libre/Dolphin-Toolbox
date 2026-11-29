import os, sys, stat, tempfile, traceback
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
# Changement de droits de bout en bout : clic sur « Appliquer », confirmation, bilan (aucun plantage).
erreurs = []
sys.excepthook = lambda *a: erreurs.append("".join(traceback.format_exception(*a)))
from PyQt6.QtWidgets import QApplication, QPushButton, QMessageBox
from PyQt6.QtCore import QTimer
app = QApplication.instance() or QApplication(sys.argv)
import file_rights as fr
d = tempfile.mkdtemp(); f = os.path.join(d, "x.pdf"); open(f, "w").write("x"); os.chmod(f, 0o644)
boites = []
def _clic(nom):
    def f():
        for w in app.topLevelWidgets():
            if isinstance(w, QMessageBox) and w.isVisible():
                for b in w.buttons():
                    if b.text().startswith(nom): b.click(); return
    return f
QTimer.singleShot(150, _clic("Je comprends")); ok(fr.confirmer_zone_systeme(None, "/etc/passwd") is True, "zone système : « Je comprends le risque » continue")
QTimer.singleShot(150, _clic("Annuler")); ok(fr.confirmer_zone_systeme(None, "/etc/passwd") is False, "zone système : « Annuler » arrête")
def _entree():
    for w in app.topLevelWidgets():
        if isinstance(w, QMessageBox) and w.isVisible(): w.defaultButton().click(); return
QTimer.singleShot(150, _entree); ok(fr.confirmer_zone_systeme(None, "/etc/passwd") is False, "zone système : la touche Entrée (choix par défaut) annule")
def tick():
    for w in app.topLevelWidgets():
        if not w.isVisible(): continue
        if isinstance(w, QMessageBox):
            if getattr(w, '_vu', False): continue
            w._vu = True
            boites.append((w.windowTitle(), w.text() + w.informativeText()))
            oui = [b for b in w.buttons() if b.text().replace("&", "").startswith(("Oui", "Yes"))]
            QTimer.singleShot(0, (oui or w.buttons())[0].click); return
        if w.windowTitle().startswith("Droits"):
            for b in w.findChildren(QPushButton):
                if b.text() == "Privé (moi seul)" and not getattr(w, "_pose", False):
                    w._pose = True; QTimer.singleShot(0, b.click); return
            for b in w.findChildren(QPushButton):
                if b.text().startswith("Appliquer") and getattr(w, "_pose", False) and not getattr(w, "_ok", False):
                    w._ok = True; QTimer.singleShot(0, b.click); return
            if getattr(w, "_ok", False) and any("appliqué" in t[1] for t in boites): w.close()
t = QTimer(); t.timeout.connect(tick); t.start(150)
QTimer.singleShot(8000, lambda: (print("TIMEOUT", boites, erreurs), sys.stdout.flush(), os._exit(9)))
fr.main([f])
ok(not erreurs, "aucune exception pendant l'application des droits" + ("" if not erreurs else " : " + erreurs[0][-200:]))
ok(stat.S_IMODE(os.stat(f).st_mode) == 0o600, "les droits ont bien été modifiés (600)")
ok(any("bien été appliqué" in t[1] for t in boites), "fenêtre de bilan « bien été appliqué » affichée")
sys.stdout.flush(); os._exit(0)
