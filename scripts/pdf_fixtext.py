"""« Corriger le texte » : mots, polices et couleurs lus dans le PDF ou par OCR, choix de la police, installation d'une police manquante, fenêtre de correction.

Module de l'éditeur de PDF (Boîte à outils Dolphin), extrait de pdf_page_picker.py : le code est identique."""
import sys
import os
import re
import subprocess
import shutil
import math
import random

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
    from PyQt6.QtWidgets import (
        QApplication, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QWidget, QCheckBox, QFrame,
        QMessageBox, QProgressDialog, QFileDialog, QInputDialog, QSlider, QLineEdit, QDialogButtonBox
    )
    from PyQt6.QtCore import Qt, QTimer, QPointF, QRectF, QRect
    from PyQt6.QtGui import QPainter, QColor, QImage, QLinearGradient, QBrush, qGray
    from PyQt6.QtGui import QFont, QFontMetricsF, QFontDatabase, QRawFont
except ImportError:
    print("ERREUR: python3-pyqt6 n'est pas installé.", file=sys.stderr)
    print(__import__("projet").CONSEIL_PYQT, file=sys.stderr)
    sys.exit(2)


from pdf_ui import (
    Busy, make_font_combo, set_tooltip,
)


def pdf_scan_pages(pdf_path, min_cover=0.8):
    """Pages d'un PDF qui sont de vrais scans ou photos : une image qui couvre
    au moins `min_cover` (80 %) de la page. Les autres (texte numérique, tableaux,
    graphiques) n'ont rien à gagner à passer en image : elles y perdraient leur
    texte et leurs couleurs. Renvoie un ensemble de numéros de page (à partir de 1)."""
    try:
        sizes = subprocess.run(["pdfinfo", "-f", "1", "-l", "100000", pdf_path],
                               capture_output=True, text=True, timeout=60).stdout
        area = {int(n): float(w) * float(h) / 5184.0   # points² -> pouces²
                for n, w, h in re.findall(r"^Page\s+(\d+)\s+size:\s+([\d.]+)\s+x\s+([\d.]+)", sizes, re.M)}
        listing = subprocess.run(["pdfimages", "-list", pdf_path],
                                 capture_output=True, text=True, timeout=120).stdout
    except (OSError, subprocess.TimeoutExpired):
        return None     # inconnu : on traite tout comme avant
    best = {}
    for line in listing.splitlines()[2:]:
        c = line.split()
        if len(c) < 14 or c[2] != "image":
            continue
        try:
            page, w, h, xppi, yppi = int(c[0]), int(c[3]), int(c[4]), float(c[12]), float(c[13])
        except ValueError:
            continue
        if xppi > 0 and yppi > 0 and page in area and area[page] > 0:
            best[page] = max(best.get(page, 0.0), (w / xppi) * (h / yppi) / area[page])
    return {pg for pg, cover in best.items() if cover >= min_cover}


def _words_from_bbox(out, img_w, img_h):
    """Mots d'UNE page à partir du texte « pdftotext -bbox » (la balise <page …> et ses mots)."""
    import html as _html
    m = re.search(r'<page width="([\d.]+)" height="([\d.]+)"', out)
    if not m or float(m.group(1)) <= 0 or float(m.group(2)) <= 0:
        return []
    pw, ph = float(m.group(1)), float(m.group(2))
    if abs((pw / ph) - (img_w / img_h)) > 0.02 * (pw / ph):
        return []       # page tournée ou recadrée : les coordonnées ne correspondraient pas
    k = img_w / pw
    words = []
    for x0, y0, x1, y1, t in re.findall(
            r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', out):
        x0, y0, x1, y1 = float(x0) * k, float(y0) * k, float(x1) * k, float(y1) * k
        if x1 > x0 and y1 > y0 and _html.unescape(t).strip():
            words.append((QRectF(x0, y0, x1 - x0, y1 - y0), _html.unescape(t)))
    return words


def fix_words_pdf(pdf_path, page, img_w, img_h):
    """Mots d'une page de PDF numérique : liste de (QRectF en pixels de l'image,
    texte). Vide si la page n'a pas de texte ou si sa forme ne correspond pas."""
    try:
        out = subprocess.run(["pdftotext", "-bbox", "-f", str(page), "-l", str(page), pdf_path, "-"],
                             capture_output=True, text=True, timeout=60).stdout
    except (OSError, subprocess.TimeoutExpired):
        return []
    return _words_from_bbox(out, img_w, img_h)


def fix_words_pdf_many(pdf_path, jobs, progress=None):
    """Mots de plusieurs pages d'un même PDF en UNE lecture (beaucoup plus rapide que page par page pour un long
    document). jobs : [(page, img_w, img_h)]. Renvoie {page : mots}, comme fix_words_pdf pour chaque page."""
    try:
        out = subprocess.run(["pdftotext", "-bbox", pdf_path, "-"], capture_output=True, text=True, timeout=900).stdout
    except (OSError, subprocess.TimeoutExpired):
        return {}
    chunks = out.split("<page ")[1:]
    res = {}
    for n, (page, w, h) in enumerate(jobs):
        if 1 <= page <= len(chunks):
            res[page] = _words_from_bbox("<page " + chunks[page - 1], w, h)
        if progress is not None:
            progress(n + 1)
    return res


# Polices courantes : à égalité, on préfère celles-ci (ce sont celles que les documents utilisent le plus).
GUESS_FONTS = ["Liberation Serif", "Liberation Sans", "DejaVu Serif", "DejaVu Sans", "Noto Serif", "Noto Sans",
               "Source Serif 4", "Source Serif Pro", "Source Sans 3", "Source Sans Pro", "Nimbus Roman", "Nimbus Sans",
               "FreeSerif", "FreeSans", "Carlito", "Caladea", "Open Sans", "Roboto", "Lato", "Cantarell",
               "Times New Roman", "Arial", "Helvetica", "Cambria", "Calibri", "Georgia", "Verdana", "Ubuntu"]
_GUESS_SKIP = ("unifont", "emoji", "symbol", "dingbat", "icon", "awesome", "math", "music", "braille", "wingding", "webding", "mono", "code", "console", "courier",
               "cjk", "fallback", "gothic", "ipa", " black", " heavy", " thin", "hairline", "extrabold", "ultra",
               " headling", " heading", " display", " condensed", " narrow", " compressed", " bold", " semibold", " demibold")


# Familles dont le nom annonce déjà une graisse particulière (« Merriweather Regular Headling », « Lato Medium »…) :
# elles s'affichent plus grasses ou plus fines que la normale sans que la case « Gras » soit cochée, ce qui
# trompe. On ne garde que les familles « normales » ; gras et épaisseur se règlent à part.
_GUESS_WEIGHT_RE = re.compile(r"\b(thin|hairline|extra ?light|ultra ?light|semi ?light|light|medium|semi ?bold|demi ?bold|"
                              r"bold|extra ?bold|ultra ?bold|black|heavy|headling|headline|poster|fat|"
                              r"demi|medm|smbld|smbd|semibd|extbd|xbd|blk|hvy|md|lt|bd|cond|condensed|narrow|compressed|extended|"
                              r"extlt|semcond|semicond|extcond|alts|alt|swash|deco|decorative|script|handwriting)\b|\[", re.I)


try:
    from i18n import tr as _tr_local         # traduction (anglais) : sans effet en français
except ImportError:
    def _tr_local(texte):
        return texte


# Un caractère typique de chaque écriture non européenne : une police qui en contient un est faite (aussi) pour cette écriture.
_ECHANTILLON_EXOTIQUE = [0x05D0, 0x0628, 0x0710, 0x0780, 0x0905, 0x0985, 0x0A05, 0x0A85, 0x0B05, 0x0B85, 0x0C05, 0x0C85, 0x0D05,
                         0x0D85, 0x0E01, 0x0E81, 0x0F40, 0x1000, 0x1780, 0x1200, 0x13A0, 0x1401, 0x1820, 0x2D30, 0xA000,
                         0x1B170, 0x4E00, 0x3042, 0xAC00, 0x10D0, 0x0531, 0x16A0, 0x07CA, 0x1950, 0x1A00]


def _ecritures_exotiques(fam):
    """Vrai si la police est aussi (ou surtout) faite pour une écriture non européenne (hébreu, arabe, éthiopien, nüshu, indiennes,
    thaï, chinoise…). Les polices courantes de GUESS_FONTS (DejaVu, Noto Sans…) sont exemptées par l'appelant."""
    ws = QFontDatabase.WritingSystem
    exo = [getattr(ws, n) for n in ("Hebrew", "Arabic", "Syriac", "Thaana", "Devanagari", "Bengali", "Gurmukhi", "Gujarati", "Oriya",
                                    "Tamil", "Telugu", "Kannada", "Malayalam", "Sinhala", "Thai", "Lao", "Tibetan", "Myanmar", "Khmer",
                                    "Ogham", "Runic", "Nko", "Georgian", "Armenian") if hasattr(ws, n)]
    try:
        have = QFontDatabase.writingSystems(fam)
        if any(w in have for w in exo):
            return True
        brut = QRawFont.fromFont(QFont(fam))             # la police seule, sans les polices de secours de Qt
        if not brut.isValid():
            return False
        return any(brut.supportsCharacter(c) for c in _ECHANTILLON_EXOTIQUE)
    except Exception:
        return False


def _latin_families():
    """Toutes les polices installées capables d'écrire du français (hors symboles, emoji, chasse fixe)."""
    out = []
    for fam in QFontDatabase.families():
        if fam.lower() in ("sans", "sans serif", "sans-serif", "serif"):
            continue            # nom générique qui renvoie à une autre police de la liste
        low = fam.lower()
        if not fam or fam.startswith(".") or any(k in low for k in _GUESS_SKIP) or _GUESS_WEIGHT_RE.search(fam):
            continue
        if not QFontDatabase.isSmoothlyScalable(fam):
            continue
        if fam not in GUESS_FONTS and _ecritures_exotiques(fam):
            continue            # police faite pour l'hébreu, l'arabe, le tamoul… : mauvaise piste pour du texte français
        fm = QFontMetricsF(QFont(fam))
        if all(fm.inFontUcs4(ord(c)) for c in "aeéèçSo"):
            out.append(fam)
    return out


def guess_font_family(img, items, bg, a_corriger=None):
    """Police installée qui ressemble le plus au texte de l'image (scan, ou police du PDF absente de l'ordinateur).

    items : [(rectangle du mot, texte du mot, ligne de base)], de préférence les mots les plus larges.
    Toutes les polices installées sont essayées : chacune écrit le mot à la même largeur, sur la même ligne
    de base ; on compare la « carte d'encre » obtenue à celle de l'image (corrélation), en tolérant un petit
    décalage. Deux passes : un tri rapide (premier mot) de toutes les polices, puis une comparaison fine
    des meilleures sur tous les mots, avec leurs variantes grasse / italique.
    a_corriger : le mot à corriger (même forme), quand items sont ses voisins de ligne. La famille vient des voisins,
    mais le gras et l'italique se lisent sur le mot lui-même.
    Renvoie (famille, gras, italique, [autres polices proches]) ou None si rien ne ressemble assez."""
    cands = _latin_families()
    items = [(r, t.strip(), b) for r, t, b in items if len(t.strip()) >= 3 and r.width() >= 12 and r.height() >= 6]
    if not cands or not items:
        return None
    ink_pen = QColor("black") if bg.lightness() > 128 else QColor("white")
    pad = 3

    class Target:
        """Un mot à comparer : petit cadre découpé dans l'image + ses dimensions."""
        def __init__(self, rect, word, baseline):
            self.rect, self.word = rect, word
            x0, y0 = int(rect.left()) - pad, int(rect.top()) - pad
            self.w = int(math.ceil(rect.width())) + 2 * pad
            self.h = int(math.ceil(rect.height())) + 2 * pad
            self.crop = img.copy(x0, y0, self.w, self.h)
            self.base_y = baseline - y0
            self.gauche, self.largeur = self._encre()

        def _encre(self):
            """Début et largeur du tracé du mot dans le cadre : le rectangle lu peut compter les blancs du bord des lettres."""
            fond = bg.lightness()
            col = [max(abs(QColor(self.crop.pixel(x, y)).lightness() - fond) for y in range(self.h)) for x in range(self.w)]
            noires = [x for x, v in enumerate(col) if v > 0.4 * max(col)] or [pad, self.w - pad - 1]
            return noires[0], max(1, noires[-1] - noires[0] + 1)

    targets = [Target(*it) for it in items[:3]]

    def ink_map(im, sw, sh):
        small = im.scaled(sw, sh, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        g = [[QColor(small.pixel(x, y)).lightness() for x in range(sw)] for y in range(sh)]
        flat = [v for row in g for v in row]
        hi = max(bg.lightness(), max(flat))
        span = max(1, hi - min(flat))
        return [[(hi - v) / span for v in row] for row in g]

    def score(a, b, sw, sh, shifts):
        best = -1.0
        for dy in shifts:
            for dx in shifts:
                pairs = []
                for y in range(max(0, dy), min(sh, sh + dy)):
                    ra, rb = a[y], b[y - dy]
                    for x in range(max(0, dx), min(sw, sw + dx)):
                        pairs.append((ra[x], rb[x - dx]))
                n = len(pairs)
                if n < 4:
                    continue
                xs = sum(p for p, _q in pairs) / n
                ys = sum(q for _p, q in pairs) / n
                sxx = sum((p - xs) ** 2 for p, _q in pairs)
                syy = sum((q - ys) ** 2 for _p, q in pairs)
                sxy = sum((p - xs) * (q - ys) for p, q in pairs)
                if sxx > 0 and syy > 0:
                    best = max(best, sxy / math.sqrt(sxx * syy))
        return best

    def render(t, fam, bold, italic):
        font = QFont(fam)
        font.setBold(bold)
        font.setItalic(italic)
        font.setPixelSize(100)
        font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias | QFont.StyleStrategy.NoSubpixelAntialias)
        font.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
        trace = QFontMetricsF(font).tightBoundingRect(t.word)
        if trace.width() <= 0:
            return None
        taille = max(4, round(100.0 * t.largeur / trace.width()))
        font.setPixelSize(taille)
        im = QImage(t.w, t.h, QImage.Format.Format_RGB32)
        im.fill(bg)
        p = QPainter(im)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        p.setFont(font)
        p.setPen(ink_pen)
        p.drawText(QPointF(t.gauche - trace.left() * taille / 100.0, t.base_y), t.word)
        p.end()
        return im

    def run(fams, tgts, divisor, shifts, bold=False, italic=False):
        """[(note moyenne, famille)] triées, pour la variante demandée."""
        refs = []
        for t in tgts:
            f = max(1, int(t.w / divisor))
            sw, sh = max(4, t.w // f), max(4, t.h // f)
            refs.append((t, sw, sh, ink_map(t.crop, sw, sh)))
        res = []
        for fam in fams:
            tot, n = 0.0, 0
            for t, sw, sh, ref in refs:
                im = render(t, fam, bold, italic)
                if im is not None:
                    tot += score(ref, ink_map(im, sw, sh), sw, sh, shifts)
                    n += 1
            if n:
                res.append((tot / n + (0.03 if fam in GUESS_FONTS else 0.0), fam))
        res.sort(reverse=True)
        return res

    coarse = run(cands, targets[:1], 40, (0,))                    # tri rapide de toutes les polices
    short = [fam for _sc, fam in coarse[:24]]
    fine = [(sc, fam, False, False) for sc, fam in run(short, targets, 90, (-1, 0, 1))]
    # Le tri rapide se fait en maigre : pour un texte gras, la bonne police peut y être mal classée. Le gras les essaie toutes.
    for bold, italic, handicap, combien in ((True, False, 0.03, 24), (False, True, 0.03, 8), (True, True, 0.05, 8)):
        fine += [(sc - handicap, fam, bold, italic) for sc, fam in run(short[:combien], targets, 90, (-1, 0, 1), bold, italic)]
    if not fine:
        return None
    fine.sort(reverse=True)
    best_sc, best_fam, is_bold, is_italic = fine[0]
    if best_sc < 0.3:
        return None
    if a_corriger is not None:
        cible = [Target(*a_corriger)]
        styles = ((False, False, 0.0), (True, False, 0.03), (False, True, 0.03), (True, True, 0.05))
        _sc, is_bold, is_italic = max((sc - handicap, b, i) for b, i, handicap in styles
                                      for sc, _f in run([best_fam], cible, 90, (-1, 0, 1), b, i))
    others = []
    for _sc, fam, _b, _i in fine[1:]:
        if fam != best_fam and fam not in others:
            others.append(fam)
        if len(others) >= 5:
            break
    return best_fam, is_bold, is_italic, others


def _same_text_line(a, b):
    """Deux rectangles de mots sont-ils sur la même ligne de texte ? On compare leurs centres
    verticaux (et non le recouvrement : les rectangles des petites images de touches sont très
    hauts et mordraient sur les lignes voisines)."""
    return abs(a.center().y() - b.center().y()) < 0.3 * min(a.height(), b.height())


def fix_font_runs(pdf_path, page, img_w, img_h):
    """Polices utilisées dans une page de PDF numérique (via pdftohtml) : liste de
    (QRectF en pixels de l'image, nom de police, gras, italique, couleur « #rrggbb »
    ou None). Vide si indisponible."""
    import html as _html
    try:
        out = subprocess.run(["pdftohtml", "-xml", "-i", "-f", str(page), "-l", str(page), "-stdout", pdf_path],
                             capture_output=True, text=True, timeout=60).stdout
    except (OSError, subprocess.TimeoutExpired):
        return []
    m = re.search(r'<page number="\d+" position="absolute" top="\d+" left="\d+" height="([\d.]+)" width="([\d.]+)"', out)
    if not m or float(m.group(1)) <= 0 or float(m.group(2)) <= 0:
        return []
    ph, pw = float(m.group(1)), float(m.group(2))
    if abs((pw / ph) - (img_w / img_h)) > 0.02 * (pw / ph):
        return []
    fonts = {}
    for fid, rest in re.findall(r'<fontspec id="(\d+)"([^>]*)/>', out):
        fm = re.search(r'family="([^"]*)"', rest)
        cm = re.search(r'color="(#[0-9a-fA-F]{6})"', rest)
        if fm:
            fonts[fid] = (_html.unescape(fm.group(1)), cm.group(1) if cm else None)
    kx, ky = img_w / pw, img_h / ph
    runs = []
    for top, left, width, height, fid, inner in re.findall(
            r'<text top="([\d.-]+)" left="([\d.-]+)" width="([\d.]+)" height="([\d.]+)" font="(\d+)">(.*?)</text>', out):
        spec = fonts.get(fid)
        if not spec or float(width) <= 0:
            continue
        runs.append((QRectF(float(left) * kx, float(top) * ky, float(width) * kx, float(height) * ky),
                     spec[0], "<b>" in inner, "<i>" in inner, spec[1]))
    return runs


def fix_words_and_fonts(pdf_path, page, img_w, img_h):
    """Mots et polices d'une page en un seul appel (pour bg_call)."""
    return (fix_words_pdf(pdf_path, page, img_w, img_h), fix_font_runs(pdf_path, page, img_w, img_h))


_FONT_ALIASES = {
    "arial": "Liberation Sans", "arialmt": "Liberation Sans", "helvetica": "Liberation Sans",
    "timesnewroman": "Liberation Serif", "timesnewromanps": "Liberation Serif", "times": "Liberation Serif",
    "timesnewromanpsmt": "Liberation Serif", "couriernew": "Liberation Mono", "courier": "Liberation Mono",
    "calibri": "Carlito", "cambria": "Caladea",
}
_SERIF_HINTS = ("serif", "times", "georgia", "roman", "garamond", "minion", "cambria", "palatino", "book",
                "charter", "caladea", "baskerville", "didot", "bodoni", "century", "libre", "merriweather")


def resolve_pdf_font(pdf_name):
    """Nom de police d'un PDF (ex. « ABCDEF+SourceSerif4-Regular ») -> (famille installée
    ou None, a_petits_traits). Cherche la police dans celles du système, sinon un équivalent."""
    name = re.sub(r"^[A-Z]{6}\+", "", pdf_name or "")
    base = re.sub(r"[-,](Regular|Bold|Italic|Oblique|BoldItalic|BoldOblique|Light|Medium|Semibold|Roman|Book|Black|Cond.*)$",
                  "", name, flags=re.I)
    norm = lambda t: re.sub(r"[^a-z0-9]", "", t.lower())
    nb = norm(base)
    try:
        installed = QFontDatabase.families()
    except Exception:
        installed = []
    for fam in installed:
        if norm(fam) == nb:
            return fam, any(h in nb for h in _SERIF_HINTS)
    for fam in installed:                       # « SourceSerif4 » ~ « Source Serif 4 »
        nf = norm(fam)
        if nf and (nf.startswith(nb) or nb.startswith(nf)) and abs(len(nf) - len(nb)) <= 4:
            return fam, any(h in nb for h in _SERIF_HINTS)
    # Même famille sous un autre numéro ou suffixe (Source Serif Pro / Source Serif 4, Noto Sans Display...)
    core = lambda t: re.sub(r"(pro|std|mt|ps|display|text|variable|variablefont|\d+)+$", "", t)
    cb = core(nb)
    if len(cb) >= 6:
        cands = [f for f in installed if core(norm(f)) == cb]
        if cands:
            cands.sort(key=lambda f: (any(k in f.lower() for k in ("display", "caption", "subhead", "smtext")), len(f)))
            return cands[0], any(h in nb for h in _SERIF_HINTS)
    alias = _FONT_ALIASES.get(nb)
    if alias and alias in installed:
        return alias, alias == "Liberation Serif"
    serif = any(h in nb for h in _SERIF_HINTS)
    return None, serif


def merge_sparse_words(words, extra):
    """Ajoute à words (liste de (QRectF, texte)) les mots de extra qui n'en recouvrent aucun (lecture « texte
    épars » d'un formulaire à cases, qui retrouve ce que la lecture normale saute). Rend (mots, nombre ajouté),
    remis dans l'ordre de lecture (lignes de haut en bas, mots de gauche à droite) quand il y a des ajouts."""
    def covered(r):
        area = max(1.0, r.width() * r.height())
        for r2, _t in words:
            inter = r.intersected(r2)
            if inter.width() > 0 and inter.height() > 0 and inter.width() * inter.height() >= 0.3 * area:
                return True
        return False
    add = [(r, t) for r, t in extra if not covered(r)]
    if not add:
        return words, 0
    merged = list(words) + add
    hs = sorted(r.height() for r, _t in merged)
    band = max(4.0, 0.7 * hs[len(hs) // 2])
    merged.sort(key=lambda w: (round(w[0].center().y() / band), w[0].x()))
    return merged, len(add)


def join_words_in_lines(words):
    """[(QRectF, texte)] -> texte, mots d'une même ligne séparés par une espace, lignes séparées par un retour."""
    items = [(r, t) for r, t in words if t and t.strip()]
    if not items:
        return ""
    hs = sorted(r.height() for r, _t in items)
    tol = 0.6 * hs[len(hs) // 2]
    lines = []
    for r, t in sorted(items, key=lambda it: it[0].center().y()):
        if lines and abs(lines[-1][0] - r.center().y()) <= tol:
            lines[-1][1].append((r.left(), t))
        else:
            lines.append([r.center().y(), [(r.left(), t)]])
    return "\n".join(" ".join(t for _x, t in sorted(row)) for _y, row in lines)


def fix_words_image(image_path, psm=None):
    """Mots reconnus par tesseract (OCR) sur une image : liste de (QRectF, texte).
    psm : mode de segmentation de tesseract (11 = texte épars, utile sur un formulaire à cases)."""
    if shutil.which("tesseract") is None:
        return []
    try:
        import ocr_langues
        lang = ocr_langues.chaine()
        cmd = ["tesseract", image_path, "stdout"] + (["-l", lang] if lang else []) + \
              (["--psm", str(psm)] if psm else []) + ["tsv"]
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=240).stdout
    except (OSError, subprocess.TimeoutExpired):
        return []
    words = []
    for line in out.splitlines()[1:]:
        c = line.split("\t")
        if len(c) < 12 or c[0] != "5":
            continue
        try:
            conf = float(c[10])
            x, y, w, h = float(c[6]), float(c[7]), float(c[8]), float(c[9])
        except ValueError:
            continue
        text = c[11].strip()
        if text and conf >= 30 and w > 0 and h > 0:
            words.append((QRectF(x, y, w, h), text))
    return words


def _chroma(c):
    """Vivacité d'une couleur (entier 0xRRGGBB ou QColor) : écart entre son canal le plus fort et le plus faible."""
    if not isinstance(c, int):
        c = c.rgb()
    r, g, b = (c >> 16) & 255, (c >> 8) & 255, c & 255
    return max(r, g, b) - min(r, g, b)


def erase_patch(img, rect, smooth=0):
    """Pièce de fond pour gommer `rect` : QImage de la taille de la zone, ou None quand un aplat suffit (fond
    uniforme, fond sombre, case de couleur différente, zone énorme). Sur un fond qui change d'un endroit à l'autre
    (bandes de teintes d'une fiche de paie, ombre d'un pli, dégradé de scanner), un aplat se voit : ici chaque
    colonne (ou chaque ligne, si la zone est plus haute que large) reprend le dégradé entre les pixels juste avant
    et juste après la zone. Un pixel d'encre au bord (une lettre voisine) n'est jamais repris."""
    W, H = img.width(), img.height()
    r = QRect(int(rect.left()), int(rect.top()), int(rect.width()), int(rect.height())).intersected(QRect(0, 0, W, H))
    if r.width() < 4 or r.height() < 4 or r.width() * r.height() > 0.35 * W * H:
        return None
    if _fond_clair_des_bords(img, QRectF(r)) is not None:
        return None                                # zone à cheval sur deux fonds : un aplat du fond clair, pas un dégradé entre les deux
    ring, _fg = fix_sample_colors(img, QRectF(r))
    if ring.lightness() < 110:
        return None
    inner = erase_fill_color(img, QRectF(r))
    if abs(inner.red() - ring.red()) + abs(inner.green() - ring.green()) + abs(inner.blue() - ring.blue()) > 45:
        return None                                # zone d'une autre couleur que son entourage (case blanche cernée de vert)
    across = r.height() <= r.width()               # dégradé entre le haut et le bas, colonne par colonne
    n = r.width() if across else r.height()
    span = 3 + 2 * (max(0, min(100, int(smooth))) // 20)   # 3 colonnes (bords de bandes nets) ; jusqu'à 13 avec le fondu : moins de rayures
    d0, d1 = 3, 17                                 # on lit le papier de 3 à 17 pixels au-delà de la zone, pas à son bord : juste à côté d'un pli, le papier est plus clair ou plus foncé (arête du pli) que quelques pixels plus loin

    def lignes_propres(side):
        """Distances d (de d0 à d1) dont la rangée de pixels n'est pas un trait : une ligne de pointillés ou un filet qui court le long de
        la zone assombrit tous ses pixels d'un même rang ; ces rangées-là ne servent pas à calculer le fond (sinon : rayures)."""
        moy = {}
        for d in range(d0, d1 + 1):
            tot = nb = 0
            for a in range(0, n, 3):
                if across:
                    x = min(r.right(), r.left() + a)
                    y = r.top() - d if side == 0 else r.bottom() + d
                else:
                    y = min(r.bottom(), r.top() + a)
                    x = r.left() - d if side == 0 else r.right() + d
                if 0 <= x < W and 0 <= y < H:
                    c = img.pixel(x, y)
                    tot += (max((c >> 16) & 255, (c >> 8) & 255, c & 255) + min((c >> 16) & 255, (c >> 8) & 255, c & 255)) // 2
                    nb += 1
            if nb:
                moy[d] = tot / nb
        if not moy:
            return set(range(d0, d1 + 1))
        haut = max(moy.values())
        return {d for d, m in moy.items() if m >= haut - 6} or set(moy)

    propres = (lignes_propres(0), lignes_propres(1))

    def sample(i, side):
        """Couleur du papier au bord `side` (0 avant, 1 après) pour la colonne/ligne i : médiane des pixels lus, sans
        les pixels d'encre (nettement plus sombres que le reste). None si rien n'est lisible."""
        px = []
        pixel = img.pixel
        for a in range(i - span // 2, i + span // 2 + 1):
            for d in propres[side]:
                if across:
                    x = min(r.right(), max(r.left(), r.left() + a))
                    y = r.top() - d if side == 0 else r.bottom() + d
                else:
                    y = min(r.bottom(), max(r.top(), r.top() + a))
                    x = r.left() - d if side == 0 else r.right() + d
                if 0 <= x < W and 0 <= y < H:
                    c = pixel(x, y)
                    px.append(((max((c >> 16) & 255, (c >> 8) & 255, c & 255) + min((c >> 16) & 255, (c >> 8) & 255, c & 255)) // 2, c))
        if len(px) < 6:
            return None
        px.sort()
        ref = px[(len(px) * 3) // 4][0]             # le papier est plutôt clair : l'encre est bien plus sombre que cette valeur
        ref = max(ref, ring_l - 30)                  # et jamais plus sombre que le papier autour de la zone (trait de cadre voisin)
        paper = [t for t in px if t[0] >= ref - 22 and _chroma(t[1]) <= ring_chroma + 45]   # pas de trait de couleur vive (filigrane orange, surligneur) : ce n'est pas du papier
        if len(paper) < 4:
            return None
        chromas = sorted(_chroma(t[1]) for t in paper)
        net = chromas[len(chromas) // 4] + 14                # le papier de la bande est plus terne que le bord pâle (anti-crénelage) d'un trait de couleur qui la coupe
        paper = [t for t in paper if _chroma(t[1]) <= net] or paper
        return QColor(paper[(len(paper) * 55) // 100][1])   # un peu au-dessus de la médiane (sur la clarté) : quelques pixels d'encre ou de trait ne tirent pas la couleur vers le sombre

    pas = max(1, min(4, n // 300))                  # sur une zone large, une colonne sur 2 à 4 suffit (même rendu, bien plus rapide)
    ring_l = ring.lightness()
    ring_chroma = _chroma(ring.rgb())
    cols = list(range(0, n, pas))
    b_s = {i: sample(i, 0) for i in cols}
    a_s = {i: sample(i, 1) for i in cols}
    before = [b_s[(k // pas) * pas] for k in range(n)]
    after = [a_s[(k // pas) * pas] for k in range(n)]
    for k in range(n):                             # côté illisible : on prend l'autre, sinon la couleur du fond autour
        if before[k] is None:
            before[k] = after[k] if after[k] is not None else ring
        if after[k] is None:
            after[k] = before[k]
    spread = max(max(c.lightness() for c in before), max(c.lightness() for c in after)) - \
        min(min(c.lightness() for c in before), min(c.lightness() for c in after))
    if spread < 5:
        return None                                # fond déjà uniforme : l'aplat est identique
    out = QImage(r.width(), r.height(), QImage.Format.Format_RGB32)
    painter = QPainter(out)
    painter.setPen(Qt.PenStyle.NoPen)
    for k in range(n):
        if across:
            g = QLinearGradient(0, 0, 0, r.height())
            g.setColorAt(0.0, before[k])
            g.setColorAt(1.0, after[k])
            painter.fillRect(QRect(k, 0, 1, r.height()), QBrush(g))
        else:
            g = QLinearGradient(0, 0, r.width(), 0)
            g.setColorAt(0.0, before[k])
            g.setColorAt(1.0, after[k])
            painter.fillRect(QRect(0, k, r.width(), 1), QBrush(g))
    painter.end()
    return out


def paint_erase(painter, img, rect, smooth=0):
    """Gomme la zone `rect` de `img` avec `painter` : pièce de fond qui suit les teintes autour (erase_patch)
    ou, à défaut, aplat de la couleur du fond (erase_fill_color)."""
    patch = erase_patch(img, rect, smooth)
    if patch is not None:
        r = QRect(int(rect.left()), int(rect.top()), int(rect.width()), int(rect.height())).intersected(img.rect())
        painter.drawImage(r.topLeft(), patch)
    else:
        painter.fillRect(rect.toRect() if hasattr(rect, "toRect") else rect, erase_fill_color(img, QRectF(rect)))


def _grain_tile(img, rect, ring_light):
    """Texture du papier : (largeur, hauteur, liste d'écarts de gris) d'un morceau de papier voisin de `rect`, sans encre
    ni pli (le morceau le plus propre autour de la zone), débarrassé de ses teintes lentes (on garde le seul grain).
    None si aucun morceau propre n'est trouvé."""
    W, H = img.width(), img.height()
    tw, th = min(rect.width(), 256), min(rect.height(), 256)
    if tw < 8 or th < 4:
        return None
    gap = 4
    cands = []
    for k in (1, 2, 3):
        cands += [(rect.left(), rect.top() - k * (th + gap)), (rect.left(), rect.bottom() + gap + (k - 1) * (th + gap) + 1),
                  (rect.left() - k * (tw + gap), rect.top()), (rect.right() + gap + (k - 1) * (tw + gap) + 1, rect.top())]
    best = None
    for n, (x0, y0) in enumerate(cands):
        if x0 < 0 or y0 < 0 or x0 + tw > W or y0 + th > H:
            continue
        vals = [[qGray(img.pixel(x, y)) for x in range(x0, x0 + tw)] for y in range(y0, y0 + th)]
        dark = sum(1 for row in vals for v in row if v < ring_light - 14)
        score = (dark, n)
        if best is None or score < best[0]:
            best = (score, vals)
            if dark == 0 and n == 0:
                break
    if best is None or best[0][0] > 0.0002 * tw * th:             # pas la moindre trace d'encre ni de pointillé : sinon elle serait recopiée en rayures
        return None
    vals = best[1]
    r = 6                                                  # flou en boîte (rayon 6) pour retirer les teintes lentes
    def blur_row(row):
        n = len(row)
        acc = [0] * (n + 1)
        for i, v in enumerate(row):
            acc[i + 1] = acc[i] + v
        return [(acc[min(n, i + r + 1)] - acc[max(0, i - r)]) / (min(n, i + r + 1) - max(0, i - r)) for i in range(n)]
    rows = [blur_row(row) for row in vals]
    cols = [blur_row([rows[y][x] for y in range(th)]) for x in range(tw)]
    delta = [[max(-9.0, min(9.0, vals[y][x] - cols[x][y])) for x in range(tw)] for y in range(th)]     # le grain seul : jamais un trait ou une tache
    return tw, th, delta


def _pixels_32(image, lecture_seule=False):
    """(tableau d'entiers 32 bits, pixels par ligne) d'une QImage 32 bits : lecture et écriture directes des pixels
    (lecture seule : l'image n'est pas dupliquée)."""
    ptr = image.constBits() if lecture_seule else image.bits()
    ptr.setsize(image.sizeInBytes())
    return memoryview(ptr).cast("B").cast("I"), image.bytesPerLine() // 4


def erase_blended(img, rect, strength, fill=None):
    """Gomme `rect` en fondant la zone dans le papier, `strength` de 1 à 100 (0 : gommage simple). Trois effets qui
    montent ensemble : (1) bords qui s'estompent vers l'extérieur (jusqu'à ~2,5 % de la page à 100) (sauf sur l'encre voisine, jamais
    recouverte) ; (2) grain du papier recréé dans la zone avec un morceau de papier voisin sans encre ; (3) teintes de la
    zone suivant les colonnes (erase_patch). Renvoie une nouvelle QImage.
    `fill` (QImage de la taille de la zone) : remplit la zone avec ce morceau au lieu du fond calculé (clonage) ; seuls les
    bords estompés (effet 1) sont alors appliqués."""
    if img.format() not in (QImage.Format.Format_RGB32, QImage.Format.Format_ARGB32, QImage.Format.Format_ARGB32_Premultiplied):
        img = img.convertToFormat(QImage.Format.Format_ARGB32)           # les pixels sont lus et écrits comme des entiers : format 32 bits
    W, H = img.width(), img.height()
    r = QRect(int(rect.left()), int(rect.top()), int(rect.width()), int(rect.height())).intersected(QRect(0, 0, W, H))
    out = QImage(img)
    p = QPainter(out)
    s = max(0, min(100, int(strength)))
    if fill is not None:
        p.drawImage(r.topLeft(), fill)
    else:
        paint_erase(p, img, QRectF(r), s)
    p.end()
    if (s == 0 and fill is None) or r.width() < 4 or r.height() < 4 or r.width() * r.height() > 600000:
        return out
    if fill is None:
        ring, _fg = fix_sample_colors(img, QRectF(r))
        light = ring.lightness()
    # (2) grain recréé : somme du fond et du grain d'un papier voisin (pas en clonage : le morceau copié a déjà le sien)
    amount = min(1.0, s / 40.0)
    tile = _grain_tile(img, r, light) if fill is None and light >= 110 else None
    if tile is not None and amount > 0:
        tw, th, delta = tile
        buf, lpl = _pixels_32(out)                            # pixels lus et écrits directement (bien plus rapide que pixel/setPixel)
        for y in range(r.height()):
            drow = delta[y % th]
            base = (r.top() + y) * lpl + r.left()
            for x in range(r.width()):
                v = buf[base + x]
                d = amount * drow[x % tw]
                rr = int(((v >> 16) & 255) + d + 0.5)
                gg = int(((v >> 8) & 255) + d + 0.5)
                bb = int((v & 255) + d + 0.5)
                buf[base + x] = 0xFF000000 | ((0 if rr < 0 else 255 if rr > 255 else rr) << 16) | ((0 if gg < 0 else 255 if gg > 255 else gg) << 8) \
                    | (0 if bb < 0 else 255 if bb > 255 else bb)
    # (1) bords estompés vers l'extérieur, irréguliers (ligne qui ondule, coins arrondis) : un bord droit se voit toujours
    m = min(90, round(s / 100.0 * max(W, H) / 30.0))               # à 100 : environ 3,3 % de la plus grande dimension de la page
    if m >= 1:
        rnd = random.Random(r.left() * 7919 + r.top() * 104729 + r.width() * 31 + r.height())
        ph = [rnd.uniform(0, 6.2832) for _ in range(8)]

        def wob(t, k):
            """Ondulation lente le long d'un bord, entre -1 et 1 : trois fréquences (~60, ~22 et ~8 pixels)."""
            return (math.sin(t / 9.5 + ph[k]) + 0.6 * math.sin(t / 3.5 + ph[k + 1]) + 0.4 * math.sin(t / 1.3 + ph[k + 2])) / 2.0

        e = r.adjusted(-m, -m, m, m).intersected(QRect(0, 0, W, H))
        obuf, olpl = _pixels_32(out)
        ibuf, ilpl = _pixels_32(img, True)
        wob_x = {x: wob(x, 0) for x in range(e.left(), e.right() + 1)}      # ondulations calculées une fois par colonne / par ligne
        wob_y = {y: wob(y, 3) for y in range(e.top(), e.bottom() + 1)}
        portee = 1.55 * m + 1                                       # au-delà (bord le plus ondulé compris), le fondu est nul
        sqrt = math.sqrt
        rl, rr_, rt, rb = r.left(), r.right(), r.top(), r.bottom()
        cx = {x: min(max(x, rl), rr_) for x in range(e.left(), e.right() + 1)}
        dxs = {x: (rl - x if x < rl else (x - rr_ if x > rr_ else 0)) for x in cx}
        coeff = 0.55 * m
        inv = 1.0 / float(m + 1)
        for y in range(e.top(), e.bottom() + 1):
            inside_y = rt <= y <= rb
            dy = rt - y if y < rt else (y - rb if y > rb else 0)
            if dy >= portee:
                continue
            dxmax = int(sqrt(portee * portee - dy * dy)) + 1
            wy = wob_y[y]
            srow = min(max(y, rt), rb) * olpl
            irow = y * ilpl
            orow = y * olpl
            xs = range(max(e.left(), rl - dxmax), min(e.right(), rr_ + dxmax) + 1)
            for x in xs:
                dx = dxs[x]
                if inside_y and dx == 0:
                    continue
                dist = sqrt(dx * dx + dy * dy)                               # distance en ligne droite : coins arrondis
                dist -= coeff * (wob_x[x] if dy >= dx else wy)               # le bord ondule : jusqu'à ±55 % de la largeur du fondu
                a = 1.0 - dist * inv
                if a <= 0:
                    continue
                a = 1.0 if a >= 1 else a * a * (3.0 - 2.0 * a)
                sv = obuf[srow + cx[x]]
                ov = ibuf[irow + x]
                sr, sg, sb = (sv >> 16) & 255, (sv >> 8) & 255, sv & 255
                orr, og, ob = (ov >> 16) & 255, (ov >> 8) & 255, ov & 255
                if abs((max(orr, og, ob) + min(orr, og, ob)) // 2 - (max(sr, sg, sb) + min(sr, sg, sb)) // 2) > 22:
                    continue                                # encre voisine, ou fond d'une autre teinte (marge blanche à côté d'un aplat gris) : jamais recouvert
                obuf[orow + x] = 0xFF000000 | (int(sr * a + orr * (1 - a) + 0.5) << 16) | (int(sg * a + og * (1 - a) + 0.5) << 8) | int(sb * a + ob * (1 - a) + 0.5)
    return out


def _strip_mean(img, x0, y0, x1, y1):
    """Couleur moyenne (r, g, b) de la moitié la plus claire des pixels d'une bande (l'encre est ignorée) ; None si vide."""
    W, H = img.width(), img.height()
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if x1 <= x0 or y1 <= y0:
        return None
    step = max(1, int(math.sqrt((x1 - x0) * (y1 - y0) / 4000.0)))
    px = [QColor(img.pixel(x, y)) for y in range(y0, y1, step) for x in range(x0, x1, step)]
    px.sort(key=lambda c: -c.lightness())
    px = px[:max(1, len(px) // 2)]
    n = len(px)
    return (sum(c.red() for c in px) / n, sum(c.green() for c in px) / n, sum(c.blue() for c in px) / n)


def clone_source_rect(img, rect, center):
    """Rectangle source de même taille que la zone, centré sur `center` (x, y), ramené à l'intérieur de l'image."""
    W, H = img.width(), img.height()
    w, h = int(rect.width()), int(rect.height())
    x = min(max(0, int(center[0] - w / 2)), max(0, W - w))
    y = min(max(0, int(center[1] - h / 2)), max(0, H - h))
    return QRect(x, y, min(w, W), min(h, H))


def clone_patch(img, rect, center):
    """Morceau de papier à poser dans `rect` : copié autour de `center`, puis ajusté en teinte aux quatre côtés de la
    zone (chaque côté du morceau est ramené à la couleur du papier qui borde la zone de ce côté)."""
    r = QRect(int(rect.left()), int(rect.top()), int(rect.width()), int(rect.height())).intersected(img.rect())
    src = clone_source_rect(img, r, center)
    w, h = min(r.width(), src.width()), min(r.height(), src.height())
    if w < 2 or h < 2:
        return None
    g, t = 3, 4                                                  # écart et épaisseur des bandes de mesure
    sides = {}
    for name, (dr, sr) in {
            "l": ((r.left() - g - t, r.top(), r.left() - g, r.bottom() + 1), (src.left() - g - t, src.top(), src.left() - g, src.bottom() + 1)),
            "r": ((r.right() + 1 + g, r.top(), r.right() + 1 + g + t, r.bottom() + 1), (src.right() + 1 + g, src.top(), src.right() + 1 + g + t, src.bottom() + 1)),
            "t": ((r.left(), r.top() - g - t, r.right() + 1, r.top() - g), (src.left(), src.top() - g - t, src.right() + 1, src.top() - g)),
            "b": ((r.left(), r.bottom() + 1 + g, r.right() + 1, r.bottom() + 1 + g + t), (src.left(), src.bottom() + 1 + g, src.right() + 1, src.bottom() + 1 + g + t))}.items():
        d, sm = _strip_mean(img, *dr), _strip_mean(img, *sr)
        sides[name] = tuple(a - b for a, b in zip(d, sm)) if d and sm else None
    zero = (0.0, 0.0, 0.0)

    def side(n, other):
        return sides[n] or sides[other] or zero
    dl, dr_, dt, db = side("l", "r"), side("r", "l"), side("t", "b"), side("b", "t")
    along_x = r.width() >= r.height()        # zone en bande : seuls les côtés LONGS comptent (les petits côtés touchent le pli lui-même)
    ref = _strip_mean(img, src.left(), src.top(), src.left() + w, src.top() + h) or (255.0, 255.0, 255.0)
    ref_l = QColor(round(ref[0]), round(ref[1]), round(ref[2])).lightness()
    paper = QColor(round(ref[0]), round(ref[1]), round(ref[2]))
    out = QImage(w, h, QImage.Format.Format_RGB32)
    for y in range(h):
        fy = y / max(1, h - 1)
        for x in range(w):
            fx = x / max(1, w - 1)
            c = QColor(img.pixel(src.left() + x, src.top() + y))
            if c.lightness() < ref_l - 14:                 # de l'encre dans le morceau choisi : jamais recopiée
                c = paper
            ch = []
            for k, v in enumerate((c.red(), c.green(), c.blue())):
                d = (dt[k] * (1 - fy) + db[k] * fy) if along_x else (dl[k] * (1 - fx) + dr_[k] * fx)
                ch.append(max(0, min(255, round(v + d))))
            out.setPixelColor(x, y, QColor(*ch))
    return out


def erase_cloned(img, rect, center, strength=0):
    """Gomme `rect` en y posant un morceau de papier copié autour de `center` (x, y en pixels de l'image), avec les
    bords estompés selon `strength` (comme erase_blended). Sans morceau possible : gommage ordinaire."""
    patch = clone_patch(img, rect, center)
    if patch is None:
        return erase_blended(img, rect, strength)
    r = QRect(int(rect.left()), int(rect.top()), patch.width(), patch.height())
    return erase_blended(img, QRectF(r), strength, fill=patch)


_CACHE_ECHANTILLONS = {}


def _cle_zone(nom, img, rect):
    return (nom, img.cacheKey(), int(rect.left()), int(rect.top()), int(rect.width()), int(rect.height()))


def _retenir(cle, valeur):
    """Mémorise un résultat (quelques entrées seulement) : gommer une zone appelle plusieurs fois le calcul des couleurs de la même zone."""
    if len(_CACHE_ECHANTILLONS) >= 8:
        _CACHE_ECHANTILLONS.pop(next(iter(_CACHE_ECHANTILLONS)))
    _CACHE_ECHANTILLONS[cle] = valeur
    return valeur


def erase_fill_color(img, rect):
    """Couleur pour gommer une zone rectangulaire. Par défaut, celle du fond tout autour (fix_sample_colors) ;
    mais quand la zone est surtout remplie d'une autre couleur claire (une case blanche cernée de vert sur un
    formulaire), c'est cette couleur dominante de l'intérieur qui est reprise, pas celle de l'extérieur."""
    cle = _cle_zone("remplissage", img, rect)
    if cle in _CACHE_ECHANTILLONS:
        return QColor(_CACHE_ECHANTILLONS[cle])
    return QColor(_retenir(cle, _erase_fill_color(img, rect).rgb()))


_FORMATS_32 = (QImage.Format.Format_RGB32, QImage.Format.Format_ARGB32, QImage.Format.Format_ARGB32_Premultiplied)


def _valeurs(img, x0, x1, y0, y1, step):
    """Pixels (entiers 32 bits) du rectangle [x0,x1[ x [y0,y1[ pris de `step` en `step` : lus d'un coup dans la mémoire de
    l'image (bien plus rapide que pixel() un par un). Image dans un autre format : lecture pixel par pixel."""
    if img.format() in _FORMATS_32:
        buf, lpl = _pixels_32(img, True)
        out = []
        for y in range(y0, y1, step):
            row = y * lpl
            out += buf[row + x0:row + x1:step].tolist()
        return out
    return [img.pixel(x, y) for y in range(y0, y1, step) for x in range(x0, x1, step)]


def _tour_de_zone(img, rect):
    """Couleur du papier tout autour de la zone, morceau par morceau et dans l'ordre du tour (haut, droite, bas, gauche) : liste
    de (clarté, couleur), avec None là où il n'y a que de l'encre (gros trait noir, lettre) ou hors de la page."""
    W, H = img.width(), img.height()
    x0, x1 = max(0, int(rect.left())), min(W, int(rect.right()) + 1)
    y0, y1 = max(0, int(rect.top())), min(H, int(rect.bottom()) + 1)
    g, t, pas = 3, 4, 6                            # lu de 3 à 7 pixels au-delà de la zone, par morceaux de 6 pixels
    xs, ys = range(x0, max(x0 + 1, x1 - pas + 1), pas), range(y0, max(y0 + 1, y1 - pas + 1), pas)
    blocs = [(x, y0 - g - t, x + pas, y0 - g) for x in xs] + [(x1 + g, y, x1 + g + t, y + pas) for y in ys]
    blocs += [(x, y1 + g, x + pas, y1 + g + t) for x in reversed(xs)] + [(x0 - g - t, y, x0 - g, y + pas) for y in reversed(ys)]
    tour = []
    for bx0, by0, bx1, by1 in blocs:
        if bx0 < 0 or by0 < 0 or bx1 > W or by1 > H:
            tour.append(None)
            continue
        px = sorted((QColor(v).lightness(), v) for v in _valeurs(img, bx0, bx1, by0, by1, 1))
        clarte, v = px[(len(px) * 3) // 4]         # plutôt clair : un trait fin ou un bout de lettre ne compte pas
        tour.append((clarte, v) if clarte >= 110 else None)
    return tour


def _fond_clair_des_bords(img, rect, ecart=30):
    """Zone à cheval sur deux fonds très différents (marge blanche et aplat gris d'un tableau) : couleur du fond le plus clair
    (le papier), sinon None. Les deux fonds se reconnaissent à une marche nette entre deux teintes stables quand on fait le tour
    de la zone ; une ombre ou un dégradé change peu à peu, et un trait noir n'est pas un fond : dans ces cas, None."""
    tour = _tour_de_zone(img, rect)
    n, cote = len(tour), 4                         # 4 morceaux (24 pixels) de teinte stable de chaque côté de la marche
    if n < 2 * cote + 1:
        return None
    clairs = []
    for i in range(n):
        avant, apres = [tour[(i - k) % n] for k in range(1, cote + 1)], [tour[(i + k) % n] for k in range(1, cote + 1)]   # le morceau i peut être sur la marche
        if None in avant or None in apres:
            continue
        la, lb = [c[0] for c in avant], [c[0] for c in apres]
        if max(la) - min(la) <= 8 and max(lb) - min(lb) <= 8 and abs(sum(la) - sum(lb)) >= ecart * cote:
            clairs.append(max(avant[1], apres[1]))
    return QColor(max(clairs)[1]) if clairs else None


def _erase_fill_color(img, rect):
    deux_fonds = _fond_clair_des_bords(img, rect)
    if deux_fonds is not None:
        return deux_fonds
    ring, _fg = fix_sample_colors(img, rect)
    if ring.lightness() < 110:
        return ring                                  # fond sombre : on reste sur la couleur autour
    W, H = img.width(), img.height()
    x0, x1 = max(0, int(rect.left())), min(W, int(rect.right()) + 1)
    y0, y1 = max(0, int(rect.top())), min(H, int(rect.bottom()) + 1)
    if x1 - x0 < 4 or y1 - y0 < 4:
        return ring
    step = max(1, int(math.sqrt(max(1.0, (x1 - x0) * (y1 - y0)) / 40000.0)))
    buckets = {}
    total = 0
    memo = {}
    for v in _valeurs(img, x0, x1, y0, y1, step):
        m = memo.get(v)
        if m is None:
            r, g, b = (v >> 16) & 255, (v >> 8) & 255, v & 255
            m = memo[v] = False if (max(r, g, b) + min(r, g, b)) // 2 < 110 else ((r >> 4, g >> 4, b >> 4), r, g, b)
        if m is False:
            continue                                 # encre (texte, traits) : ne compte pas
        total += 1
        bk = buckets.get(m[0])
        if bk is None:
            bk = buckets[m[0]] = [0, 0, 0, 0]
        bk[0] += 1
        bk[1] += m[1]
        bk[2] += m[2]
        bk[3] += m[3]
    if total < 20:
        return ring
    n, r, g, b = max(buckets.values(), key=lambda v: v[0])
    if n < 0.5 * total:
        return ring                                  # pas de couleur nettement dominante dedans
    return QColor(r // n, g // n, b // n)


def fix_sample_colors(img, rect):
    """(couleur du fond, couleur du texte) d'une zone de l'image : fond = médiane des
    pixels juste autour de la zone, texte = moyenne des pixels les plus éloignés du fond."""
    cle = _cle_zone("couleurs", img, rect)
    if cle in _CACHE_ECHANTILLONS:
        bg, fg = _CACHE_ECHANTILLONS[cle]
        return QColor(bg), QColor(fg)
    bg, fg = _fix_sample_colors(img, rect)
    _retenir(cle, (bg.rgb(), fg.rgb()))
    return bg, fg


def _fix_sample_colors(img, rect):
    W, H = img.width(), img.height()
    pixel = img.pixel
    x0, x1 = max(0, int(rect.left()) - 3), min(W - 1, int(rect.right()) + 3)
    y0, y1 = max(0, int(rect.top()) - 3), min(H - 1, int(rect.bottom()) + 3)
    # Les quatre côtés de l'anneau sont lus séparément : un côté collé à un trait de cadre ou à une ligne de texte est bien plus
    # sombre que le papier et fausserait la médiane (zone gommée remplie de gris ou d'encre) ; il est écarté s'il l'est nettement.
    cotes = [[pixel(x, y0) for x in range(x0, x1 + 1, 2)], [pixel(x, y1) for x in range(x0, x1 + 1, 2)],
             [pixel(x0, y) for y in range(y0, y1 + 1, 2)], [pixel(x1, y) for y in range(y0, y1 + 1, 2)]]

    def clarte(vals):
        l = sorted((max((v >> 16) & 255, (v >> 8) & 255, v & 255) + min((v >> 16) & 255, (v >> 8) & 255, v & 255)) // 2 for v in vals)
        return l[len(l) // 2] if l else 0
    cotes = [c for c in cotes if c]
    if cotes:
        meilleur = max(clarte(c) for c in cotes)
        cotes = [c for c in cotes if clarte(c) >= meilleur - 40]
    ring = [v for c in cotes for v in c]
    def med(vals):
        vals = sorted(vals)
        return vals[len(vals) // 2]
    if ring:
        bgr, bgg, bgb = (med([(v >> 16) & 255 for v in ring]), med([(v >> 8) & 255 for v in ring]), med([v & 255 for v in ring]))
        bg = QColor(bgr, bgg, bgb)
    else:
        bg = QColor("white")
        bgr, bgg, bgb = 255, 255, 255
    step = max(1, int(math.sqrt(max(1.0, rect.width() * rect.height()) / 60000.0)))
    from collections import Counter
    cnt = Counter(_valeurs(img, max(0, int(rect.left())), min(W, int(rect.right()) + 1),
                           max(0, int(rect.top())), min(H, int(rect.bottom()) + 1), step))
    px = [(abs(((v >> 16) & 255) - bgr) + abs(((v >> 8) & 255) - bgg) + abs((v & 255) - bgb), (v >> 16) & 255, (v >> 8) & 255, v & 255, n)
          for v, n in cnt.items()]                  # couleurs distinctes et leur nombre de pixels (même résultat, bien moins de calcul)
    fg = QColor("black") if bg.lightness() > 128 else QColor("white")
    if px:
        px.sort(key=lambda t: -t[0])
        total = sum(t[4] for t in px)
        reste = max(3, total // 40)                  # les pixels les plus éloignés du fond (centre des traits), pas la moyenne lissée
        sd = sr = sg = sb = k = 0
        for d, r_, g_, b_, n in px:
            u = min(n, reste - k)
            sd += d * u
            sr += r_ * u
            sg += g_ * u
            sb += b_ * u
            k += u
            if k >= reste:
                break
        if k and sd / k >= 120:
            fg = QColor(sr // k, sg // k, sb // k)
    return bg, fg


def _font_base(raw_name):
    """Nom de police du PDF sans préfixe de sous-ensemble ni style : « ABCDEF+SourceSerifPro-Light » -> « SourceSerifPro »."""
    name = re.sub(r"^[A-Z]{6}\+", "", raw_name or "")
    return re.split(r"[-,]", name)[0]


def font_spaced_name(raw_name):
    """« SourceSerifPro-Light » -> « Source Serif Pro » (pour les recherches)."""
    return re.sub(r"(?<=[a-z])(?=[A-Z0-9])|(?<=[A-Z])(?=[A-Z][a-z])", " ", _font_base(raw_name)).strip()


def can_install_fonts():
    """L'installation automatique n'est proposée que sur Fedora (dnf + pkexec), seul système testé, et jamais depuis
    l'AppImage (l'éditeur n'y modifie pas le système de la personne)."""
    if os.environ.get("APPIMAGE") or os.environ.get("APPDIR_EDITEUR"):      # AppImage, ou éditeur seul installé par paquet
        return False
    return os.path.exists("/etc/fedora-release") and shutil.which("dnf") is not None and shutil.which("pkexec") is not None


def _run_busy(cmd, parent, text, timeout=300):
    """Lance une commande en gardant la fenêtre vivante, avec un petit cadre « patiente »."""
    box = QProgressDialog(text, None, 0, 0, parent)
    box.setWindowTitle("Police")
    box.setWindowModality(Qt.WindowModality.NonModal)
    box.setMinimumDuration(0)
    box.show()
    out = ""
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        import time
        t0 = time.time()
        while proc.poll() is None:
            QApplication.processEvents()
            time.sleep(0.05)
            if time.time() - t0 > timeout:
                proc.kill()
                break
        out = proc.stdout.read() if proc.stdout else ""
        code = proc.returncode
    except OSError:
        code = 127
    finally:
        box.close()
    return code, out


def fedora_font_packages(raw_name, parent):
    """Paquets Fedora qui fournissent la police (liste de noms, vide si rien trouvé)."""
    base = re.sub(r"[^a-z0-9]", "", _font_base(raw_name).lower())
    core = re.sub(r"(pro|std|mt|ps|display|text|variable|\d+)+$", "", base)
    patterns = [f"font({base})"]
    if len(core) >= 6:
        patterns.append(f"font({core}*)")
    found = []
    for pat in patterns:
        code, out = _run_busy(["dnf", "repoquery", "--whatprovides", pat, "--queryformat", "%{name}\\n"],
                              parent, f"Recherche de la police dans les dépôts Fedora…\n{pat}", 150)
        for name in out.split():
            if "font" in name and not name.endswith(("-doc", "-devel")) and name not in found:
                found.append(name)
        if found:
            break
    return found


# Recherche « approfondie » : familles de polices de texte courantes dans les documents (noms tels qu'ils
# apparaissent dans les noms de paquets Fedora, sans espaces ni tirets). Seuls les paquets dont le nom contient
# l'un de ces mots sont proposés : on évite ainsi les polices asiatiques, de symboles, de langues rares…
DEEP_FONT_WORDS = (
    "liberation", "dejavu", "freefont", "gnufree", "urwbase35", "texgyre", "nimbus", "c059", "p052",
    "droid", "crosextra", "carlito", "caladea", "gelasio",
    "opensans", "roboto", "lato", "montserrat", "raleway", "poppins", "nunito", "worksans", "karla", "rubik",
    "inter-", "firasans", "mozillafira", "ibmplex", "sourceserif", "sourcesans", "adobesource", 
    "crimson", "garamond", "cormorant", "baskerville", "caslon", "lora", "merriweather", "playfair", "ptserif",
    "ptsans", "libertinus", "libertine", "stix", "gentium", "charis", "alegreya", "vollkorn", "bitter",
    "cardo", "domine", "oldstandard", "neuton", "spectral", "frankruhl", "ubuntu", "cantarell", "oxygen",
    "signika", "titillium", "cabin", "quicksand", "lexend", "manrope", "andika", "opendyslexic", "atkinson",
    "arvo", "abel", "amiri", "gfs", "tinos", "arimo", "heuristica", "latinmodern", "lmroman", "lmsans",
    "bookman", "palatino", "century", "schoolbook", "utopia", "pagella", "termes", "bonum", "schola",
)
DEEP_FONT_EXACT = ("google-noto-sans-fonts", "google-noto-serif-fonts", "google-noto-sans-display-fonts",
                   "google-noto-serif-display-fonts")
_DEEP_SKIP = ("cjk", "source-han", "-jp", "-kr", "-cn", "-tw", "-hk", "-doc", "-devel", "lohit", "sil-", "kacst", "arabic", "hebrew", "thai", "khmer", "tamil",
              "bengali", "devanagari", "gujarati", "gurmukhi", "kannada", "malayalam", "telugu", "sinhala", "ethiopic",
              "emoji", "symbol", "awesome", "mono", "code", "math", "icon", "color")


def deep_font_packages(parent):
    """Paquets Fedora de polices de texte qui ne sont pas encore installés (liste de noms), ou None si dnf échoue."""
    code, out = _run_busy(["dnf", "repoquery", "--available", "--queryformat", "%{name}\n", "*-fonts", "*-fonts-*"],
                          parent, "Recherche des polices disponibles dans les dépôts Fedora…\n(quelques secondes)", 300)
    if code != 0 or not out.strip():
        return None
    try:
        have = set(subprocess.run(["rpm", "-qa", "--queryformat", "%{NAME}\n"], capture_output=True, text=True,
                                  timeout=60).stdout.split())
    except (OSError, subprocess.TimeoutExpired):
        have = set()
    found = []
    for name in sorted(set(out.split())):
        low = name.lower()
        flat = re.sub(r"[^a-z0-9]", "", low)
        if name in have or any(k in low for k in _DEEP_SKIP):
            continue
        if name in DEEP_FONT_EXACT or any(w and (w in low or w.replace("-", "") in flat) for w in DEEP_FONT_WORDS):
            found.append(name)
    return found[:150]


FONT_PROVIDER = {}    # famille de police -> paquet qui l'a apportée (rempli à l'installation)


def font_provider(family):
    """Nom du paquet qui fournit une famille de police (ou '' si inconnu)."""
    if family in FONT_PROVIDER:
        return FONT_PROVIDER[family]
    try:
        f = subprocess.run(["fc-match", "-f", "%{file}", family], capture_output=True, text=True, timeout=15).stdout.strip()
        if f and os.path.isfile(f):
            r = subprocess.run(["rpm", "-qf", "--queryformat", "%{NAME}", f], capture_output=True, text=True, timeout=15)
            if r.returncode == 0:
                return r.stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        pass
    return ""


def human_size(n):
    n = float(n or 0)
    for unit in ("o", "Ko", "Mo", "Go"):
        if n < 1024 or unit == "Go":
            return f"{n:.0f} {unit}" if unit == "o" else f"{n:.1f} {unit}".replace(".", ",")
        n /= 1024


def font_package_details(pkgs, parent):
    """[(nom, résumé, taille installée en octets)] pour les paquets demandés (taille 0 si inconnue)."""
    info = {}
    for tag in ("installsize", "install_size"):       # dnf4 / dnf5 n'utilisent pas le même nom de champ
        code, out = _run_busy(["dnf", "repoquery", "--available", "--queryformat", f"%{{name}}\t%{{summary}}\t%{{{tag}}}\n", *pkgs],
                              parent, "Lecture de la taille des paquets…", 300)
        for line in out.splitlines():
            parts = line.split("\t")
            if len(parts) == 3 and parts[0] in pkgs:
                try:
                    size = int(float(parts[2]))
                except ValueError:
                    size = 0
                if parts[0] not in info or size > info[parts[0]][1]:
                    info[parts[0]] = (parts[1].strip(), size)
        if info and any(v[1] for v in info.values()):
            break
    return [(n, info.get(n, ("", 0))[0], info.get(n, ("", 0))[1]) for n in pkgs]


def ask_font_packages(parent, rows):
    """Fenêtre de confirmation avant l'installation : liste cochable, taille de chaque paquet, total, place libre.
    Renvoie la liste des paquets gardés, ou None si annulé."""
    from PyQt6.QtWidgets import QDialog, QTableWidget, QTableWidgetItem, QDialogButtonBox, QHeaderView
    dlg = QDialog(parent)
    dlg.setWindowTitle("Polices à installer")
    dlg.resize(760, 520)
    lay = QVBoxLayout(dlg)
    intro = QLabel("Ces paquets de polices vont être installés avec dnf (mot de passe demandé). "
                   "Décochez ceux dont vous ne voulez pas. Ils resteront installés ; la liste est notée pour pouvoir "
                   "les retirer ensuite depuis la désinstallation (ligne « Polices ajoutées par l'éditeur de PDF »).")
    intro.setWordWrap(True)
    lay.addWidget(intro)
    table = QTableWidget(len(rows), 3)
    table.setHorizontalHeaderLabels(["Paquet", "Description", "Taille sur le disque"])
    table.verticalHeader().setVisible(False)
    table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
    table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    for i, (name, summary, size) in enumerate(rows):
        a = QTableWidgetItem(name)
        a.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable)
        a.setCheckState(Qt.CheckState.Checked)
        a.setData(Qt.ItemDataRole.UserRole, size)
        table.setItem(i, 0, a)
        table.setItem(i, 1, QTableWidgetItem(summary))
        z = QTableWidgetItem(human_size(size) if size else "?")
        z.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        table.setItem(i, 2, z)
    hh = table.horizontalHeader()
    hh.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
    hh.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
    hh.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
    lay.addWidget(table, 1)
    try:
        free = shutil.disk_usage("/usr").free
    except OSError:
        free = 0
    total = QLabel()
    total.setWordWrap(True)
    lay.addWidget(total)
    row = QHBoxLayout()
    b_all = QPushButton("Tout cocher")
    b_none = QPushButton("Tout décocher")
    row.addWidget(b_all)
    row.addWidget(b_none)
    row.addStretch(1)
    lay.addLayout(row)
    bb = QDialogButtonBox()
    ok = bb.addButton("Installer", QDialogButtonBox.ButtonRole.AcceptRole)
    bb.addButton("Annuler", QDialogButtonBox.ButtonRole.RejectRole)
    lay.addWidget(bb)

    def checked():
        return [table.item(i, 0) for i in range(table.rowCount()) if table.item(i, 0).checkState() == Qt.CheckState.Checked]

    def update():
        items = checked()
        size = sum(int(it.data(Qt.ItemDataRole.UserRole) or 0) for it in items)
        unknown = any(not int(it.data(Qt.ItemDataRole.UserRole) or 0) for it in items)
        txt = f"{len(items)} paquet(s) sur {table.rowCount()} — total sur le disque : {human_size(size)}"
        txt += " (au moins, certaines tailles sont inconnues)" if unknown else ""
        if free:
            txt += f" — place libre : {human_size(free)}"
        if free and size > free * 0.9:
            txt += "\nAttention : la place libre risque de ne pas suffire."
        total.setText(txt)
        ok.setEnabled(bool(items) and not (free and size > free))

    def set_all(state):
        table.blockSignals(True)
        for i in range(table.rowCount()):
            table.item(i, 0).setCheckState(state)
        table.blockSignals(False)
        update()

    table.itemChanged.connect(lambda _it: update())
    b_all.clicked.connect(lambda: set_all(Qt.CheckState.Checked))
    b_none.clicked.connect(lambda: set_all(Qt.CheckState.Unchecked))
    bb.accepted.connect(dlg.accept)
    bb.rejected.connect(dlg.reject)
    update()
    if dlg.exec() != QDialog.DialogCode.Accepted:
        return None
    return [it.text() for it in checked()]


def register_package_fonts(pkg):
    """Rend les polices d'un paquet tout juste installé utilisables tout de suite, sans relancer le programme."""
    try:
        files = subprocess.run(["rpm", "-ql", pkg], capture_output=True, text=True, timeout=30).stdout.split("\n")
    except (OSError, subprocess.TimeoutExpired):
        return 0
    n = 0
    for f in files:
        if f.lower().endswith((".ttf", ".otf", ".ttc")) and os.path.isfile(f):
            fid = QFontDatabase.addApplicationFont(f)
            if fid >= 0:
                n += 1
                for fam in QFontDatabase.applicationFontFamilies(fid):
                    FONT_PROVIDER.setdefault(fam, pkg)
    return n


def add_font_files(files):
    """Copie des fichiers de police dans ~/.local/share/fonts et les rend utilisables tout de suite."""
    dest = os.path.expanduser("~/.local/share/fonts")
    os.makedirs(dest, exist_ok=True)
    n = 0
    for f in files:
        target = os.path.join(dest, os.path.basename(f))
        try:
            shutil.copy2(f, target)
        except OSError:
            continue
        if QFontDatabase.addApplicationFont(target) >= 0:
            n += 1
    if shutil.which("fc-cache"):
        try:
            subprocess.run(["fc-cache", "-f", dest], capture_output=True, timeout=60)
        except (OSError, subprocess.TimeoutExpired):
            pass
    return n


def ask_fix_text(parent, modes, preview=None, detected=None, initial=False, initial_bold=False, initial_light=False, font_note=None, font_raw=None, estimated=False, guesser=None, near=None, prefill=None):
    """Boîte « Corriger le texte » avec aperçu en direct.
    modes : [(libellé, rectangle, ancien texte)] ; le 2e (« Toute la ligne ») est facultatif.
    preview(rect, texte, gras, serif, ancien) -> (avant, après) en QPixmap.
    Renvoie (texte, gras, serif, numéro du mode) ou None si annulé."""
    dlg = QDialog(parent)
    dlg.setMinimumWidth(760)
    dlg.setWindowTitle("Corriger le texte")
    lay = QVBoxLayout(dlg)
    title = QLabel()
    title.setWordWrap(True)
    lay.addWidget(title)
    edit = QLineEdit()
    edit.setMinimumWidth(700)
    lay.addWidget(edit)
    line_chk = None
    if len(modes) > 1:
        line_chk = QCheckBox("Corriger toute la ligne")
        set_tooltip(line_chk, "Affiche toute la ligne pour la modifier d'un coup. Elle sera effacée puis réécrite à la bonne largeur.")
        lay.addWidget(line_chk)
    bold = QCheckBox("Gras")
    set_tooltip(bold, "Cochez si le texte d'origine est en gras.")
    lay.addWidget(bold)
    frow = QHBoxLayout()
    frow.addWidget(QLabel("Police :"))
    serif = make_font_combo(detected, initial, initial_light, estimated, near)
    frow.addWidget(serif, 1)
    lay.addLayout(frow)
    if font_note:
        note = QLabel(font_note)
        note.setWordWrap(True)
        note.setStyleSheet("QLabel { background: #fff9c4; color: #333333; border: 1px solid #d4c430; "
                           "border-radius: 4px; padding: 5px; }")
        lay.addWidget(note)
    deep_btn = None
    if font_note and guesser is not None and can_install_fonts():
        deep_btn = QPushButton("Chercher plus loin : installer des polices pour comparer…")
        set_tooltip(deep_btn, "Installe (avec dnf, mot de passe demandé) un grand choix de polices de texte courantes "
                              "des dépôts Fedora, puis cherche laquelle ressemble le plus à votre texte. "
                              "Elles restent installées ; la liste est notée dans ~/.local/share/dolphin-scripts/polices-installees.txt.")
        lay.addWidget(deep_btn)
    font_btns = None
    if font_note and font_raw:
        font_btns = QWidget()
        hb = QHBoxLayout(font_btns)
        hb.setContentsMargins(0, 0, 0, 0)
        if can_install_fonts():
            b_inst = QPushButton("Installer cette police…")
            set_tooltip(b_inst, "Cherche la police dans les dépôts de Fedora et propose de l'installer (mot de passe demandé).")
            hb.addWidget(b_inst)
        else:
            b_inst = None
        b_where = QPushButton("Où la trouver ?")
        set_tooltip(b_where, "Ouvre une recherche sur internet pour cette police.")
        hb.addWidget(b_where)
        b_file = QPushButton("Ajouter un fichier de police…")
        set_tooltip(b_file, "Si vous avez téléchargé la police (.ttf, .otf), ajoutez-la ici : elle sera copiée dans vos polices.")
        hb.addWidget(b_file)
        hb.addStretch(1)
        lay.addWidget(font_btns)
    if initial_bold:
        bold.setChecked(True)
    wrow = QHBoxLayout()
    wrow.addWidget(QLabel("Épaisseur :"))
    wrow.addWidget(QLabel("plus fin"))
    wslider = QSlider(Qt.Orientation.Horizontal)
    wslider.setRange(-5, 5)
    wslider.setValue(0)
    wslider.setTickPosition(QSlider.TickPosition.TicksBelow)
    wslider.setTickInterval(1)
    set_tooltip(wslider, "Affine le rendu : vers la gauche le texte est plus clair et plus fin, "
                         "vers la droite il est plus foncé et plus épais. 0 = réglage automatique.")
    wrow.addWidget(wslider, 1)
    wrow.addWidget(QLabel("plus épais"))
    wreset = QPushButton("0")
    wreset.setFixedWidth(34)
    set_tooltip(wreset, "Revenir au réglage automatique.")
    wreset.clicked.connect(lambda: wslider.setValue(0))
    wrow.addWidget(wreset)
    lay.addLayout(wrow)
    prev_before = QLabel()
    prev_after = QLabel()
    if preview is not None:
        for cap, lab in (("Avant :", prev_before), ("Aperçu :", prev_after)):
            lay.addWidget(QLabel(cap))
            lab.setFrameShape(QFrame.Shape.StyledPanel)
            lab.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            lab.setFixedHeight(104)
            lay.addWidget(lab)
    warn = QLabel()
    warn.setWordWrap(True)
    warn.setStyleSheet("QLabel { background: #ffe0b2; color: #5d2e00; border: 1px solid #e08a1e; border-radius: 4px; padding: 5px; }")
    warn.hide()
    lay.addWidget(warn)
    box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
    box.accepted.connect(dlg.accept)
    box.rejected.connect(dlg.reject)
    lay.addWidget(box)

    def mode():
        return 1 if (line_chk is not None and line_chk.isChecked()) else 0

    def show(lab, pix):
        if pix is None or pix.isNull():
            lab.clear()
            return
        # Toujours en entier : réduit (ou agrandit un peu) pour tenir dans le cadre.
        w, h = 720, 94
        f = min(w / pix.width(), h / pix.height(), 2.0)
        pix = pix.scaled(max(1, int(pix.width() * f)), max(1, int(pix.height() * f)),
                         Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        lab.setPixmap(pix)

    timer = QTimer(dlg)
    timer.setSingleShot(True)
    timer.setInterval(140)

    def refresh(*_):
        if preview is not None:
            timer.start()           # on attend une courte pause dans la frappe : saisie toujours fluide

    def do_refresh():
        if preview is None:
            return
        _l, rect, old = modes[mode()]
        try:
            before, after = preview(rect, edit.text(), bold.isChecked(), serif.currentData(), old)
        except Exception:
            before = after = None
        show(prev_before, before)
        show(prev_after, after)
        k = getattr(parent, "_fix_last_shrink", 1.0)
        over = getattr(parent, "_fix_last_overflow", False)
        if k < 0.98 or over:
            warn.setText(f"⚠ Texte trop long pour la place disponible sur la ligne : il est écrit à {round(k * 100)} % de la taille "
                         "normale du document" + (" et dépasse encore de la zone de texte" if over else "") +
                         ". Raccourcissez-le pour garder la taille d'origine.")
            warn.show()
        else:
            warn.hide()

    timer.timeout.connect(do_refresh)

    def font_now_available():
        """Après une installation : la police d'origine est-elle maintenant reconnue ? Si oui on l'utilise."""
        fam, _s = resolve_pdf_font(font_raw)
        if not fam:
            return False
        serif.blockSignals(True)
        serif.insertItem(0, f"Police d'origine : {fam}", fam)
        serif.setCurrentIndex(0)
        serif.blockSignals(False)
        if font_btns is not None:
            font_btns.hide()
        note.hide()
        refresh()
        return True

    def do_install():
        names = fedora_font_packages(font_raw, dlg)
        if not names:
            QMessageBox.information(dlg, "Police introuvable",
                "Aucun paquet Fedora ne fournit cette police.\nCliquez sur « Où la trouver ? » pour la chercher sur internet, "
                "puis sur « Ajouter un fichier de police… ».")
            return
        pkg = names[0]
        if len(names) > 1:
            pkg, ok = QInputDialog.getItem(dlg, "Installer la police", "Plusieurs paquets conviennent, choisissez :", names, 0, False)
            if not ok:
                return
        if QMessageBox.question(dlg, "Installer la police",
                f"Installer le paquet « {pkg} » avec dnf ?\nUn mot de passe vous sera demandé.") != QMessageBox.StandardButton.Yes:
            return
        code, _o = _run_busy(["pkexec", "dnf", "install", "-y", pkg], dlg, f"Installation de {pkg}…\nPatientez, cela peut durer une minute.", 900)
        if code != 0:
            QMessageBox.warning(dlg, "Installation", "L'installation n'a pas abouti (annulée ou erreur). Rien n'a été modifié.")
            return
        register_package_fonts(pkg)
        if not font_now_available():
            QMessageBox.information(dlg, "Installation",
                f"Le paquet « {pkg} » est installé, mais la police d'origine n'est pas reconnue pour autant. "
                "Choisissez-la à la main dans la liste, ou relancez le programme.")

    def do_deep():
        pkgs = deep_font_packages(dlg)
        if pkgs is None:
            QMessageBox.warning(dlg, "Polices", "La recherche dans les dépôts a échoué (pas de connexion ?). Rien n'a été modifié.")
            return
        if not pkgs:
            QMessageBox.information(dlg, "Polices", "Toutes les polices de texte courantes des dépôts sont déjà installées.")
            return
        pkgs = ask_font_packages(dlg, font_package_details(pkgs, dlg))
        if not pkgs:
            return
        code, _o = _run_busy(["pkexec", "dnf", "install", "-y", *pkgs], dlg,
                             f"Installation de {len(pkgs)} paquets de polices…\nPatientez, cela peut durer quelques minutes.", 3600)
        if code != 0:
            QMessageBox.warning(dlg, "Installation", "L'installation n'a pas abouti (annulée ou erreur). Rien n'a été modifié.")
            return
        try:
            have_now = set(subprocess.run(["rpm", "-qa", "--queryformat", "%{NAME}\n"], capture_output=True, text=True,
                                          timeout=60).stdout.split())
        except (OSError, subprocess.TimeoutExpired):
            have_now = set(pkgs)
        pkgs = [x for x in pkgs if x in have_now]        # seulement ce qui est vraiment installé
        for pkg in pkgs:
            register_package_fonts(pkg)
        try:
            d = os.path.expanduser("~/.local/share/dolphin-scripts")
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, "polices-installees.txt"), "a", encoding="utf-8") as fh:
                fh.write("\n".join(pkgs) + "\n")
        except OSError:
            pass
        busy = Busy(parent)
        busy.title = "Recherche de la police"
        busy.show("Recherche de la police la plus ressemblante...\nMerci de patienter.")
        try:
            g = guesser(modes[mode()][1], modes[mode()][2])
        finally:
            busy.hide()
        if not g:
            QMessageBox.information(dlg, "Polices", "Les polices sont installées, mais aucune ne ressemble nettement à votre texte. "
                                    "Choisissez-en une à la main dans la liste.")
            return
        fam, g_bold, g_italic, others = g
        serif.blockSignals(True)
        for i in range(serif.count() - 1, -1, -1):             # retire l'ancienne estimation et ses « proches »
            t = serif.itemText(i)
            if t.startswith("Police estimée") or t.startswith("≈ Proche"):
                serif.removeItem(i)
        if others:
            serif.insertSeparator(0)
            for k, fam3 in enumerate(others):
                serif.insertItem(k, _tr_local("≈ Proche : {}").replace("{}", fam3), fam3)
        serif.insertItem(0, f"Police estimée (d'après l'image) : {fam}", fam)
        serif.setCurrentIndex(0)
        serif.blockSignals(False)
        bold.setChecked(bool(g_bold))
        parent._fix_italic = bool(g_italic)
        what = f"« {fam} »" + (" en gras" if g_bold else "") + (" italique" if g_italic else "")
        near = f" {_tr_local('Autres proches :')} {', '.join(others)}." if others else ""
        prov = font_provider(fam)
        from_pkg = f" Elle vient du paquet « {prov} »." if prov else ""
        note.setText(f"{len(pkgs)} paquets installés : {what} est maintenant la plus ressemblante.{from_pkg}{near}")
        for fam2 in QFontDatabase.families():
            if serif.findData(fam2) < 0 and fam2 and not fam2.startswith("."):
                serif.addItem(fam2, fam2)
        refresh()

    def do_where():
        q = font_spaced_name(font_raw).replace(" ", "+")
        box = QMessageBox(dlg)
        box.setWindowTitle("Où trouver cette police")
        box.setText(f"Police recherchée : {font_spaced_name(font_raw)}\n\n"
                    "Téléchargez le fichier (.ttf ou .otf), puis cliquez sur « Ajouter un fichier de police… ».")
        b1 = box.addButton("Google Fonts", QMessageBox.ButtonRole.ActionRole)
        b2 = box.addButton("Recherche sur le web", QMessageBox.ButtonRole.ActionRole)
        box.addButton(QMessageBox.StandardButton.Close)
        box.exec()
        from PyQt6.QtCore import QUrl
        from PyQt6.QtGui import QDesktopServices
        if box.clickedButton() is b1:
            QDesktopServices.openUrl(QUrl(f"https://fonts.google.com/?query={q}"))
        elif box.clickedButton() is b2:
            QDesktopServices.openUrl(QUrl(f"https://duckduckgo.com/?q={q}+font+download"))

    def do_file():
        files, _f = QFileDialog.getOpenFileNames(dlg, "Ajouter une police", os.path.expanduser("~/Téléchargements"),
                                                 "Polices (*.ttf *.otf *.ttc)")
        if files and add_font_files(files):
            if not font_now_available():
                QMessageBox.information(dlg, "Police ajoutée",
                    "La police est ajoutée : choisissez-la dans la liste « Police » (elle y figure maintenant).")
                # on rafraîchit la liste pour qu'elle apparaisse
                for fam in QFontDatabase.families():
                    if serif.findData(fam) < 0 and fam and not fam.startswith("."):
                        serif.addItem(fam, fam)

    if deep_btn is not None:
        deep_btn.clicked.connect(do_deep)
    if font_btns is not None:
        if b_inst is not None:
            b_inst.clicked.connect(do_install)
        b_where.clicked.connect(do_where)
        b_file.clicked.connect(do_file)

    def set_mode(*_):
        _l, rect, old = modes[mode()]
        shown = prefill if (prefill and mode() == 0) else old
        title.setText(f"Remplacer « {shown} » par :" if shown else "Texte à écrire dans cette zone :")
        edit.blockSignals(True)
        edit.setText(shown)
        edit.blockSignals(False)
        edit.selectAll()
        edit.setFocus()
        refresh()

    edit.textChanged.connect(refresh)
    bold.toggled.connect(refresh)
    serif.currentIndexChanged.connect(refresh)

    def set_weight(v):
        parent._fix_weight = v
        refresh()
    wslider.valueChanged.connect(set_weight)
    if line_chk is not None:
        line_chk.toggled.connect(set_mode)
    set_mode()
    do_refresh()
    if dlg.exec() != QDialog.DialogCode.Accepted:
        return None
    return edit.text(), bold.isChecked(), serif.currentData(), mode()
