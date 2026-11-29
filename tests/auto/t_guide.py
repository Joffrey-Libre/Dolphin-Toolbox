import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import sys, os, subprocess
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
os.environ["QT_QPA_PLATFORM"]="offscreen"
import pdf_page_picker as m
calls=[]
class P:
    def __init__(s,a,**k): calls.append(a)
m.subprocess.Popen=P
from PyQt6.QtWidgets import QApplication, QMessageBox
app=QApplication([])
msgs=[]
QMessageBox.information=staticmethod(lambda *a,**k: msgs.append(a[2]))
d=m.AboutDialog(None)
print("guide:", m.AboutDialog.guide_path())
d.open_guide(); print(calls, msgs)
orig=m.AboutDialog.guide_path; m.AboutDialog.guide_path=staticmethod(lambda: None); d.open_guide(); print(msgs[-1][:60])
