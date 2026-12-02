import os, re, sys
ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.abspath(os.path.join(ICI, "..", ".."))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, os.path.join(RACINE, "docs")); sys.path.insert(0, os.path.join(RACINE, "scripts"))
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
import contenu_guide as fr, contenu_guide_en as en
F, E = fr.corps("9.9.9"), en.corps("9.9.9")
chap = lambda h: re.findall(r'<section class="chap" id="([^"]+)"', h)
ok(len(chap(F)) == len(chap(E)) and len(chap(E)) >= 14, "guide : mêmes chapitres en français et en anglais (%d)" % len(chap(E)))
ok(all(i.startswith("en-") for i in chap(E)) and not any(i.startswith("en-") for i in chap(F)), "guide : identifiants anglais préfixés (pas de collision)")
h = lambda t: len(re.findall(r"<h[12][ >]", t))
ok(abs(h(F) - h(E)) <= 3, "guide : à peu près autant de titres (fr %d, en %d)" % (h(F), h(E)))
fig = lambda t, d: set(re.findall(r'src="%s/([^"]+)"' % d, t))
ok(fig(F, "captures") == fig(E, "captures_en") and len(fig(E, "captures_en")) >= 40, "guide : mêmes captures en anglais qu'en français")
ok(all(os.path.isfile(os.path.join(RACINE, "docs", "captures_en", n)) for n in fig(E, "captures_en")), "guide : toutes les captures anglaises existent")
ok(all(os.path.isfile(os.path.join(RACINE, "docs", "captures", n)) for n in fig(F, "captures")), "guide : toutes les captures françaises existent")
liens = lambda t: set(re.findall(r'href="#([^"]+)"', t))
ids = lambda t: set(re.findall(r'id="([^"]+)"', t))
ok(liens(E) - {"sommaire-en"} <= ids(E), "guide : aucun lien anglais cassé")
ok("Sommaire" not in re.sub(r"<[^>]+>", "", E) and "À propos" not in re.sub(r"<[^>]+>", " ", E).replace("“À propos”", "").replace("« À propos »", ""), "guide : pas de français dans le texte anglais (hors noms d'interface)")
if os.path.isfile(os.path.join(RACINE, "Mode-d-emploi.pdf")):
    import pymupdf
    d = pymupdf.open(os.path.join(RACINE, "Mode-d-emploi.pdf"))
    toc = [t for _l, t, _p in d.get_toc()]
    ok("Sommaire" in toc and "Contents" in toc and "Welcome" in toc and "Bienvenue" in toc, "PDF : signets français et anglais")
    cible = sorted(l.get("page") for l in d[0].get_links() if l.get("page") is not None)
    ok(len(cible) == 2 and cible[0] >= 1 and cible[1] > cible[0], "PDF : la couverture a deux liens (Français / English)")
    ok("0.13." in d[0].get_text() and d.page_count > 90, "PDF : version sur la couverture et deux guides (%d pages)" % d.page_count)
