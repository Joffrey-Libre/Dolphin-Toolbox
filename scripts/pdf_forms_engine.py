#!/usr/bin/env python3
"""
Formulaires PDF (cerfa…) : moteur, sans aucune fenêtre (module de l'éditeur de PDF avancé).

Deux sortes de formulaires :
  • avec champs prévus (cases à cocher, cases rondes, champs de texte, listes) :
    scan() les trouve, fill() écrit les valeurs ;
  • sans champs (scan, PDF « à plat ») : fill() pose du texte et des croix là où on le demande.

Tout s'exprime en « points » (1/72 pouce) dans le repère de la page TELLE QU'ELLE S'AFFICHE :
origine en haut à gauche, y vers le bas (comme l'écran). La rotation et le décalage de la
boîte de la page sont déjà pris en compte dans scan().

fill() a deux modes :
  • aplati (par défaut) : les valeurs sont dessinées sur la page, le formulaire est retiré.
    Le résultat s'affiche et s'imprime pareil partout. Les cerfa « hybrides » (XFA) y gagnent :
    les lecteurs qui ne comprennent que XFA ne voient plus une page vide.
  • modifiable : les valeurs sont écrites dans les champs, qui restent remplissables.

Dépendances : qpdf, pdfinfo (poppler) ; Qt (PyQt6) seulement pour dessiner (module pdf_finish).
"""
import copy
import datetime
import json
import os
import re
import shutil
import subprocess
import unicodedata
from collections import defaultdict

import pdf_finish

CHECK_FLAG_PUSH = 1 << 16
FLAG_READONLY = 1
FLAG_REQUIRED = 1 << 1
FLAG_MULTILINE = 1 << 12
FLAG_PASSWORD = 1 << 13
FLAG_COMB = 1 << 24
FLAG_COMBO = 1 << 17

PROFILE_KEYS = [
    ("nom", "Nom"), ("prenom", "Prénom"), ("nom_naissance", "Nom de naissance"),
    ("naissance", "Date de naissance"), ("lieu_naissance", "Lieu de naissance"),
    ("adresse", "Adresse (n°, rue)"), ("cp", "Code postal"), ("ville", "Ville"), ("pays", "Pays"),
    ("telephone", "Téléphone"), ("email", "E-mail"),
    ("marque", "Marque du véhicule"), ("modele", "Modèle du véhicule"), ("immatriculation", "Immatriculation"),
    ("iban", "IBAN"), ("bic", "BIC"), ("num_secu", "N° de sécurité sociale"),
    ("profession", "Profession"), ("employeur", "Employeur"),
    ("num_cni", "N° de carte d'identité"), ("num_passeport", "N° de passeport"),
    ("num_permis", "N° de permis de conduire"),
]
PROFILES_FILE = os.path.expanduser("~/.config/dolphin-scripts/profils.json")
OLD_PROFILE_FILE = os.path.expanduser("~/.config/dolphin-scripts/profil.json")


# ─────────────────────────────────────────────────────────────────────
# Profils enregistrés sur l'ordinateur (jamais envoyés nulle part)
#   {"people": [{"name": "Marie", "data": {clé: valeur}, "memo": [[libellé, valeur], …]}], "current": 0}
# « memo » : lignes libres (plaque, n° de contrat, IBAN…), en plus des champs habituels.
# ─────────────────────────────────────────────────────────────────────
def new_person(name="Moi"):
    return {"name": name, "data": {k: "" for k, _ in PROFILE_KEYS}, "memo": []}


def _clean_person(raw, default_name):
    person = new_person(str(raw.get("name") or default_name))
    data = raw.get("data") if isinstance(raw.get("data"), dict) else {}
    person["data"] = {k: str(data.get(k, "")) for k, _ in PROFILE_KEYS}
    memo = raw.get("memo") if isinstance(raw.get("memo"), list) else []
    person["memo"] = [[str(m[0]), str(m[1])] for m in memo if isinstance(m, (list, tuple)) and len(m) >= 2]
    return person


class ProfilesLocked(Exception):
    """Le fichier des profils est protégé et le mot de passe n'a pas encore été donné."""


class WrongPassword(Exception):
    """Mot de passe des profils incorrect (ou fichier abîmé)."""


_MAGIC = b"DSPROFILS1\n"
_session = {"password": None}          # mot de passe donné pendant cette session (jamais écrit sur disque)


def _enc_path(path):
    return os.path.splitext(path)[0] + ".enc"


def crypto_available():
    """Le chiffrement passe par la commande « openssl » (présente sur presque toutes les distributions)."""
    return shutil.which("openssl") is not None


def _openssl(data, password, decrypt):
    """AES-256 (dérivation PBKDF2, 600 000 tours, sel aléatoire) via openssl ; le mot de passe passe
    par un tube, jamais par la ligne de commande."""
    read_fd, write_fd = os.pipe()
    try:
        os.write(write_fd, password.encode("utf-8"))
        os.close(write_fd)
        write_fd = -1
        cmd = ["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-iter", "600000", "-salt",
               "-pass", f"fd:{read_fd}"] + (["-d"] if decrypt else [])
        res = subprocess.run(cmd, input=data, capture_output=True, pass_fds=(read_fd,))
    finally:
        os.close(read_fd)
        if write_fd >= 0:
            os.close(write_fd)
    if res.returncode != 0:
        raise WrongPassword()
    return res.stdout


def profiles_protected(path=PROFILES_FILE):
    """Les profils sont-ils enregistrés dans un fichier protégé par mot de passe ?"""
    return os.path.exists(_enc_path(path))


def session_unlocked():
    return _session["password"] is not None


def _parse_profiles(raw):
    people = [_clean_person(p, f"Personne {i + 1}") for i, p in enumerate(raw.get("people", []))
              if isinstance(p, dict)]
    if not people:
        raise ValueError("aucune personne")
    current = raw.get("current", 0)
    return {"people": people, "current": current if isinstance(current, int) and 0 <= current < len(people) else 0}


def _read_protected(path, password):
    with open(_enc_path(path), "rb") as fh:
        clear = _openssl(fh.read(), password, decrypt=True)
    if not clear.startswith(_MAGIC):
        raise WrongPassword()
    try:
        return _parse_profiles(json.loads(clear[len(_MAGIC):].decode("utf-8")))
    except (ValueError, AttributeError, UnicodeDecodeError) as exc:
        raise WrongPassword() from exc


def unlock(password, path=PROFILES_FILE):
    """Déverrouille les profils pour cette session. Lève WrongPassword si le mot de passe est faux."""
    profiles = _read_protected(path, password)
    _session["password"] = password
    return profiles


def check_password(password, path=PROFILES_FILE):
    """Vrai si ce mot de passe ouvre le fichier protégé des profils."""
    try:
        _read_protected(path, password)
        return True
    except (WrongPassword, OSError):
        return False


def change_password(profiles, old, new, path=PROFILES_FILE):
    """Change le mot de passe des profils après avoir vérifié l'ancien (WrongPassword sinon)."""
    _read_protected(path, old)
    set_protection(profiles, new, path)


def load_profiles(path=PROFILES_FILE, old_path=OLD_PROFILE_FILE):
    """Les personnes enregistrées. Reprend l'ancien profil unique (profil.json) s'il existe.
    Lève ProfilesLocked si le fichier est protégé et pas encore déverrouillé (voir unlock)."""
    if profiles_protected(path):
        if _session["password"] is None:
            raise ProfilesLocked()
        return _read_protected(path, _session["password"])
    try:
        with open(path, encoding="utf-8") as fh:
            return _parse_profiles(json.load(fh))
    except (OSError, ValueError, AttributeError):
        pass
    person = new_person("Moi")
    try:
        with open(old_path, encoding="utf-8") as fh:
            old = json.load(fh)
        person["data"].update({k: str(old.get(k, "")) for k, _ in PROFILE_KEYS if k in old})
    except (OSError, ValueError, AttributeError):
        pass
    return {"people": [person], "current": 0}


def _write_private(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as fh:
        fh.write(data)
    os.replace(tmp, path)


def _wipe(path):
    """Efface un fichier en clair (on le réécrit d'abord ; sur certains disques ou systèmes de fichiers
    — SSD, Btrfs — l'ancien contenu peut malgré tout rester récupérable un temps)."""
    try:
        size = os.path.getsize(path)
        with open(path, "r+b") as fh:
            fh.write(b"\0" * size)
            fh.flush()
            os.fsync(fh.fileno())
        os.remove(path)
    except OSError:
        pass


def save_profiles(profiles, path=PROFILES_FILE):
    """Enregistre les profils ; chiffrés si la protection est active (session déverrouillée)."""
    payload = json.dumps(profiles, ensure_ascii=False, indent=1).encode("utf-8")
    if _session["password"] is not None or profiles_protected(path):
        if _session["password"] is None:
            raise ProfilesLocked()
        _write_private(_enc_path(path), _openssl(_MAGIC + payload, _session["password"], decrypt=False))
        return
    _write_private(path, payload)


def set_protection(profiles, password, path=PROFILES_FILE, old_path=OLD_PROFILE_FILE):
    """Active (mot de passe) ou retire (None) la protection par mot de passe des profils.
    Le fichier en clair est effacé quand la protection est activée."""
    payload = json.dumps(profiles, ensure_ascii=False, indent=1).encode("utf-8")
    if password:
        _write_private(_enc_path(path), _openssl(_MAGIC + payload, password, decrypt=False))
        _session["password"] = password
        for plain in (path, old_path):
            if os.path.exists(plain):
                _wipe(plain)
    else:
        _session["password"] = None
        _write_private(path, payload)
        enc = _enc_path(path)
        if os.path.exists(enc):
            os.remove(enc)


def person_entries(person):
    """[(libellé, valeur)] des informations renseignées d'une personne, mémo compris."""
    labels = dict(PROFILE_KEYS)
    out = [(labels[k], person["data"].get(k, "")) for k, _ in PROFILE_KEYS if person["data"].get(k, "")]
    out += [(label or "Mémo", value) for label, value in person.get("memo", []) if value]
    return out


def import_vcard(path):
    """Contacts d'un fichier .vcf (exporté de KDE Contacts, Thunderbird, un téléphone…) →
    liste de personnes. Lève OSError si le fichier ne se lit pas."""
    with open(path, encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    text = re.sub(r"\r?\n[ \t]", "", text)                  # lignes repliées
    people = []
    for block in re.findall(r"BEGIN:VCARD(.*?)END:VCARD", text, re.S | re.I):
        person = new_person("")
        fn = ""
        for line in block.splitlines():
            if ":" not in line:
                continue
            head, value = line.split(":", 1)
            tag = head.split(";")[0].upper().split(".")[-1]
            value = value.replace("\\n", "\n").replace("\\,", ",").replace("\\;", ";").strip()
            data = person["data"]
            if tag == "FN":
                fn = value
            elif tag == "N":
                parts = (value.split(";") + ["", ""])[:2]
                data["nom"], data["prenom"] = parts[0].strip(), parts[1].strip()
            elif tag == "BDAY":
                m = re.match(r"(\d{4})-?(\d{2})-?(\d{2})", value)
                if m:
                    data["naissance"] = f"{m.group(3)}/{m.group(2)}/{m.group(1)}"
            elif tag == "ADR" and not data["adresse"]:
                f = (value.split(";") + [""] * 7)[:7]
                data["adresse"] = " ".join(x for x in (f[1].strip(), f[2].strip()) if x)
                data["ville"], data["cp"], data["pays"] = f[3].strip(), f[5].strip(), f[6].strip()
            elif tag == "TEL" and not data["telephone"]:
                data["telephone"] = value
            elif tag == "EMAIL" and not data["email"]:
                data["email"] = value
        person["name"] = fn or " ".join(x for x in (person["data"]["prenom"], person["data"]["nom"]) if x) or "Contact"
        people.append(person)
    return people


_STREET_TYPES = ("rue", "avenue", "av", "boulevard", "bd", "chemin", "impasse", "allée", "allee", "place",
                 "route", "square", "quai", "cours", "passage", "résidence", "residence", "lotissement",
                 "hameau", "lieu-dit", "sentier", "venelle", "cité", "cite", "villa", "ruelle", "esplanade")


def split_address(address):
    """« 12 bis rue des Lilas » → ("12", "bis", "rue", "des Lilas"). Champs inconnus : ""."""
    m = re.match(r"^\s*(\d+)\s*(bis|ter|quater|[a-d])?[\s,]+(.+)$", address or "", re.I)
    num, ext, rest = (m.group(1), m.group(2) or "", m.group(3)) if m else ("", "", (address or "").strip())
    first, _, tail = rest.partition(" ")
    if first.lower().rstrip(".") in _STREET_TYPES:
        return num, ext, first, tail.strip()
    return num, ext, "", rest


def _plain(text):
    text = unicodedata.normalize("NFD", text or "")
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in text if not unicodedata.combining(c)).lower())


_MOIS = {"janvier": 1, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6, "juillet": 7, "aout": 8,
         "septembre": 9, "octobre": 10, "novembre": 11, "decembre": 12}


def parse_date(text):
    """(jour, mois, année) lus dans une date écrite à la main : 12/03/1977, 12-03-1977, 12.03.1977,
    12 03 1977, 1977-03-12, « 12 mars 1977 » (aussi « 1er mars 1977 »). None si on ne comprend pas."""
    t = unicodedata.normalize("NFD", (text or "").strip().lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    m = re.fullmatch(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", t)
    if m:
        y, mo, d = (int(g) for g in m.groups())
    else:
        m = re.fullmatch(r"(\d{1,2})(?:er)?\s*[-/. ]\s*(\d{1,2})\s*[-/. ]\s*(\d{4})", t)
        if m:
            d, mo, y = (int(g) for g in m.groups())
        else:
            m = re.fullmatch(r"(\d{1,2})(?:er)?\s+([a-z]+)\s+(\d{4})", t)
            if not m or m.group(2) not in _MOIS:
                return None
            d, mo, y = int(m.group(1)), _MOIS[m.group(2)], int(m.group(3))
    return (d, mo, y) if 1 <= d <= 31 and 1 <= mo <= 12 else None


def guess_value(person, field, today=None):
    """Valeur probable d'un champ d'après son nom technique (« txt_CommuneAdresse » → ville).
    « » quand on ne sait pas : mieux vaut un champ vide qu'une mauvaise valeur."""
    d = defaultdict(str, person["data"])
    k = _plain(re.sub(r"\[\d+\]", "", field.get("label") or field["key"].split(".")[-1]))
    today = today or datetime.date.today()
    if field["kind"] != "text" or any(w in k for w in ("mandataire", "tiers", "conjoint", "representant", "siret", "vin")):
        return ""
    value = _guess_standard(d, k, today)
    return value or _guess_from_memo(person, k)


def _guess_from_memo(person, k):
    """Valeur d'une ligne du mémo dont le libellé ressemble au nom du champ
    (« immat » → « txt_Immatriculation »). Les libellés trop courts ne comptent pas."""
    synonyms = {"plaque": "immatriculation", "immat": "immatriculation", "plaqueimmatriculation": "immatriculation",
                "nss": "securitesociale", "secu": "securitesociale"}
    for label, value in person.get("memo", []):
        lm = _plain(label)
        if len(lm) < 3 or not value:
            continue
        lm = synonyms.get(lm, lm)
        if lm in k or (len(k) >= 5 and k in lm):
            return value
    return ""


def _guess_standard(d, k, today):
    """Valeur d'après les champs habituels du profil ; « » si le sens du champ n'est pas clair."""
    if "iban" in k:
        return d["iban"]
    if k == "bic" or k.startswith("bic") or k.endswith("bic") or "swift" in k:
        return d["bic"]
    if "immatriculation" in k or k in ("plaque", "immat"):
        return d["immatriculation"]
    if "marque" in k:
        return d["marque"]
    if "modele" in k and "vehicule" in k or k == "modele":
        return d["modele"]
    if "securitesociale" in k or k in ("nir", "numsecu", "numerosecu") or "numerodesecu" in k:
        return d["num_secu"]
    if re.search(r"(^|num|numero)cni", k) or "cartenationale" in k or "carteidentite" in k or "carted" in k and "identite" in k:
        return d["num_cni"]
    if "passeport" in k:
        return d["num_passeport"]
    if "permis" in k and "construire" not in k:
        return d["num_permis"]
    if "profession" in k or "metier" in k:
        return d["profession"]
    if "employeur" in k:
        return d["employeur"]
    nom_complet = " ".join(x for x in (d["nom"], d["prenom"]) if x)
    if "date" in k and any(w in k for w in ("declaration", "signature", "fait")):
        part = next((v for w, v in (("jour", f"{today.day:02d}"), ("mois", f"{today.month:02d}"),
                                    ("annee", f"{today.year:04d}")) if w in k), "")
        return part or today.strftime("%d/%m/%Y")
    if "naissance" in k:
        if "lieu" in k or "commune" in k or "ville" in k:
            return d["lieu_naissance"]
        if "nom" in k:
            return d["nom_naissance"] or d["nom"]
        if "date" in k or any(w in k for w in ("jour", "mois", "annee")):
            parsed = parse_date(d["naissance"])
            if parsed:
                for w, v in (("jour", f"{parsed[0]:02d}"), ("mois", f"{parsed[1]:02d}"), ("annee", f"{parsed[2]:04d}")):
                    if w in k:
                        return v
                return f"{parsed[0]:02d}/{parsed[1]:02d}/{parsed[2]:04d}"
            return d["naissance"] if not any(w in k for w in ("jour", "mois", "annee")) else ""
        return ""
    if "lieu" in k and any(w in k for w in ("declaration", "signature", "fait")):
        return d["ville"]
    # Formulaires non éditables : libellé imprimé « Fait à … le … » (mots lus près du clic)
    if re.search(r"fait(a)?le$", k) or k == "ale":              # « Fait à … le » / datFaitLe
        return today.strftime("%d/%m/%Y")
    if re.search(r"fait(a|au)$", k) or k == "lieudefait":       # « Fait à » / txtFaitA
        return d["ville"]
    if re.fullmatch(r"(num|txt)?cp", k):                         # numCP
        return d["cp"]
    if "codepostal" in k:
        return d["cp"]
    if "commune" in k or "ville" in k:
        return d["ville"]
    if "pays" in k:
        return d["pays"]
    if "tel" in k or "mobile" in k or "portable" in k:
        return d["telephone"]
    if "mail" in k or "courriel" in k:
        return d["email"]
    if any(w in k for w in ("numvoie", "typevoie", "nomvoie", "nomdelavoie", "extension")):
        num, ext, typ, nom = split_address(d["adresse"])
        if "numvoie" in k:
            return num
        if "extension" in k:
            return ext
        return typ if "typevoie" in k else nom
    if "adresse" in k and "voie" not in k:
        return d["adresse"]
    if "prenom" in k and "nom" not in k.replace("prenom", ""):
        return d["prenom"]
    if k in ("noms", "txtnoms") or "identite" in k or "raisonsociale" in k or k.endswith("nomprenom") or k.endswith("nometprenom"):
        return nom_complet
    if k in ("nom", "nomusage", "nomdefamille") or k.startswith("nom") and len(k) <= 6:
        return d["nom"]
    return ""


# ─────────────────────────────────────────────────────────────────────
# Lecture du PDF
# ─────────────────────────────────────────────────────────────────────
def _read_json(pdf_path, password=None, with_fields=False):
    """Structure du PDF (objets, pages ; et champs si with_fields) lue par qpdf.
    Sans with_fields, la partie « acroform » n'est pas demandée : plus rapide, et qpdf
    ne s'y perd pas quand le formulaire a été retiré."""
    keys = ["--json-key=qpdf", "--json-key=pages"] + (["--json-key=acroform"] if with_fields else [])
    res = pdf_finish.run_qpdf(["--json=2", "--json-stream-data=none", *keys, pdf_path], password)
    if res.returncode not in (0, 3):
        raise RuntimeError("lecture du PDF impossible : " + res.stderr.strip()[-200:])
    return json.loads(res.stdout)


def _text(value):
    """Chaîne PDF du JSON qpdf (« u:… » texte, « b:… » octets en hexadécimal) → str."""
    if not isinstance(value, str):
        return ""
    if value.startswith("u:"):
        return value[2:]
    if value.startswith("b:"):
        try:
            raw = bytes.fromhex(value[2:])
            if raw[:2] in (b"\xfe\xff", b"\xff\xfe"):
                return raw.decode("utf-16", "replace")
            return raw.decode("latin-1")
        except ValueError:
            return ""
    return ""


def _chain(objs, ref):
    """Le champ et ses parents, du plus proche au plus lointain (dictionnaires)."""
    out, seen = [], set()
    while isinstance(ref, str) and ref.endswith(" R") and ref not in seen and len(out) < 30:
        seen.add(ref)
        obj = objs.get("obj:" + ref)
        val = obj.get("value") if isinstance(obj, dict) else None
        if not isinstance(val, dict):
            break
        out.append(val)
        ref = val.get("/Parent")
    return out


def _inherit(chain, key, default=None):
    for node in chain:
        if key in node:
            return node[key]
    return default


def _page_geometry(objs, page_ref):
    """(x0, y0, x1, y1, rotation) : boîte visible de la page et rotation, en repère PDF."""
    chain = _chain(objs, page_ref)
    media = _inherit(chain, "/MediaBox") or [0, 0, 595, 842]
    box = _inherit(chain, "/CropBox") or media
    try:
        x0, y0, x1, y1 = [float(v) for v in box[:4]]
    except (TypeError, ValueError):
        x0, y0, x1, y1 = 0.0, 0.0, 595.0, 842.0
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    rot = int(_inherit(chain, "/Rotate", 0) or 0) % 360
    return x0, y0, x1, y1, rot


def _display_rect(geo, rect):
    """Rectangle PDF (x0, y0, x1, y1) → rectangle affiché (origine en haut à gauche)."""
    bx0, by0, bx1, by1, rot = geo
    wp, hp = bx1 - bx0, by1 - by0

    def point(x, y):
        u, v = x - bx0, by1 - y
        if rot == 90:
            return hp - v, u
        if rot == 180:
            return wp - u, hp - v
        if rot == 270:
            return v, wp - u
        return u, v

    xa, ya = point(rect[0], rect[1])
    xb, yb = point(rect[2], rect[3])
    return (min(xa, xb), min(ya, yb), max(xa, xb), max(ya, yb))


def scan(pdf_path, password=None):
    """Lit les champs d'un PDF. Renvoie :
      {"pages": [(largeur, hauteur), …]   taille affichée de chaque page, en points,
       "fields": [ {key, kind, page, rect, …}, … ],
       "xfa": True si le PDF est un formulaire XFA (Adobe LiveCycle),
       "xfa_only": True si c'est un XFA sans aucun champ lisible (page vide dans nos outils)}
    kind : « text », « check », « radio » ou « choice ». « key » est le nom complet du champ :
    les cases d'un même groupe de cases rondes, ou un champ répété sur plusieurs pages,
    ont la même clé."""
    doc = _read_json(pdf_path, password, with_fields=True)
    objs = doc["qpdf"][1]
    page_refs = [p["object"] for p in doc.get("pages", [])]
    geos = [_page_geometry(objs, ref) for ref in page_refs]
    sizes = []
    for bx0, by0, bx1, by1, rot in geos:
        w, h = bx1 - bx0, by1 - by0
        sizes.append((h, w) if rot in (90, 270) else (w, h))

    root = objs["obj:" + objs["trailer"]["value"]["/Root"]]["value"]
    acro = root.get("/AcroForm")
    if isinstance(acro, str):
        acro = (objs.get("obj:" + acro) or {}).get("value")
    xfa = bool(isinstance(acro, dict) and "/XFA" in acro)

    fields = []
    for f in doc.get("acroform", {}).get("fields", []):
        wref = f.get("annotation", {}).get("object")
        widget = (objs.get("obj:" + str(wref)) or {}).get("value")
        page = f.get("pageposfrom1") or 0
        if not isinstance(widget, dict) or not (1 <= page <= len(geos)):
            continue
        try:
            rect = [float(v) for v in widget["/Rect"][:4]]
        except (KeyError, TypeError, ValueError):
            continue
        chain = _chain(objs, wref)
        flags = int(f.get("fieldflags") or 0)
        ftype = f.get("fieldtype")
        field = {
            "key": f.get("fullname") or "", "widget": wref, "page": page,
            "rect": _display_rect(geos[page - 1], rect), "flags": flags,
            "readonly": bool(flags & FLAG_READONLY),
            "required": bool(flags & FLAG_REQUIRED),
            "label": f.get("alternativename") or f.get("mappingname") or "",
            "align": int(f.get("quadding") or 0),
        }
        da = _text(_inherit(chain, "/DA", "")) or ""
        parts = da.split()
        size = 0.0
        if "Tf" in parts and parts.index("Tf") >= 2:
            try:
                size = float(parts[parts.index("Tf") - 1])
            except ValueError:
                size = 0.0
        field["font_size"] = size
        if f.get("istext") or (ftype == "/Tx"):
            field.update(kind="text", multiline=bool(flags & FLAG_MULTILINE),
                         comb=bool(flags & FLAG_COMB), password=bool(flags & FLAG_PASSWORD),
                         maxlen=int(_inherit(chain, "/MaxLen", 0) or 0),
                         value=_text(f.get("value")))
        elif f.get("ischeckbox") or f.get("isradiobutton"):
            ap = widget.get("/AP") or {}
            normal = ap.get("/N") if isinstance(ap, dict) else None
            on_names = [n[1:] for n in normal if n != "/Off"] if isinstance(normal, dict) else []
            on = on_names[0] if on_names else "Yes"
            state = str(f.get("annotation", {}).get("appearancestate") or "")
            radio = bool(f.get("isradiobutton"))
            field.update(kind="radio" if radio else "check",
                         on=on, checked=bool(state) and state != "/Off",
                         mark=_mark_style(widget, radio))
        elif f.get("ischoice") or ftype == "/Ch":
            field.update(kind="choice", choices=[_text(c) if str(c).startswith(("u:", "b:")) else str(c)
                                                 for c in f.get("choices") or []],
                         editable=bool(flags & (1 << 18)), value=_text(f.get("value")))
        else:
            continue            # bouton, signature… : rien à remplir
        fields.append(field)
    fields.sort(key=lambda x: (x["page"], round(x["rect"][1] / 4), x["rect"][0]))
    return {"pages": sizes, "fields": fields, "xfa": xfa, "xfa_only": xfa and not fields}


# ─────────────────────────────────────────────────────────────────────
# Dessin des valeurs (Qt, uniquement pour fabriquer le PDF « calque »)
# ─────────────────────────────────────────────────────────────────────
def auto_font_size(field):
    """Taille du texte d'un champ : celle du PDF si elle existe, sinon d'après la hauteur."""
    height = field["rect"][3] - field["rect"][1]
    if field.get("multiline"):
        return min(field["font_size"] or 10.0, 10.0)
    size = field["font_size"] if field["font_size"] > 0 else height * 0.72
    return max(5.0, min(size, height * 0.9, 14.0))


# Style de la coche voulu par le PDF (/MK /CA : un caractère de la police ZapfDingbats)
MARK_STYLES = {"3": "check", "4": "check", "5": "cross", "6": "cross", "7": "cross", "8": "cross",
               "l": "circle", "n": "square", "u": "diamond", "H": "star"}


def _mark_style(widget, radio):
    mk = widget.get("/MK") if isinstance(widget, dict) else None
    ca = _text(mk.get("/CA")) if isinstance(mk, dict) and mk.get("/CA") else ""
    return MARK_STYLES.get(ca[:1], "circle" if radio else "check")


def draw_mark(painter, style, x0, y0, x1, y1):
    """Dessine la marque d'une case cochée (✓, ✕, ●, ■, ◆, ★) avec la couleur du crayon actuel."""
    from PyQt6.QtCore import QPointF, QRectF, Qt
    from PyQt6.QtGui import QBrush, QPen, QPolygonF
    import math
    w, h = x1 - x0, y1 - y0
    color = painter.pen().color()
    if style == "cross":
        _draw_cross(painter, x0, y0, x1, y1)
        return
    if style == "check":
        pen = QPen(color)
        pen.setWidthF(max(0.8, min(w, h) * 0.13))
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPolyline(QPolygonF([QPointF(x0 + w * 0.2, y0 + h * 0.55), QPointF(x0 + w * 0.42, y0 + h * 0.78),
                                        QPointF(x0 + w * 0.82, y0 + h * 0.22)]))
        return
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QBrush(color))
    cx, cy, r = x0 + w / 2, y0 + h / 2, min(w, h) * 0.27
    if style == "square":
        painter.drawRect(QRectF(cx - r, cy - r, 2 * r, 2 * r))
    elif style == "diamond":
        painter.drawPolygon(QPolygonF([QPointF(cx, cy - r * 1.3), QPointF(cx + r * 1.3, cy),
                                       QPointF(cx, cy + r * 1.3), QPointF(cx - r * 1.3, cy)]))
    elif style == "star":
        pts = []
        for i in range(10):
            a = -math.pi / 2 + i * math.pi / 5
            rr = r * 1.35 if i % 2 == 0 else r * 0.55
            pts.append(QPointF(cx + rr * math.cos(a), cy + rr * math.sin(a)))
        painter.drawPolygon(QPolygonF(pts))
    else:
        painter.drawEllipse(QRectF(cx - r, cy - r, 2 * r, 2 * r))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(QPen(color))


def _draw_cross(painter, x0, y0, x1, y1, width_ratio=0.12, inset=0.2):
    from PyQt6.QtCore import QPointF, Qt
    from PyQt6.QtGui import QPen
    w, h = x1 - x0, y1 - y0
    pen = QPen(painter.pen().color())
    pen.setWidthF(max(0.7, min(w, h) * width_ratio))
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    painter.setPen(pen)
    a, b = w * inset, h * inset
    painter.drawLine(QPointF(x0 + a, y0 + b), QPointF(x1 - a, y1 - b))
    painter.drawLine(QPointF(x1 - a, y0 + b), QPointF(x0 + a, y1 - b))


def draw_page(painter, fields, values, items):
    """Dessine sur la page courante les valeurs des champs (liste « fields » de cette page,
    valeurs : {clé: texte / True / export de la case ronde}) puis les éléments libres."""
    from PyQt6.QtCore import QRectF, Qt
    from PyQt6.QtGui import QBrush, QColor, QFont, QFontMetricsF, QPen
    black = QColor("#000000")
    painter.setPen(QPen(black))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    for field in fields:
        value = values.get(field["key"])
        if value in (None, "", False):
            continue
        x0, y0, x1, y1 = field["rect"]
        w, h = x1 - x0, y1 - y0
        kind = field["kind"]
        if kind == "check":
            painter.setPen(QPen(black))
            draw_mark(painter, field.get("mark", "check"), x0, y0, x1, y1)
        elif kind == "radio":
            if value == field["on"]:
                painter.setPen(QPen(black))
                draw_mark(painter, field.get("mark", "circle"), x0, y0, x1, y1)
                painter.setPen(QPen(black))
        else:
            text = str(value)
            size = auto_font_size(field)
            font = QFont()
            font.setPointSizeF(size)
            painter.setFont(font)
            painter.setPen(QPen(black))
            if field.get("password"):
                text = "•" * len(text)
            if field.get("comb") and field.get("maxlen", 0) > 0:
                cell = w / field["maxlen"]
                for i, ch in enumerate(text[:field["maxlen"]]):
                    painter.drawText(QRectF(x0 + i * cell, y0, cell, h), Qt.AlignmentFlag.AlignCenter, ch)
                continue
            align = {1: Qt.AlignmentFlag.AlignHCenter, 2: Qt.AlignmentFlag.AlignRight}.get(
                field.get("align", 0), Qt.AlignmentFlag.AlignLeft)
            if field.get("multiline"):
                painter.drawText(QRectF(x0 + 2, y0 + 1, w - 4, h - 2),
                                 align | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap, text)
                continue
            while size > 5 and QFontMetricsF(font).horizontalAdvance(text) > w - 3:
                size -= 0.5
                font.setPointSizeF(size)
                painter.setFont(font)
            painter.drawText(QRectF(x0 + 1.5, y0, w - 3, h), align | Qt.AlignmentFlag.AlignVCenter, text)
    for item in items:
        x, y, size = item["x"], item["y"], float(item.get("size", 11) or 11)
        if item["kind"] == "image":
            from PyQt6.QtGui import QImage
            img = QImage(item.get("path", ""))
            if not img.isNull() and img.width():
                painter.drawImage(QRectF(x, y, size, size * img.height() / img.width()), img)
        elif item["kind"] == "cross":
            painter.setPen(QPen(black))
            _draw_cross(painter, x, y, x + size, y + size, 0.1, 0.12)
        else:
            font = QFont()
            font.setPointSizeF(size)
            painter.setFont(font)
            painter.setPen(QPen(black))
            fm = QFontMetricsF(font)
            width = fm.horizontalAdvance(item.get("text", "")) + 4
            painter.drawText(QRectF(x, y, width, size * 1.5),
                             Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, item.get("text", ""))


def _build_overlay(sizes, out_pdf, fields, values, items):
    """PDF « calque » : une page par page du document, avec valeurs et éléments dessinés."""
    from PyQt6.QtCore import QMarginsF, QSizeF
    from PyQt6.QtGui import QPageSize, QPainter, QPdfWriter

    def page_size(w, h):
        return QPageSize(QSizeF(w, h), QPageSize.Unit.Point)

    writer = QPdfWriter(out_pdf)
    writer.setResolution(72)
    writer.setPageMargins(QMarginsF(0, 0, 0, 0))
    writer.setPageSize(page_size(*sizes[0]))
    painter = QPainter(writer)
    for i, (w, h) in enumerate(sizes):
        if i:
            writer.setPageSize(page_size(w, h))
            writer.newPage()
        draw_page(painter, [f for f in fields if f["page"] == i + 1], values,
                  [it for it in items if it["page"] == i + 1])
    painter.end()


# ─────────────────────────────────────────────────────────────────────
# Écriture
# ─────────────────────────────────────────────────────────────────────
def copy_for_display(src_pdf, dst_pdf, fields):
    """Copie du PDF pour l'affichage dans la fenêtre du formulaire : les champs remplissables y sont
    masqués (leur dessin d'origine ferait doublon sous les vrais champs de saisie posés par-dessus,
    comme le font les lecteurs de formulaires). Le fichier de l'utilisateur n'est pas touché."""
    doc = _read_json(src_pdf)
    objs = doc["qpdf"][1]
    updates = {}
    for field in fields:
        if field.get("readonly"):
            continue
        ref = field.get("widget")
        val = (objs.get("obj:" + ref) or {}).get("value") if ref else None
        if isinstance(val, dict):
            val = dict(val)
            val["/F"] = int(val.get("/F") or 0) | 2          # 2 = annotation cachée
            updates[ref] = val
    if not updates:
        return False
    _write_update(updates, dst_pdf, src_pdf)
    return True


def _write_update(objs_updates, dst_pdf, src_pdf, extra_args=()):
    update = {"qpdf": [{"jsonversion": 2, "pushedinheritedpageresources": False, "calledgetallpages": False},
                       {"obj:" + ref: {"value": value} for ref, value in objs_updates.items()}]}
    json_path = dst_pdf + ".maj.json"
    try:
        with open(json_path, "w", encoding="utf-8") as fh:
            json.dump(update, fh)
        res = pdf_finish.run_qpdf(["--update-from-json=" + json_path, *extra_args, src_pdf, dst_pdf])
    finally:
        try:
            os.remove(json_path)
        except OSError:
            pass
    if res.returncode not in (0, 3) or not os.path.isfile(dst_pdf):
        raise RuntimeError("écriture du formulaire impossible : " + res.stderr.strip()[-200:])


def _strip_forms(src_pdf, dst_pdf):
    """Retire les champs (widgets) de toutes les pages et le formulaire (AcroForm, XFA)."""
    doc = _read_json(src_pdf)
    objs = doc["qpdf"][1]

    def val(ref):
        return (objs.get("obj:" + ref) or {}).get("value") if isinstance(ref, str) else None

    updates = {}
    for page in doc.get("pages", []):
        pref = page["object"]
        pval = val(pref)
        if not isinstance(pval, dict) or "/Annots" not in pval:
            continue
        annots = pval["/Annots"]
        if isinstance(annots, str):
            annots = val(annots)
        if not isinstance(annots, list):
            continue
        kept = [a for a in annots if not (isinstance(val(a), dict) and val(a).get("/Subtype") == "/Widget")]
        if len(kept) == len(annots):
            continue
        # on réécrit la page elle-même (la liste est une valeur directe) : qpdf ignore le
        # remplacement d'une liste vide quand elle est un objet à part
        new_page = copy.deepcopy(updates.get(pref, pval))
        if kept:
            new_page["/Annots"] = kept
        else:
            new_page.pop("/Annots", None)
        updates[pref] = new_page
    root_ref = objs["trailer"]["value"]["/Root"]
    root = copy.deepcopy(val(root_ref))
    for key in ("/AcroForm", "/NeedsRendering", "/Perms"):    # /Perms : signature de droits d'Adobe Reader, invalide après modification
        root.pop(key, None)
    updates[root_ref] = root
    _write_update(updates, dst_pdf, src_pdf)


def _set_values(src_pdf, dst_pdf, fields, values):
    """Mode « modifiable » : écrit les valeurs dans les champs, qui restent remplissables."""
    doc = _read_json(src_pdf)
    objs = doc["qpdf"][1]
    updates = {}

    def node_for(wref):
        """Le nœud qui porte le nom et la valeur : le champ lui-même ou son parent portant /T."""
        ref = wref
        for _ in range(30):
            val = (objs.get("obj:" + ref) or {}).get("value", {})
            if "/T" in val or not isinstance(val.get("/Parent"), str):
                return ref
            ref = val["/Parent"]
        return wref

    def edit(ref):
        if ref not in updates:
            updates[ref] = copy.deepcopy(objs["obj:" + ref]["value"])
        return updates[ref]

    for f in fields:
        value = values.get(f["key"])
        node = edit(node_for(f["widget"]))
        if f["kind"] in ("text", "choice"):
            node["/V"] = "u:" + str(value or "")
        elif f["kind"] == "check":
            on = bool(value)
            state = "/" + f["on"] if on else "/Off"
            node["/V"] = state
            edit(f["widget"])["/AS"] = state
        elif f["kind"] == "radio":
            chosen = bool(value) and value == f["on"]
            edit(f["widget"])["/AS"] = "/" + f["on"] if chosen else "/Off"
            if value:
                node["/V"] = "/" + str(value)
    root_ref = objs["trailer"]["value"]["/Root"]
    root = copy.deepcopy(objs["obj:" + root_ref]["value"])
    acro = root.get("/AcroForm")
    if isinstance(acro, str):
        acro_val = edit(acro)
        acro_val["/NeedAppearances"] = True
        acro_val.pop("/XFA", None)
    elif isinstance(acro, dict):
        acro["/NeedAppearances"] = True
        acro.pop("/XFA", None)
        updates[root_ref] = root
    root.pop("/NeedsRendering", None)
    root.pop("/Perms", None)
    updates[root_ref] = root
    if isinstance(acro, str):
        updates[root_ref] = root
    _write_update(updates, dst_pdf, src_pdf, ["--generate-appearances"])


def fill(src_pdf, dst_pdf, values, items, work_dir, keep_editable=False):
    """Écrit dst_pdf à partir de src_pdf.
      values : {clé du champ: texte, True/False (case), export de la case ronde choisie}
      items  : éléments libres [{"page": 1, "kind": "text"|"cross", "x", "y", "size", "text"}]
      keep_editable : True → champs écrits mais laissés remplissables ; False → tout aplati.
    Lève RuntimeError (message en français) en cas d'échec."""
    items = [it for it in items if it["kind"] in ("cross", "image") or (it.get("text") or "").strip()]
    temp = []

    def tmp(name):
        path = os.path.join(work_dir, "formulaire-" + name)
        temp.append(path)
        return path

    try:
        # qpdf ignore certaines modifications d'objets rangés dans des « flux d'objets »
        # (cas des cerfa d'Adobe) : on les range d'abord à plat. Les champs sont lus
        # APRÈS, car la numérotation des objets change.
        current = tmp("plat.pdf")
        res = pdf_finish.run_qpdf(["--object-streams=disable", src_pdf, current])
        if res.returncode not in (0, 3) or not os.path.isfile(current):
            raise RuntimeError("préparation du PDF impossible : " + res.stderr.strip()[-200:])
        info = scan(current)
        fields = [f for f in info["fields"] if not f["readonly"]]
        if keep_editable and fields:
            step = tmp("valeurs.pdf")
            _set_values(current, step, fields, values)
            current = step
            if items:                       # éléments libres : calque posé par-dessus
                current = _overlay(current, tmp("libres.pdf"), info["pages"], [], {}, items, tmp)
        else:
            has_draw = items or any(values.get(f["key"]) not in (None, "", False) for f in fields)
            if has_draw:
                current = _overlay(current, tmp("calque-ok.pdf"), info["pages"], fields, values, items, tmp)
            if info["fields"] or info["xfa"]:
                step = tmp("aplati.pdf")
                _strip_forms(current, step)
                current = step
        # actions automatiques dangereuses (lancer un programme, script à l'ouverture…) : retirées ;
        # les scripts de calcul des champs restent (formulaire gardé modifiable)
        sans_actions = tmp("sans-actions.pdf")
        try:
            if pdf_finish.neutralize_actions(current, sans_actions):
                current = sans_actions
        except RuntimeError:
            pass                            # le fichier reste valide : on enregistre quand même
        shutil.copyfile(current, dst_pdf)
    finally:
        for path in temp:
            try:
                os.remove(path)
            except OSError:
                pass
    ok, _pages = pdf_finish.check_pdf(dst_pdf)
    if not ok:
        raise RuntimeError("le PDF obtenu n'est pas valide")


def _overlay(src, dst, sizes, fields, values, items, tmp):
    """Pose un calque (valeurs + éléments) sur src, écrit dst. Les pages tournées sont
    d'abord redressées pour que le calque tombe au bon endroit."""
    layer = tmp("calque.pdf")
    _build_overlay(sizes, layer, fields, values, items)
    base = src
    if any(_page_geometry_rot(src)):
        base = tmp("droit.pdf")
        res = pdf_finish.run_qpdf(["--flatten-rotation", src, base])
        if res.returncode not in (0, 3):
            raise RuntimeError("préparation des pages impossible : " + res.stderr.strip()[-200:])
    res = pdf_finish.run_qpdf([base, "--overlay", layer, "--", dst])
    if res.returncode not in (0, 3) or not os.path.isfile(dst):
        raise RuntimeError("pose du texte impossible : " + res.stderr.strip()[-200:])
    return dst


def _page_geometry_rot(pdf_path):
    doc = _read_json(pdf_path)
    objs = doc["qpdf"][1]
    return [_page_geometry(objs, p["object"])[4] for p in doc.get("pages", [])]
