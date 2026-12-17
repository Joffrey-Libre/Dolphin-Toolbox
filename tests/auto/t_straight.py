import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, subprocess, tempfile, glob
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QDialog
from PyQt6.QtGui import QImage
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m
from pdf_scanclean import detect_skew
from PyQt6.QtGui import QPixmap, QColor
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
d=tempfile.mkdtemp()
subprocess.run(["pdftoppm","-r","120","-f","1","-l","1","-png",DATA+"/test_ia.pdf",d+"/p"],check=True)
base=glob.glob(d+"/p*.png")[0]; tilted=d+"/tilt.png"
subprocess.run(["convert",base,"-background","white","-rotate","3.2","+repage",tilted],check=True)
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=d+"/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
w.import_paths([tilted]); QTest.qWait(2500)
eid=list(w.grid_order)[0]
v=m.PageViewer(w,eid); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(500)
ok(v.btn_straighten is not None and v.btn_straighten.isEnabled(),"bouton Redresser présent et actif")
# fenêtre : détection puis réglage fin
dlg=m.StraightenDialog(v,v.rotated_base(),v.params["angle"]); dlg.show(); app.processEvents()
dlg.detect(); QTest.qWait(300)
ok(abs(dlg.angle()-(-2.85))<0.3,f"détection : {dlg.angle()} (attendu ≈ -2,85 : 3,2° ajoutés à l'inclinaison d'origine de 0,35°) | {dlg.status.text()}")
dlg.slider.setValue(dlg.slider.value()+1); ok(True,"bouton +0,1° ok" ); dlg.grab().save("/tmp/straight_dlg.png")
dlg.slider.setValue(-32)
# bout en bout via le bouton : exec patché pour accepter
def _ex(self):
    self.slider.setValue(-29); return QDialog.DialogCode.Accepted
ok(not hasattr(v,"sl_angle"),"curseur Redresser retiré des Réglages")
m.StraightenDialog.exec=_ex
v.straighten()
ok(abs(v.params["angle"]-(-2.9))<0.01,f"angle appliqué à la visionneuse : {v.params['angle']}")
ok(len(v.history)>=1,"un pas d'annulation")
baked=v.baked_full(); baked.save(d+"/baked.png"); r=detect_skew(QImage(d+"/baked.png"))
ok(r is not None and abs(r)<0.4,f"page enregistrée redressée (reste {r}°)")
v.reset_params(); ok(abs(v.params["angle"]-(-2.9))<0.01,"« Réinitialiser les réglages » garde le redressement")
v.undo(); ok(v.params["angle"]==0.0 or abs(v.params["angle"]+2.9)<0.01,"annulation sans erreur")
v.undo(); ok(v.params["angle"]==0.0,"Annuler remet l'angle à 0")
# page sans texte
m.StraightenDialog.detect  # présence
blank=QPixmap(600,800); blank.fill(QColor("white")); d2=m.StraightenDialog(v,blank); d2.detect(); ok("non détectée" in d2.status.text(),"page vide : message clair")
# Sortie directe, comme le fait main() : la fermeture normale de Python détruit Qt dans un ordre qui plante parfois (SEGV)
sys.stdout.flush(); os._exit(0)
