#!/usr/bin/env python3
"""Assistant IA local de l'éditeur PDF : détection de données personnelles et client Ollama.

Ce module n'utilise pas Qt : il se teste seul. Tout reste sur l'ordinateur (Ollama écoute en local).
 - find_patterns()  : données à format reconnaissable (IBAN, téléphone, e-mail, plaque, n° de sécurité
                      sociale, carte bancaire, code postal) - fonctionne SANS IA.
 - OllamaClient     : dialogue avec Ollama (version, modèles, génération JSON, image possible).
 - ai_find_personal : noms et adresses repérés par l'IA, vérifiés mot à mot dans le texte.
 - spans_to_boxes   : retrouve les rectangles des mots qui portent un passage de texte.
"""
import base64
import json
import os
import re
import urllib.error
import urllib.request

try:                                                       # textes affichés : traduits avant d'être assemblés
    from i18n import tr, langue as _langue
except ImportError:
    def tr(x):
        return x

    def _langue():
        return "fr"


def _en():
    """Vrai quand le logiciel est utilisé en anglais : l'IA doit alors répondre en anglais."""
    return _langue() == "en"


_CONSIGNE_EN = (" IMPORTANT: the software is used in English. Write every sentence of your answer (summary, points, "
                "answers, opinions, questions) in ENGLISH, even if the document is in another language. Keep the JSON keys "
                "exactly as given above. Quotations copied from the document stay word for word in the document's language.")


def _sortie(system):
    """Consigne envoyée au modèle : en anglais, on lui demande de répondre en anglais."""
    return system.replace("en français", "en anglais") + _CONSIGNE_EN if _en() else system

MODEL_DEFAULT = "gemma4:12b"            # modèle fixe de l'assistant (vision + français)
OLLAMA_URL = "http://127.0.0.1:11434"

KIND_LABELS = {
    "iban": "IBAN", "tel": "Téléphone", "mail": "E-mail", "plaque": "Plaque d'immatriculation",
    "secu": "N° de sécurité sociale", "carte": "Carte bancaire", "cp": "Code postal",
    "nom": "Nom (IA)", "adresse": "Adresse (IA)",
    "nom_champ": "Nom (champ « Nom / Prénom »)", "adresse_champ": "Adresse (champ « Adresse »)",
    "naissance": "Date de naissance (champ)", "immat": "N° d'immatriculation (champ)",
    "zone": "Zone d'un champ (texte non lu : à vérifier)", "signature": "Zone de signature (à vérifier)",
}
# Types cochés d'office dans la fenêtre de validation (le code postal, trop courant, ne l'est pas).
KIND_DEFAULT_ON = {"iban": True, "tel": True, "mail": True, "plaque": True, "secu": True, "carte": True,
                   "cp": False, "nom": True, "adresse": True,
                   "nom_champ": True, "adresse_champ": True, "naissance": True, "immat": True,
                   "zone": True, "signature": True}


CONFIG_DIR = os.path.expanduser("~/.config/dolphin-scripts")
FLAG_FILE = os.path.join(CONFIG_DIR, "assistant_ia_actif")      # créé par l'installeur si l'option est cochée
MODEL_FILE = os.path.join(CONFIG_DIR, "assistant_ia_modele.txt")  # modèle choisi (une ligne), facultatif


def ai_enabled():
    """L'assistant IA a été installé (case cochée dans l'installeur) ou forcé par DOLPHIN_AI=1."""
    return os.path.exists(FLAG_FILE) or os.environ.get("DOLPHIN_AI") == "1"


def ai_model():
    """Modèle Ollama utilisé : variable DOLPHIN_AI_MODEL, sinon fichier de réglage, sinon le modèle fixe."""
    m = os.environ.get("DOLPHIN_AI_MODEL", "").strip()
    if not m:
        try:
            with open(MODEL_FILE, encoding="utf-8") as fh:
                m = fh.read().strip()
        except OSError:
            m = ""
    return m or MODEL_DEFAULT


# ---------- contrôles de validité (évitent de masquer un simple nombre) ----------

def iban_ok(s):
    s = re.sub(r"\s", "", s).upper()
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{10,30}", s):
        return False
    s = s[4:] + s[:4]
    return int("".join(str(int(c, 36)) for c in s)) % 97 == 1


def luhn_ok(digits):
    d = [int(c) for c in digits][::-1]
    return (sum(d[0::2]) + sum((2 * x if x < 5 else 2 * x - 9) for x in d[1::2])) % 10 == 0


def nir_ok(s):
    """N° de sécurité sociale : 13 chiffres + clé de 2 chiffres (Corse : 2A -> 19, 2B -> 18)."""
    t = re.sub(r"\s", "", s).upper()
    if len(t) == 13:
        return True                          # sans clé : on ne peut pas contrôler, la forme suffit
    if len(t) != 15:
        return False
    body, key = t[:13], t[13:]
    body = body.replace("2A", "19").replace("2B", "18")
    if not body.isdigit() or not key.isdigit():
        return False
    return 97 - (int(body) % 97) == int(key)


# ---------- détection par motifs ----------

_PATTERNS = [
    ("iban", re.compile(r"(?<![A-Za-z0-9])[A-Z]{2}\d{2}(?:[ ]?[A-Z0-9]{4}){2,7}(?:[ ]?[A-Z0-9]{1,4})?(?![A-Za-z0-9])"), iban_ok),
    ("mail", re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}"), None),
    ("tel", re.compile(r"(?<![\d])(?:(?:\+|00)33[ .]?\(?0?\)?|0)[1-9](?:[ .\-]?\d{2}){4}(?![\d])"), None),
    ("plaque", re.compile(r"(?<![A-Za-z0-9])[A-Z]{2}[- ]?\d{3}[- ]?[A-Z]{2}(?![A-Za-z0-9])"), None),
    ("secu", re.compile(r"(?<!\d)[12][ ]?\d{2}[ ]?(?:0[1-9]|1[0-2]|[2-9]\d)[ ]?(?:\d{2}|2[AB])[ ]?\d{3}[ ]?\d{3}(?:[ ]?\d{2})?(?!\d)"), nir_ok),
    ("carte", re.compile(r"(?<!\d)\d{4}[ \-]?\d{4}[ \-]?\d{4}[ \-]?\d{1,7}(?!\d)"),
     lambda s: 13 <= len(re.sub(r"\D", "", s)) <= 19 and luhn_ok(re.sub(r"\D", "", s))),
    ("cp", re.compile(r"(?<!\d)\d{5}(?=[ ]+[A-ZÉÈÀ][A-Za-zÉÈÀéèêàîïôùç'\-]{2,})"), None),
]


def find_patterns(text):
    """Passages sensibles à format connu : liste de (début, fin, type) triée, sans chevauchement."""
    found = []
    for kind, rx, check in _PATTERNS:
        for m in rx.finditer(text):
            if check is not None and not check(m.group(0)):
                continue
            found.append((m.start(), m.end(), kind))
    found.sort(key=lambda t: (t[0], -(t[1] - t[0])))
    out = []
    for s, e, k in found:                    # le premier (le plus long) gagne en cas de chevauchement
        if out and s < out[-1][1]:
            continue
        out.append((s, e, k))
    return out


# ---------- Ollama ----------

class OllamaError(Exception):
    """Ollama absent, trop ancien, modèle manquant, ou réponse inutilisable (message lisible)."""


_USED_MODELS = set()          # modèles réellement sollicités par cette session de l'éditeur


class OllamaClient:
    def __init__(self, url=OLLAMA_URL, model=MODEL_DEFAULT):
        self.url = url.rstrip("/")
        self.model = model

    def _req(self, path, payload=None, timeout=10):
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(self.url + path, data=data,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            try:
                msg = json.loads(e.read().decode("utf-8")).get("error", "")
            except Exception:                # noqa: BLE001
                msg = ""
            raise OllamaError(msg or f"Ollama a répondu une erreur ({e.code}).") from e
        except (urllib.error.URLError, OSError, ValueError) as e:
            raise OllamaError("Ollama ne répond pas (est-il lancé ?).") from e

    def version(self):
        return self._req("/api/version").get("version", "")

    def models(self):
        return [m.get("name", "") for m in self._req("/api/tags").get("models", [])]

    def has_model(self):
        want = self.model if ":" in self.model else self.model + ":latest"
        return any(n == want or n == self.model for n in self.models())

    def check(self):
        """Lève OllamaError avec une explication claire si l'assistant n'est pas prêt."""
        self.version()
        if not self.has_model():
            raise OllamaError(f"Le modèle « {self.model} » n'est pas installé dans Ollama "
                              f"(commande : ollama pull {self.model}).")

    def unload(self):
        """Décharge le modèle de la mémoire (RAM / carte graphique) tout de suite, sans arrêter Ollama.
        Silencieux : à la fermeture de l'éditeur, une erreur ici ne doit rien bloquer."""
        try:
            self._req("/api/generate", {"model": self.model, "keep_alive": 0}, timeout=5)
        except OllamaError:
            pass

    def generate_json(self, system, user, image_path=None, timeout=600, retries=1, think=False):
        """Demande une réponse JSON ; renvoie l'objet décodé. Le modèle ne doit rien inventer :
        température 0, format JSON imposé. Image facultative (modèle avec vision).
        think=False : sans « réflexion » du modèle (10 à 15 fois plus rapide, et la réponse n'est plus coupée par la
        limite de longueur) ; think=True : mode soigné, plus lent, avec une limite de longueur élargie."""
        msg = {"role": "user", "content": user}
        if image_path:
            with open(image_path, "rb") as fh:
                msg["images"] = [base64.b64encode(fh.read()).decode("ascii")]
        _USED_MODELS.add((self.url, self.model))
        payload = {"model": self.model, "stream": False, "format": "json", "keep_alive": "10m", "think": bool(think),
                   "options": {"temperature": 0, "num_ctx": 8192, "num_predict": 12288 if think else 4096},
                   "messages": [{"role": "system", "content": system}, msg]}
        last = None
        for _ in range(retries + 1):
            try:
                r = self._req("/api/chat", payload, timeout=timeout)
            except OllamaError as e:
                if "think" not in str(e).lower() or "think" not in payload:
                    raise
                payload.pop("think")            # modèle sans mode réflexion : on réessaie sans ce réglage
                r = self._req("/api/chat", payload, timeout=timeout)
            txt = (r.get("message") or {}).get("content", "")
            obj = loose_json(txt)
            if obj is not None:
                return obj
            last = ValueError("réponse non lisible")
            _log_bad_reply(self.model, txt)
        raise OllamaError("Réponse de l'IA illisible (le texte reçu est gardé dans "
                          "~/.cache/dolphin-scripts/ia-derniere-reponse.txt).") from last


def loose_json(txt):
    """Décode la réponse JSON d'un modèle, même un peu abîmée : texte autour, bloc ```json, retours à la ligne
    dans une chaîne, réponse coupée en route (on garde alors les éléments complets). None si rien de lisible."""
    txt = (txt or "").strip()
    if not txt:
        return None
    txt = re.sub(r"^```(?:json)?\s*|\s*```$", "", txt)
    for cand in (txt, txt[txt.find("{"):txt.rfind("}") + 1] if "{" in txt else ""):
        if cand:
            try:
                return json.loads(cand, strict=False)
            except ValueError:
                pass
    # réponse coupée : on récupère les objets {...} complets d'un tableau
    objs = []
    for m in re.finditer(r"\{[^{}]*\}", txt):
        try:
            o = json.loads(m.group(0), strict=False)
        except ValueError:
            continue
        if isinstance(o, dict):
            objs.append(o)
    if objs:
        key = re.search(r'"(\w+)"\s*:\s*\[', txt)
        return {key.group(1) if key else "corrections": objs}
    return None


def _log_bad_reply(model, txt):
    """Garde la dernière réponse illisible pour pouvoir comprendre ce qui s'est passé."""
    try:
        d = os.path.join(os.path.expanduser("~"), ".cache", "dolphin-scripts")
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "ia-derniere-reponse.txt"), "w", encoding="utf-8") as fh:
            fh.write(f"modèle : {model}\n\n{txt}\n")
    except OSError:
        pass


_SYS_PERSONAL = (
    "Tu repères des données personnelles dans un texte français issu d'un document. "
    "Réponds UNIQUEMENT en JSON : {\"items\": [{\"text\": \"...\", \"kind\": \"nom\" ou \"adresse\"}]}. "
    "« nom » = nom et prénom d'une personne (pas le nom d'une entreprise, d'une ville ou d'un produit). "
    "« adresse » = adresse postale (numéro, rue, éventuellement code postal et ville). "
    "Recopie chaque passage EXACTEMENT comme dans le texte, sans le modifier ni le compléter. "
    "N'invente rien : si tu n'es pas sûr, ne le mets pas. Si rien, réponds {\"items\": []}. "
    "Une adresse est souvent écrite sur plusieurs lignes (numéro et rue, puis code postal et ville) : signale chaque ligne d'adresse, "
    "y compris celle de l'expéditeur en haut du courrier, comme un passage « adresse » séparé."
)


_SYS_PERSONAL_EN = (
    "You spot personal data in a text taken from a document (in any language). "
    "Answer ONLY in JSON: {\"items\": [{\"text\": \"...\", \"kind\": \"nom\" or \"adresse\"}]}. "
    "\"nom\" = first and last name of a person (not the name of a company, a city or a product). "
    "\"adresse\" = postal address (number, street, possibly postcode and city). "
    "Copy each passage EXACTLY as in the text, without changing or completing it. "
    "Invent nothing: if you are not sure, leave it out. If nothing, answer {\"items\": []}. "
    "An address is often written on several lines (number and street, then postcode and city): report each address line, "
    "including the sender's address at the top of a letter, as a separate \"adresse\" passage."
)


def ai_find_personal(text, client, chunk=3500):
    """Noms et adresses vus par l'IA : liste de (début, fin, type). Chaque passage est vérifié :
    s'il n'apparaît pas tel quel dans le texte, il est écarté (aucune invention possible)."""
    out = []
    for i in range(0, len(text), chunk):
        part = text[i:i + chunk]
        # coupe au dernier retour à la ligne pour ne pas casser un nom
        if i + chunk < len(text) and "\n" in part:
            part = part[:part.rindex("\n")]
        r = client.generate_json(_SYS_PERSONAL_EN if _en() else _SYS_PERSONAL, part)
        items = r.get("items", []) if isinstance(r, dict) else []
        for it in items:
            if not isinstance(it, dict):
                continue
            t = str(it.get("text", "")).strip()
            kind = it.get("kind") if it.get("kind") in ("nom", "adresse") else "nom"
            if len(t) < 3:
                continue
            start = 0
            while True:
                p = text.find(t, start)
                if p < 0:
                    break
                out.append((p, p + len(t), kind))
                start = p + len(t)
    out.sort()
    res = []
    for s, e, k in out:
        if res and s < res[-1][1]:
            continue
        res.append((s, e, k))
    return res


# ---------- du texte aux rectangles ----------

def words_text(words):
    """Texte d'une page à partir de ses mots [(rect, texte)] : mots séparés par une espace, retour à la
    ligne quand la ligne change. Renvoie (texte, positions) ; positions[i] = (début, fin) du mot i."""
    parts, pos, cur = [], [], 0
    prev = None
    for rect, t in words:
        x, y, w, h = rect
        if prev is not None:
            py, ph = prev
            sep = "\n" if abs((y + h / 2) - (py + ph / 2)) > 0.6 * max(h, ph) else " "
            parts.append(sep)
            cur += 1
        pos.append((cur, cur + len(t)))
        parts.append(t)
        cur += len(t)
        prev = (y, h)
    return "".join(parts), pos


def spans_to_boxes(words, pos, start, end, pad=1.0):
    """Rectangles (x, y, w, h) couvrant les mots qui recouvrent [start, end) : un par ligne."""
    idx = [i for i, (a, b) in enumerate(pos) if a < end and b > start]
    lines = []
    for i in idx:
        x, y, w, h = words[i][0]
        if lines and abs((y + h / 2) - (lines[-1][1] + lines[-1][3] / 2)) <= 0.6 * max(h, lines[-1][3]) \
                and x >= lines[-1][0]:
            x0, y0, w0, h0 = lines[-1]
            nx0, ny0 = min(x0, x), min(y0, y)
            nx1, ny1 = max(x0 + w0, x + w), max(y0 + h0, y + h)
            lines[-1] = [nx0, ny0, nx1 - nx0, ny1 - ny0]
        else:
            lines.append([x, y, w, h])
    return [(x - pad, y - pad, w + 2 * pad, h + 2 * pad) for x, y, w, h in lines]


# ---------- champs étiquetés d'un formulaire (sans IA) ----------
# Sur un formulaire (feuille de soins, cerfa…), la valeur écrite à droite de « Nom-Prénom », « Adresse »,
# « Date de naissance » ou « N° d'immatriculation » est une donnée personnelle, même sans format reconnaissable.

_LABEL_WORDS = {
    "nom-prenom": "nom_champ", "nom-prénom": "nom_champ", "prenom": "nom_champ", "prénom": "nom_champ",
    "nom": "nom_champ", "adresse": "adresse_champ", "domicile": "adresse_champ",
    "naissance": "naissance", "immatriculation": "immat", "signature": "signature",
}


_NOT_VALUES = {"date", "de", "du", "des", "le", "la", "les", "et", "ou", "si", "oui", "non", "numero", "lieu", "code", "ville",
               "profession", "telephone", "tel", "email", "e-mail", "signature", "nom", "prenom", "adresse", "suivi",
               "s'il", "il", "y", "a", "sexe", "pays", "n", "no", "n°", "ne", "nee", "ne(e)"}


def _norm_label(t):
    import unicodedata
    t = unicodedata.normalize("NFD", t.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return t.strip(" :;.,()[]|_*'\"«»")


def _is_filler(t):
    """Trait de cadre, points de conduite, case : rien d'écrit."""
    return not any(c.isalnum() for c in t) or len(set(t)) == 1 and not t.isalnum()


def _zone_after(words, ln, end, max_w, vspan):
    """Rectangle (x, y, w, h) à droite du dernier mot d'étiquette `end` de la ligne ln : jusqu'au mot suivant
    de la ligne, ou max_w hauteurs de ligne. vspan = (haut, bas) en hauteurs de ligne, depuis le haut de l'étiquette."""
    lx, ly, lw, lh = words[ln["idx"][end]][0]
    x0 = lx + lw + 0.5 * lh
    x1 = x0 + max_w * lh
    for j in ln["idx"][end + 1:]:
        nx = words[j][0][0]
        if nx > x0 + 4 * lh:
            x1 = min(x1, nx - 0.3 * lh)
            break
    if x1 - x0 < 5 * lh:
        return None
    return (x0, ly + vspan[0] * lh, x1 - x0, (vspan[1] - vspan[0]) * lh)


def _words_in_zone(words, zone, skip=()):
    """Nombre de mots lus (hors traits de cadre) dont le centre tombe dans le rectangle `zone`."""
    zx, zy, zw, zh = zone
    n = 0
    for i, ((x, y, w, h), t) in enumerate(words):
        if i in skip or _is_filler(t):
            continue
        cx, cy = x + w / 2, y + h / 2
        if zx <= cx <= zx + zw and zy <= cy <= zy + zh:
            n += 1
    return n


def find_labeled(words):
    """Valeurs écrites à droite des étiquettes d'un formulaire. words = [(rect(x,y,w,h), texte)].
    Renvoie [{"kind", "text", "boxes": [(x,y,w,h)...]}] ; chaque valeur est proposée, jamais masquée d'office."""
    if not words:
        return []
    order = sorted(range(len(words)), key=lambda i: (words[i][0][1] + words[i][0][3] / 2, words[i][0][0]))
    lines = []                                    # lignes = listes d'indices de mots, de gauche à droite
    for i in order:
        x, y, w, h = words[i][0]
        cy = y + h / 2
        for ln in lines:
            ly, lh = ln["cy"], ln["h"]
            if abs(cy - ly) <= 0.6 * max(h, lh):
                ln["idx"].append(i)
                break
        else:
            lines.append({"cy": cy, "h": h, "idx": [i]})
    for ln in lines:
        ln["idx"].sort(key=lambda i: words[i][0][0])
    norm = [_norm_label(t) for _r, t in words]

    def _dans_une_phrase(ln, k):
        """« le nom est… », « Nom, téléphone… » ou « écrit après « Nom : » » : on parle du champ, ce n'en est pas un."""
        suite = [words[i][1].strip() for i in ln["idx"][k:k + 4]]
        avant = norm[ln["idx"][k - 1]] if k else ""
        if (suite[0].islower() and avant in ("le", "la", "les", "un", "une", "du", "au", "ce", "cette", "votre", "son", "sa")
                and ":" not in "".join(suite[:2])):
            return True
        if suite[0].endswith(",") and len(suite) > 1 and not _norm_label(suite[1]).startswith("prenom"):
            return True
        for t in suite:                               # guillemet fermant juste après l'étiquette (et son « : »)
            if "»" in t or "”" in t:
                return True
            if t is not suite[0] and not _is_filler(t):
                return False
        return False

    def label_at(ln, k):
        """Type d'étiquette si le mot k de la ligne en est une (« nom », « adresse », « date de naissance »…)."""
        n = norm[ln["idx"][k]]
        if n in ("nom-prenom", "prenom", "nom", "adresse", "domicile", "naissance", "immatriculation", "signature"):
            if n == "nom" and k + 1 < len(ln["idx"]):
                nxt = norm[ln["idx"][k + 1]]
                if nxt in ("du", "d", "commercial", "usuel", "marital", "propre") or nxt.startswith("d'"):
                    return None                       # « du nom d'usage », « nom commercial » : explications, pas une étiquette
            if _dans_une_phrase(ln, k):
                return None
            return _LABEL_WORDS[n]
        return None

    def take_value(ln, start):
        """Mots écrits après l'étiquette, jusqu'au prochain grand blanc ou à la prochaine étiquette."""
        got, prev = [], None
        for k in range(start, len(ln["idx"])):
            i = ln["idx"][k]
            x, y, w, h = words[i][0]
            if label_at(ln, k) is not None or norm[i] in ("de", "le", "la", "du", "des") and not got:
                if got:
                    break
                continue
            if _is_filler(words[i][1]):
                continue                              # trait de cadre ou points : on passe, sans compter comme mot
            lim = 14 * h if prev is None else 2.6 * max(h, prev[3])
            ref_right = (prev[0] + prev[2]) if prev is not None else None
            if ref_right is not None and x - ref_right > lim:
                break
            if prev is None and start > 0:
                ex = words[ln["idx"][start - 1]][0]
                if x - (ex[0] + ex[2]) > lim:
                    break
            got.append(i)
            prev = words[i][0]
        return got

    found = []
    for li, ln in enumerate(lines):
        for k in range(len(ln["idx"])):
            kind = label_at(ln, k)
            if kind is None:
                continue
            # étiquette de plusieurs mots (« Date de naissance », « N° d'immatriculation ») : on part après le dernier
            end = k
            while end + 1 < len(ln["idx"]) and label_at(ln, end + 1) is not None and kind == "nom_champ":
                end += 1
            got = take_value(ln, end + 1)
            while got and norm[got[0]] in _NOT_VALUES:
                got = got[1:]
            if kind == "signature":
                # La signature est manuscrite : aucun texte à lire. On propose la zone à droite de l'étiquette.
                zone = _zone_after(words, ln, end, 16.0, (-2.0, 6.0))
                # « signature » au milieu d'une phrase, ou zone qui recouvre du texte lu : ce n'est pas un cadre vide
                if zone and (_words_in_zone(words, zone, set(ln["idx"][:end + 1])) >= 8
                             or sum(1 for j in ln["idx"][end + 1:] if not _is_filler(words[j][1]) and zone[0] <= words[j][0][0] <= zone[0] + zone[2]) >= 2):
                    zone = None
                if zone:
                    found.append({"kind": "signature", "text": "à droite de « " + words[ln["idx"][k]][1] + " »",
                                  "boxes": [zone]})
                continue
            if not got or not any(t[:1].isupper() or any(c.isdigit() for c in t)
                                  for t in (words[i][1] for i in got)):
                if kind in ("nom_champ", "adresse_champ", "naissance") and not got:
                    # Étiquette lue mais valeur illisible pour l'OCR (écrite dans un ovale, au stylo…) : on propose la zone.
                    zone = _zone_after(words, ln, end, 26.0, (-0.6, 3.6) if kind == "adresse_champ" else (-0.5, 1.9))
                    if zone and _words_in_zone(words, zone, set(ln["idx"][:end + 1])) >= 3:
                        zone = None                   # du texte lu occupe déjà cette zone : pas un champ resté vide
                    if zone:
                        found.append({"kind": "zone", "text": "à droite de « " + words[ln["idx"][k]][1] + " »",
                                      "boxes": [zone]})
                continue
            idxs = list(got)
            if kind == "adresse_champ":
                x0 = words[got[0]][0][0]
                h0 = words[got[0]][0][3]
                last_cy = ln["cy"]
                for nl in lines[li + 1:li + 3]:
                    if nl["cy"] - last_cy > 2.8 * max(h0, nl["h"]) or not nl["idx"]:
                        break
                    first = [i for i in nl["idx"] if abs(words[i][0][0] - x0) <= 4 * h0]
                    if not first or any(label_at(nl, kk) for kk in range(len(nl["idx"]))):
                        break
                    start = nl["idx"].index(first[0])
                    more = take_value(nl, start - 1 if start else 0) if start else take_value(nl, 0)
                    more = [i for i in more if i not in idxs]
                    if not more:
                        break
                    idxs += more
                    last_cy = nl["cy"]
            kind_out = kind
            boxes = []
            for i in idxs:
                x, y, w, h = words[i][0]
                for b in boxes:
                    if abs((y + h / 2) - (b[1] + b[3] / 2)) <= 0.6 * max(h, b[3]):
                        nx0, ny0 = min(b[0], x), min(b[1], y)
                        nx1, ny1 = max(b[0] + b[2], x + w), max(b[1] + b[3], y + h)
                        b[:] = [nx0, ny0, nx1 - nx0, ny1 - ny0]
                        break
                else:
                    boxes.append([x, y, w, h])
            found.append({"kind": kind_out, "text": " ".join(words[i][1] for i in idxs),
                          "boxes": [(x - 1.0, y - 1.0, w + 2.0, h + 2.0) for x, y, w, h in boxes]})
    return found


def _overlaps(a, b):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah


def detect_page(words, client=None):
    """Détection complète d'une page. words = [(rect(x,y,w,h), texte)].
    Renvoie [{"kind", "text", "boxes": [(x,y,w,h)...]}]. L'IA (client) est facultative.
    Les erreurs de l'IA ne bloquent pas les motifs : elles sont renvoyées via l'exception OllamaError
    seulement si `client` est fourni et que rien n'a pu être fait."""
    text, pos = words_text(words)
    spans = list(find_patterns(text))
    ai_error = None
    if client is not None:
        try:
            ai = ai_find_personal(text, client)
            for s, e, k in ai:
                # une adresse de l'IA englobe son code postal trouvé par motif : elle le remplace
                spans = [(s2, e2, k2) for s2, e2, k2 in spans if not (s <= s2 and e2 <= e)]
                if not any(s < e2 and e > s2 for s2, e2, _ in spans):
                    spans.append((s, e, k))
        except OllamaError as e:
            ai_error = e
    spans.sort()
    items = []
    for s, e, k in spans:
        boxes = spans_to_boxes(words, pos, s, e)
        if boxes:
            items.append({"kind": k, "text": text[s:e].replace("\n", " "), "boxes": boxes})
    try:
        added = False
        for lab in find_labeled(words):            # valeurs des champs étiquetés d'un formulaire (sans IA)
            if not any(_overlaps(b1, b2) for it in items for b1 in it["boxes"] for b2 in lab["boxes"]):
                items.append(lab)
                added = True
        if added:
            items.sort(key=lambda it: (it["boxes"][0][1], it["boxes"][0][0]))
    except (IndexError, ValueError, TypeError):
        pass                                        # une page étrange ne doit jamais bloquer le masquage
    return items, ai_error


def unload_used_models():
    """À appeler à la fermeture de l'éditeur : libère la mémoire des modèles qu'il a lancés. Sans effet
    si l'IA n'a pas servi pendant la session. (En plus, chaque demande dit à Ollama de décharger le
    modèle après 1 minute d'inactivité, même si l'éditeur plante.)"""
    for url, model in list(_USED_MODELS):
        OllamaClient(url=url, model=model).unload()
    _USED_MODELS.clear()


# ---------- relecture de l'OCR et traduction (assistant IA) ----------

LANGUAGES = [("fr", "Français"), ("en", "Anglais"), ("de", "Allemand"), ("es", "Espagnol"), ("it", "Italien"),
             ("pt", "Portugais"), ("nl", "Néerlandais"), ("pl", "Polonais"), ("ro", "Roumain"),
             ("tr", "Turc"), ("ru", "Russe"), ("ar", "Arabe"), ("zh", "Chinois"), ("ja", "Japonais")]
LANG_NAMES = dict(LANGUAGES)


def paragraph_text(words):
    """Texte d'une page à partir de ses mots [(rect, texte)] avec une ligne vide entre deux paragraphes
    (un grand blanc vertical entre deux lignes). Sert à la traduction, qui se fait paragraphe par paragraphe."""
    lines = []                                   # [[y_centre, hauteur, [mots]]]
    for (_x, y, _w, h), t in words:
        cy = y + h / 2.0
        if lines and abs(cy - lines[-1][0]) <= 0.6 * max(h, lines[-1][1]):
            lines[-1][2].append(t)
            lines[-1][1] = max(lines[-1][1], h)
        else:
            lines.append([cy, h, [t]])
    if not lines:
        return ""
    heights = sorted(l[1] for l in lines)
    median = heights[len(heights) // 2]
    out = []
    for i, (cy, _h, ws) in enumerate(lines):
        if i and cy - lines[i - 1][0] > 1.7 * median:
            out.append("")
        out.append(" ".join(ws))
    return "\n".join(out)


def split_paragraphs(text):
    """Paragraphes d'un texte (séparés par une ligne vide), lignes d'un même paragraphe réunies."""
    paras = []
    for block in re.split(r"\n\s*\n", text):
        flat = " ".join(l.strip() for l in block.splitlines() if l.strip())
        if flat:
            paras.append(flat)
    return paras


_SYS_OCR = (
    "Tu relis un texte français sorti d'un OCR (reconnaissance de texte d'un scan). "
    "Repère UNIQUEMENT les erreurs de reconnaissance : lettres confondues (rn/m, l/I/1, O/0, c/e), mots coupés ou "
    "collés par erreur, accents ou apostrophes manquants, signes parasites. "
    "N'améliore PAS le style, ne reformule rien, ne complète rien, ne corrige pas l'orthographe d'origine d'un nom propre. "
    "Réponds UNIQUEMENT en JSON : {\"corrections\": [{\"avant\": \"...\", \"apres\": \"...\"}]}. "
    "« avant » est recopié EXACTEMENT comme dans le texte (quelques mots au plus), « apres » est sa version corrigée. "
    "Si tu n'es pas sûr, ne propose rien. Si le texte est bon, réponds {\"corrections\": []}. "
    "Vérifie CHAQUE mot, y compris les accents manquants ou en trop (é, è, ê, à, ô, ù, î) et les majuscules accentuées : "
    "un mot français courant écrit sans son accent (controleur, experience, distinguees) est une erreur à corriger."
)


_SYS_OCR_EN = (
    "You proofread text coming out of OCR (text recognition of a scan), in the language of the document. "
    "Spot ONLY recognition errors: confused letters (rn/m, l/I/1, O/0, c/e), words wrongly split or glued together, "
    "missing accents or apostrophes, stray marks. "
    "Do NOT improve the style, do not reword, do not complete anything, do not correct the original spelling of a proper noun. "
    "Answer ONLY in JSON: {\"corrections\": [{\"avant\": \"...\", \"apres\": \"...\"}]}. "
    "\"avant\" is copied EXACTLY as in the text (a few words at most), \"apres\" is its corrected version. "
    "If you are not sure, propose nothing. If the text is fine, answer {\"corrections\": []}. "
    "Check EVERY word: a common word written wrongly because of a misread character (for example \"tbe\" for \"the\", "
    "\"rnoney\" for \"money\", \"0ffice\" for \"office\") is an error to correct."
)


def _sys_ocr():
    return _SYS_OCR_EN if _en() else _SYS_OCR


def _has_digit(s):
    return any(c.isdigit() for c in s)


def _similar(a, b):
    import difflib
    return difflib.SequenceMatcher(None, a, b).ratio()


def _retry_halves(part, client):
    """Relance la relecture sur chaque moitié d'un passage dont la réponse était illisible."""
    cut = part.rfind("\n", 0, len(part) // 2 + 1)
    cut = cut if cut > 0 else len(part) // 2
    items, ok = [], 0
    for sub in (part[:cut], part[cut:]):
        if not sub.strip():
            continue
        try:
            r = client.generate_json(_sys_ocr(), sub, retries=0)
        except OllamaError as e:
            if "illisible" not in str(e):
                raise
            continue
        ok += 1
        if isinstance(r, dict):
            items += [i for i in r.get("corrections", []) if isinstance(i, dict)]
    if not ok:
        raise OllamaError("Réponse de l'IA illisible (le texte reçu est gardé dans "
                          "~/.cache/dolphin-scripts/ia-derniere-reponse.txt).")
    return {"corrections": items}


def ai_ocr_corrections(text, client, chunk=1800, progress=None):
    """Corrections proposées par l'IA pour un texte d'OCR : [{"start", "end", "orig", "new", "check"}] triées.
    Chaque « avant » est vérifié dans le texte (s'il n'y est pas tel quel, la proposition est écartée) et une
    proposition qui change trop le passage (reformulation) est écartée aussi. `check` = vrai quand le passage
    contient un chiffre (nombre, date, montant) : à vérifier à la main, jamais accepté d'office."""
    found = []
    pos = 0
    pieces = []
    while pos < len(text):
        end = min(len(text), pos + chunk)
        if end < len(text) and "\n" in text[pos:end]:
            end = pos + text[pos:end].rindex("\n") + 1
        pieces.append((pos, end))
        pos = end
    for n, (a, b) in enumerate(pieces):
        if progress:
            progress(n, len(pieces))
        part = text[a:b]
        try:
            r = client.generate_json(_sys_ocr(), part)
        except OllamaError as e:
            if "illisible" not in str(e):
                raise
            r = _retry_halves(part, client)       # réponse inutilisable : on réessaie en deux morceaux
        items = r.get("corrections", []) if isinstance(r, dict) else []
        cursor = 0
        for it in items:
            if not isinstance(it, dict):
                continue
            old, new = str(it.get("avant", "")), str(it.get("apres", ""))
            if not old.strip() or not new.strip() or old == new or len(old) > 80 or len(new) > 100:
                continue
            if _similar(old, new) < 0.45:
                continue                                  # reformulation : refusée
            p = part.find(old, cursor)
            if p < 0:
                p = part.find(old)
            if p < 0 or any(s < a + p + len(old) and a + p < e for s, e, *_ in found):
                continue
            cursor = p + len(old)
            found.append((a + p, a + p + len(old), new, _has_digit(old) or _has_digit(new)))
    found.sort()
    return [{"start": s, "end": e, "orig": text[s:e], "new": n, "check": c} for s, e, n, c in found]


_SYS_LANG = (
    "Tu identifies la langue principale d'un texte. Réponds UNIQUEMENT en JSON : {\"code\": \"fr\"} avec le code à "
    "deux lettres de la langue (fr, en, de, es, it, pt, nl, pl, ro, tr, ru, ar, zh, ja) ; si la langue n'est pas "
    "dans cette liste, réponds {\"code\": \"autre\"}."
)


def ai_detect_language(text, client):
    """(code, nom) de la langue principale du texte, ou ("", "") si elle n'est pas reconnue."""
    sample = text.strip()[:1500]
    if len(sample) < 20:
        return "", ""
    r = client.generate_json(_SYS_LANG, sample)
    code = str(r.get("code", "")).strip().lower()[:2] if isinstance(r, dict) else ""
    return (code, LANG_NAMES[code]) if code in LANG_NAMES else ("", "")


def translation_chunks(paragraphs, limit=1400):
    """Regroupe les paragraphes en lots (liste de listes d'indices) d'au plus `limit` caractères."""
    chunks, cur, size = [], [], 0
    for i, p in enumerate(paragraphs):
        if cur and size + len(p) > limit:
            chunks.append(cur)
            cur, size = [], 0
        cur.append(i)
        size += len(p)
    if cur:
        chunks.append(cur)
    return chunks


def _suspect_translation(src, out):
    """Une traduction rapide qui a l'air ratée : vide, recopiée telle quelle, ou de longueur aberrante."""
    src, out = src.strip(), (out or "").strip()
    if not out:
        return True
    if len(src) >= 40 and out == src:
        return True
    ratio = len(out) / max(1, len(src))
    return len(src) >= 40 and not 0.3 <= ratio <= 3.5


def ai_translate_chunk(paragraphs, client, target_name, source_name="", careful=False):
    """Traduit une liste de paragraphes ; renvoie la liste des traductions (même longueur), paragraphe par
    paragraphe en cas de désaccord sur le nombre. Lève OllamaError si l'IA est injoignable.
    careful=False : rapide, et tout paragraphe d'allure suspecte est refait en mode soigné (garde-fou) ;
    careful=True : mode soigné (réflexion du modèle) pour tout, nettement plus lent."""
    src = f" (langue d'origine : {source_name})" if source_name else ""
    system = (
        f"Tu es un traducteur professionnel. Traduis chaque paragraphe{src} vers la langue suivante : {target_name}. "
        "La traduction est fidèle et naturelle, sans rien ajouter ni retirer ; chiffres, dates, montants, noms propres "
        "et adresses sont conservés tels quels. "
        "Pour les formules d'appel et de politesse d'un courrier (Madame, Cordialement, salutations distinguées…), emploie "
        "l'équivalent usuel dans la langue cible, pas une traduction mot à mot. Garde le vocabulaire technique courant du domaine "
        "(normes, références, marques, unités, sigles). "
        "Réponds UNIQUEMENT en JSON : {\"paragraphes\": [\"...\", \"...\"]} avec exactement autant de paragraphes "
        "que reçus, dans le même ordre.")
    try:
        r = client.generate_json(system, json.dumps({"paragraphes": paragraphs}, ensure_ascii=False), think=careful)
    except OllamaError as e:
        if "illisible" not in str(e):
            raise
        r = None                                    # réponse inutilisable : repli paragraphe par paragraphe / mode soigné ci-dessous
    out = r.get("paragraphes") if isinstance(r, dict) else None
    if isinstance(out, str):
        out = [out]
    if len(paragraphs) == 1 and isinstance(out, list) and len(out) > 1 and all(isinstance(x, str) for x in out):
        out = ["\n".join(out)]           # un bloc de plusieurs lignes (en-tête, adresse) rendu ligne par ligne
    if isinstance(out, list) and len(out) == len(paragraphs) and all(isinstance(x, str) for x in out):
        res = [x.strip() for x in out]
        if not careful:                             # garde-fou : les paragraphes suspects sont refaits en mode soigné
            for i, (a, b) in enumerate(zip(paragraphs, res, strict=False)):
                if _suspect_translation(a, b):
                    res[i] = ai_translate_chunk([a], client, target_name, source_name, careful=True)[0]
        return res
    if len(paragraphs) == 1:
        if not careful:
            return ai_translate_chunk(paragraphs, client, target_name, source_name, careful=True)
        client.skipped = getattr(client, "skipped", 0) + 1
        return [paragraphs[0]]            # ce paragraphe reste tel quel plutôt que d'arrêter toute la traduction
    res = []
    for p in paragraphs:
        res.append(ai_translate_chunk([p], client, target_name, source_name, careful=careful)[0])
    return res


# ───────────────────────── Résumé d'un document ─────────────────────────
# Le texte est lu page par page, découpé en morceaux (chacun garde les numéros de page), résumé morceau par
# morceau par l'IA, puis assemblé SANS l'IA : les points et les « petites lignes » gardent leur numéro de page
# tel que le modèle l'a cité (vérifié : une page inconnue du morceau est écartée), et seul « l'essentiel » est
# réécrit en une synthèse. Un balayage par mots-clés, sans IA, signale en plus les passages à risque
# (résiliation, reconduction, franchise, exclusion...) pour ne pas dépendre d'un oubli du modèle.

DOC_TYPES = {
    "contrat": "Contrat ou assurance",
    "courrier": "Courrier ou document administratif",
    "facture": "Facture, devis ou relevé",
    "medical": "Document médical ou de santé",
    "manuel": "Mode d'emploi ou notice",
    "comptes": "Rapport de comptes (bilan, revenus et dépenses)",
    "perso": "Personnalisé (je choisis les rubriques)",
    "autre": "Autre document",
}
# Types dont les « passages à risque » repérés par mots-clés (résiliation, franchise…) ont un sens.
RISK_SCAN_TYPES = ("contrat", "courrier", "facture", "medical", "autre")
SUMMARY_LENGTHS = {"court": "Court (l'essentiel)", "normal": "Normal", "detaille": "Détaillé"}
_SUMMARY_MAX_POINTS = {"court": 6, "normal": 12, "detaille": 24}

_TYPE_KEYWORDS_EN = {
    "contrat": ["contract", "insurance", "policy", "deductible", "excess", "cancellation", "policyholder", "terms and conditions",
                "premium", "claim", "lease", "landlord", "tenant", "subscription"],
    "facture": ["invoice", "quote", "estimate", "total due", "subtotal", "vat", "amount due", "payment", "purchase order",
                "quantity", "unit price"],
    "medical": ["prescription", "patient", "doctor", "physician", "clinic", "pharmacy", "treatment", "consultation", "diagnosis"],
    "manuel": ["user manual", "instructions", "manual", "warning", "precautions", "maintenance", "troubleshooting", "indicator",
               "installation", "specifications", "never", "do not use", "safety instructions", "in case of"],
    "comptes": ["grand total", "net worth", "income and expenses", "income & expenses", "total assets", "total liabilities",
                "total income", "total expenses", "balance"],
    "courrier": ["dear sir", "dear madam", "subject:", "sincerely", "yours faithfully", "yours sincerely", "registered",
                 "reference:", "we inform you", "further to your"],
}
_TYPE_KEYWORDS = {
    "contrat": ["contrat", "assurance", "garantie", "franchise", "résiliation", "souscripteur", "conditions générales",
                "prime", "sinistre", "échéance", "cotisation", "adhérent", "exclusion", "bailleur", "locataire"],
    "facture": ["facture", "devis", "montant ttc", "total ht", "tva", "relevé", "net à payer", "règlement",
                "bon de commande", "quantité", "prix unitaire"],
    "medical": ["ordonnance", "patient", "médecin", "feuille de soins", "assurance maladie", "docteur", "prescription",
                "cabinet médical", "pharmacie", "traitement", "consultation", "cpam"],
    "manuel": ["mode d'emploi", "notice", "manuel", "avertissement", "précautions", "entretien", "dépannage",
               "fonctionnement", "voyant", "installation", "caractéristiques techniques", "ne jamais", "ne pas utiliser",
               "consignes de sécurité", "en cas de panne", "réglage"],
    "comptes": ["total général", "valeur nette", "revenus & dépenses", "revenus et dépenses", "total actif", "total passif",
                "total revenu", "total dépense", "toutes les devises", "solde"],
    "courrier": ["madame, monsieur", "objet :", "cordialement", "veuillez agréer", "recommandé", "référence :",
                 "nous vous informons", "suite à votre", "madame, monsieur,"],
}

_TYPE_FOCUS = {
    "contrat": "exclusions de garantie, franchises, plafonds, délais de carence, durée d'engagement, reconduction "
               "tacite, conditions et délais de résiliation ou de préavis, pénalités et frais, clauses de "
               "modification des prix ou des conditions, obligations de l'assuré ou du client, délais de déclaration",
    "courrier": "ce qu'on vous demande de faire, les dates limites, les pièces à fournir, les montants, les "
                "conséquences d'un oubli, les voies de recours",
    "facture": "le montant total, la date d'échéance, les frais ou pénalités de retard, les postes inhabituels, "
               "les conditions de paiement, les engagements ou abonnements cachés",
    "medical": "le traitement ou les actes, les dates, les montants et la part remboursée, les pièces à fournir, "
               "les délais à respecter",
    "manuel": "les avertissements de sécurité et interdictions, les consignes d'utilisation et les réglages importants, "
              "les opérations et intervalles d'entretien, ce qu'il faut faire en cas de panne, de voyant d'alerte ou "
              "d'urgence, les caractéristiques et capacités utiles",
    "comptes": "les totaux, les plus gros postes, les écarts",
    "perso": "les passages qui correspondent aux rubriques demandées",
    "autre": "les dates limites, les montants, les obligations, les exclusions, les conditions particulières "
             "écrites en petits caractères",
}
# Ce que désigne la clé « petites_lignes » selon le type, et le titre de cette section dans le résumé.
_SMALL_DESC = {
    "manuel": "les avertissements, interdictions et consignes de sécurité à ne pas manquer (danger, attention, ne jamais…)",
    "perso": "les passages importants qui ne rentrent dans aucune des rubriques demandées (liste vide s'il n'y en a pas)",
}
_SMALL_TITLES = {
    "manuel": ("⚠️", "Avertissements à ne pas manquer", "(aucun)"),
    "comptes": ("✅", "Contrôles des totaux", "(aucune anomalie : les sommes concordent)"),
    "perso": ("🔎", "Autres passages importants", "(aucun)"),
}
_SMALL_TITLE_DEFAULT = ("🔎", "Petites lignes à surveiller", "(aucune)")

# Mots qui signalent un passage à relire de près, quel que soit le type de document.
_RISK_WORDS = [
    ("résiliation", "résiliation"), ("résilier", "résiliation"), ("préavis", "préavis"),
    ("reconduction", "reconduction"), ("reconduit", "reconduction"), ("tacite", "reconduction"),
    ("franchise", "franchise"), ("exclusion", "exclusion"), ("exclu ", "exclusion"), ("exclus", "exclusion"),
    ("carence", "délai de carence"), ("pénalité", "pénalité"), ("indemnité de", "indemnité"),
    ("frais de", "frais"), ("engagement", "engagement"), ("révision", "révision"), ("modification des", "modification"),
    ("déchéance", "déchéance"), ("prescription", "prescription"), ("sous réserve", "sous réserve"),
    ("à l'exception", "exception"), ("ne sont pas couvert", "exclusion"), ("non couvert", "exclusion"),
    ("plafond", "plafond"), ("délai de rétractation", "rétractation"), ("rétractation", "rétractation"),
    ("à peine de", "sanction"), ("dans un délai", "délai"),
    ("cancellation", "cancellation"), ("notice period", "notice"), ("auto-renew", "renewal"), ("automatic renewal", "renewal"),
    ("deductible", "deductible"), ("excluded", "exclusion"), ("exclusion", "exclusion"), ("waiting period", "waiting period"),
    ("penalty", "penalty"), ("termination fee", "fee"), ("withdrawal period", "withdrawal"), ("subject to", "condition"),
    ("except", "exception"), ("within a period", "deadline"), ("not covered", "exclusion"), ("limit of", "limit"),
]


def guess_doc_type(text):
    """(type, score) d'après des mots-clés, sans IA. 'autre' avec un score nul quand rien ne ressort."""
    low = (text or "").lower()
    best, best_score = "autre", 0
    for key, words in _TYPE_KEYWORDS.items():
        score = sum(low.count(w) for w in words + _TYPE_KEYWORDS_EN.get(key, []))
        if score > best_score:
            best, best_score = key, score
    return best, best_score


def ai_detect_doc_type(text, client):
    """Type du document reconnu par l'IA (clé de DOC_TYPES) ; repli sur les mots-clés si la réponse est inutilisable."""
    sample = (text or "").strip()[:3500]
    if len(sample) < 40:
        return guess_doc_type(sample)[0]
    try:
        import pdf_accounts
        if pdf_accounts.looks_like_accounts(sample):         # tableau de chiffres avec des « Total » : reconnu sans l'IA
            return "comptes"
    except ImportError:
        pass
    system = (
        "Tu classes un document. Réponds UNIQUEMENT en JSON : {\"type\": \"...\"} avec exactement l'une de ces valeurs : "
        "contrat (contrat, assurance, mutuelle, bail, abonnement, conditions générales), "
        "courrier (courrier ou document administratif), "
        "facture (facture, devis, relevé, bon de commande), "
        "medical (ordonnance, feuille de soins, compte rendu, document de santé), "
        "manuel (mode d'emploi, notice, manuel d'utilisation, guide d'installation), "
        "comptes (bilan, valeur nette, rapport de revenus et dépenses, tableau de comptes exporté d'un logiciel de comptabilité), "
        "autre (tout le reste).")
    try:
        r = client.generate_json(system, sample)
    except OllamaError:
        return guess_doc_type(sample)[0]
    t = str(r.get("type", "")).strip().lower() if isinstance(r, dict) else ""
    return t if t in DOC_TYPES else guess_doc_type(sample)[0]


def summary_chunks(pages, limit=6500):
    """Découpe [(n° de page, texte)] en morceaux d'au plus `limit` caractères.
    Renvoie une liste de {"text": texte avec repères « [Page n] », "pages": [numéros]}."""
    chunks, cur, pgs, size = [], [], [], 0

    def flush():
        nonlocal cur, pgs, size
        if cur:
            chunks.append({"text": "\n\n".join(cur), "pages": sorted(set(pgs))})
        cur, pgs, size = [], [], 0

    for n, text in pages:
        text = (text or "").strip()
        if not text:
            continue
        parts = [text]
        if len(text) > limit - 40:                       # une page très longue : coupée aux paragraphes
            parts, buf = [], ""
            for para in re.split(r"\n\s*\n", text):
                if buf and len(buf) + len(para) > limit - 40:
                    parts.append(buf)
                    buf = ""
                while len(para) > limit - 40:
                    parts.append(para[:limit - 40])
                    para = para[limit - 40:]
                buf = (buf + "\n\n" + para).strip() if buf else para
            if buf:
                parts.append(buf)
        for part in parts:
            block = f"[Page {n}]\n{part}"
            if cur and size + len(block) > limit:
                flush()
            cur.append(block)
            pgs.append(n)
            size += len(block)
    flush()
    return chunks


def _clean_items(items, pages, cap=None):
    """Points {"page", "texte"} propres : texte non vide, page connue du morceau (sinon None), sans doublon."""
    out, seen = [], set()
    if isinstance(items, dict):
        items = [items]
    for it in items if isinstance(items, list) else []:
        if isinstance(it, str):
            it = {"texte": it}
        if not isinstance(it, dict):
            continue
        txt = re.sub(r"\s+", " ", str(it.get("texte") or it.get("text") or "")).strip()
        if len(txt) < 4:
            continue
        pg = it.get("page")
        try:
            pg = int(re.sub(r"\D", "", str(pg))) if pg is not None else None
        except ValueError:
            pg = None
        if pg not in pages:
            pg = None
        key = re.sub(r"\W+", "", txt.lower())[:80]
        if key in seen:
            continue
        seen.add(key)
        item = {"page": pg, "texte": txt}
        rub = re.sub(r"\s+", " ", str(it.get("rubrique") or "")).strip()
        if rub:
            item["rubrique"] = rub
        out.append(item)
        if cap and len(out) >= cap:
            break
    return out


def parse_rubriques(text):
    """Rubriques saisies par la personne (une par ligne ou séparées par des virgules / points-virgules) : liste propre,
    sans doublon, 12 au plus."""
    out = []
    for r in re.split(r"[\n;]+|,(?!\d)", text or ""):
        r = re.sub(r"\s+", " ", r).strip(" -•*\t")
        if len(r) >= 2 and r.lower() not in [x.lower() for x in out]:
            out.append(r[:60])
    return out[:12]


def ai_summarize_chunk(chunk, client, doc_type="autre", length="normal", rubriques=None):
    """Résumé d'un morceau : {"essentiel": str, "points": [...], "petites_lignes": [...]} (pages vérifiées).
    Type « perso » : chaque point porte en plus la rubrique choisie par la personne."""
    n_pts = _SUMMARY_MAX_POINTS.get(length, 12)
    focus = _TYPE_FOCUS.get(doc_type, _TYPE_FOCUS["autre"])
    small = _SMALL_DESC.get(doc_type, "les passages à surveiller, souvent écrits en petits caractères")
    rubriques = list(rubriques or [])
    if doc_type == "perso" and rubriques:
        pts_desc = (f"\"points\" : au plus {n_pts} points importants, chacun {{\"page\": numéro, \"rubrique\": EXACTEMENT l'une de ces "
                    f"rubriques : {' | '.join(rubriques)}, \"texte\": une phrase courte}} ; ")
        focus = "les passages qui concernent les rubriques demandées : " + ", ".join(rubriques)
    else:
        pts_desc = f"\"points\" : au plus {n_pts} points importants, chacun {{\"page\": numéro, \"texte\": une phrase courte}} ; "
    if doc_type == "manuel":
        ess_desc = ("2 à 3 phrases (quel appareil ou quelle fonction l'extrait décrit, ce qu'on peut y faire, à quoi il "
                    "faut faire attention) ; ")
    else:
        ess_desc = "2 à 3 phrases (de quoi parle l'extrait, qui est concerné, dates et montants principaux) ; "
    system = (
        "Tu résumes un extrait de document en français, de façon fidèle : tu n'inventes RIEN, tu ne complètes pas "
        "avec ce que tu supposes, tu ne donnes que ce que le texte dit. Le texte est découpé en pages, repérées "
        "par « [Page n] ». "
        f"Type de document : {DOC_TYPES.get(doc_type, DOC_TYPES['autre'])}. "
        "Réponds UNIQUEMENT en JSON avec ces trois clés : "
        "\"essentiel\" : " + ess_desc +
        pts_desc +
        "\"petites_lignes\" : " + small + ", chacun "
        "{\"page\": numéro, \"texte\": une phrase courte et claire}, parmi : " + focus + ". "
        "Le numéro de page est celui du repère « [Page n] » qui précède le passage. Chiffres, dates, montants et délais "
        "sont recopiés exactement. Si le texte concerne PLUSIEURS personnes ou PLUSIEURS contrats, dis-le dans "
        "l'essentiel, nomme chacun, et rattache chaque montant, âge ou date à la bonne personne dans les points "
        "(écris le nom dans la phrase). S'il n'y a rien à signaler pour une clé, mets une liste vide [].")
    r = client.generate_json(_sortie(system), chunk["text"])
    if not isinstance(r, dict):
        r = {}
    pages = set(chunk["pages"])
    ess = re.sub(r"\s+", " ", str(r.get("essentiel") or "")).strip()
    pts = _clean_items(r.get("points"), pages)
    if doc_type == "perso" and rubriques:
        low = {x.lower(): x for x in rubriques}
        for it in pts:                                  # rubrique inconnue du modèle : retombe dans « Autres points »
            it["rubrique"] = low.get(str(it.get("rubrique", "")).lower(), "")
    return {"essentiel": ess, "points": pts,
            "petites_lignes": _clean_items(r.get("petites_lignes"), pages)}


def scan_risk_words(pages, cap=30):
    """Passages à relire repérés par mots-clés, sans IA : [{"page", "texte", "mot"}] (une phrase par passage)."""
    found, seen = [], set()
    for n, text in pages:
        flat = re.sub(r"\s+", " ", text or "")
        for sent in re.split(r"(?<=[.;:!?])\s+", flat):
            low = sent.lower()
            for word, label in _RISK_WORDS:
                if word in low:
                    s = sent.strip()
                    if len(s) < 25:
                        break
                    key = re.sub(r"\W+", "", low)[:80]
                    if key not in seen:
                        seen.add(key)
                        found.append({"page": n, "texte": s if len(s) <= 260 else s[:257] + "...", "mot": label})
                    break
            if len(found) >= cap:
                return found
    return found


def _spread(items, n):
    """Au plus n éléments, régulièrement répartis sur toute la liste (jamais « les n premiers » : sur un long document,
    garder les premiers ferait disparaître tout ce qui vient après les premières pages)."""
    if n <= 0 or len(items) <= n:
        return list(items)
    if n == 1:
        return [items[len(items) // 2]]
    return [items[i * (len(items) - 1) // (n - 1)] for i in range(n)]       # du premier au dernier


def _synth_essentials(texts, client):
    """Synthèse par l'IA de plusieurs « essentiels » successifs ; chaîne vide si l'IA échoue."""
    system = ("Tu rédiges la synthèse d'un document à partir des résumés de ses parties successives. "
              "Tu n'inventes rien. Réponds UNIQUEMENT en JSON : {\"essentiel\": \"3 à 5 phrases : de quoi parle "
              "le document, qui est concerné (nomme CHAQUE personne ou contrat s'il y en a plusieurs, avec ses montants et dates), principaux montants et dates\"}.")
    try:
        r = client.generate_json(_sortie(system), "\n\n".join(f"Partie {i + 1} : {e}" for i, e in enumerate(texts)))
        return re.sub(r"\s+", " ", str(r.get("essentiel") or "")).strip() if isinstance(r, dict) else ""
    except OllamaError:
        return ""


def merge_summaries(parts, client=None, length="normal"):
    """Assemble les résumés de morceaux. Points et petites lignes : concaténés, sans doublon, triés par page, puis
    réduits en les répartissant sur TOUT le document. Essentiel : celui du morceau s'il n'y en a qu'un ; sinon synthèse
    par l'IA, par paquets pour un long document (repli : quelques essentiels répartis du début à la fin)."""
    grow = 1 + min(1, len(parts) // 40)                        # un long document garde un peu plus de points
    cap = _SUMMARY_MAX_POINTS.get(length, 12) * (1 if len(parts) <= 1 else 2)
    pts, small, seen_p, seen_s = [], [], set(), set()

    def add(dst, seen, items):
        for it in items:
            key = re.sub(r"\W+", "", it["texte"].lower())[:80]
            if key not in seen:
                seen.add(key)
                dst.append(it)

    for p in parts:
        add(pts, seen_p, p["points"])
        add(small, seen_s, p["petites_lignes"])

    def order(it):
        return (it["page"] is None, it["page"] or 0)

    pts.sort(key=order)
    small.sort(key=order)
    essentials = [p["essentiel"] for p in parts if p["essentiel"]]
    if len(essentials) <= 1 or client is None:
        ess = " ".join(_spread(essentials, 3)) if essentials else ""
    else:
        level = essentials
        while len(level) > 8:                                  # trop de parties pour une seule question : par paquets
            level = [_synth_essentials(level[i:i + 8], client) or level[i] for i in range(0, len(level), 8)]
        ess = _synth_essentials(level, client) if len(level) > 1 else level[0]
        if not ess:
            ess = " ".join(_spread(level, 3))
    return {"essentiel": ess, "points": _spread(pts, max(cap, 1) * 2 * grow), "petites_lignes": _spread(small, 40 * grow)}


_SUM_THEMES = (
    ("Parties, contrat et références", ("souscri", "adhésion", "adhesion", "police", "contrat est", "assuré a", "bénéficiaire",
                                         "beneficiaire", "numéro", "numero", "adresse", "titulaire", "emprunteur de")),
    ("Montants, taux et coûts", ("€", "euro", "%", "taeg", "taea", "coût", "cout", "frais", "prime", "tarif", "montant", "prix")),
    ("Dates et échéances", ("prend effet", "prennent effet", "date d'effet", "débute", "debute", "prélèvement", "prelevement",
                            "échéance", "echeance", "durée", "duree", "terme", "à compter", "jusqu'au")),
    ("Garanties et risques couverts", ("garantie", "décès", "deces", "invalidité", "invalidite", "incapacité", "incapacite",
                                       "couvr", "perte totale", "risque", "sinistre", "indemni")),
    ("Révisions, conditions et résiliation", ("révis", "revis", "modifi", "résili", "resili", "conditions", "variable",
                                              "renouvel", "délai", "delai", "obligation", "exclusion")),
)
_THEMES_BY_TYPE = {
    "manuel": (
        ("Sécurité et avertissements", ("danger", "attention", "avertissement", "interdit", "ne jamais", "ne pas", "risque",
                                        "blessure", "sécurité", "securite", "airbag", "ceinture", "enfant", "incendie")),
        ("Utilisation et réglages", ("régl", "regl", "utilis", "commande", "bouton", "mode ", "activer", "désactiv", "desactiv",
                                     "fonction", "démarr", "demarr", "affich", "écran", "ecran", "connect", "programm")),
        ("Entretien et pièces", ("entretien", "vidange", "huile", "filtre", "pneu", "pression", "ampoule", "fusible", "batterie",
                                 "nettoy", "remplac", "intervalle", "kilomètr", "kilometr", "liquide", "niveau")),
        ("Pannes et urgences", ("panne", "voyant", "alerte", "dépann", "depann", "urgence", "anomalie", "défaut", "defaut",
                                "que faire", "remorqu", "secours", "garage")),
        ("Caractéristiques techniques", ("capacité", "capacite", "dimension", "poids", "moteur", "litre", "puissance", "couple",
                                         "caractéristique", "caracteristique", "volume", "cylindrée", "cylindree")),
    ),
    "comptes": (
        ("Vue d'ensemble", ("total", "solde", "patrimoine", "revenus", "dépenses", "depenses", "actif", "passif")),
        ("Plus gros postes", ("poste", "représente", "represente", "le plus important", "part de")),
        ("Évolution", ("mois", "évolution", "evolution", "variation", "déficit", "deficit", "excédent", "excedent")),
        ("Montants fixes", ("identique", "fixe", "chaque mois", "récurrent", "recurrent")),
    ),
}
# Mêmes thèmes, mots-clés anglais (résumé rédigé en anglais quand le logiciel est en anglais).
_THEME_KEYS_EN = {
    "Parties, contrat et références": ("policyholder", "policy", "contract is", "insured", "beneficiary", "number", "address",
                                        "holder", "borrower", "subscriber"),
    "Montants, taux et coûts": ("$", "£", "usd", "gbp", "eur", "rate", "apr", "cost", "fee", "premium", "price", "amount", "charge"),
    "Dates et échéances": ("takes effect", "effective", "starts", "begins", "payment date", "due", "deadline", "term",
                           "duration", "from ", "until", "expires", "expiry"),
    "Garanties et risques couverts": ("cover", "benefit", "death", "disability", "incapacity", "risk", "claim", "insured event",
                                       "indemn", "illness"),
    "Révisions, conditions et résiliation": ("revis", "chang", "cancel", "terminat", "condition", "variable", "renew",
                                              "notice", "obligation", "exclusion", "excluded"),
    "Sécurité et avertissements": ("danger", "warning", "caution", "never", "do not", "prohibited", "injury", "safety",
                                    "child", "fire"),
    "Utilisation et réglages": ("setting", "use ", "using", "button", "control", "mode ", "activate", "deactivate",
                                "function", "start", "display", "screen", "connect", "program"),
    "Entretien et pièces": ("maintenance", "oil", "filter", "tyre", "tire", "pressure", "bulb", "fuse", "battery", "clean",
                            "replace", "interval", "liquid", "level"),
    "Pannes et urgences": ("breakdown", "fault", "indicator", "alert", "emergency", "error", "what to do", "tow", "garage"),
    "Caractéristiques techniques": ("capacity", "dimension", "weight", "engine", "litre", "liter", "power", "torque",
                                     "specification", "volume"),
    "Vue d'ensemble": ("total", "balance", "net worth", "income", "expenses", "assets", "liabilities"),
    "Plus gros postes": ("item", "represents", "largest", "share of"),
    "Évolution": ("month", "trend", "change", "variation", "deficit", "surplus"),
    "Montants fixes": ("identical", "fixed", "every month", "recurring"),
}
_SUM_STOP = {"le", "la", "les", "de", "des", "du", "un", "une", "et", "en", "au", "aux", "est", "sont", "que", "qui", "pour",
             "par", "sur", "dans", "ou", "son", "sa", "ses", "ce", "cette", "d", "l", "à", "a",
             "the", "of", "and", "is", "are", "to", "in", "for", "on", "or", "an", "be", "by", "with", "that", "this", "it"}


def _sum_stem(w):
    """Racine grossière : singulier/pluriel et accords (prélevée, prélevées, prélevé) se rejoignent."""
    for suf in ("ement", "ées", "ée", "és", "é", "es", "s", "x"):
        if w.endswith(suf) and len(w) - len(suf) >= 4:
            return w[:-len(suf)]
    return w


def _sum_words(t):
    return {_sum_stem(w) for w in re.findall(r"[\wéèêàâîôûç']+", t.lower()) if len(w) > 2 and w not in _SUM_STOP}


def _sum_nums(t):
    return {n.replace(",", ".").rstrip(".") for n in re.findall(r"\d[\d,./]*", t)}


def _sum_similar(a, b, thr=0.55):
    """Deux phrases disent la même chose : mots communs ET mêmes chiffres (un taux de 0,24 % et un de 0,20 % sont
    deux informations, pas un doublon)."""
    if _sum_nums(a) != _sum_nums(b):
        return False
    wa, wb = _sum_words(a), _sum_words(b)
    if not wa or not wb:
        return False
    inter = len(wa & wb)
    return inter / len(wa | wb) >= thr or inter / min(len(wa), len(wb)) >= 0.8


def _sum_merge(items, thr=0.55):
    """Fusionne les points quasi identiques (même clause répétée pour deux personnes ou deux pages) :
    un seul point, avec toutes les pages concernées."""
    out = []
    for it in items:
        pg = it.get("page")
        for o in out:
            if _sum_similar(o["texte"], it["texte"], thr):
                if pg and pg not in o["pages"]:
                    o["pages"].append(pg)
                if len(it["texte"]) > len(o["texte"]) and not re.search(r"\d", o["texte"]):
                    o["texte"] = it["texte"]
                break
        else:
            out.append({"texte": it["texte"], "pages": [pg] if pg else [], "rub": it.get("rubrique", "")})
    for o in out:
        o["pages"].sort()
    return out


def _sum_garbled(t):
    """Ligne mal lue par l'OCR (symboles, mots collés) : elle ne servirait à rien dans un résumé."""
    letters = sum(c.isalpha() or c.isspace() or c in ",.;:'’()-€%/" or c.isdigit() for c in t)
    if len(t) < 25 or letters / max(1, len(t)) < 0.93:
        return True
    return bool(re.search(r"(.)\1{2,}|[%#*|]{2,}", t))


def summary_layout(result, risk=None, doc_type=None):
    """Mise en forme du résumé, la même pour l'écran, le PDF et le texte : points regroupés par thème et sans
    doublon (les pages concernées sont réunies), chiffres clés relevés dans les points, petites lignes déjà dites
    retirées, passages « mots-clés » mal lus ou déjà couverts écartés.
    Renvoie {"essentiel", "chiffres": [(libellé, [(valeur, pages)])], "groupes": [(titre, [point])],
    "petites": [point], "risque": [{"page", "mot", "texte"}]} ; un point = {"texte", "pages"}."""
    result = result or {}
    points = _sum_merge(result.get("points") or [])
    petites = [p for p in _sum_merge(result.get("petites_lignes") or [])
               if not any(_sum_similar(p["texte"], q["texte"]) for q in points)]
    groupes, rest = [], list(points)
    rubriques = (result.get("rubriques") or []) if doc_type == "perso" else []
    if rubriques:                                           # rubriques choisies par la personne : dans son ordre
        for rub in rubriques:
            got = [p for p in rest if (p.get("rub") or "").lower() == rub.lower()]
            if got:
                groupes.append((rub, got))
                rest = [p for p in rest if p not in got]
    else:
        for title, keys in _THEMES_BY_TYPE.get(doc_type, _SUM_THEMES):
            got = [p for p in rest if any(k in p["texte"].lower() for k in keys + _THEME_KEYS_EN.get(title, ()))]
            if got:
                groupes.append((title, got))
                rest = [p for p in rest if p not in got]
    if rest:
        groupes.append((tr("Autres points" if groupes else "Points importants"), rest))
    # chiffres clés : relevés dans tous les points (valeur → pages)
    found = {"Montants": {}, "Taux": {}, "Dates": {}, "Références": {}}
    no_keys = doc_type in ("manuel", "comptes")             # pas de « chiffres clés » : ni dates ni références utiles ici
    pat = (("Montants", r"\d[\d  .]*[,.]\d{2}\s?€|\d[\d  ]*\s?€"), ("Taux", r"\d+[,.]\d+\s?%"),
           ("Dates", r"\b\d{1,2}/\d{1,2}/\d{4}\b"), ("Références", r"\b[A-Z]{2,5}\d{6,}\b"))
    for p in ([] if no_keys else points + petites):
        for label, rx in pat:
            for v in re.findall(rx, p["texte"]):
                v = re.sub(r"\s+", " ", v).strip().replace(" €", " €")
                pages = found[label].setdefault(v, [])
                for g in p["pages"]:
                    if g not in pages:
                        pages.append(g)
    chiffres = [(label, [(v, sorted(pg)) for v, pg in vals.items()]) for label, vals in found.items() if vals]
    # anomalies : deux références presque identiques (un caractère mal lu par l'OCR ?) ; les points concernés sont marqués
    anomalies, refs = [], list(found["Références"].items())
    for i, (a, pa) in enumerate(refs):
        for b, pb in refs[i + 1:]:
            if len(a) == len(b) and 1 <= sum(x != y for x, y in zip(a, b)) <= 2:
                anomalies.append({"texte": tr("Deux numéros presque identiques : %s et %s. Ils peuvent être justes (deux "
                                           "contrats) ou l'un peut être mal lu par l'OCR : à vérifier sur la page.") % (a, b),
                                  "pages": sorted(set(pa) | set(pb))})
                for p in points + petites:
                    if a in p["texte"] or b in p["texte"]:
                        p["alerte"] = True
    risque = []
    known = [p["texte"] for p in points + petites]
    for it in (risk or []):
        t = re.sub(r"\s+", " ", it["texte"]).strip()
        if _sum_garbled(t) or any(_sum_similar(t, k) for k in known) or any(_sum_similar(t, r["texte"]) for r in risque):
            continue
        risque.append({"page": it["page"], "mot": it["mot"], "texte": t if len(t) <= 260 else t[:257].rstrip() + "…"})
    return {"essentiel": (result.get("essentiel") or "").strip(), "chiffres": chiffres, "groupes": groupes,
            "petites": petites, "risque": risque[:8], "anomalies": anomalies,
            "lignes": [{"pages": [x["page"]], "texte": x["texte"]} for x in (result.get("lignes_lues") or [])]}


# ---------- question libre sur le document ----------

def _qa_norm(t):
    import unicodedata
    t = unicodedata.normalize("NFD", (t or "").lower())
    return re.sub(r"\s+", " ", "".join(c for c in t if unicodedata.category(c) != "Mn")).strip()


def _qa_keys(words):
    """Racines de recherche (5 premières lettres) : « résilier » et « résiliation » se retrouvent."""
    out = []
    for w in words:
        w = _qa_norm(str(w))
        for tok in re.findall(r"[a-z0-9']{3,}", w):
            if tok not in {"les", "des", "est", "que", "qui", "pour", "dans", "une", "par", "sur", "aux", "son", "ses"}:
                out.append(tok[:5])
    return list(dict.fromkeys(out))


def qa_passages(pages, keys, limit=6500):
    """Texte à donner à l'IA : tout le document s'il tient, sinon les paragraphes qui contiennent le plus de mots
    de la question (gardés dans l'ordre des pages). Renvoie (texte avec repères « [Page n] », pages concernées)."""
    pages = [(n, (t or "").strip()) for n, t in pages if (t or "").strip()]
    full = "\n\n".join(f"[Page {n}]\n{t}" for n, t in pages)
    if len(full) <= limit:
        return full, [n for n, _t in pages]
    paras = []
    for n, t in pages:
        for k, para in enumerate(re.split(r"\n\s*\n|(?<=[.;])\s+(?=[A-ZÉÈÀ])", t)):
            para = para.strip()
            if len(para) > 20:
                low = _qa_norm(para)
                paras.append((sum(1 for kk in keys if kk in low), n, k, para[:900]))
    best, size = [], 0
    for sc, n, k, para in sorted(paras, key=lambda p: -p[0]):
        if sc == 0 or size + len(para) > limit:
            continue
        best.append((n, k, para))
        size += len(para) + 12
    allp = {(n, k): para for _sc, n, k, para in paras}
    chosen = {(n, k) for n, k, _p in best}
    for n, k, _p in list(best):                         # le paragraphe qui précède et celui qui suit donnent le contexte
        for kk in (k - 1, k + 1):
            if (n, kk) in allp and (n, kk) not in chosen and size + len(allp[(n, kk)]) <= limit:
                chosen.add((n, kk))
                size += len(allp[(n, kk)]) + 12
    best = sorted((n, k, allp[(n, k)]) for n, k in chosen)
    text = "\n\n".join(f"[Page {n}]\n{p}" for n, _k, p in best)
    return text, sorted({n for n, _k, _p in best})


def split_questions(text, cap=8):
    """« A ? B ? » collé d'un coup → deux questions séparées (chacune est traitée seule, c'est plus fiable)."""
    text = re.sub(r"\s+", " ", text or "").strip()
    parts = [p.strip() for p in re.findall(r"[^?]+\?+|[^?]+$", text) if len(p.strip(" ?")) >= 3]
    return (parts or [text])[:cap] if text else []


def _qa_loose(t):
    """Texte réduit aux lettres et chiffres : « 0,20 %** » et « 0,20 % » se valent, comme un tiret ou une apostrophe typographique."""
    return re.sub(r"[^a-z0-9]+", "", _qa_norm(t))


def _qa_tokens(t):
    return re.findall(r"[a-z0-9]+", _qa_norm(t))


def _qa_in_order(extract, page_text):
    """L'extrait figure dans la page, à quelques mots près (cellules d'un tableau, signes parasites) : tous ses mots,
    dans l'ordre, sur une plage à peine plus longue que lui. Un extrait « recomposé » (mots pris à des endroits
    éloignés de la page) ne passe pas."""
    ex, pg = _qa_tokens(extract), _qa_tokens(page_text)
    if not ex or not pg:
        return False
    limit = 2 * len(ex) + 6
    for s0 in [i for i, w in enumerate(pg) if w == ex[0]]:
        j = s0
        for w in ex[1:]:
            try:
                j = pg.index(w, j + 1, s0 + limit)
            except ValueError:
                break
        else:
            return True
    return False


def _qa_extract_ok(extract, page_text):
    """Vrai si l'extrait (éventuellement avec des « … » entre ses morceaux) est bien dans le texte de la page."""
    loose_page = _qa_loose(page_text)
    for part in re.split(r"\.{3}|…", extract):
        part = part.strip()
        if len(_qa_loose(part)) < 6:
            continue
        if _qa_loose(part) not in loose_page and not _qa_in_order(part, page_text):
            return False
    return True


def _qa_unit_numbers(t):
    """Chiffres suivis d'une unité (« 8 ans », « 156 mois », « 283,56 € », « 0,24 % ») : [(chiffre, unité)]."""
    out = []
    for num, unit in re.findall(r"(\d[\d \u00a0\u202f]*(?:[,.]\d+)?)\s*(ans?|mois|jours?|€|euros?|%)", t or ""):
        out.append((re.sub(r"[ \u00a0\u202f]", "", num).replace(",", "."), "an" if unit.startswith("an") else
                    "jour" if unit.startswith("jour") else "€" if unit in ("€", "euro", "euros") else unit))
    return out


def ask_document(question, pages, client):
    """Répond à une question libre d'après le texte du document ([(n° de page, texte)]).
    D'abord l'IA reformule la question (pour bien en saisir le sens), puis répond uniquement d'après les passages
    retrouvés, en citant des extraits recopiés ; chaque extrait est ensuite revérifié dans le texte de la page.
    Renvoie {"comprise", "reponse", "trouve", "citations": [{"page", "extrait", "verifie"}]}."""
    question = re.sub(r"\s+", " ", question or "").strip()
    comprise, keys = question, _qa_keys(question.split())
    try:
        r = client.generate_json(
            "Tu aides à interroger un document (contrat, courrier, facture…). On te donne la question d'une personne. "
            "Reformule-la en une phrase complète et explicite, SANS en changer le sens ni répondre, en gardant les mots de "
            "la personne et sans ajouter de terme technique qu'elle n'a pas employé. Précise ce qu'on "
            "cherche. Réponds UNIQUEMENT en JSON : {\"question\": la question reformulée, \"cherche\": ce qu'on cherche "
            "(montant, date, durée, personne concernée, condition, oui ou non…), \"mots_cles\": 3 à 8 mots ou "
            "expressions, avec des synonymes utiles, pour retrouver le passage dans le document ; pense aux termes du contrat : arrêt maladie ≈ incapacité temporaire, perte "
            "d'emploi ≈ chômage, partir ≈ résilier}.", question)
        if isinstance(r, dict):
            comprise = re.sub(r"\s+", " ", str(r.get("question") or "")).strip() or question
            mk = r.get("mots_cles")
            keys = _qa_keys(([mk] if isinstance(mk, str) else list(mk or [])) + question.split()) or keys
    except OllamaError:
        raise
    text, shown = qa_passages(pages, keys)
    if not text:
        return {"comprise": comprise, "reponse": "", "trouve": False, "citations": []}
    r = client.generate_json(
        _sortie("Tu réponds en français à une question sur un document, UNIQUEMENT d'après le texte fourni, découpé en pages "
        "repérées par « [Page n] ». Tu n'inventes rien et tu ne complètes pas avec ce que tu supposes. Chiffres, dates "
        "et montants sont recopiés exactement. Si la question concerne plusieurs personnes ou plusieurs contrats, "
        "réponds pour chacun, mais ne rattache une information à une personne que si le texte le fait explicitement "
        "(sinon dis qu'elle figure dans le document sans l'attribuer). Si on demande une différence ou une "
        "comparaison, donne les deux valeurs puis calcule l'écart. Les citations sont des phrases ENTIÈRES et "
        "continues, sans « ... » ni mots ajoutés. Si le texte ne dit pas ce qu'on demande, mets \"trouve\": false et réponds quand même "
        "utilement : « Le document ne mentionne pas … » puis, s'il y a du texte voisin, ce qu'il dit de plus proche "
        "(par exemple les garanties ou clauses qui existent). Ne conclus jamais qu'une chose n'existe pas dans le "
        "contrat entier : tu ne vois que ce texte. Réponds UNIQUEMENT en "
        "JSON : {\"trouve\": true ou false, \"reponse\": réponse courte et claire, \"citations\": [{\"page\": numéro, "
        "\"extrait\": phrase recopiée MOT POUR MOT depuis le texte}]} avec 0 à 3 citations."),
        f"Question : {comprise}\n\nTexte du document :\n{text}")
    if not isinstance(r, dict):
        r = {}
    by_page = {n: t for n, t in pages}
    cites = []
    for c in (r.get("citations") or [])[:4]:
        if not isinstance(c, dict):
            continue
        ex = re.sub(r"\s+", " ", str(c.get("extrait") or "")).strip()
        try:
            pg = int(re.sub(r"\D", "", str(c.get("page")))) if c.get("page") is not None else None
        except ValueError:
            pg = None
        if len(ex) < 8:
            continue
        where = [pg] if pg in by_page else []
        found = [n for n in (where or by_page) if _qa_extract_ok(ex, by_page[n])]
        cites.append({"page": found[0] if found else pg, "extrait": ex, "verifie": bool(found)})
    rep = re.sub(r"\s+", " ", str(r.get("reponse") or "")).strip()
    trouve = bool(r.get("trouve", True)) and bool(rep)
    if not trouve and not rep:
        rep = tr("Le document ne mentionne pas ce point.")
    # chiffres de la réponse (nombre + unité) absents du texte : on le signale (ex. « 8 ans » alors que le texte dit 156 mois)
    known = set(_qa_unit_numbers("\n".join(t for _n, t in pages)))
    suspects = sorted({f"{a} {b}" for a, b in _qa_unit_numbers(rep) if (a, b) not in known})
    return {"comprise": comprise, "reponse": rep, "trouve": trouve, "citations": cites, "suspects": suspects}


def ai_opinion(pages, client, doc_type="autre", hints=""):
    """Avis prudent de l'assistant sur le document, d'après son seul contenu :
    {"favorable": [{"page","texte"}], "vigilance": [...], "questions": [str]} (pages vérifiées)."""
    chunks = summary_chunks(pages)
    fav, vig, qs = [], [], []
    for ch in chunks:
        r = client.generate_json(
            _sortie("Tu donnes ton AVIS, prudent et honnête, sur un extrait de document, en français, d'après son SEUL contenu "
            f"(type : {DOC_TYPES.get(doc_type, DOC_TYPES['autre'])}). Tu ne connais PAS les prix du marché : ne dis jamais "
            "qu'un taux ou un prix est bon ou mauvais par comparaison, dis seulement ce que le texte permet de constater. "
            "Tu n'inventes rien et tu ne donnes pas de conseil juridique ou financier. Le texte est découpé en pages "
            "repérées par « [Page n] ». Réponds UNIQUEMENT en JSON : {\"favorable\": au plus 4 éléments plutôt "
            "rassurants ou avantageux, chacun {\"page\": numéro, \"texte\": une phrase} ; \"vigilance\": au plus 5 points "
            "qui demandent de l'attention (coût variable, exclusions, délais, écarts entre personnes ou contrats, "
            "garanties qui manquent, chiffres incohérents), chacun {\"page\": numéro, \"texte\": une phrase} ; "
            "\"questions\": au plus 4 questions utiles à poser à l'assureur ou à la banque (des phrases, pas des objets)}. "
            "Si plusieurs personnes ou contrats sont concernés, compare-les (taux, montants, âges, garanties) et "
            "signale ce qui diffère ; signale aussi les protections courantes qui ne sont PAS mentionnées dans ce texte "
            "(par exemple perte d'emploi) en précisant que c'est « non mentionné dans ce document ». Si une liste est vide, mets []."),
            (("Éléments déjà relevés automatiquement dans tout le document (à prendre en compte) :\n" + hints + "\n\n") if hints else "")
            + ch["text"])
        if not isinstance(r, dict):
            continue
        pg = set(ch["pages"])
        fav += _clean_items(r.get("favorable"), pg)
        vig += _clean_items(r.get("vigilance"), pg)
        for q in (r.get("questions") or []):
            if isinstance(q, dict):
                q = q.get("texte") or q.get("question") or q.get("text") or ""
            q = re.sub(r"\s+", " ", str(q)).strip()
            if len(q) > 8 and q not in qs:
                qs.append(q)
    fav, vig = _sum_merge(fav, 0.4)[:5], _sum_merge(vig, 0.4)[:6]
    return {"favorable": fav, "vigilance": vig, "questions": qs[:5]}


# icône, couleur forte, couleur pâle de chaque thème du résumé
SUM_STYLE = {
    "Parties, contrat et références": ("📋", "#2b6cb0", "#e6f0fa"),
    "Montants, taux et coûts": ("💶", "#2f855a", "#e6f5ec"),
    "Dates et échéances": ("📅", "#b7791f", "#fdf3de"),
    "Garanties et risques couverts": ("🛡️", "#6b46c1", "#efe9fa"),
    "Révisions, conditions et résiliation": ("🔄", "#c05621", "#fdeee3"),
}
SUM_STYLE_DEFAULT = ("📌", "#4a5568", "#edf0f3")
SUM_FIGURE_STYLE = {"Montants": ("💶", "#2f855a", "#e6f5ec"), "Taux": ("📊", "#2b6cb0", "#e6f0fa"),
                    "Dates": ("📅", "#b7791f", "#fdf3de"), "Références": ("🔖", "#6b46c1", "#efe9fa")}


def pages_label(pages):
    """« p. 2 », « p. 2, 6 » ou « p. ? »."""
    return tr("p. ") + ", ".join(str(g) for g in pages) if pages else tr("p. ") + "?"


def summary_to_text(result, title="", doc_type="", pages_total=0, risk=None):
    """Version texte du résumé (copie, export)."""
    lay = summary_layout(result, risk, doc_type or None)
    lines = []
    if title:
        lines.append(title)
        lines.append("=" * len(title))
    lines.append(tr("Résumé automatique par l'IA : à vérifier dans le document, il peut manquer des éléments "
                     "ou contenir des erreurs."))
    meta = []
    if doc_type:
        meta.append(tr("Type : %s") % tr(DOC_TYPES.get(doc_type, doc_type)))
    if pages_total:
        meta.append(tr("%d page(s)") % pages_total)
    if meta:
        lines.append(" · ".join(meta))
    lines += ["", tr("L'ESSENTIEL"), lay["essentiel"] or tr("(rien de notable)"), ""]
    if lay["chiffres"]:
        lines.append(tr("CHIFFRES CLÉS"))
        for label, vals in lay["chiffres"]:
            lines.append(f"  {tr(label)} : " + " ; ".join(f"{v} ({pages_label(pg)})" for v, pg in vals))
        lines.append("")
    if not lay["groupes"]:
        lines += [tr("POINTS IMPORTANTS"), "  " + tr("(aucun)"), ""]
    for title_g, items in lay["groupes"]:
        lines.append(tr(title_g).upper())
        for it in items:
            lines.append(f"  • [{pages_label(it['pages'])}] {it['texte']}" + (" ⚠" if it.get("alerte") else ""))
        lines.append("")
    if lay["anomalies"]:
        lines.append(tr("⚠ À CONTRÔLER"))
        for it in lay["anomalies"]:
            lines.append(f"  • [{pages_label(it['pages'])}] {it['texte']}")
        lines.append("")
    _ic, small_title, small_none = _SMALL_TITLES.get(doc_type, _SMALL_TITLE_DEFAULT)
    lines.append(tr(small_title).upper())
    if not lay["petites"]:
        lines.append("  " + tr(small_none))
    for it in lay["petites"]:
        lines.append(f"  • [{pages_label(it['pages'])}] {it['texte']}")
    lines.append("")
    if lay["lignes"]:
        lines.append(tr("LIGNES LUES PAR LE PROGRAMME (à comparer avec la page)"))
        for it in lay["lignes"]:
            lines.append(f"  • [{pages_label(it['pages'])}] {it['texte']}")
        lines.append("")
    if lay["risque"]:
        lines.append(tr("PASSAGES REPÉRÉS PAR MOTS-CLÉS (sans IA, à relire)"))
        for it in lay["risque"]:
            lines.append(f"  • [p. {it['page']}] ({it['mot']}) {it['texte']}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
