"""Audit du masquage : après « Masquer » puis « Créer le PDF », les informations cachées ne doivent plus exister dans le fichier
(ni texte extractible, ni octets, ni sous le rectangle) ; les pages non modifiées gardent leur texte."""
import os
import sys
import tempfile
import subprocess
import warnings
warnings.filterwarnings("ignore")
ICI = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(ICI, "data")
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["HOME"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(ICI, "..", "..", "scripts"))
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import QPointF
from PyQt6.QtTest import QTest
import fitz
app = QApplication([]); import pdf_page_picker as m
for n in ("information", "warning", "question", "critical"):
    setattr(QMessageBox, n, staticmethod(lambda *a, **k: QMessageBox.StandardButton.Ok))
src = os.path.join(DATA, "mask.pdf"); work = tempfile.mkdtemp(); out = os.path.join(work, "sortie.pdf")
w = m.PdfPagePickerWindow(None, []); w.pdf_path = os.path.join(work, "x.pdf"); w.work_dir_obj = tempfile.TemporaryDirectory(); w.build_ui(); w.show(); app.processEvents()
w.import_paths([src]); app.processEvents(); QTest.qWait(800)
eids = list(w.grid_order)
v = m.PageViewer(w, eids[0]); v.resize(1300, 800); v.show(); app.processEvents(); QTest.qWait(500)
page = fitz.open(src)[0]; W, H = page.rect.width, page.rect.height
cibles = [(x0 / W, y0 / H, (x1 - x0) / W, (y1 - y0) / H) for x0, y0, x1, y1, t, *_ in page.get_text("words")
          if t in ("Jean", "Dupont") or t.startswith("FR76") or t in ("3000", "6000", "0112", "3456", "7890", "189") or "@" in t]
v._prepare_annot(); v.push_history(); bw, bh = v.base_pix.width(), v.base_pix.height(); u = v._u()
for x, y, ww, hh in cibles:
    v.annots.append({"type": "redact", "color": "#000000", "size": 4, "u": u, "pts": [QPointF(x * bw, y * bh), QPointF((x + ww) * bw, (y + hh) * bh)]})
v.commit(); v.close(); app.processEvents()
for c in w.cards.values(): c.checkbox.setChecked(True)
w._confirm_create = lambda vo: True; w._confirm_protected_overwrite = lambda p: True; w._offer_open_after_save = lambda p: None
w.create_pdf(quick=True, target=out); app.processEvents(); QTest.qWait(500)
ok(os.path.exists(out), "PDF final créé")
o = fitz.open(out)
tout = "".join(p.get_text() for p in o); brut = open(out, "rb").read()
for s in ("Dupont", "Jean", "FR76", "3000 6000", "jean.dupont", "free.fr"):
    ok(s not in tout and s.encode() not in brut, f"« {s} » absent du texte extrait et des octets du PDF final")
ok("AB-123-CD" in tout, "page non modifiée : son texte est conservé")
ok("Dupont" not in subprocess.run(["pdftotext", out, "-"], capture_output=True, text=True).stdout, "pdftotext ne retrouve rien non plus")
pix = o[0].get_pixmap(dpi=100); sx = pix.width / W; sy = pix.height / H
noirs = sum(1 for x, y, ww, hh in cibles if sum(pix.pixel(int((x + ww / 2) * W * sx), int((y + hh / 2) * H * sy))[:3]) < 60)
ok(noirs == len(cibles), f"les {len(cibles)} zones masquées sont bien noires dans l'image ({noirs})")
ok(not any(o.metadata.get(k) for k in ("author", "title", "subject", "keywords")), "pas de métadonnées personnelles")
sys.stdout.flush(); os._exit(0)
