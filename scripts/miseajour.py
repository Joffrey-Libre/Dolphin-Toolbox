#!/usr/bin/env python3
"""Recherche de mise à jour : une requête par semaine au plus vers l'API publique de GitHub (versions publiées).

Rien n'est envoyé sur la personne (pas de compte, pas d'identifiant) ; la réponse est seulement lue. Désactivable.
Cette recherche INFORME : la mise à jour n'est lancée que si la personne la demande.
"""
import json
import os
import re
import subprocess
import time
import urllib.request

import projet

CONFIG = os.path.expanduser("~/.config/dolphin-scripts")
FICHIER_ETAT = os.path.join(CONFIG, "miseajour.json")       # {"derniere": horodatage, "version": "x.y.z", "url": "…"}
FICHIER_DESACTIVE = os.path.join(CONFIG, "pas-de-recherche-maj.txt")
INSTALLEUR_PERMANENT = os.path.expanduser("~/Logiciels/dolphin-scripts/install.sh")
INTERVALLE = 7 * 24 * 3600


def actif():
    return bool(projet.DEPOT_GITHUB) and not os.path.exists(FICHIER_DESACTIVE)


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
                                 headers={"Accept": "application/vnd.github+json", "User-Agent": "dolphin-toolbox"})
    try:
        with urllib.request.urlopen(req, timeout=delai) as r:
            data = json.load(r)
        return str(data.get("tag_name", "")).lstrip("vV"), str(data.get("html_url", "")), str(data.get("body", "") or "")[:1200]
    except Exception:                                         # noqa: BLE001
        return None


def verifier(version_locale, force=False):
    """Renvoie (version, url) si une version plus récente existe, sinon None.
    Hors « force » (bouton manuel) : au plus une requête tous les 7 jours ; entre-temps on réutilise la dernière réponse."""
    if not force and not actif():
        return None
    etat = _etat()
    if force or time.time() - etat.get("derniere", 0) >= INTERVALLE:
        rep = interroger()
        if rep:
            etat = dict(etat, derniere=time.time(), version=rep[0], url=rep[1], notes=rep[2] if len(rep) > 2 else "")
            _ecrire(etat)
        elif not force:
            etat["derniere"] = time.time()                    # hors ligne : on réessaiera dans une semaine, sans insister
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


def nouveautes():
    """Nouveautés de la dernière version connue, dans la langue de l'interface. La page de publication contient le texte
    français, puis une ligne « --- », puis le texte anglais ; un texte sans séparateur est rendu tel quel."""
    texte = str(_etat().get("notes", "") or "").replace("\r", "").strip()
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
