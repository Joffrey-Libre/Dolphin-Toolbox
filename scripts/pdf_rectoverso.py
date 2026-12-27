#!/usr/bin/env python3
"""Éditeur de PDF : recto et verso posés sur une feuille A4, centrés, à leur taille réelle.

Sans la feuille, la page combinée a juste la taille des deux cartes : à l'écran et surtout à l'impression, elles étaient alors
agrandies pour remplir la page."""

A4_MM = (210.0, 297.0)
ECART_MM = 4.0          # entre les deux morceaux (chacun garde déjà 6 mm de blanc autour de son contenu)
MARGE_MM = 5.0          # bord de la feuille laissé libre


def disposer(tailles_mm, cote_a_cote):
    """Place les deux morceaux (largeur, hauteur en mm) sur une feuille A4. Renvoie ((largeur, hauteur) de la feuille, échelle,
    [(x, y) de chaque morceau]) en mm. La feuille passe en paysage si cela évite de réduire ; échelle 1 = taille réelle, moins
    seulement si les morceaux ne tiennent pas."""
    (l1, h1), (l2, h2) = tailles_mm
    if cote_a_cote:
        larg, haut = l1 + ECART_MM + l2, max(h1, h2)
    else:
        larg, haut = max(l1, l2), h1 + ECART_MM + h2

    def echelle(feuille):
        return min(1.0, (feuille[0] - 2 * MARGE_MM) / larg, (feuille[1] - 2 * MARGE_MM) / haut)
    feuille = max((A4_MM, A4_MM[::-1]), key=echelle)         # à égalité : portrait
    e = echelle(feuille)
    x0, y0 = (feuille[0] - larg * e) / 2, (feuille[1] - haut * e) / 2
    if cote_a_cote:
        places = [(x0, y0 + (haut - h1) * e / 2), (x0 + (l1 + ECART_MM) * e, y0 + (haut - h2) * e / 2)]
    else:
        places = [(x0 + (larg - l1) * e / 2, y0), (x0 + (larg - l2) * e / 2, y0 + (h1 + ECART_MM) * e)]
    return feuille, e, places


def commande_a4(morceaux, cote_a_cote, dpi, sortie):
    """Commande ImageMagick qui pose les deux morceaux sur la feuille. morceaux : [(arguments qui donnent l'image, largeur en
    points, hauteur en points, points par pouce de cette image)]."""
    feuille, e, places = disposer([(l * 25.4 / d, h * 25.4 / d) for _a, l, h, d in morceaux], cote_a_cote)

    def points(mm):
        return round(mm * dpi / 25.4)
    larg, haut = points(feuille[0]), points(feuille[1])
    cmd = ["convert"]
    for n, ((args, l, h, d), (x, y)) in enumerate(zip(morceaux, places)):
        taille = [] if e == 1.0 and d == dpi else ["-resize", f"{max(1, round(l * e * dpi / d))}x{max(1, round(h * e * dpi / d))}!"]
        px, py = points(x), points(y)
        cmd += ["("] + args + taille + [")", "-gravity", "NorthWest"]
        if n == 0:            # la feuille naît autour du premier morceau : « xc:white » est refusé par la sécurité de l'éditeur seul
            cmd += ["-background", "white", "-extent", f"{larg}x{haut}-{px}-{py}"]
        else:
            cmd += ["-geometry", f"+{px}+{py}", "-composite"]
    return cmd + ["-quality", "93", sortie]
