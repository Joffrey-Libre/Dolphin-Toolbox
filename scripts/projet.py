"""Informations sur le projet : les seules lignes à compléter avant de publier.

Tout ce qui est vide est simplement masqué dans les fenêtres (rien d'affiché à moitié).
"""

NOM_PROJET = "Boîte à outils Dolphin"

# Adresse dédiée aux signalements (écrite en entier, par exemple « nom@fournisseur.fr »). Vide = pas de bouton mail.
EMAIL_SIGNALEMENT = "dolphintoolbox@netc.fr"

# Dépôt GitHub « utilisateur/depot » : sert aux signalements (Issues) et à la recherche des mises à jour. Vide = rien.
DEPOT_GITHUB = "Joffrey-Libre/Dolphin-Toolbox"

# Édition du code : False = Boîte à outils Dolphin (installeur, menus de Dolphin) ; True = éditeur seul (AppImage).
# Le même code sert aux deux : seul ce fichier change (le projet.py de l'AppImage est dans appimage/scripts/).
APPIMAGE = False

# Numéro propre à l'édition AppImage (0.1.x) ; vide ici : la Boîte à outils garde celui de pdf_ui.py.
VERSION_EDITION = ""

# Message affiché dans le terminal quand PyQt6 manque.
CONSEIL_PYQT = "Relancez install.sh (il installe ce qui manque), ou installez le paquet python3-pyqt6."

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
