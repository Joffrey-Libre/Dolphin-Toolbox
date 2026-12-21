#!/usr/bin/env python3
"""Composants à ajouter pour l'AppImage : détection de la distribution, de ce qui manque, noms de paquets, commande
d'installation (sans interpréteur pour les noms), fusion des langues d'OCR, fenêtres."""
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ICI, "..", "..", "scripts"))
import composants as c

ok = 0
def verif(cond, msg):
    global ok
    if not cond:
        print("ÉCHEC :", msg); sys.exit(1)
    ok += 1; print("OK :", msg)

def osr(contenu):
    f = tempfile.NamedTemporaryFile("w", suffix=".osr", delete=False); f.write(contenu); f.close(); return f.name

# distribution
verif(c.detecter_distribution(osr('ID=fedora\nPRETTY_NAME="Fedora Linux 44 (KDE)"\n'))[:2] == ("fedora", "dnf"), "Fedora → dnf")
verif(c.detecter_distribution(osr('ID=ubuntu\nID_LIKE=debian\n'))[:2] == ("debian", "apt"), "Ubuntu → apt")
verif(c.detecter_distribution(osr('ID=linuxmint\nID_LIKE="ubuntu debian"\n'))[:2] == ("debian", "apt"), "Mint → apt")
verif(c.detecter_distribution(osr('ID=mageia\nID_LIKE="mandriva fedora"\n'))[:2] == ("mageia", "urpmi"), "Mageia testée avant Fedora, avec urpmi (outil de la distribution)")
verif(c.commande_installation("urpmi", ["cups"], mode="sudo") == ["sudo", "-S", "-p", "", "urpmi", "--auto", "cups"], "urpmi : commande sans interpréteur")
verif(c.texte_commande("urpmi", ["sane-backends", "cups"]) == 'su -c "urpmi sane-backends cups"', "commande à copier : urpmi")
verif(c.commande_retrait("urpmi", ["tesseract-deu"], mode="sudo")[-3:] == ["rpm", "-e", "tesseract-deu"], "urpmi : retrait par rpm -e (sans cascade)")
verif("urpmi" in c.INSTALLATION_AUTO, "Mageia : installation automatique")
verif(c.detecter_distribution(osr('ID=arch\n'))[:2] == ("arch", "pacman"), "Arch → pacman")
verif(c.detecter_distribution(osr('ID=manjaro\nID_LIKE=arch\n'))[:2] == ("arch", "pacman"), "Manjaro → pacman")
verif(c.detecter_distribution(osr('ID="opensuse-leap"\nID_LIKE="suse opensuse"\n'))[:2] == ("suse", "zypper"), "openSUSE Leap → zypper")
verif(c.detecter_distribution(osr('ID="opensuse-tumbleweed"\nID_LIKE="opensuse suse"\n'))[:2] == ("suse", "zypper"), "Tumbleweed → zypper")
verif(c.detecter_distribution(osr('ID="opensuse-microos"\nID_LIKE="suse opensuse opensuse-tumbleweed"\n'))[:2] == ("suse", "transactional-update"), "MicroOS (lecture seule) → transactional-update")
temoin = osr("")
verif(c.detecter_distribution(osr('ID=fedora\nVARIANT_ID=kinoite\n'), ostree=temoin)[:2] == ("fedora", "rpm-ostree"), "Fedora atomique (Kinoite) → rpm-ostree")
verif(c.detecter_distribution(osr('ID=ubuntu\nID_LIKE=debian\n'), ostree=temoin)[0] == "inconnue", "autre système ostree → inconnue")
verif(c.detecter_distribution(osr('ID=fedora\n'), ostree="/nexiste/pas")[1] == "dnf", "Fedora classique → dnf (pas d'ostree)")
verif("rpm-ostree" not in c.INSTALLATION_AUTO and "transactional-update" in c.LECTURE_SEULE, "lecture seule : pas d'installation automatique")
verif(c.texte_commande("rpm-ostree", ["sane-backends", "cups"]) == "rpm-ostree install sane-backends cups", "commande à copier : rpm-ostree")
verif(c.texte_commande("transactional-update", ["cups"]) == "sudo transactional-update pkg install cups", "commande à copier : transactional-update")
verif(c.detecter_distribution(osr('ID=gentoo\n'))[0] == "inconnue", "Gentoo → inconnue (pas d'installation automatique)")
ms = {x["id"]: x["paquets"] for x in c.composants_manquants("suse", dossiers_tessdata=[], presents=set())}
verif(ms["office"] == ["libreoffice-writer", "libreoffice-draw"] and ms["sane"] == ["sane-backends"] and ms["cups"] == ["cups"], "openSUSE : LibreOffice, sane-backends, cups")
verif(ms["ocr"] == ["tesseract-ocr-traineddata-" + n for n in ("deu", "spa", "ita", "por", "nld")], "openSUSE : langues OCR (traineddata)")
ma = {x["id"]: x["paquets"] for x in c.composants_manquants("arch", dossiers_tessdata=[], presents=set())}
verif(ma["office"] == ["libreoffice-fresh"] and ma["sane"] == ["sane"] and ma["cups"] == ["cups"], "Arch : libreoffice-fresh (un seul), sane, cups")
verif(ma["ocr"] == ["tesseract-data-" + n for n in ("deu", "spa", "ita", "por", "nld")], "Arch : langues OCR (tesseract-data)")
verif(c.commande_installation("zypper", ["cups"], mode="sudo") == ["sudo", "-S", "-p", "", "zypper", "--non-interactive", "install", "--", "cups"], "zypper : commande sans interpréteur")
verif(c.commande_installation("pacman", ["sane"], mode="sudo") == ["sudo", "-S", "-p", "", "pacman", "-S", "--needed", "--noconfirm", "--", "sane"], "pacman : commande sans interpréteur")
verif(c.commande_retrait("zypper", ["tesseract-ocr-traineddata-deu"], mode="sudo")[-2:] == ["-e", "tesseract-ocr-traineddata-deu"], "zypper : retrait par rpm -e (sans cascade)")
verif(c.commande_retrait("pacman", ["tesseract-data-deu"], mode="sudo")[4:] == ["pacman", "-R", "--noconfirm", "tesseract-data-deu"], "pacman : retrait sans -s (sans cascade)")
verif(c.plan_retrait("pacman", ["sane", "cups"]) == ([], [("sane", "utilisé par d'autres logiciels (impression, scanner)"), ("cups", "utilisé par d'autres logiciels (impression, scanner)")]), "pacman : sane et cups protégés")
verif("zypper install" in c.texte_commande("zypper", ["cups"]) and "pacman -S --needed" in c.texte_commande("pacman", ["cups"]), "commande à copier : zypper et pacman")
verif(c.detecter_distribution("/nexiste/pas")[0] == "inconnue", "os-release absent → inconnue")

# noms de paquets
m = {x["id"]: x["paquets"] for x in c.composants_manquants("debian", dossiers_tessdata=[], presents=set())}
verif(m["office"] == ["libreoffice-writer", "libreoffice-draw"] and m["sane"] == ["sane-utils"] and m["cups"] == ["cups"], "Debian : LibreOffice, sane-utils, cups")
verif(m["ocr"][0] == "tesseract-ocr-deu" and len(m["ocr"]) == 5, "Debian : tesseract-ocr-xxx")
m = {x["id"]: x["paquets"] for x in c.composants_manquants("fedora", dossiers_tessdata=[], presents=set())}
verif(m["sane"] == ["sane-backends"] and m["ocr"][0] == "tesseract-langpack-deu", "Fedora : sane-backends, tesseract-langpack-xxx")
m = {x["id"]: x["paquets"] for x in c.composants_manquants("mageia", dossiers_tessdata=[], presents=set())}
verif(m["ocr"][0] == "tesseract-deu", "Mageia : tesseract-xxx")

# détection : tout présent → rien
d = tempfile.mkdtemp()
for l in c.LANGUES_OCR: open(os.path.join(d, l + ".traineddata"), "w").close()
verif(c.composants_manquants("fedora", [d], {"soffice", "scanimage", "lpstat", "lp"}) == [], "tout présent → aucune fenêtre")
r = c.composants_manquants("fedora", [d], {"scanimage", "lpstat", "lp"})
verif([x["id"] for x in r] == ["office"], "seul LibreOffice manque → seul LibreOffice est listé")
os.remove(os.path.join(d, "spa.traineddata"))
r = c.composants_manquants("fedora", [d], {"soffice", "scanimage", "lpstat", "lp"})
verif(len(r) == 1 and r[0]["paquets"] == ["tesseract-langpack-spa"], "une seule langue absente → un seul paquet")

# commande : pas de collage dans un script (faux pkexec pour que le test marche partout)
_bin = tempfile.mkdtemp(); open(_bin + "/pkexec", "w").write("#!/bin/sh\n"); os.chmod(_bin + "/pkexec", 0o755)
os.environ["PATH"] = _bin + ":" + os.environ["PATH"]
cmd = c.commande_installation("apt", ["cups", "x; rm -rf ~"])
assert cmd, "pkexec simulé non trouvé"
if cmd:
    verif('"$@"' in cmd[3] and "rm" not in cmd[3] and cmd[-1] == "x; rm -rf ~" and cmd[-2] == "cups", "apt : paquets passés en paramètres, jamais dans le script")
    verif(c.commande_installation("dnf", ["cups"])[1:] == ["dnf", "install", "-y", "cups"], "dnf : commande simple")
cs = c.commande_installation("apt", ["cups"], "sudo")
verif(cs[:4] == ["sudo", "-S", "-p", ""] and cs[-1] == "cups" and not any("motdepasse" in x for x in cs), "mode sudo : mot de passe jamais en argument")
cu = c.commande_installation("dnf", ["cups"], "su")
verif(cu[1].endswith("su_run.py") and cu[2:] == ["dnf", "install", "-y", "cups"], "mode su : passe par su_run.py")
verif(c.commande_installation("dnf", ["cups"], "n_importe_quoi") is None, "mode inconnu → pas de commande")
verif(c.commande_installation("emerge", ["x"]) is None, "gestionnaire inconnu → pas de commande")
verif(c.commande_installation("apt", []) is None, "aucun paquet → pas de commande")

# environnement système sans l'AppImage
app = tempfile.mkdtemp(); os.makedirs(app + "/usr/bin"); os.makedirs(app + "/usr/lib")
os.environ["APPDIR_EDITEUR"] = app
os.environ["PATH"] = app + "/usr/bin:" + os.environ["PATH"]; os.environ["LD_LIBRARY_PATH"] = app + "/usr/lib"
os.environ["PYTHONHOME"] = app + "/usr"; os.environ["TESSDATA_PREFIX"] = app + "/usr/share/tessdata"
e = c.env_systeme()
verif(app not in e["PATH"] and "LD_LIBRARY_PATH" not in e and "PYTHONHOME" not in e and "TESSDATA_PREFIX" not in e, "outils du système : environnement débarrassé de l'AppImage")

# fusion tessdata
os.makedirs(app + "/usr/share/tessdata"); open(app + "/usr/share/tessdata/fra.traineddata", "w").close()
os.environ["XDG_CACHE_HOME"] = tempfile.mkdtemp()
cible = c.fusionner_tessdata()
verif(cible and os.path.islink(cible + "/fra.traineddata") and os.environ["TESSDATA_PREFIX"] == cible, "langues de l'AppImage réunies, TESSDATA_PREFIX mis à jour")
verif(c.fusionner_tessdata() == cible, "fusion refaisable sans erreur")

# programmes du système lancés depuis l'éditeur : pas de bibliothèques de l'AppImage
import subprocess
os.environ["LD_LIBRARY_PATH"] = app + "/usr/lib"
c.isoler_programmes_du_systeme()
sortie = subprocess.run(["/bin/sh", "-c", "echo [$LD_LIBRARY_PATH]"], capture_output=True, text=True).stdout.strip()
verif(sortie == "[]", "programme du système : LD_LIBRARY_PATH de l'AppImage retiré")
open(app + "/usr/bin/montest", "w").write("#!/bin/sh\necho [$LD_LIBRARY_PATH]\n"); os.chmod(app + "/usr/bin/montest", 0o755)
sortie = subprocess.run([app + "/usr/bin/montest"], capture_output=True, text=True).stdout.strip()
verif(sortie == "[" + app + "/usr/lib]", "programme de l'AppImage : garde ses bibliothèques")
sortie = subprocess.run(["/bin/sh", "-c", "echo [$LD_LIBRARY_PATH]"], capture_output=True, text=True, env={"LD_LIBRARY_PATH": "/x"}).stdout.strip()
verif(sortie == "[/x]", "environnement imposé : respecté")

# mot de passe : faux sudo qui n'accepte que « bon »
open(_bin + "/sudo", "w").write("#!/bin/sh\nread pw\n[ \"$pw\" = bon ] && exit 0\nexit 1\n"); os.chmod(_bin + "/sudo", 0o755)
verif(c.verifier_mot_de_passe("bon", "debian") == "sudo", "bon mot de passe accepté (sudo)")
_ici = c.ICI; c.ICI = tempfile.mkdtemp()       # ici on est root : su accepterait tout ; on le met hors jeu pour ce test
verif(c.verifier_mot_de_passe("mauvais", "debian") is None, "mauvais mot de passe refusé")
c.ICI = _ici
from PyQt6.QtWidgets import QApplication
a = QApplication([])
mq = c.composants_manquants("fedora", [], set())
# déroulement de l'installation avec un faux pkexec qui écrit ses arguments
journal_faux = tempfile.mktemp()
open(_bin + "/pkexec", "w").write('#!/bin/sh\necho "ARGS: $@" > ' + journal_faux + '\necho "installation simulée"\nexit 0\n')
open(_bin + "/dnf", "w").write("#!/bin/sh\n"); os.chmod(_bin + "/dnf", 0o755)
reussi, texte = c.installer(mq[:1], "dnf")
verif(reussi and "installation simulée" in texte and "dnf install -y libreoffice-writer libreoffice-draw" in open(journal_faux).read(), "installation : commande lancée, sortie affichée, succès détecté")
open(_bin + "/pkexec", "w").write("#!/bin/sh\nexit 126\n")
from PyQt6.QtCore import QTimer
QTimer.singleShot(2500, lambda: [w.reject() for w in a.topLevelWidgets() if w.isVisible()])   # l'échec laisse la fenêtre ouverte (journal à lire)
reussi, _ = c.installer(mq[:1], "dnf"); verif(not reussi, "mot de passe refusé (code 126) → échec détecté")
# installation via sudo : le mot de passe arrive par l'entrée standard
open(_bin + "/sudo", "w").write("#!/bin/sh\nread pw\necho \"PW=$pw ARGS: $@\" > " + journal_faux + "\nexit 0\n")
reussi, _ = c.installer(mq[:1], "dnf", mode="sudo", mot_de_passe="secret")
txt = open(journal_faux).read()
verif(reussi and "PW=secret" in txt and "dnf install -y libreoffice-writer" in txt, "installation avec mot de passe : transmis par l'entrée standard")

# conseil pkexec (Debian sans pkexec) + fenêtre de mot de passe
os.unlink(_bin + "/pkexec") if os.path.exists(_bin + "/pkexec") else None
_pk = c._pkexec; c._pkexec = lambda: None
open(_bin + "/apt-cache", "w").write("#!/bin/sh\nexit 0\n"); os.chmod(_bin + "/apt-cache", 0o755)
_geteuid = os.geteuid; os.geteuid = lambda: 1000
verif(c.conseil_pkexec("debian") == "sudo apt install pkexec", "Debian sans pkexec : conseil « sudo apt install pkexec »")
open(_bin + "/apt-cache", "w").write("#!/bin/sh\nexit 100\n")
verif(c.conseil_pkexec("debian") == "sudo apt install policykit-1", "ancien paquet policykit-1 si pkexec n'existe pas")
verif(c.conseil_pkexec("fedora") == "", "pas de conseil hors Debian")
os.geteuid = _geteuid; c._pkexec = _pk
os.geteuid = lambda: 1000; c._pkexec = lambda: None
open(_bin + "/apt-cache", "w").write("#!/bin/sh\nexit 0\n")
QTimer.singleShot(1500, lambda: [w.reject() for w in a.topLevelWidgets() if w.isVisible()])
QTimer.singleShot(700, lambda: [w.grab().save("/tmp/ai-t2/mdp.png") for w in a.topLevelWidgets() if w.isVisible()])
verif(c.demander_mot_de_passe("debian") is None, "fenêtre de mot de passe affichée puis annulée")
os.geteuid = _geteuid
# ── désinstallation ──
home = tempfile.mkdtemp(); os.environ["HOME"] = home
# faux dpkg-query : « cups » installé, le reste non
open(_bin + "/dpkg-query", "w").write("#!/bin/sh\n[ \"$3\" = cups ] && { printf 'install ok installed'; exit 0; }\nexit 1\n"); os.chmod(_bin + "/dpkg-query", 0o755)
verif(c.paquet_installe("apt", "cups") and not c.paquet_installe("apt", "tesseract-ocr-deu"), "paquet installé / absent détecté (dpkg)")
# registre : seuls les paquets absents AVANT et présents APRÈS sont inscrits
open(_bin + "/dpkg-query", "w").write("#!/bin/sh\ncase \"$3\" in cups|tesseract-ocr-deu) printf 'install ok installed'; exit 0;; esac\nexit 1\n")
c.enregistrer_paquets_ajoutes("apt", ["cups"], ["cups", "tesseract-ocr-deu", "tesseract-ocr-spa"])
verif(c.paquets_ajoutes() == ["tesseract-ocr-deu"], "registre : seul ce qui a été réellement ajouté (pas cups déjà là, pas spa absent)")
c.enregistrer_paquets_ajoutes("apt", [], ["tesseract-ocr-deu"])
verif(c.paquets_ajoutes() == ["tesseract-ocr-deu"], "registre : pas de doublon")
open(c.fichier_registre(), "w").write("tesseract-ocr-deu\n; rm -rf /\n$(evil)\n../x\n")
verif(c.paquets_ajoutes() == ["tesseract-ocr-deu"], "registre : lignes douteuses ignorées")
# plan de retrait : cups protégé ; un paquet qui entraînerait d'autres retraits reste
open(_bin + "/apt-get", "w").write("#!/bin/sh\nfor a in \"$@\"; do last=$a; done\necho \"Remv $last [1]\"\n[ \"$last\" = lib-utilise ] && echo \"Remv autre-logiciel [1]\"\nexit 0\n"); os.chmod(_bin + "/apt-get", 0o755)
r, k = c.plan_retrait("apt", ["tesseract-ocr-deu", "cups", "lib-utilise"])
verif(r == ["tesseract-ocr-deu"] and [x[0] for x in k] == ["cups", "lib-utilise"], "retrait : cups protégé, paquet avec dépendants conservé, le reste retirable")
verif(c.commande_retrait("apt", ["a"], "sudo")[:6] == ["sudo", "-S", "-p", "", "apt-get", "remove"] and "--no-autoremove" in c.commande_retrait("apt", ["a"], "sudo"), "apt : retrait sans autoremove")
verif(c.commande_retrait("dnf", ["a"], "sudo")[-3:] == ["rpm", "-e", "a"], "dnf : rpm -e (jamais de cascade)")
verif(c.commande_retrait("apt", [], "sudo") is None, "rien à retirer → pas de commande")
# éléments de l'éditeur
for d, f in ((".cache/editeur-pdf-avance", "x"), (".config/dolphin-scripts", "langue.txt"), (".config/dolphin-scripts", "autre.txt"), (".cache/dolphin-scripts", "plantage.log"), ("Documents", "important.pdf")):
    os.makedirs(os.path.join(home, d), exist_ok=True); open(os.path.join(home, d, f), "w").write("1")
os.makedirs(home + "/.local/share/editeur-pdf-avance", exist_ok=True)
appi = home + "/Editeur-PDF-avance-0.1.0-x86_64.AppImage"; open(appi, "w").write("x"); os.environ["APPIMAGE"] = appi
r1, a1 = c.elements_editeur()
verif(a1 == appi and r1 == [], "supprimer l'éditeur : l'AppImage (pas encore de raccourci)")
c.retirer_editeur(r1, a1)
verif(not os.path.exists(appi) and os.path.exists(home + "/.config/dolphin-scripts/langue.txt"), "éditeur retiré : AppImage partie, réglages conservés")
open(appi, "w").write("x")
os.makedirs(home + "/Logiciels/dolphin-scripts")
ds = c.dossiers_donnees()
verif(len(ds) == 2 and not any("dolphin-scripts" in d for d in ds), "tout effacer, Boîte à outils installée : réglages partagés intacts")
os.rmdir(home + "/Logiciels/dolphin-scripts"); os.rmdir(home + "/Logiciels")
open(c.fichier_registre(), "w").write("tesseract-ocr-deu\n")
os.makedirs(home + "/.config/dolphin-scripts/signatures"); open(home + "/.config/dolphin-scripts/signatures/s.png", "w").write("1")
c.effacer_donnees(c.dossiers_donnees(), garder=[c.fichier_registre()])
verif(not os.path.exists(home + "/.config/dolphin-scripts") and not os.path.exists(home + "/.cache/dolphin-scripts")
      and not os.path.exists(home + "/.cache/editeur-pdf-avance"), "tout effacer : réglages, signatures, journaux et cache")
verif(os.path.isfile(c.fichier_registre()) and os.listdir(c.dossier_donnees()) == ["composants-installes.txt"],
      "tout effacer : la liste des composants encore installés est gardée (pour pouvoir les retirer)")
verif(os.path.exists(home + "/Documents/important.pdf") and os.path.exists(appi), "documents et AppImage intacts")
lien = home + "/lien-dolphin-scripts"; os.symlink(home + "/Documents", lien)
c.effacer_donnees([lien, home + "/Documents"])
verif(os.path.exists(home + "/Documents/important.pdf"), "tout effacer : un dossier qui n'est pas le nôtre n'est jamais vidé")
os.environ["APPIMAGE"] = home + "/Documents/important.pdf"
verif(c.elements_editeur()[1] == "", "un fichier qui n'est pas l'AppImage de l'éditeur n'est jamais supprimé")
# ── menu des applications et Bureau ──
home2 = tempfile.mkdtemp(); os.environ["HOME"] = home2; os.makedirs(home2 + "/Desktop")
appi2 = home2 + "/Mes AppImage/Editeur-PDF-avance-0.1.0-x86_64.AppImage"; os.makedirs(os.path.dirname(appi2)); open(appi2, "w").write("x")
os.environ["APPIMAGE"] = appi2
txt = c.contenu_desktop(appi2, "/i.png")
verif('Exec="' + appi2 + '" %F' in txt and "MimeType=application/pdf;" in txt and "StartupWMClass=editeur-pdf-avance" in txt, "lanceur : chemin avec espace entre guillemets, PDF, classe de fenêtre")
verif('\\$' in c.contenu_desktop('/a/$(x)/Editeur-PDF-avance.AppImage', "/i"), "lanceur : $ échappé (pas d'exécution de commande)")
crees = c.creer_raccourcis(appi2)
menu = home2 + "/.local/share/applications/editeur-pdf-avance.desktop"
verif(os.path.isfile(menu) and os.path.isfile(home2 + "/Desktop/editeur-pdf-avance.desktop") and os.access(menu, os.X_OK), "menu + Bureau créés, exécutables")
appi3 = home2 + "/Editeur-PDF-avance-0.1.0-x86_64.AppImage"; os.rename(appi2, appi3); os.environ["APPIMAGE"] = appi3
c.mettre_a_jour_raccourcis()
verif(appi3 in open(menu).read(), "AppImage déplacée : le lanceur est réécrit")
r1, a1 = c.elements_editeur()
verif(menu in r1 and a1 == appi3, "la désinstallation retire aussi les raccourcis")
c.retirer_editeur(r1, a1)
verif(not os.path.exists(menu) and not os.path.exists(home2 + "/Desktop/editeur-pdf-avance.desktop") and not os.path.exists(appi3), "raccourcis et AppImage retirés")
print(f"\n{ok} vérifications réussies"); sys.exit(0)
