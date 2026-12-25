"""Informations sur le projet : les seules lignes à compléter avant de publier.

Tout ce qui est vide est simplement masqué dans les fenêtres (rien d'affiché à moitié).
"""

NOM_PROJET = "Éditeur de PDF avancé"

# Adresse dédiée aux signalements (écrite en entier, par exemple « nom@fournisseur.fr »). Vide = pas de bouton mail.
EMAIL_SIGNALEMENT = "dolphintoolbox@netc.fr"

# Dépôt GitHub « utilisateur/depot » : sert aux signalements (Issues) et à la recherche des mises à jour. Vide = rien.
DEPOT_GITHUB = "Joffrey-Libre/Editeur-PDF-avance"

# Dépôt de la Boîte à outils Dolphin (version complète pour KDE), proposée aux personnes sous KDE Plasma.
DEPOT_BOITE = "Joffrey-Libre/Dolphin-Toolbox"

# Édition du code : True = éditeur seul (AppImage). Même code que la Boîte à outils, seul ce fichier change.
APPIMAGE = True

# Numéro de version de l'AppImage (0.1.x), indépendant de celui de la Boîte à outils.
VERSION_EDITION = "0.1.49"

# Message affiché dans le terminal quand PyQt6 manque.
CONSEIL_PYQT = "Cette copie de l'éditeur est incomplète : téléchargez de nouveau l'AppImage."

# Page de don (bouton ♥, installeur, message affiché une fois). Vide = rien de tout cela n'apparaît.
PAGE_DON = "https://www.paypal.com/donate/?hosted_button_id=C2PYDKXW2JBG6"


def url_depot():
    return "https://github.com/%s" % DEPOT_GITHUB if DEPOT_GITHUB else ""


def url_issues():
    return url_depot() + "/issues/new" if DEPOT_GITHUB else ""


def dons_actifs():
    return PAGE_DON.startswith("https://")


def lien_don(langue):
    """Page de don dans la langue de l'interface (« fr » ou « en »)."""
    return PAGE_DON + ("&locale.x=en_US" if langue == "en" else "&locale.x=fr_FR")
