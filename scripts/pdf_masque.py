#!/usr/bin/env python3
"""Éditeur de PDF : zones du masquage automatique ajustées aux lettres.

La place d'un mot, donnée par le PDF ou par la lecture optique, s'arrête souvent un peu avant le haut des majuscules, des
accents ou des chiffres : le rectangle noir laissait dépasser le bout des lettres. Chaque zone est donc agrandie jusqu'à la
première ligne vraiment vide autour du mot."""
from PyQt6.QtCore import QRect
from PyQt6.QtGui import QImage

CONTRASTE = 28      # écart de clarté avec le papier à partir duquel un point est de l'encre (sur 255)
MARGE = 0.10        # marge laissée de toute façon autour du mot, en part de sa hauteur
RECHERCHE = 0.60    # distance maximale explorée en haut et en bas, en part de la hauteur (au-delà : la ligne voisine)
COTES = 0.30        # même chose à gauche et à droite


def _lignes_d_encre(img, zone, horizontal):
    """Pour chaque rangée de points de la zone (ou colonne, si horizontal est faux) : vrai si elle porte de l'encre."""
    gris = img.copy(zone).convertToFormat(QImage.Format.Format_Grayscale8)
    larg, haut, pas = gris.width(), gris.height(), gris.bytesPerLine()
    ptr = gris.constBits()
    ptr.setsize(pas * haut)
    data = bytes(ptr)
    rangees = [data[y * pas:y * pas + larg] for y in range(haut)]
    papier = sorted(b"".join(rangees))[larg * haut * 9 // 10]
    seuil = max(0, papier - CONTRASTE)
    if horizontal:
        return [min(r) < seuil for r in rangees]
    return [min(r[x] for r in rangees) < seuil for x in range(larg)]


def _jusqu_au_vide(encre, depart, sens, maximum, ecart):
    """Avance depuis `depart` tant qu'il y a de l'encre (un vide de `ecart` points, entre une lettre et son accent, ne compte
    pas). Renvoie le nombre de points à ajouter, ou None si on n'a pas trouvé de vide avant `maximum` (trait de tableau…)."""
    dernier, vide = 0, 0
    for n in range(1, maximum + 1):
        i = depart + sens * n
        if not 0 <= i < len(encre):
            return dernier
        if encre[i]:
            dernier, vide = n, 0
        else:
            vide += 1
            if vide > ecart:
                return dernier
    return None


def couvrir_les_lettres(img, zone):
    """zone (x, y, largeur, hauteur, en points de l'image) agrandie pour couvrir les lettres en entier, avec une petite marge."""
    x, y, l, h = zone
    page = img.rect()
    marge = max(1, round(h * MARGE))
    r = QRect(int(x), int(y), max(1, round(l)), max(1, round(h))).intersected(page)
    if r.isEmpty():
        return zone
    maxi, ecart = max(2, round(h * RECHERCHE)), max(1, round(h * 0.10))
    autour = r.adjusted(0, -maxi - ecart, 0, maxi + ecart).intersected(page)
    encre = _lignes_d_encre(img, autour, True)
    haut = _jusqu_au_vide(encre, r.top() - autour.top(), -1, maxi + ecart, ecart)
    bas = _jusqu_au_vide(encre, r.bottom() - autour.top(), 1, maxi + ecart, ecart)
    r.adjust(0, -(marge if haut is None else haut + marge), 0, marge if bas is None else bas + marge)
    maxi, ecart = max(2, round(h * COTES)), max(1, round(h * 0.05))
    autour = r.adjusted(-maxi - ecart, 0, maxi + ecart, 0).intersected(page)
    encre = _lignes_d_encre(img, autour, False)
    r = r.intersected(page)
    gauche = _jusqu_au_vide(encre, r.left() - autour.left(), -1, maxi + ecart, ecart)
    droite = _jusqu_au_vide(encre, r.right() - autour.left(), 1, maxi + ecart, ecart)
    r.adjust(-(marge if gauche is None else gauche + marge), 0, marge if droite is None else droite + marge, 0)
    r = r.intersected(page)
    return float(r.x()), float(r.y()), float(r.width()), float(r.height())
