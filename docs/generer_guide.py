#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Génère Mode-d-emploi.pdf (à la racine du projet) (HTML -> PDF avec Chromium/Playwright), sommaire cliquable et signets.

Usage : python3 docs/generer_guide.py [fichier_sortie.pdf]
Nécessite : playwright (Chromium), PyMuPDF (fitz). Les captures sont dans docs/captures/
(refaites-les avec docs/prendre_captures.py).
"""
import os, re, sys, html
ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
from contenu_guide import corps

RACINE = os.path.dirname(ICI)
def version():
    with open(os.path.join(RACINE, "install.sh"), encoding="utf-8") as f:
        for ligne in f:
            m = re.match(r"#\s*VERSION\s+(\S+)", ligne)
            if m: return m.group(1)
    return "?"

CSS = """
@page { size: A4; margin: 20mm 18mm 20mm 18mm; }
:root { --bleu:#1d6fb8; --gris:#555; --fond:#f3f6fa; }
* { box-sizing: border-box; }
body { font-family: 'Noto Sans','DejaVu Sans',Arial,sans-serif; font-size: 10.5pt; line-height: 1.5; color:#1c1c1c; margin:0; }
h1 { font-size: 22pt; color: var(--bleu); margin: 0 0 6mm; padding-bottom: 2mm; border-bottom: 2px solid var(--bleu); page-break-after: avoid; }
h2 { font-size: 14pt; color:#16507f; margin: 7mm 0 2mm; page-break-after: avoid; }
h3 { font-size: 11.5pt; margin: 4mm 0 1mm; page-break-after: avoid; }
p { margin: 0 0 3mm; } ul, ol { margin: 0 0 3mm 6mm; padding-left: 4mm; } li { margin-bottom: 1.2mm; }
code, pre { font-family: 'DejaVu Sans Mono',monospace; font-size: 9pt; background: #eef1f5; border-radius: 3px; }
code { padding: 0 3px; } pre { padding: 3mm; }
section.chap { page-break-before: always; }
figure { margin: 3mm auto 4mm; text-align:center; page-break-inside: avoid; }
figure img { max-width:100%; max-height: 92mm; border: 1px solid #ccd3dc; border-radius: 4px; box-shadow: 0 1px 4px rgba(0,0,0,.15); }
figcaption { font-size: 9pt; color: var(--gris); margin-top: 1.5mm; font-style: italic; }
table.liste { width:100%; border-collapse: collapse; margin: 2mm 0 4mm; font-size: 10pt; page-break-inside: auto; }
table.liste th { background: var(--bleu); color:#fff; text-align:left; padding: 2mm 3mm; }
table.liste td { padding: 2mm 3mm; border-bottom: 1px solid #d5dbe3; vertical-align: top; }
table.liste tr { page-break-inside: avoid; } table.liste tr:nth-child(even) td { background: var(--fond); }
.note, .warn { padding: 3mm 4mm; margin: 3mm 0 4mm; border-left: 4px solid var(--bleu); background: #eaf3fc; border-radius: 0 4px 4px 0; page-break-inside: avoid; }
.warn { border-left-color: #d98a00; background: #fff4de; }
.retour { text-align:right; font-size: 9pt; margin-top: 5mm; } a { color: var(--bleu); text-decoration: none; }
.couv { page-break-after: always; text-align:center; padding-top: 38mm; }
.couv img.logo { width: 38mm; } .couv h1 { border:none; font-size: 34pt; margin-top: 10mm; }
.couv .sous { font-size: 15pt; color: var(--gris); margin-bottom: 20mm; } .couv .ver { font-size: 11pt; color: var(--gris); margin-top: 28mm; }
#sommaire { page-break-after: always; } #sommaire ul { list-style:none; margin:0; padding:0; }
#sommaire li.n1 { margin-top: 3.2mm; font-weight: 700; font-size: 11.5pt; } #sommaire li.n2 { margin-left: 7mm; font-size: 10pt; margin-bottom: 0; }
#sommaire a { display:flex; color:#1c1c1c; } #sommaire a span.t { flex:1; border-bottom: 1px dotted #aaa; margin: 0 2mm 1.2mm; } #sommaire a span.p { color: var(--gris); }
"""

def slug(txt):
    return re.sub(r"[^a-z0-9]+", "-", re.sub(r"[àâä]","a",re.sub(r"[éèêë]","e",re.sub(r"[îï]","i",re.sub(r"[ôö]","o",re.sub(r"[ùûü]","u",txt.lower())))))).strip("-")

def preparer(corps_html):
    """Donne un id à chaque h1/h2 (si absent) et renvoie (html, liste [(niveau, id, titre)])."""
    entrees, deja = [], set()
    def rempl(m):
        niv, attrs, titre = m.group(1), m.group(2) or "", m.group(3)
        mid = re.search(r'id="([^"]+)"', attrs)
        ident = mid.group(1) if mid else slug(re.sub("<.*?>", "", titre))
        base, k = ident, 2
        while ident in deja: ident = f"{base}-{k}"; k += 1
        deja.add(ident)
        entrees.append((int(niv), ident, re.sub("<.*?>", "", titre)))
        autres = re.sub(r'\s*id="[^"]+"', "", attrs)
        return f'<h{niv} id="{ident}"{autres}>{titre}</h{niv}>'
    out = re.sub(r"<h([12])([^>]*)>(.*?)</h\1>", rempl, corps_html, flags=re.S)
    return out, entrees

def sommaire(entrees, pages):
    li = []
    for niv, ident, titre in entrees:
        p = pages.get(ident, "")
        li.append(f'<li class="n{niv}"><a href="#{ident}"><span class="t0">{html.escape(titre)}</span>'
                  f'<span class="t"></span><span class="p">{p}</span></a></li>')
    return '<section id="sommaire"><h1>Sommaire</h1><ul>' + "".join(li) + "</ul></section>"

def page_html(ver, corps_html, entrees, pages):
    logo = os.path.join(RACINE, "scripts", "pdf-editor-icon.png")
    couv = (f'<div class="couv"><img class="logo" src="file://{logo}"><h1>Boîte à outils Dolphin</h1>'
            f'<div class="sous">Mode d\'emploi</div><div class="sous" style="font-size:12pt">Menus clic droit pour KDE / Dolphin<br>et éditeur de PDF avancé</div>'
            f'<div class="ver">Version {ver}</div></div>')
    return (f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>Boîte à outils Dolphin — Mode d\'emploi</title>'
            f'<base href="file://{ICI}/"><style>{CSS}</style></head><body>{couv}{sommaire(entrees, pages)}{corps_html}</body></html>')

def rendre(html_txt, sortie):
    from playwright.sync_api import sync_playwright
    tmp = os.path.join(ICI, "_guide_tmp.html")
    with open(tmp, "w", encoding="utf-8") as f: f.write(html_txt)
    try:
        with sync_playwright() as p:
            nav = p.chromium.launch()
            pg = nav.new_page()
            pg.goto("file://" + tmp)
            pg.wait_for_load_state("networkidle")
            pg.pdf(path=sortie, format="A4", print_background=True, outline=True, tagged=True,
                   margin={"top": "20mm", "bottom": "20mm", "left": "18mm", "right": "18mm"},
                   display_header_footer=True, header_template="<span></span>",
                   footer_template='<div style="width:100%;font-size:8px;color:#777;text-align:center;font-family:sans-serif">'
                                   'Boîte à outils Dolphin — Mode d\'emploi — page <span class="pageNumber"></span> / <span class="totalPages"></span></div>')
            nav.close()
    finally:
        if os.path.exists(tmp): os.remove(tmp)

def pages_des_titres(pdf, entrees):
    import pymupdf as fitz
    doc = fitz.open(pdf); res = {}
    textes = [doc[i].get_text() for i in range(len(doc))]
    debut = 2   # couverture + sommaire (peut faire plus d'une page : on cherche après le sommaire)
    for i, t in enumerate(textes):
        if "Sommaire" in t.split("\n")[0:3] or t.strip().startswith("Sommaire"): debut = i + 1
    cur = debut
    for niv, ident, titre in entrees:
        for i in range(cur, len(textes)):
            if titre in textes[i]:
                res[ident] = i + 1; cur = i; break
    return res, len(doc)

def main():
    sortie = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RACINE, "Mode-d-emploi.pdf")
    ver = version()
    corps_html, entrees = preparer(corps(ver))
    rendre(page_html(ver, corps_html, entrees, {}), sortie)       # 1re passe : trouver les pages
    for _ in range(2):                                             # 2e/3e passe : sommaire avec numéros
        pages, n = pages_des_titres(sortie, entrees)
        rendre(page_html(ver, corps_html, entrees, pages), sortie)
    pages, n = pages_des_titres(sortie, entrees)
    print(f"{sortie} : {n} pages, {len(entrees)} titres, {len(pages)} retrouvés")

if __name__ == "__main__":
    main()
