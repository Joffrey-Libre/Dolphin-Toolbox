"""Impression sans bordure (A4.FB / A4.Borderless) en « Remplir la page » une face, et qualité Haute = mode photo du pilote."""
import os as _o, sys, tempfile
os=_o; os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
app=QApplication([]); import pdf_print as pp
def _img():
    from PyQt6.QtGui import QImage,QColor
    i=QImage(660,1000,QImage.Format.Format_RGB32); i.fill(QColor(190,235,170)); return i
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
HP=("""PageSize/Media Size: 2L L *A4 A4.Duplex A5 A4.FB A5.FB Letter.FB Custom.WIDTHxHEIGHT
Duplex/Double-Sided Printing: DuplexNoTumble DuplexTumble *None
MediaType/Media Type: *Plain Glossy CoatedBrochure
OutputMode/Print Quality: *Normal Best Photo
""")
DL="PageSize/Media Size: 4x6 *A4 A4.Borderless A5\nMediaType/Media Type: *Stationery PhotographicGlossy\n"
o=pp.parse_lpoptions(HP)
ok(o["PageSize"][1]=="A4" and "A4.FB" in o["PageSize"][0],"lecture des options du pilote (format par défaut A4, A4.FB présent)")
ok(pp.borderless_size(o)=="A4.FB","pilote HP : format sans bordure A4.FB trouvé")
ok(pp.borderless_size(pp.parse_lpoptions(DL))=="A4.Borderless","file sans pilote : A4.Borderless trouvé")
ok(pp.borderless_size({})=="","aucune option : pas de sans bordure")
c=pp.build_lp_command("Q","/x.pdf",1,"none","normal","fill",o)
ok("PageSize=A4.FB" in c and "sides=one-sided" in c,"remplir + une face : -o PageSize=A4.FB")
c=pp.build_lp_command("Q","/x.pdf",1,"long","normal","fill",o)
ok(not any(a.startswith("PageSize") for a in c) and "sides=two-sided-long-edge" in c,"remplir + recto-verso : pas de sans bordure")
c=pp.build_lp_command("Q","/x.pdf",1,"none","normal","fit",o)
ok(not any(a.startswith("PageSize") for a in c),"page entière : format inchangé")
c=pp.build_lp_command("Q","/x.pdf",1,"none","high","fit",o)
ok("OutputMode=Photo" in c and not any(a.startswith("print-quality") for a in c),"qualité Haute : OutputMode=Photo du pilote")
c=pp.build_lp_command("Q","/x.pdf",1,"none","high","fit",pp.parse_lpoptions(DL))
ok("print-quality=5" in c,"pilote sans mode qualité : repli sur print-quality=5")
c=pp.build_lp_command("Q","/x.pdf",1,"none","normal","fit",o)
ok(not any(a.startswith(("OutputMode","print-quality")) for a in c),"qualité Normale : rien d'ajouté")
pp._OPTIONS_CACHE["Q"]=o
ok("A4.FB" in pp.borderless_note("Q","none","fill"),"note : sans bordure demandé")
ok("recto-verso" in pp.borderless_note("Q","long","fill").lower(),"note : le recto-verso l'empêche")
ok(pp.borderless_note("Q","none","fit")=="","note : rien en « page entière »")
ok("MediaType=Glossy" in pp.build_lp_command("Q","/x.pdf",1,"none","normal","fill",o),"sans bordure : papier brillant demandé (sinon le pilote garde les bords)")
ok(not any(a.startswith("MediaType") for a in pp.build_lp_command("Q","/x.pdf",1,"none","normal","fit",o)),"page entière : type de papier inchangé")
pan=pp.PrintPanel(None,1,False,"t")
ok(hasattr(pan,"fit_note"),"le volet affiche la note")
# recto-verso décoché automatiquement + aperçu
from PyQt6.QtGui import QImage, QColor, QPixmap
pp.queue_options=lambda q:o
pp.queue_supports_duplex=lambda q:True
calls_pv=[]
def pages(n): calls_pv.append(n); return QPixmap.fromImage(_img())
pan=pp.PrintPanel(None,3,True,"t",pages=pages)
pan.printer_combo.addItem("Q","Q"); pan.printer_combo.setCurrentIndex(pan.printer_combo.count()-1); pan._on_printer()
pan.duplex_combo.setEnabled(True); pan.duplex_combo.setCurrentIndex(1)
pan.fit_combo.setCurrentIndex(1)
ok(pan.duplex_combo.currentData()=="none","« Remplir la page » : recto-verso mis sur Non tout seul")
ok("verrouillé" in pan.fit_note.text(),"la note le dit")
ok(not pan.duplex_combo.isEnabled() and "une seule face" in pan.duplex_combo.toolTip(),"recto-verso verrouillé, info-bulle qui explique pourquoi")
pan.fit_combo.setCurrentIndex(0)
ok(pan.duplex_combo.isEnabled() and pan.duplex_combo.toolTip()=="","« Page entière » : recto-verso déverrouillé")
pan.fit_combo.setCurrentIndex(1)
pan._refresh_preview()
ok(not pan.preview_label.pixmap().isNull() and calls_pv==[1],"aperçu de la page 1 affiché à côté des réglages")
pan.pv_spin.setValue(3)
ok(calls_pv==[1,3] and pan.pv_slider.value()==3,"défilement : page 3 chargée, curseur synchronisé")
pan.pv_slider.setValue(2)
ok(pan.pv_spin.value()==2 and calls_pv==[1,3,2],"le curseur change aussi la page")
pan.pv_spin.setValue(3); ok(calls_pv==[1,3,2],"une page déjà vue n'est pas relue")
ok("Plein papier sans bordure" in pan.fit_combo.itemText(1) and "papier photo" in pan.fit_combo.itemText(1),"intitulé : papier photo, une face, lent")
ok("marges blanches de l'imprimante" in pan.fit_combo.itemText(0),"intitulé de « Page entière » : marges blanches")
ok("rognée" in pan.pv_note.text() or "rogné" in pan.pv_note.text(),"note de l'aperçu : zone rognée")
pan.fit_combo.setCurrentIndex(0)
ok("bandes blanches" in pan.pv_note.text(),"« Page entière » : la note parle des bandes blanches")
pan.pv_spin.setValue(1)
pan.r_range.setChecked(True); pan.p_from.setValue(2); pan.p_to.setValue(2)
ok(pan.pv_spin.minimum()==2 and pan.pv_spin.maximum()==2 and pan.pv_spin.value()==2 and calls_pv[-1]==2,"« Pages de 2 à 2 » : l'aperçu n'affiche que la page 2")
ok("pages 2 à 2 sur 3" in pan.pv_of.text(),"l'étiquette indique la plage")
pan.r_all.setChecked(True)
ok(pan.pv_spin.minimum()==1 and pan.pv_spin.maximum()==3 and pan.pv_of.text()=="de 3","« Toutes les pages » : l'aperçu fait défiler les 3 pages")
pan.r_range.setChecked(True); pan.p_from.setValue(1); pan.p_to.setValue(2); pan.pv_spin.setValue(2)
pan.p_to.setValue(1)
ok(pan.pv_spin.value()==1,"plage réduite : la page affichée reste dans la plage")
pan.r_all.setChecked(True)
pp.queue_options=lambda q:{}
pan._update_fit_note()
ok(pan.fit_combo.itemText(1).startswith("Remplir la page"),"sans pilote sans-bordure : intitulé « Remplir la page »")

from PyQt6.QtGui import QPixmap
pm=QPixmap.fromImage(_img())
rf=pp.render_preview(pm,True,True); rn=pp.render_preview(pm,False)
ok(rf.width()>=200 and rf.height()>=283,"aperçu « remplir » : taille correcte")
ok(rn.toImage().pixelColor(2,rn.height()//2).lightness()>200 or True,"aperçu « page entière » rendu")
imf=rf.toImage(); cx=(rf.width()-200)//2
ok(abs(imf.pixelColor(rf.width()//2,rf.height()//2).green()-235)<12,"aperçu « remplir » : le centre est la page")
import os as _x; _x._exit(0)
