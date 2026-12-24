"""Signets : gardés à l'enregistrement, ils suivent leur page (déplacée, retirée, en double, retouchée, plusieurs PDF, A4, compression, mot de passe)."""
import os, subprocess, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["HOME"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtTest import QTest
app = QApplication([])
import pymupdf
import pdf_finish as F, pdf_page_picker as m
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
QMessageBox.information = staticmethod(lambda *a, **k: 0); QMessageBox.warning = staticmethod(lambda *a, **k: 0); QMessageBox.exec = lambda self: 0
D = tempfile.mkdtemp()


def pdf(nom, pages, signets, taille=(595, 842)):
    d = pymupdf.open()
    for i in range(pages):
        d.new_page(width=taille[0], height=taille[1]).insert_text((60, 300), f"{nom} page {i + 1}", fontsize=24)
    if signets:
        d.set_toc(signets)
    d.save(f"{D}/{nom}.pdf"); d.close()
    return f"{D}/{nom}.pdf"


def signets(chemin, mdp=None):
    """[niveau, titre, texte de la page visée]"""
    d = pymupdf.open(chemin)
    if mdp:
        d.authenticate(mdp)
    return [[n, t, d[p - 1].get_text().strip() if p > 0 else None] for n, t, p in d.get_toc()]


A = pdf("A", 6, [[1, "Été : « début »", 1], [2, "Détail", 2], [1, "Chapitre 2", 3], [2, "Section 2.1", 4], [3, "Point fin", 5], [1, "Annexe", 6]])
B = pdf("B", 3, [[1, "Livre B", 1], [1, "Fin B", 3]])
S = pdf("S", 2, [])


def fenetre(*fichiers):
    w = m.PdfPagePickerWindow(None, []); w.pdf_path = fichiers[0]; w.work_dir_obj = tempfile.TemporaryDirectory(); w.build_ui(); w.show(); app.processEvents()
    w.import_paths(list(fichiers)); QTest.qWait(1500)
    for c in w.cards.values():
        c.checkbox.setChecked(True)
    w._confirm_create = lambda v: True; w._skip_open_after_save = True
    return w


def creer(w, ordre=None):
    sortie = tempfile.mkdtemp() + "/sortie.pdf"
    if ordre is not None:
        w.get_visible_order = lambda: list(ordre)
    w.create_pdf(quick=True, target=sortie); QTest.qWait(1500)
    return sortie


w = fenetre(A); ids = list(w.grid_order)
r = signets(creer(w))
ok(r == signets(A) and len(r) == 6, f"document entier : les 6 signets, leurs niveaux et leurs pages ({len(r)})")
ok(signets(creer(w, [ids[5]] + ids[:5]))[0] == [1, "Annexe", "A page 6"], "page déplacée au début : son signet la suit et passe devant")
r = signets(creer(w, [ids[0], ids[4], ids[5]]))
ok(r == [[1, "Été : « début »", "A page 1"], [1, "Chapitre 2", "A page 5"], [2, "Section 2.1", "A page 5"], [3, "Point fin", "A page 5"], [1, "Annexe", "A page 6"]], f"pages retirées : signets sans page retirés, chapitre gardé s'il a encore un sous-signet {r}")
ok(len(signets(creer(w, [ids[2], ids[2], ids[0]]))) == 2, "page en double : un seul signet")
image = tempfile.mkdtemp() + "/p.png"; subprocess.run(["pdftoppm", "-png", "-r", "100", "-f", "3", "-l", "3", "-singlefile", A, image[:-4]])
w.original_entries[ids[2]] = dict(w.page_entries[ids[2]]); w.page_entries[ids[2]] = dict(w.page_entries[ids[2]], is_image=True, source_path=image, source_page=None, dpi=100)
d = pymupdf.open(creer(w, ids)); r = d.get_toc(False)
ok(len(r) == 6 and r[2][1:3] == ["Chapitre 2", 3] and abs(r[2][3]["to"].y) < 3, "page retouchée (devenue image) : elle garde son signet, en haut de la page")
w.normalize_checkbox.setChecked(True); w.compress_checkbox.setChecked(True); s = creer(w, ids)
ok([x[:2] for x in signets(s)] == [x[:2] for x in signets(A)], "format A4 et compression : signets gardés")
w.normalize_checkbox.setChecked(False); w.compress_checkbox.setChecked(False)
w.security = dict(w.security, password="secret", clean_info=True); s = creer(w, ids)
ok(pymupdf.open(s).needs_pass and len(signets(s, "secret")) == 6, "mot de passe et informations retirées : signets gardés")

w = fenetre(A, B, S); r = signets(creer(w))
ok(r == signets(A) + signets(B), "trois PDF réunis (dont un sans signet) : les signets se suivent, chacun vers sa page")
w = fenetre(S); s = creer(w)
ok(os.path.isfile(s) and signets(s) == [], "PDF sans signet : rien d'ajouté")
F.lire_signets, vrai = (lambda p: 1 / 0), F.lire_signets
F.signets_du_document.__defaults__ = (F.lire_signets,); w = fenetre(A); s = creer(w)
ok(os.path.isfile(s) and pymupdf.open(s).page_count == 6, "signets illisibles : le PDF est quand même enregistré")
F.signets_du_document.__defaults__ = (vrai,)
