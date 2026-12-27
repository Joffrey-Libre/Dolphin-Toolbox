"""Défauts trouvés avec le PDF de contrôle : mot de passe demandé pendant un import, numéros posés deux fois, formulaire
remis dans la grille, masquage qui laissait dépasser les lettres, curseur Taille sur un élément recliqué, touche Entrée,
signature plus fine, numéros visibles dans la visionneuse."""
import os
import subprocess
import sys
import tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["HOME"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from PyQt6.QtCore import QMarginsF, QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QImage, QPageSize, QPainter, QPdfWriter, QPixmap
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QInputDialog, QLineEdit, QPlainTextEdit, QProgressDialog
app = QApplication([])
import pdf_page_picker as m
import pdf_annot
import pdf_finish
import pdf_forms_ui
import pdf_masque
import pdf_ui
from pdf_viewer import PageViewer

echecs = 0
dossier = tempfile.mkdtemp()


def ok(vrai, nom):
    global echecs
    echecs += not vrai
    print("OK  " if vrai else "ÉCHEC", nom, flush=True)


def faire_pdf(chemin, pages=3):
    w = QPdfWriter(chemin)
    w.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
    w.setPageMargins(QMarginsF(0, 0, 0, 0))
    w.setResolution(72)
    p = QPainter(w)
    p.setFont(QFont("DejaVu Sans", 14))
    for n in range(pages):
        if n:
            w.newPage()
        p.drawText(72, 100, f"Texte de la page {'ABCDEF'[n]}")
    p.end()


def texte(chemin):
    return subprocess.run(["pdftotext", chemin, "-"], capture_output=True, text=True).stdout


def fenetre():
    w = m.PdfPagePickerWindow(None, [])
    w.pdf_path = os.path.join(dossier, "x.pdf")
    w.work_dir_obj = tempfile.TemporaryDirectory()
    m.install_dialog_guard(w)
    w.build_ui()
    w.resize(1300, 800)
    w.show()
    app.processEvents()
    return w


simple = os.path.join(dossier, "simple.pdf")
faire_pdf(simple)

# 1. Mot de passe pendant l'import : la fenêtre d'attente ne doit pas bloquer la saisie
protege = os.path.join(dossier, "protege.pdf")
pdf_finish.encrypt(simple, protege, "test")
w = fenetre()
vu = {}


def repondre():
    d = next((x for x in app.topLevelWidgets() if isinstance(x, QInputDialog) and x.isVisible()), None)
    if d is None:
        return
    minuterie.stop()
    vu["modale"] = isinstance(app.activeModalWidget(), QProgressDialog)
    d.findChild(QLineEdit).setText("test")
    d.accept()


minuterie = QTimer()
minuterie.timeout.connect(repondre)
minuterie.start(200)
w.import_paths([protege])
ok(vu.get("modale") is False, "mot de passe : aucune fenêtre d'attente ne bloque la question")
ok(len(w.page_entries) == 3, "mot de passe : les pages arrivent dans la grille")

# 2. Numéros : posés une fois, puis remplacés et non superposés
fin = dict(pdf_finish.default_numbering(), format="n/N") if "n/N" in dict(pdf_finish.NUM_FORMATS) else pdf_finish.default_numbering()
numerote = os.path.join(dossier, "numerote.pdf")
pdf_finish.apply_marks(simple, numerote, fin, None, dossier)
w = fenetre()
w.import_paths([numerote])
avant = texte(numerote)
ok(len(w._sources_numerotees()) == 1, "numéros : ceux de l'éditeur sont reconnus à la réouverture")
w._retirer_anciens_numeros()
sources = {e["source_path"] for e in w.page_entries.values()}
sans = texte(sources.pop())
ok(sans.replace("\f", "").split() == texte(simple).replace("\f", "").split() and avant != sans, "numéros : les anciens disparaissent, le texte reste")
ok(not w._sources_numerotees(), "numéros : plus rien à retirer ensuite")
autre = os.path.join(dossier, "autre.pdf")
ok(pdf_finish.remove_page_numbers(simple, autre) == 0 and not os.path.exists(autre), "numéros : un PDF jamais numéroté n'est pas touché")

# 3. Numéros visibles dans la visionneuse, sur les pages cochées seulement
for c in w.cards.values():
    c.checkbox.setChecked(True)
eid = w.grid_order[1]


def dessin():
    img = QImage(595, 842, QImage.Format.Format_RGB32)
    img.fill(QColor("white"))
    p = QPainter(img)
    w.dessiner_marques(p, eid, 595, 842)
    p.end()
    return img


blanc = QImage(595, 842, QImage.Format.Format_RGB32)
blanc.fill(QColor("white"))
ok(dessin() == blanc, "visionneuse : pas de numéro si « Finitions » n'en demande pas")
w.finish_numbering = fin
ok(dessin() != blanc, "visionneuse : le numéro choisi est montré sur la page")
w.cards[eid].checkbox.setChecked(False)
ok(dessin() == blanc, "visionneuse : page non cochée, pas de numéro")

# 4. Formulaire rempli : la page prend la place de la page vide, rien n'est dupliqué
w = fenetre()
w.import_paths([simple])
rempli = os.path.join(w.work_dir_obj.name, "rempli.pdf")
faire_pdf(rempli)
origine = w.form_source_for(w.grid_order[0])
w._formulaire_dans_la_grille(rempli, {2}, origine)
ok(len(w.page_entries) == 3, "formulaire : toujours 3 pages dans la grille")
ok([w.page_entries[e]["source_path"] == rempli for e in w.grid_order] == [False, True, False], "formulaire : seule la page remplie change, à sa place")
w._formulaire_dans_la_grille(rempli, set(), origine)
ok(len(w.page_entries) == 3, "formulaire : rien de rempli, rien ne change")
w._formulaire_dans_la_grille(rempli, {1}, "/ailleurs/autre.pdf")
ok(len(w.page_entries) == 6, "formulaire venu d'un autre fichier : ajouté en entier")

# 5. Masquage : le rectangle couvre toute la lettre, sans aller sur la ligne voisine
img = QImage(900, 400, QImage.Format.Format_RGB32)
img.fill(QColor("white"))
p = QPainter(img)
f = QFont("DejaVu Sans")
f.setPixelSize(40)
p.setFont(f)
p.drawText(100, 200, "ÉÀ Madame 01 gq")
p.drawText(100, 262, "Ligne voisine")
p.end()
x, y, l, h = pdf_masque.couvrir_les_lettres(img, (105, 170, 330, 30))
encre = [yy for yy in range(130, 222) if any(img.pixelColor(xx, yy).red() < 200 for xx in range(100, 480))]
ok(y <= min(encre) and y + h > max(encre), f"masquage : accents et jambages couverts ({y:.0f} à {y + h:.0f}, encre {min(encre)} à {max(encre)})")
ok(x <= 101, "masquage : première lettre couverte")
ok(y + h < 232, "masquage : la ligne voisine reste lisible")

# 6. Curseur Taille : un texte recliqué avec l'outil Texte suit le curseur
w = fenetre()
w.import_paths([simple])
v = PageViewer(w, w.grid_order[0])
v.show()
QTest.qWait(1500)
v.set_annot_tool("text")
a = {"type": "text", "pos": QPointF(200, 400), "color": "#000000", "size": 14, "u": v._u(), "text": "Bonjour"}
b = dict(a, pos=QPointF(200, 900), text="Autre", size=20)
v.annots += [a, b]
s = v._scale()
for cible in (a, b):
    c = pdf_annot.annot_bounds(cible).center()
    v.on_annot("press", QPointF(c.x() * s, c.y() * s), Qt.KeyboardModifier.NoModifier)
    v.on_annot("release", QPointF(c.x() * s, c.y() * s), Qt.KeyboardModifier.NoModifier)
ok(v.sl_annot_size.value() == 20, "curseur Taille : il montre la taille de l'élément recliqué")
v.sl_annot_size.setValue(30)
ok(b["size"] == 30 and a["size"] == 14, "curseur Taille : il change l'élément recliqué, et lui seul")

# 7. Touche Entrée dans la saisie d'un texte
res = {}


def taper():
    d = next((x for x in app.topLevelWidgets() if isinstance(x, QInputDialog) and x.isVisible()), None)
    if d is None:
        return
    t7.stop()
    z = d.findChild(QPlainTextEdit)
    QTest.keyClicks(z, "un")
    QTest.keyClick(z, Qt.Key.Key_Return)
    QTest.keyClicks(z, "deux")
    QTest.keyClick(z, Qt.Key.Key_Return, Qt.KeyboardModifier.ControlModifier)


t7 = QTimer()
t7.timeout.connect(taper)
t7.start(200)
res = pdf_ui.ask_text(w, "Texte", "Texte :", multiline=True)
ok(res == ("un\ndeux", True), f"Entrée va à la ligne, Ctrl + Entrée valide {res!r}")

# 8. Signature : le curseur affine le trait, sans le couper, et revient à l'original
trait = QImage(560, 220, QImage.Format.Format_ARGB32)
trait.fill(QColor("white"))
p = QPainter(trait)
p.setRenderHint(QPainter.RenderHint.Antialiasing)
p.setPen(pdf_annot.QPen(QColor("#14213d"), 3.2))
p.drawEllipse(100, 40, 300, 130)
p.end()
png = os.path.join(dossier, "s.png")
trait.save(png)
pdf_annot._save_signature_from_file(png, True, "essai")


def encre_sig():
    i = pdf_annot.load_signature("essai")
    return sum(i.pixelColor(xx, yy).alpha() for yy in range(0, i.height(), 2) for xx in range(0, i.width(), 2)), [
        max(i.pixelColor(xx, yy).alpha() for yy in range(i.height())) for xx in range(5, i.width() - 5, 10)]


base, _ = encre_sig()
pdf_annot.set_signature_thickness("essai", -3)
fin3, crete = encre_sig()
ok(fin3 < 0.8 * base and min(crete) > 60, f"signature : trait affiné ({fin3 / base:.2f}) et continu ({min(crete)})")
ok(pdf_annot.signature_thickness("essai") == -3, "signature : réglage gardé")
pdf_annot.set_signature_thickness("essai", 0)
ok(abs(encre_sig()[0] - base) <= 0.01 * base, "signature : 0 redonne le tracé d'origine")
# --- Masquage : les phrases qui parlent d'un champ ne sont pas des champs ; un vrai champ l'est toujours
import pdf_ai


def masques(*lignes):
    mots = []
    for n, ligne in enumerate(lignes):
        x = 50
        for t in ligne.split():
            mots.append(((x, 100 + 40 * n, 7 * len(t), 12), t))
            x += 7 * len(t) + 5
    return [i["text"] for i in pdf_ai.detect_page(mots)[0]]


ok(masques("Le nom, le téléphone, l'adresse mail et l'IBAN sont couverts. L'objet reste lisible.") == [], "masquage : « le nom, le téléphone… » dans une phrase est laissé")
ok(masques("Le nom est trouvé parce qu'il est écrit après « Nom : ». L'assistant n'est pas nécessaire.") == [], "masquage : « Nom : » cité entre guillemets est laissé")
ok(masques("Nom : Madame Exemple", "Nom, prénom : Durand Paul", "Votre nom : Martin") == ["Madame Exemple", "Durand Paul", "Martin"], f"masquage : vrais champs trouvés {masques('Nom : Madame Exemple', 'Nom, prénom : Durand Paul', 'Votre nom : Martin')}")

# --- Corriger le texte sur un scan : un montant prend la police de sa ligne
from PyQt6.QtCore import QRectF
from PyQt6.QtGui import QFontDatabase, QFontMetricsF
import pdf_viewer_texte


class _Ligne(pdf_viewer_texte.TexteMixin):
    pass


for police, gras in (("Liberation Sans", False), ("Liberation Sans", True), ("DejaVu Serif", False)):
    if police not in QFontDatabase.families():
        continue
    im = QImage(1200, 160, QImage.Format.Format_RGB32)
    im.fill(QColor("white"))
    f = QFont(police)
    f.setPixelSize(42)
    f.setBold(gras)
    fm, x, mots = QFontMetricsF(f), 60.0, []
    p = QPainter(im)
    p.setFont(f)
    for t in ("Montant", "facture", ":", "457,34"):
        p.drawText(int(x), 100, t)
        r = fm.tightBoundingRect(t)
        mots.append((QRectF(int(x) + r.left(), 100 + r.top(), r.width(), r.height()), t))
        x += fm.horizontalAdvance(t) + 12
    p.end()
    v = _Ligne()
    v._fix_img, v._fix_boxes = im, mots
    trouve = v._fix_guess_font(*mots[-1])
    ok(trouve and trouve[:2] == (police, gras), f"corriger un montant : {police}{' gras' if gras else ''} reconnue {trouve and trouve[:2]}")
print("ÉCHECS :", echecs, flush=True)
os._exit(1 if echecs else 0)
