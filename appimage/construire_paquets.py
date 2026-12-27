#!/usr/bin/env python3
"""Paquets .deb et .rpm de l'Éditeur de PDF avancé, tirés de l'AppImage déjà testée (même contenu, rien de recompilé).

Usage : python3 construire_paquets.py Editeur-PDF-avance-X.Y.Z-x86_64.AppImage [dossier_sortie] [chemin_de_nfpm]

- le contenu de l'AppImage est installé dans /opt/editeur-pdf-avance ;
- un lanceur /usr/bin/editeur-pdf-avance (EDITEUR_PAQUET=deb|rpm : l'éditeur sait qu'il vient d'un paquet) ;
- le raccourci du menu et l'icône aux emplacements standard ;
- SANE (scanner) et CUPS (impression) sont « recommandés » ; LibreOffice est proposé par l'éditeur lui-même s'il manque.
Les paquets sont fabriqués par nFPM (un seul programme, https://nfpm.goreleaser.com) ; leurs empreintes .sha256 sont écrites à côté.
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from xml.sax.saxutils import escape

NOM = "editeur-pdf-avance"
RACINE = "/opt/" + NOM
# « pkexec » ouvre la fenêtre d'autorisation du système ; sous Debian et dérivées il est à part (policykit-1 sur les
# systèmes plus anciens). Recommandé, apt l'installe avec l'éditeur : plus besoin du cadre jaune qui l'explique.
# LibreOffice n'y est pas : celui du site officiel (/opt), le Flatpak ou le Snap portent d'autres noms, et la logithèque
# en proposerait un second. L'éditeur le cherche lui-même, quelle que soit son origine, et le propose s'il manque.
RECOMMANDES = {"deb": ["sane-utils", "cups-client", "pkexec | policykit-1"],
               "rpm": ["sane-backends", "cups-client"]}
# Bibliothèque de base du système : trop ancienne, l'éditeur ne démarrerait pas. Le système refuse alors l'installation et le dit.
DEPENDANCES = {"deb": "libc6 (>= 2.38)", "rpm": "glibc >= 2.38"}


def version_de(appimage):
    m = re.search(r"Editeur-PDF-avance-(\d+(?:\.\d+)+)-x86_64\.AppImage$", os.path.basename(appimage))
    if not m:
        raise SystemExit("Nom d'AppImage inattendu : %s" % appimage)
    return m.group(1)


def extraire(appimage, dossier):
    """Contenu de l'AppImage (sans la monter) dans dossier/squashfs-root."""
    subprocess.run([os.path.abspath(appimage), "--appimage-extract"], cwd=dossier, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    racine = os.path.join(dossier, "squashfs-root")
    if not os.path.isfile(os.path.join(racine, "AppRun")):
        raise SystemExit("AppImage illisible : AppRun introuvable.")
    for d, noms, _f in os.walk(racine):                  # rien d'inutile dans un paquet du système
        for n in list(noms):
            if n == "__pycache__":
                shutil.rmtree(os.path.join(d, n))
                noms.remove(n)
    droits_lecture(racine)
    return racine


def droits_lecture(racine):
    """Le contenu extrait de l'AppImage n'est lisible que par celui qui l'a extrait (dossiers en 700) : une fois installé
    dans /opt par root, les autres comptes ne pourraient pas lancer l'éditeur. Tout devient lisible par tous (dossiers 755,
    fichiers 644, ou 755 s'ils sont exécutables) ; personne d'autre que root ne peut écrire."""
    for d, noms, fichiers in os.walk(racine):
        os.chmod(d, 0o755)
        for f in fichiers:
            p = os.path.join(d, f)
            if os.path.islink(p):
                continue
            os.chmod(p, 0o755 if os.stat(p).st_mode & 0o111 else 0o644)


def lanceur(paquet):
    return ("#!/bin/sh\n# Lanceur de l'Éditeur de PDF avancé installé par paquet (.%s)\n"
            "EDITEUR_PAQUET=%s exec %s/AppRun \"$@\"\n" % (paquet, paquet, RACINE))


IDENT = "io.github.joffrey_libre.editeur_pdf_avance"
CAPTURES = "https://raw.githubusercontent.com/Joffrey-Libre/Editeur-PDF-avance/main/screenshots/"


def _num(v):
    return tuple(int(x) for x in v.split("."))


def notes_de_version(version, dossier=None, depuis=None):
    """Lignes (français, anglais) des notes : la section de `version` dans CHANGELOG.md et CHANGELOG-paquets.md, ou, avec
    `depuis` (dernière version publiée), toutes les sections plus récentes que celle-ci, sans ligne répétée. Chaque
    section donne ses lignes en français puis les mêmes en anglais."""
    dossier = dossier or os.path.dirname(os.path.abspath(__file__))
    bas = _num(depuis) if depuis else None
    fr, en = [], []
    for nom in ("CHANGELOG.md", "CHANGELOG-paquets.md"):
        try:
            texte = open(os.path.join(dossier, nom), encoding="utf-8").read()
        except OSError:
            continue
        for m in re.finditer(r"^## (\d+(?:\.\d+)+)\s*$(.*?)(?=^## |\Z)", texte, re.M | re.S):
            v = _num(m.group(1))
            if v > _num(version) or (v <= bas if bas else v != _num(version)):
                continue
            lignes = [l[2:].strip() for l in m.group(2).splitlines() if l.startswith("- ")]
            moitie = len(lignes) // 2
            fr += [l for l in lignes[:moitie] if l not in fr]
            en += [l for l in lignes[moitie:] if l not in en]
    return fr, en


def fiche_appstream(version, dossier_notes=None):
    """Fiche AppStream (/usr/share/metainfo) : nom, description et captures affichés par les logithèques (Discover,
    GNOME Logiciels…). Les captures sont celles du dépôt GitHub ; la logithèque les télécharge pour afficher la fiche."""
    captures = [("vue-principale.png", "La grille des pages, prête à créer le PDF", "The page grid, ready to create the PDF"),
                ("annoter.png", "La visionneuse et ses outils d'annotation", "The viewer and its annotation tools"),
                ("formulaire-cerfa.png", "Un formulaire Cerfa rempli (valeurs fictives)", "A Cerfa form filled in (fictitious values)")]
    xml = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<component type="desktop-application">',
           '  <id>%s</id>' % IDENT,
           '  <metadata_license>CC0-1.0</metadata_license>',
           '  <project_license>GPL-3.0-or-later</project_license>',
           '  <name>Advanced PDF editor</name>',
           '  <name xml:lang="fr">Éditeur de PDF avancé</name>',
           '  <summary>Pages, scanning, touch-ups, forms, signature, OCR</summary>',
           '  <summary xml:lang="fr">Pages, scan, retouches, formulaires, signature, OCR</summary>',
           '  <developer id="io.github.joffrey_libre"><name>Joffrey</name></developer>',
           '  <description>',
           '    <p>A complete PDF editor: sort and combine pages, scan, touch up, annotate, fill in forms, sign, '
           'recognise text (OCR), print and convert to ODT.</p>',
           '    <p xml:lang="fr">Un éditeur de PDF complet : trier et assembler les pages, numériser, retoucher, annoter, '
           'remplir des formulaires, signer, reconnaître le texte (OCR), imprimer et convertir en ODT.</p>',
           '  </description>',
           '  <pkgname>%s</pkgname>' % NOM,                       # relie la fiche au paquet installé (Discover)
           '  <icon type="stock">%s</icon>' % NOM,
           '  <launchable type="desktop-id">%s.desktop</launchable>' % NOM,
           '  <url type="homepage">https://github.com/Joffrey-Libre/Editeur-PDF-avance</url>',
           '  <url type="bugtracker">https://github.com/Joffrey-Libre/Editeur-PDF-avance/issues</url>',
           '  <categories><category>Office</category><category>Graphics</category></categories>',
           '  <content_rating type="oars-1.1"/>',
           '  <screenshots>']
    for i, (fichier, fr, en) in enumerate(captures):
        xml += ['    <screenshot%s>' % (' type="default"' if i == 0 else ''),
                '      <caption>%s</caption>' % en,
                '      <caption xml:lang="fr">%s</caption>' % fr,
                '      <image>%s%s</image>' % (CAPTURES, fichier),
                '    </screenshot>']
    xml += ['  </screenshots>',
            '  <releases>',
            '    <release version="%s" date="%s">' % (version, time.strftime("%Y-%m-%d"))]
    fr, en = notes_de_version(version, dossier_notes, os.environ.get("NOTES_DEPUIS") or None)
    if en:                                               # notes affichées par la logithèque sous le numéro de version
        xml += ['      <description>', '        <ul>']
        xml += ['          <li>%s</li>' % escape(l) for l in en]
        xml += ['          <li xml:lang="fr">%s</li>' % escape(l) for l in fr]
        xml += ['        </ul>', '      </description>']
    xml += ['    </release>',
            '  </releases>',
            '</component>']
    return "\n".join(xml) + "\n"


# Après installation ou suppression : l'index des logithèques (AppStream) n'est pas remis à jour tout seul pour un paquet
# installé à la main ; sans cela, Discover ne montre pas l'éditeur. Une seule commande fixe, sans effet si l'outil manque.
SCRIPT_INDEX = ("#!/bin/sh\n"
                "if command -v appstreamcli >/dev/null 2>&1; then appstreamcli refresh-cache --force >/dev/null 2>&1 || true; fi\n"
                "exit 0\n")


def configuration(version, racine, travail, paquet):
    """Fichier de configuration de nFPM (YAML écrit à la main : pas de dépendance à PyYAML)."""
    f_lanceur = os.path.join(travail, "lanceur-" + paquet)
    with open(f_lanceur, "w", encoding="utf-8") as fh:
        fh.write(lanceur(paquet))
    os.chmod(f_lanceur, 0o755)
    f_fiche = os.path.join(travail, IDENT + ".metainfo.xml")
    with open(f_fiche, "w", encoding="utf-8") as fh:
        fh.write(fiche_appstream(version))
    f_index = os.path.join(travail, "index-logitheques.sh")
    with open(f_index, "w", encoding="utf-8") as fh:
        fh.write(SCRIPT_INDEX)
    # Icône du menu donnée par son chemin complet : Cinnamon ne relit sa liste d'icônes qu'à l'ouverture de session et montrait un
    # engrenage juste après l'installation.
    icone = "/usr/share/icons/hicolor/scalable/apps/%s.svg" % NOM
    f_menu = os.path.join(travail, NOM + ".desktop")
    with open(os.path.join(racine, NOM + ".desktop"), encoding="utf-8") as fh:
        menu = fh.read().replace("Icon=%s\n" % NOM, "Icon=%s\n" % icone)
    with open(f_menu, "w", encoding="utf-8") as fh:
        fh.write(menu)
    contenu = [
        ("src", racine, "dst", RACINE, "type", "tree"),
        ("src", f_fiche, "dst", "/usr/share/metainfo/%s.metainfo.xml" % IDENT),
        ("src", f_lanceur, "dst", "/usr/bin/" + NOM, "file_mode", "0755"),
        ("src", f_menu, "dst", "/usr/share/applications/%s.desktop" % NOM),
        ("src", os.path.join(racine, NOM + ".png"), "dst", "/usr/share/icons/hicolor/128x128/apps/%s.png" % NOM),
        ("src", os.path.join(racine, "usr/share/editeur-pdf-avance/pdf-editor-icon.svg"),
         "dst", icone),
    ]
    lignes = [
        "name: %s" % NOM,
        "arch: amd64",
        "platform: linux",
        'version: "%s"' % version,
        "release: 1",
        'maintainer: "Joffrey <dolphintoolbox@netc.fr>"',
        'vendor: "Joffrey-Libre"',
        'homepage: "https://github.com/Joffrey-Libre/Editeur-PDF-avance"',
        'license: "GPL-3.0-or-later"',
        "section: graphics" if paquet == "deb" else "",
        'description: |-',
        "  Éditeur de PDF complet : pages, scan, retouches, formulaires, signature, OCR.",
        "  Advanced PDF editor: pages, scanning, touch-ups, forms, signature, OCR.",
        "scripts:",
        "  postinstall: %s" % f_index,
        "  postremove: %s" % f_index,
        "depends:",
        '  - "%s"' % DEPENDANCES[paquet],
        "recommends:",
    ] + ["  - %s" % r for r in RECOMMANDES[paquet]] + ["contents:"]
    for c in contenu:
        d = dict(zip(c[::2], c[1::2]))
        lignes.append("  - src: %s" % d["src"])
        lignes.append("    dst: %s" % d["dst"])
        if "type" in d:
            lignes.append("    type: %s" % d["type"])
        if "file_mode" in d:
            lignes.append("    file_info:")
            lignes.append("      mode: %s" % d["file_mode"])
    chemin = os.path.join(travail, "nfpm-%s.yaml" % paquet)
    with open(chemin, "w", encoding="utf-8") as fh:
        fh.write("\n".join(l for l in lignes if l != "") + "\n")
    return chemin


def empreinte(fichier):
    h = hashlib.sha256()
    with open(fichier, "rb") as fh:
        for bloc in iter(lambda: fh.read(1 << 20), b""):
            h.update(bloc)
    with open(fichier + ".sha256", "w", encoding="utf-8") as fh:
        fh.write("%s  %s\n" % (h.hexdigest(), os.path.basename(fichier)))


def construire(appimage, sortie=".", nfpm="nfpm"):
    version = version_de(appimage)
    if not shutil.which(nfpm) and not os.path.isfile(nfpm):
        raise SystemExit("nFPM est introuvable (https://nfpm.goreleaser.com).")
    os.makedirs(sortie, exist_ok=True)
    produits = []
    with tempfile.TemporaryDirectory() as travail:
        racine = extraire(appimage, travail)
        for paquet in ("deb", "rpm"):
            conf = configuration(version, racine, travail, paquet)
            nom = ("%s_%s-1_amd64.deb" if paquet == "deb" else "%s-%s-1.x86_64.rpm") % (NOM, version)
            cible = os.path.join(sortie, nom)
            subprocess.run([nfpm, "package", "-f", conf, "-p", paquet, "-t", cible], check=True,
                           stdout=subprocess.DEVNULL)
            empreinte(cible)
            produits.append(cible)
    return produits


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    for p in construire(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else ".", sys.argv[3] if len(sys.argv) > 3 else "nfpm"):
        print(p)
