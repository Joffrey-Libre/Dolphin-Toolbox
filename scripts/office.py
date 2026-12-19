"""Où trouver LibreOffice, quelle que soit la façon dont il a été installé : paquet de la distribution (soffice,
libreoffice), paquets du site officiel (/opt/libreoffice25.8/…, commande « libreoffice25.8 »), Snap ou Flatpak."""
import glob
import os
import re
import shutil

FLATPAK_ID = "org.libreoffice.LibreOffice"


def _version(chemin):
    """Numéro de version lu dans le chemin (/opt/libreoffice25.8/… -> (25, 8)) pour prendre la plus récente."""
    m = re.search(r"libreoffice(\d+(?:\.\d+)*)", chemin)
    return tuple(int(x) for x in m.group(1).split(".")) if m else ()


def _executable(p):
    return bool(p) and os.path.isfile(p) and os.access(p, os.X_OK)


def chemin_libreoffice(path=None, racine=""):
    """Chemin du programme LibreOffice installé « normalement » (hors Flatpak), ou None.
    `path` : dossiers où chercher les commandes (par défaut ceux du système) ; `racine` : pour les tests."""
    for nom in ("libreoffice", "soffice"):
        p = shutil.which(nom, path=path)
        if p:
            return p
    dossiers = (path if path is not None else os.environ.get("PATH", "")).split(os.pathsep)
    versionnes = []
    for d in dossiers:                                   # commandes « libreoffice25.8 » des paquets du site officiel
        for p in glob.glob(os.path.join(d, "libreoffice[0-9]*")):
            if re.fullmatch(r"libreoffice\d+(\.\d+)*", os.path.basename(p)) and _executable(p):
                versionnes.append(p)
    for p in glob.glob(racine + "/opt/libreoffice*/program/soffice"):
        if _executable(p):
            versionnes.append(p)
    if versionnes:
        return sorted(versionnes, key=_version)[-1]
    for p in (racine + "/usr/lib/libreoffice/program/soffice", racine + "/usr/lib64/libreoffice/program/soffice",
              racine + "/snap/bin/libreoffice"):
        if _executable(p):
            return p
    return None


def flatpak_libreoffice(racine=""):
    """LibreOffice installé en Flatpak (logithèque, pour tout le système ou pour l'utilisateur) ?"""
    dossiers = (racine + "/var/lib/flatpak/app/" + FLATPAK_ID,
                racine + os.path.expanduser("~/.local/share/flatpak/app/" + FLATPAK_ID))
    return any(os.path.isdir(d) for d in dossiers)


def libreoffice_present(path=None, racine=""):
    return chemin_libreoffice(path=path, racine=racine) is not None or flatpak_libreoffice(racine=racine)


def _acces_flatpak(args):
    """Dossiers à ouvrir au bac à sable du Flatpak : ceux du document, de la sortie et du profil, et rien d'autre."""
    acces = []

    def ajouter(d):
        d = os.path.realpath(d)
        if d not in acces:
            acces.append(d)
    for a in args:
        if a.startswith("-env:UserInstallation=file://"):
            d = a[len("-env:UserInstallation=file://"):]
            os.makedirs(d, exist_ok=True)
            ajouter(d)
        elif a.startswith("-"):
            continue
        elif os.path.isdir(a):
            ajouter(a)
        elif os.path.exists(a):
            ajouter(os.path.dirname(os.path.abspath(a)))
    return ["--filesystem=" + d for d in acces]


def commande_libreoffice(args, path=None, racine=""):
    """Commande complète (liste) pour lancer LibreOffice avec `args` : programme installé normalement d'abord, sinon
    Flatpak (« flatpak run --command=libreoffice », avec accès limité aux dossiers de la conversion) ; None s'il manque."""
    p = chemin_libreoffice(path=path, racine=racine)
    if p:
        return [p] + list(args)
    if flatpak_libreoffice(racine=racine):
        return ["flatpak", "run", "--command=libreoffice"] + _acces_flatpak(args) + [FLATPAK_ID] + list(args)
    return None
