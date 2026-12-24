"""Liens internes : une page de sommaire garde des liens qui marchent après enregistrement (noms dans un dictionnaire ou un arbre, action GoTo,
page déplacée, page retirée, deux PDF qui utilisent les mêmes noms, compression)."""
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["HOME"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtTest import QTest
app = QApplication([])
import pymupdf
import pdf_page_picker as m
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
QMessageBox.information = staticmethod(lambda *a, **k: 0); QMessageBox.warning = staticmethod(lambda *a, **k: 0); QMessageBox.exec = lambda self: 0
D = tempfile.mkdtemp()


def pdf(nom, forme):
    """Page 1 : sommaire de trois liens ; pages 2 à 4 : chapitres."""
    d = pymupdf.open()
    for i in range(4):
        d.new_page().insert_text((60, 300), f"{nom} page {i + 1}", fontsize=24)
    refs, cat, liens = [d.page_xref(i) for i in range(4)], d.pdf_catalog(), []
    for k in (1, 2, 3):
        cible = {"dictionnaire": f"/Dest/chap{k}", "arbre": f"/Dest(chap{k})", "action": f"/A<</S/GoTo/D(chap{k})>>", "directe": f"/Dest[{refs[k]} 0 R/XYZ 60 700 null]"}[forme]
        x = d.get_new_xref(); d.update_object(x, f"<</Type/Annot/Subtype/Link/Border[0 0 0]/Rect[60 {700 - 40 * k} 300 {730 - 40 * k}]{cible}>>"); liens.append(f"{x} 0 R")
    d.xref_set_key(refs[0], "Annots", "[" + " ".join(liens) + "]")
    if forme == "dictionnaire":
        d.xref_set_key(cat, "Dests", "<<" + "".join(f"/chap{k}[{refs[k]} 0 R/XYZ 60 700 null]" for k in (1, 2, 3)) + ">>")
    elif forme != "directe":
        x = d.get_new_xref(); d.update_object(x, "<</Limits[(chap1)(chap3)]/Names[" + "".join(f"(chap{k})<</D[{refs[k]} 0 R/XYZ 60 700 null]>>" for k in (1, 2, 3)) + "]>>")
        d.xref_set_key(cat, "Names", f"<</Dests<</Kids[{x} 0 R]>>>>")
    d.save(f"{D}/{nom}.pdf"); d.close()
    return f"{D}/{nom}.pdf"


def liens(chemin, page=0):
    d = pymupdf.open(chemin)
    r = [(l["from"].y0, l.get("page", -1)) for l in d[page].get_links()]
    return [d[p].get_text().strip() if isinstance(p, int) and p >= 0 else None for _y, p in sorted(r)]


def creer(fichiers, ordre=None, compresser=False):
    w = m.PdfPagePickerWindow(None, []); w.pdf_path = fichiers[0]; w.work_dir_obj = tempfile.TemporaryDirectory(); w.build_ui(); w.show(); app.processEvents()
    w.import_paths(list(fichiers)); QTest.qWait(1500)
    for c in w.cards.values():
        c.checkbox.setChecked(True)
    w._confirm_create = lambda v: True; w._skip_open_after_save = True; w.compress_checkbox.setChecked(compresser)
    ids = list(w.grid_order); sortie = tempfile.mkdtemp() + "/sortie.pdf"
    w.get_visible_order = lambda: [ids[i] for i in (ordre or range(len(ids)))]
    w.create_pdf(quick=True, target=sortie); QTest.qWait(1200)
    return sortie


for forme in ("dictionnaire", "arbre", "action", "directe"):
    f = pdf(forme, forme); bon = [f"{forme} page {k}" for k in (2, 3, 4)]
    ok(liens(f) == bon, f"{forme} : le PDF de départ est bien construit")
    ok(liens(creer([f])) == bon, f"{forme} : les trois liens mènent à leur page")
    ok(liens(creer([f], [0, 3, 1, 2])) == bon, f"{forme} : pages déplacées, les liens les suivent")
    s = creer([f], [0, 1, 3]); r = liens(s)
    ok(pymupdf.open(s).page_count == 3 and bon[0] in r and bon[2] in r and bon[1] not in r, f"{forme} : page retirée, les autres liens restent justes {r}")
a, b = pdf("A", "arbre"), pdf("B", "arbre"); s = creer([a, b])
ok(liens(s) == ["A page 2", "A page 3", "A page 4"] and liens(s, 4) == ["B page 2", "B page 3", "B page 4"], "deux PDF avec les mêmes noms : chacun garde ses propres liens")
ok(liens(creer([a], compresser=True)) == ["A page 2", "A page 3", "A page 4"], "compression : liens gardés")
