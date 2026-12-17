"""Langues de la reconnaissance de texte (OCR) : liste proposée, choix mémorisé, chaîne passée à tesseract.

Le choix est un simple fichier texte (~/.config/dolphin-scripts/ocr_langues.txt) : des codes séparés par « + » (ex. fra+deu).
Sans fichier, le comportement reste celui d'avant : français, sinon anglais.
"""
import os
import re
import shutil
import subprocess

FICHIER = os.path.expanduser("~/.config/dolphin-scripts/ocr_langues.txt")
INTEGREES = ("fra", "eng", "osd")            # incluses dans l'AppImage
CODE = re.compile(r"^[a-z]{3}(_[a-z]{3,4})?$")

# (code tesseract, nom en français, nom du paquet openSUSE ou None si inconnu)
LANGUES = (
    ("fra", "français", "french"), ("eng", "anglais", "english"), ("deu", "allemand", "german"),
    ("spa", "espagnol", "spanish"), ("ita", "italien", "italian"), ("por", "portugais", "portuguese"),
    ("nld", "néerlandais", "dutch"), ("cat", "catalan", "catalan"), ("glg", "galicien", "galician"),
    ("eus", "basque", "basque"), ("dan", "danois", "danish"), ("swe", "suédois", "swedish"),
    ("nor", "norvégien", "norwegian"), ("fin", "finnois", "finnish"), ("isl", "islandais", "icelandic"),
    ("pol", "polonais", "polish"), ("ces", "tchèque", "czech"), ("slk", "slovaque", "slovak"),
    ("hun", "hongrois", "hungarian"), ("ron", "roumain", "romanian"), ("bul", "bulgare", "bulgarian"),
    ("hrv", "croate", "croatian"), ("slv", "slovène", "slovenian"), ("srp", "serbe", "serbian"),
    ("ell", "grec", "greek"), ("tur", "turc", "turkish"), ("rus", "russe", "russian"),
    ("ukr", "ukrainien", "ukrainian"), ("lit", "lituanien", "lithuanian"), ("lav", "letton", "latvian"),
    ("est", "estonien", "estonian"), ("heb", "hébreu", "hebrew"), ("ara", "arabe", "arabic"),
    ("jpn", "japonais", "japanese"), ("kor", "coréen", "korean"), ("vie", "vietnamien", "vietnamese"),
    ("chi_sim", "chinois simplifié", None), ("chi_tra", "chinois traditionnel", None),
)
NOMS = {c: n for c, n, _s in LANGUES}
NOMS_SUSE = {c: s for c, _n, s in LANGUES if s}


def nom(code):
    return NOMS.get(code, code)


def proposees(famille):
    """Codes proposés à l'installation pour une famille de distributions (ceux dont le nom de paquet est connu)."""
    codes = [c for c, _n, _s in LANGUES]
    if famille in ("debian", "fedora", "arch", "mageia", "suse"):      # Mageia 10 et openSUSE Leap 16.1 : liste vérifiée
        return codes
    return [c for c in codes if c in INTEGREES[:2]]


def lire():
    """Codes choisis (liste), ou [] si rien n'est mémorisé."""
    try:
        with open(FICHIER, encoding="utf-8") as f:
            brut = f.read(200)
    except OSError:
        return []
    return [c for c in brut.strip().split("+") if CODE.match(c)]


def ecrire(codes):
    codes = [c for c in dict.fromkeys(codes) if CODE.match(c)]
    os.makedirs(os.path.dirname(FICHIER), exist_ok=True)
    with open(FICHIER, "w", encoding="utf-8") as f:
        f.write("+".join(codes) + "\n")


def disponibles():
    """Langues que tesseract sait lire en ce moment (hors « osd » et « equ »), ou ensemble vide s'il est absent."""
    if shutil.which("tesseract") is None:
        return set()
    try:
        r = subprocess.run(["tesseract", "--list-langs"], capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return set()
    lignes = (r.stdout + "\n" + r.stderr).splitlines()
    return {l.strip() for l in lignes if CODE.match(l.strip())}


def chaine(dispo=None):
    """Argument « -l » pour tesseract (ex. « fra+deu »), ou None si aucune langue n'est utilisable.
    Seules les langues réellement installées sont gardées ; sans choix valable : français, sinon anglais."""
    dispo = disponibles() if dispo is None else dispo
    choisies = [c for c in lire() if c in dispo]
    if choisies:
        return "+".join(choisies)
    if "fra" in dispo:
        return "fra"
    if "eng" in dispo:
        return "eng"
    return None


def principale(dispo=None):
    """Première langue choisie (sert aux lectures rapides, comme la détection du sens d'une page)."""
    s = chaine(dispo)
    return s.split("+")[0] if s else None
