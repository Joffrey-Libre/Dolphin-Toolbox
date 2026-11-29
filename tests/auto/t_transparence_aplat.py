"""Transparence du papier : un aplat de couleur pâle (fond d'encadré) est conservé, le verso gris qui transparaît est effacé,
le texte noir ne change pas ; aussi sur une image réduite (aperçu)."""
import os, sys, subprocess, tempfile
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import pdf_annot as A
from PyQt6.QtGui import QImage
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
d = tempfile.mkdtemp()
W, H = 1754, 2480
im = Image.new("RGB", (W, H), (245, 243, 238)); dr = ImageDraw.Draw(im)
dr.rectangle((200, 1500, 1500, 2100), fill=(217, 238, 243), outline=(60, 90, 170), width=4)       # encadré bleu pâle
dr.rectangle((200, 2000, 1500, 2096), fill=(224, 243, 247))                                      # bas de l'encadré encore plus pâle
for y in range(300, 900, 40): dr.rectangle((200, y, 1400, y + 12), fill=(40, 40, 40))             # texte noir
for y in range(300, 900, 40): dr.rectangle((1000, y + 30, 1500, y + 38), fill=(233, 231, 226))   # verso qui transparaît (gris très pâle)
src = os.path.join(d, "a.png"); im.save(src)
def stats(a):
    g = np.asarray(Image.open(a).convert("RGB")).astype(float)
    return {"bas": g[2020:2090, 300:1400, 0].mean(), "milieu": g[1600:1900, 300:1400, 0].mean(),
            "fantome": np.asarray(Image.open(a).convert("L")).astype(float)[320:900, 1420:1490].std(),
            "texte": g[300:312, 300:1300, 0].mean()}
base = stats(src)
def appliquer(path, force):
    w, h = Image.open(path).size; out = os.path.join(d, f"o{force}_{w}.png")
    subprocess.run(["convert", path] + A.ghost_args(w, h, force, A.paper_saturation(QImage(path))) + [out], check=True); return out
for force in (2, 63):
    s = stats(appliquer(src, force))
    ok(abs(s["bas"] - base["bas"]) <= 2 and abs(s["milieu"] - base["milieu"]) <= 2,
       f"{force} % : fond de l'encadré conservé (bas {base['bas']:.0f}->{s['bas']:.0f}, milieu {base['milieu']:.0f}->{s['milieu']:.0f})")
    if force >= 30:       # à 2 %, seuls les versos très visibles partent : le verso fictif est trop pâle pour ce test
        ok(s["fantome"] < base["fantome"] * 0.5, f"{force} % : verso atténué (σ {base['fantome']:.2f} -> {s['fantome']:.2f})")
    ok(abs(s["texte"] - base["texte"]) <= 3, f"{force} % : texte noir inchangé ({base['texte']:.0f}->{s['texte']:.0f})")
# aperçu réduit (700 px de large) : mêmes garanties
small = os.path.join(d, "p.png"); im.resize((700, round(700 * H / W)), Image.LANCZOS).save(small)
sw, sh = Image.open(small).size
g = np.asarray(Image.open(appliquer(small, 63)).convert("RGB")).astype(float)
g0 = np.asarray(Image.open(small).convert("RGB")).astype(float)
k = sw / W
zone = (slice(int(2020 * k), int(2090 * k)), slice(int(300 * k), int(1400 * k)), 0)
ok(abs(g[zone].mean() - g0[zone].mean()) <= 3, f"aperçu réduit 63 % : fond du bas de l'encadré conservé ({g0[zone].mean():.0f}->{g[zone].mean():.0f})")
# papier crème (jauni) : le papier lui-même est coloré, le verso doit tout de même partir
cr = Image.new("RGB", (W, H), (240, 228, 200)); dc = ImageDraw.Draw(cr)
for y in range(300, 900, 40): dc.rectangle((200, y, 1400, y + 12), fill=(40, 40, 40))
for y in range(300, 900, 40): dc.rectangle((1000, y + 30, 1500, y + 38), fill=(228, 216, 190))
cs = os.path.join(d, "c.png"); cr.save(cs)
def sd(p): return np.asarray(Image.open(p).convert("L")).astype(float)[320:900, 1420:1490].std()
o = appliquer(cs, 63)
ok(sd(o) < sd(cs) * 0.5, f"papier crème 63 % : verso atténué (σ {sd(cs):.2f} -> {sd(o):.2f})")
