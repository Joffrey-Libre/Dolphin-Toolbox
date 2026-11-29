import os as _o, tempfile as _t
# Logo « Boîte à outils Dolphin » sur les fenêtres des outils ; info-bulle sur chaque bouton, case et liste des nouveaux outils.
import os, sys, re, shutil, subprocess
os.environ["QT_QPA_PLATFORM"]="offscreen"; HOME=_t.mkdtemp(); os.environ["HOME"]=HOME
RACINE=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..")
sys.path.insert(0,_o.path.join(RACINE,"scripts"))
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
# --- statique : tous les outils appellent le logo après avoir créé l'application
for f in ("advanced_rename","contact_sheet","find_duplicates","format_dialog","sync_folders","html_viewer","file_rights","file_crypt"):
    s=open(_o.path.join(RACINE,"scripts",f+".py")).read()
    ok("from outils_commun import" in s and re.search(r"QApplication\(sys\.argv\)\)?[^\n]*\n\s*logo_boite\(",s) is not None,f"{f} : logo posé juste après la création de l'application")
    if f!="html_viewer": ok("info_bulle(" in s and ".setToolTip(" not in s,f"{f} : info-bulles au style de l'éditeur de PDF (aucune info-bulle brute)")
# --- installeur : icône et .desktop posés
inst=open(_o.path.join(RACINE,"install.sh")).read()
ok("install_logo\nfor fid in" in inst and "outils_commun.py" in inst,"install.sh : logo et éléments communs installés avant les fonctionnalités")
fn=subprocess.run(["awk","/^install_logo\\(\\) \\{/,/^\\}/",_o.path.join(RACINE,"install.sh")],capture_output=True,text=True).stdout
H=_t.mkdtemp(); open("/tmp/fn_logo.sh","w").write(fn)
subprocess.run(["bash","-c",f"INSTALL_HOME={H}; SCRIPT_DIR={_o.path.abspath(RACINE)}; source /tmp/fn_logo.sh; install_logo"])
ok(os.path.isfile(f"{H}/scripts/dolphin/outils_commun.py"),"install_logo : outils_commun.py copié à côté des outils")
ok(os.path.isfile(f"{H}/.local/share/icons/dolphin-scripts-installer.png") and "Icon=" in open(f"{H}/.local/share/applications/dolphin-scripts-installer.desktop").read(),"install_logo : icône et .desktop créés")
# --- fenêtres des nouveaux outils
os.makedirs(f"{HOME}/.local/share/icons"); shutil.copy(_o.path.join(RACINE,"scripts","installer-icon.png"),f"{HOME}/.local/share/icons/dolphin-scripts-installer.png")
from PyQt6.QtWidgets import QApplication, QDialog, QAbstractButton, QComboBox, QSpinBox, QMessageBox
app=QApplication([]); vus=[]
def capte(self): vus.append(self); return QDialog.DialogCode.Rejected
QDialog.exec=capte
QMessageBox.warning=staticmethod(lambda *a,**k:0)
def sans_info_bulle(dlg):
    manque=[]
    for w in dlg.findChildren(QAbstractButton)+dlg.findChildren(QComboBox)+dlg.findChildren(QSpinBox):
        if not w.toolTip().strip(): manque.append((type(w).__name__, getattr(w,"text",lambda:"")()))
        elif "#fff9c4" not in w.styleSheet() or "<table" not in w.toolTip(): manque.append(("style jaune absent",type(w).__name__, getattr(w,"text",lambda:"")()))
    return manque
import file_rights as fr, file_crypt as fc
d=_t.mkdtemp(); open(f"{d}/f","w").write("x"); os.makedirs(f"{d}/D")
for nom,chemin in (("droits fichier",f"{d}/f"),("droits dossier",f"{d}/D")):
    vus.clear(); fr.main([chemin]); dlg=vus[-1]
    ok(not app.windowIcon().isNull() and app.desktopFileName()=="dolphin-scripts-installer",f"{nom} : logo de la boîte à outils sur la fenêtre")
    ok(not sans_info_bulle(dlg),f"{nom} : info-bulle sur chaque bouton, case et liste ({sans_info_bulle(dlg)})")
ok(all("Me donner la propriété" not in b.text() for b in dlg.findChildren(QAbstractButton)) and any(b.text()=="Devenir le propriétaire" for b in dlg.findChildren(QAbstractButton)),"bouton renommé « Devenir le propriétaire »")
GH=_t.mkdtemp(prefix="g",dir="/tmp"); os.chmod(GH,0o700); os.environ["GNUPGHOME"]=GH
vus.clear(); fc.main(["encrypt",f"{d}/f"]); intro=vus[-1]
ok(not sans_info_bulle(intro),f"chiffrement, explication : info-bulles ({sans_info_bulle(intro)})")
fc.marquer_intro_vue(); vus.clear(); fc.main(["encrypt",f"{d}/f"]); dlg=vus[-1]
ok(not sans_info_bulle(dlg),f"chiffrement, fenêtre principale : info-bulle sur chaque élément ({sans_info_bulle(dlg)})")
sys.stdout.flush(); _o._exit(0)
