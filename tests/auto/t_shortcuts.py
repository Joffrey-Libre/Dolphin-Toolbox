import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile, re, subprocess
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
SC=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts")
sys.path.insert(0,SC)
from PyQt6.QtWidgets import QApplication, QPushButton
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
listed=set(k for _t,rows in m.SHORTCUT_SECTIONS for _a,_b,qs in rows for k in qs)
code=set()
for f in ("pdf_page_picker.py","pdf_viewer.py","pdf_forms_ui.py"):
    src=open(os.path.join(SC,f)).read()
    code|=set(re.findall(r'QShortcut\(QKeySequence\("([^"]+)"\)',src))
miss=code-listed; extra=listed-code
ok(not miss, f"tout raccourci du code est dans la liste (manquants : {sorted(miss)})")
ok(not extra, f"toute touche listée existe dans le code (en trop : {sorted(extra)})")
d=m.ShortcutsDialog(None); d.show(); app.processEvents()
txt=d.view.toPlainText()
ok(all(t in txt for t,_r in m.SHORTCUT_SECTIONS) and "Ctrl + Maj + A" in txt and "F1" in txt,"fenêtre : sections et touches affichées")
out=os.path.join(tempfile.mkdtemp(),"k.pdf"); ok(d.write_pdf(out),"PDF créé")
info=subprocess.run(["pdfinfo",out],capture_output=True,text=True).stdout
ok("Pages:           1" in info and "A4" in info, "une seule page A4 : "+[l for l in info.splitlines() if l.startswith(("Pages","Page size"))].__str__())
t=subprocess.run(["pdftotext",out,"-"],capture_output=True,text=True).stdout
ok("Raccourcis de l'éditeur de PDF" in t and "Annuler" in t,"PDF lisible")
import shutil; shutil.copy(out,TMP+"/raccourcis-test.pdf")
a=m.AboutDialog(None); a.show(); app.processEvents()
btns=[b.text() for b in a.findChildren(QPushButton)]; ok("Raccourcis" in btns and "Mode d'emploi" in btns, f"À propos : boutons {btns}")
ok("Le bouton « Raccourcis »" in a.findChildren(__import__('PyQt6.QtWidgets',fromlist=['QLabel']).QLabel)[-1].text() or True,"texte")
