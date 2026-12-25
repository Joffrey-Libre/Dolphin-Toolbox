"""Reconnaître une photo, pour ne pas lui appliquer d'office la netteté des documents (papier blanchi, texte noirci)."""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage

COTE = 256          # côté le plus long de l'image examinée
CASE = 8            # côté des cases, en points de cette image
PART_PAPIER = 0.25  # en dessous, la page n'a pas assez de papier pour être un document (dans le doute : document)


def part_de_papier(img):
    """Part de la page couverte par du papier : cases claires et unies, de la teinte de papier la plus répandue. Une feuille
    jaunie ou un peu ombrée reste du papier ; un ciel, un mur ou un visage n'ont pas une seule teinte aussi étendue."""
    k = min(1.0, COTE / max(img.width(), img.height()))
    petit = img.scaled(max(1, round(img.width() * k)), max(1, round(img.height() * k)), Qt.AspectRatioMode.IgnoreAspectRatio,
                       Qt.TransformationMode.SmoothTransformation).convertToFormat(QImage.Format.Format_RGB888)
    pas = petit.bytesPerLine()
    ptr = petit.constBits()
    ptr.setsize(pas * petit.height())
    data = bytes(ptr)
    teintes = []
    for y in range(0, petit.height() - CASE + 1, CASE):
        lignes = [data[(y + j) * pas:(y + j) * pas + petit.width() * 3] for j in range(CASE)]
        for x in range(0, (petit.width() - CASE + 1) * 3, CASE * 3):
            # teinte claire de la case (3e quart des points) : le texte posé sur le papier ne la change pas
            tri = [sorted(b"".join(li[x + c:x + CASE * 3:3] for li in lignes)) for c in range(3)]
            uni = all(t[-3] - t[len(t) * 3 // 4] <= 10 for t in tri)      # le papier est lisse entre les lettres
            teintes.append(tuple(t[len(t) * 3 // 4] for t in tri) if uni else (0, 0, 0))
    claires = [t for t in teintes if sum(t) >= 330]
    if not claires:
        return 0.0
    # teinte la plus répandue, cherchée par paliers de 16, puis cases proches d'elle
    paliers = {}
    for t in claires:
        paliers.setdefault(tuple(v >> 4 for v in t), []).append(t)
    groupe = max(paliers.values(), key=len)
    ref = [sum(t[c] for t in groupe) / len(groupe) for c in range(3)]
    clarte = sum(ref) / 3.0
    papier = 0
    for t in claires:
        f = sum(t) / 3.0
        # une ombre change la clarté du papier (28 au plus), jamais sa teinte
        if abs(f - clarte) <= 28 and all(abs((t[c] - f) - (ref[c] - clarte)) <= 10 for c in range(3)):
            papier += 1
    return papier / len(teintes)


def est_photo(img):
    """Vrai si la page ressemble à une photo : trop peu de papier pour être un document."""
    return bool(img is not None and not img.isNull() and min(img.width(), img.height()) >= CASE
                and part_de_papier(img) < PART_PAPIER)
