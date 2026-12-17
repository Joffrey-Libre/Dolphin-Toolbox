#!/usr/bin/env python3
"""Fenêtres de dialogue de la Boîte à outils Dolphin, sans KDE.

Remplace « kdialog » pour les scripts qui l'appellent (conversion en ODT, etc.) : mêmes options, mêmes codes de
sortie, mais avec des fenêtres Qt, le logo de la Boîte à outils Dolphin et le style commun (info-bulles jaunes).

Options reconnues (celles dont nos scripts se servent) :
    --title TITRE
    --msgbox TEXTE | --error TEXTE | --sorry TEXTE | --yesno TEXTE | --passivepopup TEXTE SECONDES
    --radiolist TEXTE  TAG LIBELLÉ on|off  [TAG LIBELLÉ on|off …]
Codes de sortie : 0 = validé / oui, 1 = annulé / non, 2 = erreur d'appel.  « --radiolist » écrit le tag choisi sur la sortie.
"""
import os
import sys

TITRE_DEFAUT = "Boîte à outils Dolphin"
ICI = os.path.dirname(os.path.abspath(__file__))

try:
    from PyQt6.QtWidgets import (QApplication, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QRadioButton,
                                 QDialogButtonBox, QButtonGroup)
    from PyQt6.QtCore import Qt, QTimer
    from PyQt6.QtGui import QIcon, QPixmap
except ImportError:
    print("ERREUR : PyQt6 est introuvable.", file=sys.stderr)
    sys.exit(2)


def texte(brut):
    """kdialog comprend « \\n » écrit en toutes lettres ; on fait de même."""
    return brut.replace("\\n", "\n")


def analyser(args):
    """Découpe la ligne de commande : (titre, action, paramètres)."""
    titre, action, params, i = TITRE_DEFAUT, None, [], 0
    while i < len(args):
        a = args[i]
        if a == "--title" and i + 1 < len(args):
            titre = args[i + 1]
            i += 2
            continue
        if a in ("--msgbox", "--error", "--sorry", "--yesno", "--radiolist", "--passivepopup"):
            action = a[2:]
            params = args[i + 1:]
            break
        i += 1
    return titre, action, params


def icone():
    for nom in ("pdf-editor-icon.png", "installer-icon.png"):
        chemin = os.path.join(ICI, nom)
        if os.path.isfile(chemin):
            return QIcon(chemin), QPixmap(chemin)
    return QIcon(), QPixmap()


def fenetre(titre, corps, boutons, pictogramme=None):
    """Fenêtre de base : logo, texte, boutons. Renvoie (fenêtre, boite_de_boutons, mise_en_page_du_corps)."""
    ic, pix = icone()
    d = QDialog()
    d.setWindowTitle(titre)
    d.setWindowIcon(ic)
    d.setMinimumWidth(480)
    d.setModal(True)
    haut = QVBoxLayout(d)
    ligne = QHBoxLayout()
    logo = QLabel()
    if not pix.isNull():
        logo.setPixmap(pix.scaled(48, 48, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
    logo.setAlignment(Qt.AlignmentFlag.AlignTop)
    ligne.addWidget(logo)
    colonne = QVBoxLayout()
    etiquette = QLabel(corps)
    etiquette.setWordWrap(True)
    etiquette.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    if pictogramme:
        etiquette.setText(f"{pictogramme} {corps}")
    colonne.addWidget(etiquette)
    ligne.addLayout(colonne, 1)
    haut.addLayout(ligne)
    bb = QDialogButtonBox(boutons)
    haut.addWidget(bb)
    bb.accepted.connect(d.accept)
    bb.rejected.connect(d.reject)
    return d, bb, colonne


def style(app):
    try:
        sys.path.insert(0, ICI)
        import pdf_ui
        app.setStyleSheet(app.styleSheet() + pdf_ui.TOOLTIP_QSS)
    except Exception:
        app.setStyleSheet(app.styleSheet() + "QToolTip { background-color: #fff9c4; color: #333333; border: 1px solid #d4c430; padding: 5px; }")


def message(titre, corps, pictogramme=None):
    d, bb, _ = fenetre(titre, corps, QDialogButtonBox.StandardButton.Ok, pictogramme)
    d.exec()
    return 0


def question(titre, corps):
    B = QDialogButtonBox.StandardButton
    d, bb, _ = fenetre(titre, corps, B.Yes | B.No)
    bb.button(B.Yes).setText("Oui")
    bb.button(B.No).setText("Non")
    bb.button(B.Yes).setDefault(True)
    return 0 if d.exec() == QDialog.DialogCode.Accepted else 1


def choix(titre, corps, params):
    """Liste à boutons radio : params = TAG LIBELLÉ ETAT, répétés. Écrit le tag choisi."""
    if len(params) % 3 != 0 or not params:
        print("qtdialog : --radiolist attend des groupes « tag libellé on|off ».", file=sys.stderr)
        return 2
    B = QDialogButtonBox.StandardButton
    d, bb, col = fenetre(titre, corps, B.Ok | B.Cancel)
    bb.button(B.Cancel).setText("Annuler")
    groupe = QButtonGroup(d)
    boutons = []
    for i in range(0, len(params), 3):
        tag, libelle, etat = params[i:i + 3]
        r = QRadioButton()
        r.setChecked(etat.lower() == "on")
        groupe.addButton(r)
        ligne = QHBoxLayout()
        ligne.addWidget(r, 0, Qt.AlignmentFlag.AlignTop)
        lib = QLabel(texte(libelle))
        lib.setWordWrap(True)
        lib.mousePressEvent = lambda _e, rb=r: rb.setChecked(True)   # cliquer sur le texte coche aussi le choix
        ligne.addWidget(lib, 1)
        col.addLayout(ligne)
        boutons.append((tag, r))
    if not any(r.isChecked() for _, r in boutons):
        boutons[0][1].setChecked(True)
    if d.exec() != QDialog.DialogCode.Accepted:
        return 1
    for tag, r in boutons:
        if r.isChecked():
            print(tag)
            sys.stdout.flush()
            return 0
    return 1


def bulle(titre, corps, secondes):
    """Petite fenêtre sans bouton, qui se ferme seule (équivalent de --passivepopup)."""
    d, bb, _ = fenetre(titre, corps, QDialogButtonBox.StandardButton.Ok)
    d.setModal(False)
    QTimer.singleShot(max(1, int(secondes)) * 1000, d.accept)
    d.exec()
    return 0


def main(args):
    titre, action, params = analyser(args)
    if not action or (action != "radiolist" and not params) or (action == "radiolist" and len(params) < 4):
        print(__doc__, file=sys.stderr)
        return 2
    app = QApplication.instance() or QApplication(sys.argv[:1])
    style(app)
    corps = texte(params[0])
    if action == "msgbox":
        return message(titre, corps)
    if action == "error":
        return message(titre if titre != TITRE_DEFAUT else "Erreur", corps, "⚠️")
    if action == "sorry":
        return message(titre if titre != TITRE_DEFAUT else "Désolé", corps, "ℹ️")
    if action == "yesno":
        return question(titre, corps)
    if action == "radiolist":
        return choix(titre, corps, params[1:])
    if action == "passivepopup":
        return bulle(titre, corps, params[1] if len(params) > 1 and params[1].isdigit() else 5)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
