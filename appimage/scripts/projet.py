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
VERSION_EDITION = "0.1.40"

# Message affiché dans le terminal quand PyQt6 manque.
CONSEIL_PYQT = "Cette copie de l'éditeur est incomplète : téléchargez de nouveau l'AppImage."

# Liens pour soutenir le projet : liste de (nom affiché, adresse web). Vide = le cœur et la page de soutien n'apparaissent pas.
# Exemple : [("PayPal", "https://paypal.me/votrenom"), ("Liberapay", "https://liberapay.com/votrenom")]
# Volontairement vide pour la première publication : le cœur et la page de soutien n'apparaissent pas. À remplir quand les dons sont prêts.
LIENS_DONS = []
# (futur) LIENS_DONS = [("Liberapay", "https://liberapay.com/dolphin-toolbox")]


def url_depot():
    return "https://github.com/%s" % DEPOT_GITHUB if DEPOT_GITHUB else ""


def url_issues():
    return url_depot() + "/issues/new" if DEPOT_GITHUB else ""


def liens_dons():
    """Liens valides seulement (nom et adresse en https)."""
    return [(n, u) for n, u in LIENS_DONS if n and str(u).startswith("https://")]


def dons_actifs():
    return bool(liens_dons())
