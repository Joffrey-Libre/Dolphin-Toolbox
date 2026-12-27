#!/usr/bin/env python3
"""« Corriger le texte » sur un scan : la page est redessinée dès le OK, et un montant déjà corrigé est repris avec sa valeur visible."""
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["HOME"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from PyQt6.QtCore import QEvent, QObject, QRectF, QSizeF, QTimer
from PyQt6.QtGui import QColor, QFont, QImage, QPainter
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QDialog, QDialogButtonBox, QLabel, QLineEdit
app = QApplication([])
import pdf_page_picker as m
def ok(c, t):
    print(("OK   " if c else "ÉCHEC ") + t)

d = tempfile.mkdtemp()
im = QImage(1240, 1754, QImage.Format.Format_RGB32); im.fill(QColor(250, 250, 248)); p = QPainter(im)
f = QFont("Liberation Sans"); f.setPixelSize(34); p.setFont(f); p.setPen(QColor(35, 35, 40)); p.drawText(120, 300, "Fournitures diverses"); p.drawText(900, 300, "457,34"); p.end()
im.save(d + "/devis.png")
w = m.PdfPagePickerWindow(None, []); w.pdf_path = d + "/x.pdf"; w.work_dir_obj = tempfile.TemporaryDirectory(); w.build_ui(); w.show(); app.processEvents()
w.import_paths([d + "/devis.png"]); QTest.qWait(1500)
v = m.PageViewer(w, list(w.grid_order)[0]); v.resize(1300, 800); v.show(); QTest.qWait(500)
v.tab_text.click(); v.set_annot_tool("fix"); v._ensure_fix_boxes(True)
zone = QRectF(890, 265, 130, 45); v._fix_boxes = [(QRectF(900, 274, 105, 32), "457,34")]      # sans dépendre de l'OCR

class Compte(QObject):
    n = 0
    def eventFilter(self, _o, e):
        self.n += e.type() == QEvent.Type.Paint
        return False
compte = Compte(); v.canvas.installEventFilter(compte)

def corriger(valeur, bouton=QDialogButtonBox.StandardButton.Ok):
    """Vrai clic sur le montant, vraie fenêtre ; renvoie (titre, texte proposé, dessins de la page après la fermeture)."""
    vu = {}
    def agir():
        dlg = next((x for x in app.topLevelWidgets() if isinstance(x, QDialog) and x.isVisible() and x.windowTitle() == "Corriger le texte"), None)
        if dlg is None:
            QTimer.singleShot(200, agir); return
        edit = dlg.findChild(QLineEdit); vu["titre"] = dlg.findChildren(QLabel)[0].text(); vu["propose"] = edit.text()
        edit.setText(valeur); QTest.qWait(700); compte.n = 0
        dlg.findChild(QDialogButtonBox).button(bouton).click()
    QTimer.singleShot(200, agir)
    c = v._fix_boxes[0][0].center(); v._fix_start = c; v._fix_rect = QRectF(c, QSizeF(0, 0)); v._fix_finish(); QTest.qWait(300)
    return vu["titre"], vu["propose"], compte.n

def textes():
    return [a["text"] for a in v.annots if a["type"] == "text"]

t, pr, n = corriger("365,34")
ok("457,34" in t and pr == "457,34", "premier clic : le montant du scan est proposé")
ok(textes() == ["365,34"] and n > 0, "OK : la page est redessinée tout de suite")
h = len(v.history)
t, pr, n = corriger("666,34")
ok("365,34" in t and pr == "365,34", "deuxième clic : le montant visible est proposé, titre compris (%s)" % t)
ok(textes() == ["666,34"] and len(v.annots) == 2 and n > 0 and len(v.history) == h + 1, "la nouvelle correction remplace l'ancienne, une seule annulation")
corriger("999,99", QDialogButtonBox.StandardButton.Cancel)
ok(textes() == ["666,34"], "Annuler dans la fenêtre : la correction précédente reste")
corriger("457,34")
ok(textes() == ["457,34"], "revenir à la valeur d'origine est possible")
v.undo(); v.undo(); QTest.qWait(200)
ok(textes() == ["365,34"], "Annuler deux fois : la première correction revient")
v._discard = True; v.close()
