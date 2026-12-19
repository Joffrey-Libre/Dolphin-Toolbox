#!/usr/bin/env python3
"""Impression de l'éditeur PDF : volet d'impression, couleurs plus proches de l'original, adresse de l'imprimante.

 - Les imprimantes « vraies » (files installées dans CUPS) sont séparées des doublons que le réseau annonce tout seul ;
   les noms sont rendus lisibles (« Smart Tank 7300 — réseau »).
 - Couleurs plus proches de l'original : une correction légère / moyenne / forte appliquée à l'image envoyée à
   l'imprimante (jamais au PDF), réglée à l'origine sur une comparaison écran/papier d'une imprimante jet d'encre.
 - Adresse : une imprimante HP en réseau dont l'adresse a changé est retrouvée sur le réseau par son modèle, et la file
   d'impression est mise à jour APRÈS confirmation, avec les droits de l'administrateur demandés par le système (pkexec).
Les fonctions sans fenêtre n'utilisent pas Qt : elles se testent seules.
"""
import json
import os
import re
import shutil
import socket
import subprocess

try:
    from i18n import tr as _tr
except ImportError:
    def _tr(x):
        return x

CONFIG_FILE = os.path.expanduser("~/.config/dolphin-scripts/impression.json")
ADDR_BACKUP_FILE = os.path.expanduser("~/.config/dolphin-scripts/imprimante-ancienne-adresse.json")

QUALITY_LEVELS = [("normal", "Normale"), ("draft", "Brouillon (rapide, économise l'encre)"), ("high", "Haute (plus lente, meilleur rendu)")]
_QUALITY_IPP = {"draft": "3", "normal": "4", "high": "5"}
LOG_FILE = os.path.expanduser("~/.config/dolphin-scripts/impression.log")


def log(text):
    """Trace de la dernière impression (pour comprendre un échec) ; sans conséquence si le fichier est illisible."""
    try:
        os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
        import datetime
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S}  {text}\n")
    except OSError:
        pass


def parse_lpoptions(text):
    """Sortie de « lpoptions -l » -> {option: (choix, choix par défaut)}."""
    res = {}
    for line in text.splitlines():
        m = re.match(r"([A-Za-z0-9_.-]+)(?:/[^:]*)?:\s*(.*)$", line.strip())
        if not m:
            continue
        choices, default = [], ""
        for tok in m.group(2).split():
            if tok.startswith("*"):
                tok = tok[1:]
                default = tok
            choices.append(tok)
        res[m.group(1)] = (choices, default)
    return res


_OPTIONS_CACHE = {}


def queue_options(name):
    """Options du pilote d'une file ({} si elle ne répond pas), lues une seule fois."""
    if name not in _OPTIONS_CACHE:
        code, out = _run(["lpoptions", "-p", name, "-l"], timeout=4)
        if code != 0:
            return {}
        _OPTIONS_CACHE[name] = parse_lpoptions(out)
    return _OPTIONS_CACHE[name]


def borderless_size(opts):
    """Format sans bordure proposé par le pilote pour le format A4 (« A4.FB », « A4.Borderless »…), ou ""."""
    choices, default = opts.get("PageSize", ([], ""))
    base = (default or "A4").split(".")[0]
    for suffix in (".FB", ".Borderless"):
        if base + suffix in choices:
            return base + suffix
    return ""


def media_for_borderless(opts):
    """Type de papier que le pilote exige pour le sans-bordure (HP : « Glossy »), ou "" s'il n'en propose pas."""
    choices = opts.get("MediaType", ([], ""))[0]
    for name in ("Glossy", "PhotographicGlossy"):
        if name in choices:
            return name
    return ""


def render_preview(pix, fill, borderless=False, size=(200, 283), frame=(10_000, 10_000)):
    """Aperçu d'une feuille A4 : « Page entière » (bandes blanches) ou « Remplir la page » (ce qui sera rogné est grisé ;
    sans impression sans bordure, une fine bande estimée à 3 mm montre la marge physique de l'imprimante)."""
    from PyQt6.QtCore import QRectF, Qt
    from PyQt6.QtGui import QPixmap, QTransform
    sw, sh = size
    if pix.width() > pix.height():                                   # même rotation que l'impression
        pix = pix.transformed(QTransform().rotate(90), Qt.TransformationMode.SmoothTransformation)
    pw, ph = pix.width(), pix.height()
    ratio = max(sw / pw, sh / ph) if fill else min(sw / pw, sh / ph)
    dw, dh = pw * ratio, ph * ratio
    cw, ch = int(max(sw, dw)) + 2, int(max(sh, dh)) + 2
    out = QPixmap(cw, ch)
    out.fill(QColor(235, 235, 235))
    pt = QPainter(out)
    pt.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    sx, sy = (cw - sw) / 2, (ch - sh) / 2
    pt.fillRect(QRectF(sx, sy, sw, sh), QColor("white"))
    if ratio < 0.7:                                                  # réduction nette (le texte reste lisible)
        pix = pix.scaled(int(round(dw)), int(round(dh)), Qt.AspectRatioMode.IgnoreAspectRatio,
                         Qt.TransformationMode.SmoothTransformation)
    pt.drawPixmap(QRectF((cw - dw) / 2, (ch - dh) / 2, dw, dh), pix, QRectF(pix.rect()))
    if fill:
        shade = QColor(60, 60, 60, 150)                              # le rogné : tout ce qui dépasse de la feuille
        pt.fillRect(QRectF(0, 0, cw, sy), shade)
        pt.fillRect(QRectF(0, sy + sh, cw, ch - sy - sh), shade)
        pt.fillRect(QRectF(0, sy, sx, sh), shade)
        pt.fillRect(QRectF(sx + sw, sy, cw - sx - sw, sh), shade)
        if not borderless:
            m = sw * 3 / 210
            pt.fillRect(QRectF(sx, sy, sw, m), QColor(255, 255, 255, 235))
            pt.fillRect(QRectF(sx, sy + sh - m, sw, m), QColor(255, 255, 255, 235))
            pt.fillRect(QRectF(sx, sy + m, m, sh - 2 * m), QColor(255, 255, 255, 235))
            pt.fillRect(QRectF(sx + sw - m, sy + m, m, sh - 2 * m), QColor(255, 255, 255, 235))
    pt.setPen(QColor(90, 90, 90))
    pt.drawRect(QRectF(sx, sy, sw, sh))
    pt.end()
    if out.width() > frame[0] or out.height() > frame[1]:             # une page très large : tout doit rester visible
        out = out.scaled(frame[0], frame[1], Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
    return out


def quality_choice(opts, quality):
    """Réglage « Qualité » propre au pilote (OutputMode : Photo / Best / Draft…), ou "" s'il n'en a pas."""
    choices = opts.get("OutputMode", ([], ""))[0]
    wanted = {"high": ("Photo", "Best", "High"), "draft": ("Draft", "Fast", "FastDraft", "Economode")}.get(quality, ())
    for w in wanted:
        if w in choices:
            return w
    return ""


def borderless_note(queue, duplex, fit):
    """Phrase d'information pour le volet : sans bordure possible ou non (vide si rien à dire)."""
    if fit != "fill":
        return ""
    size = borderless_size(queue_options(queue)) if queue else ""
    if not size:
        return ("Cette imprimante ne propose pas l'impression sans bordure : une fine marge blanche physique peut rester.")
    if duplex != "none":
        return ("Le recto-verso empêche l'impression sans bordure (le pilote impose de plus grandes marges). "
                "Choisissez « Non (une face) » pour une page pleine, une feuille par face.")
    return ("Impression sans bordure demandée au pilote (" + size + ") : la page couvrira toute la feuille. "
            "Le pilote impose pour cela un type de papier brillant : impression plus lente, plus d'encre.")


def build_lp_command(queue, pdf_path, copies=1, duplex="none", quality="normal", fit="fit", opts=None):
    """Commande « lp » complète. Avec « Remplir la page », une seule face et un pilote qui le permet : format sans bordure ;
    la qualité passe par le réglage propre au pilote (mode photo) quand il existe, sinon par print-quality."""
    opts = opts or {}
    cmd = ["lp", "-d", queue, "-n", str(max(1, int(copies))), "-o", "print-scaling=fit",
           "-o", "sides=" + {"long": "two-sided-long-edge", "short": "two-sided-short-edge"}.get(duplex, "one-sided")]
    if fit == "fill" and duplex == "none":
        size = borderless_size(opts)
        if size:
            cmd += ["-o", "PageSize=" + size]
            media = media_for_borderless(opts)
            if media:
                cmd += ["-o", "MediaType=" + media]
    if quality in ("draft", "high"):
        own = quality_choice(opts, quality)
        if own:
            cmd += ["-o", "OutputMode=" + own]
        else:
            cmd += ["-o", "print-quality=" + _QUALITY_IPP[quality]]
    cmd.append(pdf_path)
    return cmd


def send_with_lp(queue, pdf_path, copies=1, duplex="none", quality="normal", fit="fit"):
    """Envoie un PDF à une file avec « lp » (la voie qui marche à coup sûr sur CUPS). Renvoie (réussi, message)."""
    cmd = build_lp_command(queue, pdf_path, copies, duplex, quality, fit, queue_options(queue))
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        log(f"lp impossible : {exc}")
        return False, str(exc)
    log(f"{' '.join(cmd)} -> code {r.returncode} {r.stdout.strip()} {r.stderr.strip()}")
    if r.returncode != 0:
        return False, (r.stderr or r.stdout).strip()
    return True, r.stdout.strip()


CAL_TIP = (
    "Pour que cette imprimante reproduise vos documents au plus près : elle imprime une feuille de plages de couleur "
    "connues, que vous numérisez sur la vitre de votre scanner ; la correction est calculée à partir de la mesure.<br><br>"
    "Une seule fois suffit, tant que vous gardez la même imprimante et le même papier. "
    "Utilisez le scanner avec lequel vous numérisez vos documents.")

COLOR_LEVELS = [("none", "Aucune"), ("light", "Légère"), ("medium", "Moyenne"), ("strong", "Forte")]
COLOR_TIP = (
    "Une impression ne reproduit jamais exactement un scan : l'encre et le papier donnent des couleurs plus pâles et "
    "plus jaunes qu'à l'écran. Cette option compense en partie cet écart pour se rapprocher de l'original.<br><br>"
    "Choisissez le niveau qui vous convient : le résultat dépend de votre imprimante et de votre papier.<br>"
    "Elle n'agit que sur l'impression : le PDF n'est pas modifié.")

# Correction ImageMagick par niveau : (gain du bleu, point noir en %, saturation en %, gamma).
# Valeurs retenues après essai sur papier (le niveau « Forte » donne le meilleur rendu sur un cerfa scanné) : à ajuster
# selon l'imprimante. Attention : un gain de bleu élevé teinte légèrement les gris neutres en bleu.
_LEVEL_PARAMS = {
    "light": (1.04, 3, 105, 1.00),
    "medium": (1.08, 5, 112, 1.00),
    "strong": (1.13, 8, 122, 0.95),
}


# ───────────────────────── réglages mémorisés ─────────────────────────
def load_prefs():
    try:
        with open(CONFIG_FILE, encoding="utf-8") as fh:
            d = json.load(fh)
            return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def save_prefs(prefs):
    try:
        os.makedirs(os.path.dirname(CONFIG_FILE), exist_ok=True)
        with open(CONFIG_FILE, "w", encoding="utf-8") as fh:
            json.dump(prefs, fh, ensure_ascii=False, indent=1)
    except OSError:
        pass                                       # pas critique


# ───────────────────────── commandes du système ─────────────────────────
def _run(cmd, timeout=6):
    """(code, sortie) d'une commande en anglais (sortie stable) ; (-1, "") si elle manque ou dépasse le délai."""
    env = dict(os.environ, LC_ALL="C", LANG="C")
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env, check=False)
        return r.returncode, r.stdout
    except (OSError, subprocess.SubprocessError):
        return -1, ""


def real_queues():
    """{nom de la file: adresse de l'appareil} des files réellement installées (lpstat -v)."""
    code, out = _run(["lpstat", "-v"])
    res = {}
    if code != 0:
        return res
    for line in out.splitlines():
        m = re.match(r"device for (.+?):\s*(\S.*)$", line.strip())
        if m:
            res[m.group(1)] = m.group(2).strip()
    return res


def default_queue():
    """File par défaut du système (lpstat -d), ou ''."""
    code, out = _run(["lpstat", "-d"])
    m = re.search(r"system default destination:\s*(\S+)", out or "") if code == 0 else None
    return m.group(1) if m else ""


def queue_kind(uri):
    u = (uri or "").lower()
    if u.startswith("cups-pdf") or u.startswith("cups-pdf:"):
        return "pdf"
    if "/usb" in u or u.startswith("usb:") or "ippusb" in u:
        return "usb"
    if u.startswith(("hp:/net", "ipp", "socket", "lpd", "http", "dnssd", "smb")):
        return "reseau"
    return "autre"


_KIND_TEXT = {"pdf": "fichier PDF", "usb": "USB", "reseau": "réseau", "autre": ""}


def friendly_name(name, uri=""):
    """« Smart_Tank_7300-HP » (file réseau) -> « Smart Tank 7300 — réseau »."""
    base = name.replace("_", " ").strip()
    kind = queue_kind(uri)
    base = re.sub(r"[\s-]+(HP|USB|NET|RESEAU|RÉSEAU|WIFI|WI-FI)$", "", base, flags=re.I).strip() or name
    txt = _tr(_KIND_TEXT.get(kind, ""))
    return f"{base} — {txt}" if txt else base


def uri_host(uri):
    """Adresse ou nom de machine d'une file réseau (ip=... d'HP, ou hôte d'une adresse ipp://...), sinon ''."""
    m = re.search(r"[?&]ip=([^&\s]+)", uri or "")
    if m:
        return m.group(1)
    m = re.match(r"(?:ipps?|socket|lpd|http|https)://(?:[^@/]*@)?([^:/\s]+)", uri or "", re.I)
    return m.group(1) if m else ""


def probe_host(host, ports=(631, 9100, 80), timeout=1.5):
    """Vrai si la machine répond sur l'un des ports d'une imprimante."""
    if not host:
        return False
    for p in ports:
        try:
            with socket.create_connection((host, p), timeout=timeout):
                return True
        except OSError as e:
            if getattr(e, "errno", None) in (111,):       # connexion refusée : la machine, elle, répond
                return True
    return False


_DUPLEX_CACHE = {}


def queue_supports_duplex(name):
    """Vrai si la file propose le recto-verso (option Duplex du pilote, ou sides)."""
    if name in _DUPLEX_CACHE:
        return _DUPLEX_CACHE[name]
    code, out = _run(["lpoptions", "-p", name, "-l"], timeout=4)
    if code != 0:
        return False
    _DUPLEX_CACHE[name] = False
    for line in out.splitlines():
        if re.match(r"(Duplex|Sides|OutputMode)\b", line) and re.search(r"Duplex|two-sided", line, re.I):
            if line.startswith(("Duplex", "Sides")):
                _DUPLEX_CACHE[name] = True
                return True
    return False


# ───────────────────────── adresse de l'imprimante ─────────────────────────
def parse_avahi(output):
    """Imprimantes annoncées (sortie de « avahi-browse -rtp _ipp._tcp ») : [{name, proto, address, txt}]."""
    res = []
    for line in output.splitlines():
        if not line.startswith("="):
            continue
        f = line.split(";")
        if len(f) < 10:
            continue
        txt = dict(kv.split("=", 1) for kv in re.findall(r'"([^"=]+=[^"]*)"', ";".join(f[9:])))
        res.append({"name": f[3], "proto": f[2], "address": f[7], "txt": txt})
    return res


def discover_printers(timeout=8):
    """Imprimantes que le réseau annonce (Avahi). [] si Avahi est absent."""
    if not shutil.which("avahi-browse"):
        return []
    code, out = _run(["avahi-browse", "-rtp", "_ipp._tcp"], timeout=timeout)
    return parse_avahi(out) if code == 0 else []


def _norm(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def hp_model_token(uri):
    """« Smart_Tank_7300_series » pour hp:/net/Smart_Tank_7300_series?ip=... ; '' sinon."""
    m = re.match(r"hp:/net/([^?]+)", uri or "")
    return m.group(1) if m else ""


def find_new_address(uri, discovered):
    """Où est maintenant l'imprimante de cette file HP réseau ?
    Renvoie (nouvelle adresse, '') si UNE seule imprimante annoncée correspond au modèle, sinon ('', raison)."""
    model = _norm(hp_model_token(uri))
    if not model:
        return "", "autre"
    addrs = set()
    for d in discovered:
        if d["proto"] != "IPv4" or d["address"].startswith("127.") or model not in _norm(d["name"]):
            continue
        addrs.add(d["address"])
    if len(addrs) == 1:
        return addrs.pop(), ""
    return "", ("aucune" if not addrs else "plusieurs")


def new_uri(uri, new_ip):
    return re.sub(r"([?&]ip=)[^&\s]+", lambda m: m.group(1) + new_ip, uri, count=1)


def ppd_group_problem(queue):
    """Chemin du fichier .ppd de la file si son groupe n'est pas « lp » (les filtres d'impression ne peuvent alors pas
    le lire : « ppdOpenFile failed »), sinon None."""
    path = f"/etc/cups/ppd/{queue}.ppd"
    try:
        import grp
        st = os.stat(path)
        lp = grp.getgrnam("lp").gr_gid
    except (OSError, KeyError, ImportError):
        return None
    return path if st.st_gid != lp else None


def run_privileged(args, timeout=120):
    """Lance une commande avec les droits de l'administrateur (fenêtre d'autorisation du système, pkexec) :
    notre outil ne voit jamais le mot de passe. Renvoie (code, message)."""
    if not shutil.which("pkexec"):
        return -2, "pkexec n'est pas installé"
    try:
        r = subprocess.run(["pkexec"] + list(args), capture_output=True, text=True, timeout=timeout, check=False)
        return r.returncode, (r.stderr or r.stdout).strip()
    except (OSError, subprocess.SubprocessError) as e:
        return -1, str(e)


def change_queue_address(queue, old_uri, new_ip):
    """Met à jour l'adresse de la file (lpadmin -v) après confirmation. Garde l'ancienne pour « Annuler »."""
    target = new_uri(old_uri, new_ip)
    try:
        os.makedirs(os.path.dirname(ADDR_BACKUP_FILE), exist_ok=True)
        with open(ADDR_BACKUP_FILE, "w", encoding="utf-8") as fh:
            json.dump({"queue": queue, "uri": old_uri}, fh)
    except OSError:
        pass
    code, msg = run_privileged(["lpadmin", "-p", queue, "-v", target])
    return code == 0, msg, target


def undo_queue_address():
    """Remet l'adresse d'avant la dernière modification. Renvoie (réussi, message)."""
    try:
        with open(ADDR_BACKUP_FILE, encoding="utf-8") as fh:
            d = json.load(fh)
        queue, uri = d["queue"], d["uri"]
    except (OSError, ValueError, KeyError):
        return False, "Aucune modification à annuler."
    code, msg = run_privileged(["lpadmin", "-p", queue, "-v", uri])
    return code == 0, msg


def fix_ppd_group(path):
    code, msg = run_privileged(["chgrp", "lp", path])
    return code == 0, msg


# ───────────────────────── couleurs plus proches de l'original ─────────────────────────
def color_args(level):
    """Arguments ImageMagick de la correction (liste vide pour « Aucune »)."""
    p = _LEVEL_PARAMS.get(level)
    if not p:
        return []
    gain, black, sat, gamma = p
    args = ["-channel", "B", "-evaluate", "multiply", f"{gain}", "+channel",
            "-level", f"{black}%,100%", "-modulate", f"100,{sat},100"]
    if gamma != 1.0:
        args += ["-gamma", f"{gamma}"]
    return args


def apply_color(src, dst, level, calibration=None):
    """Écrit dans dst l'image src corrigée ; renvoie True si la correction a pu être appliquée (sinon dst n'existe pas
    et l'image d'origine doit être utilisée telle quelle). Niveau « calibrated » : courbes de l'étalonnage de
    l'imprimante (`calibration`, voir printer_calibration)."""
    if level == "calibrated":
        return _apply_calibration(src, dst, calibration)
    args = color_args(level)
    if not args or not shutil.which("convert"):
        return False
    try:
        r = subprocess.run(["convert", src] + args + [dst], capture_output=True, timeout=300, check=False)
    except (OSError, subprocess.SubprocessError):
        return False
    return r.returncode == 0 and os.path.isfile(dst)


def _apply_calibration(src, dst, cal):
    if not cal or not shutil.which("convert"):
        return False
    try:
        import printer_calibration
    except ImportError:
        return False
    clut = dst + ".clut.png"
    try:
        if not printer_calibration.make_clut(cal, clut):
            return False
        r = subprocess.run(["convert", src, clut, "-clut", "-modulate", f"100,{int(cal.get('sat', 100))},100", dst],
                           capture_output=True, timeout=300, check=False)
    except (OSError, subprocess.SubprocessError):
        return False
    finally:
        try:
            os.remove(clut)
        except OSError:
            pass
    return r.returncode == 0 and os.path.isfile(dst)


def calibration_for(queue):
    """Étalonnage mémorisé pour une file d'impression (ou None)."""
    try:
        import printer_calibration
    except ImportError:
        return None
    return printer_calibration.load_for(load_prefs(), queue)


# ───────────────────────── fenêtres ─────────────────────────
try:
    from PyQt6.QtCore import QTimer, Qt
    from PyQt6.QtGui import QColor, QFont, QImage, QPainter
    from PyQt6.QtPrintSupport import QPrinterInfo
    from PyQt6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QHBoxLayout, QLabel, QMessageBox,
                                 QPushButton, QRadioButton, QSlider, QSpinBox, QVBoxLayout)
    HAS_QT = True
except ImportError:                                   # pragma: no cover
    HAS_QT = False


def make_test_page(path):
    """Page d'essai A4 : les mêmes plages de couleur aux quatre niveaux, à imprimer et comparer à l'original.
    Renvoie le chemin du PNG écrit (ou '' si ImageMagick manque pour les niveaux corrigés)."""
    swatches = [(205, 229, 208), (182, 212, 186), (130, 190, 140), (82, 151, 97), (60, 120, 200), (200, 60, 60),
                (240, 220, 80), (235, 235, 235), (170, 170, 170), (100, 100, 100), (20, 20, 20)]
    w, h = 1240, 1754
    sw_w, sw_h = 100, 120
    block = QImage(len(swatches) * sw_w, sw_h, QImage.Format.Format_RGB32)
    block.fill(QColor(255, 255, 255))
    p = QPainter(block)
    for i, (r, g, b) in enumerate(swatches):
        p.fillRect(i * sw_w, 0, sw_w, sw_h, QColor(r, g, b))
    p.end()
    tmp = path + ".bloc.png"
    block.save(tmp, "PNG")
    page = QImage(w, h, QImage.Format.Format_RGB32)
    page.fill(QColor(255, 255, 255))
    pp = QPainter(page)
    pp.setPen(QColor(0, 0, 0))
    f = QFont("Sans Serif")
    f.setPointSize(16)
    f.setBold(True)
    pp.setFont(f)
    pp.drawText(60, 90, "Page d'essai : couleurs plus proches de l'original")
    f.setBold(False)
    f.setPointSize(11)
    pp.setFont(f)
    pp.drawText(60, 130, "Imprimez cette page, puis comparez chaque ligne avec votre document original ou votre écran.")
    pp.drawText(60, 156, "Choisissez le niveau dont les couleurs se rapprochent le plus.")
    y = 220
    made_all = True
    for key, label in COLOR_LEVELS:
        src = tmp
        if key != "none":
            dst = f"{path}.{key}.png"
            if apply_color(tmp, dst, key):
                src = dst
            else:
                made_all = False
        img = QImage(src)
        f.setPointSize(13)
        f.setBold(True)
        pp.setFont(f)
        pp.drawText(60, y + 30, label)
        pp.drawImage(260, y, img.scaled(len(swatches) * 80, 100))
        y += 150
        if key != "none":
            try:
                os.remove(f"{path}.{key}.png")
            except OSError:
                pass
    pp.end()
    try:
        os.remove(tmp)
    except OSError:
        pass
    page.save(path, "PNG")
    return path if made_all else ""


class PrintPanel(QDialog if HAS_QT else object):
    """Volet d'impression avant la fenêtre du système : imprimante, recto-verso, couleurs, copies et pages."""

    def __init__(self, parent, total=1, with_range=False, title="Imprimer", pages=None):
        super().__init__(parent)
        self._pages_fn, self._page_cache = pages, {}
        self.setWindowTitle(title)
        self.setMinimumWidth(560 if pages is None else 1040)
        self.total, self.with_range = total, with_range and total > 1
        self.prefs = load_prefs()
        self._queues = real_queues()
        self._more = False
        self._calibrate = False
        self.was_accepted = False
        self._pending = None                     # proposition de correction d'adresse en cours
        root = QHBoxLayout(self)
        lay = QVBoxLayout()
        root.addLayout(lay, 0)
        lay.addWidget(QLabel("<b>Imprimante</b>"))
        row = QHBoxLayout()
        self.printer_combo = QComboBox()
        row.addWidget(self.printer_combo, 1)
        self.btn_refresh = QPushButton("Actualiser")
        self.btn_refresh.setToolTip("Relance la recherche des imprimantes et vérifie que l'imprimante choisie répond. "
                                    "Si son adresse a changé, l'outil vous propose de mettre à jour la file d'impression.")
        self.btn_refresh.clicked.connect(self.refresh)
        row.addWidget(self.btn_refresh)
        lay.addLayout(row)
        self.show_auto = QCheckBox("Afficher aussi les imprimantes détectées automatiquement")
        self.show_auto.setToolTip("Le réseau annonce parfois une imprimante déjà installée sous un second nom, sans son "
                                  "pilote complet (recto-verso absent). Elles sont cachées par défaut.")
        self.show_auto.setChecked(bool(self.prefs.get("show_auto")))
        self.show_auto.toggled.connect(lambda _c: self.fill_printers())
        lay.addWidget(self.show_auto)
        self.status = QLabel("")
        self.status.setWordWrap(True)
        lay.addWidget(self.status)
        # proposition de correction (adresse changée, droits du fichier de la file)
        self.fix_box = QLabel("")
        self.fix_box.setWordWrap(True)
        self.fix_box.setStyleSheet("QLabel{background:rgba(240,150,20,45);border:1px solid rgba(240,150,20,140);"
                                   "border-radius:6px;padding:6px 8px;}")
        self.fix_box.hide()
        lay.addWidget(self.fix_box)
        fr = QHBoxLayout()
        self.btn_fix = QPushButton("Mettre à jour")
        self.btn_fix.clicked.connect(self.apply_fix)
        self.btn_later = QPushButton("Pas maintenant")
        self.btn_later.clicked.connect(self.hide_fix)
        fr.addWidget(self.btn_fix)
        fr.addWidget(self.btn_later)
        fr.addStretch()
        self.fix_row = fr
        lay.addLayout(fr)
        self.btn_fix.hide()
        self.btn_later.hide()
        lay.addWidget(QLabel("<b>Recto-verso</b>"))
        self.duplex_combo = QComboBox()
        self.duplex_combo.addItem("Non (une face)", "none")
        self.duplex_combo.addItem("Oui, bord long (comme un livre)", "long")
        self.duplex_combo.addItem("Oui, bord court (comme un calendrier)", "short")
        lay.addWidget(self.duplex_combo)
        lay.addWidget(QLabel("<b>Taille sur la feuille</b>"))
        self.fit_combo = QComboBox()
        self.fit_combo.addItem(self.FIT_LABEL, "fit")
        self.fit_combo.addItem(self.FILL_LABEL, "fill")
        self.fit_combo.setToolTip(
            "<b>Page entière</b> : toute la page est imprimée, sans la déformer, en papier ordinaire et à vitesse normale. "
            "L'imprimante garde une fine marge blanche de quelques millimètres tout autour (sa marge physique) ; si la forme "
            "de la page n'est pas celle de la feuille, des bandes blanches s'ajoutent.<br><br>"
            "<b>Plein papier sans bordure</b> (si votre imprimante le propose) : la page couvre toute la feuille, sans marge "
            "blanche, mais quelques millimètres sont rognés sur les bords. Le pilote impose pour cela un <b>papier photo "
            "(brillant)</b> et <b>une seule face</b> : impression plus lente et plus d'encre, pas de recto-verso.<br><br>"
            "<b>Remplir la page</b> (sans sans-bordure possible) : la page est agrandie pour couvrir la feuille ; la marge "
            "physique de l'imprimante reste.")
        self.fit_combo.setCurrentIndex(max(0, self.fit_combo.findData(self.prefs.get("fit", "fit"))))
        lay.addWidget(self.fit_combo)
        self.fit_note = QLabel("")
        self.fit_note.setWordWrap(True)
        self.fit_note.setStyleSheet("color: palette(windowText);")
        lay.addWidget(self.fit_note)
        self.fit_combo.currentIndexChanged.connect(self._on_fit_changed)
        self.duplex_combo.currentIndexChanged.connect(self._update_fit_note)
        lay.addWidget(QLabel("<b>Couleurs plus proches de l'original</b>"))
        crow = QHBoxLayout()
        self.color_combo = QComboBox()
        for key, name in COLOR_LEVELS:
            self.color_combo.addItem(name, key)
        self.color_combo.setToolTip(f'<table width="320"><tr><td>{COLOR_TIP}</td></tr></table>')
        crow.addWidget(self.color_combo, 1)
        self.btn_test = QPushButton("Page d'essai")
        self.btn_test.setToolTip("Imprime une page avec les mêmes couleurs aux quatre niveaux, pour comparer à votre "
                                 "original et choisir.")
        self.btn_test.clicked.connect(self.print_test_page)
        crow.addWidget(self.btn_test)
        lay.addLayout(crow)
        self.cal_label = QLabel("")
        self.cal_label.setWordWrap(True)
        self.cal_label.setObjectName("subheader")
        lay.addWidget(self.cal_label)
        self.btn_cal = QPushButton("Étalonner cette imprimante…")
        self.btn_cal.setToolTip(f'<table width="320"><tr><td>{CAL_TIP}</td></tr></table>')
        self.btn_cal.clicked.connect(self._on_calibrate)
        lay.addWidget(self.btn_cal)
        lay.addWidget(QLabel("<b>Qualité d'impression</b>"))
        self.quality_combo = QComboBox()
        for key, name in QUALITY_LEVELS:
            self.quality_combo.addItem(name, key)
        self.quality_combo.setToolTip("Brouillon : rapide, moins d'encre. Haute : plus lent, meilleur rendu des "
                                      "photos et des petits caractères ; utilise le mode « photo » du pilote quand il en a un.")
        lay.addWidget(self.quality_combo)
        mid = QHBoxLayout()
        mid.addWidget(QLabel("Copies :"))
        self.copies = QSpinBox()
        self.copies.setRange(1, 99)
        mid.addWidget(self.copies)
        mid.addStretch()
        lay.addLayout(mid)
        self.r_all = QRadioButton(f"Toutes les pages ({total})")
        self.r_range = QRadioButton("Pages de")
        self.p_from, self.p_to = QSpinBox(), QSpinBox()
        for s in (self.p_from, self.p_to):
            s.setRange(1, max(1, total))
        self.p_to.setValue(max(1, total))
        self.r_all.setChecked(True)
        rr = QHBoxLayout()
        rr.addWidget(self.r_all)
        rr.addWidget(self.r_range)
        rr.addWidget(self.p_from)
        rr.addWidget(QLabel("à"))
        rr.addWidget(self.p_to)
        rr.addStretch()
        self.range_widgets = [self.r_all, self.r_range, self.p_from, self.p_to]
        for w in self.range_widgets:
            w.setVisible(self.with_range)
        lay.addLayout(rr)
        bottom = QHBoxLayout()
        self.btn_more = QPushButton("Plus d'options…")
        self.btn_more.setToolTip("Ouvre la fenêtre d'impression du système : qualité, type de papier, bac, etc.")
        self.btn_more.clicked.connect(self._on_more)
        cancel = QPushButton("Annuler")
        cancel.clicked.connect(self.reject)
        self.btn_ok = QPushButton("Imprimer")
        self.btn_ok.setObjectName("primary")
        self.btn_ok.setDefault(True)
        self.btn_ok.clicked.connect(self.accept)
        bottom.addWidget(self.btn_more)
        bottom.addStretch()
        bottom.addWidget(cancel)
        bottom.addWidget(self.btn_ok)
        lay.addLayout(bottom)
        if pages is not None:
            self._build_preview_column(root)
        self.fill_printers()
        self.printer_combo.currentIndexChanged.connect(self._on_printer)
        QTimer.singleShot(60, self._first_check)

    # --- imprimantes ---
    def _qt_names(self):
        try:
            return list(QPrinterInfo.availablePrinterNames())
        except Exception:                             # noqa: BLE001
            return []

    def fill_printers(self):
        """Remplit la liste : files installées d'abord (noms lisibles), doublons automatiques si demandé."""
        keep = self.printer_combo.currentData() or self.prefs.get("printer")
        self.printer_combo.blockSignals(True)
        self.printer_combo.clear()
        names = self._qt_names()
        if not names:                                 # Qt ne voit aucune imprimante (module d'impression absent) : files du système
            names = list(self._queues)
        real = [n for n in names if n in self._queues] if self._queues else names
        for n in real:
            self.printer_combo.addItem(friendly_name(n, self._queues.get(n, "")), n)
        if self._queues and self.show_auto.isChecked():
            for n in names:
                if n not in self._queues:
                    self.printer_combo.addItem(n.replace('_', ' ') + " " + _tr("(détectée automatiquement)"), n)
        pick = keep if keep else (QPrinterInfo.defaultPrinterName() or default_queue())
        i = self.printer_combo.findData(pick)
        self.printer_combo.setCurrentIndex(i if i >= 0 else 0)
        self.printer_combo.blockSignals(False)
        self._on_printer()

    def current_queue(self):
        return self.printer_combo.currentData() or ""

    def _on_printer(self, *_a):
        q = self.current_queue()
        duplex = bool(q) and queue_supports_duplex(q)
        self.duplex_combo.setEnabled(duplex)
        if not duplex:
            self.duplex_combo.setCurrentIndex(0)
            self.duplex_combo.setToolTip("Cette imprimante n'annonce pas le recto-verso." if q else "")
        else:
            self.duplex_combo.setToolTip("")
            self.duplex_combo.setCurrentIndex(max(0, self.duplex_combo.findData(
                (self.prefs.get("duplex") or {}).get(q, "none"))))
        self._calibration = calibration_for(q) if q else None
        self._fill_levels()
        lv = (self.prefs.get("color") or {}).get(q, "none")
        self.color_combo.setCurrentIndex(max(0, self.color_combo.findData(lv)))
        self.quality_combo.setCurrentIndex(max(0, self.quality_combo.findData(
            (self.prefs.get("quality") or {}).get(q, "normal"))))
        self.status.setText("")
        self.hide_fix()
        self._auto_duplex()
        self._update_fit_note()

    FIT_LABEL = "Page entière (marges blanches de l'imprimante)"
    FILL_LABEL = "Remplir la page (rogne un peu les bords)"
    BORDERLESS_LABEL = "Plein papier sans bordure (papier photo, une face, lent)"

    def _build_preview_column(self, root):
        """Colonne de droite : aperçu de la feuille telle qu'elle sortira, avec défilement des pages."""
        right = QVBoxLayout()
        root.addLayout(right, 1)
        self.pv_title = QLabel("<b>Aperçu</b> · taille de la page : A4")
        right.addWidget(self.pv_title)
        self.preview_label = QLabel("Préparation de l'aperçu…")
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setFixedSize(*self.PREVIEW_FRAME)
        self.preview_label.setStyleSheet("QLabel { background: #d8d8d8; }")
        right.addWidget(self.preview_label, 0, Qt.AlignmentFlag.AlignHCenter)
        nav = QHBoxLayout()
        nav.addStretch()
        nav.addWidget(QLabel("Page"))
        self.pv_spin = QSpinBox()
        self.pv_spin.setRange(1, max(1, self.total))
        self.pv_spin.valueChanged.connect(self._on_pv_spin)
        nav.addWidget(self.pv_spin)
        self.pv_of = QLabel(f"de {self.total}")
        nav.addWidget(self.pv_of)
        nav.addStretch()
        right.addLayout(nav)
        self.pv_slider = QSlider(Qt.Orientation.Horizontal)
        self.pv_slider.setRange(1, max(1, self.total))
        self.pv_slider.valueChanged.connect(self._on_pv_slider)
        right.addWidget(self.pv_slider)
        self.pv_note = QLabel("")
        self.pv_note.setWordWrap(True)
        self.pv_note.setStyleSheet("color: palette(mid);")
        right.addWidget(self.pv_note)
        right.addStretch()
        for w in (self.r_all, self.r_range):
            w.toggled.connect(self._update_pv_range)
        for w in (self.p_from, self.p_to):
            w.valueChanged.connect(self._update_pv_range)
        QTimer.singleShot(0, self._refresh_preview)

    def _pv_bounds(self):
        """Pages que l'aperçu fait défiler : celles qui seront imprimées (toutes, ou la plage choisie)."""
        if self.with_range and self.r_range.isChecked():
            a, b = sorted((self.p_from.value(), self.p_to.value()))
            return max(1, a), min(max(1, self.total), b)
        return 1, max(1, self.total)

    def _update_pv_range(self, *_a):
        """L'aperçu ne montre que les pages à imprimer : « Pages de 2 à 2 » n'affiche que la page 2."""
        a, b = self._pv_bounds()
        for w in (self.pv_spin, self.pv_slider):
            w.blockSignals(True)
            w.setRange(a, b)
        cur = min(max(self.pv_spin.value(), a), b)
        self.pv_spin.setValue(cur)
        self.pv_slider.setValue(cur)
        for w in (self.pv_spin, self.pv_slider):
            w.blockSignals(False)
        self.pv_of.setText(f"de {self.total}" if (a, b) == (1, max(1, self.total)) else f"(pages {a} à {b} sur {self.total})")
        self._refresh_preview()

    PREVIEW_SIZE = (360, 509)                    # la feuille ; le cadre est plus grand pour montrer ce qui dépasse (rogné)
    PREVIEW_FRAME = (450, 580)

    def _on_pv_spin(self, v):
        self.pv_slider.blockSignals(True)
        self.pv_slider.setValue(v)
        self.pv_slider.blockSignals(False)
        self._refresh_preview()

    def _on_pv_slider(self, v):
        self.pv_spin.setValue(v)

    def _borderless_possible(self):
        q = self.current_queue()
        return bool(q) and self.fit_combo.currentData() == "fill" and bool(borderless_size(queue_options(q)))

    LOCK_TIP = ("Verrouillé : l'impression sans bordure (« Remplir la page ») n'existe qu'en une seule face. En recto-verso, "
                "le pilote de l'imprimante impose d'autres marges et les bords blancs reviennent. Pour imprimer recto-verso, "
                "choisissez « Page entière » dans « Taille sur la feuille ».")

    def _auto_duplex(self):
        """« Remplir la page » avec un pilote sans bordure : le recto-verso est forcé sur « Non » et verrouillé (explication
        en info-bulle) ; il se déverrouille dès qu'on repasse en « Page entière »."""
        was_locked = getattr(self, "_duplex_locked", False)
        self._duplex_auto = False
        if self._borderless_possible():
            if (self.duplex_combo.currentData() or "none") != "none":
                self._duplex_auto = True
            self.duplex_combo.blockSignals(True)
            self.duplex_combo.setCurrentIndex(0)
            self.duplex_combo.blockSignals(False)
            self.duplex_combo.setEnabled(False)
            self.duplex_combo.setToolTip(self.LOCK_TIP)
            self._duplex_locked = True
        elif was_locked:
            q = self.current_queue()
            ok = bool(q) and queue_supports_duplex(q)
            self.duplex_combo.setEnabled(ok)
            self.duplex_combo.setToolTip("" if ok else "Cette imprimante n'annonce pas le recto-verso.")
            self.duplex_combo.setCurrentIndex(max(0, self.duplex_combo.findData(
                (self.prefs.get("duplex") or {}).get(q, "none"))) if ok else 0)
            self._duplex_locked = False

    def _on_fit_changed(self, *_a):
        self._auto_duplex()
        self._update_fit_note()

    def _update_fit_note(self, *_a):
        if not hasattr(self, "fit_note"):
            return
        q = self.current_queue()
        has_fb = bool(q) and bool(borderless_size(queue_options(q)))
        self.fit_combo.setItemText(1, self.BORDERLESS_LABEL if has_fb else self.FILL_LABEL)
        text = borderless_note(self.current_queue(), self.duplex_combo.currentData() or "none",
                               self.fit_combo.currentData() or "fit")
        if getattr(self, "_duplex_auto", False) and text:
            text = "Recto-verso mis sur « Non » et verrouillé (survolez-le pour savoir pourquoi). " + text
        self.fit_note.setText(text)
        self._refresh_preview()

    def _page_pix(self, n):
        if n not in self._page_cache:
            pix = None
            if self._pages_fn is not None:
                try:
                    pix = self._pages_fn(n)
                except Exception:                                   # noqa: BLE001 - un aperçu raté ne bloque jamais l'impression
                    pix = None
            self._page_cache[n] = pix
        return self._page_cache[n]

    def _refresh_preview(self):
        if self._pages_fn is None or not hasattr(self, "pv_spin"):
            return
        pix = self._page_pix(self.pv_spin.value())
        if pix is None or pix.isNull():
            self.preview_label.setText("Aperçu indisponible pour cette page.")
            return
        fill = self.fit_combo.currentData() == "fill"
        borderless = (self.duplex_combo.currentData() or "none") == "none" and self._borderless_possible()
        self.preview_label.setPixmap(render_preview(pix, fill, borderless, self.PREVIEW_SIZE, self.PREVIEW_FRAME))
        if fill:
            self.pv_note.setText("La partie grisée sera rognée." + ("" if borderless else
                                 " La bande claire sur le pourtour est la marge physique de l'imprimante (estimée à 3 mm)."))
        else:
            self.pv_note.setText("Toute la page est imprimée ; les bandes blanches sont celles de la feuille.")

    def _fill_levels(self):
        """Niveaux de correction : « Étalonnée » n'apparaît que si cette imprimante a été étalonnée."""
        self.color_combo.blockSignals(True)
        self.color_combo.clear()
        for key, name in COLOR_LEVELS:
            self.color_combo.addItem(name, key)
        cal = self._calibration
        if cal:
            self.color_combo.addItem("Étalonnée (cette imprimante)", "calibrated")
            self.cal_label.setText(f"Étalonnage du {cal.get('date', '?')} : {cal.get('summary', '')}")
            self.btn_cal.setText("Refaire l'étalonnage…")
        else:
            self.cal_label.setText("")
            self.btn_cal.setText("Étalonner cette imprimante…")
        self.cal_label.setVisible(bool(cal))
        self.btn_cal.setEnabled(bool(self.current_queue()))
        self.color_combo.blockSignals(False)

    def _on_calibrate(self):
        self._calibrate = True
        self.accept()

    def _first_check(self):
        self.check_printer(discover=False)

    def refresh(self):
        """Bouton « Actualiser » : relit les files, vérifie l'imprimante, cherche une nouvelle adresse si besoin."""
        self._queues = real_queues()
        self.fill_printers()
        self.check_printer(discover=True)

    def check_printer(self, discover):
        q = self.current_queue()
        uri = self._queues.get(q, "")
        self.hide_fix()
        kind = queue_kind(uri)
        if not q:
            self.status.setText("Aucune imprimante trouvée.")
            return
        if kind == "pdf":
            self.status.setText("Imprimante virtuelle : le résultat est un fichier PDF.")
            return
        if kind == "usb":
            self.status.setText("Connectée en USB.")
            return
        problem = ppd_group_problem(q)
        host = uri_host(uri)
        if kind == "reseau" and host:
            self.status.setText(f"Vérification de l'imprimante ({host})...")
            QApplication.processEvents()
            if probe_host(host):
                self.status.setText(f"En ligne ({host}).")
            else:
                self.status.setText(f"L'imprimante ne répond pas à l'adresse {host} : éteinte, en veille profonde, "
                                    "ou son adresse a changé.")
                if hp_model_token(uri):
                    self.status.setText(self.status.text() + " Recherche sur le réseau...")
                    QApplication.processEvents()
                    new_ip, why = find_new_address(uri, discover_printers())
                    if new_ip and new_ip != host and probe_host(new_ip):
                        self._pending = ("addr", q, uri, new_ip)
                        self.status.setText(f"L'imprimante ne répond plus à l'adresse {host}.")
                        self.fix_box.setText(
                            f"Elle est maintenant à l'adresse <b>{new_ip}</b> (votre box lui en a attribué une autre). "
                            "Mettre à jour la file d'impression pour que l'impression refonctionne ? Le système demandera "
                            "l'autorisation de l'administrateur : notre outil ne voit pas votre mot de passe.")
                        self.btn_fix.setText("Mettre à jour")
                        self._show_fix()
                    elif why == "plusieurs":
                        self.status.setText(self.status.text().replace(" Recherche sur le réseau...", "")
                                            + " Plusieurs imprimantes du même modèle ont été trouvées : rien n'est modifié.")
                    else:
                        self.status.setText(self.status.text().replace(" Recherche sur le réseau...", "")
                                            + " Elle n'a pas été retrouvée sur le réseau.")
        if problem and self._pending is None:
            self._pending = ("ppd", q, problem, "")
            self.fix_box.setText(
                "Le fichier de configuration de cette imprimante n'appartient pas au bon groupe système : les filtres "
                "d'impression ne peuvent pas le lire, et rien ne sort. Réparer (autorisation de l'administrateur demandée) ?")
            self.btn_fix.setText("Réparer")
            self._show_fix()

    def _show_fix(self):
        self.fix_box.show()
        self.btn_fix.show()
        self.btn_later.show()

    def hide_fix(self):
        self._pending = None
        self.fix_box.hide()
        self.btn_fix.hide()
        self.btn_later.hide()

    def apply_fix(self):
        if not self._pending:
            return
        kind, q, a, b = self._pending
        if kind == "addr":
            ok, msg, target = change_queue_address(q, a, b)
            if ok:
                box = QMessageBox(self)
                box.setWindowTitle("Imprimante")
                box.setText(f"Adresse mise à jour : {b}.\nVous pouvez imprimer.")
                box.setInformativeText("Pour que l'adresse ne change plus, réservez-la à l'imprimante dans les réglages "
                                       "de votre box (réservation d'adresse, ou DHCP statique).")
                box.addButton("OK", QMessageBox.ButtonRole.AcceptRole)
                undo = box.addButton("Annuler la modification", QMessageBox.ButtonRole.ActionRole)
                box.exec()
                if box.clickedButton() is undo:
                    ok2, msg2 = undo_queue_address()
                    QMessageBox.information(self, "Imprimante", "Ancienne adresse remise." if ok2 else
                                            f"Impossible de remettre l'ancienne adresse : {msg2}")
                self._queues = real_queues()
            else:
                QMessageBox.warning(self, "Imprimante",
                                    "La file n'a pas été modifiée" + (f" ({msg})." if msg else ".") +
                                    "\nVous pouvez la modifier vous-même avec cette commande :\n"
                                    f"sudo lpadmin -p {q} -v \"{new_uri(a, b)}\"")
        else:
            ok, msg = fix_ppd_group(a)
            QMessageBox.information(self, "Imprimante", "Fichier réparé." if ok else
                                    f"Réparation impossible ({msg}).\nCommande à lancer vous-même :\nsudo chgrp lp {a}")
        self.hide_fix()
        self.check_printer(discover=False)

    # --- réglages ---
    def print_test_page(self):
        import tempfile
        path = os.path.join(tempfile.mkdtemp(prefix="dolphin-essai-"), "essai.png")
        out = make_test_page(path)
        if not out:
            QMessageBox.warning(self, "Page d'essai", "ImageMagick (convert) est introuvable : la page d'essai ne peut pas "
                                "montrer les niveaux corrigés.")
            return
        self.test_page_path = path
        self._test = True
        self.accept()

    def _on_more(self):
        self._more = True
        self.accept()

    def settings(self):
        first, last = 1, self.total
        if self.with_range and self.r_range.isChecked():
            first, last = sorted((self.p_from.value(), self.p_to.value()))
        return {"printer": self.current_queue(), "duplex": self.duplex_combo.currentData() or "none",
                "level": self.color_combo.currentData() or "none",
                "quality": self.quality_combo.currentData() or "normal", "copies": self.copies.value(),
                "fit": self.fit_combo.currentData() or "fit",
                "first": first, "last": last, "more": self._more, "test": getattr(self, "_test", False), "calibrate": self._calibrate,
                "calibration": self._calibration if self.color_combo.currentData() == "calibrated" else None,
                "test_path": getattr(self, "test_page_path", "")}

    def done(self, code):
        self.was_accepted = (code == QDialog.DialogCode.Accepted or code == 1)
        if code == QDialog.DialogCode.Accepted:           # mémorise les choix, imprimante par imprimante
            q = self.current_queue()
            prefs = load_prefs()
            prefs["printer"] = q
            prefs["show_auto"] = self.show_auto.isChecked()
            prefs["fit"] = self.fit_combo.currentData() or "fit"
            if q:
                prefs.setdefault("duplex", {})[q] = self.duplex_combo.currentData() or "none"
                prefs.setdefault("color", {})[q] = self.color_combo.currentData() or "none"
                prefs.setdefault("quality", {})[q] = self.quality_combo.currentData() or "normal"
            save_prefs(prefs)
        super().done(code)
