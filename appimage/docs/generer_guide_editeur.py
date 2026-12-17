#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Génère Mode-d-emploi-Editeur-PDF-avance.pdf : le mode d'emploi de l'Éditeur de PDF avancé seul (AppImage),
bilingue (français puis anglais), avec sommaire cliquable et signets. Reprend les chapitres de l'éditeur du guide complet.

Usage : python3 docs/generer_guide_editeur.py [version] [fichier_sortie.pdf]
Nécessite : playwright (Chromium), PyMuPDF.
"""
import os, re, sys
ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import generer_guide as g
from contenu_editeur import corps as corps_editeur, DEPOT

RACINE = g.RACINE
PIED = "Éditeur de PDF avancé / Advanced PDF Editor — Mode d'emploi / User guide"


def version_editeur():
    with open(os.path.join(RACINE, "scripts", "pdf_ui.py"), encoding="utf-8") as f:
        m = re.search(r'APP_VERSION\s*=\s*"([^"]+)"', f.read())
    return m.group(1) if m else "?"


def page_html(ver, fr, en, pages):
    logo = os.path.join(RACINE, "scripts", "pdf-editor-icon.png")
    titre = "Éditeur de PDF avancé / Advanced PDF Editor — Mode d'emploi / User guide"
    couv = (f'<div class="couv"><img class="logo" src="file://{logo}"><h1>Éditeur de PDF avancé<br>'
            f'<span style="font-size:24pt">Advanced PDF Editor</span></h1>'
            f'<div class="sous">Mode d\'emploi · User guide</div>'
            f'<div class="sous" style="font-size:12pt">AppImage : un seul fichier, sans installation, pour toutes les distributions<br>'
            f'AppImage: a single file, no installation, for every distribution</div>'
            f'<div class="langues"><a href="#sommaire">Français&nbsp;→</a><a href="#sommaire-en">English&nbsp;→</a></div>'
            f'<div style="margin-top:12mm;font-size:11pt"><a href="#boite">Vous utilisez KDE ? La Boîte à outils Dolphin&nbsp;→</a><br>'
            f'<a href="#en-boite">Do you use KDE? The Dolphin Toolbox&nbsp;→</a></div>'
            f'<div class="ver">Version {ver}</div></div>')
    fr_som = g.sommaire(fr[1], pages, "Sommaire", "sommaire", '<p class="autre"><a href="#sommaire-en">English version →</a></p>')
    en_som = g.sommaire(en[1], pages, "Contents", "sommaire-en", '<p class="autre"><a href="#sommaire">← Version française</a></p>')
    return (f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>{titre}</title>'
            f'<base href="file://{ICI}/"><style>{g.CSS}</style></head><body>{couv}'
            f'<div lang="fr">{fr_som}{fr[0]}</div><div lang="en">{en_som}{en[0]}</div></body></html>')


def main():
    ver = sys.argv[1] if len(sys.argv) > 1 else version_editeur()
    sortie = sys.argv[2] if len(sys.argv) > 2 else os.path.join(RACINE, "Mode-d-emploi-Editeur-PDF-avance.pdf")
    nom = f"Editeur-PDF-avance-{ver}-x86_64.AppImage"
    html_fr, html_en, manques = corps_editeur(ver, nom)
    if manques:
        sys.exit("Textes à corriger dans contenu_editeur.py, introuvables : " + "; ".join(manques))
    fr = g.preparer(html_fr)
    en = g.preparer(html_en, "en-")
    entrees = fr[1] + en[1]
    g.rendre(page_html(ver, fr, en, {}), sortie, PIED)
    for _ in range(2):
        pages, n = g.pages_des_titres(sortie, entrees)
        g.rendre(page_html(ver, fr, en, pages), sortie, PIED)
    pages, n = g.pages_des_titres(sortie, entrees)
    print(f"{sortie} : {n} pages, {len(entrees)} titres ({len(fr[1])} fr + {len(en[1])} en), {len(pages)} retrouvés")


if __name__ == "__main__":
    main()
