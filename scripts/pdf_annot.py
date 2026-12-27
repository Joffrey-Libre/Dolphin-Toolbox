"""Filtres d'image (ImageMagick), annotations (dessin) et signatures enregistrées.

Module de l'éditeur de PDF (Boîte à outils Dolphin), extrait de pdf_page_picker.py : le code est identique."""
import sys
import os
import re
import subprocess
import shutil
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
    from PyQt6.QtWidgets import QWidget
    from PyQt6.QtCore import Qt, QPointF, QRectF
    from PyQt6.QtGui import QPixmap, QPainter, QColor, QImage, QPen, QTransform
    from PyQt6.QtGui import QFont, QFontMetricsF, QPolygonF, QPainterPath, QPainterPathStroker
except ImportError:
    print("ERREUR: python3-pyqt6 n'est pas installé.", file=sys.stderr)
    print(__import__("projet").CONSEIL_PYQT, file=sys.stderr)
    sys.exit(2)


from pdf_papier import filtre_papier_uni
from pdf_ui import (
    ICON_SVGS, ICON_THEME_NAMES, THEME_FILE, bg_call,
)


# ─────────────────────────────────────────────────────────────────────
# Visionneuse de page : zoom/déplacement, navigation, filtres, redresser,
# rogner le blanc, gommer, miroir, annuler/rétablir, retour à l'original.
# ─────────────────────────────────────────────────────────────────────
VIEWER_ICONS = {
    "prev": '<path d="M15 5l-7 7 7 7"/>',
    "next": '<path d="M9 5l7 7-7 7"/>',
    "zoom_in": '<circle cx="11" cy="11" r="6.5"/><path d="M16 16l5 5M11 8v6M8 11h6"/>',
    "zoom_out": '<circle cx="11" cy="11" r="6.5"/><path d="M16 16l5 5M8 11h6"/>',
    "fit": '<path d="M4 9V5h4M20 9V5h-4M4 15v4h4M20 15v4h-4"/>',
    "rot": '<path d="M20 12a8 8 0 1 1-3-6.2"/><path d="M20 4v5h-5"/>',
    "filters": '<path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="17" r="2"/>',
    "straighten": '<path d="M3 15l18-5"/><path d="M3 20h18" stroke-dasharray="3 2"/><path d="M12 12.5a4 4 0 0 1 4 1.2"/>',
    "flip": '<path d="M12 3v18"/><path d="M8 7L3 12l5 5zM16 7l5 5-5 5z"/>',
    "trim": '<path d="M6 3v13a2 2 0 0 0 2 2h13"/><path d="M3 6h13a2 2 0 0 1 2 2v13"/>',
    "crop": '<rect x="5" y="5" width="14" height="14" rx="1" stroke-dasharray="3 2.5"/><path d="M9 3v3M15 3v3M9 18v3M15 18v3"/>',
    "erase": '<path d="M7 20h12M5 14l8-9a2 2 0 0 1 3 0l3 3a2 2 0 0 1 0 3l-7 7H8z"/><path d="M9 11l6 6"/>',
    "undo": '<path d="M9 7L4 12l5 5"/><path d="M4 12h10a6 6 0 0 1 0 12"/>',
    "redo": '<path d="M15 7l5 5-5 5"/><path d="M20 12H10a6 6 0 0 0 0 12"/>',
    "revert": '<path d="M4 12a8 8 0 1 0 3-6.2"/><path d="M4 4v5h5"/>',
    "print": '<path d="M7 9V3h10v6M7 17H4v-7h16v7h-3"/><rect x="7" y="14" width="10" height="7"/>',
    "copytext": '<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/>',
}
VIEWER_ICONS_EXTRA = {
    "save": '<path d="M5 4h11l3 3v13H5z"/><path d="M8 4v5h7V4M8 20v-6h8v6"/>',
    "saveimg": '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="10" r="2"/><path d="M21 16l-5-5-9 9"/>',
}
ICON_SVGS.update(VIEWER_ICONS_EXTRA)
ICON_SVGS.update(VIEWER_ICONS)
ICON_THEME_NAMES.update({
    "prev": "go-previous", "next": "go-next", "zoom_in": "zoom-in", "zoom_out": "zoom-out",
    "fit": "zoom-fit-best", "rot": "object-rotate-right", "flip": "object-flip-horizontal",
    "trim": "transform-crop", "crop": "transform-crop", "erase": "draw-eraser",
    "undo": "edit-undo", "redo": "edit-redo", "revert": "document-revert", "print": "document-print",
    "saveimg": "image-x-generic", "copytext": "edit-copy",
})

DEFAULT_PARAMS = {"filter": "none", "brightness": 0, "contrast": 0, "angle": 0.0, "ghost": 0, "denoise": 0, "paper": None}
FILTER_CHOICES = (
    ("none", "Original (couleurs)"),
    ("auto", "Auto (netteté)"),
    ("autocolor", "Auto (couleurs conservées)"),
    ("gray", "Niveaux de gris"),
    ("bw", "Noir et blanc"),
    ("doc", "Document (fond blanchi)"),
)


_NOISE_CACHE = {}


def estimate_noise(pix):
    """Estime le grain/bruit d'une image : médiane des écarts entre pixels
    voisins sur quelques lignes (≈1 pour un scan propre, 3 et plus pour une
    photo bruitée). Calculé sur l'image pleine résolution."""
    key = pix.cacheKey()
    if key in _NOISE_CACHE:
        return _NOISE_CACHE[key]
    noise = 1.0
    try:
        img = pix.toImage().convertToFormat(QImage.Format.Format_Grayscale8)
        w, h = img.width(), img.height()
        diffs = []
        for y in range(max(0, h // 50), h, max(1, h // 40)):
            row = bytes(img.constScanLine(y).asarray(w))
            diffs.extend(abs(row[i] - row[i + 1]) for i in range(0, w - 1, 3))
        if diffs:
            diffs.sort()
            noise = float(diffs[len(diffs) // 2])
    except Exception:
        noise = 1.0
    if len(_NOISE_CACHE) > 8:
        _NOISE_CACHE.clear()
    _NOISE_CACHE[key] = noise
    return noise


def _line_len(width, height):
    """Longueur minimale (en pixels) d'un trait droit pour être pris pour une ligne de tableau ou de cadre."""
    return max(30, round(max(width, height) / 30.0))


def _line_boost_args(width, height):
    """Fait mieux ressortir les traits droits fins (lignes de tableau, cadres, soulignés) d'une image grise dont le papier
    est déjà blanc : un trait pâle mais continu sur au moins ~3 % de la page est assombri ; les lettres, trop courtes,
    ne changent pas."""
    n = _line_len(width, height)
    return ["(", "+clone", "-negate", "-morphology", "Open", f"Rectangle:{n}x1", ")",
            "(", "-clone", "0", "-negate", "-morphology", "Open", f"Rectangle:1x{n}", ")",
            "(", "-clone", "1", "-clone", "2", "-compose", "Lighten", "-composite", "-evaluate", "Multiply", "2.5", "-negate", ")",
            "-delete", "1,2", "-compose", "Darken", "-composite"]


def denoise_args(width, height, strength):
    """Atténue le grain du papier et du scan (marbrures, bruit, blocs JPEG) sans toucher aux lettres : la page est lissée là
    où elle est plate ; là où un bord net apparaît (texte, trait), l'original est gardé. `strength` : 1 à 100."""
    s = max(1, min(100, int(strength)))
    k = max(width, height) / 3000.0                      # le grain d'un scan est le même quelle que soit la définition
    sigma = (0.8 + 0.022 * s) * k
    lo, hi = 2.0 + 0.03 * s, 9.0 + 0.06 * s
    return ["(", "+clone", "-blur", f"0x{sigma:.2f}", ")",                                            # [1] lissée
            "(", "-clone", "0", "-clone", "1", "-compose", "Difference", "-composite", "-colorspace", "Gray",
            "-level", f"{lo:.1f}%,{hi:.1f}%", "-morphology", "Dilate", "Disk:1.5", "-blur", "0x1", ")",   # [2] bords à garder
            "(", "-clone", "1", "-clone", "0", "-clone", "2", "-compose", "Over", "-composite", ")",      # [3] lissée sauf aux bords
            "-delete", "0-2"]


def ghost_args(width, height, strength, paper_sat=0.0):
    """Atténue la transparence du papier (le verso qui se voit à travers), d'autant plus fort que `strength` (1 à 100)
    est grand : ce qui est à peine plus foncé que le papier de son voisinage reprend la couleur du papier. Les traits
    droits longs (tableaux, cadres) et les aplats de couleur sont protégés, le texte et les écritures plus foncées ne changent
    pas. `paper_sat` : saturation (0 à 1) du papier de la page (voir paper_saturation) ; un fond est « coloré » s'il est
    nettement plus saturé que ce papier."""
    s = max(1, min(100, int(strength)))
    limit = 96 - 0.30 * s                       # 100 % = papier ; au-dessus de cette clarté, on efface
    n = _line_len(width, height)
    # Les tailles de filtre suivent la taille de l'image (référence : une page A4 à 300 ppp, 3508 px) : sur l'image réduite
    # de l'aperçu, des tailles fixes en pixels n'épargneraient plus les lettres fines et étaleraient trop le fond estimé,
    # et l'aperçu serait plus abîmé que la page enregistrée.
    k = max(width, height) / 3508.0
    disk = max(1, round(3 * k))
    sq = max(1, round(3 * k))
    sigma = max(0.4, 1.0 * k)
    # Le papier est estimé APRÈS avoir effacé les lettres (dilatation à pleine taille : un trait fin disparaît, une plage
    # large comme le verso reste) : sinon, sous un paragraphe dense, la réduction mélange l'encre au papier, le fond
    # estimé est trop sombre et les zones effacées reprennent ce gris : un « nuage » rectangulaire autour du texte.
    ink = max(2, round(4 * k))
    # Le « liseré clair » que le scanner (ou la compression JPEG) laisse autour des lettres sombres est le point le plus clair
    # du voisinage : la dilatation le prenait pour le papier. Sur un papier coloré (vert...), le fond estimé devenait presque
    # blanc autour de chaque ligne de texte : un halo clair en dégradé. Une ouverture (avant la dilatation, puis à
    # l'échelle réduite) retire ces liserés étroits sans toucher aux larges plages de papier.
    ring = max(1, round(3 * k))                  # avant la dilatation, à pleine taille
    ring_red = max(1, round(8 * k))              # après, à l'échelle réduite
    return ["(", "+clone", "-morphology", "Open", f"Disk:{ring}", "-morphology", "Dilate", f"Disk:{ink}", "-filter", "Triangle", "-resize", "12.5%", "-morphology", "Dilate", f"Disk:{disk}", "-morphology", "Open", f"Disk:{ring_red}", "-blur", f"0x{sigma:.2f}",
            "-resize", f"{width}x{height}!", ")",                                                        # [1] papier (sans halo autour des lettres)
            "(", "-clone", "0", "-clone", "1", "-compose", "Divide_Src", "-composite", "-colorspace", "Gray", ")",   # [2] clarté relative
            "(", "-clone", "2", "-level", f"{limit - 6:.0f}%,{limit:.0f}%", ")",                         # [3] à effacer (blanc)
            "(", "-clone", "2", "-negate", "-morphology", "Open", f"Rectangle:{n}x1", ")",             # [4] traits horizontaux
            "(", "-clone", "2", "-negate", "-morphology", "Open", f"Rectangle:1x{n}", ")",             # [5] traits verticaux
            "(", "-clone", "4", "-clone", "5", "-compose", "Lighten", "-composite", "-level", "5%,12%", ")",              # [6] traits longs
            "(", "-clone", "2", "-negate", "-level", "5%,12%", "-morphology", "Open", f"Square:{sq}", ")",                # [7] plages épaisses (lettres)
            "(", "-clone", "6", "-clone", "7", "-compose", "Minus_Src", "-composite", "-negate", ")",                  # [8] 0 sur un trait fin
            "(", "-clone", "3", "-clone", "8", "-compose", "Multiply", "-composite", ")",                              # [9] masque avant couleur
            # Les aplats de couleur (fond bleu d'un encadré, surlignage pâle) ne sont jamais pris pour un verso : le verso
            # qui transparaît est un gris neutre, un fond coloré est nettement plus saturé que le papier de la page.
            # (Comparer au papier voisin ne marche pas : dans un aplat, le « papier voisin » est l'aplat lui-même.) 0 = à protéger.
            "(", "-clone", "0", "-colorspace", "HSB", "-channel", "G", "-separate", "+channel",
            "-evaluate", "Subtract", f"{max(0.0, paper_sat) * 100:.1f}%", "-blur", f"0x{3 * sigma:.2f}",
            "-level", "3%,8%", "-negate", ")",                                                               # [10] 0 sur une couleur franche
            "(", "-clone", "9", "-clone", "10", "-compose", "Multiply", "-composite", ")",                             # [11] masque final
            "-delete", "2-10", "-compose", "Over", "-composite"]


def _paper_probe(width, height, floor):
    """Taille de l'image minuscule où l'on cherche la couleur du papier : 1 % de la page, mais jamais moins de `floor` points
    sur le grand côté. Sur une petite image, 1 % ne laissait qu'un ou deux points, où le dessin se mélangeait au
    papier : toutes les couleurs étaient faussées."""
    k = max(0.01, min(1.0, floor / max(width, height)))
    return f"{max(1, round(width * k))}x{max(1, round(height * k))}!"


def _filter_args(name, width, height, noise=1.0, ref_side=None, crisp=False):
    """Arguments ImageMagick d'un filtre. Les tailles de fenêtre dépendent de
    la taille de l'image : l'aperçu réduit et le rendu final donnent ainsi le
    même résultat visuel."""
    side = max(width, height)
    if name == "gray":
        return ["-colorspace", "Gray"]
    if name == "auto":
        # 1) lissage du grain, d'autant plus fort que l'image est bruitée ;
        # 2) fond de la page estimé sans les lettres (réduction + dilatation),
        #    puis division : ombre et teinte du papier disparaissent ;
        #    (réduction « Triangle » : le filtre par défaut rend le papier plus blanc que blanc près des lettres, d'où un halo gris) ;
        # 3) étirement du contraste d'après l'histogramme, léger renforcement
        #    des demi-teintes (écriture au stylo), nettoyage du gris de fond.
        k = side / float(ref_side or side)
        blur = min(1.6, 0.5 + 0.23 * max(0.0, noise)) * k
        white = max(66, min(88, 88 - 8 * (noise - 1.0)))
        gamma = 0.85 if noise <= 2.0 else 0.8        # scan propre : le texte garde son poids ; photo bruitée : plus de mordant
        if crisp:                                    # en couleur : on garde le trait fin de l'original (peu de flou, pas de renforcement)
            blur = min(0.8, 0.3 + 0.12 * max(0.0, noise - 1.0)) * k
            gamma = 1.0 if noise <= 4.0 else 0.9
        return ["-colorspace", "Gray", "-blur", f"0x{blur:.2f}",
                "(", "+clone", "-filter", "Triangle", "-resize", "12.5%", "-morphology", "Dilate", "Disk:2",
                "-blur", "0x1", "-resize", f"{width}x{height}!", ")",
                "-compose", "Divide_Src", "-composite",
                *_line_boost_args(width, height),
                "-contrast-stretch", "0.7%x0%", "-gamma", f"{gamma:.2f}",
                "-level", f"0%,{white:.0f}%"]
    if name == "autocolor":
        # Netteté qui garde les couleurs, dans une seule commande :
        #  1) le texte vient du nettoyage « auto » en gris (texte noir bien net, fond blanc) ;
        #  2) la TEINTE DES FONDS (bandeaux, cases colorées) : l'image sans les lettres, lissée, rapportée à la
        #     couleur du papier (le papier jauni ou ombré redevient blanc, un bandeau bleu reste bleu, uniforme) ;
        #     le texte gris est multiplié par cette teinte : lettres noires sur fond coloré propre ;
        #  3) un masque de COULEUR FRANCHE (logo, tampon, texte coloré) : là, on prend la couleur d'origine.
        gray = _filter_args("auto", width, height, noise, ref_side, crisp=True)
        k = side / float(ref_side or side)
        blur = min(1.6, 0.5 + 0.23 * max(0.0, noise)) * k
        white = max(72, min(92, 92 - 8 * (noise - 1.0)))
        gamma = 0.9 if noise <= 2.0 else 0.85
        # Rayon de la dilatation plus large qu'en gris : les aplats de couleur (logos, tampons de quelques
        # centimètres) ne sont pas pris pour le fond du papier ; il suit la taille de l'image.
        rad = max(3, round(max(width, height) / 8.0 / 20.0))
        blur = min(0.8, 0.3 + 0.12 * max(0.0, noise - 1.0)) * k
        def norm(radius):          # version en couleur, fond divisé canal par canal (dilatation de ce rayon)
            return ["-blur", f"0x{blur:.2f}",
                    "(", "+clone", "-filter", "Triangle", "-resize", "12.5%", "-morphology", "Dilate", f"Disk:{radius}",
                    "-blur", "0x1", "-resize", f"{width}x{height}!", ")",
                    "-compose", "Divide_Src", "-composite",
                    "-gamma", f"{gamma:.2f}", "-level", f"4%,{white:.0f}%"]
        chroma = ["-colorspace", "HCL", "-channel", "G", "-separate", "+channel"]
        # Teinte des fonds : lettres effacées (dilatation courte), lissage, puis division par la couleur du papier
        # de la page entière (le plus clair de chaque canal, sur une image minuscule) : les grands aplats
        # colorés (plusieurs centimètres de large) ne sont donc jamais pris pour le papier.
        small = f"{max(1, round(width * 0.25))}x{max(1, round(height * 0.25))}!"
        # Fermeture assez large pour effacer aussi les gros traits (cases à cocher, gras, signatures) : sinon leur ombre floue
        # restait dans la teinte des fonds et laissait un halo gris autour d'eux.
        tint = ["-resize", "25%", "-morphology", "Close", "Disk:6", "-statistic", "Median", "3x3", "-blur", "0x0.7",
                "(", "+clone", "-filter", "Box", "-resize", _paper_probe(width, height, 8), "-morphology", "Dilate", "Disk:40", "-filter", "Triangle", "-resize", small, ")",
                "-compose", "Divide_Src", "-composite", "-level", "0%,97%", "-negate", "-evaluate", "Multiply", "1.5", "-negate", "-resize", f"{width}x{height}!"]
        # Masque = couleurs franches (logo, aplat : version à grand rayon, seuil élevé) OU traits colorés même
        # pâles (tampon : version à petit rayon, où un bandeau pâle, plus large qu'un trait, n'en fait pas partie).
        return ["(", "+clone", *gray, "-colorspace", "sRGB", ")",                       # [1] texte (gris)
                "(", "-clone", "0", *tint, ")",                                         # [2] teinte des fonds
                "(", "-clone", "1", "-clone", "2", "-compose", "Multiply", "-composite", ")",       # [3] texte x fond
                "(", "-clone", "0", *norm(rad), "-gamma", "0.6", ")",                                    # [4] couleur, aplats protégés
                "(", "-clone", "0", *norm(2), *chroma, "-blur", "0x1", "-level", "3%,8%", "-morphology", "Open", "Disk:2", "-morphology", "Dilate", "Disk:2", "-blur", "0x1", ")",     # [5] traits pâles
                "(", "-clone", "4", *chroma, "-blur", "0x1", "-level", "30%,50%", ")",              # [6] aplats francs
                "(", "-clone", "5", "-clone", "6", "-compose", "Lighten", "-composite", ")",        # [7] masque
                # calque couleur : le plus foncé de la couleur d'origine et de sa version à clarté nette (teinte et saturation
                # d'origine, clarté de la version grise) : les aplats gardent leur couleur pleine, et là où le masque
                # déborde sur le bord des lettres, elles restent nettes
                "(", "-clone", "4", "-clone", "1", "-compose", "Luminize", "-composite", ")",       # [8] couleur, clarté nette
                "(", "-clone", "4", "-clone", "8", "-compose", "Darken", "-composite", ")",         # [9] couleur nette
                "(", "-clone", "7", ")",                                                            # [10] masque
                "-delete", "0,1,2,4,5,6,7,8", "-compose", "Over", "-composite"]
    if name == "gentle":
        # Scan déjà propre (en couleur) : on ne fait que ramener le blanc du papier à 100 % (division canal par canal par la
        # couleur du papier de la page, estimée sur une image minuscule) et renforcer un peu le trait. Les titres grisés,
        # les logos, les filigranes et les demi-teintes restent tels que scannés.
        return ["(", "+clone", "-filter", "Box", "-resize", _paper_probe(width, height, 24), "-morphology", "Dilate", "Disk:40", "-filter", "Triangle", "-resize", f"{width}x{height}!", ")",
                "-compose", "Divide_Src", "-composite", "-level", "0%,97%", "-unsharp", "0x0.8+0.5+0.02"]   # (traits : cf. _line_boost_args)
    if name == "uni":                                # netteté en couleur, papier déjà rendu uniforme (voir pdf_papier.py)
        return filtre_papier_uni(width, height)
    if name == "bw":
        lat = max(9, round(side / 50))
        return ["-colorspace", "Gray", "-lat", f"{lat}x{lat}-4%"]
    if name == "doc":
        sigma = max(4, round(side / 100))
        return ["-colorspace", "Gray", "(", "+clone", "-blur", f"0x{sigma}", ")",
                "-compose", "Divide_Src", "-composite", "-level", "50%,95%"]
    return []


def params_are_default(params):
    """Vrai si aucun réglage n'est actif (ni filtre, ni luminosité/contraste, ni redressement)."""
    return (params["filter"] == "none" and params["brightness"] == 0
            and params["contrast"] == 0 and abs(params["angle"]) < 0.01 and not params.get("ghost", 0)
            and not params.get("denoise", 0) and not params.get("paper"))


def coloured_paper(img):
    """Vrai quand le papier de la page est franchement coloré (feuille verte, jaune…) : dans ce cas un redressement ne
    doit pas laisser de coins blancs. `img` : QImage ou QPixmap."""
    try:
        qi = img.toImage() if hasattr(img, "toImage") else img
        sx, sy = max(1, qi.width() // 40), max(1, qi.height() // 40)
        px = []
        for y in range(0, qi.height(), sy):
            for x in range(0, qi.width(), sx):
                c = QColor(qi.pixel(x, y))
                px.append((c.red() + c.green() + c.blue(), c.red(), c.green(), c.blue()))
        px.sort()
        top = px[int(len(px) * 0.6):]
        r, g, b = (sum(v[i] for v in top) / len(top) for i in (1, 2, 3))
        return max(r, g, b) >= 120 and (max(r, g, b) - min(r, g, b)) / max(r, g, b) >= 0.10
    except Exception:                                  # noqa: BLE001
        return False


def paper_saturation(img):
    """Saturation (0 à 1) du papier de la page : médiane de la saturation des points les plus clairs (le papier, pas les
    encadrés colorés). Papier blanc ≈ 0,02 à 0,05 ; papier crème ou jauni ≈ 0,10 à 0,20. `img` : QImage ou QPixmap."""
    try:
        qi = img.toImage() if hasattr(img, "toImage") else img
        sx, sy = max(1, qi.width() // 40), max(1, qi.height() // 40)
        px = []
        for y in range(0, qi.height(), sy):
            for x in range(0, qi.width(), sx):
                c = QColor(qi.pixel(x, y))
                hi = max(c.red(), c.green(), c.blue())
                px.append((c.red() + c.green() + c.blue(), (hi - min(c.red(), c.green(), c.blue())) / hi if hi else 0.0))
        px.sort()
        top = sorted(v[1] for v in px[int(len(px) * 0.6):])
        return top[len(top) // 2]
    except Exception:                                  # noqa: BLE001
        return 0.0


def paper_color(img, q=0.5):
    """Couleur (r, g, b, de 0 à 255) du papier de la page : pour chaque canal, valeur située à la fraction `q` des points
    les plus clairs (60 % les plus clairs de la page, donc ni le texte ni les encadrés foncés). q = 0,5 : la couleur
    médiane du papier ; q plus petit : une teinte un peu plus sombre, pour qu'un papier marbré passe presque entièrement
    en blanc. `img` : QImage ou QPixmap. Renvoie None si l'image est vide."""
    try:
        qi = img.toImage() if hasattr(img, "toImage") else img
        sx, sy = max(1, qi.width() // 60), max(1, qi.height() // 60)
        px = []
        for y in range(0, qi.height(), sy):
            for x in range(0, qi.width(), sx):
                c = QColor(qi.pixel(x, y))
                px.append((c.red() + c.green() + c.blue(), c.red(), c.green(), c.blue()))
        if not px:
            return None
        px.sort()
        top = px[int(len(px) * 0.4):]
        i = min(len(top) - 1, int(len(top) * q))
        return tuple(sorted(v[ch] for v in top)[i] for ch in (1, 2, 3))
    except Exception:                                  # noqa: BLE001
        return None


def paper_args(pix, target):
    """Arguments ImageMagick qui ramènent le papier de `pix` à `target` : « white » (fond blanc) ou un triplet (r, g, b), en général
    la couleur du papier d'une page de référence. Le papier est estimé EN CHAQUE POINT (sans les lettres, ni le liseré clair du
    scanner, comme pour la transparence) puis la page est divisée par cette estimation : les marbrures, ombres et reflets colorés
    du papier disparaissent et le fond devient vraiment uniforme (une simple correction de la teinte moyenne laissait des taches
    plus sombres ou colorées). Le texte, les logos et les encadrés colorés suivent la même division et gardent leurs proportions."""
    w, h = pix.width(), pix.height()
    if w < 50 or h < 50:
        return []
    k = max(w, h) / 3508.0
    ring, ink = max(1, round(3 * k)), max(2, round(4 * k))
    disk, ring_red, sigma = max(1, round(3 * k)), max(1, round(8 * k)), max(0.4, 1.0 * k)
    args = ["(", "+clone", "-morphology", "Open", f"Disk:{ring}", "-morphology", "Dilate", f"Disk:{ink}", "-filter", "Triangle",
            "-resize", "12.5%", "-morphology", "Dilate", f"Disk:{disk}", "-morphology", "Open", f"Disk:{ring_red}",
            "-blur", f"0x{sigma:.2f}", "-resize", f"{w}x{h}!"]
    # Un grand aplat de couleur (encadré, bandeau) serait pris pour du papier par cette estimation et deviendrait blanc : l'estimation
    # ne descend jamais sous 92 % de la couleur moyenne du papier de la page (les marbrures, à quelques % près, sont aplanies ;
    # un fond nettement plus sombre que le papier garde sa couleur).
    cur = paper_color(pix, 0.5)
    if cur:
        for ch, v in zip(("R", "G", "B"), cur):
            args += ["-channel", ch, "-evaluate", "Max", f"{0.92 * v / 255.0 * 100:.2f}%"]
        args += ["+channel"]
    args += [")", "-compose", "Divide_Src", "-composite", "-compose", "Over"]
    if target != "white":
        for ch, v in zip(("R", "G", "B"), target):
            args += ["-channel", ch, "-evaluate", "Multiply", f"{max(0.0, min(255.0, v)) / 255.0:.4f}"]
        args += ["+channel"]
    return args


def redresser(img, angle):
    """QImage tournée de `angle` degrés. Sur papier blanc, les coins ajoutés sont blancs, donc invisibles. Sur papier
    coloré, la page est ensuite recadrée au plus grand rectangle droit contenu dans la feuille tournée : pas de bandes
    blanches en biseau sur les côtés."""
    tournee = img.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied).transformed(
        QTransform().rotate(angle), Qt.TransformationMode.SmoothTransformation)
    page = QImage(tournee.size(), QImage.Format.Format_RGB32)
    page.fill(Qt.GlobalColor.white)
    peintre = QPainter(page)
    peintre.drawImage(0, 0, tournee)
    peintre.end()
    if coloured_paper(img):
        t = math.radians(abs(angle))
        w2, h2 = img.width() / 2.0, img.height() / 2.0
        den = math.cos(2 * t)
        if den > 0.5:
            a = (w2 * math.cos(t) - h2 * math.sin(t)) / den
            b = (h2 * math.cos(t) - w2 * math.sin(t)) / den
            cw, ch = int(2 * a) - 4, int(2 * b) - 4
            if cw > 50 and ch > 50:
                page = page.copy((page.width() - cw) // 2, (page.height() - ch) // 2, cw, ch)
    page.setDotsPerMeterX(img.dotsPerMeterX())
    page.setDotsPerMeterY(img.dotsPerMeterY())
    return page


def render_pipeline(pix, params, work_dir, tag, ref=None, responsive=False):
    """Applique redressement, filtre, luminosité/contraste à une image (déjà
    pivotée) : le redressement par Qt, le reste en UNE seule commande ImageMagick. Renvoie le QPixmap résultat,
    ou l'image d'origine si rien à faire ou en cas d'échec."""
    if pix is None or pix.isNull() or params_are_default(params):
        return pix
    if abs(params["angle"]) >= 0.01:
        pix = QPixmap.fromImage(redresser(pix.toImage(), params["angle"]))
        params = {**params, "angle": 0.0}
        if params_are_default(params):
            return pix
    in_path = os.path.join(work_dir, f"vw-in-{tag}.ppm")
    out_path = os.path.join(work_dir, f"vw-out-{tag}.ppm")
    pix.save(in_path, "PPM")
    cmd = ["convert", in_path]
    if params.get("denoise", 0):
        cmd += denoise_args(pix.width(), pix.height(), params["denoise"])
    if params.get("ghost", 0):
        cmd += ghost_args(pix.width(), pix.height(), params["ghost"], paper_saturation(pix))
    if params["filter"] in ("auto", "autocolor"):
        full = ref if ref is not None else pix
        cmd += _filter_args(params["filter"], pix.width(), pix.height(),
                            estimate_noise(full), max(full.width(), full.height()))
    else:
        cmd += _filter_args(params["filter"], pix.width(), pix.height())
    if params.get("paper"):
        cmd += paper_args(pix, params["paper"])
    if params["brightness"] or params["contrast"]:
        cmd += ["-brightness-contrast", f"{params['brightness']},{params['contrast']}"]
    cmd.append(out_path)
    try:
        if responsive:
            result = bg_call(subprocess.run, cmd, capture_output=True, timeout=120)
        else:
            result = subprocess.run(cmd, capture_output=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired):
        return pix
    if result.returncode == 0 and os.path.isfile(out_path):
        # QImage et non QPixmap(fichier) : Qt garde les images chargées d'un fichier en mémoire et renverrait l'ancienne
        # image si ce même fichier de travail était réécrit dans la même seconde (aperçu resté sur le réglage précédent).
        out = QImage(out_path)
        if not out.isNull():
            return QPixmap.fromImage(out)
    return pix


# ---------------------------------------------------------------------------
# Annotations de la visionneuse : surligneur, stylo, texte, flèche, formes,
# signature, tampon, masquage. Les annotations sont d'abord des objets
# (déplaçables, redimensionnables, supprimables) dessinés par-dessus la page ;
# elles sont "fondues" dans l'image quand on quitte l'onglet Annoter, qu'on
# change de retouche, de page, ou qu'on ferme la visionneuse.
# ---------------------------------------------------------------------------
# Annotations dont on règle l'opacité : toutes, sauf le masquage (« redact »), qui doit rester opaque
# pour cacher vraiment ce qu'il recouvre, et les outils qui ne dessinent rien (sélection, correction).
ALPHA_TYPES = ("line", "pen", "arrow", "rect", "ellipse", "table", "highlight", "text", "stamp", "mark", "sign", "image")
_ALPHA_ON_COLOR = ("line", "pen", "arrow", "rect", "ellipse", "table")  # l'opacité passe par la couleur ; les autres par le peintre
LINE_STEP = 0.25                                               # le curseur d'épaisseur du Trait avance par quarts d'unité
ANNOT_COLORS = [
    ("Noir", "#111111"), ("Rouge", "#d32f2f"), ("Bleu", "#1565c0"), ("Vert", "#2e7d32"),
    ("Jaune fluo", "#ffff00"), ("Rose fluo", "#ff4fa3"), ("Orange", "#ff9800"),
]
ANNOT_DEFAULT_SIZE = {"highlight": 12, "pen": 4, "line": 3, "text": 14, "arrow": 4, "rect": 4,
                      "ellipse": 4, "sign": 28, "image": 30, "stamp": 18, "redact": 4, "select": 4, "fix": 4, "mark": 20, "table": 1.5}
ANNOT_DEFAULT_COLOR = {"highlight": "#ffff00", "pen": "#d32f2f", "line": "#111111", "text": "#111111",
                       "arrow": "#d32f2f", "rect": "#d32f2f", "ellipse": "#d32f2f",
                       "stamp": "#d32f2f", "redact": "#000000", "sign": "#000000", "image": "#000000",
                       "select": "#111111", "fix": "#111111", "mark": "#111111", "table": "#111111"}
# Couleurs fluo du surligneur (multipliées avec la page : le texte dessous reste lisible)
HIGHLIGHT_COLORS = [
    ("Jaune fluo", "#ffff00"), ("Vert fluo", "#39ff14"), ("Turquoise fluo", "#00ffd0"),
    ("Bleu ciel fluo", "#00e5ff"), ("Rose fluo", "#ff2fb4"), ("Orange fluo", "#ff9d00"), ("Violet fluo", "#d63cff"),
]
HIGHLIGHT_SHAPES = [("Trait à main levée", "free"), ("Rectangle", "box")]
MARK_SHAPES = [("Croix", "cross"), ("Coche", "check"), ("Rond plein", "dot")]
# Tampons : une liste par langue (le texte posé dans le PDF est celui de la langue de l'éditeur). La clé reste la même
# dans les deux langues ; « kind » dit comment le texte est fabriqué (fixe, avec la date du jour, date à saisir, libre).
STAMPS = [
    ("received", "REÇU", "RECEIVED", "fixed"),
    ("paid", "PAYÉ", "PAID", "fixed"),
    ("paid_on", "PAYÉ le… (date à saisir)", "PAID on… (date to enter)", "ask_date"),
    ("scanned", "NUMÉRISÉ", "SCANNED", "fixed"),
    ("scanned_on", "NUMÉRISÉ le (date du jour)", "SCANNED on (today's date)", "today"),
    ("scanned_sent_on", "NUMÉRISÉ ET ENVOYÉ le (date du jour)", "SCANNED AND SENT on (today's date)", "today"),
    ("true_copy", "COPIE CONFORME", "CERTIFIED TRUE COPY", "fixed"),
    ("to_return", "À RETOURNER", "TO BE RETURNED", "fixed"),
    ("today", "Date du jour", "Today's date", "date_only"),
    ("custom", "Texte au choix...", "Custom text...", "custom"),
]
STAMP_PRESETS = [fr for _k, fr, _en, _kind in STAMPS]          # liste française (compatibilité)


def _stamp_en():
    try:
        import i18n
        return i18n.langue() == "en"
    except Exception:                                             # noqa: BLE001
        return False


def stamp_items():
    """[(clé, texte affiché)] dans la langue de l'éditeur."""
    en = _stamp_en()
    return [(k, e if en else f) for k, f, e, _kind in STAMPS]


def stamp_text(key, day=None):
    """Texte posé dans le PDF pour le tampon « key » (None : tampon libre ou date à saisir, à demander à la personne).
    Les phrases avec date prennent la date du jour (jj/mm/aaaa en français, « 26 Nov 2026 » en anglais, sans ambiguïté)."""
    import datetime as _dt
    en = _stamp_en()
    d = _dt.date.today()
    mois = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
    today = f"{d.day:02d} {mois[d.month - 1]} {d.year}" if en else d.strftime("%d/%m/%Y")
    base = {k: (e if en else f) for k, f, e, _kind in STAMPS}
    kind = next((kd for k, _f, _e, kd in STAMPS if k == key), "fixed")
    if kind == "fixed":
        return base[key]
    if kind == "date_only":
        return today
    if kind == "today":
        return ("SCANNED AND SENT on " if key == "scanned_sent_on" else "SCANNED on ") + today if en else \
               ("NUMÉRISÉ ET ENVOYÉ le " if key == "scanned_sent_on" else "NUMÉRISÉ le ") + today
    if kind == "ask_date":
        return ("PAID on " if en else "PAYÉ le ") + (day or today)
    return None
SIGNATURE_FILE = os.path.join(os.path.dirname(THEME_FILE), "signature.png")   # ancien format (une seule signature)


def annot_font(a):
    """Police Qt d'une annotation texte ou tampon (famille, taille, gras, fin, italique)."""
    font = QFont()
    if a.get("family"):
        font.setFamilies([a["family"], "Liberation Serif" if a.get("serif") else "Liberation Sans", "DejaVu Sans"])
    elif a.get("serif"):
        font.setFamilies(["Liberation Serif", "Times New Roman", "Nimbus Roman", "DejaVu Serif", "serif"])
        font.setStyleHint(QFont.StyleHint.Serif)
    elif a.get("fix"):
        font.setFamilies(["Liberation Sans", "Arial", "Helvetica", "Nimbus Sans", "DejaVu Sans", "sans-serif"])
    font.setPixelSize(max(4, round(a["size"] * a["u"])))
    font.setBold(a["type"] == "stamp" or bool(a.get("bold")))
    if a.get("light") and not font.bold():
        font.setWeight(QFont.Weight.Light)          # police d'origine « fine » (Light)
    font.setItalic(bool(a.get("italic")))
    # Pas de lissage « couleur » (LCD) ni de hinting : sinon franges orange/bleu et traits plus pâles
    # que le texte d'origine (rendu poppler en niveaux de gris).
    font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias | QFont.StyleStrategy.NoSubpixelAntialias)
    font.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    return font


_BASELINE_CACHE = {}


def annot_baseline_offset(a):
    """Distance (en pixels de l'image) entre le haut d'un texte d'annotation et sa ligne de base,
    mesurée en le dessinant vraiment (les polices n'annoncent pas toutes la même hauteur de ligne)."""
    key = (a.get("family"), bool(a.get("serif")), bool(a.get("bold")), bool(a.get("light")),
           bool(a.get("italic")), max(4, round(a["size"] * a["u"])), bool(a.get("fix")))
    if key in _BASELINE_CACHE:
        return _BASELINE_CACHE[key]
    px = key[5]
    img = QImage(px * 2 + 8, px * 3 + 8, QImage.Format.Format_RGB32)
    img.fill(QColor("white"))
    b = {k: v for k, v in a.items() if k not in ("embolden", "keep", "keep_pos")}
    b.update(text="x", pos=QPointF(2, 2), color="#000000")
    p = QPainter(img)
    paint_annots(p, [b], 1.0)
    p.end()
    off = float(px)
    for y in range(img.height() - 1, -1, -1):
        if any(QColor(img.pixel(x, y)).lightness() < 128 for x in range(img.width())):
            off = y + 1 - 2.0
            break
    _BASELINE_CACHE[key] = off
    return off


def _text_rect(a):
    """Rectangle occupé par le texte d'une annotation, en coordonnées de l'image."""
    fm = QFontMetricsF(annot_font(a))
    flags = int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
    r = fm.boundingRect(QRectF(0, 0, 100000, 100000), flags, a["text"])
    return QRectF(a["pos"].x(), a["pos"].y(), max(r.width(), 4), max(r.height(), 4))


def _text_path(r, font, text):
    """Contour du texte (une ou plusieurs lignes) écrit dans la police font, à partir du coin haut-gauche de r."""
    fm, path = QFontMetricsF(font), QPainterPath()
    path.setFillRule(Qt.FillRule.WindingFill)           # lettres qui se touchent : pas de trou à leur croisement
    for n, line in enumerate(text.split("\n")):
        path.addText(r.x(), r.y() + fm.ascent() + n * fm.lineSpacing(), font, line)
    return path


def annot_bounds(a):
    """Rectangle (coordonnées de l'image) occupé par une annotation."""
    t = a["type"]
    w = a["size"] * a["u"]
    if t == "highlight" and a.get("shape") == "box":
        return QRectF(a["pts"][0], a["pts"][-1]).normalized()
    if t in ("pen", "highlight"):
        r = QPolygonF(a["pts"]).boundingRect()
        return r.adjusted(-w / 2, -w / 2, w / 2, w / 2)
    if t in ("rect", "ellipse", "redact", "arrow", "line", "table"):
        r = QRectF(a["pts"][0], a["pts"][-1]).normalized()
        return r.adjusted(-w, -w, w, w) if t != "redact" else r
    if t == "text":
        return _text_rect(a)
    if t == "stamp":
        pad = w * 0.5
        return _text_rect(a).adjusted(-pad, -pad, pad, pad)
    if t == "mark":
        return QRectF(a["pos"].x() - w / 2, a["pos"].y() - w / 2, w, w)       # centrée sur le clic
    if t in ("sign", "image"):
        img = a["img"]
        width = w * (12 if t == "image" else 6)
        return QRectF(a["pos"].x(), a["pos"].y(), width * a.get("sx", 1.0), width * img.height() / max(1, img.width()) * a.get("sy", 1.0))
    return QRectF()


def snap_line_end(p0, p1, force45=False):
    """Extrémité d'un trait : presque horizontal ou vertical (moins de 2,5°) → redressé ; avec Maj, angles de 45°."""
    dx, dy = p1.x() - p0.x(), p1.y() - p0.y()
    length = math.hypot(dx, dy)
    if length < 1:
        return p1
    ang = math.degrees(math.atan2(dy, dx))
    steps = 45.0 if force45 else 90.0
    tol = 22.5 if force45 else 2.5
    near = round(ang / steps) * steps
    if abs(ang - near) <= tol:
        r = math.radians(near)
        return QPointF(p0.x() + length * math.cos(r), p0.y() + length * math.sin(r))
    return p1


def table_even(n):
    """Positions (fractions de la largeur ou de la hauteur) des n - 1 séparations d'un tableau à n cases, à égale distance."""
    return tuple(i / float(n) for i in range(1, max(1, int(n))))


def table_lines(a):
    """Segments (p1, p2) d'un tableau d'annotation : cadre extérieur puis séparations intérieures."""
    r = QRectF(a["pts"][0], a["pts"][-1]).normalized()
    segs = [(r.topLeft(), r.topRight()), (r.bottomLeft(), r.bottomRight()),
            (r.topLeft(), r.bottomLeft()), (r.topRight(), r.bottomRight())]
    for fx in a.get("xs", ()):
        x = r.left() + fx * r.width()
        segs.append((QPointF(x, r.top()), QPointF(x, r.bottom())))
    for fy in a.get("ys", ()):
        y = r.top() + fy * r.height()
        segs.append((QPointF(r.left(), y), QPointF(r.right(), y)))
    return segs


IMAGE_HANDLES = ("tl", "t", "tr", "r", "br", "b", "bl", "l")
ROTATABLE = ("sign", "image")          # éléments qu'on peut tourner d'un angle quelconque (signature, image collée)


def rot_point(pt, center, deg):
    """Le point pt tourné de deg degrés (sens des aiguilles d'une montre à l'écran) autour de center."""
    if not deg:
        return QPointF(pt)
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    dx, dy = pt.x() - center.x(), pt.y() - center.y()
    return QPointF(center.x() + dx * c - dy * s, center.y() + dx * s + dy * c)


def annot_local_point(a, ip):
    """Le point ip ramené dans le repère « non tourné » de l'élément a (pour savoir si on a cliqué dessus)."""
    deg = a.get("rot", 0.0) if a.get("type") in ROTATABLE else 0.0
    return rot_point(ip, annot_bounds(a).center(), -deg) if deg else ip


def rotation_handle(a):
    """Poignée ronde de rotation : au-dessus du milieu du bord haut de l'élément (coordonnées de l'image)."""
    b = annot_bounds(a)
    pt = QPointF(b.center().x(), b.top() - 22.0 * a.get("u", 1.0))
    return rot_point(pt, b.center(), a.get("rot", 0.0))


def annot_rotate_to(a, ip, quart=False):
    """Tourne l'élément pour que sa poignée de rotation pointe vers ip. Un angle proche d'un quart de tour (0°, 90°, 180°, 270°)
    se cale tout seul (3° de tolérance) ; avec `quart` (touche Maj), toujours sur le quart de tour le plus proche."""
    c = annot_bounds(a).center()
    ang = math.degrees(math.atan2(ip.y() - c.y(), ip.x() - c.x())) + 90.0
    ang = (ang + 180.0) % 360.0 - 180.0
    nearest = round(ang / 90.0) * 90.0
    if quart or abs(ang - nearest) <= 3.0:
        ang = nearest
    ang = (ang + 180.0) % 360.0 - 180.0
    if abs(ang) < 1e-9 or abs(abs(ang) - 360.0) < 1e-9:
        a.pop("rot", None)
    else:
        a["rot"] = ang


def image_handles(a):
    """Poignées de redimensionnement d'une image posée : coins et milieux des quatre côtés (coordonnées de l'image)."""
    b = annot_bounds(a)
    xs = {"l": b.left(), "c": b.center().x(), "r": b.right()}
    ys = {"t": b.top(), "c": b.center().y(), "b": b.bottom()}
    pts = {"tl": QPointF(xs["l"], ys["t"]), "t": QPointF(xs["c"], ys["t"]), "tr": QPointF(xs["r"], ys["t"]),
           "r": QPointF(xs["r"], ys["c"]), "br": QPointF(xs["r"], ys["b"]), "b": QPointF(xs["c"], ys["b"]),
           "bl": QPointF(xs["l"], ys["b"]), "l": QPointF(xs["l"], ys["c"])}
    deg = a.get("rot", 0.0)
    return {k: rot_point(v, b.center(), deg) for k, v in pts.items()} if deg else pts


def image_resize(a, handle, ip, start):
    """Comme _image_resize_axes, y compris pour une image tournée : le geste est calculé dans le repère de l'image, puis la
    boîte est replacée pour que le côté (ou le coin) opposé reste exactement en place à l'écran."""
    deg = a.get("rot", 0.0)
    if not deg:
        return _image_resize_axes(a, handle, ip, start)
    c0 = start.center()
    _image_resize_axes(a, handle, rot_point(ip, c0, -deg), start)
    b = annot_bounds(a)
    c1 = rot_point(b.center(), c0, deg)
    a["pos"] = QPointF(c1.x() - b.width() / 2.0, c1.y() - b.height() / 2.0)


def _image_resize_axes(a, handle, ip, start):
    """Tire la poignée `handle` jusqu'au point `ip`. `start` : rectangle de l'image au début du geste. Les coins gardent les
    proportions (la taille change) ; les milieux de côtés étirent l'image dans un seul sens. Le côté opposé reste en place."""
    u = a["u"]
    mini = 8.0 * u
    l, t, r, b = start.left(), start.top(), start.right(), start.bottom()
    if len(handle) == 2:                                   # coin : proportions gardées, coin opposé fixe
        fx = r if "l" in handle else l
        fy = b if "t" in handle else t
        wn = max(mini, abs(ip.x() - fx))
        hn = wn * start.height() / max(1e-6, start.width())
        nl = fx - wn if "l" in handle else fx
        nt = fy - hn if "t" in handle else fy
        k = wn / max(1e-6, start.width())
        a["size"] = max(1.0, a["size"] * k)
        a["pos"] = QPointF(nl, nt)
        return
    if handle == "r":
        r = max(l + mini, ip.x())
    elif handle == "l":
        l = min(r - mini, ip.x())
    elif handle == "b":
        b = max(t + mini, ip.y())
    elif handle == "t":
        t = min(b - mini, ip.y())
    w0 = start.width()
    h0 = start.height()
    a["sx"] = a.get("sx", 1.0) * (r - l) / max(1e-6, w0)
    a["sy"] = a.get("sy", 1.0) * (b - t) / max(1e-6, h0)
    a["pos"] = QPointF(l, t)


def annot_move(a, dx, dy):
    """Déplace une annotation de (dx, dy), en coordonnées de l'image."""
    if "pts" in a and a["type"] not in ("text", "stamp", "sign", "image"):
        a["pts"] = [QPointF(p.x() + dx, p.y() + dy) for p in a["pts"]]
    if "pos" in a:
        a["pos"] = QPointF(a["pos"].x() + dx, a["pos"].y() + dy)
    if a.get("keep_pos") is not None:
        a["keep_pos"] = QPointF(a["keep_pos"].x() + dx, a["keep_pos"].y() + dy)


def draw_mark(p, r, shape, col):
    """Dessine une croix, une coche ou un rond plein dans le carré r (par exemple pour cocher une case)."""
    side = r.width()
    pen = QPen(col, max(1.5, side * 0.14), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)

    def pt(fx, fy):
        return QPointF(r.x() + fx * side, r.y() + fy * side)
    if shape == "dot":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(col)
        p.drawEllipse(r.center(), side * 0.3, side * 0.3)
        return
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    if shape == "check":
        p.drawPolyline(QPolygonF([pt(0.12, 0.55), pt(0.4, 0.84), pt(0.9, 0.16)]))
    else:
        p.drawLine(pt(0.15, 0.15), pt(0.85, 0.85))
        p.drawLine(pt(0.85, 0.15), pt(0.15, 0.85))


def paint_annots(p, annots, scale=1.0, selected=None):
    """Dessine les annotations avec le QPainter p ; scale = rapport
    affichage/image. L'annotation 'selected' reçoit un cadre en pointillés."""
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    p.scale(scale, scale)
    for a in annots:
        t = a["type"]
        col = QColor(a["color"])
        alpha = max(0.05, a.get("alpha", 100) / 100.0) if t in ALPHA_TYPES else 1.0
        if t in _ALPHA_ON_COLOR and alpha < 1.0:
            col.setAlphaF(alpha)                                 # opacité réglable : trait plus ou moins appuyé
        w = a["size"] * a["u"]
        p.save()
        if t not in _ALPHA_ON_COLOR and alpha < 1.0:
            p.setOpacity(alpha)                                  # texte, tampon, coche, signature, surligneur
        if t == "highlight" and a.get("shape") == "box":
            # surlignage « rectangle » : aplat de couleur sur la zone, multiplié avec la page (le texte dessous reste lisible)
            p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Multiply)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(col)
            p.drawRect(QRectF(a["pts"][0], a["pts"][-1]).normalized())
        elif t in ("pen", "highlight"):
            pen = QPen(col, w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
            if t == "highlight":
                pen.setCapStyle(Qt.PenCapStyle.FlatCap)
                p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Multiply)
            p.setPen(pen)
            path = QPainterPath(a["pts"][0])
            if len(a["pts"]) == 1:
                path.lineTo(a["pts"][0] + QPointF(0.01, 0))
            for pt in a["pts"][1:]:
                path.lineTo(pt)
            p.drawPath(path)
        elif t in ("rect", "ellipse"):
            p.setPen(QPen(col, w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.setBrush(Qt.BrushStyle.NoBrush)
            r = QRectF(a["pts"][0], a["pts"][-1]).normalized()
            p.drawRect(r) if t == "rect" else p.drawEllipse(r)
        elif t == "table":
            path = QPainterPath()
            for q1, q2 in table_lines(a):
                path.moveTo(q1)
                path.lineTo(q2)
            stk = QPainterPathStroker()
            stk.setWidth(w)
            stk.setCapStyle(Qt.PenCapStyle.SquareCap)
            stk.setJoinStyle(Qt.PenJoinStyle.MiterJoin)
            shape = stk.createStroke(path)
            shape.setFillRule(Qt.FillRule.WindingFill)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(col)
            p.drawPath(shape)           # une seule passe : aux croisements, l'opacité reste uniforme
        elif t == "redact":
            p.fillRect(QRectF(a["pts"][0], a["pts"][-1]).normalized(), QColor(a["color"]))
            if a.get("keep") is not None:       # encre des lignes voisines à ne pas effacer (correction de texte)
                p.drawImage(a["keep_pos"], a["keep"])
        elif t == "line":
            p.setPen(QPen(col, w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawLine(a["pts"][0], a["pts"][-1])
        elif t == "arrow":
            p1, p2 = a["pts"][0], a["pts"][-1]
            shaft = QPainterPath(p1)
            shaft.lineTo(p2)
            stk = QPainterPathStroker()
            stk.setWidth(w)
            stk.setCapStyle(Qt.PenCapStyle.RoundCap)
            stk.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            shape = stk.createStroke(shaft)
            dx, dy = p2.x() - p1.x(), p2.y() - p1.y()
            length = math.hypot(dx, dy)
            if length > 1:
                ux, uy = dx / length, dy / length
                head = min(w * 5, length * 0.6)
                base = QPointF(p2.x() - ux * head, p2.y() - uy * head)
                nx, ny = -uy * head * 0.45, ux * head * 0.45
                tri = QPainterPath()
                tri.addPolygon(QPolygonF([p2, QPointF(base.x() + nx, base.y() + ny), QPointF(base.x() - nx, base.y() - ny), p2]))
                shape = shape.united(tri).united(stk.createStroke(tri))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(col)
            p.drawPath(shape)           # une seule passe : la tête et la hampe ne se superposent pas (opacité uniforme)
        elif t in ("text", "stamp"):
            p.setFont(annot_font(a))
            p.setPen(QPen(col, w * 0.25))
            r = _text_rect(a)
            flags = int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
            if p.font().bold() or a.get("embolden"):
                # Gras dessiné d'après le contour des lettres : avec une police « variable » (Ubuntu, Noto…), le gras de
                # drawText garde la même épaisseur à l'écran quel que soit le zoom, et les lettres se bouchent en petit.
                path = _text_path(r, p.font(), a["text"])
                if a.get("embolden"):
                    stroker = QPainterPathStroker()
                    stroker.setWidth(a["embolden"])
                    stroker.setCapStyle(Qt.PenCapStyle.RoundCap)
                    stroker.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
                    path = stroker.createStroke(path).united(path)     # une seule passe : l'opacité reste uniforme
                p.fillPath(path, col)
            else:
                p.drawText(QRectF(r.x(), r.y(), r.width() + 4, r.height() + 4), flags, a["text"])
            if t == "stamp":
                pad = w * 0.5
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawRoundedRect(r.adjusted(-pad, -pad, pad, pad), pad, pad)
        elif t == "mark":
            draw_mark(p, annot_bounds(a), a.get("shape", "cross"), col)
        elif t in ("sign", "image"):
            rb = annot_bounds(a)
            if a.get("rot"):
                p.translate(rb.center())
                p.rotate(a["rot"])
                p.translate(-rb.center())
            p.drawImage(rb, a["img"])
        p.restore()
    p.restore()
    if selected is not None and selected in annots:
        b = annot_bounds(selected)
        p.save()
        pen = QPen(QColor("#2a82da"), 1.5, Qt.PenStyle.DashLine)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        deg = selected.get("rot", 0.0) if selected["type"] in ROTATABLE else 0.0
        if deg:
            p.translate(b.center().x() * scale, b.center().y() * scale)
            p.rotate(deg)
            p.translate(-b.center().x() * scale, -b.center().y() * scale)
        p.drawRect(QRectF(b.x() * scale, b.y() * scale, b.width() * scale, b.height() * scale).adjusted(-3, -3, 3, 3))
        if selected["type"] in ROTATABLE:                    # trait et poignée ronde de rotation, au-dessus du bord haut
            cx = b.center().x() * scale
            top = b.top() * scale
            hy = top - 22.0 * selected.get("u", 1.0) * scale
            p.setPen(QPen(QColor("#2a82da"), 1.2))
            p.drawLine(QPointF(cx, top - 3), QPointF(cx, hy))
            p.setPen(QPen(QColor("#ffffff"), 1.5))
            p.setBrush(QColor("#2a82da"))
            p.drawEllipse(QPointF(cx, hy), 6.0, 6.0)
        p.restore()
        if selected["type"] == "image":                      # poignées : coins et milieux des côtés (à leur place à l'écran)
            p.save()
            p.setPen(QPen(QColor("#ffffff"), 1.5))
            p.setBrush(QColor("#2a82da"))
            for pt in image_handles(selected).values():
                p.drawRect(QRectF(pt.x() * scale - 5, pt.y() * scale - 5, 10, 10))
            p.restore()


def _sig_dir():
    """Dossier des signatures enregistrées (~/.config/dolphin-scripts/signatures)."""
    return os.path.join(os.path.dirname(THEME_FILE), "signatures")


def _sig_path(name):
    """Fichier PNG d'une signature d'après son nom."""
    return os.path.join(_sig_dir(), name + ".png")


def _orig_dir():
    """Dossier des signatures telles qu'enregistrées, avant le réglage d'épaisseur (le réglage repart toujours d'elles)."""
    return os.path.join(_sig_dir(), "originaux")


def _orig_path(name):
    return os.path.join(_orig_dir(), name + ".png")


def _level_path(name):
    return os.path.join(_orig_dir(), name + ".niveau")


SIG_THICK_MAX = 10
SIG_THICK_MIN = -5         # en dessous de 0 : trait affiné


def signature_thickness(name):
    """Niveau d'épaisseur enregistré pour une signature (0 = tracé d'origine, négatif = affiné)."""
    try:
        with open(_level_path(name), encoding="utf-8") as f:
            return max(SIG_THICK_MIN, min(SIG_THICK_MAX, int(f.read().strip())))
    except (OSError, ValueError):
        return 0


def _remember_original(name, src_png):
    """Garde la signature d'origine (niveau 0) pour pouvoir régler l'épaisseur sans la dégrader."""
    try:
        os.makedirs(_orig_dir(), exist_ok=True)
        shutil.copyfile(src_png, _orig_path(name))
        with open(_level_path(name), "w", encoding="utf-8") as f:
            f.write("0")
    except OSError:
        pass


def set_signature_thickness(name, level):
    """Affine (niveau -5 à -1) ou épaissit et fonce (1 à 10) le tracé de la signature « name », toujours à partir de l'original.
    Le fond reste transparent. Renvoie True si la signature a été mise à jour."""
    level = max(SIG_THICK_MIN, min(SIG_THICK_MAX, int(level)))
    dest = _sig_path(name)
    if not os.path.isfile(dest):
        return False
    if not os.path.isfile(_orig_path(name)):
        _remember_original(name, dest)
    orig = _orig_path(name)
    tmp = dest + ".tmp.png"
    img = QImage(orig)
    if img.isNull():
        return False
    scale = max(1.0, img.height() / 120.0)
    if level == 0:
        cmd = ["convert", orig, tmp]
    elif level < 0:
        # Agrandi le temps du calcul : un trait de 3 points s'affine alors par petits pas, sans se couper.
        cmd = ["convert", orig, "-resize", "400%", "-channel", "A", "-morphology", "Erode", f"Disk:{(0.3 - level * 0.7) * scale:.2f}",
               "+channel", "-resize", f"{img.width()}x{img.height()}!", tmp]
    else:
        r = f"{level * 0.3 * scale:.2f}"
        mult = f"{1.0 - level * 0.03:.2f}"
        top = f"{100 - level * 3}%"
        cmd = ["convert", orig, "-channel", "RGB", "-morphology", "Erode", f"Disk:{r}", "-evaluate", "Multiply", mult,
               "+channel", "-channel", "A", "-morphology", "Dilate", f"Disk:{r}", "-level", f"0%,{top}", "+channel", tmp]
    try:
        res = subprocess.run(cmd, capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return False
    if res.returncode != 0 or not os.path.isfile(tmp):
        return False
    os.replace(tmp, dest)
    try:
        with open(_level_path(name), "w", encoding="utf-8") as f:
            f.write(str(level))
    except OSError:
        pass
    return True


def _clean_sig_name(name):
    """Nom de signature utilisable comme nom de fichier (40 caractères au plus)."""
    name = re.sub(r'[\\/:*?"<>|\n\r\t]', "-", (name or "").strip()).strip(". ")
    return name[:40]


def _migrate_old_signature():
    """L'ancienne version n'avait qu'une signature (signature.png) : on la reprend."""
    if os.path.isfile(SIGNATURE_FILE) and not os.path.isdir(_sig_dir()):
        try:
            os.makedirs(_sig_dir(), exist_ok=True)
            os.replace(SIGNATURE_FILE, _sig_path("Ma signature"))
        except OSError:
            pass


def list_signatures():
    """Noms des signatures enregistrées, par ordre alphabétique."""
    _migrate_old_signature()
    try:
        names = [f[:-4] for f in os.listdir(_sig_dir()) if f.lower().endswith(".png")]
    except OSError:
        return []
    return sorted(names, key=str.lower)


def load_signature(name=None):
    """Signature enregistrée (QImage avec transparence) ou None. Sans nom : la première."""
    names = list_signatures()
    if name is None or name not in names:
        if not names:
            return None
        name = names[0]
    img = QImage(_sig_path(name))
    if not img.isNull():
        return img.convertToFormat(QImage.Format.Format_ARGB32)
    return None


def _save_signature_from_file(src_path, make_transparent, name="Ma signature"):
    """Enregistre src_path comme signature « name » : fond blanc rendu transparent
    (sauf si l'image est déjà transparente), marges retirées. Renvoie True/False."""
    name = _clean_sig_name(name) or "Ma signature"
    os.makedirs(_sig_dir(), exist_ok=True)
    dest = _sig_path(name)
    tmp = dest + ".tmp.png"
    if make_transparent:
        cmd = ["convert", src_path, "-background", "white", "-alpha", "remove", "-alpha", "off",
               "(", "+clone", "-colorspace", "Gray", "-level", "45%,88%", "-negate", ")",
               "-compose", "CopyOpacity", "-composite", "+repage", tmp]
    else:
        cmd = ["convert", src_path, "-trim", "+repage", tmp]
    try:
        res = subprocess.run(cmd, capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return False
    if res.returncode != 0 or not os.path.isfile(tmp):
        return False
    if make_transparent:
        _remove_specks(tmp)
        try:
            subprocess.run(["convert", tmp, "-trim", "+repage", tmp], capture_output=True, timeout=60)
        except (OSError, subprocess.TimeoutExpired):
            pass
    os.replace(tmp, dest)
    _remember_original(name, dest)
    return True


def _remove_specks(png_path):
    """Retire d'une signature transparente les petites taches isolées (poussière du scan, points parasites) : tout élément
    séparé dont la surface est inférieure à 1,2 % de l'encre totale. Les traits de la signature (même un point sur un « i »)
    sont plus grands et restent. Les bords adoucis des traits conservés ne sont pas touchés."""
    try:
        w, h = (int(v) for v in subprocess.run(["identify", "-format", "%w %h", png_path], capture_output=True, text=True,
                                                 timeout=30).stdout.split())
        mean = float(subprocess.run(["convert", png_path, "-alpha", "extract", "-threshold", "25%", "-format", "%[fx:mean]", "info:"],
                                    capture_output=True, text=True, timeout=30).stdout)
        area = max(3, round(0.012 * mean * w * h))
        r = max(2, round(h / 40.0))
        tmp = png_path + ".net.png"
        cmd = ["convert", png_path, "(", "-clone", "0", "-alpha", "extract", ")",
               "(", "-clone", "1", "-threshold", "25%", "-define", f"connected-components:area-threshold={area}",
               "-define", "connected-components:mean-color=true", "-connected-components", "8",
               "-morphology", "Dilate", f"Disk:{r}", ")",
               "(", "-clone", "1", "-clone", "2", "-compose", "Darken", "-composite", ")",
               "-delete", "1,2", "-alpha", "off", "-compose", "CopyOpacity", "-composite", tmp]
        if subprocess.run(cmd, capture_output=True, timeout=60).returncode == 0 and os.path.isfile(tmp):
            os.replace(tmp, png_path)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        pass


def delete_signature(name):
    """Supprime une signature enregistrée."""
    for path in (_sig_path(name), _orig_path(name), _level_path(name)):
        try:
            os.remove(path)
        except OSError:
            pass


def rename_signature(old, new):
    """Renomme une signature ; False si le nouveau nom est vide ou déjà pris."""
    new = _clean_sig_name(new)
    if not new or new == old or os.path.exists(_sig_path(new)):
        return False
    try:
        os.replace(_sig_path(old), _sig_path(new))
    except OSError:
        return False
    for a, b in ((_orig_path(old), _orig_path(new)), (_level_path(old), _level_path(new))):
        try:
            os.replace(a, b)
        except OSError:
            pass
    return True


class SignatureDrawCanvas(QWidget):
    """Zone où l'on dessine sa signature à la souris (ou au stylet)."""

    def __init__(self):
        super().__init__()
        self.setFixedSize(560, 220)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.image = QImage(self.size(), QImage.Format.Format_ARGB32)
        self.clear()
        self._last = None
        self.has_ink = False

    def clear(self):
        """Efface le dessin."""
        self.image.fill(QColor("white"))
        self.has_ink = False
        self.update()

    def paintEvent(self, event):
        """Affiche le dessin et la ligne de signature en pointillés."""
        p = QPainter(self)
        p.drawImage(0, 0, self.image)
        p.setPen(QPen(QColor("#c8c8c8"), 1, Qt.PenStyle.DashLine))
        p.drawLine(16, self.height() - 50, self.width() - 16, self.height() - 50)

    def _stroke(self, a, b):
        """Trace un segment de la signature."""
        p = QPainter(self.image)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setPen(QPen(QColor("#14213d"), 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.drawLine(a, b)
        p.end()
        self.has_ink = True
        self.update()

    def mousePressEvent(self, event):
        """Début d'un trait."""
        self._last = event.position()
        self._stroke(self._last, self._last + QPointF(0.1, 0))

    def mouseMoveEvent(self, event):
        """Prolonge le trait en cours."""
        if self._last is not None:
            self._stroke(self._last, event.position())
            self._last = event.position()

    def mouseReleaseEvent(self, event):
        """Fin du trait."""
        self._last = None
