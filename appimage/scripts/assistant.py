"""Assistant du premier lancement de l'Éditeur de PDF avancé (AppImage).

Quatre étapes, dans l'esprit de l'installeur de la Boîte à outils :
  1. Bienvenue : ce que fait le logiciel, pourquoi des composants du système sont nécessaires, et que tout se désinstalle ;
  2. Composants : ce qui est déjà là, ce qui manque (cases à cocher), langues de reconnaissance de texte, raccourci ;
  3. Installation : mot de passe administrateur puis suivi en direct (fenêtres de composants.py) ;
  4. Résumé : ce qui a été fait, journal pour les curieux, rappel de la désinstallation, puis lancement de l'éditeur.
Si des composants restent absents, une fenêtre à part liste en gras les fonctions qui ne marcheront pas
(cadre rouge pour celles qui sont perdues en entier) ; l'éditeur se lance quand même.
"""
import os
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)

import composants as C          # noqa: E402
import ocr_langues as OL        # noqa: E402

_t = C._t

# Fonctions perdues quand un composant manque : (perdue en entier ?, textes)
FONCTIONS = {
    "office": (True, ["Importer un document Word ou LibreOffice (docx, odt, txt…)", "Convertir un PDF en document ODT"]),
    "sane": (True, ["Numériser avec un scanner (bouton « Scanner »)"]),
    "cups": (True, ["Imprimer (bouton « Imprimer »)"]),
}
MARQUE_VU = "assistant-vu"


def marque_vu():
    return os.path.join(C.dossier_donnees(), MARQUE_VU)


def deja_vu():
    return os.path.exists(marque_vu())


def noter_vu():
    try:
        os.makedirs(C.dossier_donnees(), exist_ok=True)
        open(marque_vu(), "w").close()
    except OSError:
        pass


def lignes_indisponibles(manquants):
    """[(critique, texte)] : ce qui ne marchera pas, d'après la liste de composants manquants (formes de composants_manquants)."""
    lignes = []
    for m in manquants:
        if m["id"] == "ocr":
            for c in m.get("codes", []):
                lignes.append((False, _t("Reconnaissance de texte en") + " " + _t(OL.nom(c))))
        elif m["id"] in FONCTIONS:
            critique, textes = FONCTIONS[m["id"]]
            lignes.extend((critique, _t(x)) for x in textes)
    return lignes


def html_liste(textes):
    return "<ul>" + "".join(f"<li><b>{t}</b></li>" for t in textes) + "</ul>"


def fenetre_indisponibles(manquants, parent=None):
    """Fenêtre à part : tout ce qui ne fonctionnera pas, en gras ; cadre rouge pour les fonctions perdues en entier."""
    from PyQt6.QtWidgets import QDialog, QVBoxLayout, QLabel, QFrame, QDialogButtonBox
    from PyQt6.QtCore import Qt
    lignes = lignes_indisponibles(manquants)
    d = QDialog(parent)
    d.setWindowTitle(_t("Fonctions indisponibles"))
    d.setMinimumWidth(560)
    v = QVBoxLayout(d)
    intro = QLabel("<p><b>" + _t("Sans ces composants, l’éditeur ne peut pas fonctionner correctement.") + "</b></p>"
                   "<p>" + _t("Il se lancera quand même, mais ce qui suit ne marchera pas :") + "</p>")
    intro.setWordWrap(True)
    intro.setTextFormat(Qt.TextFormat.RichText)
    v.addWidget(intro)
    critiques = [t for c, t in lignes if c]
    autres = [t for c, t in lignes if not c]
    d.cadre_rouge = None
    if critiques:
        cadre = QFrame()
        cadre.setObjectName("cadreRouge")
        cadre.setStyleSheet("QFrame#cadreRouge { border: 2px solid #d32f2f; border-radius: 4px; }")
        lay = QVBoxLayout(cadre)
        titre = QLabel("<b style='color:#d32f2f'>" + _t("Fonctions perdues en entier :") + "</b>" + html_liste(critiques))
        titre.setTextFormat(Qt.TextFormat.RichText)
        titre.setWordWrap(True)
        lay.addWidget(titre)
        v.addWidget(cadre)
        d.cadre_rouge = cadre
    if autres:
        a = QLabel("<p>" + _t("Fonctions limitées :") + "</p>" + html_liste(autres))
        a.setTextFormat(Qt.TextFormat.RichText)
        a.setWordWrap(True)
        v.addWidget(a)
    pied = QLabel(_t("Cette fenêtre reviendra au prochain lancement tant que ces composants manquent. Vous pourrez les installer alors."))
    pied.setWordWrap(True)
    v.addWidget(pied)
    bb = QDialogButtonBox()
    ok = bb.addButton(_t("J’ai compris"), QDialogButtonBox.ButtonRole.AcceptRole)
    ok.setToolTip(_t("Continuer vers l’éditeur"))
    ok.clicked.connect(d.accept)
    v.addWidget(bb)
    d.lignes = lignes
    return d


def fenetre_journal(texte, parent=None):
    from PyQt6.QtWidgets import QDialog, QVBoxLayout, QPlainTextEdit, QDialogButtonBox, QApplication
    d = QDialog(parent)
    d.setWindowTitle(_t("Journal de l’installation"))
    d.setMinimumSize(600, 380)
    v = QVBoxLayout(d)
    zone = QPlainTextEdit()
    zone.setReadOnly(True)
    zone.setPlainText(texte)
    v.addWidget(zone, 1)
    bb = QDialogButtonBox()
    copier = bb.addButton(_t("Copier"), QDialogButtonBox.ButtonRole.ActionRole)
    copier.setToolTip(_t("Copie le journal dans le presse-papiers"))
    copier.clicked.connect(lambda: QApplication.clipboard().setText(texte))
    fermer = bb.addButton(_t("Fermer"), QDialogButtonBox.ButtonRole.RejectRole)
    fermer.clicked.connect(d.reject)
    v.addWidget(bb)
    return d


class Assistant:
    """Construit la fenêtre ; `dialogue` est le QDialog à exécuter (voir `lancer`)."""

    def __init__(self, famille, gestionnaire, nom_distribution, depart=0, parent=None, depuis_editeur=False):
        from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QStackedWidget, QCheckBox, QListWidget,
                                     QListWidgetItem, QLineEdit, QPushButton, QFrame, QScrollArea, QWidget)
        from PyQt6.QtCore import Qt
        from PyQt6.QtGui import QIcon, QPixmap
        self.famille, self.gestionnaire, self.nom_distribution = famille, gestionnaire, nom_distribution
        self.auto = famille != "inconnue"
        self.depuis_editeur = depuis_editeur
        self.quitter = False
        self.journal = ""
        self.installes = []
        self.echec = False
        self.raccourcis_crees = False
        self.manquants_finaux = []
        self.Qt = Qt

        # Ce que le système a, et ce qui manque
        self.tous = {m["id"]: m for m in C.composants_manquants(famille, presents=set(), dossiers_tessdata=[], langues=[])}
        self.absents = {m["id"] for m in C.composants_manquants(famille, langues=[])}
        self.systeme_langues = C.langues_ocr_presentes() | set(OL.INTEGREES)

        d = self.dialogue = QDialog(parent)
        d.setWindowTitle(_t("Éditeur de PDF avancé"))
        d.setMinimumSize(660, 560)
        pix = QPixmap()
        for nom in ("pdf-editor-icon.png", "installer-icon.png"):
            p = os.path.join(ICI, nom)
            if os.path.isfile(p):
                d.setWindowIcon(QIcon(p))
                pix = QPixmap(p)
                break
        haut = QVBoxLayout(d)
        entete = QHBoxLayout()
        logo = QLabel()
        if not pix.isNull():
            logo.setPixmap(pix.scaled(48, 48, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        entete.addWidget(logo)
        self.titre = QLabel()
        self.titre.setTextFormat(Qt.TextFormat.RichText)
        entete.addWidget(self.titre, 1)
        haut.addLayout(entete)
        self.pages = QStackedWidget()
        haut.addWidget(self.pages, 1)

        # ── Page 0 : Bienvenue
        p0 = QLabel(
            "<p>" + _t("L’Éditeur de PDF avancé réunit au même endroit ce qu’il faut pour travailler vos documents : assembler, "
                       "réordonner, pivoter, rogner, nettoyer et corriger des pages, reconnaître le texte d’un scan, signer, "
                       "protéger, imprimer, numériser…") + "</p>"
            "<p>" + _t("Pour fonctionner pleinement, il a besoin de quelques composants de votre système : LibreOffice, "
                       "le scanner, l’impression et les langues de la reconnaissance de texte. Ils ne sont pas inclus dans l’éditeur, "
                       "qui serait devenu beaucoup trop lourd, et ils dépendent de votre ordinateur.") + "</p>"
            "<p>" + _t("L’assistant repère ce qui est déjà présent et vous propose d’installer ce qui manque, à l’étape suivante.") + "</p>"
            "<p><b>" + _t("Tout reste désinstallable :") + "</b> " +
            (_t("le bouton « Désinstaller… », en bas de la fenêtre de l’éditeur, retire les composants ajoutés ; l’éditeur "
                "lui-même se retire avec votre logithèque.") if C.mode_paquet() else
             _t("le bouton « Désinstaller… », en bas de la fenêtre de l’éditeur, retire les composants ajoutés et l’éditeur lui-même."))
            + "</p>")
        p0.setWordWrap(True)
        p0.setTextFormat(Qt.TextFormat.RichText)
        p0.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.pages.addWidget(p0)

        # ── Page 1 : Composants
        p1 = QWidget()
        l1 = QVBoxLayout(p1)
        l1.setContentsMargins(0, 0, 0, 0)
        defil = QScrollArea()
        defil.setWidgetResizable(True)
        defil.setFrameShape(QFrame.Shape.NoFrame)
        interieur = QWidget()
        li = QVBoxLayout(interieur)
        if self.auto:
            info = _t("Distribution détectée :") + f" <b>{nom_distribution}</b> ({gestionnaire})"
        else:
            info = _t("Votre système ({}) n’est pas reconnu pour une installation automatique. Installez ces composants avec le gestionnaire de paquets de votre distribution.").format(nom_distribution)
        lab = QLabel("<p>" + info + "</p>")
        lab.setTextFormat(Qt.TextFormat.RichText)
        lab.setWordWrap(True)
        li.addWidget(lab)
        self.cases = {}
        for ident in ("office", "sane", "cups"):
            m = self.tous.get(ident)
            if not m:
                continue
            present = ident not in self.absents
            c = QCheckBox(f"{_t(m['nom'])} — {_t(m['role'])}" + ("  (" + _t("déjà installé") + ")" if present else ""))
            c.setChecked(True)
            c.setEnabled(not present and self.auto)
            if not c.isEnabled():
                C.griser(c)
            if present:
                c.setToolTip(_t("Déjà présent sur votre ordinateur"))
            else:
                c.setToolTip(_t("Cochez pour installer ce composant"))
            c.toggled.connect(self.maj_paquets)
            li.addWidget(c)
            self.cases[ident] = c
        titre_l = QLabel("<p><b>" + _t("Langues de la reconnaissance de texte") + "</b><br>" +
                         _t("Le français et l’anglais sont inclus. Cochez toutes les langues de vos documents (plusieurs possibles pour un texte bilingue) : plus il y en a, plus la lecture est lente.") + "</p>")
        titre_l.setTextFormat(Qt.TextFormat.RichText)
        titre_l.setWordWrap(True)
        li.addWidget(titre_l)
        self.recherche = QLineEdit()
        self.recherche.setPlaceholderText(_t("Chercher une langue…"))
        self.recherche.setToolTip(_t("Tapez le début du nom d’une langue pour la retrouver"))
        li.addWidget(self.recherche)
        self.liste = QListWidget()
        self.liste.setMinimumHeight(150)
        choix = OL.lire() or (["fra"] if self._langue_interface() == "fr" else ["eng"])
        for code in OL.proposees(famille):
            it = QListWidgetItem()
            deja = code in self.systeme_langues
            suffixe = _t("incluse") if code in OL.INTEGREES else (_t("déjà installée") if deja else _t("sera installée si cochée"))
            it.setText(f"{_t(OL.nom(code))} ({code}) — {suffixe}")
            it.setData(Qt.ItemDataRole.UserRole, code)
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Checked if code in choix else Qt.CheckState.Unchecked)
            if not self.auto and not deja:
                it.setFlags(it.flags() & ~Qt.ItemFlag.ItemIsEnabled)
            self.liste.addItem(it)
        self.liste.itemChanged.connect(lambda _i: self.maj_paquets())
        self.recherche.textChanged.connect(self._filtrer)
        li.addWidget(self.liste)
        self.case_raccourci = None
        app = C._chemin_appimage()
        marque = os.path.join(C.dossier_donnees(), "raccourcis-refuses")
        if app and not os.path.exists(C.fichiers_raccourcis()[0]):
            self.case_raccourci = QCheckBox(_t("Ajouter l’éditeur au menu des applications et au Bureau"))
            self.case_raccourci.setChecked(not os.path.exists(marque))
            self.case_raccourci.setToolTip(_t("Crée l’entrée du menu et le raccourci sur le Bureau ; le bouton Désinstaller… les retire"))
            li.addWidget(self.case_raccourci)
        elif C.mode_paquet() and not (C.favori_gnome_present() if C.gnome_sans_icones_bureau()
                                      else os.path.isfile(C.raccourci_bureau_paquet())):
            # Version paquet : le menu des applications a déjà l'éditeur ; on PROPOSE (case décochée) un raccourci de plus,
            # sauf s'il existe déjà (GNOME garde ses favoris après une désinstallation : l'icône revient seule).
            self.favori_gnome = C.gnome_sans_icones_bureau()
            if self.favori_gnome:
                self.case_raccourci = QCheckBox(_t("Ajouter l’éditeur aux favoris"))
                self.case_raccourci.setToolTip(_t("Épingle l’éditeur dans la barre des applications de GNOME"))
            else:
                self.case_raccourci = QCheckBox(_t("Créer un raccourci sur le bureau"))
                self.case_raccourci.setToolTip(_t("Place un raccourci de l’éditeur sur le Bureau ; vous pourrez le supprimer à tout moment"))
            self.case_raccourci.setChecked(False)
            li.addWidget(self.case_raccourci)
        self.lab_paquets = QLabel()
        self.lab_paquets.setWordWrap(True)
        self.lab_paquets.setTextFormat(Qt.TextFormat.RichText)
        li.addWidget(self.lab_paquets)
        li.addStretch(1)
        defil.setWidget(interieur)
        l1.addWidget(defil)
        self.pages.addWidget(p1)

        # ── Page 2 : Résumé
        self.resume = QLabel()
        self.resume.setWordWrap(True)
        self.resume.setTextFormat(Qt.TextFormat.RichText)
        self.resume.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.resume.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        defil2 = QScrollArea()
        defil2.setWidgetResizable(True)
        defil2.setFrameShape(QFrame.Shape.NoFrame)
        defil2.setWidget(self.resume)
        self.pages.addWidget(defil2)

        # ── Boutons
        bas = QHBoxLayout()
        self.b_secondaire = QPushButton()
        self.b_principal = QPushButton()
        self.b_journal = QPushButton(_t("Voir le journal"))
        self.b_journal.setToolTip(_t("Affiche le détail de l’installation, pour les plus curieux"))
        self.b_journal.hide()
        self.b_copier = QPushButton(_t("Copier la liste"))
        self.b_copier.setToolTip(_t("Copie la liste des paquets dans le presse-papiers"))
        self.b_copier.hide()
        bas.addWidget(self.b_journal)
        bas.addWidget(self.b_copier)
        bas.addStretch(1)
        bas.addWidget(self.b_secondaire)
        bas.addWidget(self.b_principal)
        haut.addLayout(bas)
        self.b_principal.setDefault(True)
        self.b_principal.clicked.connect(self.suivant)
        self.b_secondaire.clicked.connect(self.secondaire)
        self.b_journal.clicked.connect(lambda: C._exec(fenetre_journal(self.journal, self.dialogue)))
        self.b_copier.clicked.connect(self._copier)
        d.rejected.connect(self._fermeture)
        self.aller(depart)
        self.maj_paquets()

    # ── Utilitaires
    @staticmethod
    def _langue_interface():
        try:
            from i18n import langue
            return langue()
        except Exception:
            return "fr"

    def _filtrer(self, texte):
        t = texte.strip().lower()
        for i in range(self.liste.count()):
            it = self.liste.item(i)
            it.setHidden(bool(t) and t not in it.text().lower())

    def langues_cochees(self):
        Qt = self.Qt
        return [self.liste.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.liste.count())
                if self.liste.item(i).checkState() == Qt.CheckState.Checked]

    def composants_a_installer(self):
        """Composants manquants que l'utilisateur a laissés cochés."""
        return [i for i, c in self.cases.items() if i in self.absents and c.isChecked() and c.isEnabled()]

    def langues_a_installer(self):
        return [c for c in self.langues_cochees() if c not in self.systeme_langues]

    def paquets_a_installer(self):
        if not self.auto:
            return []
        paquets = []
        for i in self.composants_a_installer():
            paquets += self.tous[i]["paquets"]
        langues = self.langues_a_installer()
        if langues:
            paquets += C._paquets(self.famille, [f"tesseract-langpack-{c}" for c in langues])
        return list(dict.fromkeys(paquets))

    def paquets_manuels(self):
        """Sans installation automatique : tout ce qui manque, pour que l'utilisateur l'installe lui-même."""
        paquets = []
        for i in self.absents:
            paquets += self.tous[i]["paquets"]
        return list(dict.fromkeys(paquets))

    def maj_paquets(self):
        paquets = self.paquets_a_installer()
        if self.auto and paquets:
            txt = ("<p>" + _t("Paquets qui seront installés (dépôts officiels de votre distribution) :") + " <b>" + ", ".join(paquets) +
                   "</b>.<br>" + _t("Un mot de passe administrateur vous sera demandé. Ces paquets sont ajoutés, avec ceux dont ils ont besoin ; rien n’est retiré.") + "</p>")
        elif self.auto:
            txt = "<p>" + _t("Rien à installer : tout ce dont vous avez besoin est déjà présent.") + "</p>"
        else:
            txt = ("<p>" + _t("À installer vous-même :") + " <b>" + ", ".join(self.paquets_manuels() or ["—"]) + "</b></p>")
        self.lab_paquets.setText(txt)
        if self.pages.currentIndex() == 1:
            self._boutons_composants()

    def _boutons_composants(self):
        if self.auto and self.paquets_a_installer():
            self.b_principal.setText(_t("Installer"))
            self.b_principal.setToolTip(_t("Installe les composants cochés (mot de passe administrateur demandé)"))
            self.b_secondaire.setText(_t("Ne pas installer"))
            self.b_secondaire.show()
            self.b_secondaire.setToolTip(_t("Continuer sans ces composants : certaines fonctions ne marcheront pas"))
        else:
            self.b_principal.setText(_t("Suivant"))
            self.b_principal.setToolTip(_t("Passer au résumé"))
            self.b_secondaire.hide()
        self.b_copier.setVisible(not self.auto)

    # ── Navigation
    def aller(self, n):
        self.pages.setCurrentIndex(n)
        self.b_journal.hide()
        self.b_copier.hide()
        self.b_secondaire.show()
        if n == 0:
            self.titre.setText("<h3>" + _t("Bienvenue dans l’Éditeur de PDF avancé") + "</h3>")
            self.b_principal.setText(_t("Suivant"))
            self.b_principal.setToolTip(_t("Passer au choix des composants"))
            self.b_secondaire.setText(_t("Quitter"))
            self.b_secondaire.setToolTip(_t("Fermer sans lancer l’éditeur"))
        elif n == 1:
            self.titre.setText("<h3>" + _t("Composants de votre ordinateur") + "</h3>")
            self._boutons_composants()
        else:
            self.titre.setText("<h3>" + _t("Résumé") + "</h3>")
            self.b_secondaire.hide()
            self.b_principal.setText(_t("Terminer") if self.depuis_editeur else _t("Lancer l’éditeur"))
            self.b_principal.setToolTip(_t("Fermer cette fenêtre") if self.depuis_editeur else _t("Ouvrir l’éditeur de PDF"))
            self.b_journal.setVisible(bool(self.journal))

    def suivant(self):
        n = self.pages.currentIndex()
        if n == 0:
            noter_vu()
            self.aller(1)
        elif n == 1:
            self.valider()
        else:
            self.dialogue.accept()

    def secondaire(self):
        n = self.pages.currentIndex()
        if n == 0:
            self.quitter = True
            self.dialogue.reject()
        elif n == 1:
            self.finaliser(installer=False)

    def _fermeture(self):
        if self.pages.currentIndex() == 0:
            self.quitter = True

    def _copier(self):
        from PyQt6.QtWidgets import QApplication
        QApplication.clipboard().setText("\n".join(self.paquets_manuels()))

    # ── Installation et fin
    def valider(self):
        self.finaliser(installer=True)

    def finaliser(self, installer):
        paquets = self.paquets_a_installer() if installer else []
        if paquets:
            droits = C.obtenir_droits(self.famille, self.dialogue)
            if droits is None:
                self.echec = True
            else:
                mode, mdp = droits
                deja_la = [p for p in paquets if C.paquet_installe(self.gestionnaire, p)]
                ok, self.journal = C.installer([{"paquets": paquets}], self.gestionnaire, parent=self.dialogue, mode=mode, mot_de_passe=mdp)
                mdp = None
                try:
                    C.enregistrer_paquets_ajoutes(self.gestionnaire, deja_la, paquets)
                except OSError:
                    pass
                self.echec = not ok
                if ok:
                    self.installes = paquets
        C.fusionner_tessdata()
        self._memoriser_langues()
        self._raccourcis()
        reste = self.manquants_apres()
        self.manquants_finaux = reste
        if reste:
            C._exec(fenetre_indisponibles(reste, self.dialogue))
        self.construire_resume(reste)
        self.aller(2)

    def _memoriser_langues(self):
        dispo = C.langues_ocr_presentes() | set(OL.INTEGREES)
        voulues = [c for c in self.langues_cochees() if c in dispo]
        try:
            OL.ecrire(voulues or ["fra"])
        except OSError:
            pass

    def _raccourcis(self):
        if self.case_raccourci is None:
            return
        if C.mode_paquet():
            if self.case_raccourci.isChecked():
                try:
                    self.raccourcis_crees = bool(C.ajouter_favori_gnome() if self.favori_gnome else C.creer_raccourci_bureau_paquet())
                except OSError:
                    pass
            return
        app = C._chemin_appimage()
        marque = os.path.join(C.dossier_donnees(), "raccourcis-refuses")
        try:
            if self.case_raccourci.isChecked():
                if app:
                    C.creer_raccourcis(app)
                    self.raccourcis_crees = True
                if os.path.exists(marque):
                    os.remove(marque)
            else:
                os.makedirs(C.dossier_donnees(), exist_ok=True)
                open(marque, "w").close()
        except OSError:
            pass

    def manquants_apres(self):
        """Composants encore absents (y compris les langues voulues), au format de composants_manquants, avec les codes d'OCR."""
        choisies = self.langues_cochees()
        reste = C.composants_manquants(self.famille, langues=choisies)
        for m in reste:
            if m["id"] == "ocr":
                present = C.langues_ocr_presentes() | set(OL.INTEGREES)
                m["codes"] = [c for c in choisies if c not in present]
        return reste

    def construire_resume(self, reste):
        parts = []
        if self.installes:
            parts.append("<p><b>" + _t("Installé :") + "</b> " + ", ".join(self.installes) + "<br>" + _t("Le système a aussi pu ajouter les paquets dont ils ont besoin (voir le journal).") + "</p>")
        presents = [_t(self.tous[i]["nom"]) for i in ("office", "sane", "cups") if i in self.tous and i not in self.absents]
        if presents:
            parts.append("<p><b>" + _t("Déjà présent :") + "</b> " + ", ".join(presents) + "</p>")
        langues = [_t(OL.nom(c)) for c in OL.lire()]
        if langues:
            parts.append("<p><b>" + _t("Langues de la reconnaissance de texte :") + "</b> " + ", ".join(langues) + "</p>")
        if getattr(self, "raccourcis_crees", False):
            if not C.mode_paquet():
                fait = _t("L’éditeur a été ajouté au menu des applications et au Bureau.")
            elif getattr(self, "favori_gnome", False):
                fait = _t("L’éditeur a été ajouté aux favoris.")
            else:
                fait = _t("Un raccourci de l’éditeur a été placé sur le Bureau.")
            parts.append("<p>" + fait + "</p>")
        if reste:
            textes = [t for _c, t in lignes_indisponibles(reste)]
            parts.append("<p><b style='color:#d32f2f'>" + _t("Non installé : ces fonctions ne marcheront pas :") + "</b></p>" + html_liste(textes))
        elif not self.echec:
            parts.append("<p>" + _t("Tous les composants nécessaires sont installés.") + "</p>")
        if self.echec and self.paquets_a_installer():
            parts.append("<p>" + _t("L’installation n’a pas abouti (mot de passe refusé, ou paquets introuvables). L’éditeur se lancera quand même ; l’assistant reviendra au prochain lancement.") + "</p>")
        parts.append("<hr><p>" + _t("Rappel : tout est désinstallable à tout moment, avec le bouton « Désinstaller… » en bas de la fenêtre de l’éditeur.") + "</p>")
        self.resume.setText("".join(parts))


def lancer(famille, gestionnaire, nom_distribution, depart=0):
    """Exécute l'assistant ; quitte le programme si l'utilisateur choisit « Quitter » à la première page."""
    a = Assistant(famille, gestionnaire, nom_distribution, depart=depart)
    C._exec(a.dialogue)
    if a.quitter:
        sys.exit(0)
    return a


def reglage(parent=None):
    """Bouton « Langues OCR… » de l'éditeur : la page des composants, pour changer les langues (et en installer d'autres)."""
    famille, gestionnaire, nom = C.detecter_distribution()
    a = Assistant(famille, gestionnaire, nom, depart=1, parent=parent, depuis_editeur=True)
    C._exec(a.dialogue)
    return a
