#!/usr/bin/env python3
"""
Finitions et sécurité du PDF final (module de l'éditeur de PDF avancé).

Ce module ne connaît PAS la fenêtre de l'éditeur : il reçoit des réglages
(de simples dictionnaires) et travaille sur des fichiers PDF. C'est ce qui
permet de le tester seul, sans interface.

Contenu, du plus visible au plus discret :

  1. Numérotation des pages   (numbering) : « 3 », « 3 / 12 », « Page 3 »…
  2. Filigrane                (watermark) : un texte en travers des pages
  3. Nettoyage des infos      (clean_info) : retire auteur, logiciel, dates
     (remove_watermarks : retire un filigrane déjà présent, s'il est « propre » ;
     ecrire_signets, relier_liens : remettent les signets et les liens internes des PDF d'origine)
  4. Mot de passe + droits    (encrypt)    : AES 256 bits, via qpdf

Les numéros et le filigrane sont dessinés avec Qt dans un PDF « calque »
(une page par page du document), puis posés par-dessus avec qpdf : aucune
dépendance de plus (PyMuPDF n'est pas nécessaire, ce qui compte sous Mageia).

Ordre à respecter par l'appelant : numéros/filigrane d'abord (sur le PDF déjà
mis en page), nettoyage après la compression (qui réécrit les informations),
mot de passe en tout dernier (un PDF chiffré ne peut plus être retravaillé).
"""
import base64
import json
import math
import os
import re
import secrets
import shutil
import subprocess

# ─────────────────────────────────────────────────────────────────────
# Choix proposés dans les fenêtres (clé enregistrée, libellé affiché)
# ─────────────────────────────────────────────────────────────────────
NUM_POSITIONS = [
    ("bc", "Bas, au centre"), ("br", "Bas, à droite"), ("bl", "Bas, à gauche"),
    ("tc", "Haut, au centre"), ("tr", "Haut, à droite"), ("tl", "Haut, à gauche"),
]
NUM_FORMATS = [
    ("{n}", "3"), ("{n} / {total}", "3 / 12"),
    ("Page {n}", "Page 3"), ("Page {n} sur {total}", "Page 3 sur 12"),
]
WM_ANGLES = [("diag", "En diagonale"), ("horiz", "Horizontal")]
WM_SIZES = [("s", "Petit"), ("m", "Moyen"), ("l", "Grand")]
# part de la longueur disponible (diagonale ou largeur) occupée par le texte
_WM_SPAN = {"s": 0.45, "m": 0.62, "l": 0.80}

PAGE_MARGIN_PT = 24.0          # distance par défaut du numéro au bord de la page (≈ 8,5 mm)
MM_PAR_POINT = 25.4 / 72.0
NUMBER_COLOR = "#333333"

QPDF_TIMEOUT = 120


# ─────────────────────────────────────────────────────────────────────
# Réglages par défaut
# ─────────────────────────────────────────────────────────────────────
def default_numbering():
    """Réglages de numérotation. first_page : première page numérotée ;
    count_from_first : False = le premier numéro affiché est 1 quelle que soit
    la page de départ ; True = on compte depuis la page 1 du document (la page 2
    affiche « 2 », ce qui laisse une page de garde sans numéro)."""
    return {"position": "bc", "format": "{n} / {total}", "size": 11,
            "first_page": 1, "count_from_first": True,
            "margin_mm": round(PAGE_MARGIN_PT * MM_PAR_POINT, 1), "font": ""}


def default_watermark():
    """Réglages de filigrane. pages : « » = toutes, sinon « 2-4, 7 »."""
    return {"text": "CONFIDENTIEL", "color": "#808080", "opacity": 25,
            "angle": "diag", "size": "m", "pages": ""}


def default_security():
    """Réglages de sécurité. password vide = pas de mot de passe."""
    return {"clean_info": False, "password": "",
            "lock_print": False, "lock_copy": False, "lock_edit": False}


def security_active(sec):
    """Vrai si au moins une protection est demandée."""
    return bool(sec and (sec.get("clean_info") or sec.get("password")))


def marks_active(numbering, watermark):
    """Vrai si des numéros ou un filigrane sont à poser."""
    return bool(numbering or (watermark and watermark.get("text", "").strip()))


# ─────────────────────────────────────────────────────────────────────
# Pages concernées : « 2-4, 7 »
# ─────────────────────────────────────────────────────────────────────
def parse_page_ranges(text, total):
    """Lit « 2-4, 7 » et renvoie (ensemble de numéros 1..total, message d'erreur).
    Texte vide : (None, None), c'est-à-dire « toutes les pages »."""
    text = (text or "").strip()
    if not text:
        return None, None
    pages = set()
    for part in re.split(r"[,;]", text.replace(" à ", "-")):
        part = part.strip()
        if not part:
            continue
        m = re.fullmatch(r"(\d+)\s*(?:-\s*(\d+))?", part)
        if not m:
            return None, f"« {part} » n'est pas un numéro de page (exemple : 2-4, 7)."
        first = int(m.group(1))
        last = int(m.group(2)) if m.group(2) else first
        if first < 1 or last < 1:
            return None, "Les pages commencent à 1."
        if last < first:
            return None, f"« {part} » est à l'envers (écrivez {last}-{first})."
        if last > total:
            return None, f"La page {last} n'existe pas : le document en compte {total}."
        pages.update(range(first, last + 1))
    if not pages:
        return None, "Aucune page indiquée."
    return pages, None


# ─────────────────────────────────────────────────────────────────────
# Dessin d'une page : numéro + filigrane (partagé entre l'aperçu et le PDF)
# ─────────────────────────────────────────────────────────────────────
def number_text(numbering, page_no, total):
    """Texte du numéro pour la page page_no (1..total), ou None si cette page
    n'est pas numérotée."""
    first = max(1, int(numbering.get("first_page", 1)))
    if page_no < first:
        return None
    if numbering.get("count_from_first", True):
        n, shown_total = page_no, total
    else:
        n, shown_total = page_no - first + 1, total - first + 1
    fmt = numbering.get("format", "{n}")
    try:
        from i18n import langue
        if langue() == "en":                                  # « Page 3 sur 12 » devient « Page 3 of 12 » en anglais
            fmt = fmt.replace(" sur {total}", " of {total}")
    except ImportError:
        pass
    return fmt.format(n=n, total=shown_total)


def number_box(numbering, width_pt, height_pt):
    """Rectangle (en points) dans lequel le numéro de page est dessiné : sert au dessin et à la loupe de l'aperçu."""
    from PyQt6.QtCore import QRectF
    box_h = max(4, int(numbering.get("size", 11))) * 1.6
    try:
        margin = max(0.0, min(150.0, float(numbering["margin_mm"]))) / MM_PAR_POINT
    except (KeyError, TypeError, ValueError):
        margin = PAGE_MARGIN_PT
    top = margin if str(numbering.get("position", "bc"))[0] == "t" else height_pt - margin - box_h
    return QRectF(margin, top, max(1.0, width_pt - 2 * margin), box_h)


def draw_marks(painter, width_pt, height_pt, page_no, total, numbering, watermark, wm_pages=None):
    """Dessine numéro et filigrane sur une page de width_pt x height_pt points.
    Le QPainter doit être réglé pour que 1 unité = 1 point (l'appelant fait
    l'échelle). wm_pages : ensemble des pages à filigraner (None = toutes)."""
    from PyQt6.QtCore import Qt, QRectF
    from PyQt6.QtGui import QColor, QFont, QFontMetricsF

    painter.save()
    painter.setRenderHint(painter.RenderHint.Antialiasing, True)
    painter.setRenderHint(painter.RenderHint.TextAntialiasing, True)

    # --- filigrane (sous le numéro, pour que le numéro reste lisible) ---
    text = (watermark or {}).get("text", "").strip()
    if text and (wm_pages is None or page_no in wm_pages):
        angle_diag = watermark.get("angle", "diag") == "diag"
        span = _WM_SPAN.get(watermark.get("size", "m"), 0.62)
        avail = math.hypot(width_pt, height_pt) if angle_diag else width_pt
        font = QFont()
        font.setBold(True)
        font.setPixelSize(100)                       # mesure à 100 pt, puis mise à l'échelle
        base_w = QFontMetricsF(font).horizontalAdvance(text) or 1.0
        font.setPixelSize(max(6, int(100 * avail * span / base_w)))
        fm = QFontMetricsF(font)
        color = QColor(watermark.get("color", "#808080"))
        painter.save()
        painter.setOpacity(max(0.02, min(1.0, watermark.get("opacity", 25) / 100.0)))
        painter.setFont(font)
        painter.setPen(color)
        painter.translate(width_pt / 2.0, height_pt / 2.0)
        if angle_diag:
            painter.rotate(-45)
        box_w, box_h = fm.horizontalAdvance(text) + 8, fm.height() + 8
        painter.drawText(QRectF(-box_w / 2, -box_h / 2, box_w, box_h),
                         Qt.AlignmentFlag.AlignCenter, text)
        painter.restore()

    # --- numéro de page ---
    if numbering:
        label = number_text(numbering, page_no, total)
        if label:
            font = QFont()
            if numbering.get("font"):          # « » = police par défaut du système
                font.setFamily(str(numbering["font"]))
            font.setPixelSize(max(4, int(numbering.get("size", 11))))
            painter.setFont(font)
            painter.setPen(QColor(NUMBER_COLOR))
            pos = numbering.get("position", "bc")
            horizontal = {"l": Qt.AlignmentFlag.AlignLeft, "c": Qt.AlignmentFlag.AlignHCenter,
                          "r": Qt.AlignmentFlag.AlignRight}[pos[1]]
            painter.drawText(number_box(numbering, width_pt, height_pt),
                             horizontal | Qt.AlignmentFlag.AlignVCenter, label)
    painter.restore()


# ─────────────────────────────────────────────────────────────────────
# Lecture d'un PDF : nombre de pages et dimensions affichées
# ─────────────────────────────────────────────────────────────────────
def page_sizes(pdf_path, password=None):
    """Liste (largeur, hauteur) en points de chaque page TELLE QU'ELLE S'AFFICHE
    (la rotation est prise en compte : une page de 842 x 595 tournée de 90° compte
    pour 595 x 842). Lève RuntimeError si le fichier ne se lit pas."""
    cmd = ["pdfinfo", "-f", "1", "-l", "100000"]
    if password:
        cmd += ["-upw", password]
    out = subprocess.run(cmd + [pdf_path], capture_output=True, text=True, timeout=60)
    if out.returncode != 0:
        raise RuntimeError("lecture des pages impossible : " + out.stderr.strip()[-200:])
    sizes, rots = {}, {}
    for m in re.finditer(r"^Page\s+(\d+)\s+size:\s+([\d.]+)\s+x\s+([\d.]+)", out.stdout, re.M):
        sizes[int(m.group(1))] = (float(m.group(2)), float(m.group(3)))
    for m in re.finditer(r"^Page\s+(\d+)\s+rot:\s+(\d+)", out.stdout, re.M):
        rots[int(m.group(1))] = int(m.group(2)) % 360
    result = []
    for i in sorted(sizes):
        w, h = sizes[i]
        if rots.get(i, 0) in (90, 270):
            w, h = h, w
        result.append((w, h))
    if not result:
        raise RuntimeError("aucune page lue dans le PDF")
    return result


# ─────────────────────────────────────────────────────────────────────
# qpdf : appels sans jamais laisser un mot de passe dans la liste des processus
# ─────────────────────────────────────────────────────────────────────
def run_qpdf(args, password=None, timeout=QPDF_TIMEOUT):
    """Lance qpdf. Les arguments passent par l'entrée standard (« @- »), une ligne
    par argument : un mot de passe n'apparaît donc jamais dans `ps`.
    password : mot de passe d'ouverture du PDF source, s'il est chiffré."""
    lines = list(args)
    if password:
        lines.insert(0, "--password=" + password)
    return subprocess.run(["qpdf", "@-"], input="\n".join(lines) + "\n",
                          capture_output=True, text=True, timeout=timeout)


def _appliquer(src_pdf, dst_pdf, objets, quoi):
    """Copie src_pdf dans dst_pdf en y remplaçant (ou ajoutant) les objets donnés, au format JSON de qpdf.
    quoi : nom de l'opération, pour le message. Lève RuntimeError en cas d'échec."""
    json_path = dst_pdf + ".maj.json"
    try:
        with open(json_path, "w", encoding="utf-8") as fh:
            json.dump({"qpdf": [{"jsonversion": 2, "pushedinheritedpageresources": False, "calledgetallpages": False}, objets]}, fh)
        res = run_qpdf(["--update-from-json=" + json_path, src_pdf, dst_pdf])
    finally:
        try:
            os.remove(json_path)
        except OSError:
            pass
    if res.returncode not in (0, 3) or not os.path.isfile(dst_pdf):
        raise RuntimeError(f"{quoi} impossible : " + res.stderr.strip()[-200:])


def _objets_et_pages(pdf_path):
    """Contenu d'un PDF sans ses flux : (en-tête, objets, références des pages dans l'ordre). Lève RuntimeError s'il est illisible."""
    res = run_qpdf(["--json=2", "--json-stream-data=none", "--json-key=qpdf", "--json-key=pages", pdf_path])
    if res.returncode not in (0, 3):
        raise RuntimeError("lecture du PDF impossible : " + res.stderr.strip()[-200:])
    lu = json.loads(res.stdout)
    return lu["qpdf"][0], lu["qpdf"][1], [p["object"] for p in lu["pages"]]


def check_pdf(pdf_path, password=None):
    """Vérifie un PDF (chiffré ou non) : renvoie (valide, nombre_de_pages)."""
    chk = run_qpdf(["--check", pdf_path], password)
    if chk.returncode not in (0, 3):
        return False, -1
    cnt = run_qpdf(["--show-npages", pdf_path], password, timeout=60)
    try:
        return True, int(cnt.stdout.strip())
    except ValueError:
        return True, -1


# ─────────────────────────────────────────────────────────────────────
# 1 + 2 : numéros et filigrane
# ─────────────────────────────────────────────────────────────────────
def build_overlay(sizes, out_pdf, numbering, watermark, wm_pages=None):
    """Crée le PDF « calque » : une page par page du document, de même taille,
    avec les numéros et le filigrane (les pages sans rien sont blanches)."""
    from PyQt6.QtCore import QMarginsF, QSizeF
    from PyQt6.QtGui import QPageSize, QPainter, QPdfWriter

    def page_size(w, h):
        return QPageSize(QSizeF(w, h), QPageSize.Unit.Point)

    writer = QPdfWriter(out_pdf)
    writer.setResolution(72)                       # 1 unité de dessin = 1 point
    writer.setPageMargins(QMarginsF(0, 0, 0, 0))
    writer.setPageSize(page_size(*sizes[0]))
    painter = QPainter(writer)
    total = len(sizes)
    for i, (w, h) in enumerate(sizes):
        if i:
            writer.setPageSize(page_size(w, h))
            writer.newPage()
        draw_marks(painter, w, h, i + 1, total, numbering, watermark, wm_pages)
    painter.end()


def _wrap_page_contents(pdf_in, pdf_out, head, tail):
    """Entoure le contenu de chaque page de pdf_in par head … tail (octets) et écrit pdf_out.
    Sert à marquer le calque : « Artifact / Watermark » pour le filigrane, ce qui permet de le
    retirer plus tard (voir remove_watermarks) et dit aux lecteurs que ce n'est pas du vrai texte."""
    res = run_qpdf(["--json=2", "--json-stream-data=none", pdf_in])
    if res.returncode not in (0, 3):
        raise RuntimeError("lecture du calque impossible : " + res.stderr.strip()[-200:])
    objs = json.loads(res.stdout)["qpdf"][1]
    refs = []
    for obj in objs.values():
        page = obj.get("value") if isinstance(obj, dict) else None
        if isinstance(page, dict) and page.get("/Type") == "/Page":
            contents = page.get("/Contents")
            if isinstance(contents, str):                  # un flux, ou un tableau de flux
                target = objs.get("obj:" + contents, {})
                contents = target.get("value") if "value" in target else [contents]
            refs += [r for r in (contents or []) if isinstance(r, str) and r.endswith(" R")]
    refs = list(dict.fromkeys(refs))
    res = run_qpdf(["--json=2", "--json-stream-data=inline"]
                   + ["--json-object=" + r.split()[0] for r in refs] + [pdf_in])
    if res.returncode not in (0, 3):
        raise RuntimeError("lecture du calque impossible : " + res.stderr.strip()[-200:])
    full = json.loads(res.stdout)["qpdf"][1]
    # chaque flux de contenu est entouré séparément (le bloc reste équilibré dans chacun)
    updates = {}
    for ref in refs:
        stream = full.get("obj:" + ref, {}).get("stream")
        if stream and "data" in stream:
            data = base64.b64decode(stream["data"])
            updates["obj:" + ref] = {"stream": {"dict": stream.get("dict", {}),
                                                "data": base64.b64encode(head + data + tail).decode("ascii")}}
    update = {"qpdf": [{"jsonversion": 2, "pushedinheritedpageresources": False, "calledgetallpages": False}, updates]}
    json_path = pdf_out + ".maj.json"
    try:
        with open(json_path, "w", encoding="utf-8") as fh:
            json.dump(update, fh)
        res = run_qpdf(["--update-from-json=" + json_path, pdf_in, pdf_out])
    finally:
        try:
            os.remove(json_path)
        except OSError:
            pass
    if res.returncode not in (0, 3) or not os.path.isfile(pdf_out):
        raise RuntimeError("marquage du calque impossible : " + res.stderr.strip()[-200:])


def apply_marks(src_pdf, dst_pdf, numbering, watermark, work_dir):
    """Pose numéros et/ou filigrane sur src_pdf et écrit dst_pdf.
    Lève RuntimeError (message en français) si quelque chose échoue."""
    sizes = page_sizes(src_pdf)
    wm_pages = None
    if watermark and watermark.get("text", "").strip():
        wm_pages, err = parse_page_ranges(watermark.get("pages", ""), len(sizes))
        if err:
            raise RuntimeError("filigrane : " + err)
    has_watermark = bool(watermark and watermark.get("text", "").strip())
    # un calque par sorte de marque : le filigrane est marqué « Watermark » (donc retirable
    # plus tard), les numéros « Pagination / Footer » (ou Header en haut de page)
    layers = []
    if has_watermark:
        layers.append(("filigrane", None, watermark,
                       b"/Artifact <</Type /Pagination /Subtype /Watermark>> BDC\n"))
    if numbering:
        kind = b"/Header" if str(numbering.get("position", "")).startswith("t") else b"/Footer"
        layers.append(("numeros", numbering, None,
                       b"/Artifact <</Type /Pagination /Subtype " + kind + b">> BDC\n"))
    temp = []
    try:
        # Les pages tournées sont d'abord « redressées » : le calque (dessiné à
        # l'endroit) tombe ainsi au bon endroit quelle que soit la rotation.
        current = os.path.join(work_dir, "pages-droites.pdf")
        temp.append(current)
        res = run_qpdf(["--flatten-rotation", src_pdf, current])
        if res.returncode not in (0, 3) or not os.path.isfile(current):
            raise RuntimeError("préparation des pages impossible : " + res.stderr.strip()[-200:])
        for n, (name, num, wm, head) in enumerate(layers):
            raw = os.path.join(work_dir, f"calque-{name}.pdf")
            tagged = os.path.join(work_dir, f"calque-{name}-marque.pdf")
            step = dst_pdf if n == len(layers) - 1 else os.path.join(work_dir, f"etape-{name}.pdf")
            temp += [raw, tagged] + ([] if step == dst_pdf else [step])
            build_overlay(sizes, raw, num, wm, wm_pages if wm else None)
            _wrap_page_contents(raw, tagged, head, b"\nEMC\n")
            res = run_qpdf([current, "--overlay", tagged, "--", step])
            if res.returncode not in (0, 3) or not os.path.isfile(step):
                raise RuntimeError("pose des numéros / du filigrane impossible : " + res.stderr.strip()[-200:])
            current = step
        if not layers:
            shutil.copyfile(current, dst_pdf)
    finally:
        for tmp in temp:
            try:
                os.remove(tmp)
            except OSError:
                pass


# ─────────────────────────────────────────────────────────────────────
# 3 : nettoyage des informations du document
# ─────────────────────────────────────────────────────────────────────
def clean_info(src_pdf, dst_pdf):
    """Retire les informations du document : titre, auteur, sujet, logiciel
    (« Producer » / « Creator »), dates, ainsi que le bloc XMP (métadonnées
    étendues). Le contenu des pages n'est pas touché. Lève RuntimeError sinon."""
    res = run_qpdf(["--json=2", src_pdf])
    if res.returncode not in (0, 3):
        raise RuntimeError("lecture du PDF impossible : " + res.stderr.strip()[-200:])
    objs = json.loads(res.stdout)["qpdf"][1]
    trailer = dict(objs["trailer"]["value"])
    trailer.pop("/Info", None)
    root_key = "obj:" + trailer["/Root"]
    catalog = dict(objs[root_key]["value"])
    catalog.pop("/Metadata", None)
    _appliquer(src_pdf, dst_pdf, {"trailer": {"value": trailer}, root_key: {"value": catalog}}, "nettoyage des informations")


# ─────────────────────────────────────────────────────────────────────
# 3 ter : actions automatiques dangereuses (toujours, à chaque enregistrement)
# ─────────────────────────────────────────────────────────────────────
# L'éditeur n'exécute jamais les scripts d'un PDF. Mais le fichier enregistré peut être
# rouvert dans un autre lecteur : on retire donc ce qui n'a aucun usage légitime.
#   - partout : lancer un programme ou ouvrir un fichier (/Launch), importer des données
#     (/ImportData) ;
#   - quand l'action part toute seule (ouverture du document ou d'une page, fermeture,
#     impression, enregistrement, apparition d'un champ) : aussi les scripts, l'ouverture
#     d'une adresse, l'envoi de données, l'ouverture d'un autre fichier ;
#   - les scripts généraux du document, sauf dans un formulaire (ils servent souvent aux
#     calculs de ses champs).
# Sont gardés : les scripts des champs (calcul d'un total, format d'une date, vérification),
# les liens et boutons que l'utilisateur choisit de cliquer, l'ouverture sur une page donnée.
ACTIONS_TOUJOURS = {"/Launch", "/ImportData"}
ACTIONS_AUTOMATIQUES = ACTIONS_TOUJOURS | {"/JavaScript", "/URI", "/SubmitForm", "/GoToR", "/GoToE",
                                           "/Rendition", "/RichMediaExecute"}
DECLENCHEURS_AUTO_ANNOT = {"/PO", "/PC", "/PV", "/PI"}      # apparition / disparition d'une page ou d'un champ
_REF = re.compile(r"^\d+ \d+ R$")


def _type_dict(d):
    t = d.get("/Type")
    if t == "/Catalog":
        return "catalogue"
    if t == "/Page":
        return "page"
    if "/Subtype" in d or t == "/Annot":
        return "annotation"
    return "autre"


def neutralize_actions(src_pdf, dst_pdf):
    """Écrit dst_pdf sans les actions dangereuses décrites plus haut. Renvoie le nombre
    d'éléments retirés (0 : dst_pdf est une simple copie). Lève RuntimeError si le PDF
    ne peut pas être lu ou réécrit."""
    res = run_qpdf(["--json=2", "--json-stream-data=none", src_pdf])
    if res.returncode not in (0, 3):
        raise RuntimeError("lecture du PDF impossible : " + res.stderr.strip()[-200:])
    objs = json.loads(res.stdout)["qpdf"][1]
    root_ref = objs.get("trailer", {}).get("value", {}).get("/Root")
    modifies = {}                       # clé d'objet → nouvelle valeur (dictionnaire)
    compte = [0]

    def lire(cle):
        """Valeur actuelle d'un objet (copie, ou version déjà modifiée)."""
        if cle in modifies:
            return modifies[cle]
        o = objs.get(cle) or {}
        if isinstance(o.get("value"), dict):
            return json.loads(json.dumps(o["value"]))
        if isinstance(o.get("stream"), dict) and isinstance(o["stream"].get("dict"), dict):
            return json.loads(json.dumps(o["stream"]["dict"]))
        return None

    def garder_action(valeur, auto, vus):
        """True si l'action (dictionnaire, référence ou liste) peut rester ; nettoie aussi
        sa suite (/Next), qui peut cacher une action dangereuse derrière une action anodine."""
        if isinstance(valeur, list):
            reste = [v for v in valeur if garder_action(v, auto, vus)]
            compte[0] += len(valeur) - len(reste)
            valeur[:] = reste
            return True
        cle, d = None, valeur
        if isinstance(valeur, str) and _REF.match(valeur):
            cle = "obj:" + valeur
            if cle in vus:
                return True
            vus.add(cle)
            d = lire(cle)
        if not isinstance(d, dict):
            return True
        if d.get("/S") in (ACTIONS_AUTOMATIQUES if auto else ACTIONS_TOUJOURS):
            return False
        if "/Next" in d:
            n0 = compte[0]
            if not garder_action(d["/Next"], auto, vus):
                del d["/Next"]
                compte[0] += 1
            elif isinstance(d["/Next"], list) and not d["/Next"]:
                del d["/Next"]
            if cle and compte[0] != n0:
                modifies[cle] = d
        return True

    def nettoyer(d, contexte, vus):
        """Nettoie un dictionnaire (et ceux écrits directement dedans). True s'il a changé."""
        avant = compte[0]
        if "/A" in d and not garder_action(d["/A"], False, vus):
            del d["/A"]
            compte[0] += 1
        if contexte == "catalogue" and "/OpenAction" in d and not isinstance(d["/OpenAction"], list):
            if not garder_action(d["/OpenAction"], True, vus):
                del d["/OpenAction"]
                compte[0] += 1
        aa_val, aa_cle = d.get("/AA"), None
        if isinstance(aa_val, str) and _REF.match(aa_val):
            aa_cle = "obj:" + aa_val
            aa_val = lire(aa_cle)
        if isinstance(aa_val, dict):
            n0 = compte[0]
            for declencheur in list(aa_val):
                auto = contexte in ("catalogue", "page") or declencheur in DECLENCHEURS_AUTO_ANNOT
                if not garder_action(aa_val[declencheur], auto, vus):
                    del aa_val[declencheur]
                    compte[0] += 1
            if compte[0] != n0:
                if aa_cle:
                    modifies[aa_cle] = aa_val
                elif aa_val:
                    d["/AA"] = aa_val
                else:
                    del d["/AA"]
        for k, v in list(d.items()):            # dictionnaires écrits directement à l'intérieur
            if k in ("/A", "/AA", "/OpenAction", "/Next", "/Parent", "/P"):
                continue
            for e in (v if isinstance(v, list) else [v]):
                if isinstance(e, dict):
                    nettoyer(e, _type_dict(e), vus)
        return compte[0] != avant

    for cle in list(objs):
        if cle.startswith("obj:"):
            d = lire(cle)
            if isinstance(d, dict) and nettoyer(d, _type_dict(d), set()):
                modifies[cle] = d

    # scripts généraux du document : gardés seulement dans un formulaire
    if root_ref:
        rcle = "obj:" + root_ref
        cat = lire(rcle) or {}
        acro = cat.get("/AcroForm")
        if isinstance(acro, str) and _REF.match(acro):
            acro = lire("obj:" + acro)
        champs = acro.get("/Fields") if isinstance(acro, dict) else None
        if isinstance(champs, str) and _REF.match(champs):
            champs = (objs.get("obj:" + champs) or {}).get("value")
        noms, ncle = cat.get("/Names"), None
        if isinstance(noms, str) and _REF.match(noms):
            ncle = "obj:" + noms
            noms = lire(ncle)
        if not champs and isinstance(noms, dict) and "/JavaScript" in noms:
            del noms["/JavaScript"]
            compte[0] += 1
            if ncle:
                modifies[ncle] = noms
            else:
                cat["/Names"] = noms
                modifies[rcle] = cat

    if not compte[0]:
        shutil.copyfile(src_pdf, dst_pdf)
        return 0
    maj = {}
    for cle, valeur in modifies.items():
        o = objs.get(cle) or {}
        maj[cle] = {"stream": {"dict": valeur}} if "stream" in o else {"value": valeur}
    _appliquer(src_pdf, dst_pdf, maj, "retrait des actions automatiques")
    return compte[0]


# ─────────────────────────────────────────────────────────────────────
# 3 quater : signets (le sommaire affiché à côté du document) et liens internes
# ─────────────────────────────────────────────────────────────────────
# Les signets appartiennent au document, pas aux pages : l'assemblage page par page les laisse de côté. Il en va de même pour
# la table des destinations (« #chapitre-2 » mène page 15), sans laquelle les liens d'une page de sommaire ne mènent nulle part.
# On les relit dans chaque PDF d'origine, puis on les recrée vers les pages du fichier final.
def lire_signets(pdf_path):
    """Signets d'un PDF, tels que qpdf les décrit (titre, page, position, sous-signets). Liste vide s'il n'y en a pas."""
    res = run_qpdf(["--json=2", "--json-key=outlines", pdf_path])
    if res.returncode not in (0, 3):
        raise RuntimeError("lecture des signets impossible : " + res.stderr.strip()[-200:])
    return json.loads(res.stdout).get("outlines") or []


def signets_du_document(provenance, lire=lire_signets):
    """Signets à écrire dans le document assemblé. provenance : pour chaque page finale, None ou (PDF d'origine, numéro de page).
    Renvoie une liste de {titre, page, vers, ouvert, enfants} ; page = position dans le document final (à partir de 0).
    Un signet suit sa page. Si elle a été retirée, il disparaît, sauf s'il garde des sous-signets : il mène alors au premier."""
    arrivee, sources = {}, []
    for i, origine in enumerate(provenance):
        if origine:
            arrivee.setdefault(tuple(origine), i)          # page présente en double : le signet mène à la première
            if origine[0] not in sources:
                sources.append(origine[0])

    def position(vers):
        """Endroit précis de la page (« /XYZ », gauche, haut, zoom…), sans la page elle-même ; None s'il n'est pas lisible."""
        simple = isinstance(vers, list) and len(vers) > 1 and all(v is None or isinstance(v, (int, float)) for v in vers[2:])
        return vers[1:] if simple and str(vers[1]).startswith("/") else None

    def garder(noeuds, source, deplace):
        gardes = []
        for n in noeuds:
            enfants = garder(n.get("kids") or [], source, deplace)
            page, vers = arrivee.get((source, n.get("destpageposfrom1"))), n.get("dest")
            if page is None and not enfants:
                continue
            if page is None:
                page, vers = enfants[0]["page"], None
            gardes.append({"titre": n.get("title") or "", "page": page, "vers": position(vers),
                           "ouvert": bool(n.get("open")), "enfants": enfants})
        return sorted(gardes, key=lambda g: g["page"]) if deplace else gardes

    signets = []
    for source in sources:
        ordre = [arrivee[cle] for cle in sorted(c for c in arrivee if c[0] == source)]
        signets += garder(lire(source), source, ordre != sorted(ordre))
    return signets


def destinations_nommees(pdf_path):
    """Table des destinations d'un PDF : {nom: (numéro de page, position dans la page)}."""
    _entete, objs, pages = _objets_et_pages(pdf_path)
    numero = {ref: i + 1 for i, ref in enumerate(pages)}

    def lire(valeur):
        for _ in range(20):                                # suit les renvois d'un objet à l'autre
            if not (isinstance(valeur, str) and "obj:" + valeur in objs):
                return valeur
            valeur = objs["obj:" + valeur].get("value")
        return None

    table = {}

    def noter(nom, valeur):
        valeur = lire(valeur)
        if isinstance(valeur, dict):
            valeur = lire(valeur.get("/D"))
        if isinstance(valeur, list) and len(valeur) > 1 and valeur[0] in numero:
            table.setdefault(nom, (numero[valeur[0]], valeur[1:]))

    catalogue = lire(objs["trailer"]["value"]["/Root"]) or {}
    for nom, valeur in (lire(catalogue.get("/Dests")) or {}).items():       # ancienne forme : un simple dictionnaire
        noter(nom, valeur)
    a_lire, vus = [(lire(catalogue.get("/Names")) or {}).get("/Dests")], set()      # forme courante : un arbre de noms
    while a_lire:
        ref = a_lire.pop()
        if isinstance(ref, str):
            if ref in vus:
                continue
            vus.add(ref)
        noeud = lire(ref) or {}
        a_lire += lire(noeud.get("/Kids")) or []
        noms = lire(noeud.get("/Names")) or []
        for nom, valeur in zip(noms[::2], noms[1::2]):
            noter(nom, valeur)
    return table


def relier_liens(src_pdf, dst_pdf, provenance):
    """Fait mener les liens internes « par nom » directement à leur page dans le document assemblé (provenance : voir
    signets_du_document). Renvoie le nombre de liens rétablis ; 0 : rien à faire, dst_pdf n'est pas créé."""
    _entete, objs, pages = _objets_et_pages(src_pdf)
    arrivee, tables, maj, faits = {}, {}, {}, 0
    for i, origine in enumerate(provenance):
        if origine:
            arrivee.setdefault(tuple(origine), i)

    def vers_page(nom, source):
        if source not in tables:
            tables[source] = destinations_nommees(source)
        page, position = tables[source].get(nom, (None, None))
        cible = arrivee.get((source, page))
        return None if cible is None else [pages[cible]] + position

    def relier(lien, source):
        """Le lien corrigé, ou None s'il n'y a rien à changer."""
        action = lien.get("/A")
        if isinstance(action, str):
            action = (objs.get("obj:" + action) or {}).get("value")
        nom = lien.get("/Dest")
        if nom is None and isinstance(action, dict) and action.get("/S") == "/GoTo":
            nom = action.get("/D")
        vers = vers_page(nom, source) if lien.get("/Subtype") == "/Link" and isinstance(nom, str) else None
        return None if vers is None else dict({k: v for k, v in lien.items() if k != "/A"}, **{"/Dest": vers})

    for ref, origine in zip(pages, provenance):
        page = objs["obj:" + ref]["value"]
        annots, porteur = page.get("/Annots"), None
        if isinstance(annots, str):
            porteur, annots = annots, (objs.get("obj:" + annots) or {}).get("value")
        if not origine or not isinstance(annots, list):
            continue
        dans_la_page = list(annots)
        for k, a in enumerate(annots):
            lien = (objs.get("obj:" + a) or {}).get("value") if isinstance(a, str) else a
            nouveau = relier(lien, origine[0]) if isinstance(lien, dict) else None
            if nouveau is None:
                continue
            faits += 1
            if isinstance(a, str):
                maj["obj:" + a] = {"value": nouveau}
            else:
                dans_la_page[k] = nouveau
        if dans_la_page != annots:
            cle, valeur = ("obj:" + porteur, dans_la_page) if porteur else ("obj:" + ref, dict(page, **{"/Annots": dans_la_page}))
            maj[cle] = {"value": valeur}
    if maj:
        _appliquer(src_pdf, dst_pdf, maj, "rétablissement des liens")
    return faits


def ecrire_signets(src_pdf, dst_pdf, signets, pages_refaites=()):
    """Écrit les signets dans une copie du PDF. pages_refaites : pages dont le contenu a changé de place (image, format A4) ;
    leurs signets mènent en haut de la page. Lève RuntimeError en cas d'échec."""
    entete, objs, pages = _objets_et_pages(src_pdf)
    refaites, libre, maj = set(pages_refaites), entete["maxobjectid"], {}

    def haut(page):
        """Bord haut de la page (la taille peut être notée une seule fois, plus haut dans l'arbre des pages)."""
        ref = page
        for _ in range(50):
            noeud = (objs.get("obj:" + str(ref)) or {}).get("value") or {}
            boite = noeud.get("/MediaBox")
            if isinstance(boite, str):
                boite = (objs.get("obj:" + boite) or {}).get("value")
            if isinstance(boite, list) and len(boite) == 4:
                return max(boite[1], boite[3])
            ref = noeud.get("/Parent")
        return 842

    def nouveau():
        nonlocal libre
        libre += 1
        return f"{libre} 0 R"

    def poser(freres, parent):
        """Écrit une liste de signets de même niveau ; renvoie (premier, dernier, nombre de signets visibles)."""
        refs, visibles = [nouveau() for _ in freres], len(freres)
        for i, s in enumerate(freres):
            page = pages[s["page"]]
            vers = s["vers"] if s["vers"] and s["page"] not in refaites else ["/XYZ", None, haut(page), None]
            d = {"/Title": "u:" + s["titre"], "/Parent": parent, "/Dest": [page] + list(vers)}
            if i:
                d["/Prev"] = refs[i - 1]
            if i + 1 < len(refs):
                d["/Next"] = refs[i + 1]
            if s["enfants"]:
                d["/First"], d["/Last"], n = poser(s["enfants"], refs[i])
                d["/Count"] = n if s["ouvert"] else -n
                visibles += n if s["ouvert"] else 0
            maj["obj:" + refs[i]] = {"value": d}
        return refs[0], refs[-1], visibles

    racine = nouveau()
    premier, dernier, n = poser(signets, racine)
    maj["obj:" + racine] = {"value": {"/Type": "/Outlines", "/First": premier, "/Last": dernier, "/Count": n}}
    cle = "obj:" + objs["trailer"]["value"]["/Root"]
    maj[cle] = {"value": dict(objs[cle]["value"], **{"/Outlines": racine})}
    _appliquer(src_pdf, dst_pdf, maj, "écriture des signets")


# ─────────────────────────────────────────────────────────────────────
# 3 bis : retirer un filigrane déjà présent dans le document
# ─────────────────────────────────────────────────────────────────────
# Ne fonctionne que sur un filigrane « propre », resté un élément séparé du PDF :
#   - un bloc de contenu marqué « Artifact / Watermark » (norme PDF, Acrobat…) ;
#   - un bloc ou une image placés dans un calque (OCG) nommé « Filigrane »,
#     « Watermark »… ;
#   - une annotation de type Watermark.
# Un filigrane incrusté dans l'image d'un scan, ou un simple texte posé comme
# le reste de la page, ne peut pas être retiré de façon fiable : rien n'est
# alors modifié (le nombre de filigranes retirés est 0).
WM_NAME_RE = re.compile(r"filigrane|watermark|wasserzeichen|marca de agua|filigrana", re.I)
_PDF_WS = b" \t\r\n\x0c\x00"
_PDF_DELIM = b"()<>[]{}/%"
_PDF_NUMBER = re.compile(rb"^[+-]?(?:\d+\.?\d*|\.\d+)$")
_INLINE_IMAGE_END = re.compile(rb"\sEI(?=[\s]|$)")


def _pdf_tokens(data):
    """Découpe grossièrement un flux de contenu PDF : (début, fin, genre) pour chaque
    élément, genre valant « op » (mot : opérateur, nombre…), « name », « str » ou la
    ponctuation elle-même. Les images en ligne (BI … EI) sont sautées."""
    i, n = 0, len(data)
    while i < n:
        c = data[i:i + 1]
        if c in _PDF_WS:
            i += 1
            continue
        start = i
        if c == b"%":
            while i < n and data[i] not in b"\r\n":
                i += 1
            continue
        if c == b"(":
            depth, i = 1, i + 1
            while i < n and depth:
                ch = data[i]
                if ch == 0x5C:
                    i += 2
                    continue
                depth += (ch == 0x28) - (ch == 0x29)
                i += 1
            yield start, i, "str"
            continue
        if c == b"<":
            if data[i:i + 2] == b"<<":
                i += 2
                yield start, i, "<<"
            else:
                j = data.find(b">", i + 1)
                i = n if j < 0 else j + 1
                yield start, i, "str"
            continue
        if c == b">":
            if data[i:i + 2] == b">>":
                i += 2
                yield start, i, ">>"
            else:
                i += 1
            continue
        if c in b"[]{}":
            i += 1
            yield start, i, c.decode()
            continue
        if c == b"/":
            i += 1
            while i < n and data[i:i + 1] not in _PDF_WS and data[i:i + 1] not in _PDF_DELIM:
                i += 1
            yield start, i, "name"
            continue
        while i < n and data[i:i + 1] not in _PDF_WS and data[i:i + 1] not in _PDF_DELIM:
            i += 1
        if data[start:i] == b"BI":                       # image en ligne : on saute jusqu'à EI
            m = _INLINE_IMAGE_END.search(data, i)
            i = m.end() if m else n
            continue
        yield start, i, "op"


def _strip_watermark_blocks(data, wm_props, wm_xobjects, blocs=True):
    """Retire d'un flux de contenu les blocs de filigrane (blocs=False : seulement les objets nommés). wm_props / wm_xobjects : noms
    (avec « / ») de propriétés de calque et d'objets image/formulaire appartenant à un
    calque de filigrane. Renvoie (nouveau flux, nombre de blocs retirés)."""
    ranges, stack, operand_start = [], [], None
    for start, end, kind in _pdf_tokens(data):
        word = data[start:end]
        if kind != "op" or _PDF_NUMBER.match(word) or word in (b"true", b"false", b"null"):
            if operand_start is None:       # opérande (nombre, nom, chaîne, tableau...) : début de l'instruction
                operand_start = start
            continue
        if word in (b"BDC", b"BMC"):
            first = operand_start if operand_start is not None else start
            statement = data[first:end]
            is_wm = False
            if word == b"BDC":
                if blocs and statement.startswith(b"/Artifact") and re.search(rb"/Subtype\s*/Watermark", statement):
                    is_wm = True
                m = re.match(rb"/OC\s*(/[^\s/<>\[\]()]+)\s*BDC", statement)
                if m and m.group(1).decode("latin-1") in wm_props:
                    is_wm = True
            inherited = bool(stack and stack[-1][1])
            stack.append((first, is_wm or inherited))
        elif word == b"EMC":
            if stack:
                first, flagged = stack.pop()
                if flagged and not (stack and stack[-1][1]):
                    ranges.append((first, end))
        elif word == b"Do" and operand_start is not None and not (stack and stack[-1][1]):
            if data[operand_start:start].strip().decode("latin-1") in wm_xobjects:
                ranges.append((operand_start, end))
        operand_start = None
    if not ranges:
        return data, 0
    out, pos = bytearray(), 0
    for first, last in ranges:
        out += data[pos:first] + b"\n"
        pos = last
    out += data[pos:]
    return bytes(out), len(ranges)


# Début exact du calque des numéros posé par apply_marks : les en-têtes et pieds de page des autres logiciels s'écrivent autrement.
_NOS_NUMEROS = re.compile(rb"/Artifact <</Type /Pagination /Subtype /(Header|Footer)>> BDC\s")


def remove_page_numbers(src_pdf, dst_pdf):
    """Retire les numéros de page posés par l'éditeur. Même fonctionnement que remove_watermarks."""
    return remove_watermarks(src_pdf, dst_pdf, numeros=True)


def remove_watermarks(src_pdf, dst_pdf, numeros=False):
    """Retire les filigranes « propres » (voir plus haut) de src_pdf (numeros=True : les numéros de l'éditeur), écrit dst_pdf.
    Renvoie le nombre d'éléments retirés ; si c'est 0, dst_pdf n'est PAS créé.
    Lève RuntimeError (message en français) si le PDF ne peut pas être lu."""
    res = run_qpdf(["--json=2", "--json-stream-data=none", src_pdf])
    if res.returncode not in (0, 3):
        raise RuntimeError("lecture du PDF impossible : " + res.stderr.strip()[-200:])
    objs = json.loads(res.stdout)["qpdf"][1]

    def body(ref):
        """Contenu d'un objet indirect (« 5 0 R ») : sa valeur, ou le dictionnaire d'un flux."""
        obj = objs.get("obj:" + ref) if isinstance(ref, str) else None
        if not obj:
            return None
        return obj["value"] if "value" in obj else obj.get("stream", {}).get("dict")

    def deref(value):
        return body(value) if isinstance(value, str) and value.endswith(" R") else value

    def text(value):
        return value[2:] if isinstance(value, str) and value[:2] in ("u:", "b:") else ""

    def load_streams(refs):
        """{référence: (dictionnaire, données décodées)} pour ces flux."""
        if not refs:
            return {}
        res = run_qpdf(["--json=2", "--json-stream-data=inline"]
                       + ["--json-object=" + r.split()[0] for r in refs] + [src_pdf])
        if res.returncode not in (0, 3):
            raise RuntimeError("lecture des pages impossible : " + res.stderr.strip()[-200:])
        full = json.loads(res.stdout)["qpdf"][1]
        loaded = {}
        for ref in refs:
            stream = full.get("obj:" + ref, {}).get("stream")
            if stream and "data" in stream:
                loaded[ref] = (stream.get("dict", {}), base64.b64decode(stream["data"]))
        return loaded

    # calques « filigrane »
    wm_layers = set()
    for key, obj in ({} if numeros else objs).items():
        val = obj.get("value") if isinstance(obj, dict) else None
        if isinstance(val, dict) and val.get("/Type") == "/OCG" and WM_NAME_RE.search(text(val.get("/Name"))):
            wm_layers.add(key[4:])
    for key, obj in objs.items():          # groupes d'appartenance dont tous les calques sont des filigranes
        val = obj.get("value") if isinstance(obj, dict) else None
        if isinstance(val, dict) and val.get("/Type") == "/OCMD":
            members = deref(val.get("/OCGs"))
            members = members if isinstance(members, list) else [val.get("/OCGs")]
            if members and all(m in wm_layers for m in members):
                wm_layers.add(key[4:])

    def inherited(page, name):
        node = page
        for _ in range(30):
            if name in node:
                return deref(node[name])
            node = deref(node.get("/Parent"))
            if not isinstance(node, dict):
                return None
        return None

    def xobjects_of(resources):
        return deref((resources or {}).get("/XObject")) or {}

    # pages, puis tous les formulaires (XObject « Form ») qu'elles utilisent, de proche en proche :
    # un PDF déjà retravaillé (calques superposés) range le contenu dans des formulaires imbriqués
    pages = [(key[4:], obj["value"]) for key, obj in objs.items()
             if isinstance(obj, dict) and isinstance(obj.get("value"), dict) and obj["value"].get("/Type") == "/Page"]
    forms, queue = {}, []                       # forms : référence -> ressources du formulaire
    def note_forms(resources):
        for ref in xobjects_of(resources).values():
            dic = body(ref)
            if ref not in forms and isinstance(dic, dict) and dic.get("/Subtype") == "/Form":
                forms[ref] = deref(dic.get("/Resources")) or {}
                queue.append(ref)
    for _key, page in pages:
        note_forms(inherited(page, "/Resources"))
    while queue:
        note_forms(forms[queue.pop()])
    form_data = load_streams(list(forms))
    # formulaire dont tout le contenu est un bloc « Watermark » : ainsi sont posés les calques
    # de l'éditeur et de plusieurs autres logiciels
    wm_forms = set()
    for ref, (_dic, data) in form_data.items():
        head = data[:300].lstrip()
        if numeros:
            if _NOS_NUMEROS.match(head):
                wm_forms.add(ref)
        elif head.startswith(b"/Artifact") and re.search(rb"/Subtype\s*/Watermark", head[:150]):
            wm_forms.add(ref)
    # formulaire déclaré comme filigrane dans ses informations : /PieceInfo << /ADBE_CompoundType << /Private /Watermark… >> >>
    for ref in ([] if numeros else forms):
        dic = body(ref)
        piece = deref(dic.get("/PieceInfo")) if isinstance(dic, dict) else None
        compound = deref(piece.get("/ADBE_CompoundType")) if isinstance(piece, dict) else None
        if isinstance(compound, dict) and WM_NAME_RE.search(str(compound.get("/Private", ""))):
            wm_forms.add(ref)

    def names_to_remove(resources):
        """(propriétés de calque, objets) à retirer d'un contenu, d'après ses ressources."""
        props = deref((resources or {}).get("/Properties")) or {}
        xobjs = xobjects_of(resources)
        return ({name for name, ref in props.items() if ref in wm_layers},
                {name for name, ref in xobjs.items()
                 if ref in wm_forms or (isinstance(body(ref), dict) and body(ref).get("/OC") in wm_layers)})

    updates, stream_names, count = {}, {}, 0
    def register(ref, resources):
        wm_props, wm_xobjects = names_to_remove(resources)
        known = stream_names.setdefault(ref, [set(), set()])
        known[0] |= wm_props
        known[1] |= wm_xobjects

    for key, page in pages:
        resources = inherited(page, "/Resources")
        contents = deref(page.get("/Contents"))
        for ref in (contents if isinstance(contents, list) else [page.get("/Contents")]):
            if isinstance(ref, str) and ref.endswith(" R"):
                register(ref, resources)
        # annotations « Watermark »
        annots_ref = page.get("/Annots")
        annots = deref(annots_ref)
        if isinstance(annots, list) and not numeros:
            kept = []
            for ref in annots:
                annot = body(ref) if isinstance(ref, str) else None
                if isinstance(annot, dict) and (annot.get("/Subtype") == "/Watermark"
                                                or annot.get("/OC") in wm_layers):
                    count += 1
                else:
                    kept.append(ref)
            if len(kept) != len(annots):
                if isinstance(annots_ref, str):
                    updates[annots_ref] = {"value": kept}
                else:
                    new_page = dict(updates.get(key, {}).get("value", page))
                    new_page["/Annots"] = kept
                    updates[key] = {"value": new_page}
    for ref, resources in forms.items():            # contenu des formulaires (sauf ceux qui sont déjà un filigrane entier)
        if ref not in wm_forms:
            register(ref, resources)

    # flux de contenu : on ne relit (avec leurs données) que ceux qui restent à lire
    loaded = dict(form_data)
    loaded.update(load_streams([ref for ref in stream_names if ref not in loaded]))
    for ref, (wm_props, wm_xobjects) in stream_names.items():
        if ref not in loaded:
            continue
        dic, data = loaded[ref]
        if b"BDC" not in data and b"Do" not in data:
            continue
        new_data, removed = _strip_watermark_blocks(data, wm_props, wm_xobjects, blocs=not numeros)
        if removed:
            count += removed
            updates[ref] = {"stream": {"dict": dic, "data": base64.b64encode(new_data).decode("ascii")}}
    if not count:
        return 0
    update = {"qpdf": [{"jsonversion": 2, "pushedinheritedpageresources": False, "calledgetallpages": False},
                       {"obj:" + ref: value for ref, value in updates.items()}]}
    json_path = dst_pdf + ".maj.json"
    try:
        with open(json_path, "w", encoding="utf-8") as fh:
            json.dump(update, fh)
        res = run_qpdf(["--update-from-json=" + json_path, src_pdf, dst_pdf])
    finally:
        try:
            os.remove(json_path)
        except OSError:
            pass
    if res.returncode not in (0, 3) or not os.path.isfile(dst_pdf):
        raise RuntimeError("retrait du filigrane impossible : " + res.stderr.strip()[-200:])
    return count


# ─────────────────────────────────────────────────────────────────────
# 4 : mot de passe et droits
# ─────────────────────────────────────────────────────────────────────
def password_problem(password):
    """Message d'erreur si ce mot de passe ne peut pas être utilisé, sinon None.
    (qpdf prendrait un mot de passe commençant par « - » pour une option.)"""
    if not password:
        return "Le mot de passe est vide."
    if password.startswith("-"):
        return "Le mot de passe ne peut pas commencer par un tiret « - »."
    if "\n" in password or "\r" in password:
        return "Le mot de passe ne peut pas contenir de retour à la ligne."
    return None


def encrypt(src_pdf, dst_pdf, password, lock_print=False, lock_copy=False, lock_edit=False):
    """Chiffre en AES 256 bits : « password » est demandé à l'ouverture. Les
    interdictions (impression, copie du texte, modification) reposent sur un
    mot de passe propriétaire aléatoire, non conservé : elles restent une
    protection faible, certains logiciels les ignorent. Lève RuntimeError."""
    problem = password_problem(password)
    if problem:
        raise RuntimeError(problem)
    restricted = lock_print or lock_copy or lock_edit
    owner = secrets.token_urlsafe(24) if restricted else password
    args = ["--encrypt", password, owner, "256"]
    if lock_print:
        args.append("--print=none")
    if lock_copy:
        args.append("--extract=n")
    if lock_edit:
        args += ["--modify=none", "--annotate=n", "--assemble=n", "--form=n"]
    args += ["--", src_pdf, dst_pdf]
    res = run_qpdf(args)
    if res.returncode not in (0, 3) or not os.path.isfile(dst_pdf):
        raise RuntimeError("chiffrement impossible : " + res.stderr.strip()[-200:])


def needs_password(pdf_path):
    """Vrai si le PDF ne s'ouvre pas sans mot de passe d'ouverture."""
    res = run_qpdf(["--requires-password", pdf_path], timeout=30)
    return res.returncode == 0


# ─────────────────────────────────────────────────────────────────────
# Résumé affiché dans l'éditeur
# ─────────────────────────────────────────────────────────────────────
def count_finish(numbering, watermark, remove_watermark=False):
    """Nombre de finitions actives (pour « Finitions (2) » sur le bouton)."""
    return (int(bool(numbering)) + int(bool(watermark and watermark.get("text", "").strip()))
            + int(bool(remove_watermark)))


def count_security(sec):
    """Nombre de protections actives (pour « Sécurité (1) » sur le bouton)."""
    if not sec:
        return 0
    return int(bool(sec.get("clean_info"))) + int(bool(sec.get("password")))
