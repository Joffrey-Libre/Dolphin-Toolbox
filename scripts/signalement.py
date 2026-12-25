#!/usr/bin/env python3
"""Signaler un problème : rapport de diagnostic préparé AVEC l'accord de la personne.

Rien n'est envoyé automatiquement. La fenêtre montre tout ce qui sera inclus (une case par élément, un aperçu du
contenu) ; le rapport est enregistré dans un fichier, puis la messagerie par défaut s'ouvre avec le message déjà rédigé
et le rapport joint (ou, à défaut, le dossier du fichier). Aucun serveur, aucun mot de passe dans le code.

Contenu : seulement des informations techniques (versions, système, fin des journaux). Jamais le contenu des documents ;
le dossier personnel est remplacé par « ~ » et le nom d'utilisateur par « utilisateur ».
"""
import datetime
import getpass
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import urllib.parse
import zipfile

import projet

try:
    import i18n
except ImportError:                                           # sans traduction : tout reste en français
    i18n = None


def _t(texte):
    """Texte traduit dans la langue de l'interface (français : inchangé)."""
    return i18n.tr(texte) if i18n else texte

DOSSIER_CACHE = os.path.expanduser("~/.cache/dolphin-scripts")
DOSSIER_RAPPORTS = os.path.join(DOSSIER_CACHE, "rapports")
JOURNAL_ERREURS = os.path.join(DOSSIER_CACHE, "editeur-pdf-erreurs.log")
JOURNAL_PLANTAGE = os.path.join(DOSSIER_CACHE, "plantage.log")
JOURNAL_PLANTAGE_PRECEDENT = os.path.join(DOSSIER_CACHE, "plantage-precedent.log")
JOURNAL_DETAIL = os.path.join(DOSSIER_CACHE, "detail.log")
MODE_DETAILLE = os.path.join(DOSSIER_CACHE, "mode-detaille.txt")          # présent = mode détaillé activé
PAS_DE_PROPOSITION = os.path.expanduser("~/.config/dolphin-scripts/pas-de-proposition-rapport.txt")
DOSSIER_LOGS_INSTALLEUR = os.path.expanduser("~/.local/state/dolphin-scripts/logs")
MIN_DESCRIPTION = 10                                                     # caractères : quelques mots suffisent
TAILLE_MAX_IMAGE = 1600                                                  # px : les captures sont réduites avant l'envoi

_deja_propose = [False]



# ---------------------------------------------------------------- collecte (sans interface)
def _sortie(commande, delai=4):
    """Première ligne de la sortie d'une commande (vide si elle manque ou tarde)."""
    try:
        r = subprocess.run(commande, capture_output=True, text=True, timeout=delai)
        ligne = (r.stdout or r.stderr or "").strip().splitlines()
        return ligne[0].strip() if ligne else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def anonymiser(texte):
    """Dossier personnel → « ~ », nom d'utilisateur → « utilisateur » (dans tout le texte du rapport)."""
    maison = os.path.expanduser("~")
    texte = texte.replace(maison, "~")
    try:
        nom = getpass.getuser()
    except Exception:                                         # noqa: BLE001
        nom = ""
    if nom and len(nom) > 2:
        texte = re.sub(r"(?<![\w.-])" + re.escape(nom) + r"(?![\w.-])", "utilisateur", texte)
    try:
        machine = socket.gethostname().split(".")[0]
    except Exception:                                         # noqa: BLE001
        machine = ""
    if machine and len(machine) > 2:
        texte = re.sub(r"(?<![\w.-])" + re.escape(machine) + r"(?![\w.-])", "ordinateur", texte)
    return _masquer_divers(_masquer_chemins_perso(texte))


# Ce qui n'est pas dans le dossier personnel mais reste personnel : disques de données, clés USB, partages réseau,
# noms de documents isolés, adresses mail, adresses IP, IBAN. Les chemins du logiciel lui-même restent lisibles.
_CHEMIN_HORS_MAISON = re.compile(r"(?<![\w.~/-])/(?:mnt|media|run/media|srv|data|net|home|tmp|var/tmp)/(?!dolphin|tmp-rapport)[^\s\"'«»<>|]*")
_CHEMIN_HORS_MAISON_GUILLEMETS = re.compile(r"([\"'])(/(?:mnt|media|run/media|srv|data|net|home|tmp|var/tmp)/(?!dolphin|tmp-rapport)[^\n]*?)\1")
_ADRESSE_RESEAU = re.compile(r"\b(?:smb|nfs|ftp|sftp|mtp|davs?|afp)://[^\s\"'«»<>]+", re.I)
_NOM_DOCUMENT = re.compile(r"(?<![\w/~.-])[^\s\"'«»<>|/:;,()\[\]]+\.(?:pdf|odt|ods|odp|docx?|xlsx?|pptx?|jpe?g|png|tiff?|heic|webp|bmp|gif|txt|csv|epub|mp3|flac|ogg|wav|mp4|mkv|avi|iso|gpg)\b", re.I)
_COURRIEL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_IP = re.compile(r"(?<![\w.])(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)(?![\w.])")
_IBAN = re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){3,7}(?: ?[A-Z0-9]{1,4})?\b")


def _masquer_divers(texte):
    def chemin(m):
        ext = os.path.splitext(m.group(0).rstrip("/"))[1]
        return "/[chemin masqué]" + (ext if 0 < len(ext) <= 6 and " " not in ext and "/" not in ext else "")
    texte = _ADRESSE_RESEAU.sub("[adresse masquée]", texte)
    texte = _CHEMIN_HORS_MAISON_GUILLEMETS.sub(lambda m: m.group(1) + chemin(re.match(".*", m.group(2))) + m.group(1), texte)
    texte = _CHEMIN_HORS_MAISON.sub(chemin, texte)
    texte = _COURRIEL.sub("[adresse mail masquée]", texte)
    texte = _IBAN.sub("[numéro de compte masqué]", texte)
    texte = _IP.sub("[adresse IP masquée]", texte)
    return _NOM_DOCUMENT.sub(lambda m: "[fichier masqué]" + os.path.splitext(m.group(0))[1], texte)


# Dossiers propres au logiciel : leurs chemins restent visibles (utiles au diagnostic), tout le reste du dossier personnel est masqué
_CHEMINS_LOGICIEL = (".config/dolphin-scripts", ".cache/dolphin-scripts", ".local/share/dolphin-scripts", "Logiciels/dolphin-scripts",
                     "scripts/dolphin", ".local/share/kio/servicemenus", ".local/share/applications", ".local/share/icons",
                     ".local/state", ".config/kdeglobals", ".config/krename", ".config/publieur-dolphin")
_PERSO_ENTRE_GUILLEMETS = re.compile(r"([\"'])(?:file://)?(~/[^\n]*?)\1")
_PERSO_LIBRE = re.compile(r"(?<![\w.~/])(?:file://)?~/(?!\[chemin masqué\])[^\n]*")


def _masquer_chemins_perso(texte):
    """Les noms de dossiers et de fichiers personnels (ex. ~/Famille/Impots/avis.pdf) ne doivent jamais partir dans un rapport :
    seule l'extension est gardée. Les chemins du logiciel lui-même restent lisibles."""
    def logiciel(chemin):
        return any(chemin[2:].startswith(c) for c in _CHEMINS_LOGICIEL)

    def masque(chemin):
        ext = os.path.splitext(chemin.rstrip("/"))[1]
        return "~/[chemin masqué]" + (ext if 0 < len(ext) <= 6 and " " not in ext and "/" not in ext else "")

    def entre_guillemets(m):
        return m.group(0) if logiciel(m.group(2)) else m.group(1) + masque(m.group(2)) + m.group(1)

    def libre(m):
        chemin = m.group(0).replace("file://", "")
        return m.group(0) if logiciel(chemin) else masque(chemin)
    texte = _PERSO_ENTRE_GUILLEMETS.sub(entre_guillemets, texte)
    return _PERSO_LIBRE.sub(libre, texte)


_ENTETE_JOURNAL = re.compile(r"^--- (\d{4})-(\d\d)-(\d\d) [\d:]+ · version \S+ ---$", re.M)


def _entrees_recentes(texte, jours=14):
    """Garde les entrées d'un journal d'erreurs datées des derniers jours (en-têtes « --- date · version X --- ») : de vieilles
    erreurs d'une ancienne version ne doivent pas noyer le rapport. Sans en-tête reconnu, le texte est rendu tel quel."""
    morceaux = list(_ENTETE_JOURNAL.finditer(texte))
    if not morceaux:
        return texte
    limite = datetime.date.today() - datetime.timedelta(days=jours)
    gardees = []
    for i, m in enumerate(morceaux):
        fin = morceaux[i + 1].start() if i + 1 < len(morceaux) else len(texte)
        try:
            if datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3))) >= limite:
                gardees.append(texte[m.start():fin].strip())
        except ValueError:
            gardees.append(texte[m.start():fin].strip())
    return "\n\n".join(gardees)


_LIGNE_FICHIER = re.compile(r'^\s*File "([^"]+)", line (\d+), in (.+)$', re.M)


def lieu_erreur(texte):
    """« fichier.py, ligne 42, dans fonction — TypeError: message » d'après le dernier détail d'erreur du texte
    (dernière ligne « File ... line ... in ... » avant le message), ou '' s'il n'y en a pas."""
    trouves = list(_LIGNE_FICHIER.finditer(texte or ""))
    if not trouves:
        return ""
    dernier = trouves[-1]
    suite = [x.strip() for x in texte[dernier.end():].splitlines() if x.strip() and not x.strip().startswith(("~", "^"))]
    # la ligne de code citée vient d'abord, puis le message de l'erreur (« TypeError: … »)
    message = next((x for x in suite if re.match(r"^[A-Za-z_.]*(Error|Exception|Exit|Interrupt)\b", x)), "")
    lieu = "%s, ligne %s, dans %s" % (os.path.basename(dernier.group(1)), dernier.group(2), dernier.group(3).strip())
    return lieu + (" — " + message[:200] if message else "")


def dernieres_entrees(texte, nombre=3, lignes_max=45):
    """Les `nombre` dernières entrées d'un journal d'erreurs (en-têtes « --- date · version --- »), chacune entière jusqu'à
    `lignes_max` lignes : on garde le DÉBUT de chaque entrée (le détail de l'erreur), pas la fin."""
    morceaux = list(_ENTETE_JOURNAL.finditer(texte))
    if not morceaux:
        return "\n".join(texte.splitlines()[-lignes_max:])
    entrees = []
    for i, m in enumerate(morceaux):
        fin = morceaux[i + 1].start() if i + 1 < len(morceaux) else len(texte)
        lignes = texte[m.start():fin].strip().splitlines()
        if len(lignes) > lignes_max:
            lignes = lignes[:lignes_max] + ["… (suite de cette entrée omise : %d lignes)" % (len(lignes) - lignes_max)]
        entrees.append("\n".join(lignes))
    return "\n\n".join(entrees[-nombre:])


def _fin_de_fichier(chemin, lignes):
    try:
        with open(chemin, encoding="utf-8", errors="replace") as fh:
            return "".join(fh.readlines()[-lignes:]).strip()
    except OSError:
        return ""


_BARRE_PROGRES = re.compile(r"(\[\s*\d+/\d+\][^\[]*)")
_SCRIPTLET = re.compile(r"^(>>>|===)?\s*(Exécution du scriptlet|Running scriptlet|Scriptlet|Processing triggers|Traitement des actions différées|Setting up triggers)", re.I)


_LIGNE_ASSISTANT = re.compile(r"^\[assistant \d\d:\d\d:\d\d\]")          # échanges internes entre l'installeur et sa fenêtre
_BRUIT_APT = re.compile(r"^(Atteint|Réception|Hit|Get|Ign|Lecture des (listes|informations)|Reading (package lists|state)|Construction de l'arbre|Building dependency)", re.I)
_DEJA_A_JOUR = re.compile(r"(est déjà la version la plus récente|is already the newest version|déjà installé|already installed)", re.I)


def nettoyer_journal_installeur(texte):
    """Journal d'installation sans le bruit de dnf / apt : les barres de progression répétées sur une même ligne
    (« [27/27] Suppression… 100 % | [27/27] Suppression… 100 % ») sont réduites à leur dernier état,
    et les lignes de scriptlets (sans information utile) sont retirées. Les erreurs et la conclusion sont conservées."""
    sortie, vu, a_jour = [], set(), 0
    for ligne in texte.splitlines():
        if _SCRIPTLET.search(ligne.strip()) or _LIGNE_ASSISTANT.match(ligne) or _BRUIT_APT.match(ligne.strip()):
            continue
        if _DEJA_A_JOUR.search(ligne):
            a_jour += 1
            continue
        morceaux = _BARRE_PROGRES.findall(ligne)
        if len(morceaux) > 1:
            ligne = morceaux[-1].strip()
        elif morceaux and ligne.lstrip().startswith(">>>"):
            continue
        ligne = ligne.rstrip()
        if ligne in vu and ligne.startswith("["):
            continue
        vu.add(ligne)
        sortie.append(ligne)
    if a_jour:
        sortie.append("(%d paquet(s) déjà à jour)" % a_jour)
    while sortie and not sortie[-1]:
        sortie.pop()
    return "\n".join(sortie)


def _dernier_journal_installeur():
    try:
        fichiers = sorted((os.path.join(DOSSIER_LOGS_INSTALLEUR, f) for f in os.listdir(DOSSIER_LOGS_INSTALLEUR)
                           if f.startswith("session-")), key=os.path.getmtime)
        return fichiers[-1] if fichiers else ""
    except OSError:
        return ""


def version_application():
    try:
        import miseajour
        import pdf_ui
        return " · ".join(filter(None, (pdf_ui.APP_VERSION, miseajour.format_installe())))
    except Exception:                                         # noqa: BLE001
        return "?"


def _materiel():
    """Mémoire, carte graphique et lecteur de disques détectés (de quoi comprendre un souci de lenteur ou d'IA locale)."""
    lignes = []
    try:
        with open("/proc/meminfo", encoding="utf-8") as fh:
            m = re.search(r"^MemTotal:\s+(\d+)", fh.read(), re.M)
            if m:
                lignes.append("Mémoire : %.1f Go" % (int(m.group(1)) / 1048576.0))
    except OSError:
        pass
    if shutil.which("lspci"):
        try:
            r = subprocess.run(["lspci"], capture_output=True, text=True, timeout=4)
            for ligne in r.stdout.splitlines():
                if re.search(r"VGA|3D controller|Display controller", ligne):
                    lignes.append("Carte graphique : " + ligne.split(": ", 1)[-1].strip())
        except (OSError, subprocess.SubprocessError):
            pass
    try:
        with open("/proc/sys/dev/cdrom/info", encoding="utf-8") as fh:
            m = re.search(r"^drive name:\s*(\S.*)$", fh.read(), re.M)
        lignes.append("Lecteur de disques : " + (m.group(1).strip() if m else "aucun"))
    except OSError:
        lignes.append("Lecteur de disques : aucun")
    return "\n".join(lignes)


def _modules_installes():
    """Entrées de clic droit posées par l'installeur (celles dont la commande pointe vers ~/scripts/dolphin)."""
    dossier = os.path.expanduser("~/.local/share/kio/servicemenus")
    noms = []
    try:
        fichiers = sorted(os.listdir(dossier))
    except OSError:
        return ""
    for f in fichiers:
        if not f.endswith(".desktop"):
            continue
        try:
            with open(os.path.join(dossier, f), encoding="utf-8", errors="replace") as fh:
                contenu = fh.read()
        except OSError:
            continue
        if "scripts/dolphin/" not in contenu and "dolphin-scripts" not in contenu:
            continue
        noms.append("- %s : %s" % (f[:-8], " / ".join(re.findall(r"^Name(?:\[\w+\])?=(.+)$", contenu, re.M)[:1]) or "?"))
    if noms:
        noms.insert(0, "%d entrée(s) de menu :" % len(noms))
    return "\n".join(noms)


def sections_diagnostic(contexte=""):
    """Liste de (clé, titre, contenu, coché par défaut). Les sections vides ne sont pas proposées."""
    out = []
    langue = i18n.langue() if i18n else "fr"
    out.append(("version", "Version et langue",
                "%s version %s\nLangue de l'interface : %s" % (projet.NOM_PROJET, version_application(), langue), True))
    if contexte:
        out.append(("contexte", "Ce que vous faisiez dans l'outil", contexte, True))
    systeme = []
    try:
        with open("/etc/os-release", encoding="utf-8") as fh:
            m = re.search(r'^PRETTY_NAME="?([^"\n]+)', fh.read(), re.M)
            if m:
                systeme.append("Distribution : " + m.group(1))
    except OSError:
        pass
    systeme.append("Noyau : " + platform.release())
    plasma = _sortie(["plasmashell", "--version"])
    if plasma:
        systeme.append("Plasma : " + plasma.replace("plasmashell", "").strip())
    systeme.append("Session : %s (%s)" % (os.environ.get("XDG_SESSION_TYPE", "?"), os.environ.get("XDG_CURRENT_DESKTOP", "?")))
    systeme.append("Python : " + platform.python_version())
    try:
        from PyQt6.QtCore import QT_VERSION_STR, PYQT_VERSION_STR
        systeme.append("Qt : %s · PyQt6 : %s" % (QT_VERSION_STR, PYQT_VERSION_STR))
    except ImportError:
        pass
    out.append(("systeme", "Système", "\n".join(systeme), True))
    outils = []
    for nom, cmd in (("qpdf", ["qpdf", "--version"]), ("Ghostscript", ["gs", "--version"]), ("Tesseract", ["tesseract", "--version"]),
                     ("ocrmypdf", ["ocrmypdf", "--version"]), ("ffmpeg", ["ffmpeg", "-version"]),
                     ("pdftoppm", ["pdftoppm", "-v"]), ("ImageMagick", ["magick", "-version"]), ("Ollama", ["ollama", "--version"]),
                     ("SANE (scanimage)", ["scanimage", "--version"]), ("xorriso", ["xorriso", "-version"]),
                     ("GnuPG", ["gpg", "--version"]), ("KRename", ["krename", "--version"])):
        if shutil.which(cmd[0]):
            outils.append("%s : %s" % (nom, _sortie(cmd) or "présent"))
        else:
            outils.append("%s : absent" % nom)
    try:
        import fitz
        outils.append("PyMuPDF : " + getattr(fitz, "VersionBind", "présent"))
    except Exception:                                         # noqa: BLE001
        outils.append("PyMuPDF : absent")
    out.append(("outils", "Composants installés (versions)", "\n".join(outils), True))
    materiel = _materiel()
    if materiel:
        out.append(("materiel", "Matériel détecté", materiel, True))
    modules = _modules_installes()
    if modules:
        out.append(("modules", "Menus installés", modules, True))
    for cle, titre, chemin, n in (("erreurs", "Erreurs enregistrées par l'éditeur (fin du journal)", JOURNAL_ERREURS, 120),
                                  ("plantage", "Dernier arrêt brutal du programme", JOURNAL_PLANTAGE_PRECEDENT, 60),
                                  ("detail", "Journal détaillé (mode « Enregistrer plus de détails »)", JOURNAL_DETAIL, 200),
                                  ("installeur", "Dernière installation (fin du journal)", _dernier_journal_installeur(), 60)):
        texte = _fin_de_fichier(chemin, n * (6 if cle == "installeur" else 1)) if chemin else ""
        if cle == "erreurs" and texte:
            texte = dernieres_entrees(_fin_de_fichier(chemin, 4000))
            lieu = lieu_erreur(texte.split("\n\n--- ")[-1])
            if lieu:
                out.append(("lieu", "Lieu de la dernière erreur", lieu, True))
        if cle == "installeur" and texte:
            texte = "\n".join(nettoyer_journal_installeur(texte).splitlines()[-n:])
        if texte:
            out.append((cle, titre, texte, True))
    return [(c, t, anonymiser(x), d) for c, t, x, d in out]


def texte_rapport(sections, description, email=""):
    """Rapport complet en texte (toutes les sections)."""
    morceaux = ["# Rapport — %s" % projet.NOM_PROJET,
                "Date : %s" % datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "",
                "## Description du problème", description.strip() or "(aucune)", ""]
    if email.strip():
        morceaux += ["## Pour me répondre", email.strip(), ""]
    for _cle, titre, contenu, _d in sections:
        morceaux += ["## " + titre, contenu, ""]
    return "\n".join(morceaux)


def image_reduite(chemin_ou_image, destination):
    """Enregistre une image (chemin ou QImage) réduite à TAILLE_MAX_IMAGE px en PNG ; renvoie le chemin ou ''."""
    try:
        from PyQt6.QtGui import QImage
        from PyQt6.QtCore import Qt
        img = chemin_ou_image if isinstance(chemin_ou_image, QImage) else QImage(chemin_ou_image)
        if img.isNull():
            return ""
        if max(img.width(), img.height()) > TAILLE_MAX_IMAGE:
            img = img.scaled(TAILLE_MAX_IMAGE, TAILLE_MAX_IMAGE, Qt.AspectRatioMode.KeepAspectRatio,
                             Qt.TransformationMode.SmoothTransformation)
        return destination if img.save(destination, "PNG") else ""
    except Exception:                                         # noqa: BLE001
        return ""


def enregistrer_rapport(texte, images=()):
    """Zip « rapport-AAAAMMJJ-HHMMSS.zip » (rapport.txt + captures) dans ~/.cache/dolphin-scripts/rapports ; renvoie son chemin."""
    os.makedirs(DOSSIER_RAPPORTS, exist_ok=True)
    for ancien in sorted(os.listdir(DOSSIER_RAPPORTS))[:-9]:               # on garde les 10 derniers seulement
        try:
            os.remove(os.path.join(DOSSIER_RAPPORTS, ancien))
        except OSError:
            pass
    chemin = os.path.join(DOSSIER_RAPPORTS, "rapport-%s.zip" % datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
    with zipfile.ZipFile(chemin, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("rapport.txt", texte)
        for i, img in enumerate(images, 1):
            if img and os.path.isfile(img):
                z.write(img, "capture-%d.png" % i)
    return chemin


_COMPACTES = ("version", "contexte", "systeme", "materiel", "outils", "modules")      # toujours dans le corps du mail
_JOURNAUX = ("erreurs", "plantage", "installeur", "detail")                          # leur fin y est ajoutée, selon la place restante


def corps_mail(description, sections, limite=6000):
    """Corps du mail : la description, les informations compactes et la FIN des journaux, dans la limite de taille des adresses
    mailto: ; le rapport complet reste dans le zip."""
    base = description.strip()[:1500] + "\n\n--\n"
    for cle, _t_, contenu, _d in sections:
        if cle in _COMPACTES:
            base += contenu.strip() + "\n\n"
    journaux = [(c, t, x) for c, t, x, _d in sections if c in _JOURNAUX and x.strip()]
    reste = limite - len(base) - 40
    for k, (_c, titre, contenu) in enumerate(journaux):
        part = reste // (len(journaux) - k)
        entete = "## %s\n" % titre
        if part <= len(entete) + 60:
            continue
        morceau = contenu.strip()
        if len(entete) + len(morceau) > part:
            morceau = morceau[-(part - len(entete) - 2):]
            morceau = "…\n" + (morceau.split("\n", 1)[1] if "\n" in morceau else morceau)      # on repart d'un début de ligne
        bloc = entete + morceau + "\n\n"
        base += bloc
        reste -= len(bloc)
    return base[:limite]


def ouvrir_messagerie(destinataire, objet, corps, piece_jointe=""):
    """Ouvre la messagerie par défaut avec le message prêt (et la pièce jointe si la messagerie sait la prendre).
    Renvoie « joint » (demandé via xdg-email), « mailto » (message seul : le fichier est à joindre à la main) ou « erreur »."""
    if shutil.which("xdg-email"):
        cmd = ["xdg-email", "--subject", objet, "--body", corps]
        if piece_jointe:
            cmd += ["--attach", piece_jointe]
        cmd.append(destinataire)
        try:
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            return "joint" if piece_jointe else "mailto"
        except OSError:
            pass
    url = "mailto:%s?subject=%s&body=%s" % (destinataire, urllib.parse.quote(objet), urllib.parse.quote(corps))
    try:
        from PyQt6.QtCore import QUrl
        from PyQt6.QtGui import QDesktopServices
        return "mailto" if QDesktopServices.openUrl(QUrl(url)) else "erreur"
    except Exception:                                         # noqa: BLE001
        return "erreur"


def ouvrir_dossier(chemin):
    try:
        from PyQt6.QtCore import QUrl
        from PyQt6.QtGui import QDesktopServices
        QDesktopServices.openUrl(QUrl.fromLocalFile(chemin if os.path.isdir(chemin) else os.path.dirname(chemin)))
    except Exception:                                         # noqa: BLE001
        pass


# ---------------------------------------------------------------- piste des dernières actions (mode détaillé seulement)
import collections
_PISTE = collections.deque(maxlen=80)                         # en mémoire seulement : écrite dans le rapport uniquement lors d'une erreur
_EXT_FICHIER = re.compile(r"\.[A-Za-z]\w{1,4}\b")
_espions = []


def _propre(texte, n=50):
    """Texte d'un bouton ou d'une fenêtre, sans retour à la ligne ; masqué s'il ressemble à un nom de fichier."""
    t = " ".join(str(texte or "").split())[:n]
    return "[texte masqué]" if _EXT_FICHIER.search(t) else t


def noter_erreur_ignoree():
    """Mode « Enregistrer plus de détails » seulement : note dans le journal détaillé une erreur que l'éditeur a
    volontairement passée (type, message rendu anonyme, fichier et ligne), pour aider au diagnostic d'un signalement.
    À appeler dans un bloc « except ». Ne lève jamais d'exception et n'écrit rien hors du mode détaillé."""
    try:
        if not mode_detaille():
            return
        import traceback
        t, e, tb = sys.exc_info()
        if t is None:
            return
        lieu = traceback.extract_tb(tb)[-1] if tb else None
        ligne = "%s erreur passée : %s: %s" % (datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), t.__name__,
                                               anonymiser(str(e))[:200].replace("\n", " "))
        if lieu:
            ligne += " (%s:%d, %s)" % (os.path.basename(lieu.filename), lieu.lineno, lieu.name)
        os.makedirs(DOSSIER_CACHE, exist_ok=True)
        with open(JOURNAL_DETAIL, "a", encoding="utf-8") as f:
            f.write(ligne + "\n")
    except Exception:                                         # noqa: BLE001 - le journal ne doit jamais gêner l'éditeur
        pass


def noter_action(texte):
    _PISTE.append("%s %s" % (datetime.datetime.now().strftime("%H:%M:%S"), texte))


def dernieres_actions(n=25):
    return list(_PISTE)[-n:]


def pister_actions(app):
    """Mode détaillé : garde en mémoire les derniers clics sur les boutons, les fenêtres ouvertes ou fermées et les raccourcis
    clavier (jamais le texte tapé, jamais un nom de fichier). Cette piste n'est écrite nulle part tant qu'il n'y a pas d'erreur."""
    if _espions:                                              # déjà en place : jamais deux fois (chaque action serait notée en double)
        return
    from PyQt6.QtCore import QEvent, QObject, Qt
    from PyQt6.QtGui import QKeySequence
    from PyQt6.QtWidgets import QAbstractButton, QDialog, QMainWindow, QRadioButton

    class Espion(QObject):
        def eventFilter(self, obj, ev):                       # noqa: N802
            try:
                t = ev.type()
                if t == QEvent.Type.MouseButtonRelease and isinstance(obj, QAbstractButton):
                    nom = obj.text() or obj.accessibleName() or obj.objectName() or obj.__class__.__name__
                    etat = ""
                    if obj.isCheckable():                       # le clic n'a pas encore changé l'état : on note celui d'après
                        apres = True if isinstance(obj, QRadioButton) else not obj.isChecked()
                        etat = " [coché]" if apres else " [décoché]"
                    noter_action("clic : « %s »%s" % (_propre(nom), etat))
                elif t == QEvent.Type.Show and isinstance(obj, (QDialog, QMainWindow)):
                    noter_action("fenêtre ouverte : %s « %s »" % (obj.__class__.__name__, _propre(obj.windowTitle())))
                elif t == QEvent.Type.Hide and isinstance(obj, QDialog) and not obj.isVisible():
                    noter_action("fenêtre fermée : %s" % obj.__class__.__name__)
                elif (t == QEvent.Type.KeyPress and ev.modifiers() & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier)
                      and ev.key() not in (Qt.Key.Key_Control, Qt.Key.Key_Alt, Qt.Key.Key_Shift, Qt.Key.Key_Meta, Qt.Key.Key_AltGr)):
                    noter_action("raccourci : %s" % QKeySequence(ev.keyCombination()).toString())
            except Exception:                                 # noqa: BLE001
                pass
            return False
    esp = Espion(app)
    app.installEventFilter(esp)
    _espions.append(esp)


def instantane_etat():
    """Photographie de l'éditeur au moment d'une erreur : mémoire, fenêtres ouvertes, cases cochées et choix des listes."""
    lignes = []
    try:
        with open("/proc/self/status", encoding="utf-8") as fh:
            for l in fh:
                if l.startswith(("VmRSS", "VmPeak")):
                    lignes.append("mémoire %s" % " ".join(l.split()))
    except OSError:
        pass
    try:
        from PyQt6.QtWidgets import QApplication, QCheckBox, QComboBox, QRadioButton
        app = QApplication.instance()
        if app is not None:
            lignes.append("interface : %s, %d écran(s), échelle %s" % (app.platformName(), len(app.screens()),
                                                                        ", ".join("%.2f" % e.devicePixelRatio() for e in app.screens())))
            fenetres = [w for w in app.topLevelWidgets() if w.isVisible()]
            lignes.append("fenêtres ouvertes : " + (", ".join("%s « %s »" % (w.__class__.__name__, _propre(w.windowTitle())) for w in fenetres) or "aucune"))
            options = []
            for w in fenetres:
                for c in w.findChildren(QCheckBox) + w.findChildren(QRadioButton):
                    if c.text():
                        options.append("%s=%s" % (_propre(c.text(), 40), "oui" if c.isChecked() else "non"))
                for c in w.findChildren(QComboBox):
                    options.append("liste « %s » = %s" % (_propre(c.accessibleName() or c.toolTip(), 30), _propre(c.currentText(), 30)))
            if options:
                lignes.append("options : " + " ; ".join(options[:60]))
    except Exception as e:                                    # noqa: BLE001
        lignes.append("état de l'interface illisible : %s" % e.__class__.__name__)
    return lignes


def contexte_erreur():
    """Texte ajouté à une erreur du journal en mode détaillé : dernières actions, puis état de l'éditeur."""
    if not mode_detaille():
        return ""
    sortie = ["Dernières actions (la plus récente en bas) :"] + ["  " + l for l in dernieres_actions()] if _PISTE else ["Dernières actions : aucune enregistrée"]
    sortie += ["État de l'éditeur :"] + ["  " + l for l in instantane_etat()]
    return "\n".join(sortie) + "\n"


# ---------------------------------------------------------------- journal des plantages et mode détaillé
_fichiers_ouverts = []


def demarrer_surveillance():
    """À appeler au démarrage de l'éditeur : les arrêts brutaux (faute de segmentation…) sont consignés dans
    ~/.cache/dolphin-scripts/plantage.log ; au lancement suivant, le fichier non vide est mis de côté (il sera proposé dans
    le rapport). Renvoie True si la session précédente s'est arrêtée brutalement. Le mode détaillé ajoute les messages de Qt
    et les avertissements dans detail.log."""
    brutal = False
    try:
        import faulthandler
        os.makedirs(DOSSIER_CACHE, exist_ok=True)
        if os.path.isfile(JOURNAL_PLANTAGE) and os.path.getsize(JOURNAL_PLANTAGE) > 0:
            shutil.move(JOURNAL_PLANTAGE, JOURNAL_PLANTAGE_PRECEDENT)
            brutal = True
        f = open(JOURNAL_PLANTAGE, "w", encoding="utf-8")
        _fichiers_ouverts.append(f)
        faulthandler.enable(file=f)
        if mode_detaille():
            if os.path.isfile(JOURNAL_DETAIL) and os.path.getsize(JOURNAL_DETAIL) > 400_000:
                os.remove(JOURNAL_DETAIL)
            d = open(JOURNAL_DETAIL, "a", encoding="utf-8")
            _fichiers_ouverts.append(d)
            d.write("--- %s · version %s ---\n" % (datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), version_application()))
            d.flush()
            import warnings
            warnings.simplefilter("always")

            def _avertir(m, c, fn, ln, file=None, line=None):
                d.write("AVERTISSEMENT %s:%s %s\n" % (fn, ln, m))
                d.flush()
            warnings.showwarning = _avertir

            def _message_qt(mode, ctx, msg):                 # doit renvoyer None et ne jamais lever (sinon PyQt lève « invalid result type »)
                try:
                    try:
                        niveau = {0: "info", 1: "avertissement", 2: "erreur", 3: "fatal", 4: "info"}.get(int(getattr(mode, "value", mode)), "?")
                    except (TypeError, ValueError):
                        niveau = "?"
                    lieu = ""
                    try:
                        lieu = " (%s %s:%s)" % (ctx.function or "", os.path.basename(ctx.file or ""), ctx.line) if (ctx.file or ctx.function) else ""
                    except Exception:                         # noqa: BLE001
                        pass
                    d.write("Qt [%s] %s%s\n" % (niveau, msg, lieu))
                    if niveau in ("avertissement", "erreur", "fatal") and _PISTE:
                        d.write("    dernières actions : %s\n" % " | ".join(dernieres_actions(6)))
                    d.flush()
                except Exception:                             # noqa: BLE001
                    pass
            try:
                from PyQt6.QtCore import QCoreApplication, qInstallMessageHandler
                if QCoreApplication.instance() is not None:
                    pister_actions(QCoreApplication.instance())
                qInstallMessageHandler(_message_qt)
            except Exception:                                 # noqa: BLE001
                pass
    except Exception:                                         # noqa: BLE001
        pass
    return brutal


def mode_detaille():
    return os.path.isfile(MODE_DETAILLE)


def regler_mode_detaille(actif):
    try:
        if actif:
            os.makedirs(DOSSIER_CACHE, exist_ok=True)
            open(MODE_DETAILLE, "w").close()
        elif os.path.isfile(MODE_DETAILLE):
            os.remove(MODE_DETAILLE)
    except OSError:
        pass


# ---------------------------------------------------------------- fenêtre
def _imports_qt():
    from PyQt6 import QtWidgets, QtCore, QtGui
    return QtWidgets, QtCore, QtGui


def creer_fenetre(parent=None, contexte="", description_initiale=""):
    """Fenêtre « Signaler un problème » (QDialog). Importe Qt à la demande."""
    W, C, G = _imports_qt()
    Qt = C.Qt
    try:
        from outils_commun import info_bulle, couleur
    except ImportError:
        info_bulle = lambda w, t: w.setToolTip(t)                          # noqa: E731
        couleur = lambda n: "#888888"                                      # noqa: E731

    class Fenetre(W.QDialog):
        def __init__(self):
            super().__init__(parent)
            self.setWindowTitle("Signaler un problème")
            self.setMinimumSize(720, 640)
            self.images = []                                               # chemins de captures prêtes (réduites)
            self.dossier_tmp = os.path.join(DOSSIER_CACHE, "tmp-rapport")
            self.sections = sections_diagnostic(contexte)
            self.dernier_zip = ""
            lay = W.QVBoxLayout(self)
            lay.setSpacing(8)
            intro = W.QLabel("Ce rapport contient les informations techniques nécessaires pour comprendre et corriger le problème. "
                             "Rien n'est envoyé automatiquement, et le contenu de vos documents n'est jamais transmis. "
                             "Décrivez le problème, vérifiez ci-dessous ce qui sera joint, puis envoyez le message avec votre "
                             "messagerie.")
            intro.setWordWrap(True)
            lay.addWidget(intro)
            lay.addWidget(W.QLabel("<b>Décrivez le problème</b>"))
            self.texte = W.QPlainTextEdit()
            self.texte.setPlaceholderText("Ce que vous faisiez, ce que vous attendiez, ce qui s'est passé. Quelques mots suffisent.")
            self.texte.setPlainText(description_initiale)
            self.texte.setMinimumHeight(110)
            info_bulle(self.texte, "Ce que vous faisiez, ce que vous attendiez et ce qui s'est passé : c'est le plus utile pour comprendre le problème.")
            lay.addWidget(self.texte)
            rep = W.QHBoxLayout()
            rep.addWidget(W.QLabel("Votre adresse mail (facultatif, pour vous répondre) :"))
            self.email = W.QLineEdit()
            info_bulle(self.email, "Facultatif. Sans adresse, on ne pourra pas vous poser de question ni vous prévenir quand le problème est réglé.")
            rep.addWidget(self.email, 1)
            lay.addLayout(rep)
            lay.addWidget(W.QLabel("<b>Informations jointes au rapport</b> (cliquez sur une ligne pour voir son contenu exact)"))
            milieu = W.QHBoxLayout()
            self.liste = W.QListWidget()
            self.liste.setMaximumWidth(260)
            for cle, titre, _contenu, defaut in self.sections:
                it = W.QListWidgetItem(_t(titre))
                it.setData(Qt.ItemDataRole.UserRole, cle)
                self.liste.addItem(it)
            info_bulle(self.liste, "Tout ce qui sera joint au rapport. Les noms de vos dossiers et fichiers sont masqués, et le contenu de vos documents n'est jamais transmis.")
            self.apercu = W.QPlainTextEdit()
            self.apercu.setReadOnly(True)
            self.apercu.setLineWrapMode(W.QPlainTextEdit.LineWrapMode.NoWrap)
            milieu.addWidget(self.liste)
            milieu.addWidget(self.apercu, 1)
            lay.addLayout(milieu, 1)
            self.liste.currentRowChanged.connect(self.montrer_section)
            if self.sections:
                self.liste.setCurrentRow(0)
            capt = W.QHBoxLayout()
            self.cb_fenetre = W.QCheckBox("Joindre une capture de cette fenêtre")
            self.cb_fenetre.setEnabled(parent is not None)
            info_bulle(self.cb_fenetre, "Une image de la fenêtre au moment du problème. Elle peut montrer le contenu d'un document : vérifiez-la d'abord (bouton « Voir »).")
            capt.addWidget(self.cb_fenetre)
            self.b_images = W.QPushButton("Ajouter des images…")
            info_bulle(self.b_images, "Ajoute vos propres captures d'écran (réduites automatiquement). Ne joignez pas de document personnel.")
            self.b_images.clicked.connect(self.ajouter_images)
            capt.addWidget(self.b_images)
            self.l_images = W.QLabel("")
            capt.addWidget(self.l_images, 1)
            lay.addLayout(capt)
            self.cb_detail = W.QCheckBox("Enregistrer plus de détails (je reproduis le problème, puis je reviens ici)")
            self.cb_detail.setChecked(mode_detaille())
            info_bulle(self.cb_detail, "À la prochaine ouverture de l'outil, davantage d'informations techniques sont enregistrées. Reproduisez le problème, puis signalez-le de nouveau : le rapport sera plus précis.")
            self.cb_detail.toggled.connect(self.changer_detail)
            lay.addWidget(self.cb_detail)
            self.etat = W.QLabel("")
            self.etat.setWordWrap(True)
            lay.addWidget(self.etat)
            bas = W.QHBoxLayout()
            self.b_copier = W.QPushButton("Copier le rapport")
            info_bulle(self.b_copier, "Copie le texte du rapport pour le coller où vous voulez (message, forum…).")
            self.b_copier.clicked.connect(self.copier)
            self.b_fichier = W.QPushButton("Enregistrer le rapport")
            info_bulle(self.b_fichier, "Enregistre le rapport dans un fichier zip et ouvre son dossier, pour le joindre vous-même.")
            self.b_fichier.clicked.connect(self.enregistrer)
            self.b_github = W.QPushButton("Ouvrir sur GitHub")
            info_bulle(self.b_github, "Ouvre la page de signalement du projet sur GitHub (compte GitHub nécessaire). Le texte du rapport est copié : collez-le dans le message.")
            self.b_github.clicked.connect(self.github)
            self.b_github.setVisible(bool(projet.url_issues()))
            self.b_mail = W.QPushButton("Envoyer par mail ›")
            self.b_mail.setDefault(True)
            info_bulle(self.b_mail, "Ouvre votre messagerie avec le message et le rapport déjà joints : il ne reste qu'à valider l'envoi.")
            self.b_mail.clicked.connect(self.envoyer)
            self.b_mail.setVisible(bool(projet.EMAIL_SIGNALEMENT))
            b_fermer = W.QPushButton("Fermer")
            b_fermer.clicked.connect(self.reject)
            for b in (self.b_copier, self.b_fichier, self.b_github):
                bas.addWidget(b)
            bas.addStretch()
            bas.addWidget(self.b_mail)
            bas.addWidget(b_fermer)
            lay.addLayout(bas)
            self.texte.textChanged.connect(self.maj_boutons)
            self.maj_boutons()

        # -- aide
        def montrer_section(self, row):
            self.apercu.setPlainText(self.sections[row][2] if 0 <= row < len(self.sections) else "")

        def choisies(self):
            """Le rapport est toujours complet : un rapport amputé ne permet pas de corriger le problème."""
            return list(self.sections)

        def description_ok(self):
            return len(self.texte.toPlainText().strip()) >= MIN_DESCRIPTION

        def maj_boutons(self):
            ok = self.description_ok()
            for b in (self.b_mail, self.b_fichier, self.b_copier, self.b_github):
                b.setEnabled(ok)
            if ok:
                self.etat.setText("")
                self.etat.setStyleSheet("")
            else:
                self.etat.setText(_t("Décrivez le problème en quelques mots (%d caractères au minimum) pour pouvoir envoyer le rapport.") % MIN_DESCRIPTION)
                self.etat.setStyleSheet("color: %s" % couleur("attention"))

        def changer_detail(self, actif):
            regler_mode_detaille(actif)
            if actif:
                self.etat.setStyleSheet("color: %s" % couleur("info"))
                self.etat.setText("Mode détaillé activé : fermez puis rouvrez l'outil, reproduisez le problème, puis signalez-le de nouveau.")

        def ajouter_images(self):
            fichiers, _ = W.QFileDialog.getOpenFileNames(self, "Choisir des images", os.path.expanduser("~"),
                                                         "Images (*.png *.jpg *.jpeg *.webp *.bmp)")
            os.makedirs(self.dossier_tmp, exist_ok=True)
            for f in fichiers:
                dest = os.path.join(self.dossier_tmp, "image-%d.png" % (len(self.images) + 1))
                if image_reduite(f, dest):
                    self.images.append(dest)
            self.maj_images()

        def maj_images(self):
            n = len(self.images) + (1 if self.cb_fenetre.isChecked() else 0)
            self.l_images.setText("%d image(s) jointe(s)" % n if n else "")

        def preparer(self):
            """Construit le zip ; renvoie (chemin du zip, texte du rapport)."""
            images = list(self.images)
            if self.cb_fenetre.isChecked() and parent is not None:
                os.makedirs(self.dossier_tmp, exist_ok=True)
                dest = os.path.join(self.dossier_tmp, "fenetre.png")
                if image_reduite(parent.grab().toImage(), dest):
                    images.append(dest)
            sections = self.choisies()
            texte = texte_rapport(sections, self.texte.toPlainText(), self.email.text())
            self.dernier_zip = enregistrer_rapport(texte, images)
            shutil.rmtree(self.dossier_tmp, ignore_errors=True)
            return self.dernier_zip, texte, sections

        # -- actions
        def copier(self):
            _zip, texte, _s = self.preparer()
            W.QApplication.clipboard().setText(texte)
            self.etat.setStyleSheet("color: %s" % couleur("ok"))
            self.etat.setText("✓ Rapport copié : collez-le dans votre message.")

        def enregistrer(self):
            chemin, _t_, _s = self.preparer()
            ouvrir_dossier(chemin)
            self.etat.setStyleSheet("color: %s" % couleur("ok"))
            self.etat.setText("✓ Rapport enregistré : %s" % anonymiser(chemin))

        def github(self):
            _zip, texte, _s = self.preparer()
            W.QApplication.clipboard().setText(texte)
            G.QDesktopServices.openUrl(C.QUrl(projet.url_issues()))
            self.etat.setStyleSheet("color: %s" % couleur("ok"))
            self.etat.setText("✓ Page GitHub ouverte. Le rapport est copié : collez-le dans le message (Ctrl+V). "
                              "Vous pouvez aussi y glisser le fichier zip : %s" % anonymiser(self.dernier_zip))

        def envoyer(self):
            chemin, _texte, sections = self.preparer()
            objet = "[%s %s] Problème signalé" % (projet.NOM_PROJET, version_application())
            mode = ouvrir_messagerie(projet.EMAIL_SIGNALEMENT, objet, corps_mail(self.texte.toPlainText(), sections), chemin)
            if mode == "joint":
                msg = ("✓ Votre messagerie s'ouvre avec le message prêt. Vérifiez que le fichier « %s » est bien joint, "
                       "sinon ajoutez-le (dossier ouvert)." % os.path.basename(chemin))
                if sys.platform.startswith("linux"):
                    ouvrir_dossier(chemin)
            elif mode == "mailto":
                msg = "Votre messagerie s'ouvre avec le message. Joignez le fichier « %s » (dossier ouvert)." % os.path.basename(chemin)
                ouvrir_dossier(chemin)
            else:
                msg = ("Impossible d'ouvrir votre messagerie. Le rapport est enregistré (%s) : envoyez-le à %s."
                       % (anonymiser(chemin), projet.EMAIL_SIGNALEMENT))
                ouvrir_dossier(chemin)
            self.etat.setStyleSheet("color: %s" % couleur("ok" if mode != "erreur" else "erreur"))
            self.etat.setText(msg)

    return Fenetre()


def signaler(parent=None, contexte="", description_initiale=""):
    creer_fenetre(parent, contexte, description_initiale).exec()


def proposer_apres_erreur(parent, texte_erreur):
    """Après une erreur inattendue : propose (une seule fois par session, jamais si la personne a dit « Ne plus proposer »)
    d'ouvrir la fenêtre de signalement. L'erreur y est déjà décrite. Rien n'est envoyé sans l'accord de la personne."""
    if _deja_propose[0] or os.path.exists(PAS_DE_PROPOSITION):
        return
    _deja_propose[0] = True
    W, C, _G = _imports_qt()
    boite = W.QMessageBox(parent)
    boite.setIcon(W.QMessageBox.Icon.Warning)
    boite.setWindowTitle("Un problème est survenu")
    boite.setText("Une erreur inattendue s'est produite. Le programme continue de fonctionner.\n\n"
                  "Voulez-vous la signaler ? Rien n'est envoyé sans votre accord : vous verrez ce qui sera joint.")
    b_oui = boite.addButton("Signaler…", W.QMessageBox.ButtonRole.AcceptRole)
    boite.addButton("Plus tard", W.QMessageBox.ButtonRole.RejectRole)
    b_non = boite.addButton("Ne plus proposer", W.QMessageBox.ButtonRole.DestructiveRole)
    boite.exec()
    if boite.clickedButton() is b_oui:
        derniere = texte_erreur.strip().splitlines()[-1] if texte_erreur.strip() else ""
        lieu = lieu_erreur(texte_erreur)
        signaler(parent, contexte="Erreur : " + derniere[:300] + ("\nLieu : " + lieu if lieu else ""))
    elif boite.clickedButton() is b_non:
        try:
            os.makedirs(os.path.dirname(PAS_DE_PROPOSITION), exist_ok=True)
            open(PAS_DE_PROPOSITION, "w").close()
        except OSError:
            pass


def proposer_apres_plantage(parent):
    """Au lancement suivant un arrêt brutal : même principe que ci-dessus."""
    proposer_apres_erreur(parent, "Le programme s'est arrêté brutalement la dernière fois.")
