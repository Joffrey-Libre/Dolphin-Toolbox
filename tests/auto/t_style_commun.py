import os as _o, tempfile as _t
# Style commun de la Boîte à outils (repris de l'éditeur de PDF) : thème Automatique / Clair / Sombre partagé, bouton principal,
# encarts lisibles en sombre, aucune couleur de fond claire écrite en dur dans les outils.
import os, sys, re
os.environ["QT_QPA_PLATFORM"]="offscreen"; HOME=_t.mkdtemp(); os.environ["HOME"]=HOME
RACINE=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..")
sys.path.insert(0,_o.path.join(RACINE,"scripts"))
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
from PyQt6.QtWidgets import QApplication, QDialog, QPushButton, QVBoxLayout, QDialogButtonBox, QLabel
from PyQt6.QtGui import QPalette, QColor
import outils_commun as oc
app=QApplication([])
# --- thème mémorisé (même fichier que l'éditeur de PDF)
ok(oc.THEME_FILE.endswith("pdf_editor_theme.txt"),"réglage du thème partagé avec l'éditeur de PDF")
ok(oc.load_theme_mode()=="auto","thème : Automatique par défaut")
oc.logo_boite(app)
ok("QPushButton#primary" in app.styleSheet() and "QGroupBox" in app.styleSheet(),"logo_boite pose le style commun sur toute l'application")
clair=app.palette().color(QPalette.ColorRole.Window).lightness()
# --- sombre : palette et style suivent
oc.save_theme_mode("dark"); oc.demarrer(app)
ok(app.palette().color(QPalette.ColorRole.Window).lightness()<128,"thème Sombre : palette sombre sur toute l'application")
def lum(h):
    c=QColor(h); return 0.2126*c.redF()+0.7152*c.greenF()+0.0722*c.blueF()
sombre=oc.couleurs()
for nom in ("ok","erreur","info","attention","muet"):
    ok(abs(lum(oc.couleur(nom))-lum(sombre["bg"]))>0.3,f"sombre : couleur « {nom} » lisible sur le fond")
ok("background-color" in oc.encart("erreur") and oc.encart("erreur")!=oc.encart("ok"),"encart() : fond teinté, un par genre")
fond=re.search(r"background-color: (#\w+)",oc.encart("info")).group(1)
ok(lum(fond)<0.35,"sombre : le fond d'un encart reste sombre")
oc.save_theme_mode("light"); oc.demarrer(app)
ok(app.palette().color(QPalette.ColorRole.Window).lightness()>200,"thème Clair : palette claire")
fond=re.search(r"background-color: (#\w+)",oc.encart("info")).group(1)
ok(lum(fond)>0.6,"clair : le fond d'un encart reste clair")
for nom in ("ok","erreur","info","attention","muet"):
    ok(abs(lum(oc.couleur(nom))-lum(oc.couleurs()["bg"]))>0.3,f"clair : couleur « {nom} » lisible sur le fond")
oc.save_theme_mode("auto"); oc.demarrer(app)
# --- bouton par défaut d'une boîte de dialogue = bouton principal ; bouton déclaré principal respecté
d=QDialog(); l=QVBoxLayout(d); b1=QPushButton("Valider"); b2=QPushButton("Fermer"); b1.setDefault(True); l.addWidget(b1); l.addWidget(b2)
d.show(); app.processEvents()
ok(b1.objectName()=="primary" and b2.objectName()=="","le bouton par défaut devient le bouton principal")
d2=QDialog(); l=QVBoxLayout(d2); c1=QPushButton("Un"); c2=QPushButton("Deux"); c2.setObjectName("primary"); c1.setDefault(True); l.addWidget(c1); l.addWidget(c2)
d2.show(); app.processEvents()
ok(c1.objectName()=="" and c2.objectName()=="primary","un bouton principal déjà désigné n'est pas remplacé")
# --- changement de thème pendant que la fenêtre est ouverte : le style est recalculé
avant=oc.couleurs()["bg"]
pal=QPalette(app.palette()); pal.setColor(QPalette.ColorRole.Window,QColor("#101820")); pal.setColor(QPalette.ColorRole.Base,QColor("#18222c")); app.setPalette(pal)
app.processEvents()
ok(oc.couleurs()["bg"]=="#101820" and "#101820" in app.styleSheet(),"le thème change pendant que la fenêtre est ouverte : style recalculé")
# --- sélecteur
oc.save_theme_mode("auto"); oc.apply_theme_mode(app,"auto")
s=oc.selecteur_theme(); ok(s.count()==3 and s.currentData()=="auto","sélecteur de thème : trois choix, Automatique d'abord")
s.setCurrentIndex(2); ok(oc.load_theme_mode()=="dark","sélecteur : choix mémorisé")
oc.save_theme_mode("auto"); oc.apply_theme_mode(app,"auto")
# --- statique : plus de fond clair en dur dans les outils, boutons principaux désignés
for f in ("advanced_rename","contact_sheet","find_duplicates","format_dialog","sync_folders","cd_rip","cd_burn","file_rights","file_crypt"):
    s=open(_o.path.join(RACINE,"scripts",f+".py")).read()
    ok(re.search(r"background-color: ?#[0-9a-fA-F]{3,6}",s) is None and "color:#555" not in s and "color: #888" not in s,f"{f} : aucune couleur claire écrite en dur (illisible en sombre)")
    ok('setObjectName("primary")' in s or 'dangerButton' in s,f"{f} : bouton principal (ou d'action sensible) désigné")
ok('setObjectName("primary")' in open(_o.path.join(RACINE,"scripts","html_viewer.py")).read(),"html_viewer : premier bouton = action principale")

# --- les boîtes de message et sélecteurs de fichiers ne sont pas touchés à l'ouverture
from PyQt6.QtWidgets import QMessageBox
mb=QMessageBox(); mb.setText("x"); bm=mb.addButton("Oui",QMessageBox.ButtonRole.AcceptRole); mb.setDefaultButton(bm)
mb.show(); app.processEvents()
ok(bm.objectName()=="","boîte de message : bouton laissé tel quel (le filtre du style ne la touche pas)")
mb.close()
ok(oc.__doc__ and "logo_boite" in oc.__doc__,"outils_commun documenté")
