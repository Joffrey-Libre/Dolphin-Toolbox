import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
# Masquage automatique sur toutes les pages, puis retour en arrière (bouton « Annuler le masquage » et « Restaurer ») : les vignettes redeviennent comme avant.
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp(); os.environ.pop("DOLPHIN_AI",None)
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QMessageBox, QDialog
from PyQt6.QtGui import QPdfWriter, QPainter, QFont, QPageSize, QImage, QColor
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
d=tempfile.mkdtemp(); src=d+"/s.pdf"
wr=QPdfWriter(src); wr.setPageSize(QPageSize(QPageSize.PageSizeId.A4)); p=QPainter(wr); p.setFont(QFont("DejaVu Sans",16))
for k in range(3):
    if k: wr.newPage()
    p.drawText(500,1500,f"Page {k+1} Monsieur Test"); p.drawText(500,2500,"IBAN FR76 3000 6000 0112 3456 7890 189"); p.drawText(500,3500,"Tel 06 12 34 56 78 mail jean@free.fr")
p.end()
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=src; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([src]); QTest.qWait(2500); ids=list(w.grid_order); ok(len(ids)==3,"3 pages")
def card_dark(e):
    pm=w.cards[e].thumb.pixmap(); img=pm.toImage(); return sum(1 for y in range(0,img.height(),2) for x in range(0,img.width(),2) if QColor(img.pixel(x,y)).lightness()<60)
before_dark=[card_dark(e) for e in ids]
orig_paths=[w.page_entries[e]["thumb_path"] for e in ids]
v=m.PageViewer(w,ids[0]); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(600)
def fake_exec(self): return QDialog.DialogCode.Accepted
m.AutoMaskDialog.exec=fake_exec
v.auto_mask(True); app.processEvents(); QTest.qWait(500)
v.commit(); v.close(); QTest.qWait(300)
n_mod=len(w.modified_entries); ok(n_mod==3,f"3 pages masquées ({n_mod})")
after_dark=[card_dark(e) for e in ids]; ok(all(a>b for a,b in zip(after_dark,before_dark)),f"vignettes masquées : {before_dark} → {after_dark}")
ok(w.btn_bulk_undo.isVisible() or not w.btn_bulk_undo.isHidden(),"bouton « Annuler le masquage » proposé")
QMessageBox.question=staticmethod(lambda *a,**k:QMessageBox.StandardButton.Yes)
w.undo_bulk(); app.processEvents(); QTest.qWait(300)
back=[card_dark(e) for e in ids]; ok(back==before_dark,f"après « Annuler le masquage » : vignettes d'origine {back}")
ok(not w.modified_entries,f"plus aucune page marquée modifiée ({len(w.modified_entries)})")
# même chose avec « Restaurer »
v=m.PageViewer(w,ids[0]); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(600)
v.auto_mask(True); app.processEvents(); QTest.qWait(500); v.commit(); v.close(); QTest.qWait(300)
for e in ids: w.cards[e].checkbox.setChecked(True)
w.restore_checked_originals(); app.processEvents(); QTest.qWait(300)
back2=[card_dark(e) for e in ids]; ok(back2==before_dark,f"après « Restaurer » : {back2}")
ok([w.page_entries[e]["thumb_path"] for e in ids]==orig_paths,"pages revenues aux fichiers d'origine")

# « Revenir à l'original » depuis la visionneuse, après un masquage de toutes les pages : la vignette de cette page redevient nette
v=m.PageViewer(w,ids[0]); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(600)
v.auto_mask(True); app.processEvents(); QTest.qWait(500); v.commit(); v.close(); QTest.qWait(300)
m_dark=[card_dark(e) for e in ids]; ok(all(a>b for a,b in zip(m_dark,before_dark)),"masquées de nouveau")
v=m.PageViewer(w,ids[1]); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(600)
v.revert_original(); app.processEvents(); QTest.qWait(300); v.close(); QTest.qWait(300)
now=[card_dark(e) for e in ids]
ok(now[1]==before_dark[1],f"page 2 : vignette d'origine après « Revenir à l'original » ({now[1]} / {before_dark[1]})")
ok(now[0]==m_dark[0] and now[2]==m_dark[2],"les autres pages restent masquées")
v=m.PageViewer(w,ids[0]); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(600)
v.revert_original(); app.processEvents(); QTest.qWait(300)
v.load_entry(ids[2]); app.processEvents(); QTest.qWait(300); v.close(); QTest.qWait(300)
now=[card_dark(e) for e in ids]
ok(now[0]==before_dark[0],f"page 1 : d'origine après retour + changement de page ({now[0]} / {before_dark[0]})")

sys.stdout.flush(); os._exit(0)
