#!/usr/bin/env python3
"""Recherche de mise à jour : une requête par jour au plus vers l'API publique de GitHub.

Rien n'est envoyé sur la personne (pas de compte, pas d'identifiant) ; la réponse est seulement lue. Désactivable.
Cette recherche INFORME : rien n'est téléchargé ni installé sans un clic de la personne.

Éditeur seul (AppImage) : le bouton « Télécharger » récupère le nouveau fichier AppImage depuis la page de publication du
projet (adresses HTTPS de GitHub uniquement), vérifie son empreinte SHA-256 (fichier .sha256 publié avec lui, obligatoire),
puis le range dans le dossier Téléchargements. Il ne remplace jamais l'ancien fichier lui-même.
"""
import hashlib
import json
import os
import re
import subprocess
import time
import urllib.parse
import urllib.request

import projet

CONFIG = os.path.expanduser("~/.config/dolphin-scripts")
FICHIER_ETAT = os.path.join(CONFIG, "miseajour.json")       # {"derniere": horodatage, "version": "x.y.z", "url": "…"}
FICHIER_DESACTIVE = os.path.join(CONFIG, "pas-de-recherche-maj.txt")
INSTALLEUR_PERMANENT = os.path.expanduser("~/Logiciels/dolphin-scripts/install.sh")
INTERVALLE = 7 * 24 * 3600


# Boîte à outils : la mise à jour relance l'installeur (MISE_A_JOUR_INTEGREE).
# Éditeur seul (AppImage) : pas d'installeur ; annonce + téléchargement vérifié du nouveau fichier (MISE_A_JOUR_APPIMAGE).
MISE_A_JOUR_APPIMAGE = bool(getattr(projet, "APPIMAGE", False))
MISE_A_JOUR_INTEGREE = not MISE_A_JOUR_APPIMAGE
# Éditeur seul installé par un paquet .deb ou .rpm (lanceur /usr/bin/editeur-pdf-avance) : ses fichiers appartiennent au
# système, la mise à jour se fait par un nouveau paquet (page de la version), jamais en remplaçant des fichiers.
PAQUET = os.environ.get("EDITEUR_PAQUET", "") if MISE_A_JOUR_APPIMAGE and os.environ.get("EDITEUR_PAQUET") in ("deb", "rpm") else ""


def format_installe():
    """Éditeur seul : « paquet .deb », « paquet .rpm » ou « AppImage » (affiché dans « À propos » et dans les signalements)."""
    if PAQUET:
        return "paquet .%s" % PAQUET
    return "AppImage" if MISE_A_JOUR_APPIMAGE and os.environ.get("APPIMAGE") else ""


# Une vérification par jour au plus ; le bandeau fermé (« Plus tard ») revient après 7 jours.
INTERVALLE_VERIF = 24 * 3600

# Adresses acceptées pour le téléchargement : la page de publication du projet, puis les serveurs de fichiers de GitHub.
HOTES_TELECHARGEMENT = ("github.com", "objects.githubusercontent.com", "release-assets.githubusercontent.com")
TAILLE_MAX = 700 * 1024 * 1024                              # une AppImage plus grosse que cela n'est pas la nôtre
MOTIF_NOM = re.compile(r"^Editeur-PDF-avance-(\d+\.\d+\.\d+)-x86_64\.AppImage$")


def disponible():
    """Vrai si une des deux formes de mise à jour est prévue dans cette version du logiciel."""
    return MISE_A_JOUR_INTEGREE or MISE_A_JOUR_APPIMAGE


def actif():
    return disponible() and bool(projet.DEPOT_GITHUB) and not os.path.exists(FICHIER_DESACTIVE)


def regler_actif(oui):
    try:
        if oui and os.path.exists(FICHIER_DESACTIVE):
            os.remove(FICHIER_DESACTIVE)
        elif not oui:
            os.makedirs(CONFIG, exist_ok=True)
            open(FICHIER_DESACTIVE, "w").close()
    except OSError:
        pass


def numeros(version):
    return tuple(int(x) for x in re.findall(r"\d+", version or "")[:4])


def plus_recente(distante, locale):
    return bool(numeros(distante)) and numeros(distante) > numeros(locale)


def _etat():
    try:
        with open(FICHIER_ETAT, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def _ecrire(etat):
    try:
        os.makedirs(CONFIG, exist_ok=True)
        with open(FICHIER_ETAT, "w", encoding="utf-8") as fh:
            json.dump(etat, fh)
    except OSError:
        pass


def interroger(delai=8):
    """Dernière version publiée : (version, adresse de la page, nouveautés) ou None si hors ligne / pas de version."""
    depot = projet.DEPOT_GITHUB
    if not depot:
        return None
    req = urllib.request.Request("https://api.github.com/repos/%s/releases/latest" % depot,
                                 headers={"Accept": "application/vnd.github+json",
                                          "User-Agent": "editeur-pdf-avance" if MISE_A_JOUR_APPIMAGE else "dolphin-toolbox"})
    try:
        with urllib.request.urlopen(req, timeout=delai) as r:
            data = json.load(r)
        fichiers = {}
        for a in data.get("assets") or []:
            nom, url = str(a.get("name", "")), str(a.get("browser_download_url", ""))
            if nom and url:
                fichiers[nom] = url
        return (str(data.get("tag_name", "")).lstrip("vV"), str(data.get("html_url", "")),
                str(data.get("body", "") or "")[:1200], fichiers)
    except Exception:                                         # noqa: BLE001
        return None


def verifier(version_locale, force=False):
    """Renvoie (version, url) si une version plus récente existe, sinon None.
    Hors « force » (bouton manuel) : au plus une requête par intervalle (un jour pour l'AppImage) ; entre-temps on réutilise
    la dernière réponse."""
    if not disponible() or not projet.DEPOT_GITHUB or (not force and not actif()):
        return None
    etat = _etat()
    if force or time.time() - etat.get("derniere", 0) >= INTERVALLE_VERIF:
        rep = interroger()
        if rep:
            etat = dict(etat, derniere=time.time(), version=rep[0], url=rep[1], notes=rep[2] if len(rep) > 2 else "",
                        fichiers=rep[3] if len(rep) > 3 else {})
            _ecrire(etat)
        elif not force:
            etat["derniere"] = time.time()                    # hors ligne : on réessaiera plus tard, sans insister
            _ecrire(etat)
    if plus_recente(etat.get("version", ""), version_locale):
        return etat["version"], etat.get("url", "")
    return None


def bandeau_a_afficher(version):
    """Le bandeau d'annonce est montré une fois par version ; s'il a été fermé (« Plus tard »), il revient après 7 jours
    tant que la mise à jour n'est pas faite, ou tout de suite si une version encore plus récente est publiée."""
    etat = _etat()
    if etat.get("bandeau_version") != version:
        return True
    return time.time() - etat.get("bandeau_ferme", 0) >= INTERVALLE


def reporter_bandeau(version):
    """Note que le bandeau a été fermé (« Plus tard ») pour cette version."""
    etat = _etat()
    etat["bandeau_version"] = version
    etat["bandeau_ferme"] = time.time()
    _ecrire(etat)


def page_version():
    """Adresse de la page de la dernière version (pour télécharger le paquet)."""
    url = str(_etat().get("url", "") or "")
    if url.startswith("https://github.com/"):
        return url
    return "https://github.com/%s/releases/latest" % projet.DEPOT_GITHUB


def nouveautes():
    """Nouveautés de la dernière version connue, dans la langue de l'interface. La page de publication contient le texte
    français, puis une ligne « --- », puis le texte anglais ; un texte sans séparateur est rendu tel quel."""
    texte = str(_etat().get("notes", "") or "").replace("\r", "").replace("**", "").strip()   # gras GitHub : texte simple ici
    parties = [p.strip() for p in re.split(r"\n-{3,}\n", texte) if p.strip()]
    if len(parties) < 2:
        return texte
    try:
        import i18n
        return parties[1] if i18n.langue() == "en" else parties[0]
    except Exception:                                         # noqa: BLE001
        return parties[0]


def lancer_mise_a_jour(version=""):
    """Lance l'installeur permanent en mode « Mise à jour » (réglages conservés) pour la version annoncée.
    Renvoie False s'il est introuvable."""
    if not os.path.isfile(INSTALLEUR_PERMANENT):
        return False
    try:
        cmd = ["bash", INSTALLEUR_PERMANENT, "--mise-a-jour"] + (["v" + version.lstrip("vV")] if version else [])
        subprocess.Popen(cmd, start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except OSError:
        return False


# ---------------------------------------------------------------- téléchargement vérifié (éditeur seul, AppImage)

class ErreurTelechargement(Exception):
    """Message lisible, déjà prêt à être montré à la personne."""


def _adresse_permise(url):
    p = urllib.parse.urlparse(url)
    return p.scheme == "https" and (p.hostname or "") in HOTES_TELECHARGEMENT


def dossier_telechargements():
    """Dossier Téléchargements de la personne (réglage du bureau), sinon ~/Téléchargements, ~/Downloads, sinon le dossier personnel."""
    try:
        r = subprocess.run(["xdg-user-dir", "DOWNLOAD"], capture_output=True, text=True, timeout=3)
        d = r.stdout.strip()
        if r.returncode == 0 and d and os.path.isdir(d) and d != os.path.expanduser("~"):
            return d
    except (OSError, subprocess.SubprocessError):
        pass
    for nom in ("Téléchargements", "Downloads"):
        d = os.path.join(os.path.expanduser("~"), nom)
        if os.path.isdir(d):
            return d
    return os.path.expanduser("~")


def dossier_propose():
    """Dossier proposé pour enregistrer la mise à jour : le dernier choisi, sinon celui du fichier AppImage actuel (le nouveau se
    range à côté de l'ancien), sinon Téléchargements."""
    candidats = [_etat().get("dossier_maj", ""), os.path.dirname(os.environ.get("APPIMAGE", ""))]
    for d in candidats:
        if d and os.path.isdir(d) and os.access(d, os.W_OK):
            return d
    return dossier_telechargements()


def memoriser_dossier(dossier):
    etat = _etat()
    etat["dossier_maj"] = dossier
    _ecrire(etat)


class _RedirectionSure(urllib.request.HTTPRedirectHandler):
    """Refuse toute redirection hors des serveurs de GitHub (ou vers du non-HTTPS)."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not _adresse_permise(newurl):
            raise ErreurTelechargement("Adresse de téléchargement refusée (ce n'est pas un serveur de GitHub).")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _ouvrir(url, delai=30):
    if not _adresse_permise(url):
        raise ErreurTelechargement("Adresse de téléchargement refusée (ce n'est pas un serveur de GitHub).")
    opener = urllib.request.build_opener(_RedirectionSure)
    return opener.open(urllib.request.Request(url, headers={"User-Agent": "editeur-pdf-avance"}), timeout=delai)


def empreinte_attendue(texte):
    """Extrait l'empreinte SHA-256 (64 caractères hexadécimaux) d'un fichier .sha256 (« empreinte  nom »)."""
    m = re.match(r"^\s*([0-9a-fA-F]{64})(?:\s|$)", texte or "")
    return m.group(1).lower() if m else ""


def telecharger(version, progression=None, annuler=None, dossier=None):
    """Télécharge la version annoncée dans le dossier choisi (Téléchargements par défaut) et vérifie son empreinte. Renvoie le chemin du fichier.

    progression(octets_recus, octets_total) est appelée régulièrement ; annuler() renvoyant vrai interrompt le téléchargement.
    Le fichier n'apparaît sous son vrai nom qu'une fois entièrement vérifié (empreinte, nom, en-tête AppImage).
    Lève ErreurTelechargement avec un message lisible ; rien ne reste sur le disque en cas d'échec."""
    version = str(version).lstrip("vV")
    fichiers = _etat().get("fichiers") or {}
    nom = "Editeur-PDF-avance-%s-x86_64.AppImage" % version
    url, url_sha = fichiers.get(nom), fichiers.get(nom + ".sha256")
    base = "https://github.com/%s/releases/download/" % projet.DEPOT_GITHUB
    if not MOTIF_NOM.match(nom) or not url or not url_sha:
        raise ErreurTelechargement("Cette version ne propose pas de fichier avec son empreinte de vérification : "
                                   "téléchargement refusé. Vous pouvez la récupérer à la main sur la page du projet.")
    if not (url.startswith(base) and url_sha.startswith(base)):
        raise ErreurTelechargement("Adresse de téléchargement inattendue : téléchargement refusé.")
    try:
        with _ouvrir(url_sha) as r:
            attendue = empreinte_attendue(r.read(4096).decode("utf-8", "replace"))
        if not attendue:
            raise ErreurTelechargement("Le fichier d'empreinte de cette version est illisible : téléchargement refusé.")
        dossier = dossier or dossier_telechargements()
        if not os.path.isdir(dossier) or not os.access(dossier, os.W_OK):
            raise ErreurTelechargement("Ce dossier n'existe pas ou n'est pas modifiable : choisissez-en un autre.")
        final = os.path.join(dossier, nom)
        partiel = final + ".part"
        try:
            os.remove(partiel)
        except OSError:
            pass
        h = hashlib.sha256()
        recu = 0
        try:
            with _ouvrir(url) as r, open(partiel, "wb") as out:
                total = int(r.headers.get("Content-Length") or 0)
                if total > TAILLE_MAX:
                    raise ErreurTelechargement("Le fichier annoncé est anormalement gros : téléchargement refusé.")
                debut = b""
                while True:
                    morceau = r.read(256 * 1024)
                    if not morceau:
                        break
                    if annuler and annuler():
                        raise ErreurTelechargement("Téléchargement annulé.")
                    recu += len(morceau)
                    if recu > TAILLE_MAX:
                        raise ErreurTelechargement("Le fichier reçu est anormalement gros : téléchargement interrompu.")
                    if len(debut) < 16:
                        debut += morceau[:16 - len(debut)]
                    h.update(morceau)
                    out.write(morceau)
                    if progression:
                        progression(recu, total)
            if h.hexdigest() != attendue:
                raise ErreurTelechargement("L'empreinte du fichier reçu ne correspond pas à celle publiée : "
                                           "le fichier a été supprimé, ne l'utilisez pas. Réessayez plus tard.")
            if debut[:4] != b"\x7fELF" or debut[8:11] != b"AI\x02":
                raise ErreurTelechargement("Le fichier reçu n'est pas une AppImage valide : il a été supprimé.")
            os.chmod(partiel, 0o755)
            os.replace(partiel, final)
        finally:
            if os.path.exists(partiel):
                try:
                    os.remove(partiel)
                except OSError:
                    pass
        return final
    except ErreurTelechargement:
        raise
    except OSError as e:
        raise ErreurTelechargement("Téléchargement impossible (%s). Êtes-vous connecté à Internet ?" % (e.strerror or e))
