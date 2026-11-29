"""En-tête des pages de l'assistant d'installation : l'icône garde toute sa taille (pas rognée) et ne chevauche pas le titre,
même avec un long sous-titre qui passe sur plusieurs lignes."""
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ICI, "..", "..", "scripts"))
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
app = QApplication.instance() or QApplication([])
import install_choice as ic, install_wizard as iw
d = tempfile.mkdtemp()
cat = os.path.join(d, "cat.tsv")
open(cat, "w", encoding="utf-8").write("resize\tImages\tresize\tRedimensionner\tTaille des images\tQt\ton\n"
                                       "file_rights\tFichiers et dossiers\tkey\tDroits\tDroits d'un fichier\tQt\toff\n")
for n in ("cmd", "res"): os.mkfifo(os.path.join(d, n))
w = iw.Wizard(ic.load_catalog(cat), os.path.join(d, "cmd"), os.path.join(d, "res"), "Fedora 44 · dnf", "")
w.show(); QTest.qWait(200)
w.resize(w.width(), 400); QTest.qWait(200)     # fenêtre basse : c'est là que l'icône se faisait écraser
w.stack.setCurrentIndex(next(i for i in range(w.stack.count()) if w.stack.widget(i) is w.hero_prog.parent()))
w.hero_prog.title.setText("<span style='font-size:21px;font-weight:600'>Étape 21 sur 21</span>")
w.hero_prog.sub.setText("Création de la session virtuelle en PDF — Installation de la fonction « Éditeur de PDF avancé » avec toutes ses dépendances")
w.steps_lab.setText(" &nbsp; ".join("<span>✓&nbsp;Fonction&nbsp;numéro&nbsp;%d</span>" % i for i in range(1, 22)))   # 21 étapes : la liste est longue
QTest.qWait(600); app.processEvents()
for nom in ("hero_prog",):
    h = getattr(w, nom); lay = h.layout()
    icone = lay.itemAt(0).widget()
    ok(icone.size().height() >= 56 and icone.size().width() >= 56, f"{nom} : l'icône garde sa taille complète ({icone.width()}x{icone.height()})")
    ok(icone.geometry().bottom() < h.title.geometry().top(), f"{nom} : l'icône ne chevauche pas le titre")
    ok(h.title.geometry().bottom() <= h.sub.geometry().top() + 2, f"{nom} : titre et sous-titre ne se chevauchent pas")
    ok(h.sub.geometry().bottom() <= h.height(), f"{nom} : le sous-titre tient entièrement dans l'en-tête")
sys.stdout.flush(); os._exit(0)
