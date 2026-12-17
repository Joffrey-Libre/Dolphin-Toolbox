"""qtdialog : remplaçant de kdialog (fenêtres Qt) pour les scripts, sans KDE."""
import os, sys, io, contextlib
os.environ["QT_QPA_PLATFORM"] = "offscreen"
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(ICI, "..", "..", "scripts"))
from PyQt6.QtWidgets import QApplication, QDialog, QDialogButtonBox, QRadioButton, QLabel
app = QApplication([])
import qtdialog as q
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)

t, a, p = q.analyser(["--title", "Conversion", "--radiolist", "Texte", "a", "A", "on", "b", "B", "off"])
ok(t == "Conversion" and a == "radiolist" and p[0] == "Texte" and len(p) == 7, "analyse de la ligne de commande")
ok(q.texte("un\\ndeux") == "un\ndeux", "« \\n » devient un saut de ligne")

vus = []
def faux_exec(reponse, action=None):
    def ex(self):
        vus.append(self)
        if action: action(self)
        return QDialog.DialogCode.Accepted if reponse else QDialog.DialogCode.Rejected
    return ex

def lancer(args, reponse, action=None):
    QDialog.exec = faux_exec(reponse, action); vus.clear(); sortie = io.StringIO()
    with contextlib.redirect_stdout(sortie):
        code = q.main(args)
    return code, sortie.getvalue().strip()

c, s = lancer(["--title", "T", "--yesno", "Continuer ?"], True); ok(c == 0, "oui : code 0")
c, s = lancer(["--title", "T", "--yesno", "Continuer ?"], False); ok(c == 1, "non : code 1")
c, s = lancer(["--radiolist", "Comment ?", "layout", "Mise en page", "on", "plain", "Texte simple", "off"], True)
ok(c == 0 and s == "layout", f"liste de choix : le tag coché est écrit ({s})")
def choisir_deuxieme(d):
    [r for r in d.findChildren(QRadioButton)][1].setChecked(True)
c, s = lancer(["--radiolist", "Comment ?", "layout", "Mise en page", "on", "plain", "Texte simple", "off"], True, choisir_deuxieme)
ok(c == 0 and s == "plain", f"liste de choix : le deuxième choix est rendu ({s})")
c, s = lancer(["--radiolist", "Comment ?", "layout", "Mise en page", "on", "plain", "Texte simple", "off"], False)
ok(c == 1 and s == "", "liste de choix : annuler = code 1 et rien d'écrit")
c, s = lancer(["--radiolist", "Comment ?", "a", "A", "off", "b", "B", "off"], True)
ok(c == 0 and s == "a", "aucun choix coché : le premier est pris")
c, s = lancer(["--error", "Échec\\nDétail"], True); ok(c == 0 and any("Échec\nDétail" in l.text() for l in vus[0].findChildren(QLabel)), "erreur : texte affiché, code 0")
c, s = lancer(["--sorry", "Rien à faire"], True); ok(c == 0, "« désolé » : code 0")
c, s = lancer(["--title", "Fini", "--passivepopup", "Document créé", "5"], True); ok(c == 0, "bulle : code 0")
c, s = lancer(["--msgbox", "Patientez"], True); ok(c == 0 and vus[0].windowTitle() == "Boîte à outils Dolphin", "titre par défaut : Boîte à outils Dolphin")
ok(not vus[0].windowIcon().isNull(), "le logo de la Boîte à outils Dolphin est sur la fenêtre")
c, s = lancer(["--bidon"], True); ok(c == 2, "appel invalide : code 2")
c, s = lancer(["--radiolist", "x", "a", "A"], True); ok(c == 2, "liste de choix mal formée : code 2")
ok("fff9c4" in app.styleSheet(), "info-bulles jaunes, police noire/sombre")
print("fin")
