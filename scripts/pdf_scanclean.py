"""Scanner et nettoyage des scans : appareils, plis, marques de bord, cadre de la feuille, détection du contenu, du sens et de l'inclinaison.

Module de l'éditeur de PDF (Boîte à outils Dolphin), extrait de pdf_page_picker.py : le code est identique."""
import sys
import os
import re
import subprocess
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import pdf_compress          # niveaux de compression (module partagé)
except ImportError:
    pdf_compress = None
try:
    import pdf_finish            # numéros, filigrane, mot de passe (module de l'éditeur)
except ImportError:
    pdf_finish = None            # sans lui, les boutons Finitions / Sécurité n'apparaissent pas
try:
    import pdf_ai                # masquage automatique (motifs fixes + assistant IA local facultatif)
except ImportError:
    pdf_ai = None                # sans lui, le bouton « Masquage auto » n'apparaît pas
try:
    import scan_tools            # options annoncées par le scanner, noms lisibles, profils
except ImportError:
    scan_tools = None
try:
    import pdf_print              # volet d'impression : imprimantes lisibles, recto-verso, couleurs, adresse de l'imprimante
except ImportError:
    pdf_print = None
try:
    import printer_calibration    # étalonnage de l'imprimante (mire, lecture du scan, courbes)
except ImportError:
    printer_calibration = None
try:
    import pdf_ai_review         # relecture de l'OCR et traduction par l'assistant IA (boutons visibles seulement si l'assistant est actif)
except ImportError:
    pdf_ai_review = None
try:
    import pdf_forms_ui          # remplir un formulaire (cerfa…) : fenêtre + moteur
except ImportError:
    pdf_forms_ui = None          # sans lui, le bouton Formulaire n'apparaît pas


try:
    from PyQt6.QtCore import Qt, QProcess, QRect, QRectF
    from PyQt6.QtGui import QPixmap, QTransform, QPainter, QColor, QImage
    from PyQt6.QtGui import qGray
except ImportError:
    print("ERREUR: python3-pyqt6 n'est pas installé.", file=sys.stderr)
    print(__import__("projet").CONSEIL_PYQT, file=sys.stderr)
    sys.exit(2)


from pdf_fixtext import (
    erase_fill_color,
)
from pdf_annot import (
    DEFAULT_PARAMS, render_pipeline, paper_color,
)
from pdf_papier import carte_du_papier
from pdf_photo import zones_photo


SCANIMAGE = ["scanimage"]          # programme de numérisation et ses premiers arguments (remplacé sous Windows)
SCAN_CANCEL_GRACE_MS = 8000        # délai laissé à scanimage pour annuler proprement avant d'être tué


def quit_loop_if_start_fails(process, loop):
    """QProcess n'émet PAS finished() quand le programme est introuvable
    (seulement errorOccurred) : une QEventLoop qui n'attend que finished
    ne rend alors jamais la main et la fenêtre reste figée. On ne réagit
    qu'à FailedToStart, pour ne pas perturber l'annulation normale
    (kill -> Crashed, déjà géré via finished)."""
    def on_error(error):
        if error == QProcess.ProcessError.FailedToStart:
            loop.quit()
    process.errorOccurred.connect(on_error)


SCAN_PREF_PATH = os.path.expanduser("~/.config/dolphin-scripts/scan_device.txt")


def load_preferred_scan_device():
    """Renvoie l'identifiant du scanner utilisé avec succès la
    dernière fois, ou None si rien n'est enregistré."""
    try:
        with open(SCAN_PREF_PATH, "r") as f:
            value = f.read().strip()
            return value if value else None
    except (OSError, IOError):
        return None


def save_preferred_scan_device(device_id):
    """Enregistre l'identifiant du scanner pour le présélectionner
    automatiquement la prochaine fois. Échec silencieux si le
    dossier de config n'est pas accessible - ce n'est pas critique."""
    try:
        os.makedirs(os.path.dirname(SCAN_PREF_PATH), exist_ok=True)
        with open(SCAN_PREF_PATH, "w") as f:
            f.write(device_id)
    except (OSError, IOError):
        pass


def parse_scanner_devices(scanimage_output):
    """Analyse la sortie de 'scanimage -L' pour extraire la liste des
    scanners détectés, sous forme de tuples (identifiant, nom affiché)."""
    devices = []
    for line in scanimage_output.splitlines():
        match = re.match(r"device `([^']+)' is a (.+)", line.strip())
        if match:
            device_id, description = match.groups()
            devices.append((device_id, description))
    return devices


# ---------------------------------------------------------------------------
# Détection du contenu d'une page scannée (pour rogner le blanc autour)
# ---------------------------------------------------------------------------
# Un document posé sur la vitre d'un scanner (chèque, carte d'identité...) ne
# remplit qu'une petite partie de la feuille : le reste est du blanc. Empilées
# telles quelles, deux feuilles donnent une page très haute et le contenu
# s'imprime à moitié de sa taille. On détecte donc où est vraiment le contenu.
#
# Méthode : le CONTRASTE LOCAL (écart entre l'image et une version très floue
# d'elle-même), et non un niveau de gris absolu. Un niveau absolu échoue : le
# fond du scanner varie d'une feuille à l'autre (255 sur l'une, 248 sur
# l'autre) et s'assombrit en dégradé près des bords, alors que le verso d'un
# chèque, très pâle, n'est que de quelques niveaux plus sombre que le fond.
# Le contraste local ignore les dégradés lents mais voit les bords et les
# détails. Uniquement avec Qt (déjà requis) : ni PIL ni numpy.
#
# Prudence : on préfère garder un peu trop de blanc que couper du contenu.
#   - un liseré de 3,5 % sur chaque bord est ignoré (lignes d'ombre du
#     scanner) ; si du contenu touche ce liseré, ce côté n'est PAS rogné ;
#   - les petits points isolés (poussière) ne comptent pas : seuls des
#     ensembles assez grands et continus sont retenus ;
#   - dans le doute (rien de net, ou presque toute la page) : pas de rognage.

def _content_segments(counts, min_count, max_gap, min_len):
    """Plus grand intervalle utile d'un profil de comptages (ou None).
    Un indice est "utile" si son comptage atteint min_count ; les trous de
    moins de max_gap sont comblés (espaces entre lettres, entre lignes) ; les
    ensembles plus courts que min_len (traits fins, poussière) sont ignorés."""
    flags = [c >= min_count for c in counts]
    n = len(flags)
    runs = []
    i = 0
    while i < n:
        if flags[i]:
            j = i
            while j + 1 < n and flags[j + 1]:
                j += 1
            runs.append([i, j])
            i = j + 1
        else:
            i += 1
    merged = []
    for run in runs:
        if merged and run[0] - merged[-1][1] - 1 <= max_gap:
            merged[-1][1] = run[1]
        else:
            merged.append(run)
    big = [r for r in merged if r[1] - r[0] + 1 >= min_len]
    if not big:
        return None
    return big[0][0], big[-1][1]


def find_content_bbox(image_path, rotation=0, max_side=700, contrast=3, frame=0.035):
    """Cadre (x0, y0, x1, y1) qui contient tout le contenu de la page, en
    pixels de l'image APRÈS rotation (rotation = degrés horaires, comme celle
    faite dans la visionneuse) ; None si on ne peut pas rogner sans risque."""
    img = QImage(image_path)
    if img.isNull() or img.width() < 50 or img.height() < 50:
        return None
    if rotation % 360:
        img = img.transformed(QTransform().rotate(rotation),
                              Qt.TransformationMode.SmoothTransformation)
    width, height = img.width(), img.height()
    k = min(1.0, max_side / max(width, height))
    sw, sh = max(16, round(width * k)), max(16, round(height * k))
    smooth = Qt.TransformationMode.SmoothTransformation
    ignore = Qt.AspectRatioMode.IgnoreAspectRatio

    # Image réduite posée sur fond blanc (les PNG transparents ne deviennent
    # pas du "contenu noir"), puis différence avec sa version très floue.
    small = QImage(sw, sh, QImage.Format.Format_RGB32)
    small.fill(QColor(255, 255, 255))
    painter = QPainter(small)
    painter.drawImage(0, 0, img.scaled(sw, sh, ignore, smooth))
    painter.end()
    blurred = small.scaled(max(2, sw // 12), max(2, sh // 12), ignore, smooth) \
                   .scaled(sw, sh, ignore, smooth)
    diff = QImage(small)
    painter = QPainter(diff)
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Difference)
    painter.drawImage(0, 0, blurred)
    painter.end()
    gray = diff.convertToFormat(QImage.Format.Format_Grayscale8)
    bpl = gray.bytesPerLine()
    ptr = gray.constBits()
    ptr.setsize(gray.sizeInBytes())
    raw = bytes(ptr)

    fx, fy = max(2, int(frame * sw)), max(2, int(frame * sh))
    rw, rh = sw - 2 * fx, sh - 2 * fy
    table = bytes(1 if v > contrast else 0 for v in range(256))
    region = [raw[y * bpl + fx: y * bpl + fx + rw].translate(table)
              for y in range(fy, fy + rh)]
    joined = b"".join(region)
    row_counts = [r.count(1) for r in region]
    col_counts = [joined[x::rw].count(1) for x in range(rw)]

    xs = _content_segments(col_counts, max(4, int(0.015 * rh)),
                           max(3, int(0.015 * rw)), max(6, int(0.03 * rw)))
    ys = _content_segments(row_counts, max(4, int(0.015 * rw)),
                           max(3, int(0.015 * rh)), max(6, int(0.03 * rh)))
    if not xs or not ys:
        return None

    def to_full(seg, offset, size_r, dim):
        # Un côté qui touche le liseré ignoré n'est pas rogné (prudence)
        lo = 0 if seg[0] == 0 else int((seg[0] + offset) / k)
        hi = dim - 1 if seg[1] == size_r - 1 else int((seg[1] + offset + 1) / k) - 1
        return max(0, lo), min(dim - 1, hi)

    x0, x1 = to_full(xs, fx, rw, width)
    y0, y1 = to_full(ys, fy, rh, height)
    if (x1 - x0 + 1) * (y1 - y0 + 1) < 0.04 * width * height:
        return None   # quasi rien de net : probablement du bruit, on ne rogne pas
    return x0, y0, x1, y1


def content_crop_geometry(image_path, dpi, margin_mm=6, rotation=0):
    """Géométrie ImageMagick "LxH+X+Y" du contenu + une marge blanche de
    margin_mm millimètres, ou None s'il n'y a rien d'utile à rogner.
    La géométrie est exprimée sur l'image déjà pivotée de `rotation`."""
    box = find_content_bbox(image_path, rotation=rotation)
    if box is None:
        return None
    probe = QImage(image_path)
    width, height = probe.width(), probe.height()
    if rotation % 180 == 90:
        width, height = height, width
    margin = round(margin_mm / 25.4 * (dpi or 150))
    x0, y0 = max(0, box[0] - margin), max(0, box[1] - margin)
    x1, y1 = min(width - 1, box[2] + margin), min(height - 1, box[3] + margin)
    cw, ch = x1 - x0 + 1, y1 - y0 + 1
    if cw >= 0.98 * width and ch >= 0.98 * height:
        return None   # le contenu remplit déjà la page : rien à gagner
    return f"{cw}x{ch}+{x0}+{y0}"


def _drawn_spans(data, bpl, sw, sh, limit, near, zone=0.025):
    """Endroits de chaque bord où un DESSIN ou une lettre touche le bord à `near` pixels près (pas une bande du
    scanner) : par côté, une suite de 0 et de 1 le long du bord de l'image grise sw × sh."""
    spans = {"left": bytearray(sh), "right": bytearray(sh), "top": bytearray(sw), "bottom": bytearray(sw)}
    mx, my = max(1, round(sw * zone)), max(1, round(sh * zone))
    for area in _edge_zones(data, bpl, sw, sh, limit, near):
        if _scanner_band(area, sw, sh, near):
            continue
        for i in area:
            y, x = divmod(i, sw)
            if x < mx:
                spans["left"][y] = 1
            if x >= sw - mx:
                spans["right"][y] = 1
            if y < my:
                spans["top"][x] = 1
            if y >= sh - my:
                spans["bottom"][x] = 1
    return spans


def _fine_edge_streaks(img, paper, zone=0.025, min_dark=0.30, block=10, max_share=None, drawn=None):
    """Profondeur (pixels de `img`) des traits fins ou interrompus collés aux bords, par côté. Chaque ligne de pixels
    de la zone extérieure est lue en entier ; elle compte comme « trait » si au moins `min_dark` de ses blocs de
    `block` pixels contiennent un pixel sombre (le minimum du bloc, donc un trait de 1 à 3 pixels même pâle ou
    interrompu est vu). `drawn` : endroits où un dessin touche le bord (voir _drawn_spans) ; ils ne comptent pas."""
    out = {"left": 0, "right": 0, "top": 0, "bottom": 0}
    width, height = img.width(), img.height()
    gray = img.convertToFormat(QImage.Format.Format_Grayscale8)
    bpl = gray.bytesPerLine()
    ptr = gray.constBits()
    ptr.setsize(bpl * height)
    data = bytes(ptr)
    thr = paper * 0.80

    def content_blocks(name, lo, hi):
        """Numéros des blocs du bord `name` occupés par un dessin, avec un bloc de garde de chaque côté."""
        span = (drawn or {}).get(name)
        if not span or not any(span):
            return frozenset()
        k = len(span) / (width if name in ("top", "bottom") else height)
        hit = {b for b in range((hi - lo) // block)
               if any(span[int((lo + b * block) * k):int((lo + (b + 1) * block) * k) + 1])}
        return frozenset(b + d for b in hit for d in (-1, 0, 1))

    def dark_share(line, skip):
        n = len(line) // block
        if n < 12:                   # bord de moins de 120 pixels : une vignette, pas une page scannée
            return 0.0
        return sum(1 for b in range(n) if b not in skip and min(line[b * block:(b + 1) * block]) < thr) / n

    touch = _touch_px(img)
    edge_dark = 0.10                                          # tout au bord, un trait en morceaux (feuille penchée) suffit

    def depth(name, get, count, lo, hi):
        last, gap = None, 0
        skip = content_blocks(name, lo, hi)
        for i in range(count):
            share = dark_share(get(i)[lo:hi], skip)
            if max_share is not None and last is None and i <= touch and share >= max_share:
                return 0                 # bord presque entièrement sombre : bandeau ou cadre, c'est du contenu
            if share >= min_dark or (last is None and i <= touch and share >= edge_dark):
                last, gap = i, 0
            elif last is not None:
                gap += 1
                if gap > 3:
                    break
            elif i >= touch:
                break                    # le trait doit toucher (ou presque) le bord
        return 0 if last is None else last + 3

    cols = int(width * zone)
    rows = int(height * zone)
    ylo, yhi = int(height * 0.10), int(height * 0.90)
    xlo, xhi = int(width * 0.10), int(width * 0.90)
    out["left"] = depth("left", lambda i: data[i::bpl][:height], cols, ylo, yhi)
    out["right"] = depth("right", lambda i: data[width - 1 - i::bpl][:height], cols, ylo, yhi)
    out["top"] = depth("top", lambda i: data[i * bpl:i * bpl + width], rows, xlo, xhi)
    out["bottom"] = depth("bottom", lambda i: data[(height - 1 - i) * bpl:(height - 1 - i) * bpl + width], rows, xlo, xhi)
    return out


def trim_edge_dashes(img):
    """Dernier passage de propreté sur une page déjà nettoyée/redressée : retire les petits tirets sombres restés à
    la toute dernière ligne de pixels d'un bord (reste d'un trait de scanner que le redressement a ramené au bord).
    Ne regarde que le 1,2 % extérieur, et seulement les lignes qui touchent le bord ; un bord presque entièrement
    sombre (bandeau, cadre) est du contenu et n'est pas touché. Renvoie (image, profondeurs retirées par côté)."""
    zero = {"top": 0, "bottom": 0, "left": 0, "right": 0}
    if img is None or img.isNull() or img.width() < 200 or img.height() < 200:
        return img, zero
    gray = img.convertToFormat(QImage.Format.Format_Grayscale8)
    bpl = gray.bytesPerLine()
    ptr = gray.constBits()
    ptr.setsize(bpl * gray.height())
    data = bytes(ptr)
    xs = range(int(gray.width() * 0.3), int(gray.width() * 0.7), 3)
    centre = sorted(data[y * bpl + x] for y in range(int(gray.height() * 0.3), int(gray.height() * 0.7), 3) for x in xs)
    if not centre:
        return img, zero
    paper = centre[int(len(centre) * 0.85)]
    if paper < 110:
        return img, zero                             # page sombre ou photo : on ne touche à rien
    fine = _fine_edge_streaks(img, paper, zone=0.012, min_dark=0.015, block=6, max_share=0.5)
    if not any(fine.values()):
        return img, zero
    x0, y0 = fine["left"], fine["top"]
    x1, y1 = img.width() - fine["right"], img.height() - fine["bottom"]
    if x1 - x0 < 100 or y1 - y0 < 100:
        return img, zero
    return img.copy(x0, y0, x1 - x0, y1 - y0), fine


def _bits_dilate(m, r):
    """Dilatation horizontale (r bits de chaque côté) d'une ligne de pixels codée en entier."""
    out = m
    for k in range(1, r + 1):
        out |= (m << k) | (m >> k)
    return out


def _bits_positions(m):
    """Positions des bits à 1 d'un entier (bit 0 = pixel 0)."""
    return [i for i, c in enumerate(bin(m)[:1:-1]) if c == "1"] if m else []


def clean_fold_region(img, rect, dpi=200, min_len_mm=6.0):
    """Efface, dans la zone `rect` (QRect, pixels de l'image), les traits de pliure et de salissure sans toucher
    au texte : les nuances claires (gris du pli, grain du papier) reprennent la couleur du fond, et les traits
    fins plus sombres qui courent sur au moins `min_len_mm` (le cœur du pli) sont effacés (les vrais traits
    fins de la zone, comme le bord d'un tableau, aussi) ; une lettre, trop courte, n'est jamais effacée. Les contours doux des lettres sont gardés. Renvoie une nouvelle QImage."""
    rect = rect.intersected(QRect(0, 0, img.width(), img.height()))
    if rect.width() < 12 or rect.height() < 12:
        return img
    horizontal = rect.width() >= rect.height()
    reg = img.copy(rect)
    if not horizontal:
        reg = reg.transformed(QTransform().rotate(90))
    bg = erase_fill_color(img, QRectF(rect))
    bg_gray = max(1, qGray(bg.rgb()))
    gray = reg.convertToFormat(QImage.Format.Format_Grayscale8)
    w, h = gray.width(), gray.height()
    ptr = gray.constBits()
    ptr.setsize(gray.sizeInBytes())
    data, bpl = bytes(ptr), gray.bytesPerLine()
    # Un pli scanné à 300 ppp est plus large et plus gris qu'à 200 : seuils plus bas, voisinage du texte plus serré
    dark_t, mid_t, light_t = bg_gray * 0.35, bg_gray * 0.80, bg_gray * 0.45
    guard = 1
    dark, mid, light = [], [], []
    for y in range(h):
        row = data[y * bpl:y * bpl + w]
        dark.append(int("".join("1" if v < dark_t else "0" for v in row)[::-1], 2))
        mid.append(int("".join("1" if v < mid_t else "0" for v in row)[::-1], 2))
        light.append(int("".join("1" if v >= light_t else "0" for v in row)[::-1], 2))
    zero = 0
    full = (1 << w) - 1
    reach = max(3, round(0.7 * dpi / 25.4))     # « trait fin » : rien de sombre à ≈ 0,7 mm au-dessus ni au-dessous
    min_len = max(10, round(min_len_mm * dpi / 25.4))
    # 1. cœur du pli : trait fin (rien de sombre ≈ 2 mm au-dessus ni au-dessous) et long (≥ min_len, trous comblés)
    cores = []
    for y in range(h):
        up = mid[y - reach] if y - reach >= 0 else zero
        dn = mid[y + reach] if y + reach < h else zero
        core = mid[y] & ~up & ~dn & full
        keep = zero
        if core:
            closed = _bits_dilate(core, 5)
            text = bin(closed)[2:][::-1]
            pos = 0
            for part in text.split("0"):
                if len(part) >= min_len:
                    start = text.find(part, pos)
                    piece = core & (((1 << len(part)) - 1) << start)
                    if bin(piece).count("1") >= 0.55 * len(part):      # un trait plein, pas des empattements de lettres alignés
                        keep |= piece
                pos += len(part) + 1
        cores.append(_bits_dilate(keep, 1) & mid[y] if keep else zero)
    # 2. voisinage du vrai texte (5 × 5 autour des pixels sombres qui ne sont pas du pli) : on n'y touche pas
    wide = [_bits_dilate(dark[y] & ~cores[y], guard) for y in range(h)]
    out = QImage(reg)
    n = 0
    for y in range(h):
        acc = zero
        for yy in range(max(0, y - guard), min(h, y + guard + 1)):
            acc |= wide[yy]
        kill = (light[y] & ~acc & full) | cores[y]
        for x in _bits_positions(kill):
            out.setPixelColor(x, y, bg)
            n += 1
    if not n:
        return img
    if not horizontal:
        out = out.transformed(QTransform().rotate(-90))
    res = QImage(img)
    painter = QPainter(res)
    painter.drawImage(rect.topLeft(), out)
    painter.end()
    return res


def clean_edge_marks(img, dpi=200, band_mm=8.0):
    """Blanchit les petites marques noires isolées que le scanner laisse tout près du bord de la page (barre
    courte, traits fins) : le long streaks sont déjà traités par le rognage. Une marque n'est effacée que si elle est
    fine, courte, à moins de `band_mm` du bord et séparée du reste de la page par du blanc ; le contenu n'est
    jamais touché. Renvoie (image, nombre de marques effacées) ; l'image d'origine si rien à faire."""
    if img is None or img.isNull() or img.width() < 200 or img.height() < 200:
        return img, 0
    k = max(1, round(dpi / 100.0))
    gray = img.convertToFormat(QImage.Format.Format_Grayscale8)
    small = gray.scaled(max(50, gray.width() // k), max(50, gray.height() // k),
                        Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
    w, h = small.width(), small.height()
    ptr = small.constBits()
    ptr.setsize(small.sizeInBytes())
    data, bpl = bytes(ptr), small.bytesPerLine()
    sample = sorted(data[::53])
    paper = sample[int(len(sample) * 0.7)]
    if paper < 150:
        return img, 0                       # page sombre ou photo : on ne touche à rien
    thr = int(paper * 0.62)
    px_mm = dpi / k / 25.4
    bd = max(3, round(band_mm * px_mm))
    iso = max(2, round(2.0 * px_mm))
    thin_max = max(3, round(3.0 * px_mm))
    boxes = []
    sides = (("top", w, h), ("bottom", w, h), ("left", h, w), ("right", h, w))
    for side, length, extent in sides:
        def at(d, t, side=side):
            if side == "top":
                return data[d * bpl + t]
            if side == "bottom":
                return data[(h - 1 - d) * bpl + t]
            if side == "left":
                return data[t * bpl + d]
            return data[t * bpl + (w - 1 - d)]
        dark = set()
        for d in range(bd):
            for t in range(length):
                if at(d, t) < thr:
                    dark.add((d, t))
        seen = set()
        cands, allcomps = [], []
        for start in dark:
            if start in seen:
                continue
            comp, stack = [], [start]
            seen.add(start)
            while stack:
                d, t = stack.pop()
                comp.append((d, t))
                for dd in (-1, 0, 1):
                    for dt in (-1, 0, 1):
                        q = (d + dd, t + dt)
                        if q in dark and q not in seen:
                            seen.add(q)
                            stack.append(q)
            d0 = min(c[0] for c in comp)
            d1 = max(c[0] for c in comp)
            t0 = min(c[1] for c in comp)
            t1 = max(c[1] for c in comp)
            thick, run = d1 - d0 + 1, t1 - t0 + 1
            allcomps.append((d0, d1, t0, t1))
            if d1 >= bd - 1 or max(thick, run) > 0.35 * length or min(thick, run) > thin_max:
                continue                    # touche le contenu, trop long (traité par le rognage) ou trop épais
            if len(comp) < 3:
                continue
            if d0 < 2 and not (len(comp) >= 0.85 * thick * run and run >= 2.5 * thick and run >= 3):
                continue                    # une trace qui touche le bord est du contenu coupé par la page, sauf une barre pleine (défaut du scanner)
            clear = True                    # rien de sombre juste derrière la marque, côté page
            for d in range(d1 + 1, min(extent, bd + iso)):
                for t in range(max(0, t0 - iso), min(length, t1 + iso + 1)):
                    if at(d, t) < thr:
                        clear = False
                        break
                if not clear:
                    break
            if clear:
                cands.append((d0, d1, t0, t1))
        reach = max(3, round(10.0 * px_mm))
        for d0, d1, t0, t1 in cands:
            near = sum(1 for o in allcomps if o != (d0, d1, t0, t1) and o[3] >= t0 - reach and o[2] <= t1 + reach)
            if near < 3:                    # plusieurs petites traces alignées = ligne de texte coupée, pas une marque
                boxes.append((side, d0, d1, t0, t1))
    if not boxes:
        return img, 0
    # couleur du papier : moyenne des pixels clairs de la bande haute
    out = QImage(img)
    painter = QPainter(out)
    for side, d0, d1, t0, t1 in boxes:
        m = 1
        D0, D1 = max(0, (d0 - m) * k), (d1 + 1 + m) * k
        T0, T1 = max(0, (t0 - m) * k), (t1 + 1 + m) * k
        if side == "top":
            r = QRect(T0, D0, T1 - T0, D1 - D0)
        elif side == "bottom":
            r = QRect(T0, out.height() - D1, T1 - T0, D1 - D0)
        elif side == "left":
            r = QRect(D0, T0, D1 - D0, T1 - T0)
        else:
            r = QRect(out.width() - D1, T0, D1 - D0, T1 - T0)
        painter.fillRect(r, QColor(*[min(255, int(paper))] * 3) if out.isGrayscale() else _paper_color(img))
    painter.end()
    return out, len(boxes)


def erase_scan_bands(img, rect):
    """Repeint aux couleurs du papier les bandes qui entourent `rect` (x0, y0, x1, y1, bornes comprises) : la taille de la page ne change pas."""
    out = QImage(img)
    paper = _paper_color(img)
    x0, y0, x1, y1 = rect
    p = QPainter(out)
    for r in (QRect(0, 0, out.width(), y0), QRect(0, y1 + 1, out.width(), out.height() - y1 - 1),
              QRect(0, 0, x0, out.height()), QRect(x1 + 1, 0, out.width() - x1 - 1, out.height())):
        if r.width() > 0 and r.height() > 0:
            p.fillRect(r, paper)
    p.end()
    return out


def _touch_px(img):
    """Écart, en pixels, sous lequel un élément est considéré « collé au bord » : 3 px, ou 0,3 % de la page (7 px sur A4 à 200 ppp)."""
    return max(3, round(0.003 * max(img.width(), img.height())))


def _edge_zones(data, bpl, sw, sh, limit, near=0):
    """Zones sombres (listes d'indices de pixels) reliées au bord d'une image grise sw × sh, à `near` pixels près. Les plus petites (un caractère,
    un trait de texte) ne sont pas renvoyées : jamais une bande de scanner."""
    done = bytearray(sw * sh)
    mini = max(30, int(0.001 * sw * sh))
    seeds = []
    for d in range(near + 1):
        for x in range(sw):
            seeds += [d * sw + x, (sh - 1 - d) * sw + x]
        for y in range(sh):
            seeds += [y * sw + d, y * sw + sw - 1 - d]
    zones = []
    for seed in seeds:
        if done[seed]:
            continue
        zone, stack = [], [seed]
        while stack:
            i = stack.pop()
            if done[i]:
                continue
            y, x = divmod(i, sw)
            if data[y * bpl + x] >= limit:
                continue
            done[i] = 1
            zone.append(i)
            if x > 0:
                stack.append(i - 1)
            if x < sw - 1:
                stack.append(i + 1)
            if y > 0:
                stack.append(i - sw)
            if y < sh - 1:
                stack.append(i + sw)
        if len(zone) >= mini:
            zones.append(zone)
    return zones


def _scanner_band(zone, sw, sh, near=0):
    """Vrai si `zone` (indices de pixels reliés au bord d'une image sw × sh) a la forme d'une bande ou d'un coin laissé par
    le scanner : pleine depuis le bord, et bien plus longue le long du bord que profonde. Un dessin, une photo ou une
    lettre qui touche le bord s'élargit ou se creuse en s'en éloignant : il n'est pas reconnu, et reste sur la page."""
    inside = set(zone)
    depth = {}                       # pixel atteint tout droit depuis un bord, sans trou -> profondeur la plus courte
    longest = 0                      # plus long contact d'un seul tenant avec un bord
    for start, along, inward, count, reach in ((0, 1, sw, sw, sh), ((sh - 1) * sw, 1, -sw, sw, sh),
                                               (0, sw, 1, sh, sw), (sw - 1, sw, -1, sh, sw)):
        run = 0
        for n in range(count):
            i = start + n * along
            i = next((i + g * inward for g in range(near + 1) if i + g * inward in inside), i)      # petit écart avec le bord
            if i not in inside:
                run = 0
                continue
            run += 1
            longest = max(longest, run)
            for d in range(1, reach + 1):
                if i not in inside:
                    break
                if d < depth.get(i, reach + 1):
                    depth[i] = d
                i += inward
    if len(depth) < 0.85 * len(zone):
        return False
    deep = sorted(depth.values())[int(len(depth) * 0.95)]
    in_corner = any(c in inside for c in (0, sw - 1, (sh - 1) * sw, sh * sw - 1))
    return longest >= (2 if in_corner else 3) * deep


def erase_dark_corners(img, max_side=700):
    """Repeint aux couleurs du papier les zones sombres COLLÉES aux bords (coins en triangle d'un scan de travers, bande
    en biseau) que le cadre rectangulaire n'a pas retirées. Seules les zones reliées au bord ET en forme de bande ou de
    coin sont touchées. Prudent : une page sombre ou une zone énorme (> 30 % de la page) = rien."""
    width, height = img.width(), img.height()
    if width < 50 or height < 50:
        return img
    k = min(1.0, max_side / max(width, height))
    sw, sh = max(16, round(width * k)), max(16, round(height * k))
    small = img.scaled(sw, sh, Qt.AspectRatioMode.IgnoreAspectRatio,
                       Qt.TransformationMode.SmoothTransformation).convertToFormat(QImage.Format.Format_Grayscale8)
    bpl = small.bytesPerLine()
    ptr = small.constBits()
    ptr.setsize(bpl * sh)
    data = bytes(ptr)
    centre = sorted(data[y * bpl + x] for y in range(int(sh * 0.3), int(sh * 0.7)) for x in range(int(sw * 0.3), int(sw * 0.7)))
    if not centre:
        return img
    paper = centre[int(len(centre) * 0.85)]
    if paper < 110:
        return img
    seen = bytearray(sw * sh)          # 1 = pixel d'une bande ou d'un coin laissé par le scanner
    count = 0
    for zone in _edge_zones(data, bpl, sw, sh, paper * 0.78):
        if _scanner_band(zone, sw, sh):
            for i in zone:
                seen[i] = 1
            count += len(zone)
    if count == 0 or count > 0.30 * sw * sh:
        return img
    paper_c = _paper_color(img)
    mask = QImage(sw, sh, QImage.Format.Format_ARGB32)
    mask.fill(0)
    solid = paper_c.rgba()
    for i in range(sw * sh):
        if seen[i]:
            y, x = divmod(i, sw)
            for dy in (-1, 0, 1):                    # on déborde d'un pixel (frange adoucie du bord)
                for dx in (-1, 0, 1):
                    if 0 <= x + dx < sw and 0 <= y + dy < sh:
                        mask.setPixel(x + dx, y + dy, solid)
    out = QImage(img)
    p = QPainter(out)
    p.drawImage(out.rect(), mask.scaled(width, height, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.FastTransformation))
    p.end()
    return out


def _paper_color(img):
    """Couleur moyenne du papier (pixels clairs d'un échantillon de l'image)."""
    step_x, step_y = max(1, img.width() // 40), max(1, img.height() // 40)
    vals = []
    for y in range(0, img.height(), step_y):
        for x in range(0, img.width(), step_x):
            c = QColor(img.pixel(x, y))
            vals.append((c.red() + c.green() + c.blue(), c))
    vals.sort(key=lambda v: v[0])
    top = [c for _s, c in vals[int(len(vals) * 0.6):]]
    return QColor(sum(c.red() for c in top) // len(top), sum(c.green() for c in top) // len(top),
                  sum(c.blue() for c in top) // len(top))


def _pale_borders(small, sw, sh):
    """Bandes presque blanches (fond blanc du chargeur ou de la vitre) à côté d'une feuille de COULEUR : profondeur à retirer, en
    pixels de `small`, sur chaque bord. Ne fait rien sur un papier blanc, gris ou presque. La profondeur est celle de
    la ligne la plus large (une feuille un peu penchée laisse une bande en biseau) ; poussière isolée ignorée."""
    zero = {"top": 0, "bottom": 0, "left": 0, "right": 0}
    big = QImage(small).convertToFormat(QImage.Format.Format_RGB32)
    bpl = big.bytesPerLine()
    ptr = big.constBits()
    ptr.setsize(bpl * sh)
    d = bytes(ptr)

    def px(x, y):
        o = y * bpl + x * 4
        return d[o + 2], d[o + 1], d[o]            # R, G, B

    cx, cy = range(int(sw * 0.3), int(sw * 0.7), 3), range(int(sh * 0.3), int(sh * 0.7), 3)
    cols = [px(x, y) for y in cy for x in cx]
    if not cols:
        return zero
    med = [sorted(c[i] for c in cols)[int(len(cols) * 0.6)] for i in range(3)]
    top = max(med)
    if top < 120 or (top - min(med)) / top < 0.10:
        return zero                                 # papier blanc ou peu coloré
    def pale(x, y):
        r, g, b = px(x, y)
        mx = max(r, g, b)
        return mx >= 205 and (mx - min(r, g, b)) <= 0.07 * mx
    limit_w, limit_h = int(sw * 0.06), int(sh * 0.06)
    out = dict(zero)
    for name, n_lines, limit, at in (("left", range(int(sh * 0.05), int(sh * 0.95)), limit_w, lambda i, t: (t, i)),
                                     ("right", range(int(sh * 0.05), int(sh * 0.95)), limit_w, lambda i, t: (sw - 1 - t, i)),
                                     ("top", range(int(sw * 0.05), int(sw * 0.95)), limit_h, lambda i, t: (i, t)),
                                     ("bottom", range(int(sw * 0.05), int(sw * 0.95)), limit_h, lambda i, t: (i, sh - 1 - t))):
        depths = []
        for i in n_lines:
            t = 0
            while t < limit and pale(*at(i, t)):
                t += 1
            depths.append(t)
        if not depths:
            continue
        depths.sort()
        if sum(1 for v in depths if v >= 1) < 0.30 * len(depths):
            continue                                # pas une vraie bande : poussière ou bord irrégulier
        deepest = depths[int(len(depths) * 0.97)]
        if deepest < limit:                         # une bande aussi large que la limite n'est sans doute pas un bord
            out[name] = deepest + 1
    return out


def scan_edge_rect(img, dpi=200, bite_mm=2.0, max_side=700):
    """Cadre (x0, y0, x1, y1) (bornes comprises, pixels de `img`) de la feuille d'un scan SANS les bandes
    sombres ou grises laissées sur les bords par le scanner, puis grignoté de `bite_mm` millimètres de plus.
    Le grignotage s'arrête avant le texte : on ne rogne jamais dans l'encre. None quand il n'y a rien à
    retirer ou quand la détection est douteuse (page sombre, photo, bande énorme)."""
    width, height = img.width(), img.height()
    if width < 50 or height < 50:
        return None
    k = min(1.0, max_side / max(width, height))
    sw, sh = max(16, round(width * k)), max(16, round(height * k))
    small = QImage(sw, sh, QImage.Format.Format_RGB32)
    small.fill(QColor(255, 255, 255))
    painter = QPainter(small)
    painter.drawImage(0, 0, img.scaled(sw, sh, Qt.AspectRatioMode.IgnoreAspectRatio,
                                       Qt.TransformationMode.SmoothTransformation))
    painter.end()
    gray = small.convertToFormat(QImage.Format.Format_Grayscale8)
    bpl = gray.bytesPerLine()
    ptr = gray.constBits()
    ptr.setsize(bpl * sh)
    data = bytes(ptr)

    def row(y):
        return data[y * bpl:y * bpl + sw]

    def col(x):
        return data[x::bpl][:sh]

    # Luminosité du papier : 85e centile de la zone centrale (le texte ne la fausse pas).
    centre = sorted(v for y in range(int(sh * 0.3), int(sh * 0.7)) for v in row(y)[int(sw * 0.3):int(sw * 0.7)])
    if not centre:
        return None
    paper = centre[int(len(centre) * 0.85)]
    if paper < 110:
        return None                      # page sombre ou photo : on ne touche à rien
    dark_t, ink_t = paper * 0.78, paper * 0.60

    def frac(line, thr, lo, hi):
        seg = line[lo:hi]
        return sum(1 for v in seg if v < thr) / max(1, len(seg))

    xs = (int(sw * 0.10), int(sw * 0.90))
    ys = (int(sh * 0.10), int(sh * 0.90))
    sides = {                            # nom -> (lecture de la i-ième ligne depuis ce bord, étendue, nb de lignes)
        "top": (lambda i: row(i), xs, sh),
        "bottom": (lambda i: row(sh - 1 - i), xs, sh),
        "left": (lambda i: col(i), ys, sw),
        "right": (lambda i: col(sw - 1 - i), ys, sw),
    }
    bite = bite_mm / 25.4 * (dpi or 200) * k
    cut = {}
    for name, (get, (lo, hi), n) in sides.items():
        limit = int(n * 0.12)
        depth = 0
        if frac(get(0), dark_t, lo, hi) >= 0.5:        # le bord lui-même est sombre : il y a une bande
            quiet = 0
            for i in range(limit + 1):
                if frac(get(i), dark_t, lo, hi) >= 0.25:
                    depth, quiet = i + 1, 0
                else:
                    quiet += 1
                    if quiet >= 2:
                        break
            if depth > limit:
                return None                            # bande énorme : probablement pas un bord de scanner
        # Trait fin laissé par le scanner un peu en retrait du bord (poussière sur la vitre, bord de la feuille) :
        # une ligne presque continue sur toute la hauteur (ou largeur), dans les 7 % extérieurs. Du texte ne
        # remplit jamais autant une colonne ; on coupe jusqu'au dernier de ces traits.
        # Un vrai trait de scanner est FIN (1,5 mm au plus). Une suite plus épaisse de lignes sombres est un logo,
        # un bandeau ou un code-barres collé au haut de la page : c'est du contenu, on n'y touche pas et on arrête là.
        soft_t = paper * 0.88                              # contenu pâle (logo orangé, bandeau, numéro de page) : protégé aussi
        streak_t, last, gap = paper * 0.82, None, 0
        max_run = max(3, round(1.5 / 25.4 * (dpi or 200) * k))
        run_start, run_end, i_end = None, None, min(n, int(n * 0.07), round(10 / 25.4 * (dpi or 200) * k))   # au-delà de 10 mm du bord : le cadre du document, pas un trait du scanner
        for i in range(depth, i_end + 1):
            f_s = frac(get(i), streak_t, lo, hi) if i < i_end else 0.0
            # un trait du scanner collé au bord (moins de 2,5 % de la page) peut être interrompu ; plus loin il doit être presque continu
            # (70 %) : le bord d'un cadre ou d'un tableau, interrompu entre les cases, est du contenu. Les traits fins et irréguliers sont repris plus bas, sur l'image entière.
            if name in ("top", "bottom"):             # une ligne de texte (même coupée par le bord de la page) n'est pas un trait de scanner :
                hit = i < i_end and f_s >= 0.85       # seule une ligne continue sur presque toute la largeur compte
            else:
                hit = i < i_end and f_s >= (0.40 if i <= n * 0.025 else 0.70)   # tout au bord (< 2,5 %) un trait interrompu compte ; plus loin il doit être continu
            if hit:
                if run_start is None:
                    # Un trait du scanner n'a que du papier (ou une ombre) entre lui et le bord. S'il y a de l'encre entre les
                    # deux (« Page 3 » sous un trait de pied de page), c'est du contenu : on n'y touche pas.
                    # (le numéro de page est souvent gris clair : il compte aussi, au même titre que l'encre franche ; une ombre
                    # de bord, elle, assombrit presque toute la largeur et ne compte pas)
                    # Sur l'aperçu réduit, un « Page 2 » minuscule ne couvre que 0,5 % de la largeur : une seule ligne ne suffit pas à
                    # le voir, mais il s'étend sur plusieurs lignes (au moins 2), contrairement à une poussière.
                    if last is None and (any(frac(get(j), ink_t, lo, hi) >= 0.006 for j in range(depth, i))
                                         or sum(1 for j in range(depth, i) if 0.003 <= frac(get(j), soft_t, lo, hi) < 0.7) >= 2):
                        break
                    run_start = i
                run_end, gap = i, 0
            elif run_start is not None:
                if run_end - run_start + 1 > max_run:
                    break                                   # épais : contenu, pas un trait du scanner
                last, run_start = run_end, None
                gap = 0
            elif last is not None:
                gap += 1
                if gap > 4:
                    break
        if last is not None:
            depth = max(depth, last + 2)
        # distance jusqu'au premier trait d'encre, après la bande : le grignotage ne la dépasse jamais
        found = depth > 0 or last is not None             # une bande ou un trait du scanner a été trouvé sur ce bord
        for _ in range(2 if found else 0):                # dernière ligne floue de la bande : ni du papier, ni du texte (sinon le grignotage
            if depth < n and frac(get(depth), soft_t, lo, hi) >= 0.7:        # la prenait pour de l'encre et s'arrêtait là)
                depth += 1
        ink_at = None
        for i in range(depth, min(n, depth + int(n * 0.25))):
            if frac(get(i), ink_t, lo, hi) >= 0.006 or frac(get(i), soft_t, lo, hi) >= 0.02:
                ink_at = i
                break
        room = (ink_at - depth) if ink_at is not None else int(n * 0.25)
        safe = max(0.0, room - 0.6 / 25.4 * (dpi or 200) * k)       # garde 0,6 mm avant l'encre
        # le grignotage « en plus » n'a de sens qu'après une bande de scanner : un bord propre n'est pas rogné
        cut[name] = depth + (min(bite, safe) if found else 0)
    for name, v in _pale_borders(small, sw, sh).items():         # bandes blanches du fond du chargeur à côté d'un papier coloré
        cut[name] = max(cut[name], v)
    x0, y0 = int(cut["left"] / k), int(cut["top"] / k)
    x1, y1 = width - 1 - int(cut["right"] / k), height - 1 - int(cut["bottom"] / k)
    # Traits fins ou irréguliers (1 à 3 pixels, interrompus) : l'analyse réduite les efface, on les cherche donc sur
    # l'image entière, dans les 2,5 % extérieurs seulement.
    fine = _fine_edge_streaks(img, paper, drawn=_drawn_spans(data, bpl, sw, sh, dark_t, max(1, round(_touch_px(img) * k))))
    x0, y0 = max(x0, fine["left"]), max(y0, fine["top"])
    x1, y1 = min(x1, width - 1 - fine["right"]), min(y1, height - 1 - fine["bottom"])
    if x1 - x0 < 20 or y1 - y0 < 20:
        return None
    if (x1 - x0 + 1) >= 0.997 * width and (y1 - y0 + 1) >= 0.997 * height and not any(fine.values()):
        return None                                     # moins de 0,3 % de gain : rien à faire
    if (x0, y0, x1, y1) == (0, 0, width - 1, height - 1):
        return None
    return (x0, y0, x1, y1)


def fixed_margin_rect(width, height, dpi, top=3.0, bottom=3.0, left=3.0, right=3.0):
    """Cadre obtenu en retirant un nombre de millimètres sur chaque bord (None si cela ne laisse rien)."""
    f = (dpi or 200) / 25.4
    x0, y0 = round(left * f), round(top * f)
    x1, y1 = width - 1 - round(right * f), height - 1 - round(bottom * f)
    if x1 - x0 < 20 or y1 - y0 < 20 or (x0 == 0 and y0 == 0 and x1 == width - 1 and y1 == height - 1):
        return None
    return (x0, y0, x1, y1)


def blank_trim_rect(img, dpi, work_dir, tag):
    """Cadre qui supprime le blanc autour du contenu (marge de 6 mm gardée) ; même détection que le bouton
    « Rogner » d'origine. None s'il n'y a pas de blanc à retirer."""
    path = os.path.join(work_dir, f"crop-{tag}.png")
    img.save(path, "PNG")
    geometry = content_crop_geometry(path, dpi)
    if not geometry:
        return None
    m = re.match(r"(\d+)x(\d+)\+(\d+)\+(\d+)", geometry)
    cw, ch, x, y = (int(v) for v in m.groups())
    return (x, y, x + cw - 1, y + ch - 1)


# ──────────────────────────────────────────────────────────────────
# Orientation automatique : page à l'envers ou couchée (scan inséré dans le mauvais sens)
# ──────────────────────────────────────────────────────────────────
_TESS_LANGS = None


def tesseract_langs():
    """Langues (et données « osd ») que tesseract a installées ; ensemble vide s'il est absent."""
    global _TESS_LANGS
    if _TESS_LANGS is None:
        try:
            r = subprocess.run(["tesseract", "--list-langs"], capture_output=True, text=True, timeout=20)
            lines = (r.stdout + "\n" + r.stderr).splitlines()
            _TESS_LANGS = {l.strip() for l in lines if l.strip() and not l.startswith("List of")}
        except (OSError, subprocess.SubprocessError):
            _TESS_LANGS = set()
    return _TESS_LANGS


def _ocr_orient_score(path, lang):
    """(score, nombre de mots sûrs) de la lecture d'une image par tesseract : sert à comparer deux sens."""
    try:
        r = subprocess.run(["tesseract", path, "stdout", "-l", lang, "--psm", "3", "tsv"],
                           capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.SubprocessError):
        return 0.0, 0
    score, words = 0.0, 0
    for line in r.stdout.splitlines()[1:]:
        cols = line.split("\t")
        if len(cols) < 12:
            continue
        try:
            conf = float(cols[10])
        except ValueError:
            continue
        if conf >= 60 and re.search(r"[A-Za-zÀ-ÿ]{3,}", cols[11]):
            score += conf
            words += 1
    return score, words


def detect_page_rotation(image_path, work_dir, tag):
    """Rotation (0, 90, 180 ou 270, sens horaire) à appliquer pour que le texte de la page soit droit.
    Renvoie (angle, méthode) ou (None, raison) si le texte est insuffisant ou le doute trop grand : dans ce
    cas la page n'est jamais touchée. Méthode « osd » : tesseract détecte l'orientation (rapide) ; « ocr » :
    à défaut (données osd absentes, ou doute), on lit la page dans les 4 sens et on garde celui où le texte
    se lit nettement le mieux."""
    img = QImage(image_path)
    if img.isNull():
        return None, "image illisible"
    if max(img.width(), img.height()) > 1500:
        img = img.scaled(1500, 1500, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
    img = img.convertToFormat(QImage.Format.Format_Grayscale8)
    base = os.path.join(work_dir, f"orient-{tag}")
    made = []
    try:
        langs = tesseract_langs()
        import ocr_langues
        lang = ocr_langues.principale(langs)
        p0 = base + "-0.png"
        img.save(p0, "PNG")
        made.append(p0)
        if "osd" in langs:
            try:
                r = subprocess.run(["tesseract", p0, "stdout", "--psm", "0"], capture_output=True, text=True,
                                   timeout=90)
                m_rot = re.search(r"Rotate:\s*(\d+)", r.stdout)
                m_conf = re.search(r"Orientation confidence:\s*([\d.]+)", r.stdout)
                if r.returncode == 0 and m_rot and m_conf and float(m_conf.group(1)) >= 1.5:
                    osd_angle = int(m_rot.group(1)) % 360
                    if osd_angle == 0:
                        return 0, "osd"
                    # Une rotation proposée par l'osd est CONFIRMÉE avant d'être acceptée : à taille réduite il se
                    # trompe parfois (page droite jugée à l'envers). Sans confirmation, on ne touche à rien.
                    if lang is None:
                        return osd_angle, "osd"
                    if osd_angle == 180:
                        # à l'envers : le texte se lit nettement mieux une fois retourné
                        pa = base + "-v180.png"
                        img.transformed(QTransform().rotate(180)).save(pa, "PNG")
                        made.append(pa)
                        s0, w0 = _ocr_orient_score(p0, lang)
                        s1, w1 = _ocr_orient_score(pa, lang)
                        if w1 >= 8 and s1 >= 2.5 * max(s0, 1.0):
                            return 180, "osd"
                        if w0 >= 8 and s0 >= 2.5 * max(s1, 1.0):
                            return 0, "osd"
                        return None, "orientation incertaine"
                    # couchée (90 ou 270) : le sens proposé doit se lire nettement mieux que le sens opposé,
                    # et un second avis de l'osd, sur l'image en plus grande taille, doit être identique.
                    pa, po = base + f"-v{osd_angle}.png", base + f"-v{(osd_angle + 180) % 360}.png"
                    img.transformed(QTransform().rotate(osd_angle)).save(pa, "PNG")
                    img.transformed(QTransform().rotate((osd_angle + 180) % 360)).save(po, "PNG")
                    made += [pa, po]
                    s1, w1 = _ocr_orient_score(pa, lang)
                    s2, _w2 = _ocr_orient_score(po, lang)
                    if w1 < 8 or s1 < 2.5 * max(s2, 1.0):
                        return None, "orientation incertaine"
                    big = QImage(image_path)
                    if max(big.width(), big.height()) > 2400:
                        big = big.scaled(2400, 2400, Qt.AspectRatioMode.KeepAspectRatio,
                                         Qt.TransformationMode.SmoothTransformation)
                    pb = base + "-big.png"
                    big.convertToFormat(QImage.Format.Format_Grayscale8).save(pb, "PNG")
                    made.append(pb)
                    r2 = subprocess.run(["tesseract", pb, "stdout", "--psm", "0"], capture_output=True, text=True,
                                        timeout=120)
                    m2 = re.search(r"Rotate:\s*(\d+)", r2.stdout)
                    if r2.returncode == 0 and m2 and int(m2.group(1)) % 360 == osd_angle:
                        return osd_angle, "osd"
                    return None, "orientation incertaine"
            except (OSError, subprocess.SubprocessError, ValueError):
                pass
        if lang is None:
            return None, "tesseract n'a aucune langue installée"
        scores = {}
        for angle in (0, 90, 180, 270):
            path = p0
            if angle:
                path = f"{base}-{angle}.png"
                img.transformed(QTransform().rotate(angle)).save(path, "PNG")
                made.append(path)
            try:
                r = subprocess.run(["tesseract", path, "stdout", "-l", lang, "--psm", "3", "tsv"],
                                   capture_output=True, text=True, timeout=120)
            except (OSError, subprocess.SubprocessError):
                return None, "lecture du texte impossible"
            score, words = 0.0, 0
            for line in r.stdout.splitlines()[1:]:
                cols = line.split("\t")
                if len(cols) < 12:
                    continue
                try:
                    conf = float(cols[10])
                except ValueError:
                    continue
                if conf >= 60 and re.search(r"[A-Za-zÀ-ÿ]{3,}", cols[11]):
                    score += conf
                    words += 1
            scores[angle] = (score, words)
        ranked = sorted(scores.items(), key=lambda kv: kv[1][0], reverse=True)
        (best_angle, (best, best_words)), (_, (second, _)) = ranked[0], ranked[1]
        if best_words < 8:
            return None, "pas assez de texte lisible"
        if second > 0 and best < 2.5 * second:
            return None, "orientation incertaine"
        return best_angle, "ocr"
    finally:
        for f in made:
            try:
                os.remove(f)
            except OSError:
                pass


ORIENT_PREF_FILE = os.path.expanduser("~/.config/dolphin-scripts/pdf_editor_orientation.txt")
EDGES_PREF_FILE = os.path.join(os.path.dirname(ORIENT_PREF_FILE), "nettoyage-bords-auto")


def load_orient_pref():
    """Orientation automatique des scans : activée par défaut ; « 0 » dans le fichier la désactive."""
    try:
        with open(ORIENT_PREF_FILE, encoding="utf-8") as fh:
            return fh.read().strip() != "0"
    except OSError:
        return True


def load_edges_pref():
    """Nettoyage automatique des bords des pages numérisées : activé par défaut ; « 0 » dans le fichier le désactive."""
    try:
        with open(EDGES_PREF_FILE, encoding="utf-8") as fh:
            return fh.read().strip() != "0"
    except OSError:
        return True


def save_edges_pref(on):
    try:
        os.makedirs(os.path.dirname(EDGES_PREF_FILE), exist_ok=True)
        with open(EDGES_PREF_FILE, "w", encoding="utf-8") as fh:
            fh.write("1" if on else "0")
    except OSError:
        pass


# Travaux d'arrière-plan (orientation, redressement) : à la fermeture du programme on leur demande de s'arrêter
# et on les attend un peu, pour qu'ils ne travaillent pas sur des images pendant l'arrêt de Python.
import atexit as _atexit
import threading as _threading
_BG_STOP = _threading.Event()
_BG_THREADS = []


def _bg_shutdown():
    _BG_STOP.set()
    for t in _BG_THREADS:
        t.join(timeout=20)


_atexit.register(_bg_shutdown)


STRAIGHT_PREF_FILE = os.path.join(os.path.dirname(ORIENT_PREF_FILE), "redressement-auto")


def load_straight_pref():
    """Redressement automatique des scans : désactivé au départ ; il se coche tout seul à la première numérisation
    avec le chargeur, puis le choix est retenu."""
    try:
        with open(STRAIGHT_PREF_FILE, encoding="utf-8") as fh:
            return fh.read().strip() == "1"
    except OSError:
        return False


def save_straight_pref(on):
    try:
        os.makedirs(os.path.dirname(STRAIGHT_PREF_FILE), exist_ok=True)
        with open(STRAIGHT_PREF_FILE, "w", encoding="utf-8") as fh:
            fh.write("1" if on else "0")
    except OSError:
        pass


def save_orient_pref(on):
    """Mémorise le choix de la case « Orientation automatique des scans »."""
    try:
        os.makedirs(os.path.dirname(ORIENT_PREF_FILE), exist_ok=True)
        with open(ORIENT_PREF_FILE, "w", encoding="utf-8") as fh:
            fh.write("1" if on else "0")
    except OSError:
        pass


def detect_skew(img, max_deg=10.0, info=None):
    """Inclinaison d'une page de texte scannée : renvoie l'angle (degrés, sens des aiguilles d'une montre) à
    donner à « Redresser » pour que les lignes de texte soient horizontales, ou None si la page n'a pas assez de
    texte pour qu'on s'y fie (photo, dessin, page presque vide). Méthode : on cherche l'angle pour lequel les
    pixels sombres se regroupent le mieux en lignes (profil horizontal le plus « piqué »).
    `info` (dict facultatif) reçoit les détails de la mesure, pour le journal du redressement."""
    if info is None:
        info = {}
    small = img.convertToFormat(QImage.Format.Format_Grayscale8)
    if small.width() > 900:
        small = small.scaledToWidth(900, Qt.TransformationMode.SmoothTransformation)
    w, h = small.width(), small.height()
    ptr = small.constBits()
    ptr.setsize(small.sizeInBytes())
    data, bpl = bytes(ptr), small.bytesPerLine()
    sample = sorted(data[::97])
    if not sample:
        info["raison"] = "image vide"
        return None
    thr = max(40, min(150, int(sample[len(sample) // 2] * 0.6)))        # seuil « sombre » d'après la couleur du papier
    mx, my = int(w * 0.08), int(h * 0.08)                                # on ignore les bords (ombres, bandes du scanner)
    pts = []
    for y in range(my, h - my):
        row = data[y * bpl + mx: y * bpl + w - mx]
        pts += [(x + mx, y) for x, v in enumerate(row) if v < thr]
    info["seuil_sombre"], info["points_sombres"] = thr, len(pts)
    if len(pts) < 400:
        info["raison"] = "pas assez de texte (moins de 400 points sombres)"
        return None
    if len(pts) > 30000:
        pts = pts[::len(pts) // 30000 + 1]

    def score(deg):
        sn, cs = math.sin(math.radians(deg)), math.cos(math.radians(deg))
        bins = {}
        for x, y in pts:
            k = round(x * sn + y * cs)
            bins[k] = bins.get(k, 0) + 1
        return sum(n * n for n in bins.values())
    coarse = {a / 2.0: score(a / 2.0) for a in range(-int(max_deg * 2), int(max_deg * 2) + 1)}
    best = max(coarse, key=coarse.get)
    fine = {round(best + d / 10.0, 1): None for d in range(-5, 6)}
    for a in fine:
        fine[a] = score(a)
    angle = max(fine, key=fine.get)
    ordered = sorted(coarse.values())
    info["angle_trouve"] = angle
    info["nettete_du_pic"] = round(fine[angle] / max(1, ordered[len(ordered) // 2]), 2)
    if fine[angle] < 1.12 * ordered[len(ordered) // 2] or abs(angle) >= max_deg - 0.01:
        info["raison"] = "pas de pic net (netteté %.2f, il faut au moins 1,12) ou angle au bord de la plage" % info["nettete_du_pic"]
        return None                       # pas de pic net (ou au bord de la plage : angle douteux)
    return angle


def page_is_blank(img, min_ink=30):
    """Vrai si la page est VRAIMENT vide : papier uni, sans la moindre écriture. Sert au recto-verso semi-automatique,
    pour signaler les versos blancs. Prudence : un seul numéro de page, un petit tampon ou quelques mots suffisent
    pour que la page compte comme remplie ; la poussière isolée du papier et les ombres du bord ne comptent pas
    (seuls comptent les points sombres qui se touchent, comme le trait d'une lettre). Se trompe donc plutôt dans le
    sens « page remplie » : un verso un peu sale n'est pas signalé, et rien n'est jamais retiré sans accord."""
    if img is None or img.isNull():
        return False
    k = min(1.0, 1754.0 / max(img.width(), img.height()))
    small = img.scaled(max(1, round(img.width() * k)), max(1, round(img.height() * k)),
                       Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
    gray = small.convertToFormat(QImage.Format.Format_Grayscale8)
    w, h = gray.width(), gray.height()
    ptr = gray.constBits()
    ptr.setsize(gray.bytesPerLine() * h)
    data, bpl = bytes(ptr), gray.bytesPerLine()
    mx, my = int(w * 0.02), int(h * 0.02)                    # les bords (ombre, bande du scanner) ne comptent pas
    rows = [data[y * bpl:y * bpl + w] for y in range(my, h - my)]
    flat = sorted(v for row in rows[::4] for v in row[mx:w - mx:4])
    if not flat:
        return False
    paper = flat[int(len(flat) * 0.6)]
    if paper < 90:
        return False                                          # page sombre : jamais « vide »
    thr = paper * 0.80                                        # nettement plus sombre que le papier (le transparent du recto, plus clair, ne compte pas)
    masks = []
    for row in rows:
        m = 0
        for x in range(mx, w - mx):
            if row[x] < thr:
                m |= 1 << x
        masks.append(m)
    ink = 0
    for y in range(len(masks)):
        m = masks[y]
        if not m:
            continue
        near = (masks[y - 1] if y else 0) | m | (masks[y + 1] if y + 1 < len(masks) else 0)
        near |= (near << 1) | (near >> 1)
        # un point sombre compte s'il a au moins un voisin sombre (ligne du dessus, du dessous, ou à côté)
        side = ((m << 1) | (m >> 1)) & m
        up = (masks[y - 1] if y else 0) | (masks[y + 1] if y + 1 < len(masks) else 0)
        up = (up | (up << 1) | (up >> 1)) & m
        ink += bin(side | up).count("1")
        if ink >= min_ink:
            return False
    return ink < min_ink


def page_has_color(img, min_fraction=0.0008):
    """Vrai si la page contient de vraies couleurs (logo, tampon, texte coloré) et pas seulement un papier jauni
    ou un fond pâle : au moins 0,08 % des points sont nettement colorés (un petit logo suffit) (écart de 60 ou plus entre le canal le
    plus fort et le plus faible) sans être sombres. Sert au réglage automatique du nettoyage : une lettre en noir
    et blanc reste en niveaux de gris (fichier léger), une facture à logo garde ses couleurs."""
    if img is None or img.isNull():
        return False
    k = min(1.0, 400.0 / max(img.width(), img.height()))
    small = img.scaled(max(1, round(img.width() * k)), max(1, round(img.height() * k)),
                       Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.FastTransformation)
    small = small.convertToFormat(QImage.Format.Format_RGB32)
    ptr = small.constBits()
    ptr.setsize(small.bytesPerLine() * small.height())
    data = bytes(ptr)
    stride, width = small.bytesPerLine(), small.width()
    count, px = 0, []
    for y in range(small.height()):
        row = data[y * stride:y * stride + width * 4]
        for x in range(0, width * 4, 4):
            b, g, r = row[x], row[x + 1], row[x + 2]
            hi, lo = max(r, g, b), min(r, g, b)
            if hi - lo >= 60 and hi >= 90:
                count += 1
            if hi + lo >= 240:                      # pas du texte : sert à retrouver la couleur du papier
                px.append((r, g, b))
    total = small.width() * small.height()
    if count >= min_fraction * total:
        return True
    # Éléments pâles (filigrane, logo en transparence) : écart de teinte avec le PAPIER, jauni ou non. Un papier jauni
    # uniforme n'écarte rien ; un logo pâle ou une zone teintée écarte de 8 ou plus sur au moins 0,7 % des points.
    if len(px) < 0.2 * total:
        return False
    px.sort(key=lambda c: c[0] + c[1] + c[2])
    pr, pg, pb = px[int(len(px) * 0.7)]
    pl = max(1.0, (pr + pg + pb) / 3.0)
    far = 0
    for r, g, b in px:
        f = (r + g + b) / 3.0 / pl
        if max(abs(r - pr * f), abs(g - pg * f), abs(b - pb * f)) >= 8:
            far += 1
    return far >= 0.007 * total


def page_is_clean(img, max_haze=0.25):
    """Vrai pour un scan déjà propre (papier presque blanc et uniforme, pas de voile ni de bandes teintées) : peu de points
    ni blancs ni noirs (« voile » gris clair, entre 78 % et 97 % de la clarté du papier). Un tel scan n'a besoin que
    d'un blanc du papier et d'un léger renforcement : un nettoyage plus poussé abîme les titres grisés, les logos
    et les filigranes. Une facture à fonds teintés, un papier ombré ou grainé a beaucoup de voile (plus de 50 %)."""
    if img is None or img.isNull():
        return False
    k = min(1.0, 400.0 / max(img.width(), img.height()))
    small = img.scaled(max(1, round(img.width() * k)), max(1, round(img.height() * k)),
                       Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
    small = small.convertToFormat(QImage.Format.Format_Grayscale8)
    w, h, bpl = small.width(), small.height(), small.bytesPerLine()
    ptr = small.constBits()
    ptr.setsize(bpl * h)
    data = bytes(ptr)
    vals = [data[y * bpl + x] for y in range(h) for x in range(w)]
    if not vals:
        return False
    srt = sorted(vals)
    paper = srt[int(len(srt) * 0.8)]
    if paper < 200:
        return False
    lo, hi = 0.78 * paper, 0.97 * paper
    haze = sum(1 for v in vals if lo <= v < hi) / float(len(vals))
    return haze < max_haze


def _convert_ok(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, timeout=120).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def flat_tints_map(img, work_dir, tag):
    """Carte des grands aplats gris uniformes d'une page (bandeau gris d'un tableau, case grisée) : chemin d'une image en
    niveaux de gris (1 = papier, moins = teinte de l'aplat), ou None s'il n'y en a pas. Sert à la netteté en gris : la page
    est divisée par cette carte avant le filtre (l'aplat devient du papier : plus de bandeau blanchi cerné d'un halo sombre),
    puis le résultat y est multiplié (l'aplat retrouve sa teinte, le texte reste net). Un aplat est une zone large, plus
    sombre que le papier (de 7 à 50 %) et plate (1 % d'écart au plus sur une petite fenêtre) : l'ombre d'un pli (dégradé),
    le papier jauni (le papier lui-même) et les lettres (trop fines) n'en font jamais partie. Tailles relatives à la page :
    l'aperçu réduit et le résultat final donnent la même carte."""
    w0, h0 = img.width(), img.height()
    if max(w0, h0) != 1000:                                # la carte se calcule toujours à la même taille : rapide, et l'aperçu trouve les mêmes aplats que le résultat
        img = img.scaled(round(w0 * 1000 / max(w0, h0)), round(h0 * 1000 / max(w0, h0)),
                         Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
    w, h = img.width(), img.height()
    side = max(w, h)
    ferme = max(2, round(side / 250.0))                  # referme les lettres posées sur l'aplat
    bord = max(1, round(side / 330.0))                   # bord flou d'un aplat, laissé hors de la mesure de planéité
    fen = max(3, round(side / 75.0)) | 1                 # rayon de la mesure de planéité (large : une ombre très douce ne passe pas pour un aplat)
    large = max(1, round(side / 700.0))                  # rayon : avec le bord retiré, environ 2,7 mm de large au total ; plus fin que ça (gros chiffres gras, titre), pas un aplat
    src = os.path.join(work_dir, f"ft-src-{tag}.ppm")
    out = os.path.join(work_dir, f"ft-map-{tag}.pgm")
    img.save(src, "PPM")
    large_fen = max(3, round(side / 8.0 / 8.0)) | 1        # fenêtre large (travail à 12,5 %) : plus épaisse qu'un bandeau, plus mince qu'une ombre de pli
    regonfle = max(3, round(side / 8.0 / 8.0)) | 1
    cmd = ["convert", src, "-colorspace", "Gray",
           "(", "+clone", "-filter", "Box", "-resize", "1%", "-morphology", "Dilate", "Disk:40", "-filter", "Triangle", "-resize", f"{w}x{h}!", ")",
           "-compose", "Divide_Src", "-composite", "-morphology", "Close", f"Disk:{ferme}", "-blur", "0x1",      # [0] teinte relative au papier, lettres effacées
           "(", "+clone", "-threshold", "93%", "-negate", ")",                                                     # [1] plus sombre que le papier d'au moins 7 %
           "(", "-clone", "0", "-threshold", "50%", ")",                                                           # [2] mais pas sombre (ni lettre ni ombre dure)
           "(", "-clone", "1", "-clone", "2", "-compose", "Multiply", "-composite", ")",                           # [3] zone de teinte d'aplat
           "(", "-clone", "3", "-morphology", "Erode", f"Square:{bord}", ")",                                      # [4] la même, sans son bord flou
           # Planéité mesurée entre points de la zone seulement : le papier autour d'un bandeau fin ne compte pas, une ombre (dégradé) reste écartée
           "(", "-clone", "0", "-clone", "4", "-compose", "Multiply", "-composite", "-morphology", "Dilate", f"Square:{fen}", ")",                        # [5] le plus clair
           "(", "-clone", "4", "-negate", "-clone", "0", "-compose", "Lighten", "-composite", "-morphology", "Erode", f"Square:{fen}", ")",               # [6] le plus sombre
           "(", "-clone", "5", "-clone", "6", "-compose", "Minus_Src", "-composite", "-threshold", "1%", "-negate", ")",     # [7] plat (écart <= 1 %)
           "(", "-clone", "4", "-clone", "7", "-compose", "Multiply", "-composite", ")",                           # [8] teinte d'aplat ET plat
           # [9] le plus clair dans une fenêtre large : le papier autour ; [10] blanc là où la teinte est nettement plus sombre que lui
           # (un dégradé d'ombre n'est jamais « nettement plus sombre que le papier tout autour » : il a le même ordre de clarté à ses bords)
           "(", "-clone", "0", "-filter", "Triangle", "-resize", "12.5%", "-morphology", "Dilate", f"Square:{large_fen}", "-resize", f"{w}x{h}!", ")",
           "(", "-clone", "9", "-clone", "0", "-compose", "Minus_Src", "-composite", "-threshold", "7%", ")",
           # [11] graine = plat ET nettement plus sombre que le papier voisin ; regonflée dans la zone de teinte jusqu'au bord exact
           # de l'aplat (un grand aplat est repris en entier), puis 0 sur l'aplat
           "(", "-clone", "8", "-clone", "10", "-compose", "Multiply", "-composite", "-morphology", "Open", f"Square:{large}",
           "-filter", "Triangle", "-resize", "12.5%", "-morphology", "Dilate", f"Square:{regonfle}", "-resize", f"{w}x{h}!",
           "-clone", "3", "-compose", "Multiply", "-composite", "-negate", ")",
           "-delete", "1-10", "-compose", "Lighten", "-composite", out]
    if not _convert_ok(cmd) or not os.path.isfile(out):
        return None
    if (w, h) != (w0, h0) and not _convert_ok(["convert", out, "-filter", "Triangle", "-resize", f"{w0}x{h0}!", out]):
        return None
    try:
        info = subprocess.run(["convert", out, "-format", "%[fx:minima]", "info:"], capture_output=True, text=True, timeout=60).stdout
        if float(info) > 0.99:
            return None
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return None
    return out


def _combine_with_map(img, map_path, mode, work_dir, tag):
    """img divisée (mode « Divide_Src ») ou multipliée (« Multiply ») par la carte des aplats ; img inchangée en cas d'échec."""
    a = os.path.join(work_dir, f"ft-a-{tag}.ppm")
    b = os.path.join(work_dir, f"ft-b-{tag}.ppm")
    img.save(a, "PPM")
    if _convert_ok(["convert", a, map_path, "-compose", mode, "-composite", b]):
        res = QImage(b)
        if not res.isNull():
            return res
    return img


def _remettre_photos(net, avant, zones, work_dir, tag, ref, responsive):
    """Photos et cartes posées sur la page : le nettoyage du texte y creuserait les couleurs, elles reçoivent la netteté légère."""
    doux = render_pipeline(QPixmap.fromImage(avant), dict(DEFAULT_PARAMS, filter="gentle"), work_dir, tag, ref=ref, responsive=responsive)
    if doux is None or doux.isNull():
        return net
    res = net.convertToFormat(QImage.Format.Format_RGB32)
    w, h, marge = res.width(), res.height(), 0.004 * max(res.width(), res.height())       # bord flou de la carte compris
    p = QPainter(res)
    for x, y, lz, hz in zones:
        r = QRectF(x * w - marge, y * h - marge, lz * w + 2 * marge, hz * h + 2 * marge).toAlignedRect().intersected(res.rect())
        p.drawPixmap(r, doux, r)
    p.end()
    return res


def clean_image(img, opts, dpi, work_dir, tag, responsive=False, ref=None, info=None):
    """Nettoyage d'une page (QImage) selon les options {sharp, color ("auto", True ou False), keep_paper (rend sa teinte au papier blanchi par la netteté), erase (bandes repeintes, taille gardée), edges (bandes retirées + rognage), blank, bite, fixed} : d'abord les
    bords (sinon les bandes faussent la netteté), puis la netteté, puis le blanc, puis la marge fixe
    (fixed = {top, bottom, left, right} en mm, ou None). Renvoie une QImage.
    `ref` : la page en pleine taille quand `img` n'en est qu'un aperçu réduit ; le filtre règle alors son
    grain et son flou d'après la page entière, et l'aperçu montre donc le vrai résultat (sans cela, un
    aperçu réduit épaissit le texte bien plus que le traitement réel).
    `info` : dictionnaire facultatif ; reçoit "offset" = (x, y), la position dans `img` du coin haut gauche du résultat (pour
    montrer dans l'aperçu ce qui a été coupé)."""
    out = img
    ox = oy = 0
    if opts.get("erase") and not opts.get("edges"):         # effacer les bandes sans changer la taille (le rognage les retire déjà)
        r = scan_edge_rect(out, dpi, 0.0)
        if info is not None:
            info["erased"] = bool(r)
        flooded = erase_dark_corners(out)                   # d'abord les zones sombres reliées au bord (coins en biseau), puis le cadre
        if r:
            out = erase_scan_bands(flooded, r)
        else:
            out = flooded
        if info is not None and out is not img:
            info["erased"] = True
    if opts.get("edges"):
        r = scan_edge_rect(out, dpi, opts.get("bite", 2.0))
        if r:
            out = out.copy(QRect(r[0], r[1], r[2] - r[0] + 1, r[3] - r[1] + 1))
            ox, oy = ox + r[0], oy + r[1]
    if opts.get("sharp"):
        params = dict(DEFAULT_PARAMS)
        keep = opts.get("color")
        page = img if ref is None else (ref.toImage() if hasattr(ref, "toImage") else ref)   # la page entière : l'aperçu réduit choisit comme le résultat final
        if keep == "auto":
            keep = page_has_color(page)         # automatique : en couleur seulement si la page a des couleurs franches
        params["filter"] = "autocolor" if keep else "auto"      # « Garder les couleurs » : pas de passage en gris
        propre = keep and page_is_clean(page)
        if propre:
            params["filter"] = "gentle"                         # scan déjà propre : blanc du papier et netteté légère seulement
        before = out
        photos = []
        if not propre:
            if opts.get("color"):                               # tout en gris demandé : rien à préserver
                photos = zones_photo(out, work_dir, f"cl-{tag}")
            papier, uniforme = carte_du_papier(out, os.path.join(work_dir, f"papier-{tag}.ppm"))
            if papier:                                          # côté sombre ou papier jauni : papier uniforme avant le nettoyage
                out = _combine_with_map(out, papier, "Divide_Src", work_dir, f"p-{tag}")
                if uniforme and keep:
                    params["filter"] = "uni"
        eclaire = out
        tints = flat_tints_map(out, work_dir, f"cl-{tag}") if params["filter"] == "auto" else None
        entree = _combine_with_map(out, tints, "Divide_Src", work_dir, f"d-{tag}") if tints else out    # aplats gris traités comme du papier
        res = render_pipeline(QPixmap.fromImage(entree), params, work_dir, f"cl-{tag}", ref=ref, responsive=responsive)
        if res is not None and not res.isNull():
            out = res.toImage()
            if tints:
                out = _combine_with_map(out, tints, "Multiply", work_dir, f"m-{tag}")                   # puis ils retrouvent leur teinte
            if photos:
                out = _remettre_photos(out, eclaire, photos, work_dir, f"ph-{tag}", ref, responsive)
            if opts.get("keep_paper"):
                # « Garder la couleur du papier » : la netteté a blanchi le papier ; on lui rend sa teinte d'origine (le texte reste net).
                pc = paper_color(before, 0.5)
                if pc and max(pc) - min(pc) >= 12:            # papier blanc : rien à rendre
                    tinted = render_pipeline(QPixmap.fromImage(out), dict(DEFAULT_PARAMS, paper=pc), work_dir, f"cp-{tag}",
                                             responsive=responsive)
                    if tinted is not None and not tinted.isNull():
                        out = tinted.toImage()
    if opts.get("blank"):
        r = blank_trim_rect(out, dpi, work_dir, f"cl-{tag}")
        if r:
            out = out.copy(QRect(r[0], r[1], r[2] - r[0] + 1, r[3] - r[1] + 1))
            ox, oy = ox + r[0], oy + r[1]
    fx = opts.get("fixed")
    if fx:
        r = fixed_margin_rect(out.width(), out.height(), dpi, fx["top"], fx["bottom"], fx["left"], fx["right"])
        if r:
            out = out.copy(QRect(r[0], r[1], r[2] - r[0] + 1, r[3] - r[1] + 1))
            ox, oy = ox + r[0], oy + r[1]
    if info is not None:
        info["offset"] = (ox, oy)
    return out
