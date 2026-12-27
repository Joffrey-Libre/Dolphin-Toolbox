"""Recto/verso sur une feuille A4 (cartes centrées, à leur taille réelle), et formulaire enregistré sans le reste du document."""
import os
import subprocess
import sys
import tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["HOME"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from PyQt6.QtCore import QTimer
from PyQt6.QtGui import QColor, QImage, QPainter
from PyQt6.QtWidgets import QApplication, QCheckBox, QDialog, QPushButton, QRadioButton
app = QApplication([])
import pdf_page_picker as m
from pdf_rectoverso import disposer
echecs = 0
dossier = tempfile.mkdtemp()


def ok(vrai, nom):
    global echecs
    echecs += not vrai
    print("OK  " if vrai else "ÉCHEC", nom, flush=True)


carte = (98.0, 66.0)
for cote in (False, True):
    feuille, e, (a, b) = disposer([carte, carte], cote)
    ok(feuille == (210.0, 297.0) and e == 1.0, f"deux cartes : A4 portrait, taille réelle (côte à côte : {cote})")
    gauche, droite = min(a[0], b[0]), feuille[0] - max(a[0], b[0]) - carte[0]
    haut, bas = min(a[1], b[1]), feuille[1] - max(a[1], b[1]) - carte[1]
    ok(abs(gauche - droite) < 0.01 and abs(haut - bas) < 0.01 and gauche >= 0, "centrées")
feuille, e, _p = disposer([(210, 297), (210, 297)], True)
ok(feuille == (297.0, 210.0) and 0.6 < e < 0.7, "deux pages entières côte à côte : A4 paysage, réduites")


def scan(nom, couleur, dpi):
    img = QImage(round(210 / 25.4 * dpi), round(297 / 25.4 * dpi), QImage.Format.Format_RGB32)
    img.fill(QColor("white"))
    p = QPainter(img)
    p.fillRect(round(60 / 25.4 * dpi), round(100 / 25.4 * dpi), round(86 / 25.4 * dpi), round(54 / 25.4 * dpi), QColor(couleur))
    p.end()
    img.setDotsPerMeterX(round(dpi / 0.0254))
    img.setDotsPerMeterY(round(dpi / 0.0254))
    img.save(nom)
    return nom


w = m.PdfPagePickerWindow(None, [])
w.pdf_path = os.path.join(dossier, "x.pdf")
w.work_dir_obj = tempfile.TemporaryDirectory()
m.install_dialog_guard(w)
w.build_ui()
w.show()
w.import_paths([scan(os.path.join(dossier, "r.png"), "#1060a0", 300), scan(os.path.join(dossier, "v.png"), "#a03010", 200)])
for (eid, entry), dpi in zip(w.page_entries.items(), (300, 200)):
    entry["dpi"] = dpi
    w.cards[eid].checkbox.setChecked(True)


def combiner():
    d = next((x for x in app.topLevelWidgets() if isinstance(x, QDialog) and x.isVisible() and x.findChildren(QRadioButton)), None)
    if d is None:
        return
    t.stop()
    d.findChildren(QRadioButton)[1].setChecked(True)
    ok(any("A4" in c.text() and c.isChecked() for c in d.findChildren(QCheckBox)), "case « feuille A4 » cochée d'office")
    next(b for b in d.findChildren(QPushButton) if b.text() == "Combiner").click()


t = QTimer()
t.timeout.connect(combiner)
t.start(100)
w.combine_pages()
entry = list(w.page_entries.values())[-1]
img = QImage(entry["source_path"])
ok(len(w.page_entries) == 1 and entry["dpi"] == 300 and abs(img.width() - 2480) <= 2 and abs(img.height() - 3508) <= 2, "une seule page, au format A4")


def etendue(test):
    xs = [x for x in range(0, img.width(), 4) if any(test(img.pixelColor(x, y)) for y in range(0, img.height(), 24))]
    ys = [y for y in range(0, img.height(), 4) if any(test(img.pixelColor(x, y)) for x in range(0, img.width(), 24))]
    return (max(xs) - min(xs)) / 300 * 25.4, (max(ys) - min(ys)) / 300 * 25.4, min(ys)


r, v = etendue(lambda c: c.blue() > c.red() + 60), etendue(lambda c: c.red() > c.blue() + 60)
ok(all(abs(z[0] - 86) < 1 and abs(z[1] - 54) < 1 for z in (r, v)), f"les deux cartes mesurent 86 × 54 mm, même numérisées différemment ({r[0]:.0f} × {r[1]:.0f}, {v[0]:.0f} × {v[1]:.0f})")
ok(r[2] < v[2], "recto au-dessus du verso")

# Formulaire dans un document plus long
import fitz
import pdf_forms_ui
doc = fitz.open()
for n in range(4):
    page = doc.new_page()
    page.insert_text((72, 100), f"Contenu {n + 1}")
    if n == 2:
        champ = fitz.Widget()
        champ.field_name, champ.field_type, champ.rect = "Nom", fitz.PDF_WIDGET_TYPE_TEXT, fitz.Rect(72, 150, 300, 172)
        page.add_widget(champ)
source = os.path.join(dossier, "long.pdf")
doc.set_toc([[1, "Confidentiel", 1]])
doc.save(source)


def enregistrer(nom, seulement):
    d = pdf_forms_ui.FormDialog(None, source, dossier, "long.pdf", source)
    d.show()
    app.processEvents()
    next(iter(d.by_key.values()))[0][1].setText("Minou")
    ok(not d.only_box.isHidden() and d.only_box.isChecked(), "case « Seulement les pages du formulaire » proposée et cochée") if seulement else None
    d.only_box.setChecked(seulement)
    montrees = [n for n, p in enumerate(d.pages, 1) if not p.isHidden()]
    ok(set(montrees) == ({f["page"] for f in d.info["fields"]} if seulement else set(range(1, len(d.pages) + 1))), f"pages affichées comme elles seront enregistrées {montrees}")
    chemin = os.path.join(dossier, nom)
    demande, pdf_forms_ui.QFileDialog.getSaveFileName = pdf_forms_ui.QFileDialog.getSaveFileName, staticmethod(lambda *a, **k: (chemin, ""))
    try:
        d.save()
    finally:
        pdf_forms_ui.QFileDialog.getSaveFileName = demande
    return subprocess.run(["pdftotext", chemin, "-"], capture_output=True, text=True).stdout, chemin


texte, chemin = enregistrer("seul.pdf", True)
ok("Contenu 3" in texte and "Minou" in texte and not any(f"Contenu {n}" in texte for n in (1, 2, 4)), "Enregistrer sous : le formulaire rempli, et lui seul")
lisible = os.path.join(dossier, "lisible.pdf")
subprocess.run(["qpdf", "--qdf", "--object-streams=disable", chemin, lisible])
ok(b"Confidentiel" not in open(lisible, "rb").read(), "aucun reste des autres pages dans le fichier")
texte, _c = enregistrer("entier.pdf", False)
ok(all(f"Contenu {n}" in texte for n in (1, 2, 3, 4)) and "Minou" in texte, "case décochée : le document entier")
# L'éditeur seul refuse les images fabriquées par ImageMagick (« xc: », « gradient: »…) : aucune commande ne doit en demander
import glob
import re
fautifs = [os.path.basename(f) for f in glob.glob(os.path.join(os.path.dirname(pdf_forms_ui.__file__), "pdf_*.py"))
           if re.search(r"""["'](xc|canvas|gradient|label|caption|pattern|mpr):""", open(f, encoding="utf-8").read())]
ok(not fautifs, f"aucune commande refusée par la sécurité de l'éditeur seul {fautifs}")
print("ÉCHECS :", echecs, flush=True)
os._exit(1 if echecs else 0)
