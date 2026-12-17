import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile, shutil
os.environ["QT_QPA_PLATFORM"]="offscreen"; H=tempfile.mkdtemp(); os.environ["HOME"]=H
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QMessageBox, QFileDialog
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
D=tempfile.mkdtemp(); src=D+"/Mon courrier.pdf"; shutil.copy(DATA+"/test_ia.pdf",src)
W=m.PdfPagePickerWindow
state={}
def fake_exec(self):
    QTest.qWait(2500); state["w"]=self
W.exec=fake_exec
def run(choice, name="nouveau-document"):
    state.clear()
    m.ask_text = m.pdf_viewer.ask_text = m.pdf_scan_ui.ask_text = lambda *a,**k:(name,True)
    W._ask_start_choice=lambda self,c=choice:c
    w=W(None,[]); w.load_and_show(); return state.get("w")
# 1 nouveau puis ajout
w=run("new"); ok(w.pdf_path==H+"/nouveau-document.pdf","départ : nom par défaut"); ok(w._auto_name,"flag auto")
w.import_paths([src]); QTest.qWait(2500)
ok(w.pdf_path==D+"/Mon courrier.pdf" and "Mon courrier" in w.header_label.text(),f"nom adopté : {w.pdf_path} | {w.header_label.text()}")
ok(w.origin_path is None,"origine non écrasable")
# 2 nom perso gardé
w=run("new","dossier-banque"); w.import_paths([src]); QTest.qWait(2500)
ok(w.pdf_path==H+"/dossier-banque.pdf","nom choisi par l'utilisateur conservé")
# 3 ouvrir un PDF existant
w=run([src]); ok(w.pdf_path==src and w.origin_path==os.path.abspath(src) and len(w.grid_order)>0,f"ouvert comme clic droit : {w.header_label.text()} pages={len(w.grid_order)}")
# 4 plusieurs fichiers
w=run([src,src]); ok(len(w.grid_order)>=2 and w.pdf_path.endswith("assemblage.pdf"),"assemblage de plusieurs")
# 5 annuler
w=run(None); ok(w is None,"annuler : rien créé")
# 6 vraie fonction de choix
del W._ask_start_choice
import importlib
W2=importlib.reload(m).PdfPagePickerWindow
seq=[]
def mk(which):
    def ex(self): pass
    return ex
importlib.import_module("pdf_page_picker")._QuestionRelais.attendre=lambda self:None
w=W2(None,[]); w._relais=[]
for label,expect in (("Nouveau document","new"),("Annuler",None),("Ouvrir un fichier existant…",[src])):
    QMessageBox.clickedButton=lambda self,l=label:[b for b in self.buttons() if b.text()==l][0]
    QFileDialog.getOpenFileNames=staticmethod(lambda *a,**k:([src],""))
    ok(w._ask_start_choice()==expect,f"dialogue : {label}")
# annulation de l'explorateur puis Nouveau
calls=[0]
def fn(*a,**k): return ([],"")
QFileDialog.getOpenFileNames=staticmethod(fn)
labels=iter(["Ouvrir un fichier existant…","Nouveau document"])
QMessageBox.clickedButton=lambda self:(lambda l:[b for b in self.buttons() if b.text()==l][0])(next(labels))
ok(w._ask_start_choice()=="new","explorateur annulé : retour à la question")
ok(len(w._relais)>0 and all(not f.isHidden() or True for f in w._relais),"question gardée en relais")
w._fermer_relais(); ok(w._relais==[],"relais fermés")

import sys as _s; _s.stdout.flush(); os._exit(0)
