#!/usr/bin/env python3
"""Étalonnage d'une imprimante : mire à imprimer, lecture de la mire numérisée, calcul des courbes de correction.

Principe : on imprime une feuille de plages de couleur connues, on la numérise sur la vitre (réglages imposés), on lit
la couleur obtenue pour chaque plage, et on en déduit, canal par canal (rouge, vert, bleu), la courbe qui ramène
l'impression vers les valeurs d'origine, plus un réglage de saturation. La correction ne sert qu'à l'impression.

Limite assumée : la mesure passe par le scanner. Il faut étalonner avec le scanner qu'on utilise pour numériser ses
documents ; c'est la chaîne « scanner → impression » qui est rapprochée de l'original, pas la couleur « absolue ».

Module sans interface : seules les fonctions d'image utilisent QImage (PyQt6.QtGui).
"""
import datetime
import json
import math
import os

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QImage, QPainter

PAGE_W, PAGE_H = 210.0, 297.0                 # A4, en mm
MARKERS = {"tl": (15.0, 15.0, 22.0), "tr": (195.0, 15.0, 12.0), "bl": (15.0, 282.0, 12.0), "br": (195.0, 282.0, 12.0)}
GRID_X0, GRID_Y0, PITCH, PATCH = 25.0, 40.0, 20.0, 16.0
COLS = 8
PAPER_ZONE = (35.0, 185.0, 175.0, 255.0)       # zone laissée blanche : le papier seul (x0, y0, x1, y1)
MIN_DPI = 200
SCAN_DPI = 300


# ───────────────────────── définition de la mire ─────────────────────────
def gray_levels():
    return [round(i * 255 / 31) for i in range(32)]


def patch_colors():
    """Liste ordonnée des plages : (genre, (r, g, b)). 32 gris, 8 teintes pastel, 8 teintes franches."""
    out = [("gray", (v, v, v)) for v in gray_levels()]
    for k in range(8):                                    # teintes à environ 45 % de saturation
        c = QColor.fromHsvF(k / 8.0, 0.45, 0.85)
        out.append(("pastel", (c.red(), c.green(), c.blue())))
    franches = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (0, 255, 255), (255, 0, 255), (255, 255, 0),
                (224, 172, 105), (135, 180, 230)]
    out += [("vivid", c) for c in franches]
    return out


def patch_rect_mm(index):
    """Rectangle (x, y, côté) de la plage n° index sur la page, en mm."""
    row, col = divmod(index, COLS)
    return GRID_X0 + col * PITCH + (PITCH - PATCH) / 2, GRID_Y0 + row * PITCH + (PITCH - PATCH) / 2, PATCH


def make_chart(dpi=SCAN_DPI):
    """Image de la mire (A4, blanc, repères noirs dans les quatre coins)."""
    k = dpi / 25.4
    img = QImage(int(round(PAGE_W * k)), int(round(PAGE_H * k)), QImage.Format.Format_RGB32)
    img.fill(QColor(255, 255, 255))
    p = QPainter(img)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(0, 0, 0))
    for cx, cy, side in MARKERS.values():
        p.drawRect(QRectF((cx - side / 2) * k, (cy - side / 2) * k, side * k, side * k))
    for i, (_kind, (r, g, b)) in enumerate(patch_colors()):
        x, y, s = patch_rect_mm(i)
        p.setBrush(QColor(r, g, b))
        p.drawRect(QRectF(x * k, y * k, s * k, s * k))
    p.setPen(QColor(0, 0, 0))
    f = QFont("Sans Serif")
    f.setPixelSize(int(3.4 * k))
    p.setFont(f)
    p.drawText(QRectF(28 * k, 8 * k, 154 * k, 22 * k), int(Qt.AlignmentFlag.AlignCenter),
               "Mire d'étalonnage de l'imprimante\nNe pas plier, ne rien écrire dessus")
    f.setPixelSize(int(2.6 * k))
    p.setFont(f)
    p.drawText(QRectF(30 * k, 262 * k, 150 * k, 8 * k), int(Qt.AlignmentFlag.AlignCenter),
               "Zone blanche volontaire : elle sert à mesurer le papier")
    p.end()
    return img


# ───────────────────────── repérage de la mire dans le scan ─────────────────────────
def _solve(a, b):
    """Résout a·x = b (élimination de Gauss, matrices carrées petites)."""
    n = len(a)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(m[r][c]))
        if abs(m[piv][c]) < 1e-12:
            raise ValueError("système singulier")
        m[c], m[piv] = m[piv], m[c]
        for r in range(n):
            if r != c:
                f = m[r][c] / m[c][c]
                for j in range(c, n + 1):
                    m[r][j] -= f * m[c][j]
    return [m[i][n] / m[i][i] for i in range(n)]


def fit_affine(pairs):
    """Transformation affine (mm de la page -> pixels du scan) par moindres carrés. pairs = [((mx, my), (px, py))]."""
    ata = [[0.0] * 3 for _ in range(3)]
    atx, aty = [0.0] * 3, [0.0] * 3
    for (mx, my), (px, py) in pairs:
        v = (mx, my, 1.0)
        for i in range(3):
            for j in range(3):
                ata[i][j] += v[i] * v[j]
            atx[i] += v[i] * px
            aty[i] += v[i] * py
    cx, cy = _solve(ata, atx), _solve(ata, aty)
    return cx, cy


def apply_affine(t, mx, my):
    cx, cy = t
    return cx[0] * mx + cx[1] * my + cx[2], cy[0] * mx + cy[1] * my + cy[2]


def _find_squares(img):
    """Carrés noirs pleins de l'image : [(centre_x, centre_y, côté)] en pixels de l'image d'origine."""
    f = max(1, round(img.width() / 700))
    small = img.scaled(img.width() // f, img.height() // f, Qt.AspectRatioMode.IgnoreAspectRatio,
                       Qt.TransformationMode.SmoothTransformation).convertToFormat(QImage.Format.Format_Grayscale8)
    w, h = small.width(), small.height()
    stride = small.bytesPerLine()
    data = bytes(small.constBits().asarray(stride * h))
    dark = set()
    for y in range(h):
        row = data[y * stride:y * stride + w]
        base = y * w
        for x, v in enumerate(row):
            if v < 90:
                dark.add(base + x)
    seen, found = set(), []
    for start in dark:
        if start in seen:
            continue
        stack, comp = [start], []
        seen.add(start)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            cy, cx = divmod(cur, w)
            for nb in ((cur - 1) if cx > 0 else -1, (cur + 1) if cx < w - 1 else -1,
                       cur - w if cy > 0 else -1, cur + w if cy < h - 1 else -1):
                if nb >= 0 and nb in dark and nb not in seen:
                    seen.add(nb)
                    stack.append(nb)
        if len(comp) < 60:
            continue
        xs = [c % w for c in comp]
        ys = [c // w for c in comp]
        bw, bh = max(xs) - min(xs) + 1, max(ys) - min(ys) + 1
        if bw < 6 or bh < 6 or not 0.75 <= bw / bh <= 1.33:
            continue
        if len(comp) / (bw * bh) < 0.8:                     # un carré plein, pas un texte ni un bord
            continue
        found.append(((min(xs) + max(xs) + 1) / 2 * f, (min(ys) + max(ys) + 1) / 2 * f, (bw + bh) / 2 * f))
    return found


def locate(img):
    """Repère la mire. Renvoie (transformation, mm_par_pixel, erreur_max_mm, problèmes) ; transformation = None
    si la mire n'est pas trouvée. Les problèmes sont des phrases destinées à l'utilisateur."""
    problems = []
    squares = _find_squares(img)
    if len(squares) < 4:
        return None, 0, 0, ["Les quatre repères noirs des coins ne sont pas tous visibles : la feuille est peut-être "
                            "coupée par le bord de la vitre, mal posée, ou le scan est trop sombre."]
    squares.sort(key=lambda s: -s[2])
    best = None
    for big in squares[:3]:
        others = [s for s in squares if s is not big and 0.42 * big[2] <= s[2] <= 0.68 * big[2]]
        if len(others) < 3:
            continue
        for combo in _triples(others):
            dist = sorted(combo, key=lambda s: math.hypot(s[0] - big[0], s[1] - big[1]))
            tr, bl, br = dist
            d = [math.hypot(s[0] - big[0], s[1] - big[1]) for s in dist]
            ref = [180.0, 267.0, math.hypot(180.0, 267.0)]
            ratio = [d[i] / ref[i] for i in range(3)]
            spread = max(ratio) / min(ratio)
            if spread < 1.06 and (best is None or spread < best[0]):
                best = (spread, big, tr, bl, br)
    if best is None:
        return None, 0, 0, ["Les repères des coins ne forment pas le bon rectangle : la feuille est déformée, pliée ou "
                            "a bougé pendant le scan."]
    _s, big, tr, bl, br = best
    pairs = [((MARKERS["tl"][0], MARKERS["tl"][1]), (big[0], big[1])), ((MARKERS["tr"][0], MARKERS["tr"][1]), (tr[0], tr[1])),
             ((MARKERS["bl"][0], MARKERS["bl"][1]), (bl[0], bl[1])), ((MARKERS["br"][0], MARKERS["br"][1]), (br[0], br[1]))]
    t = fit_affine(pairs)
    mm_per_px = 1.0 / math.sqrt(abs(t[0][0] * t[1][1] - t[0][1] * t[1][0]))
    err = 0.0
    for (mx, my), (px, py) in pairs:
        ax, ay = apply_affine(t, mx, my)
        err = max(err, math.hypot(ax - px, ay - py) * mm_per_px)
    # Repère en haut à gauche : c'est lui qui donne le sens de la feuille (posée à l'envers ou en travers = sans gravité).
    if err > 0.8:
        problems.append("La feuille semble déformée ou a bougé pendant le scan (les repères ne tombent pas juste).")
    return t, mm_per_px, err, problems


def _triples(items):
    if len(items) == 3:
        yield tuple(items)
        return
    n = len(items)
    for i in range(n):
        for j in range(i + 1, n):
            for k in range(j + 1, n):
                yield (items[i], items[j], items[k])


# ───────────────────────── lecture des plages ─────────────────────────
def _median(vals):
    vals = sorted(vals)
    return vals[len(vals) // 2]


def read_region(img, t, x0, y0, x1, y1, n=7):
    """Couleur médiane (r, g, b) et dispersion maximale d'une zone de la page (mm), lue sur n×n points.
    Chaque point est la **moyenne d'un petit carré** (environ 1 mm) et non un pixel isolé : la trame d'une imprimante à jet
    d'encre (points de couleur) ne compte pas comme « rayure » ; de vraies bandes, rayures ou taches, elles, changent la
    moyenne d'un point à l'autre."""
    chans = ([], [], [])
    ax, ay = apply_affine(t, x0, y0)
    bx, by = apply_affine(t, x0 + 1.0, y0)
    half = max(1, int(round(0.5 * ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5)))
    for i in range(n):
        for j in range(n):
            mx = x0 + (x1 - x0) * (i + 0.5) / n
            my = y0 + (y1 - y0) * (j + 0.5) / n
            px, py = apply_affine(t, mx, my)
            ix, iy = int(round(px)), int(round(py))
            if not (0 <= ix < img.width() and 0 <= iy < img.height()):
                continue
            sr = sg = sb = cnt = 0
            for yy in range(max(0, iy - half), min(img.height(), iy + half + 1), 2):
                for xx in range(max(0, ix - half), min(img.width(), ix + half + 1), 2):
                    c = QColor(img.pixel(xx, yy))
                    sr += c.red()
                    sg += c.green()
                    sb += c.blue()
                    cnt += 1
            if cnt:
                chans[0].append(sr / cnt)
                chans[1].append(sg / cnt)
                chans[2].append(sb / cnt)
    if not chans[0]:
        return (0, 0, 0), 255
    med = tuple(int(round(_median(c))) for c in chans)
    spread = max(max(c) - min(c) for c in chans)
    return med, spread


def read_chart(img, dpi=SCAN_DPI):
    """Lit la mire dans un scan. Renvoie un dict : ok (bool), problems (phrases), patches [(genre, nominal, mesuré)],
    paper (r, g, b), scale_ratio (échelle d'impression, 1 = 100 %)."""
    res = {"ok": False, "problems": [], "patches": [], "spreads": [], "paper": (255, 255, 255), "scale_ratio": 1.0}
    t, mm_px, err, probs = locate(img)
    res["problems"] += probs
    if t is None:
        return res
    px_per_mm_expected = dpi / 25.4
    measured_px_per_mm = 1.0 / mm_px
    res["scale_ratio"] = measured_px_per_mm / px_per_mm_expected
    if res["scale_ratio"] < 0.8 or res["scale_ratio"] > 1.25:
        res["problems"].append("La mire n'a pas la taille attendue : le scan n'est pas à 300 ppp, ou l'impression a été "
                               "agrandie ou réduite.")
    # Taille réelle de la mire sur le papier : la mire doit avoir été imprimée à 100 % (sinon l'imprimante a réduit).
    paper, pspread = read_region(img, t, *PAPER_ZONE)
    res["paper"] = paper
    if min(paper) < 170:
        res["problems"].append("Le papier ressort gris ou sombre sur le scan : couvercle mal fermé, ou scanner qui "
                               "assombrit l'image.")
    if pspread > 40:
        res["problems"].append("Le papier n'est pas uniforme sur le scan (traces, ombres ou poussière sur la vitre).")
    bad = 0
    for i, (kind, nominal) in enumerate(patch_colors()):
        x, y, s = patch_rect_mm(i)
        m = s * 0.2
        med, spread = read_region(img, t, x + m, y + m, x + s - m, y + s - m)
        if spread > 45:
            bad += 1
        res["spreads"].append(round(spread, 1))
        res["patches"].append((kind, nominal, med))
    if bad > 3:
        res["problems"].append(f"{bad} plages de couleur sont irrégulières (rayures, bandes ou taches) : "
                               "l'impression ou la vitre sont à nettoyer.")
    grays = [m for k, _n, m in res["patches"] if k == "gray"]
    inversions = sum(1 for a, b in zip(grays, grays[1:], strict=False) if sum(b) < sum(a) - 24)
    if inversions > 3:
        res["problems"].append("Les gris ne se suivent pas dans l'ordre attendu : la feuille n'est sans doute pas la bonne "
                               "ou le scan applique une correction automatique.")
    res["ok"] = not res["problems"]
    return res


# ───────────────────────── calcul de la correction ─────────────────────────
def _monotone(values):
    """Rend la suite croissante (moyenne des blocs qui reculent)."""
    blocks = []
    for v in values:
        blocks.append([v, 1])
        while len(blocks) > 1 and blocks[-2][0] / blocks[-2][1] > blocks[-1][0] / blocks[-1][1]:
            b = blocks.pop()
            blocks[-1][0] += b[0]
            blocks[-1][1] += b[1]
    out = []
    for total, n in blocks:
        out += [total / n] * n
    return out


def _invert(xs, ys, target):
    """x tel que y(x) = target, par interpolation linéaire de la courbe croissante (xs, ys)."""
    if target <= ys[0]:
        return xs[0]
    if target >= ys[-1]:
        return xs[-1]
    for i in range(1, len(xs)):
        if target <= ys[i]:
            span = ys[i] - ys[i - 1]
            if span <= 1e-9:
                return xs[i]
            return xs[i - 1] + (xs[i] - xs[i - 1]) * (target - ys[i - 1]) / span
    return xs[-1]


def _hsv_sat(rgb):
    mx, mn = max(rgb), min(rgb)
    return 0.0 if mx <= 0 else (mx - mn) / mx


def compute_correction(reading):
    """À partir de read_chart(), renvoie {"curves": {"R": [256], "G": [256], "B": [256]}, "sat": pourcentage,
    "stats": {...}}. Les courbes donnent, pour chaque valeur d'origine, la valeur à envoyer à l'imprimante."""
    patches = reading["patches"]
    grays = sorted(((nom[0], med) for kind, nom, med in patches if kind == "gray"), key=lambda a: a[0])
    xs = [g[0] for g in grays]
    curves, white, black = {}, [], []
    for ci, name in enumerate("RGB"):
        ys = _monotone([g[1][ci] for g in grays])
        w = max(ys[-1], reading["paper"][ci])
        k = ys[0]
        white.append(w)
        black.append(k)
        rng = max(20.0, w - k)
        f = []
        for v in range(256):
            target = k + (v / 255.0) * rng
            f.append(_invert(xs, ys, target))
        f[0], f[255] = 0.0, 255.0
        for v in range(250, 256):                             # le blanc reste du papier nu
            f[v] = float(v) if v >= 250 else f[v]
        f = [min(max(f[v], v - 60), v + 60) for v in range(256)]
        smooth = []
        for v in range(256):
            window = f[max(0, v - 2):v + 3]
            smooth.append(sum(window) / len(window))
        smooth[0], smooth[255] = 0.0, 255.0
        # croissante sans palier excessif
        for v in range(1, 256):
            smooth[v] = max(smooth[v], smooth[v - 1])
        curves[name] = [int(round(min(255, max(0, c)))) for c in smooth]
    ratios = []
    for kind, nom, med in patches:
        if kind != "pastel":
            continue
        norm = tuple(min(255.0, max(0.0, (med[i] - black[i]) / max(20.0, white[i] - black[i]) * 255.0)) for i in range(3))
        s_meas, s_nom = _hsv_sat(norm), _hsv_sat(nom)
        if s_meas > 0.03 and s_nom > 0:
            ratios.append(s_nom / s_meas)
    sat = 100.0
    if ratios:
        sat = min(135.0, max(100.0, 100.0 * (sum(ratios) / len(ratios))))
    dev = max(abs(curves[c][v] - v) for c in "RGB" for v in range(256))
    cast = max(white) - min(white)
    return {"curves": curves, "sat": int(round(sat)),
            "stats": {"max_shift": dev, "paper": list(reading["paper"]), "paper_cast": cast, "black": list(black)}}


def describe(corr):
    """Résumé en français de ce que l'étalonnage corrige (pour l'utilisateur)."""
    st = corr["stats"]
    parts = []
    r, g, b = (sum(corr["curves"][c][64:192]) / 128.0 - 128 for c in "RGB")
    names = {"R": "rouge", "G": "vert", "B": "bleu"}
    for c, d in zip("RGB", (r, g, b), strict=True):
        if abs(d) >= 3:
            parts.append(f"{names[c]} {'renforcé' if d > 0 else 'atténué'} dans les tons moyens")
    if st["paper_cast"] >= 12:
        parts.append("dominante de couleur du papier compensée")
    if corr["sat"] >= 104:
        parts.append(f"couleurs {corr['sat'] - 100} % plus saturées")
    return "; ".join(parts) if parts else "écart faible entre votre impression et l'original"


# ───────────────────────── application ─────────────────────────
def make_clut(corr, path):
    """Écrit une image 256×1 : table de correspondance par canal, utilisable avec « convert in.png clut.png -clut »."""
    im = QImage(256, 1, QImage.Format.Format_RGB32)
    for v in range(256):
        im.setPixelColor(v, 0, QColor(corr["curves"]["R"][v], corr["curves"]["G"][v], corr["curves"]["B"][v]))
    return im.save(path, "PNG")


def apply_to_image(img, corr):
    """Applique la correction à une QImage (utile aux tests et aux petits aperçus ; l'impression passe par ImageMagick)."""
    out = img.convertToFormat(QImage.Format.Format_RGB32)
    lr, lg, lb = corr["curves"]["R"], corr["curves"]["G"], corr["curves"]["B"]
    for y in range(out.height()):
        for x in range(out.width()):
            c = QColor(out.pixel(x, y))
            out.setPixelColor(x, y, QColor(lr[c.red()], lg[c.green()], lb[c.blue()]))
    return out


# ───────────────────────── mémorisation par imprimante ─────────────────────────
def save_for(prefs, queue, corr, scanner="", resolution=SCAN_DPI):
    """Place l'étalonnage de la file `queue` dans le dictionnaire de réglages (à enregistrer ensuite)."""
    prefs.setdefault("calibration", {})[queue] = {
        "version": 1, "date": datetime.date.today().isoformat(), "curves": corr["curves"], "sat": corr["sat"],
        "scanner": scanner, "resolution": resolution, "summary": describe(corr)}
    return prefs


def load_for(prefs, queue):
    """Étalonnage mémorisé pour la file, ou None s'il manque ou s'il est illisible."""
    cal = (prefs.get("calibration") or {}).get(queue)
    try:
        if cal and all(len(cal["curves"][c]) == 256 for c in "RGB"):
            return cal
    except (KeyError, TypeError):
        pass
    return None


def forget(prefs, queue):
    (prefs.get("calibration") or {}).pop(queue, None)
    return prefs


def dump(corr):                                            # aide au dépannage
    return json.dumps({"sat": corr["sat"], "stats": corr["stats"]}, ensure_ascii=False)


def exists(path):
    return os.path.isfile(path)
