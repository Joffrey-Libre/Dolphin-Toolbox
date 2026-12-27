"""Fenêtre « Désinstaller… » de l'éditeur : commande à copier pour un paquet, un seul message de fin ; et contrôle du système au
lancement (processeur ou distribution trop anciens : message, l'éditeur ne démarre pas)."""
import os
import subprocess
import sys
import tempfile
ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.abspath(os.path.join(ICI, "..", ".."))
os.environ["HOME"] = tempfile.mkdtemp()
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["DOLPHIN_LANG"] = "fr"
sys.path.insert(0, os.path.join(RACINE, "scripts"))
from PyQt6.QtWidgets import QApplication, QCheckBox, QLabel, QLineEdit, QMessageBox, QPushButton
app = QApplication([])
import composants as c
import desinstallation as d
echecs = 0


def ok(vrai, nom):
    global echecs
    echecs += not vrai
    print("OK  " if vrai else "ÉCHEC", nom)


ok(d.commande_paquet("deb", "apt") == "sudo apt remove editeur-pdf-avance", "commande .deb")
ok(d.commande_paquet("rpm", "dnf") == "sudo dnf remove editeur-pdf-avance", "commande Fedora")
ok(d.commande_paquet("rpm", "urpmi") == 'su -c "urpme editeur-pdf-avance"', "commande Mageia")
ok(d.commande_paquet("rpm", "rpm-ostree").startswith("rpm-ostree uninstall"), "commande Fedora en lecture seule")
ok(d.commande_paquet("", "apt") == "", "AppImage : pas de commande")

vues = []          # une entrée par fenêtre montrée : textes, commande, boutons


def montrer(f, clic, cocher=()):
    for b in f.findChildren(QCheckBox):
        if any(m in b.text() for m in cocher):
            b.setChecked(True)
    vues.append({"texte": " ".join(x.text() for x in f.findChildren(QLabel)), "commande": [x.text() for x in f.findChildren(QLineEdit)],
                 "boutons": {b.text(): b for b in f.findChildren(QPushButton)}, "cases": [b.text() for b in f.findChildren(QCheckBox)]})
    copie = [b for t, b in vues[-1]["boutons"].items() if t == "Copier la commande"]
    if copie:
        copie[0].click()
        vues[-1]["copie"] = QApplication.clipboard().text()
    vues[-1]["actifs"] = {t: b.isEnabled() for t, b in vues[-1]["boutons"].items()}
    vues[-1]["boutons"][clic].click()
    return f.result()


def essai(paquet, clics, cocher=(), ajoutes=()):
    vues.clear()
    sorties = []
    suite = iter(clics)
    os.environ["EDITEUR_PAQUET"] = paquet
    c._exec = lambda f: montrer(f, next(suite), cocher)
    c.paquets_ajoutes = lambda: list(ajoutes)
    c.detecter_distribution = lambda: ("debian", "apt", "Linux Mint")
    c.plan_retrait = lambda _g, p: (list(p), [])
    d._retirer_composants = lambda *a: True
    c.retirer_editeur = lambda *a: sorties.append("éditeur")
    c.retirer_favori_gnome = lambda: None
    c.dossiers_donnees = lambda: ["x"]
    c.effacer_donnees = lambda *a, **k: sorties.append("réglages")
    os_exit, os._exit = os._exit, lambda _n: sorties.append("fin")
    question, QMessageBox.question = QMessageBox.question, staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes)
    try:
        d.desinstaller(None)
    finally:
        os._exit, QMessageBox.question = os_exit, question
    return sorties


s = essai("deb", ["Annuler"])
ok(vues[0]["commande"] == ["sudo apt remove editeur-pdf-avance"] and vues[0]["copie"] == vues[0]["commande"][0], "paquet : commande sélectionnable, bouton qui la copie")
ok(not vues[0]["actifs"]["Retirer ce qui est coché"] and s == [], "rien de coché : bouton grisé")
s = essai("deb", ["Retirer ce qui est coché", "Fermer l’éditeur"], ("réglages",), ("tesseract-ocr-deu",))
ok(len(vues) == 2 and "Composants retirés." in vues[1]["texte"] and "Réglages, signatures" in vues[1]["texte"], "un seul message de fin, avec tout ce qui est fait")
ok("encore installé" in vues[1]["texte"] and vues[1]["copie"].startswith("sudo apt remove"), "paquet : le message dit que l'éditeur reste, avec la commande")
ok(s == ["réglages", "fin"], "réglages effacés, puis fermeture")
s = essai("deb", ["Retirer ce qui est coché", "Revenir à l’éditeur"], (), ("tesseract-ocr-deu",))
ok(s == [], "composants seuls : on peut revenir à l'éditeur")
s = essai("", ["Retirer ce qui est coché", "Fermer"], ("Supprimer",))
ok(s == ["éditeur", "fin"] and "L’éditeur a été désinstallé." in vues[1]["texte"] and not vues[1]["commande"], "AppImage : désinstallé, sans commande")

# Contrôle du système au lancement
script = next(p for p in (os.path.join(RACINE, "verifier_systeme.sh"), os.path.join(RACINE, "appimage", "verifier_systeme.sh")) if os.path.isfile(p))
dossier = tempfile.mkdtemp()


def lancer(indicateurs, glibc, langue="fr_FR.UTF-8"):
    cpu = os.path.join(dossier, "cpuinfo")
    open(cpu, "w").write("processor : 0\nflags\t\t: %s\n" % indicateurs if indicateurs else "processor : 0\n")
    g = os.path.join(dossier, "getconf")
    open(g, "w").write("#!/bin/sh\necho 'glibc %s'\n" % glibc)
    for n in ("kdialog", "zenity"):
        open(os.path.join(dossier, n), "w").write("#!/bin/sh\nexit 0\n")
        os.chmod(os.path.join(dossier, n), 0o755)
    os.chmod(g, 0o755)
    r = subprocess.run(["bash", "-c", '. "$1"; echo DEMARRE', "x", script], capture_output=True, text=True,
                       env={"PATH": dossier + ":/usr/bin:/bin", "CPUINFO": cpu, "LANG": langue})
    return "DEMARRE" in r.stdout, r.stderr


recent = "fpu sse sse2 ssse3 cx16 sse4_1 sse4_2 popcnt avx"
ok(lancer(recent, "2.38") == (True, "") and lancer(recent, "2.41")[0], "ordinateur et système récents : démarre sans message")
r = lancer("fpu sse sse2 cx16 sse4a popcnt 3dnow", "2.39")
ok(not r[0] and "processeur" in r[1], "processeur sans SSE4.2 : message clair")
r = lancer(recent, "2.35")
ok(not r[0] and "distribution" in r[1] and "Linux Mint 22" in r[1], "distribution trop ancienne : message clair")
ok("processor is too old" in lancer("fpu sse", "2.39", "de_DE.UTF-8")[1], "autre langue : message en anglais")
ok(lancer("", "2.39")[0], "processeur inconnu : on laisse démarrer")
print("ÉCHECS :", echecs)
sys.exit(1 if echecs else 0)
