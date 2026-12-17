#!/usr/bin/env python3
"""Extraire un CD audio : lecture soignée (cdparanoia), encodage (ffmpeg) en FLAC, MP3, Opus…, titres et pochette
trouvés automatiquement (MusicBrainz et Cover Art Archive).

Usage : cd_rip.py [/dev/sr0]     (sans argument : le premier lecteur trouvé)

Rien n'est écrasé : un fichier existant reçoit un numéro (« … (2).flac »). Les fichiers temporaires sont retirés."""
import json
import os
import re
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

try:                                                       # valeurs par défaut (noms de piste, artiste inconnu…) dans la langue choisie
    from i18n import tr as _tr
except ImportError:
    def _tr(x):
        return x
ARTISTE_INCONNU = _tr("Artiste inconnu")
ARTISTES_DIVERS = _tr("Artistes divers")
CD_AUDIO = _tr("CD audio")
PISTE = _tr("Piste")

VERSION_UA = "BoiteAOutilsDolphin/0.13 (extraction de CD audio)"
URL_MB = "https://musicbrainz.org/ws/2/discid/-?toc=%s&fmt=json&inc=artist-credits+recordings+release-groups"
URL_MB_SIMPLE = "https://musicbrainz.org/ws/2/discid/-?toc=%s&fmt=json&inc=artist-credits+recordings"
derniere_erreur = ""      # dernier problème de service (vide si tout va bien ou si le CD est simplement inconnu)
URL_PAROLES = "https://lrclib.net/api/get?%s"
URL_PAROLES_RECHERCHE = "https://lrclib.net/api/search?%s"
URL_POCHETTE = "https://coverartarchive.org/release/%s/front-500"
URL_POCHETTE_GROUPE = "https://coverartarchive.org/release-group/%s/front-500"

DEFAUTS = {
    "dossier": "~/Musique",
    "format": "flac",
    "qualite": "max",
    "pochette": True,
    "ejecter": True,
    "verification": False,
    "paroles": True,
    "copie": False,
    "demander": False,
    "modele": "{artiste}/{album} ({annee})/{n:02d} - {titre}",
}

# format -> (libellé, extension, encodeur ffmpeg, muxer, sans_perte, tags, pochette_integree, qualités[(id, libellé, options)])
FORMATS = {
    "flac": ("FLAC — sans perte (recommandé)", "flac", "flac", "flac", True, True, True,
             [("max", "Maximale — sans perte, fidèle au CD", ["-compression_level", "8"])]),
    "wav": ("WAV — sans perte, sans titres", "wav", "pcm_s16le", "wav", True, False, False,
            [("max", "Maximale — sans perte, fidèle au CD", [])]),
    "alac": ("ALAC (.m4a) — sans perte, pour Apple", "m4a", "alac", "ipod", True, True, True,
             [("max", "Maximale — sans perte, fidèle au CD", [])]),
    "opus": ("Opus — très compact, excellente qualité", "opus", "libopus", "opus", False, True, False,
             [("max", "Maximale — 256 kbit/s", ["-b:a", "256k"]), ("haute", "Haute — 160 kbit/s", ["-b:a", "160k"]),
              ("compacte", "Compacte — 96 kbit/s", ["-b:a", "96k"])]),
    "mp3": ("MP3 — compatible partout", "mp3", "libmp3lame", "mp3", False, True, True,
            [("max", "Maximale — qualité variable la plus haute", ["-q:a", "0"]),
             ("haute", "Haute — qualité variable", ["-q:a", "2"]), ("compacte", "Compacte — 128 kbit/s", ["-b:a", "128k"])]),
    "ogg": ("Ogg Vorbis", "ogg", "libvorbis", "ogg", False, True, False,
            [("max", "Maximale — qualité 10", ["-q:a", "10"]), ("haute", "Haute — qualité 6", ["-q:a", "6"]),
             ("compacte", "Compacte — qualité 3", ["-q:a", "3"])]),
}


class ErreurCD(Exception):
    """Erreur expliquée en français, affichable telle quelle."""


class PisteBloquee(ErreurCD):
    """La lecture d'une piste n'avance plus (disque rayé, CD-R en fin de disque…). `fraction` : part déjà lue (0 à 1)."""
    def __init__(self, message, fraction=0.0):
        super().__init__(message)
        self.fraction = fraction


# Une piste dont la lecture n'avance plus depuis ce nombre de secondes est abandonnée (le temps total d'une piste n'est pas limité :
# seule compte l'absence de progrès). Une piste lue à plus de SEUIL_PISTE_UTILE est gardée, avec ses dernières secondes manquantes.
DELAI_BLOCAGE = 120
SEUIL_PISTE_UTILE = 0.97


# ───────────────────────── réglages ─────────────────────────
def fichier_config():
    return os.path.join(os.path.expanduser("~"), ".config", "dolphin-scripts", "cd_rip.json")


def lire_config():
    cfg = dict(DEFAUTS)
    try:
        with open(fichier_config(), encoding="utf-8") as f:
            lu = json.load(f)
        if isinstance(lu, dict):
            cfg.update({k: v for k, v in lu.items() if k in DEFAUTS and isinstance(v, type(DEFAUTS[k]))})
    except (OSError, ValueError):
        pass
    if cfg["format"] not in FORMATS:
        cfg["format"] = DEFAUTS["format"]
    return cfg


def ecrire_config(cfg):
    chemin = fichier_config()
    try:
        os.makedirs(os.path.dirname(chemin), exist_ok=True)
        with open(chemin, "w", encoding="utf-8") as f:
            json.dump({k: cfg[k] for k in DEFAUTS if k in cfg}, f, ensure_ascii=False, indent=1)
    except OSError:
        pass          # les réglages sont un confort : ne jamais empêcher l'extraction


# ───────────────────────── noms de fichiers ─────────────────────────
def nettoyer_nom(texte, maxi=120):
    """Nom sûr pour un fichier ou un dossier : pas de « / », pas de caractères interdits, pas de point initial."""
    t = re.sub(r"[\x00-\x1f]", "", str(texte)).replace("/", "-").replace("\\", "-")
    t = re.sub(r'[:*?"<>|]', "", t)
    t = re.sub(r"\s+", " ", t).strip(" .")
    return (t[:maxi].strip(" .")) or "_"


def nom_libre(chemin):
    if not os.path.lexists(chemin):
        return chemin
    base, ext = os.path.splitext(chemin)
    i = 2
    while os.path.lexists("%s (%d)%s" % (base, i, ext)):
        i += 1
    return "%s (%d)%s" % (base, i, ext)


def chemin_piste(modele, dossier, infos, n, titre, ext):
    """Chemin complet d'une piste selon le modèle ; chaque morceau est nettoyé, rien ne peut sortir du dossier."""
    sur = lambda t: str(t).replace("/", "-").replace("\\", "-")      # un « / » dans un titre ne doit jamais créer de sous-dossier
    valeurs = {"artiste": sur(infos.get("artiste") or ARTISTE_INCONNU), "album": sur(infos.get("album") or CD_AUDIO),
               "annee": sur(infos.get("annee") or ""), "n": n, "titre": sur(titre or (PISTE + " %02d") % n)}
    brut = modele.format(**valeurs)
    brut = re.sub(r"\s*\(\s*\)", "", brut)                 # année absente : « Album () » devient « Album »
    morceaux = [nettoyer_nom(m) for m in brut.split("/") if m.strip()]
    if not morceaux:
        morceaux = [(PISTE + " %02d") % n]
    return os.path.join(os.path.expanduser(dossier), *morceaux[:-1], morceaux[-1] + "." + ext)


# ───────────────────────── lecture du CD ─────────────────────────
def lecteurs():
    return [p for p in ("/dev/sr0", "/dev/sr1", "/dev/cdrom", "/dev/dvd") if os.path.exists(p)]


def analyser_toc(texte):
    """Lit la sortie de « cdparanoia -Q » : liste de pistes {n, secteurs, debut}."""
    pistes = []
    for m in re.finditer(r"^\s*(\d+)\.\s+(\d+)\s+\[[^\]]*\]\s+(\d+)\s+\[", texte, re.M):
        pistes.append({"n": int(m.group(1)), "secteurs": int(m.group(2)), "debut": int(m.group(3))})
    return pistes


def toc_musicbrainz(pistes):
    """« premier+dernier+fin+décalages » : le format attendu par MusicBrainz (décalages comptés avec 150 secteurs de tête)."""
    fin = pistes[-1]["debut"] + pistes[-1]["secteurs"] + 150
    return "+".join(str(x) for x in [pistes[0]["n"], pistes[-1]["n"], fin] + [p["debut"] + 150 for p in pistes])


def duree_texte(secteurs):
    s = int(round(secteurs / 75))
    return "%d:%02d" % (s // 60, s % 60)


def lire_toc(device, runner=subprocess.run):
    if not shutil.which("cdparanoia"):
        raise ErreurCD("Le programme « cdparanoia » n'est pas installé (c'est lui qui lit le CD). "
                       "Relancez l'installation de la Boîte à outils Dolphin pour l'ajouter.")
    res = runner(["cdparanoia", "-Q", "-d", device], capture_output=True, text=True)
    pistes = analyser_toc((res.stderr or "") + (res.stdout or ""))
    if not pistes:
        raise ErreurCD("Aucun CD audio lisible dans le lecteur (%s). Vérifiez qu'un CD audio est bien inséré, "
                       "puis patientez : la lecture démarre toute seule." % device)
    return pistes


# ───────────────────────── titres et pochette (Internet) ─────────────────────────
def _ouvrir(url, ouvrir=urllib.request.urlopen, delai=15):
    req = urllib.request.Request(url, headers={"User-Agent": VERSION_UA})
    return ouvrir(req, timeout=delai)


def _cache_mb(toc):
    import hashlib
    return os.path.join(os.path.expanduser("~"), ".cache", "dolphin-scripts", "cd_rip", hashlib.sha1(toc.encode(), usedforsecurity=False).hexdigest() + ".json")


def interroger_musicbrainz(toc, ouvrir=urllib.request.urlopen, essais=3, pause=2.0, dormir=time.sleep):
    """Réponse JSON de MusicBrainz pour ce CD, ou None (CD inconnu, ou service injoignable : voir `derniere_erreur`).
    Les pannes passagères (service surchargé, coupure brève) sont retentées ; une réponse trouvée est gardée en cache,
    ce qui évite de redemander la même chose et permet de retrouver le CD même si le service est en panne ensuite."""
    global derniere_erreur
    derniere_erreur = ""
    try:
        with open(_cache_mb(toc), encoding="utf-8") as f:
            ancien = json.load(f)
        if ancien.get("releases"):
            return ancien
    except (OSError, ValueError, AttributeError):
        pass
    urls = [URL_MB % toc, URL_MB_SIMPLE % toc]          # la 2e forme, plus simple, sert si la 1re est refusée
    for essai in range(essais):
        refuse = False
        for u in urls:
            try:
                with _ouvrir(u, ouvrir) as r:
                    rep = json.loads(r.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    return None                              # disque inconnu : ce n'est pas une panne
                derniere_erreur = "erreur %s du service" % e.code
                if e.code == 400:
                    refuse = True
                    continue                  # requête refusée : essayer la forme simple
                break                                         # 503, 429… : on attend puis on recommence
            except (urllib.error.URLError, OSError, ValueError) as e:
                derniere_erreur = "service injoignable (%s)" % (getattr(e, "reason", None) or e.__class__.__name__)
                break
            else:
                derniere_erreur = ""
                if rep.get("releases"):
                    try:
                        os.makedirs(os.path.dirname(_cache_mb(toc)), exist_ok=True)
                        with open(_cache_mb(toc), "w", encoding="utf-8") as f:
                            json.dump(rep, f)
                    except OSError:
                        pass
                return rep
        else:
            if not refuse:
                continue
        if essai < essais - 1:
            dormir(pause * (essai + 1))
    return None


def _credit(liste):
    return "".join((c.get("name") or c.get("artist", {}).get("name", "")) + (c.get("joinphrase") or "") for c in liste or []).strip()


def albums_possibles(reponse, nb_pistes):
    """Albums proposés par MusicBrainz qui ont bien ce nombre de pistes : liste de dictionnaires d'informations."""
    resultats = []
    for rel in (reponse or {}).get("releases", []) or []:
        for medium in rel.get("media", []) or []:
            pistes = medium.get("tracks", []) or []
            if len(pistes) != nb_pistes:
                continue
            artiste = _credit(rel.get("artist-credit"))
            infos = {"mbid": rel.get("id", ""), "groupe": (rel.get("release-group") or {}).get("id", ""), "album": rel.get("title", ""), "artiste": artiste,
                     "annee": (rel.get("date") or "")[:4],
                     "pistes": [{"n": i + 1, "titre": t.get("title", ""), "artiste": _credit(t.get("artist-credit")) or artiste}
                                for i, t in enumerate(pistes)]}
            infos["libelle"] = "%s — %s%s" % (artiste or "?", infos["album"], " (%s)" % infos["annee"] if infos["annee"] else "")
            resultats.append(infos)
            break
    return resultats


def _image(url, ouvrir, dormir=time.sleep):
    data = None
    for essai in range(2):
        try:
            with _ouvrir(url, ouvrir) as r:
                data = r.read(8_000_000)
            break
        except urllib.error.HTTPError as e:
            if e.code < 500 and e.code != 429:
                return None                                    # 404 : pas d'image pour cette édition
        except (urllib.error.URLError, OSError, ValueError):
            pass
        if essai == 0:
            dormir(1.5)
    if data is None:
        return None
    return data if data[:3] == b"\xff\xd8\xff" or data[:8] == b"\x89PNG\r\n\x1a\n" else None


def telecharger_pochette(mbid, ouvrir=urllib.request.urlopen, groupe=""):
    """Octets de la pochette (JPEG ou PNG) de cette édition ; à défaut, celle de l'album en général (groupe) ; sinon None."""
    for url in ((URL_POCHETTE % mbid) if mbid else "", (URL_POCHETTE_GROUPE % groupe) if groupe else ""):
        if url:
            data = _image(url, ouvrir)
            if data:
                return data
    return None


def pochette_pour(albums, album, ouvrir=urllib.request.urlopen):
    """Pochette de cet album, sinon celle d'une autre édition du même album (même titre) : beaucoup d'éditions n'en ont pas."""
    autres = [a for a in albums if a is not album and a.get("album", "").lower() == album.get("album", "").lower()]
    for a in [album] + autres[:5]:
        data = telecharger_pochette(a.get("mbid", ""), ouvrir, a.get("groupe", ""))
        if data:
            return data
    return None


def _json(url, ouvrir):
    try:
        with _ouvrir(url, ouvrir, 10) as r:
            return json.loads(r.read().decode("utf-8"))
    except (urllib.error.URLError, OSError, ValueError):
        return None


def chercher_paroles(artiste, titre, album="", duree=0, ouvrir=urllib.request.urlopen):
    """Paroles d'un morceau depuis LRCLIB (base communautaire ouverte) : {"texte", "synchro"} ou None.
    Un morceau instrumental, inconnu ou un service injoignable donne None : cela ne bloque jamais l'extraction."""
    from urllib.parse import urlencode
    if not artiste or not titre or artiste == ARTISTE_INCONNU or titre.startswith(PISTE + " "):
        return None
    q = {"artist_name": artiste, "track_name": titre}
    if album:
        q["album_name"] = album
    if duree:
        q["duration"] = int(duree)
    rep = _json(URL_PAROLES % urlencode(q), ouvrir)
    if not isinstance(rep, dict) or not (rep.get("plainLyrics") or rep.get("syncedLyrics")):
        liste = _json(URL_PAROLES_RECHERCHE % urlencode({"artist_name": artiste, "track_name": titre}), ouvrir)
        rep = next((r for r in liste or [] if isinstance(r, dict) and (r.get("plainLyrics") or r.get("syncedLyrics"))
                    and (not duree or abs(float(r.get("duration") or 0) - duree) <= 3)), None) if isinstance(liste, list) else None
    if not rep or rep.get("instrumental"):
        return None
    texte, synchro = (rep.get("plainLyrics") or "").strip(), (rep.get("syncedLyrics") or "").strip()
    if not texte and synchro:
        texte = "\n".join(re.sub(r"^\[[^\]]*\]\s*", "", l) for l in synchro.splitlines())
    return {"texte": texte, "synchro": synchro} if (texte or synchro) else None


def infos_par_defaut(nb_pistes):
    return {"mbid": "", "album": CD_AUDIO, "artiste": ARTISTE_INCONNU, "annee": "", "libelle": CD_AUDIO,
            "pistes": [{"n": i + 1, "titre": (PISTE + " %02d") % (i + 1), "artiste": ""} for i in range(nb_pistes)]}


# ───────────────────────── encodage ─────────────────────────
_encodeurs = None


def encodeurs_disponibles(runner=subprocess.run):
    global _encodeurs
    if _encodeurs is None:
        try:
            sortie = runner(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True, timeout=60).stdout
        except subprocess.TimeoutExpired:
            return set()                                  # ffmpeg ne répond pas : rien n'est retenu, on redemandera la prochaine fois
        except OSError:
            sortie = ""
        _encodeurs = set(re.findall(r"^\s*A\S*\s+(\S+)", sortie, re.M))
    return _encodeurs


def format_disponible(fmt):
    return FORMATS[fmt][2] in encodeurs_disponibles()


def commande_encodage(wav, sortie, fmt, qualite, tags, pochette=None):
    _nom, _ext, encodeur, muxer, _sp, avec_tags, avec_pochette, qualites = FORMATS[fmt]
    options = next((o for q, _l, o in qualites if q == qualite), qualites[0][2])
    cmd = ["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", wav]
    integre = bool(pochette) and avec_pochette
    if integre:
        cmd += ["-i", pochette]
    cmd += ["-map", "0:a"]
    if integre:
        cmd += ["-map", "1:v", "-c:v", "copy", "-disposition:v:0", "attached_pic"]
    cmd += ["-c:a", encodeur] + options
    if avec_tags:
        for cle, val in tags.items():
            if val:
                cmd += ["-metadata", "%s=%s" % (cle, val)]
        if muxer == "mp3":
            cmd += ["-id3v2_version", "3"]
    return cmd + ["-f", muxer, sortie]


def signaler(proc, signal_):
    """Envoie un signal au groupe de processus lancé (le programme et ses éventuels enfants), à défaut au seul programme.
    Sans erreur si tout est déjà terminé (un programme peut finir entre le contrôle et l'envoi)."""
    try:
        os.killpg(proc.pid, signal_)
        return
    except (ProcessLookupError, PermissionError):
        pass
    except OSError:
        pass
    try:
        proc.send_signal(signal_)
    except (ProcessLookupError, OSError):
        pass


def terminer_processus(proc, delai=3.0):
    """Arrête un processus et ses enfants avec ménagement (SIGTERM), puis de force (SIGKILL) s'ils ne répondent pas dans le délai,
    et ferme ses flux. Les programmes sont lancés dans leur propre groupe (start_new_session). Sans danger si le processus
    est déjà fini ou si on l'appelle deux fois."""
    if proc.poll() is None:
        signaler(proc, signal.SIGTERM)
        try:
            proc.wait(delai)
        except subprocess.TimeoutExpired:
            signaler(proc, signal.SIGKILL)
            proc.wait()
    signaler(proc, signal.SIGKILL)               # d'éventuels enfants restés après la fin du programme principal (sans effet sinon)
    for flux in (proc.stdout, proc.stderr, proc.stdin):
        try:
            if flux:
                flux.close()
        except OSError:
            pass


def lire_sans_bloquer(fd, delai=0.3):
    """Octets disponibles sur le descripteur : b"" à la fin du flux, None si rien n'est arrivé dans le délai.
    Permet de vérifier l'annulation même quand le programme lancé ne dit rien (disque rayé qui insiste, par exemple)."""
    prets, _, _ = select.select([fd], [], [], delai)
    if not prets:
        return None
    return os.read(fd, 4096)


def executer_annulable(cmd, annuler=None, delai=0.3):
    """Comme subprocess.run(capture_output=True, text=True), mais l'annulation est vérifiée régulièrement : le programme est
    alors arrêté et ErreurCD est levée. Aucune limite de durée : une opération longue peut aller à son terme."""
    proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
    try:
        while True:
            try:
                sortie, erreur = proc.communicate(timeout=delai)
                break
            except subprocess.TimeoutExpired:
                if annuler and annuler():
                    raise ErreurCD("Opération annulée.")
    except BaseException:
        terminer_processus(proc)
        raise
    return subprocess.CompletedProcess(cmd, proc.returncode, sortie, erreur)


def extraire_piste(device, n, wav, verification, progression=None, annuler=None, secteurs=0, delai_blocage=None):
    """Lit la piste n du CD vers un fichier WAV. Sans « vérification renforcée », on désactive la relecture supplémentaire."""
    cmd = ["cdparanoia", "-e", "-d", device] + ([] if verification else ["-Y"]) + [str(n), wav]
    proc = subprocess.Popen(cmd, stderr=subprocess.PIPE, stdout=subprocess.DEVNULL, start_new_session=True)
    tampon, dernier, total = b"", "", max(1, secteurs * 1176)
    delai_blocage = DELAI_BLOCAGE if delai_blocage is None else delai_blocage
    position, vu_a = 0, time.monotonic()                  # dernière position lue, et quand elle a avancé pour la dernière fois
    try:
        while True:
            if annuler and annuler():
                raise ErreurCD("Extraction annulée.")
            if delai_blocage and time.monotonic() - vu_a > delai_blocage:
                raise PisteBloquee("La lecture de la piste %d n'avance plus (disque rayé ou sale ?)." % n, min(1.0, position / total))
            bloc = lire_sans_bloquer(proc.stderr.fileno())
            if bloc is None:
                continue                                  # rien reçu : on revérifie l'annulation
            if not bloc:
                break
            for octet in bloc:
                if octet in (13, 10):
                    ligne = tampon.decode("utf-8", "replace")
                    tampon = b""
                    dernier = ligne.strip() or dernier
                    m = re.search(r"@\s*(\d+)", ligne)
                    if m:
                        pos = int(m.group(1))
                        if pos > position:
                            position, vu_a = pos, time.monotonic()
                        if progression:
                            progression(min(0.99, pos / total))
                else:
                    tampon += bytes([octet])
        code = proc.wait()
    except BaseException:
        terminer_processus(proc)                          # annulation, erreur ou arrêt : jamais de lecteur laissé en route
        raise
    finally:
        terminer_processus(proc)
    if code != 0 or not os.path.isfile(wav) or os.path.getsize(wav) < 100:
        raise ErreurCD("Erreur de lecture de la piste %d (CD rayé ou sale ?). %s" % (n, dernier[:120]))


def encoder_piste(wav, cible, fmt, qualite, tags, pochette=None, annuler=None):
    """Encode le WAV vers le fichier cible (écrit sous un nom temporaire, puis renommé)."""
    if not format_disponible(fmt):
        raise ErreurCD("Ce format n'est pas disponible : l'encodeur « %s » manque dans ffmpeg. Choisissez FLAC, "
                       "ou installez la version complète de ffmpeg (RPM Fusion sous Fedora)." % FORMATS[fmt][2])
    os.makedirs(os.path.dirname(cible), exist_ok=True)
    if fmt == "wav":
        shutil.copyfile(wav, cible + ".partiel")
    else:
        try:
            res = executer_annulable(commande_encodage(wav, cible + ".partiel", fmt, qualite, tags, pochette), annuler)
        except ErreurCD:
            if os.path.exists(cible + ".partiel"):
                os.remove(cible + ".partiel")
            raise
        if res.returncode != 0:
            if os.path.exists(cible + ".partiel"):
                os.remove(cible + ".partiel")
            raise ErreurCD("L'encodage a échoué : %s" % (res.stderr.strip()[-200:] or "erreur inconnue"))
    os.replace(cible + ".partiel", cible)


def ejecter(device):
    prog = shutil.which("eject")
    if prog:
        subprocess.run([prog, device], capture_output=True)
        return True
    return False


def extraire_cd(device, pistes, infos, choix, reglages, rapport=None, annuler=None):
    """Extrait les pistes cochées (`choix` : liste de numéros). `reglages` : format, qualite, dossier, modele, pochette,
    ejecter, verification. `rapport(fraction, message)` suit l'avancement. Renvoie {dossier, ok, erreurs}."""
    fmt, qualite = reglages["format"], reglages.get("qualite", "max")
    ext = FORMATS[fmt][1]
    dossier = os.path.expanduser(reglages["dossier"])
    os.makedirs(dossier, exist_ok=True)
    titres = {p["n"]: p for p in infos["pistes"]}
    a_faire = [p for p in pistes if p["n"] in choix]
    ok, erreurs, album_dir, nb_paroles = [], [], None, 0
    numeros, incompletes = [], []
    pochette_octets = infos.get("pochette_octets") if reglages.get("pochette", True) else None
    temp = tempfile.mkdtemp(prefix=".extraction-", dir=dossier)
    try:
        cible0 = chemin_piste(reglages["modele"], dossier, infos, 1, "x", ext)
        album_dir = os.path.dirname(cible0)
        cover = None
        if pochette_octets:
            os.makedirs(album_dir, exist_ok=True)
            cover = os.path.join(album_dir, "cover." + ("jpg" if pochette_octets[:3] == b"\xff\xd8\xff" else "png"))
            if not os.path.exists(cover):
                with open(cover, "wb") as f:
                    f.write(pochette_octets)
        for k, p in enumerate(a_faire):
            n = p["n"]
            t = titres.get(n, {"titre": "", "artiste": ""})
            base = k / max(1, len(a_faire))
            part = 1 / max(1, len(a_faire))
            if rapport:
                rapport(base, "Piste %d sur %d : %s" % (k + 1, len(a_faire), t["titre"] or (PISTE + " %02d") % n))
            wav = os.path.join(temp, "piste%02d.wav" % n)
            incomplete = False
            try:
                try:
                    extraire_piste(device, n, wav, reglages.get("verification", False),
                                   (lambda f, b=base, pt=part: rapport(b + f * pt * 0.8, None)) if rapport else None,
                                   annuler, p["secteurs"])
                except PisteBloquee as e:
                    # lecture bloquée presque à la fin : on garde ce qui a été lu (il ne manque que les dernières secondes)
                    if e.fraction >= SEUIL_PISTE_UTILE and os.path.isfile(wav) and os.path.getsize(wav) > 100:
                        incomplete = True
                    else:
                        raise
                cible = nom_libre(chemin_piste(reglages["modele"], dossier, infos, n, t["titre"], ext))
                tags = {"title": t["titre"], "artist": t.get("artiste") or infos["artiste"], "album": infos["album"],
                        "album_artist": infos["artiste"], "date": infos.get("annee", ""),
                        "track": "%d/%d" % (n, len(pistes))}
                paroles = None
                if reglages.get("paroles"):
                    try:
                        paroles = chercher_paroles(tags["artist"], t["titre"], infos["album"], p["secteurs"] / 75)
                    except Exception:                        # noqa: BLE001 — les paroles ne doivent jamais faire échouer la piste
                        paroles = None
                if paroles and paroles["texte"]:
                    tags["lyrics"] = paroles["texte"]
                encoder_piste(wav, cible, fmt, qualite, tags, cover, annuler)
                ok.append(cible)
                numeros.append(n)
                if incomplete:
                    incompletes.append(n)
                if paroles:
                    nb_paroles += 1
                    if paroles["synchro"]:
                        try:
                            with open(os.path.splitext(cible)[0] + ".lrc", "w", encoding="utf-8") as f:
                                f.write(paroles["synchro"] + "\n")
                        except OSError:
                            pass
            except ErreurCD as e:
                if annuler and annuler():
                    raise
                erreurs.append((n, str(e)))
            finally:
                if os.path.exists(wav):
                    os.remove(wav)
        if rapport:
            rapport(1.0, "Terminé")
    except ErreurCD as e:
        # arrêt ou échec : les pistes déjà terminées restent sur le disque, et on le dit à l'appelant
        e.resultat = {"dossier": album_dir, "ok": list(ok), "numeros": list(numeros), "erreurs": list(erreurs), "incompletes": list(incompletes)}
        raise
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    if (reglages.get("ejecter") or reglages.get("copie")) and ok and not erreurs:
        ejecter(device)
    return {"dossier": album_dir, "ok": ok, "numeros": numeros, "secteurs": {p["n"]: p["secteurs"] for p in pistes}, "erreurs": erreurs, "incompletes": incompletes, "paroles": nb_paroles, "cherche_paroles": bool(reglages.get("paroles"))}


# ───────────────────────── fenêtre ─────────────────────────
def bilan_texte(res, total):
    t = "%d piste(s) sur %d extraite(s)." % (len(res["ok"]), total)
    if res.get("cherche_paroles") and res["ok"]:
        t += "\nParoles trouvées pour %d piste(s)." % res["paroles"]
    if res.get("incompletes"):
        t += "\n\nPiste(s) incomplète(s) : %s. La lecture s'est bloquée tout à la fin ; il ne manque que les dernières secondes. " \
             "Un disque rayé ou sale peut se lire mieux après un nettoyage doux." % ", ".join(str(n) for n in res["incompletes"])
    if res["erreurs"]:
        t += "\n\nProblèmes :\n" + "\n".join("• piste %d : %s" % e for e in res["erreurs"])
    return t


def afficher_bilan(parent, res, total):
    from PyQt6.QtWidgets import QMessageBox
    boite = QMessageBox(parent)
    boite.setIcon(QMessageBox.Icon.Information if not (res["erreurs"] or res.get("incompletes")) else QMessageBox.Icon.Warning)
    boite.setWindowTitle("Extraction terminée")
    boite.setText(bilan_texte(res, total) + ("\n\nDossier : %s" % res["dossier"] if res["ok"] else ""))
    b_ouvrir = boite.addButton("Ouvrir le dossier", QMessageBox.ButtonRole.AcceptRole) if res["ok"] else None
    boite.addButton("Fermer", QMessageBox.ButtonRole.RejectRole)
    boite.exec()
    if b_ouvrir is not None and boite.clickedButton() is b_ouvrir and shutil.which("xdg-open"):
        subprocess.Popen(["xdg-open", res["dossier"]])


def main(argv):
    from PyQt6.QtCore import Qt, QThread, QTimer, pyqtSignal
    from PyQt6.QtGui import QPixmap
    from PyQt6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout,
                                 QLabel, QLineEdit, QMessageBox, QProgressBar, QPushButton, QTableWidget, QTableWidgetItem,
                                 QVBoxLayout)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from outils_commun import info_bulle, logo_boite, couleur

    app = QApplication.instance() or QApplication(sys.argv)
    logo_boite(app)

    class Recherche(QThread):
        fini = pyqtSignal(object, object, object)         # pistes, albums, erreur

        def __init__(self, device):
            super().__init__()
            self.device = device

        def run(self):
            try:
                pistes = lire_toc(self.device)
            except ErreurCD as e:
                self.fini.emit(None, None, str(e))
                return
            albums = albums_possibles(interroger_musicbrainz(toc_musicbrainz(pistes)), len(pistes))
            for a in albums[:1]:
                a["pochette_octets"] = pochette_pour(albums, a)
            self.fini.emit(pistes, albums, None)

    class Extraction(QThread):
        progres = pyqtSignal(float, str)
        fini = pyqtSignal(object, object)                  # résultat, erreur

        def __init__(self, *a):
            super().__init__()
            self.a = a
            self.stop = False

        def run(self):
            device, pistes, infos, choix, reg = self.a
            try:
                res = extraire_cd(device, pistes, infos, choix, reg, lambda f, m: self.progres.emit(f, m or ""), lambda: self.stop)
                self.fini.emit(res, None)
            except ErreurCD as e:
                self.fini.emit(getattr(e, "resultat", None), str(e))
            except Exception as e:                           # noqa: BLE001
                self.fini.emit(None, "Erreur inattendue : %s" % e)

    class Fenetre(QDialog):
        def __init__(self, device):
            super().__init__()
            self.device, self.pistes, self.albums, self.infos, self.thread = device, [], [], infos_par_defaut(0), None
            self.cfg = lire_config()
            self.fait = False                                   # un CD a été extrait dans cette fenêtre
            self.attente = QTimer(self)
            self.attente.setInterval(3000)
            self.attente.timeout.connect(self._sonder)
            self.setWindowTitle("Extraire un CD audio — Boîte à outils Dolphin")
            self.resize(680, 720)
            v = QVBoxLayout(self)
            haut = QHBoxLayout()
            self.img = QLabel()
            self.img.setFixedSize(120, 120)
            self.img.setStyleSheet("background:#ddd; border:1px solid #bbb;")
            self.img.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.img.setText("pochette")
            haut.addWidget(self.img)
            col = QVBoxLayout()
            self.titre = QLabel("<b style='font-size:15px'>Lecture du CD…</b>")
            self.etat = QLabel("")
            self.etat.setWordWrap(True)
            self.choix_album = QComboBox()
            self.choix_album.hide()
            info_bulle(self.choix_album, "Plusieurs albums correspondent à ce CD : choisissez le bon.")
            self.b_corriger = QPushButton("Corriger les titres…")
            self.b_image = QPushButton("Choisir une pochette…")
            self.b_relire = QPushButton("Nouveau CD")
            info_bulle(self.b_corriger, "Corrige le nom de l'album, de l'artiste ou l'année si la base de données s'est trompée. "
                                        "Les titres se modifient directement dans la liste.")
            info_bulle(self.b_relire, "Éjecte le disque terminé, remet l'écran à zéro et lit tout seul le CD suivant, sans fermer la fenêtre. Les réglages de format et de dossier sont gardés.")
            info_bulle(self.b_image, "Choisit vous-même l'image de la pochette (JPG ou PNG) si elle n'a pas été trouvée.")
            col.addWidget(self.titre)
            col.addWidget(self.etat)
            col.addWidget(self.choix_album)
            lig = QHBoxLayout()
            lig.addWidget(self.b_corriger)
            lig.addWidget(self.b_image)
            lig.addWidget(self.b_relire)
            lig.addStretch()
            col.addLayout(lig)
            haut.addLayout(col, 1)
            v.addLayout(haut)
            self.table = QTableWidget(0, 4)
            self.table.setAlternatingRowColors(True)
            self.table.setHorizontalHeaderLabels(["", "N°", "Titre", "Durée"])
            self.table.verticalHeader().hide()
            self.table.setColumnWidth(0, 30)
            self.table.setColumnWidth(1, 40)
            self.table.setColumnWidth(3, 70)
            self.table.setFixedHeight(220)
            from PyQt6.QtWidgets import QHeaderView
            self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
            info_bulle(self.table, "Cochez les pistes à extraire. Double-cliquez sur un titre pour le modifier.")
            v.addWidget(self.table)
            g = QGroupBox("Réglages")
            f = QFormLayout(g)
            self.fmt = QComboBox()
            self.qual = QComboBox()
            for fid, d in FORMATS.items():
                self.fmt.addItem(d[0], fid)
                if not format_disponible(fid):
                    i = self.fmt.count() - 1
                    self.fmt.setItemText(i, d[0] + " — encodeur absent")
                    self.fmt.model().item(i).setEnabled(False)
            info_bulle(self.fmt, "Le format des fichiers créés. FLAC garde exactement la qualité du CD ; MP3 et Opus sont plus légers.")
            info_bulle(self.qual, "Pour les formats sans perte, la qualité est toujours maximale. Pour MP3, Opus et Ogg, "
                                  "plus la qualité est haute, plus les fichiers sont gros.")
            f.addRow("Format :", self.fmt)
            f.addRow("Qualité :", self.qual)
            ld = QHBoxLayout()
            self.dest = QLineEdit(self.cfg["dossier"])
            self.b_dest = QPushButton("Changer…")
            info_bulle(self.dest, "Dossier où la musique sera rangée (un sous-dossier par artiste et par album).")
            info_bulle(self.b_dest, "Choisit le dossier où ranger la musique extraite.")
            ld.addWidget(self.dest)
            ld.addWidget(self.b_dest)
            f.addRow("Dossier de destination :", ld)
            self.demander = QCheckBox("Me demander le dossier à chaque fois")
            self.demander.setChecked(self.cfg["demander"])
            info_bulle(self.demander, "Si coché, une fenêtre de choix du dossier s'ouvre au moment d'extraire.")
            f.addRow("", self.demander)
            self.apercu = QLabel()
            self.apercu.setStyleSheet("color:" + couleur("muet"))
            self.apercu.setWordWrap(True)
            f.addRow("Aperçu :", self.apercu)
            v.addWidget(g)
            self.c_pochette = QCheckBox("Enregistrer la pochette dans les fichiers et dans le dossier (cover.jpg)")
            self.c_paroles = QCheckBox("Chercher les paroles (dans les fichiers et en .lrc)")
            self.c_copie = QCheckBox("Faire une copie (graver un CD à la fin)")
            self.graveur = None
            try:
                import cd_burn
                self.graveur = cd_burn.choisir_graveur(device) if cd_burn.cdrdao_present() else None
                self.raison_copie = "" if self.graveur else ("Le programme de gravure (cdrdao) n'est pas installé : relancez l'installeur." if not cd_burn.cdrdao_present() else "Aucun graveur de CD détecté sur cet ordinateur.")
            except Exception:                                            # noqa: BLE001
                self.raison_copie = "La gravure n'est pas disponible."
            self.c_ejecter = QCheckBox("Éjecter le CD à la fin")
            self.c_verif = QCheckBox("Vérification renforcée (plus lent, détecte les rayures)")
            for c, k, tip in ((self.c_copie, "copie", "À la fin de l'extraction, le CD est éjecté et il vous est demandé d'insérer un CD vierge pour le copier, avec la pochette en PDF à imprimer. Pour une copie fidèle, gardez un format sans perte (FLAC, WAV)."),
                              (self.c_paroles, "paroles", "Cherche les paroles sur Internet (base ouverte LRCLIB) : texte intégré aux fichiers et fichier .lrc synchronisé à côté. Tous les titres n'en ont pas."),
                              (self.c_pochette, "pochette", "Ajoute l'image de la pochette dans les fichiers (quand le format le permet) et en fichier cover.jpg."),
                              (self.c_ejecter, "ejecter", "Ouvre le tiroir du lecteur quand tout s'est bien passé."),
                              (self.c_verif, "verification", "Relit chaque morceau plus soigneusement pour repérer les erreurs de lecture ; l'extraction est plus lente.")):
                c.setChecked(self.cfg[k])
                info_bulle(c, tip)
                v.addWidget(c)
            if not self.graveur:
                self.c_copie.setChecked(False)
                self.c_copie.setEnabled(False)
                self.c_copie.setText("Faire une copie (graver un CD à la fin) : indisponible")
                info_bulle(self.c_copie, self.raison_copie)
            self.barre = QProgressBar()
            self.barre.setRange(0, 1000)
            v.addWidget(self.barre)
            self.statut = QLabel("")
            v.addWidget(self.statut)
            bas = QHBoxLayout()
            bas.addStretch()
            self.b_annuler = QPushButton("Annuler")
            self.b_go = QPushButton("Extraire le CD")
            self.b_go.setObjectName("primary")
            self.b_go.setDefault(True)
            self.b_go.setEnabled(False)
            info_bulle(self.b_annuler, "Ferme la fenêtre ; pendant une extraction, l'arrête.")
            info_bulle(self.b_go, "Copie les pistes cochées avec ces réglages.")
            bas.addWidget(self.b_annuler)
            bas.addWidget(self.b_go)
            v.addLayout(bas)
            self.fmt.setCurrentIndex(max(0, self.fmt.findData(self.cfg["format"])))
            self._qualites()
            self.fmt.currentIndexChanged.connect(self._qualites)
            self.fmt.currentIndexChanged.connect(self._apercu)
            self.dest.textChanged.connect(self._apercu)
            self.b_dest.clicked.connect(self._choisir_dossier)
            self.b_relire.clicked.connect(self.nouveau_cd)
            self.b_corriger.clicked.connect(self._corriger)
            self.b_image.clicked.connect(self._choisir_pochette)
            self.b_go.clicked.connect(self.lancer)
            self.b_annuler.clicked.connect(self._annuler)
            self.choix_album.currentIndexChanged.connect(self._album_choisi)
            self.table.itemChanged.connect(self._titre_modifie)
            self.rechercher()

        # --- recherche
        def rechercher(self, silencieux=False):
            if self.thread is not None and self.thread.isRunning():
                return
            if not silencieux:
                self.b_go.setEnabled(False)
                self.titre.setText("<b style='font-size:15px'>Lecture du CD…</b>")
                self.etat.setText("Recherche des titres et de la pochette…")
            self.thread = Recherche(self.device)
            self.thread.fini.connect(self._recherche_finie)
            self.thread.start()

        def _recherche_finie(self, pistes, albums, erreur):
            if erreur:
                self.titre.setText("<b style='font-size:15px'>Pas de CD audio</b>")
                self.etat.setText(erreur + "<br>La fenêtre lira le CD toute seule dès qu'il sera inséré.")
                self.attente.start()
                return
            self.attente.stop()
            self.fait = False
            self.pistes, self.albums = pistes, albums
            self.choix_album.blockSignals(True)
            self.choix_album.clear()
            for a in albums:
                self.choix_album.addItem(a["libelle"])
            self.choix_album.blockSignals(False)
            self.choix_album.setVisible(len(albums) > 1)
            self._appliquer(albums[0] if albums else infos_par_defaut(len(pistes)), bool(albums))

        def _sonder(self):
            """Attente d'un CD (après « Nouveau CD » ou si le lecteur est vide) : relit tout seul, sans rien écrire à l'écran."""
            if isinstance(self.thread, Extraction) and self.thread.isRunning():
                return
            self.rechercher(silencieux=True)

        def nouveau_cd(self):
            """Prépare le CD suivant : éjecte le disque terminé, remet l'écran à zéro (réglages de format et de dossier gardés)
            et attend le nouveau disque pour le lire tout seul."""
            if isinstance(self.thread, Extraction) and self.thread.isRunning():
                return
            if self.thread is not None and self.thread.isRunning():
                self.thread.wait(8000)
            if self.fait and not self.c_ejecter.isChecked():
                ejecter(self.device)
            self.fait = False
            self.pistes, self.albums, self.infos = [], [], infos_par_defaut(0)
            self.choix_album.blockSignals(True)
            self.choix_album.clear()
            self.choix_album.hide()
            self.choix_album.blockSignals(False)
            self.table.blockSignals(True)
            self.table.setRowCount(0)
            self.table.blockSignals(False)
            self.img.setPixmap(QPixmap())
            self.img.setText("pochette")
            self.barre.setValue(0)
            self.statut.setText("")
            self.b_go.setEnabled(False)
            self.titre.setText("<b style='font-size:15px'>Insérez le CD suivant…</b>")
            self.etat.setText("En attente d'un CD audio : la lecture démarre toute seule.")
            self._apercu()
            self.attente.start()
            self.rechercher(silencieux=True)

        def _album_choisi(self, i):
            if 0 <= i < len(self.albums):
                a = self.albums[i]
                if "pochette_octets" not in a:
                    a["pochette_octets"] = pochette_pour(self.albums, a)
                self._appliquer(a, True)

        def _appliquer(self, infos, trouve):
            self.infos = infos
            self.titre.setText("<b style='font-size:15px'>%s</b><br>%s · %s · %d pistes" % (
                infos["album"], infos["artiste"], infos["annee"] or "année inconnue", len(self.pistes)))
            if trouve:
                self.etat.setText("<span style='color:" + couleur("ok") + "'>✓ Informations trouvées automatiquement</span>")
            elif derniere_erreur:
                self.etat.setText("Le service de recherche des titres n'a pas répondu (%s). Cliquez sur « Nouveau CD » dans un instant pour relire le disque, "
                                  "ou saisissez les titres à la main." % derniere_erreur)
            else:
                self.etat.setText("Aucune information trouvée (CD inconnu ou pas d'Internet) : vous pouvez saisir les titres à la main.")
            octets = infos.get("pochette_octets")
            pm = QPixmap()
            ok_img = bool(octets) and pm.loadFromData(octets)
            if ok_img:
                self.img.setPixmap(pm.scaled(120, 120, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
                self.etat.setText(self.etat.text() + "<br><span style='color:" + couleur("ok") + "'>✓ Pochette trouvée</span>")
            else:
                self.img.setPixmap(QPixmap())
                self.img.setText("pas de pochette")
                self.etat.setText(self.etat.text() + "<br>Pas de pochette trouvée : « Choisir une pochette… » permet d'en indiquer une.")
            self.table.blockSignals(True)
            self.table.setRowCount(len(self.pistes))
            for i, p in enumerate(self.pistes):
                c = QTableWidgetItem()
                c.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled)
                c.setCheckState(Qt.CheckState.Checked)
                self.table.setItem(i, 0, c)
                for col, txt, edit in ((1, "%02d" % p["n"], False), (2, next((t["titre"] for t in infos["pistes"] if t["n"] == p["n"]), ""), True),
                                       (3, duree_texte(p["secteurs"]), False)):
                    it = QTableWidgetItem(txt)
                    if not edit:
                        it.setFlags(Qt.ItemFlag.ItemIsEnabled)
                    self.table.setItem(i, col, it)
            self.table.blockSignals(False)
            self._apercu()
            self.b_go.setEnabled(True)

        def _titre_modifie(self, item):
            if item.column() == 2 and item.row() < len(self.infos["pistes"]):
                self.infos["pistes"][item.row()]["titre"] = item.text()
                self._apercu()

        def _choisir_pochette(self):
            f, _ = QFileDialog.getOpenFileName(self, "Choisir une pochette", os.path.expanduser("~"), "Images (*.jpg *.jpeg *.png)")
            if not f:
                return
            try:
                with open(f, "rb") as fh:
                    data = fh.read(8_000_000)
            except OSError as e:
                QMessageBox.warning(self, "Pochette", "Lecture impossible : %s" % e)
                return
            if not (data[:3] == b"\xff\xd8\xff" or data[:8] == b"\x89PNG\r\n\x1a\n"):
                QMessageBox.warning(self, "Pochette", "Ce fichier n'est pas une image JPG ou PNG.")
                return
            self.infos["pochette_octets"] = data
            self._appliquer(self.infos, bool(self.albums))

        def _corriger(self):
            d = QDialog(self)
            d.setWindowTitle("Corriger l'album")
            f = QFormLayout(d)
            champs = {k: QLineEdit(self.infos[k]) for k in ("artiste", "album", "annee")}
            for lib, k in (("Artiste :", "artiste"), ("Album :", "album"), ("Année :", "annee")):
                f.addRow(lib, champs[k])
            ok_ = QPushButton("Valider")
            ok_.clicked.connect(d.accept)
            f.addRow(ok_)
            if d.exec():
                for k, c in champs.items():
                    self.infos[k] = c.text().strip()
                self._appliquer(self.infos, True)

        # --- réglages
        def _qualites(self):
            self.qual.clear()
            fid = self.fmt.currentData() or "flac"
            for q, lib, _o in FORMATS[fid][7]:
                self.qual.addItem(lib, q)
            self.qual.setEnabled(len(FORMATS[fid][7]) > 1)
            self.c_pochette.setEnabled(True)

        def _apercu(self, *_):
            fid = self.fmt.currentData() or "flac"
            n = self.pistes[0]["n"] if self.pistes else 1
            titre = self.infos["pistes"][0]["titre"] if self.infos["pistes"] else PISTE + " 01"
            try:
                chemin = chemin_piste(self.cfg["modele"], self.dest.text() or "~/Musique", self.infos, n, titre, FORMATS[fid][1])
                home = os.path.expanduser("~")
                self.apercu.setText("<tt>%s</tt>" % ("~" + chemin[len(home):] if chemin.startswith(home + "/") else chemin))
            except (KeyError, ValueError, IndexError):
                self.apercu.setText("")

        def _choisir_dossier(self):
            d = QFileDialog.getExistingDirectory(self, "Dossier de destination", os.path.expanduser(self.dest.text() or "~"))
            if d:
                self.dest.setText(d)

        def reglages(self):
            return {"format": self.fmt.currentData(), "qualite": self.qual.currentData() or "max", "dossier": self.dest.text().strip() or "~/Musique",
                    "modele": self.cfg["modele"], "pochette": self.c_pochette.isChecked(), "ejecter": self.c_ejecter.isChecked(), "paroles": self.c_paroles.isChecked(),
                    "copie": self.c_copie.isChecked() and self.graveur is not None, "verification": self.c_verif.isChecked(), "demander": self.demander.isChecked()}

        # --- extraction
        def lancer(self):
            reg = self.reglages()
            if reg["demander"]:
                d = QFileDialog.getExistingDirectory(self, "Où ranger cette musique ?", os.path.expanduser(reg["dossier"]))
                if not d:
                    return
                reg["dossier"] = d
                self.dest.setText(d)
            choix = [self.pistes[r]["n"] for r in range(self.table.rowCount()) if self.table.item(r, 0).checkState() == Qt.CheckState.Checked]
            if not choix:
                QMessageBox.information(self, "Extraire le CD", "Cochez au moins une piste.")
                return
            self.cfg.update(reg)
            ecrire_config(self.cfg)
            self.b_go.setEnabled(False)
            self.b_relire.setEnabled(False)
            self.b_corriger.setEnabled(False)
            self.thread = Extraction(self.device, self.pistes, self.infos, choix, reg)
            self.thread.progres.connect(self._progres)
            self.thread.fini.connect(lambda r, e, n=len(choix): self._extraction_finie(r, e, n))
            self.thread.start()

        def _progres(self, f, msg):
            self.barre.setValue(int(f * 1000))
            if msg:
                self.statut.setText(msg)

        def _extraction_finie(self, res, erreur, n):
            self.b_relire.setEnabled(True)
            self.b_corriger.setEnabled(True)
            self.b_go.setEnabled(True)
            if erreur:
                gardees = (res or {}).get("ok") or []
                if gardees:
                    self.fait = True
                    erreur += "  %d piste(s) déjà terminée(s) sont gardée(s) dans : %s" % (len(gardees), res["dossier"])
                self.statut.setText(erreur)
                return
            self.barre.setValue(1000)
            self.statut.setText("Terminé : %d piste(s) sur %d." % (len(res["ok"]), n))
            self.fait = True
            afficher_bilan(self, res, n)
            if self.cfg.get("copie") and self.graveur and res["ok"] and not res["erreurs"] and not res.get("incompletes"):
                self._copie(res)

        def _copie(self, res):
            """Après l'extraction : pochette PDF, puis demande d'insérer un CD vierge et gravure."""
            import cd_burn
            pistes = cd_burn.pistes_de_extraction(res, self.infos)
            try:
                chemin = os.path.join(res["dossier"], os.path.basename(cd_burn.nom_pochette_pdf(res["dossier"], self.infos)))
                cd_burn.creer_pochette_pdf(chemin, self.infos, pistes, self.infos.get("pochette_octets"))
                self.statut.setText("Pochette PDF créée : %s" % chemin)
            except Exception as e:                                       # noqa: BLE001 — la pochette ne doit pas empêcher la copie
                self.statut.setText("Pochette PDF non créée (%s)." % e)
            boite = QMessageBox(self)
            boite.setIcon(QMessageBox.Icon.Information)
            boite.setWindowTitle("Faire une copie")
            boite.setText("Le CD d'origine est sorti du lecteur.\n\nInsérez un CD vierge (CD-R) dans le graveur, puis cliquez sur « Graver ».")
            b_go = boite.addButton("Graver", QMessageBox.ButtonRole.AcceptRole)
            boite.addButton("Ne pas graver", QMessageBox.ButtonRole.RejectRole)
            boite.exec()
            if boite.clickedButton() is b_go:
                cd_burn.graver_avec_dialogue(self, self.graveur, pistes, self.infos, {"ejecter": True, "cdtext": True})

        def _annuler(self):
            if isinstance(self.thread, Extraction) and self.thread.isRunning():
                self.thread.stop = True
                self.statut.setText("Arrêt en cours…")
                return
            self.reject()

        def closeEvent(self, e):
            self.attente.stop()
            if isinstance(self.thread, Extraction) and self.thread.isRunning():
                self.thread.stop = True
                self.thread.wait(5000)
            elif self.thread is not None and self.thread.isRunning():
                self.thread.wait(5000)
            super().closeEvent(e)

    device = argv[1] if len(argv) > 1 else (lecteurs() or [""])[0]
    if not device:
        QMessageBox.warning(None, "Extraire un CD audio", "Aucun lecteur de CD détecté. Branchez un lecteur, insérez un CD audio, puis relancez.")
        return 1
    fen = Fenetre(device)
    fen.exec()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
