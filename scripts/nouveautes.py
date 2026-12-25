"""Fenêtre « Ce qui change » : présente une fois, après une mise à jour, un changement visible de l'interface.

Pour annoncer un changement : remplir ANNONCE avec un identifiant NOUVEAU (jamais réutilisé), deux ou trois lignes, et
remplacer les captures nouveautes.png (français) et nouveautes_en.png (anglais). Pour une version sans annonce :
ANNONCE = None. Chaque annonce ne s'affiche qu'une fois ; une personne qui découvre l'éditeur ne la voit pas (pour elle,
rien n'a changé)."""
import os

ANNONCE = {
    "id": "2026-12-boutons",
    "lignes": [
        "« Fermer le document » remplace « Nouveau », en haut à gauche : la grille se vide sans quitter l'éditeur.",
        "« Ajouter » devient « Ajouter des pages » : les pages s'ajoutent à la suite du document ouvert.",
        "En bas à droite, « Annuler » devient « Quitter ».",
    ],
}

ICI = os.path.dirname(os.path.abspath(__file__))
FICHIER_VU = os.path.expanduser("~/.config/dolphin-scripts/nouveautes-vues.txt")
# Témoin d'un lancement précédent de l'éditeur : le journal des arrêts brutaux, créé à chaque démarrage.
TEMOIN = os.path.expanduser("~/.cache/dolphin-scripts/plantage.log")
# Logo : celui livré avec l'éditeur seul, sinon ceux posés par l'installation de la Boîte à outils
LOGOS = (os.path.join(ICI, "pdf-editor-icon.png"), os.path.expanduser("~/.local/share/icons/pdf-editor-icon.png"),
         os.path.expanduser("~/.local/share/icons/dolphin-scripts-installer.png"))


def deja_utilise():
    """L'éditeur a-t-il déjà été lancé sur ce compte ? À demander AVANT que ce lancement crée son propre témoin."""
    return os.path.exists(TEMOIN)


def _vue():
    try:
        with open(FICHIER_VU, encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


def noter_vue():
    try:
        os.makedirs(os.path.dirname(FICHIER_VU), exist_ok=True)
        with open(FICHIER_VU, "w", encoding="utf-8") as f:
            f.write(ANNONCE["id"] + "\n")
    except (OSError, TypeError):
        pass                                     # pas grave : au pire, l'annonce reviendra une fois


def a_montrer(utilise_avant):
    """Vrai s'il y a une annonce que cette personne n'a pas vue. Nouvelle personne : l'annonce est notée comme vue."""
    if not ANNONCE or _vue() == ANNONCE["id"]:
        return False
    if not utilise_avant:
        noter_vue()
        return False
    return True


def _capture():
    import i18n
    nom = "nouveautes_en.png" if i18n.langue() == "en" else "nouveautes.png"
    chemin = os.path.join(ICI, nom)
    return chemin if os.path.isfile(chemin) else os.path.join(ICI, "nouveautes.png")


def fenetre(parent=None):
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QIcon, QPixmap
    from PyQt6.QtWidgets import QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QVBoxLayout
    from i18n import tr
    from pdf_ui import set_tooltip
    d = QDialog(parent)
    d.setWindowTitle("Ce qui change")
    d.setMinimumWidth(560)
    logo = next((p for p in LOGOS if os.path.isfile(p)), "")
    haut = QVBoxLayout(d)
    entete = QHBoxLayout()
    if logo:
        d.setWindowIcon(QIcon(logo))
        l = QLabel()
        l.setPixmap(QPixmap(logo).scaled(48, 48, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        entete.addWidget(l)
    titre = QLabel("<h3>" + tr("Ce qui change dans l'éditeur") + "</h3>")
    titre.setTextFormat(Qt.TextFormat.RichText)
    entete.addWidget(titre, 1)
    haut.addLayout(entete)
    for ligne in ANNONCE["lignes"]:
        t = QLabel("•  " + tr(ligne))
        t.setWordWrap(True)
        haut.addWidget(t)
    image = QPixmap(_capture())
    if not image.isNull():
        cadre = QLabel()
        cadre.setPixmap(image)
        cadre.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cadre.setStyleSheet("border: 1px solid palette(mid); padding: 4px;")
        haut.addWidget(cadre)
    boutons = QDialogButtonBox()
    b = boutons.addButton("Compris", QDialogButtonBox.ButtonRole.AcceptRole)
    set_tooltip(b, "Fermer cette présentation : elle ne s'affichera plus.")
    b.setDefault(True)
    boutons.accepted.connect(d.accept)
    haut.addWidget(boutons)
    return d


def au_demarrage(utilise_avant, parent=None):
    """Montre l'annonce une seule fois (puis la note comme vue, quelle que soit la façon de fermer la fenêtre). Renvoie
    True si elle a été montrée."""
    if not a_montrer(utilise_avant):
        return False
    noter_vue()
    fenetre(parent).exec()
    return True
