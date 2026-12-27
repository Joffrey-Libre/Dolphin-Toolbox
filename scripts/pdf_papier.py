"""Éclairage du papier d'une page numérisée : une ombre douce, un côté plus sombre ou un papier jauni sont ramenés à un papier
blanc et uniforme, sans toucher aux couleurs de ce qui y est posé (logo, encadré, carte, photo).

La clarté du papier est suivie sur toute la page par une surface très lisse (du second degré), ajustée canal par canal sur les
seuls points de papier. Contrairement à un fond mesuré autour de chaque point, elle ne peut pas suivre le bord d'un logo ni
d'une photo : elle ne les creuse donc jamais."""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage

COTE = 512          # côté le plus long de l'image examinée
CASE = 8            # côté des cases, en points de cette image
ECART = 0.05        # une case qui s'écarte de plus de 5 % de la surface n'est pas du papier (encadré, photo, ombre brusque)
PART_MINI = 0.35    # part de la page qui doit être du papier pour qu'on corrige
OMBRE_MAXI = 0.03   # part de la page restée dans une ombre brusque (pli, reliure) : au-delà, le papier n'est pas uniforme


def _resoudre(a, b):
    """Solution du petit système linéaire a·x = b (pivot de Gauss), ou None s'il est dégénéré."""
    n = len(b)
    m = [list(ligne) + [v] for ligne, v in zip(a, b)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(m[r][i]))
        if abs(m[p][i]) < 1e-9:
            return None
        m[i], m[p] = m[p], m[i]
        for r in range(n):
            if r != i:
                f = m[r][i] / m[i][i]
                m[r] = [x - f * y for x, y in zip(m[r], m[i])]
    return [m[i][n] / m[i][i] for i in range(n)]


def _termes(x, y):
    return (1.0, x, y, x * x, x * y, y * y)


def _surface(points, canal):
    """Coefficients de la surface qui passe au mieux par les points (termes, couleurs) pour ce canal."""
    a = [[0.0] * 6 for _ in range(6)]
    b = [0.0] * 6
    for t, coul in points:
        for i in range(6):
            b[i] += t[i] * coul[canal]
            for j in range(6):
                a[i][j] += t[i] * t[j]
    return _resoudre(a, b)


def _valeur(coef, t):
    return sum(c * v for c, v in zip(coef, t))


def _cases(img):
    """[(termes de position, teinte claire (r, v, b))] pour chaque case de la page : le texte posé sur le papier ne change pas
    la teinte claire d'une case."""
    k = min(1.0, COTE / max(img.width(), img.height()))
    petit = img.scaled(max(1, round(img.width() * k)), max(1, round(img.height() * k)), Qt.AspectRatioMode.IgnoreAspectRatio,
                       Qt.TransformationMode.SmoothTransformation).convertToFormat(QImage.Format.Format_RGB888)
    larg, haut, pas = petit.width(), petit.height(), petit.bytesPerLine()
    ptr = petit.constBits()
    ptr.setsize(pas * haut)
    data = bytes(ptr)
    cases = []
    for y in range(0, haut - CASE + 1, CASE):
        lignes = [data[(y + j) * pas:(y + j) * pas + larg * 3] for j in range(CASE)]
        for x in range(0, larg - CASE + 1, CASE):
            blocs = [sorted(b"".join(li[x * 3 + c:(x + CASE) * 3:3] for li in lignes)) for c in range(3)]
            cases.append((_termes((x + CASE / 2) / larg * 2 - 1, (y + CASE / 2) / haut * 2 - 1),
                          tuple(b[len(b) * 3 // 4] for b in blocs)))
    return cases


def _dans_l_ombre(teinte, surface):
    """Vrai pour une case de papier restée sombre une fois la surface retirée : de 6 à 30 % plus sombre, sans teinte propre."""
    r = [v / max(1.0, s) for v, s in zip(teinte, surface)]
    return 0.70 <= sum(r) / 3 <= 0.94 and max(r) - min(r) <= 0.03


def carte_du_papier(img, chemin):
    """Enregistre dans `chemin` (PPM) la couleur du papier en chaque point de la page, à la taille de `img`. Renvoie (chemin,
    uniforme) : uniforme est vrai si diviser la page par cette carte suffit à rendre tout le papier blanc. (None, False) si la
    page n'a pas assez de papier, ou un papier trop sombre, pour le savoir."""
    rien = (None, False)
    if img is None or img.isNull() or min(img.width(), img.height()) < 4 * CASE:
        return rien
    cases = _cases(img)
    clartes = sorted(sum(c) for _t, c in cases)
    # Départ : la moitié la plus claire de la page ; puis, à chaque tour, seules restent les cases proches de la surface.
    seuil = clartes[len(clartes) // 2] * 0.97
    papier = [p for p in cases if sum(p[1]) >= seuil]
    coefs = None
    for marge in (0.14, 0.10, 0.07, ECART, ECART, ECART):
        coefs = [_surface(papier, c) for c in range(3)]
        if None in coefs:
            return rien
        papier = [(t, c) for t, c in cases
                  if all(abs(c[k] - _valeur(coefs[k], t)) <= marge * max(1.0, _valeur(coefs[k], t)) for k in range(3))]
        if len(papier) < PART_MINI * len(cases):
            return rien
    larg, haut = 48, 64
    carte = bytearray()
    for y in range(haut):
        for x in range(larg):
            t = _termes((x + 0.5) / larg * 2 - 1, (y + 0.5) / haut * 2 - 1)
            for c in range(3):
                v = _valeur(coefs[c], t)
                if v < 90:                       # la surface s'effondre dans un coin : on n'éclaircit pas à l'aveugle
                    return rien
                carte.append(min(255, round(v)))
    pleine = QImage(bytes(carte), larg, haut, larg * 3, QImage.Format.Format_RGB888).copy().scaled(
        img.width(), img.height(), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
    ombres = sum(1 for t, c in cases if _dans_l_ombre(c, [_valeur(coef, t) for coef in coefs]))
    return (chemin, ombres <= OMBRE_MAXI * len(cases)) if pleine.save(chemin, "PPM") else rien


def filtre_papier_uni(larg, haut):
    """Arguments ImageMagick de la netteté en couleur d'une page au papier déjà uniforme : papier à 100 %, trait un peu renforcé,
    texte pâle foncé. Rien n'est comparé à un fond local : logos, encadrés et bandeaux restent unis.
    Un texte pâle se reconnaît au plus sombre de son voisinage (1 cm) : il est foncé jusqu'à deux fois. Ce qui est à peine
    plus sombre que le papier (fond teinté, verso qui transparaît) n'est pas renforcé, ni une couleur franche."""
    k = max(larg, haut) / 3508.0
    trait, autour = max(1, round(3 * k)), max(2, round(15 * k))
    return ["-level", "2%,96%", "-unsharp", f"0x{max(0.4, 0.8 * k):.2f}+0.5+0.02", "-negate",                       # [0] encre
            "(", "+clone", "-colorspace", "Gray", "-morphology", "Dilate", f"Disk:{trait}", "-filter", "Box", "-resize", "12.5%",
            "-morphology", "Dilate", f"Disk:{autour}", "-blur", f"0x{max(1.0, 5 * k):.2f}", ")",                      # [1] encre la plus sombre autour
            "(", "-clone", "1", "-evaluate", "Multiply", "1.18", "-evaluate", "Max", "50%", ")",                     # [2] renfort (diviseur)
            "(", "-clone", "1", "-level", "18%,28%", "-negate", ")",                                              # [3] trop pâle : pas de renfort
            "(", "-clone", "2", "-clone", "3", "-compose", "Lighten", "-composite", "-filter", "Triangle", "-resize", f"{larg}x{haut}!", ")",      # [4]
            "(", "-clone", "0", "-negate", "-colorspace", "HCL", "-channel", "G", "-separate", "+channel",
            "-blur", f"0x{max(0.5, 1.5 * k):.2f}", "-level", "12%,22%", ")",                                       # [5] couleur franche : pas de renfort
            "(", "-clone", "0", "-colorspace", "Gray", "-level", "8%,16%", "-negate", ")",                         # [6] fond teinté pâle : pas de renfort
            "(", "-clone", "4-6", "-evaluate-sequence", "Max", ")",
            "-delete", "1-6", "-compose", "Divide_Src", "-composite", "-negate"]
