"""Rendu des pages (pdftoppm, ghostscript, PyMuPDF, pdfimages) et résolution des pages.

Module de l'éditeur de PDF (Boîte à outils Dolphin), extrait de pdf_page_picker.py : le code est identique."""
import sys
import os
import re
import shutil
import threading
import subprocess
import hashlib
import time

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
    import pymupdf
    HAS_PYMUPDF = True
except ImportError:
    try:
        import fitz as pymupdf      # anciennes versions de PyMuPDF (ex. Ubuntu 24.04 : python3-fitz)
        HAS_PYMUPDF = True
    except ImportError:
        HAS_PYMUPDF = False

try:
    __import__("PyQt6.QtSvg")          # on veut seulement savoir si QtSvg est là
    HAS_SVG = True
except ImportError:      # icônes alors prises dans le thème d'icônes du système
    HAS_SVG = False



RENDU_SANS_PROGRES = 180      # secondes sans aucune nouvelle page : le rendu est considéré comme bloqué


def _tranches(pages):
    """Découpe un long document pour le rendre sur plusieurs cœurs : liste d'options -f / -l de pdftoppm.
    La moitié des cœurs annoncés (le reste de l'ordinateur doit rester fluide), 8 au plus, et 500 Mo libres pour chacun."""
    if not pages or pages < 60:
        return [[]]
    try:
        with open("/proc/meminfo", encoding="ascii") as fh:
            libre = next(int(ligne.split()[1]) for ligne in fh if ligne.startswith("MemAvailable")) // 1024
    except (OSError, StopIteration, ValueError):
        libre = 1000
    n = max(1, min(8, (os.cpu_count() or 2) // 2, libre // 500))
    if n == 1:
        return [[]]
    bornes = [pages * k // n for k in range(n + 1)]
    return [["-f", str(a + 1), "-l", str(b)] for a, b in zip(bornes, bornes[1:])]


def render_pages(pdf_path, work_dir, name_prefix="page", tick=None, pages=None):
    """Rend chaque page du PDF en image JPEG dans work_dir.
    Renvoie la liste des chemins d'images, dans l'ordre des pages.
    name_prefix permet d'éviter les collisions de noms de fichiers
    quand on importe plusieurs PDF différents dans le même dossier
    de travail.
    tick (facultatif) : fonction appelée environ dix fois par seconde pendant le rendu, avec le nombre de
    pages déjà rendues ; elle permet à la fenêtre de faire avancer une barre et de rester réactive.
    pages (facultatif) : nombre de pages, pour répartir un long document sur plusieurs cœurs.
    Aucune limite de durée tant que des pages arrivent."""
    prefix = os.path.join(work_dir, name_prefix)
    # "-scale-to" borne le plus grand côté en pixels, quelle que soit la taille physique de la page déclarée
    # dans le PDF - contrairement à "-r" (DPI fixe), qui peut produire une image énorme (et donc un QPixmap
    # refusé par Qt, cf. commentaire sur QImageReader.setAllocationLimit) si la page source a une taille
    # aberrante. 1600 px de long côté est largement de quoi remplir la visionneuse en plein écran.
    done_pat = re.compile(re.escape(os.path.basename(prefix)) + r"-\d+\.jpg$")
    procs = [subprocess.Popen(["pdftoppm", "-jpeg", "-scale-to", "1600"] + tranche + [pdf_path, prefix],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for tranche in _tranches(pages)]
    try:
        faites, dernier = 0, time.monotonic()
        while any(p.poll() is None for p in procs):
            n = sum(1 for f in os.listdir(work_dir) if done_pat.match(f))
            if n != faites:
                faites, dernier = n, time.monotonic()
            elif time.monotonic() - dernier > RENDU_SANS_PROGRES:
                break
            if tick is not None:
                tick(n)
            time.sleep(0.1)
    finally:
        for p in procs:
            if p.poll() is None:
                p.kill()
            p.wait()
    base_name = os.path.basename(prefix)
    # Filtre strict (préfixe + tiret + chiffres) plutôt qu'un simple
    # startswith() : sinon name_prefix="import7" capte aussi
    # "import70-1.jpg", "import7gs-1.jpg", "import7direct-1.jpg" etc.
    # présents dans le même dossier de travail partagé pour toute la
    # session - un import peut alors récupérer les miniatures d'un
    # tout autre document.
    name_pattern = re.compile(re.escape(base_name) + r"-\d+\.jpg$")
    images = sorted(
        f for f in os.listdir(work_dir) if name_pattern.match(f)
    )
    # pdftoppm nomme les fichiers <prefix>-1.jpg, <prefix>-2.jpg... ou
    # <prefix>-01.jpg selon le nombre de pages ; on trie numériquement
    def page_num(filename):
        digits = "".join(c for c in filename if c.isdigit())
        return int(digits) if digits else 0

    images.sort(key=page_num)
    return [os.path.join(work_dir, f) for f in images]


def render_pages_via_ghostscript(pdf_path, work_dir, name_prefix="page", dpi=140):
    """Rend chaque page en image JPEG directement via ghostscript
    (sans passer par pdftoppm/poppler) - un chemin de traitement
    totalement différent, utile en dernier recours quand poppler
    échoue sur des données d'image corrompues que ghostscript sait
    quand même interpréter correctement."""
    prefix_pattern = os.path.join(work_dir, f"{name_prefix}-%d.jpg")
    subprocess.run(
        ["gs", "-sDEVICE=jpeg", f"-r{dpi}", "-dNOPAUSE", "-dBATCH", "-dQUIET",
         f"-o{prefix_pattern}", pdf_path],
        capture_output=True, timeout=180
    )
    name_pattern = re.compile(re.escape(name_prefix) + r"-\d+\.jpg$")
    images = sorted(
        (f for f in os.listdir(work_dir) if name_pattern.match(f)),
        key=lambda f: int("".join(c for c in f if c.isdigit()) or 0)
    )
    return [os.path.join(work_dir, f) for f in images]


def detect_image_dpi(image_path, fallback=150):
    """Lit la résolution enregistrée dans les métadonnées de l'image
    (x et y) et la renvoie si elle semble plausible pour un vrai scan.
    Une valeur de 72 est traitée comme 'pas d'info fiable' (c'est la
    valeur par défaut que beaucoup d'outils inscrivent quand aucune
    résolution n'a jamais été réellement précisée, pas une intention
    réelle de scanner à 72 ppp). Dans ce cas, ou si la valeur est hors
    d'une plage raisonnable (trop basse ou absurdement haute), on
    utilise `fallback` - volontairement bas plutôt que haut : sous-
    estimer donne une page un peu plus grande que nécessaire (sans
    conséquence), alors que surestimer donnerait une page trop petite,
    au contenu écrasé."""
    try:
        result = subprocess.run(
            # -units PixelsPerInch : sans ça, identify renvoie la valeur
            # dans l'unité STOCKÉE par le format (les PNG gardent des
            # pixels/centimètre : 300 ppp sortait "118.11", pris à tort
            # pour 118 ppp). Avec l'option, tout est converti en ppp.
            ["identify", "-units", "PixelsPerInch", "-format", "%x %y", image_path],
            capture_output=True, text=True, timeout=15
        )
        parts = result.stdout.strip().split()
        if len(parts) != 2:
            return fallback
        x_dpi, y_dpi = float(parts[0]), float(parts[1])
        # Arrondi indispensable : la conversion pixels/mètre -> ppp
        # donne des valeurs comme 72.01 ou 150.01, qui ne seraient
        # sinon pas reconnues comme "72 = pas d'info fiable".
        dpi = round(min(x_dpi, y_dpi))  # la plus prudente des deux si elles diffèrent
        if dpi == 72:
            return fallback
        if 50 <= dpi <= 600:
            return int(dpi)
        if dpi > 600:
            # Résolution aberrante (ex. 762 ppp pour un scan A4 de 2550 x 3508 px) :
            # la page serait grande comme une carte de visite. On ignore cette
            # métadonnée et on choisit la résolution qui donne une page proche
            # d'un A4 (côté long ≈ 29,7 cm), sans jamais dépasser 600 ni descendre sous 72.
            fit = _dpi_fit_a4(image_path)
            if fit:
                return fit
        return fallback
    except (subprocess.SubprocessError, ValueError, OSError):
        return fallback


def _dpi_fit_a4(image_path):
    """Résolution (ppp) qui donne à l'image un côté long d'environ 29,7 cm (A4),
    ou None si la taille en pixels est illisible."""
    try:
        r = subprocess.run(["identify", "-format", "%w %h", image_path],
                           capture_output=True, text=True, timeout=15)
        w, h = (float(v) for v in r.stdout.split()[:2])
        return int(max(72, min(600, round(max(w, h) / 11.69))))
    except (subprocess.SubprocessError, ValueError, OSError):
        return None


def pdf_small_pages(pdf_path, min_area=298.0 * 420.0):
    """Pages plus petites qu'un A6 (298 x 420 pt) : renvoie (nombre, largeur_cm,
    hauteur_cm de la première page concernée). (0, 0, 0) si aucune ou si illisible."""
    try:
        r = subprocess.run(["pdfinfo", "-f", "1", "-l", "100000", pdf_path],
                           capture_output=True, text=True, timeout=60)
    except (subprocess.SubprocessError, OSError):
        return 0, 0, 0
    count, first = 0, None
    for m in re.finditer(r"^Page\s+\d+\s+size:\s+([\d.]+)\s+x\s+([\d.]+)\s+pts", r.stdout, re.M):
        w, h = float(m.group(1)), float(m.group(2))
        if w * h < min_area:
            count += 1
            if first is None:
                first = (w * 2.54 / 72, h * 2.54 / 72)
    return (count, first[0], first[1]) if first else (0, 0, 0)


def short_path_id(path):
    """Identifiant court et STABLE d'un chemin (md5) pour nommer les fichiers
    de travail. hash() de Python change à chaque lancement et, réduit
    modulo 100000, peut produire des collisions entre deux chemins."""
    return hashlib.md5(path.encode(), usedforsecurity=False).hexdigest()[:10]


def get_pdf_page_count(pdf_path):
    """Renvoie le nombre de pages annoncé par pdfinfo pour ce PDF, ou
    None si indéterminable. Sert à vérifier qu'un rendu n'a pas
    silencieusement perdu des pages en cours de route (pas juste
    produit des miniatures floues/trop petites, mais carrément moins
    de pages que prévu)."""
    try:
        result = subprocess.run(
            ["pdfinfo", pdf_path], capture_output=True, text=True, timeout=30
        )
        for line in result.stdout.splitlines():
            if line.startswith("Pages:"):
                return int(line.split(":")[1].strip())
    except (subprocess.SubprocessError, ValueError, OSError):
        pass
    return None


def render_pages_via_pdfimages(pdf_path, work_dir, name_prefix="page"):
    """Extrait directement l'image intégrée de chaque page, sans
    jamais passer par le rendu de la page entière (taille de page,
    transformation de coordonnées...). Contourne ainsi les PDF dont
    la taille de page déclarée est corrompue/démesurée, cause
    probable du 'Bogus memory allocation size' que provoquent
    pdftoppm/ghostscript sur de tels fichiers - alors que l'image
    elle-même, extraite brute, est parfaitement intacte. Ne fonctionne
    que pour des PDF scannés avec une image par page (cas courant) ;
    renvoie une liste vide si une page n'a pas exactement une image
    à en extraire, pour ne pas produire un résultat à moitié bon."""
    info = subprocess.run(["pdfinfo", pdf_path], capture_output=True, text=True, timeout=30)
    num_pages = 0
    for line in info.stdout.splitlines():
        if line.startswith("Pages:"):
            try:
                num_pages = int(line.split(":")[1].strip())
            except ValueError:
                pass
            break
    if not num_pages:
        return []

    images = []
    for page_num in range(1, num_pages + 1):
        page_prefix = os.path.join(work_dir, f"{name_prefix}img{page_num}")
        subprocess.run(
            ["pdfimages", "-j", "-f", str(page_num), "-l", str(page_num), pdf_path, page_prefix],
            capture_output=True, timeout=60
        )
        base_name = os.path.basename(page_prefix)
        # Même précaution que pour render_pages() : "import7img1"
        # doit capter "import7img1.jpg" ou "import7img1-0.jpg", pas
        # "import7img10.jpg" (page 10) à cause d'un simple startswith().
        name_pattern = re.compile(re.escape(base_name) + r"(\.[a-zA-Z0-9]+|-\d+\.[a-zA-Z0-9]+)$")
        candidates = sorted(f for f in os.listdir(work_dir) if name_pattern.match(f))
        if not candidates:
            return []  # une page sans image extraite : on abandonne cette approche
        images.append(os.path.join(work_dir, candidates[0]))

    return images


def render_pages_via_pymupdf(pdf_path, work_dir, name_prefix="page", dpi=140):
    """Rend chaque page en image JPEG via PyMuPDF (moteur MuPDF) -
    encore un moteur de lecture PDF différent de poppler et de
    ghostscript, parfois plus tolérant sur des données d'image
    particulières que les deux autres rejettent. Renvoie une liste
    vide si PyMuPDF n'est pas installé, ou en cas d'échec."""
    if not HAS_PYMUPDF:
        return []
    doc = None
    try:
        doc = pymupdf.open(pdf_path)
        images = []
        zoom = dpi / 72  # PyMuPDF travaille en points (72 par pouce) par défaut
        matrix = pymupdf.Matrix(zoom, zoom)
        for i, page in enumerate(doc):
            pix = page.get_pixmap(matrix=matrix)
            output_path = os.path.join(work_dir, f"{name_prefix}-{i + 1}.jpg")
            pix.save(output_path)
            images.append(output_path)
        return images
    except Exception:
        return []
    finally:
        if doc is not None:
            doc.close()


# Résolution du rendu d'une page PDF pour la visionneuse et la fusion. Toute
# page PDF transformée en image (luminosité/contraste, capture de zone,
# fusion recto/verso) doit enregistrer CETTE valeur comme "dpi", sinon
# create_pdf() retombe sur 150 et la page sort 33 % trop grande
# (A4 -> 794 x 1123 pt au lieu de 595 x 842).
HIGHRES_DPI = 200


HIGHRES_LONG_SIDE = 3500     # côté long visé (px) : ≈ un A4 à 300 ppp
HIGHRES_MAX_DPI = 1000
_PAGE_DPI_CACHE = {}
_PROCS = set()                   # pdftoppm de préparation en cours (arrêtés proprement à la fermeture du programme)
_sortie_prevue = []
_EN_COURS = {}                    # rendus préparés en arrière-plan en ce moment (préfixe -> événement de fin)


def pdf_page_dpi(pdf_path, page_num):
    """Résolution (ppp) à laquelle rendre une page pour obtenir ~3500 px sur
    son grand côté, avec un plancher de 200 ppp. Indispensable pour les PDF
    de scans dont la page est minuscule (ex. 241 x 331 pt avec une image de
    2550 x 3508 px) : 200 ppp ne donnerait que ~900 px et perdrait tout le
    détail."""
    key = (pdf_path, page_num)
    if key in _PAGE_DPI_CACHE:
        return _PAGE_DPI_CACHE[key]
    dpi = HIGHRES_DPI
    try:
        out = subprocess.run(
            ["pdfinfo", "-f", str(page_num), "-l", str(page_num), pdf_path],
            capture_output=True, text=True, timeout=30).stdout
        m = re.search(r"Page\s+%d\s+size:\s+([\d.]+)\s+x\s+([\d.]+)" % int(page_num), out)
        if m:
            long_pt = max(float(m.group(1)), float(m.group(2)))
            if long_pt > 0:
                dpi = int(round(HIGHRES_LONG_SIDE / (long_pt / 72.0)))
                dpi = max(HIGHRES_DPI, min(HIGHRES_MAX_DPI, dpi))
    except (OSError, subprocess.TimeoutExpired, ValueError):
        pass
    _PAGE_DPI_CACHE[key] = dpi
    return dpi


def render_single_page_highres(pdf_path, page_num, work_dir, dpi=None, nice=False):
    """Rend une seule page en haute résolution (pour l'aperçu au
    double-clic et pour la fusion recto/verso), plus nette que
    d'agrandir la petite miniature de la grille. Renvoie le chemin de
    l'image, ou None si échec."""
    # Le préfixe doit être unique par SOURCE, pas seulement par
    # numéro de page - sinon deux PDF différents partageant le même
    # numéro de page (par exemple la page 1 de deux documents
    # importés séparément) s'écrasent mutuellement au même chemin de
    # fichier, et le second rendu remplace le premier avant même
    # d'avoir pu être utilisé (bug réel rencontré avec la fusion
    # recto/verso de deux PDF d'une seule page chacun).
    dpi = dpi or pdf_page_dpi(pdf_path, page_num)
    source_id = hashlib.md5(pdf_path.encode(), usedforsecurity=False).hexdigest()[:10]
    prefix = os.path.join(work_dir, f"preview-{source_id}-{page_num}-{dpi}")
    deja = prefix + ".jpg"
    attente = _EN_COURS.get(prefix)
    if attente is not None and not nice:
        attente.wait(90)                         # le même rendu se prépare déjà en arrière-plan : on l'attend au lieu de le refaire
    try:
        # Rendu déjà fait pour cette page (réouverture de la visionneuse) : on le réutilise, le PDF n'ayant pas changé
        if os.path.getsize(deja) > 0 and os.path.getmtime(deja) >= os.path.getmtime(pdf_path):
            return deja
    except OSError:
        pass
    if nice:
        if _ARRET.is_set() or prefix in _EN_COURS:
            return None
        _EN_COURS[prefix] = threading.Event()
    try:
        return _rendre_page(prefix, pdf_path, page_num, dpi, nice)
    finally:
        ev = _EN_COURS.pop(prefix, None) if nice else None
        if ev is not None:
            ev.set()


_ARRET = threading.Event()        # posé à la fermeture du programme : les préparations en arrière-plan s'arrêtent net
_FILS = []                        # fils de préparation (attendus à la fermeture)


def lancer_preparation(fonction):
    """Lance `fonction` dans un fil d'arrière-plan suivi : à la fermeture du programme il est arrêté puis attendu, pour qu'aucun
    fil ne tourne encore pendant l'arrêt de Python (plantage rare à la sortie)."""
    _surveiller_sortie()
    fil = threading.Thread(target=fonction, daemon=True)
    _FILS[:] = [f for f in _FILS if f.is_alive()]
    _FILS.append(fil)
    fil.start()
    return fil


def _surveiller_sortie():
    """À la fermeture du programme, arrête les préparations en cours : elles n'écrivent plus dans un dossier temporaire
    en train d'être supprimé. Enregistré au premier usage, donc exécuté avant le nettoyage du dossier."""
    if _sortie_prevue:
        return
    import atexit
    _sortie_prevue.append(True)

    def arreter():
        _ARRET.set()
        for p in list(_PROCS):
            try:
                p.kill()
                p.wait(5)
            except (OSError, subprocess.TimeoutExpired):
                pass
        for f in list(_FILS):
            f.join(5)
    atexit.register(arreter)


def _rendre_page(prefix, pdf_path, page_num, dpi, nice):
    cible = prefix + (".tmp%d" % os.getpid() if nice else "")     # préparation en arrière-plan : fichier posé d'un coup à la fin
    cmd = ["pdftoppm", "-jpeg", "-jpegopt", "quality=95", "-singlefile", "-r", str(dpi),
           "-f", str(page_num), "-l", str(page_num), pdf_path, cible]
    if nice and shutil.which("nice"):
        cmd = ["nice", "-n", "10"] + cmd
    if nice:
        _surveiller_sortie()
        proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        _PROCS.add(proc)
        try:
            proc.wait(timeout=60)
        except subprocess.TimeoutExpired:
            proc.kill()
        finally:
            _PROCS.discard(proc)
    else:
        subprocess.run(cmd, capture_output=True, timeout=60)
    if nice:
        try:
            os.replace(cible + ".jpg", prefix + ".jpg")
        except OSError:
            return None
    output_path = prefix + ".jpg"
    if os.path.isfile(output_path):
        return output_path
    return None
