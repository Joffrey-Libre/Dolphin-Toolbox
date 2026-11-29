#!/usr/bin/env python3
"""Outils de numérisation sans interface : lecture des options annoncées par un scanner, noms lisibles,
scanners ajoutés à la main, profils nommés. Aucune dépendance à Qt (testable seule)."""
import json
import os
import re
import subprocess

CONFIG_DIR = os.path.expanduser("~/.config/dolphin-scripts")
MANUAL_PATH = os.path.join(CONFIG_DIR, "scanners_manuels.json")
PROFILES_PATH = os.path.join(CONFIG_DIR, "profils_numerisation.json")

SOURCE_LABELS = {"flatbed": "Vitre (une feuille à la fois)", "adf": "Chargeur automatique (plusieurs feuilles)",
                 "adf duplex": "Chargeur, recto-verso automatique", "adf simplex": "Chargeur (recto seul)"}


def source_label(name):
    """Nom lisible d'une source annoncée par le pilote ; le nom technique est gardé pour les inconnues."""
    low = name.strip().lower()
    if low in SOURCE_LABELS:
        return SOURCE_LABELS[low]
    if "duplex" in low:
        return "Chargeur, recto-verso (" + name.strip() + ")"
    if "adf" in low or "feeder" in low:
        return "Chargeur (" + name.strip() + ")"
    if "flatbed" in low or "platen" in low:
        return "Vitre (" + name.strip() + ")"
    return name.strip()


def is_feeder(source):
    low = (source or "").lower()
    return "adf" in low or "feeder" in low


def parse_scanner_options(text):
    """Lit la sortie de « scanimage -d … --help » et ne garde que ce que le scanner ANNONCE.
    Renvoie {"sources": [...], "source_default": str, "duplex_option": bool, "sizes": [...], "size_option": str}.
    Rien n'est supposé : une option absente de la liste n'est jamais proposée."""
    res = {"sources": [], "source_default": "", "duplex_option": False, "sizes": [], "size_option": ""}
    for line in (text or "").splitlines():
        m = re.match(r"\s+--source\s+(.+?)(?:\s+\[([^\]]*)\])?\s*$", line)
        if m:
            vals = [v.strip() for v in m.group(1).split("|") if v.strip() and v.strip() != "inactive"]
            if vals:
                res["sources"] = vals
                res["source_default"] = (m.group(2) or "").strip()
            continue
        if re.match(r"\s+--duplex\b", line):
            res["duplex_option"] = True
            continue
        m = re.match(r"\s+--(page-size|paper-size|media-size)\s+(.+?)(?:\s+\[([^\]]*)\])?\s*$", line)
        if m and "|" in m.group(2):
            res["size_option"] = m.group(1)
            res["sizes"] = [v.strip() for v in m.group(2).split("|") if v.strip()]
    res["has_feeder"] = any(is_feeder(s) for s in res["sources"])
    res["has_duplex"] = res["duplex_option"] or any("duplex" in s.lower() for s in res["sources"])
    return res


def read_options(device_id, timeout=25):
    """Interroge le scanner. Renvoie (options, erreur) ; options = None si le scanner n'a pas répondu."""
    try:
        done = subprocess.run(["scanimage", "-d", device_id, "--help"], capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return None, str(exc)
    if "--mode" not in done.stdout and "--resolution" not in done.stdout:
        return None, (done.stderr or done.stdout).strip()[:300]
    return parse_scanner_options(done.stdout), ""


# ---------------------------------------------------------------------------
# Noms lisibles : un seul nom par scanner, au lieu d'une entrée par pilote
# ---------------------------------------------------------------------------
_DRIVER_RANK = {"hpaio": 0, "escl": 1, "airscan": 2, "epkowa": 3, "epsonds": 3, "brother5": 3}


def _model(desc):
    """Le modèle sans les décorations (« [0195F6] », « (USB) », « ip=… »)."""
    d = desc.replace("_", " ")
    d = re.sub(r"\[[^\]]*\]", "", d)
    d = re.sub(r"\bip=\S+", "", d)
    d = re.sub(r"^\s*(?:eSCL|WSD|Hewlett-Packard|HP)\s+", "", d, flags=re.I)
    d = re.sub(r"^\s*(?:eSCL|WSD)\s+", "", d, flags=re.I)
    hp = desc.lower().lstrip().startswith(("hp", "hewlett", "escl hp", "wsd hp"))
    d = re.sub(r"^\s*HP\s+", "", d, flags=re.I)
    d = "HP " + d if hp else d
    d = re.sub(r"\((?:usb|network|net|réseau)[^)]*\)", "", d, flags=re.I)
    d = re.sub(r"\b(?:flatbed|adf|scanner|multi-function peripheral|all-in-one|escl|wsd|network)\b", "", d, flags=re.I)
    return re.sub(r"\s+", " ", d).strip(" -:,")


def _connection(device_id):
    low = device_id.lower()
    if "/usb" in low or ":libusb" in low or "usb" in low.split(":", 1)[0]:
        return "USB"
    if any(k in low for k in ("/net/", "airscan", "escl", "http", "ip=", "net:")):
        return "réseau"
    return ""


def group_devices(devices):
    """[(identifiant, description)] -> [{"name", "devices": [(id, desc)], "connection"}] : un élément par
    scanner physique. Les pilotes qui ont déjà fait leurs preuves passent en premier, les autres restent en
    secours (on les essaie si le premier ne s'ouvre pas)."""
    groups = {}
    order = []
    for dev, desc in devices:
        key = re.sub(r"[^a-z0-9]", "", _model(desc).lower()) or dev
        if key not in groups:
            groups[key] = {"name": _model(desc) or dev, "devices": []}
            order.append(key)
        groups[key]["devices"].append((dev, desc))
    out = []
    for key in order:
        g = groups[key]
        g["devices"].sort(key=lambda d: (_DRIVER_RANK.get(d[0].split(":", 1)[0], 5), _connection(d[0]) == "USB", d[0]))
        conns = sorted({_connection(d[0]) for d in g["devices"]} - {""})
        g["connection"] = " / ".join(conns)
        g["label"] = g["name"] + (" — " + g["connection"] if g["connection"] else "")
        out.append(g)
    return out


# ---------------------------------------------------------------------------
# Scanner ajouté à la main (adresse IP)
# ---------------------------------------------------------------------------
def valid_host(text):
    text = (text or "").strip()
    return bool(re.fullmatch(r"(\d{1,3}\.){3}\d{1,3}", text) and all(int(p) <= 255 for p in text.split("."))
                or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]{0,60}", text))


def manual_candidates(host):
    """Noms de périphérique à essayer pour une adresse donnée, du plus courant au moins courant."""
    return [f"escl:http://{host}:80", f"escl:https://{host}:443", f"airscan:e0:{host}"]


def load_manual():
    try:
        with open(MANUAL_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        return [(d["device"], d["name"]) for d in data if d.get("device") and d.get("name")]
    except (OSError, ValueError, TypeError, KeyError):
        return []


def save_manual(device_id, name):
    items = [(d, n) for d, n in load_manual() if d != device_id] + [(device_id, name)]
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(MANUAL_PATH, "w", encoding="utf-8") as f:
            json.dump([{"device": d, "name": n} for d, n in items], f, ensure_ascii=False, indent=1)
        return True
    except OSError:
        return False


def test_manual(host, timeout=20):
    """Essaie les noms possibles ; renvoie (identifiant, options) du premier qui répond, sinon ("", None)."""
    for cand in manual_candidates(host):
        opts, _err = read_options(cand, timeout)
        if opts is not None:
            return cand, opts
    return "", None


# ---------------------------------------------------------------------------
# Profils nommés
# ---------------------------------------------------------------------------
def load_profiles():
    try:
        with open(PROFILES_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        return [p for p in data if isinstance(p, dict) and p.get("name") and p.get("mode") and p.get("resolution")]
    except (OSError, ValueError, TypeError):
        return []


def save_profile(profile):
    items = [p for p in load_profiles() if p["name"] != profile["name"]] + [profile]
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(PROFILES_PATH, "w", encoding="utf-8") as f:
            json.dump(items, f, ensure_ascii=False, indent=1)
        return True
    except OSError:
        return False


def delete_profile(name):
    items = [p for p in load_profiles() if p["name"] != name]
    try:
        with open(PROFILES_PATH, "w", encoding="utf-8") as f:
            json.dump(items, f, ensure_ascii=False, indent=1)
        return True
    except OSError:
        return False


def scan_args(device_id, mode, resolution, out_path=None, source=None, size=None, size_option="", batch_prefix=None, extra=()):
    """Arguments de scanimage. « source » et « size » ne sont ajoutés que s'ils sont donnés : l'appelant ne les
    donne que si le scanner les a annoncés."""
    args = ["-d", device_id, "--format=png", f"--mode={mode}", f"--resolution={resolution}"]
    if source:
        args.append(f"--source={source}")
    if size and size_option:
        args.append(f"--{size_option}={size}")
    args += list(extra)
    if batch_prefix:
        args.append(f"--batch={batch_prefix}-%03d.png")
    elif out_path:
        args += ["-o", out_path]
    return args
