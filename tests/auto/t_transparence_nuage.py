"""Transparence du papier : sous un paragraphe dense, le fond ne reste pas plus sombre qu'ailleurs (pas de « nuage »
rectangulaire autour du texte), et le verso est bien effacé."""
import os, sys, subprocess, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import pdf_annot as A
from PyQt6.QtGui import QImage
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
d = tempfile.mkdtemp(); W, H = 1754, 2480
im = Image.new("RGB", (W, H), (246, 246, 246)); dr = ImageDraw.Draw(im)
f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 24)
for y in range(150, 340, 70): dr.rectangle((300, y, 1500, y + 22), fill=(236, 236, 236))                 # verso, hors du texte
for y in range(400, 1000, 34): dr.text((200, y), "Texte fictif de démonstration pour tester le chargement d'un long document. Aucun rapport", font=f, fill=(30, 30, 30))
for y in range(405, 1000, 34): dr.text((230, y + 9), "verso miroir pâle qui transparaît à travers le papier fin de la feuille précédente", font=f, fill=(228, 228, 228))
src = os.path.join(d, "a.png"); im.save(src)
out = os.path.join(d, "o.png")
subprocess.run(["convert", src] + A.ghost_args(W, H, 31, A.paper_saturation(QImage(src))) + [out], check=True)
g = np.asarray(Image.open(out).convert("L")).astype(float); g0 = np.asarray(Image.open(src).convert("L")).astype(float)
bloc = np.median(g[400:1000, 200:1100]); marge = np.median(g[1100:1700, 200:1100])
ok(marge - bloc <= 2, f"fond sous le paragraphe = fond ailleurs (bloc {bloc:.0f}, ailleurs {marge:.0f})")
ok(g0[140:340, 300:1500].std() > 3 and g[140:340, 300:1500].std() < 1, f"verso hors texte effacé (σ {g0[140:340,300:1500].std():.1f} -> {g[140:340,300:1500].std():.1f})")
ok(g[420:424, 200:1100].mean() < 200, "le texte noir reste noir")
