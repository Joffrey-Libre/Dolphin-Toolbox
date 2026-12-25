"""Soutenir le projet : fenêtre du bouton ♥, page de l'installeur et message affiché une seule fois. Aucune fonction du
logiciel n'en dépend, et rien n'est envoyé : le bouton ouvre la page PayPal dans le navigateur.

Le message s'affiche une fois après la mise à jour chez les personnes qui utilisent déjà l'éditeur, et à la dixième ouverture
chez les nouvelles (le temps d'essayer)."""
import os

import projet

FICHIER = os.path.expanduser("~/.config/dolphin-scripts/dons.txt")     # nombre d'ouvertures, puis « vu »
OUVERTURES = 10

TEXTE = (
    "Bonjour,<br><br>"
    "Au départ, ce logiciel devait simplement me faciliter les tâches de tous les jours. Au fil des ajouts et des corrections, "
    "j'ai eu envie de le partager, et je continue à l'améliorer.<br><br>"
    "J'essaie chaque fonction sur de vrais documents et sur plusieurs distributions. Le code est écrit avec l'aide de Claude "
    "(Anthropic).<br><br>"
    "C'est un projet personnel, mené en dehors de mon travail. Un bug peut toujours m'échapper : j'essaie d'être réactif, selon le "
    "temps dont je dispose.<br><br>"
    "Le logiciel est gratuit et le restera. S'il vous rend service, un don est une belle façon de dire merci.<br><br>"
    "Joffrey")

# QR codes de la page de don (41 × 41 cases, une ligne par nombre) : dessinés à la taille voulue, sans fichier image.
QR = {
    "fr": ("1fdc9c2707f 104b2b11741 17427199f5d 17584fe685d 175946ef05d 1052d3cdb41 1fd5555557f "
           "0015aad6d00 117f3bf0af9 06b3f4bb039 117119e7d71 1dbf1bb3fb9 0c56c0f1983 1aa423886b6 "
           "15798d862d1 01abfcd7f18 08529ff4929 0583f4bbdfb 156589234a1 12906c453e9 164cf64d294 "
           "0d123903475 0e6c75635d5 0f96de95e9a 1e401bf1b92 179bcd2b137 0f6d69b7df3 1f20ade0bab "
           "0ee92182121 1a26aed5b14 0770b635499 022c7ba4c93 1dd669c3bfa 0015a823115 1fdf25feb5d "
           "104be2aad12 175093187f3 17443eef02e 174d9d32685 10449990f2b 1fdbb5f2df6"),
    "en": ("1fdc9c2707f 10432b11741 174e7199f5d 17504fe685d 175d06ef05d 1052d3cdb41 1fd5555557f "
           "0015aad6d00 117f3bf0af9 17b3f4bb039 18f119e7d71 1dbf1bb3f79 05d7d0f1983 1a2503886b6 "
           "15789d862d1 01abdcd7f18 0852bff4929 058bf4bbdfb 156d49234a1 1298ac453e9 144c764d2b4 "
           "0b263903475 086c75635d9 0b86de95e9a 1a601bf1b9a 069bcd2b137 07ed69b7df3 07a0ade0b2b "
           "16683182121 1aa79ed5b14 0770b635499 022d6ba4c93 1dd669c3bfa 00152823115 1fdb25feb5d "
           "104f22aad12 175493187f3 17443eef022 174d9d32685 10449990f2b 1fdbb5f2df6"),
}


def qr_code(langue, case):
    """Image du QR code, `case` pixels par case, avec la marge blanche dont les téléphones ont besoin."""
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QImage, QPainter
    lignes = [int(v, 16) for v in QR[langue].split()]
    cote = len(lignes)
    image = QImage((cote + 8) * case, (cote + 8) * case, QImage.Format.Format_RGB32)
    image.fill(Qt.GlobalColor.white)
    p = QPainter(image)
    for y, ligne in enumerate(lignes):
        for x in range(cote):
            if ligne >> (cote - 1 - x) & 1:
                p.fillRect((x + 4) * case, (y + 4) * case, case, case, Qt.GlobalColor.black)
    p.end()
    return image


def contenu():
    """Le texte à gauche ; à droite, le bouton PayPal et le QR code. Sert à la fenêtre et à l'installeur."""
    from PyQt6.QtCore import Qt, QUrl
    from PyQt6.QtGui import QDesktopServices, QPixmap
    from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget
    from pdf_ui import set_tooltip
    import i18n
    langue = i18n.langue()
    w = QWidget()
    ligne = QHBoxLayout(w)
    ligne.setContentsMargins(0, 0, 0, 0)
    ligne.setSpacing(24)
    texte = QLabel(TEXTE)
    texte.setTextFormat(Qt.TextFormat.RichText)
    texte.setWordWrap(True)
    texte.setMinimumWidth(400)
    texte.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
    ligne.addWidget(texte, 1)
    droite = QVBoxLayout()
    droite.setSpacing(8)
    bouton = QPushButton("♥ Faire un don (PayPal)")
    bouton.setObjectName("primary")
    bouton.setCursor(Qt.CursorShape.PointingHandCursor)
    set_tooltip(bouton, "Ouvre la page de don PayPal dans votre navigateur. Vous choisissez le montant.")
    bouton.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(projet.lien_don(langue))))
    droite.addWidget(bouton)
    ou = QLabel("ou avec votre téléphone :")
    ou.setAlignment(Qt.AlignmentFlag.AlignCenter)
    droite.addWidget(ou)
    code = QLabel()
    code.setPixmap(QPixmap.fromImage(qr_code(langue, 4)))
    code.setAlignment(Qt.AlignmentFlag.AlignCenter)
    set_tooltip(code, "Visez ce code avec l'appareil photo de votre téléphone : il ouvre la même page.")
    droite.addWidget(code)
    droite.addStretch()
    ligne.addLayout(droite)
    return w


def fenetre(parent=None):
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QIcon, QPixmap
    from PyQt6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout
    import nouveautes
    from i18n import tr
    from pdf_ui import current_style, set_tooltip
    d = QDialog(parent)
    d.setWindowTitle("Soutenir le projet")
    d.setStyleSheet(current_style())          # même aspect que l'éditeur, aussi quand elle s'ouvre avant lui
    d.setMinimumWidth(700)
    haut = QVBoxLayout(d)
    haut.setContentsMargins(20, 16, 20, 16)
    haut.setSpacing(14)
    entete = QHBoxLayout()
    logo = next((p for p in nouveautes.LOGOS if os.path.isfile(p)), "")
    if logo:
        d.setWindowIcon(QIcon(logo))
        l = QLabel()
        l.setPixmap(QPixmap(logo).scaled(48, 48, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        entete.addWidget(l)
    entete.addWidget(QLabel("<h3>" + tr("Soutenir le projet") + "</h3>"), 1)
    haut.addLayout(entete)
    haut.addWidget(contenu())
    bas = QHBoxLayout()
    bas.addStretch()
    fermer = QPushButton("Fermer")
    set_tooltip(fermer, "Vous retrouverez cette fenêtre avec le bouton ♥, en bas de l'éditeur.")
    fermer.setDefault(True)
    fermer.clicked.connect(d.accept)
    bas.addWidget(fermer)
    haut.addLayout(bas)
    return d


def soutenir_projet(parent=None):
    fenetre(parent).exec()


def _lire():
    try:
        with open(FICHIER, encoding="utf-8") as f:
            return f.read(20).strip()
    except OSError:
        return ""


def _noter(valeur):
    try:
        os.makedirs(os.path.dirname(FICHIER), exist_ok=True)
        with open(FICHIER, "w", encoding="utf-8") as f:
            f.write("%s\n" % valeur)
        return True
    except OSError:
        return False


def a_montrer(utilise_avant):
    """Compte cette ouverture. Vrai une seule fois : tout de suite pour qui utilisait déjà l'éditeur, sinon à la dixième
    ouverture. Si rien ne peut être noté, le message n'est pas montré (il reviendrait à chaque fois)."""
    if not projet.dons_actifs():
        return False
    etat = _lire()
    if etat == "vu":
        return False
    if etat.isdigit():
        n = int(etat) + 1
    else:
        n = OUVERTURES if utilise_avant else 1
    return _noter("vu" if n >= OUVERTURES else n) and n >= OUVERTURES


def au_demarrage(utilise_avant, parent=None):
    if a_montrer(utilise_avant):
        fenetre(parent).exec()
