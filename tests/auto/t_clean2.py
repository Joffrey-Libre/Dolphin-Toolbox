import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile, time
os.environ["QT_QPA_PLATFORM"]="offscreen"
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts")); os.environ["HOME"]=tempfile.mkdtemp()
from PyQt6.QtWidgets import QApplication, QMessageBox, QDialog
from PyQt6.QtTest import QTest
from PyQt6.QtGui import QImage, QPainter, QColor, QFont
from PyQt6.QtCore import Qt
app=QApplication([]); import pdf_page_picker as m
from pdf_dialogs import CleanTrimDialog
msgs=[]
QMessageBox.information=staticmethod(lambda p,t,txt,*a,**k:msgs.append(txt.replace("\n"," | ")[:200]))
QMessageBox.warning=staticmethod(lambda p,t,txt,*a,**k:msgs.append("W:"+txt[:100]))
exec(open(DATA+"/../t_edges.py").read().split("def run(")[0].split("app=QApplication([]); import pdf_page_picker as m")[1])
d=tempfile.mkdtemp()
files=[]
for i,(kw) in enumerate([dict(left=60,top=40),dict(left=50,top=50,right=50,bottom=50),dict(left=70,band=(150,150,150))]):
    img=page(**kw); f=f"{d}/scan{i}.png"; img.save(f); files.append(f)
w=m.PdfPagePickerWindow(None,[]); w.pdf_path="/tmp/x.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1200,800); w.show(); app.processEvents()
w.import_paths(files); app.processEvents(); QTest.qWait(1500)   # (orientation auto en arrière-plan)
ids=list(w.grid_order)
print("rotations après import:",[w.page_entries[e].get("rotation",0) for e in ids])
w.select_all_pages(); app.processEvents()
seen={}
orig_exec=CleanTrimDialog.exec
def fake(self):
    t=time.time(); self.cb_blank.setChecked(False); self.refresh(); seen["opts"]=self.options(); seen["t"]=round(time.time()-t,2); return QDialog.DialogCode.Accepted
CleanTrimDialog.exec=fake
sizes0=[QImage(w.page_entries[e]["source_path"]).size() for e in ids]
t=time.time(); w.auto_enhance_checked(); app.processEvents()
print("Nettoyer (netteté+bords):",seen,"durée totale %.1fs"%(time.time()-t))
for e,s0 in zip(ids,sizes0):
    en=w.page_entries[e]; im=QImage(en["source_path"]); print("  page",e,s0.width(),"x",s0.height(),"->",im.width(),"x",im.height(),"| modifiée:",e in w.modified_entries)
print("messages:",msgs)
# Restaurer
msgs.clear(); QMessageBox.question=staticmethod(lambda *a,**k:QMessageBox.StandardButton.Yes)
w.restore_checked_originals(); app.processEvents()
print("après Restaurer:",[(QImage(w.page_entries[e]['source_path']).width()) for e in ids])
# fenêtre Rogner de la visionneuse
v=m.PageViewer(w,ids[0]); v.resize(1300,800); v.show(); app.processEvents(); QTest.qWait(400)
res={}
def fake2(self):
    # combinaisons dans la fenêtre unique de la visionneuse
    self.cb_sharp.setChecked(False); self.cb_edges.setChecked(True); self.cb_blank.setChecked(False); self.cb_fixed.setChecked(False)
    res["edges"]=self.info.text()
    self.cb_edges.setChecked(False); self.cb_fixed.setChecked(True); res["fixed"]=self.info.text()
    self.cb_blank.setChecked(True); res["fixed+blank"]=self.info.text()
    self.cb_blank.setChecked(False); self.cb_fixed.setChecked(False); self.cb_edges.setChecked(True); self.cb_sharp.setChecked(True); self.cb_fixed.setChecked(True)
    res["tout"]=(self.options(), self.ok.isEnabled())
    for c in (self.cb_sharp,self.cb_edges,self.cb_blank,self.cb_fixed): c.setChecked(False)
    res["rien_ok"]=self.ok.isEnabled()
    self.cb_sharp.setChecked(True); self.cb_edges.setChecked(True); self.cb_fixed.setChecked(True)
    return QDialog.DialogCode.Accepted
CleanTrimDialog.exec=fake2
before=v.base_pix.width(), v.base_pix.height()
v.clean_trim(); app.processEvents()
for k,val in res.items(): print("  ",k,"->",val)
print("Visionneuse: page",before,"->",(v.base_pix.width(),v.base_pix.height()), "| annuler dispo:", len(v.history)>0)
v.close(); w.close()
