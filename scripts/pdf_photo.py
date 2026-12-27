"""Reconnaître une photo : page entière (la netteté des documents n'y est pas cochée d'office) ou photo et
carte posées sur une page (pièce d'identité…), qui demandent une netteté légère."""
import os
import subprocess

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage

COTE = 256          # côté le plus long de l'image examinée
CASE = 8            # côté des cases, en points de cette image
PART_PAPIER = 0.25  # en dessous, la page n'a pas assez de papier pour être un document (dans le doute : document)
PART_PHOTO = 0.02   # plus petite photo ou carte posée sur une page, en part de la page (sur une feuille A4 : photo d'identité 2,5 %, carte 7 %)
NUANCES = 40        # écart entre les points clairs et sombres d'une photo (sur 255) ; un aplat imprimé puis numérisé en a bien moins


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


def _zones(data, larg, haut, seuil):
    """Zones d'un seul tenant plus sombres que seuil, sans toucher le bord : (points triés, x, y, largeur, hauteur)."""
    vus = bytearray(1 if v >= seuil else 0 for v in data)
    zones = []
    for depart in range(larg * haut):
        if vus[depart]:
            continue
        vus[depart] = 1
        pile, points, xs, ys = [depart], [], [], []
        while pile:
            i = pile.pop()
            y, x = divmod(i, larg)
            points.append(data[i])
            xs.append(x)
            ys.append(y)
            for j, dedans in ((i - 1, x > 0), (i + 1, x < larg - 1), (i - larg, y > 0), (i + larg, y < haut - 1)):
                if dedans and not vus[j]:
                    vus[j] = 1
                    pile.append(j)
        if min(xs) > 0 and max(xs) < larg - 1 and min(ys) > 0 and max(ys) < haut - 1:
            zones.append((sorted(points), min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1))
    return zones


def zones_photo(img, work_dir, tag):
    """Photos et cartes (pièce d'identité, permis…) posées sur la page : [(x, y, largeur, hauteur)] en part de la page. Une zone plus sombre que le papier une
    fois les lettres et les traits effacés, et pleine de nuances. Un logo, une case ou un bandeau est uni ; une ombre de
    numérisation touche le bord. C'est aussi un rectangle plein, cherché à plusieurs clartés ; clair, il est moins
    large que la page (sinon c'est un tableau) ; trop mince, c'est un bandeau. Se calcule sur 1000 points de haut."""
    src, out = os.path.join(work_dir, f"ph-src-{tag}.ppm"), os.path.join(work_dir, f"ph-{tag}.pgm")
    k = 1000.0 / max(img.width(), img.height())
    w, h = max(1, round(img.width() * k)), max(1, round(img.height() * k))
    img.scaled(w, h, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation).save(src, "PPM")
    cmd = ["convert", src,
           "(", "+clone", "-filter", "Box", "-resize", "2%", "-morphology", "Dilate", "Disk:20", "-filter", "Triangle", "-resize", f"{w}x{h}!", ")",
           "-compose", "Divide_Src", "-composite",                              # couleur rapportée au papier
           "-separate", "-evaluate-sequence", "Min",                            # canal le plus sombre : une teinte pâle s'y voit mieux qu'en gris
           "-morphology", "Close", "Disk:5", "-filter", "Box", "-resize", "25%", out]   # lettres et traits effacés
    try:
        subprocess.run(cmd, check=True, capture_output=True, timeout=120)
    except (OSError, subprocess.SubprocessError):
        return []
    carte = QImage(out).convertToFormat(QImage.Format.Format_Grayscale8)
    if carte.isNull():
        return []
    larg, haut, pas = carte.width(), carte.height(), carte.bytesPerLine()
    ptr = carte.constBits()
    ptr.setsize(pas * haut)
    brut = bytes(ptr)
    data = b"".join(brut[y * pas:y * pas + larg] for y in range(haut))
    trouvees = []
    for clarte in (90, 86, 82, 78, 72):                  # la plus claire d'abord : la carte entière, plutôt que sa photo seule
        for points, x, y, lz, hz in _zones(data, larg, haut, clarte * 255 // 100):
            if any(zx <= x and zy <= y and x + lz <= zx + zl and y + hz <= zy + zh for zx, zy, zl, zh in trouvees):
                continue
            n = len(points)
            if (n >= PART_PHOTO * larg * haut and n >= 0.8 * lz * hz and points[n * 9 // 10] - points[n // 20] >= NUANCES
                    and min(lz, hz) >= 0.08 * larg and (clarte == 72 or lz <= 0.6 * larg)):
                trouvees.append((x, y, lz, hz))
    return [(x / larg, y / haut, lz / larg, hz / haut) for x, y, lz, hz in trouvees]
