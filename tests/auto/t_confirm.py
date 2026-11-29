import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; HOME=tempfile.mkdtemp(); os.environ["HOME"]=HOME
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QMessageBox, QFileDialog
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
m.PdfPagePickerWindow.CONFIRM_CREATE_FILE=os.path.join(HOME,"c.txt")
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=DATA+"/test_ia.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([DATA+"/test_ia.pdf"]); QTest.qWait(3000)
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
ids=list(w.grid_order); print("pages",len(ids))
seen={}; choice={"b":"Créer le PDF","tick":False}
def fake_exec(self):
    seen["text"]=self.text(); seen["box"]=self.checkBox() is not None
    if choice["tick"] and self.checkBox(): self.checkBox().setChecked(True)
    for b in self.buttons():
        if b.text()==choice["b"]: self._c=b
    seen["clicked"]=self._c; return 0
m.QMessageBox.exec=fake_exec; m.QMessageBox.clickedButton=lambda self: self._c
saved={"n":0}
m.QFileDialog.getSaveFileName=staticmethod(lambda *a,**k:(saved.__setitem__("n",saved["n"]+1) or "",""))
# tout coché
for e in ids: w.cards[e].checkbox.setChecked(True)
w.create_pdf(); ok("Toutes les pages sont cochées" in seen["text"] and f"{len(ids)} page(s) sur {len(ids)}" in seen["text"],"tout coché : résumé"); ok(saved["n"]==1,"Créer → on passe à l'enregistrement")
choice["b"]="Vérifier d'abord"; saved["n"]=0; w.create_pdf(); ok(saved["n"]==0,"Vérifier d'abord : rien n'est créé")
# une page décochée
w.cards[ids[1]].checkbox.setChecked(False); choice["b"]="Créer le PDF"; choice["tick"]=True
w.create_pdf(); ok("ne sont pas cochées" in seen["text"] and ": 2." in seen["text"],"page 2 signalée : "+seen["text"][:150].replace("<br>"," "))
ok(not seen["box"],"pas de case « ne plus demander » quand des pages sont exclues")
w.cards[ids[1]].checkbox.setChecked(True); seen.clear(); choice["tick"]=True; choice["b"]="Créer le PDF"
w.create_pdf(); ok(os.path.exists(w.CONFIRM_CREATE_FILE),"case cochée : préférence enregistrée")
seen.clear(); saved["n"]=0; w.create_pdf(); ok("text" not in seen and saved["n"]==1,"tout coché + préférence : plus de question")
w.cards[ids[0]].checkbox.setChecked(False); w.create_pdf(); ok("text" in seen,"page exclue : la question revient malgré la préférence")
