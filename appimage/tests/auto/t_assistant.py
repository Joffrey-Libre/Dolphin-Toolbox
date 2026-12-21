#!/usr/bin/env python3
"""Assistant du premier lancement (bienvenue, composants, résumé), langues d'OCR choisies, fenêtre des fonctions indisponibles."""
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
HOME = tempfile.mkdtemp(prefix="ai-assist-")
os.environ["HOME"] = HOME
os.environ["DOLPHIN_LANG"] = "fr"
ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ICI, "..", "..", "scripts"))
from PyQt6.QtWidgets import QApplication
app = QApplication([])
import composants as C
import ocr_langues as OL
import assistant as A

ok = 0
def verif(cond, msg):
    global ok
    if not cond:
        print("ÉCHEC :", msg); sys.exit(1)
    ok += 1; print("OK :", msg)

OL.FICHIER = os.path.join(HOME, ".config", "dolphin-scripts", "ocr_langues.txt")

# ── langues d'OCR : choix mémorisé
verif(OL.lire() == [], "aucun choix mémorisé au départ")
verif(OL.chaine({"fra", "eng"}) == "fra" and OL.chaine({"eng"}) == "eng" and OL.chaine(set()) is None, "sans choix : français, sinon anglais, sinon rien")
OL.ecrire(["fra", "deu"])
verif(OL.lire() == ["fra", "deu"], "le choix est relu")
verif(OL.chaine({"fra", "deu", "eng"}) == "fra+deu", "plusieurs langues → fra+deu")
verif(OL.chaine({"fra", "eng"}) == "fra", "une langue choisie mais absente est ignorée")
verif(OL.chaine({"deu"}) == "deu" and OL.principale({"fra", "deu"}) == "fra", "langue principale = la première choisie")
open(OL.FICHIER, "w").write("fra+../etc;rm\n")
verif(OL.lire() == ["fra"], "fichier mal formé : seul le code valide est gardé")
OL.ecrire(["fra", "fra", "x y", "chi_sim"])
verif(OL.lire() == ["fra", "chi_sim"], "doublons et codes invalides écartés")
verif("deu" in OL.proposees("debian") and "chi_sim" in OL.proposees("arch"), "Debian/Arch : toute la liste")
verif("pol" in OL.proposees("mageia") and "chi_sim" in OL.proposees("mageia"), "Mageia : toute la liste (noms vérifiés sur Mageia 10)")
verif("chi_sim" in OL.proposees("suse") and "deu" in OL.proposees("suse"), "openSUSE : toute la liste")
verif(OL.proposees("inconnue") == ["fra", "eng"], "distribution inconnue : français et anglais")

# ── noms de paquets pour d'autres langues
verif(C._paquets("debian", ["tesseract-langpack-chi_sim", "tesseract-langpack-pol"]) == ["tesseract-ocr-chi-sim", "tesseract-ocr-pol"], "Debian : tirets dans chi-sim")
verif(C._paquets("fedora", ["tesseract-langpack-pol"]) == ["tesseract-langpack-pol"], "Fedora : tesseract-langpack-pol")
verif(C._paquets("arch", ["tesseract-langpack-rus"]) == ["tesseract-data-rus"], "Arch : tesseract-data-rus")
verif(C._paquets("suse", ["tesseract-langpack-pol", "tesseract-langpack-chi_sim"]) == ["tesseract-ocr-traineddata-pol", "tesseract-ocr-traineddata-chi_sim"], "openSUSE : codes")
verif(C._paquets("mageia", ["tesseract-langpack-pol"]) == ["tesseract-pol"], "Mageia : tesseract-pol")
ms = {m["id"]: m for m in C.composants_manquants("debian", presents=set(), dossiers_tessdata=[], langues=["pol", "fra", "eng"])}
verif(ms["ocr"]["paquets"] == ["tesseract-ocr-pol"] and "polonais" in ms["ocr"]["role"], "langues voulues : fra et eng ne manquent jamais")
verif("ocr" not in {m["id"] for m in C.composants_manquants("debian", presents=set(), dossiers_tessdata=[], langues=[])}, "aucune langue voulue : rien d'OCR ne manque")

# ── fonctions indisponibles
mq = [{"id": "office"}, {"id": "sane"}, {"id": "cups"}, {"id": "ocr", "codes": ["deu", "spa"]}]
lignes = A.lignes_indisponibles(mq)
verif(sum(1 for c, _t in lignes if c) == 4 and sum(1 for c, _t in lignes if not c) == 2, "4 fonctions perdues, 2 limitées")
verif(any("allemand" in t for c, t in lignes), "langue d'OCR absente nommée")
w = A.fenetre_indisponibles(mq)
verif(w.cadre_rouge is not None and "d32f2f" in w.cadre_rouge.styleSheet(), "cadre rouge pour les fonctions perdues")
html = " ".join(l.text() for l in w.findChildren(__import__("PyQt6.QtWidgets", fromlist=["QLabel"]).QLabel))
verif("<b>Importer un document" in html and "<b>Numériser" in html and "<b>Reconnaissance de texte en allemand" in html, "chaque fonction en gras")
w2 = A.fenetre_indisponibles([{"id": "ocr", "codes": ["deu"]}])
verif(w2.cadre_rouge is None, "pas de cadre rouge s'il n'y a que des fonctions limitées")

# ── assistant
os.remove(OL.FICHIER)
C.commande_systeme = lambda n: None                    # tout manque
import office; office.libreoffice_present = lambda **k: False          # LibreOffice absent aussi (Flatpak, /opt…)
C.langues_ocr_presentes = lambda d=None: set()
C.fusionner_tessdata = lambda: None
a = A.Assistant("debian", "apt", "Debian GNU/Linux 13")
verif(a.pages.currentIndex() == 0 and not A.deja_vu(), "démarre sur la bienvenue, jamais vue")
verif(a.b_principal.text() == "Suivant" and a.b_secondaire.text() == "Quitter", "boutons Suivant et Quitter")
a.suivant()
verif(a.pages.currentIndex() == 1 and A.deja_vu(), "Suivant → composants, bienvenue notée comme vue")
verif(a.langues_cochees() == ["fra"], "français coché d'office")
verif(set(a.paquets_a_installer()) == {"libreoffice-writer", "libreoffice-draw", "sane-utils", "cups"}, "paquets des trois composants")
verif(a.b_principal.text() == "Installer" and a.b_secondaire.text() == "Ne pas installer", "Installer / Ne pas installer")
for i in range(a.liste.count()):
    it = a.liste.item(i)
    if it.data(a.Qt.ItemDataRole.UserRole) in ("deu", "spa"):
        it.setCheckState(a.Qt.CheckState.Checked)
verif(a.langues_cochees() == ["fra", "deu", "spa"], "plusieurs langues cochées (bilingue)")
verif("tesseract-ocr-deu" in a.paquets_a_installer() and "tesseract-ocr-spa" in a.paquets_a_installer(), "leurs paquets s'ajoutent")
a.cases["cups"].setChecked(False)
verif("cups" not in a.paquets_a_installer(), "décocher un composant le retire de la liste")
a.recherche.setText("alle")
verif(not a.liste.item([a.liste.item(i).data(a.Qt.ItemDataRole.UserRole) for i in range(a.liste.count())].index("deu")).isHidden()
      and a.liste.item([a.liste.item(i).data(a.Qt.ItemDataRole.UserRole) for i in range(a.liste.count())].index("spa")).isHidden(), "recherche de langue : filtre la liste")
a.recherche.setText("")

# installation simulée
vus = []
C._exec = lambda d: vus.append(d) or 0
C.obtenir_droits = lambda famille, parent=None: ("pkexec", None)
C.paquet_installe = lambda g, p: False
C.installer = lambda m, g, parent=None, mode="pkexec", mot_de_passe=None: (True, "journal d'installation")
C.enregistrer_paquets_ajoutes = lambda *x: None
a.cases["cups"].setChecked(True)
a.suivant()
verif(a.pages.currentIndex() == 2 and a.journal == "journal d'installation" and a.installes, "installation puis résumé")
verif(OL.lire() == ["fra"], "langues non disponibles (paquets pas encore là) : seul le français est mémorisé")
verif(len(vus) == 1 and vus[0].windowTitle() == "Fonctions indisponibles", "composants encore introuvables : fenêtre des fonctions indisponibles")
verif("Rappel : tout est désinstallable" in a.resume.text(), "le résumé rappelle la désinstallation")
verif(a.b_principal.text() == "Lancer l’éditeur" and not a.b_journal.isHidden() or a.b_journal.isVisibleTo(a.dialogue), "résumé : Lancer l’éditeur et Voir le journal")
verif("Non installé" in a.resume.text(), "le résumé nomme ce qui ne marchera pas")

# refus
vus.clear()
b = A.Assistant("debian", "apt", "Debian", depart=1)
b.secondaire()
verif(b.pages.currentIndex() == 2 and not b.installes, "Ne pas installer → résumé sans installation")
verif(len(vus) == 1 and vus[0].windowTitle() == "Fonctions indisponibles", "refus : fenêtre des fonctions indisponibles")
verif(b.journal == "" and b.b_journal.isHidden(), "pas de journal s'il n'y a rien eu")

# tout présent
C.commande_systeme = lambda n: "/usr/bin/" + n
vus.clear()
c = A.Assistant("debian", "apt", "Debian", depart=1)
verif(c.paquets_a_installer() == [] and c.b_principal.text() == "Suivant" and c.b_secondaire.isHidden(), "tout présent : Suivant, rien à installer")
verif(all(not x.isEnabled() for x in c.cases.values()), "composants présents : cases grisées")
c.suivant()
verif(c.pages.currentIndex() == 2 and not vus and "Tous les composants nécessaires sont installés." in c.resume.text(), "tout présent : résumé sans avertissement")

# distribution inconnue
d = A.Assistant("inconnue", "", "Gentoo", depart=1)
verif(d.paquets_a_installer() == [] and d.b_principal.text() == "Suivant", "distribution inconnue : pas d'installation automatique")
verif(d.b_copier.text() == "Copier la liste" and not d.b_copier.isHidden(), "distribution inconnue : Copier la liste")

# système en lecture seule (Fedora atomique) : commande à copier, aucune installation par l'éditeur
present_avant = C.commande_systeme
C.commande_systeme = lambda n: None
k = A.Assistant("fedora", "rpm-ostree", "Fedora Linux 44 (Kinoite)", depart=1)
verif(k.paquets_a_installer() == [] and k.b_principal.text() == "Suivant", "lecture seule : pas d'installation par l'éditeur")
verif("rpm-ostree install" in k.lab_paquets.text() and "sane-backends" in k.lab_paquets.text(), "lecture seule : commande rpm-ostree affichée")
verif(k.b_copier.text() == "Copier la commande" and not k.b_copier.isHidden(), "lecture seule : bouton Copier la commande")
k._copier()
verif(QApplication.clipboard().text().startswith("rpm-ostree install "), "lecture seule : la commande est copiée")
verif(all(x.isEnabled() for x in k.cases.values()), "lecture seule : composants à cocher pour la commande")
for x in k.cases.values():
    x.setChecked(False)
verif(k.b_copier.isHidden() or "sane-backends" not in C.texte_commande(k.gestionnaire, k.paquets_voulus()), "lecture seule : la commande suit les cases")
verif(k.case_refus is not None and not k.case_refus.isChecked(), "case « Ne plus me proposer » décochée par défaut")
# LibreOffice : en Flatpak sur ces systèmes, jamais dans la commande rpm-ostree
k.tous["office"] = {"id": "office", "nom": "LibreOffice", "role": "", "paquets": ["libreoffice-writer"]}
k.absents.add("office")
k.cases["office"] = k.cases.get("office") or type(k.case_refus)("LibreOffice")
k.cases["office"].setEnabled(True)
k.cases["office"].setChecked(True)
k.cases["sane"].setChecked(True)
cmd = k.commande_manuelle().split("\n")
verif(len(cmd) == 2 and cmd[0].startswith("rpm-ostree install ") and "libreoffice" not in cmd[0] and cmd[1] == "flatpak install " + A.office.FLATPAK_ID, "lecture seule : LibreOffice par Flatpak, à part")
# ce qui est dans la commande n'est disponible qu'après le redémarrage
k.cases["office"].setChecked(False)
k.cases["sane"].setChecked(True)
reste = [{"id": "sane"}, {"id": "office"}, {"id": "ocr", "codes": ["deu", "ita"]}]
k.langues_a_installer = lambda: ["deu"]
absents, attente = k.separer_attente(reste)
verif([m["id"] for m in absents] == ["office", "ocr"] and absents[1]["codes"] == ["ita"], "lecture seule : seul ce qui n'est pas dans la commande reste absent")
verif([m["id"] for m in attente] == ["sane", "ocr"] and attente[1]["codes"] == ["deu"], "lecture seule : le reste attend le redémarrage")
# installation automatique : on peut aussi copier la commande
f = A.Assistant("fedora", "dnf", "Fedora Linux 44", depart=1)
verif(f.b_copier.text() == "Copier la commande" and not f.b_copier.isHidden() and f.b_principal.text() == "Installer", "installation automatique : Installer et Copier la commande")
f._copier()
verif(QApplication.clipboard().text().startswith("sudo dnf install -y "), "installation automatique : commande dnf copiée")
verif(f.separer_attente([{"id": "sane"}]) == ([{"id": "sane"}], []), "installation automatique : rien en attente")
C.commande_systeme = present_avant

# « Ne plus me proposer ces composants au démarrage »
verif(not A.composants_refuses(), "pas de refus au départ")
A.noter_refus(True)
verif(A.composants_refuses(), "refus mémorisé")
A.noter_refus(False)
verif(not A.composants_refuses(), "refus retiré en décochant")

# quitter
q = A.Assistant("debian", "apt", "Debian")
q.secondaire()
verif(q.quitter, "Quitter sur la bienvenue")

# depuis l'éditeur
e = A.Assistant("debian", "apt", "Debian", depart=1, depuis_editeur=True)
e.aller(2)
verif(e.b_principal.text() == "Terminer", "depuis l’éditeur : bouton Terminer")

# démarrage : aiguillage
appels = []
A.lancer = lambda f, g, n, depart=0: appels.append(depart)
os.environ["DOLPHIN_COMPOSANTS"] = "1"
C.isoler_programmes_du_systeme = lambda: None
C.traductions_qt = lambda: None
C.mettre_a_jour_raccourcis = lambda: None
os.remove(A.marque_vu())
C.composants_manquants = lambda *a, **k: []
C.verifier_au_demarrage()
verif(appels == [0], "première fois, même sans rien à installer : l’assistant complet")
A.noter_vu(); appels.clear()
C.composants_manquants = lambda *a, **k: [{"id": "cups", "nom": "CUPS", "role": "impression", "paquets": ["cups"]}]
C.verifier_au_demarrage()
verif(appels == [1], "déjà vu mais composant absent : l’assistant revient à la page des composants")
appels.clear()
C.composants_manquants = lambda *a, **k: []
C.proposer_raccourcis = lambda: appels.append("rac")
C.verifier_au_demarrage()
verif(appels == ["rac"], "déjà vu et tout présent : pas d’assistant")
appels.clear()
A.noter_refus(True)
C.composants_manquants = lambda *a, **k: [{"id": "cups", "nom": "CUPS", "role": "impression", "paquets": ["cups"]}]
C.verifier_au_demarrage()
verif(appels == ["rac"], "composant absent mais « Ne plus me proposer » coché : pas d’assistant au démarrage")
A.noter_refus(False)
print(f"\n{ok} vérifications réussies"); sys.exit(0)
