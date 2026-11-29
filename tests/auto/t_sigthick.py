import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile, subprocess
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
src=DATA+"/sg_src.png"
ok(m._save_signature_from_file(src,True,"Test"),"signature importée")
def ink(name):
    im=m.load_signature(name); n=0;a=0
    for y in range(im.height()):
        for x in range(im.width()):
            al=im.pixelColor(x,y).alpha()
            if al>10: n+=1; a+=al
    return n,a
n0,a0=ink("Test"); print(n0,a0)
d=m.SignatureDialog(None,"Test"); d.show(); app.processEvents()
ok(d.thick.isEnabled() and d.thick.value()==0,"curseur à 0")
d.thick.setValue(5); QTest.qWait(600)
n5,a5=ink("Test"); print(n5,a5); ok(n5>n0*1.3 and a5>a0*1.3,"niveau 5 : trait plus gros et plus opaque")
ok(m.signature_thickness("Test")==5,"niveau mémorisé")
d.thick.setValue(10); QTest.qWait(600); n10,a10=ink("Test"); ok(n10>n5,"niveau 10 plus épais")
ok(m.load_signature("Test").pixelColor(0,0).alpha()<10,"fond transparent conservé")
d.thick.setValue(0); QTest.qWait(600); n,a=ink("Test"); ok((n,a)==(n0,a0),"retour à 0 = original exact")
d.thick.setValue(4); QTest.qWait(600)
ok(m.rename_signature("Test","Autre") and m.signature_thickness("Autre")==4 and os.path.isfile(m._orig_path("Autre")),"renommer garde l'original et le niveau")
d2=m.SignatureDialog(None,"Autre"); ok(d2.thick.value()==4,"niveau relu à la réouverture")
m.delete_signature("Autre"); ok(not os.path.exists(m._orig_path("Autre")),"supprimer retire l'original")
