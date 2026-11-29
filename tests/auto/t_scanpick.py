import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=DATA+"/test_ia.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.show(); app.processEvents()
c=w.scan_profile_combo; calls=[]
w.scan_and_add=lambda:calls.append(1)
last=c.count()-1; ok(c.itemData(last) is None,"dernier = Personnalisé")
c.setCurrentIndex(0); c.activated.emit(0); ok(not calls and w._scan_prev_index==0,"profil ordinaire : pas de fenêtre")
c.setCurrentIndex(last); c.activated.emit(last); ok(calls==[1],"Personnalisé : fenêtre ouverte tout de suite")
ok(c.currentIndex()==0,"annulé : retour au réglage précédent")
def go(): w._scan_started=True; calls.append(2)
w.scan_and_add=go; c.setCurrentIndex(last); c.activated.emit(last); ok(c.currentIndex()==last,"validé : reste sur Personnalisé")
