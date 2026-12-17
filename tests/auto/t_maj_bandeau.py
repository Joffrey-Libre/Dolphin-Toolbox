import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data")
import os, sys, tempfile, time, subprocess
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
os.environ["PATH"]=DATA+"/fakebin3:"+os.environ["PATH"]
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QPushButton, QLabel
app=QApplication([]); import pdf_page_picker as m, miseajour
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
miseajour.CONFIG=tempfile.mkdtemp(); miseajour.FICHIER_ETAT=miseajour.CONFIG+"/maj.json"
# --- règle de réaffichage
ok(miseajour.bandeau_a_afficher("0.13.197"),"bandeau : montré quand rien n'a été fermé")
miseajour.reporter_bandeau("0.13.197")
ok(not miseajour.bandeau_a_afficher("0.13.197"),"bandeau fermé : pas remontré tout de suite")
ok(miseajour.bandeau_a_afficher("0.13.198"),"bandeau : version encore plus récente, remontré aussitôt")
etat=miseajour._etat(); etat["bandeau_ferme"]=time.time()-6*86400; miseajour._ecrire(etat)
ok(not miseajour.bandeau_a_afficher("0.13.197"),"bandeau : 6 jours, toujours silencieux")
etat["bandeau_ferme"]=time.time()-8*86400; miseajour._ecrire(etat)
ok(miseajour.bandeau_a_afficher("0.13.197"),"bandeau : 8 jours, il revient")
# la vérification hebdomadaire ne doit pas effacer la mémoire du bandeau
miseajour.reporter_bandeau("0.13.197"); miseajour.interroger=lambda delai=8:("0.13.197","https://x","notes")
etat=miseajour._etat(); etat["derniere"]=0; miseajour._ecrire(etat)
miseajour.verifier("0.13.100", force=True)
ok(miseajour._etat().get("bandeau_version")=="0.13.197" and not miseajour.bandeau_a_afficher("0.13.197"),"vérification : la fermeture du bandeau est conservée")
# --- fenêtre
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=DATA+"/test_ia.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.show(); app.processEvents()
etat=miseajour._etat(); etat.pop("bandeau_version"); etat.pop("bandeau_ferme"); miseajour._ecrire(etat)
w.show_update_banner("0.13.197"); app.processEvents()
b=w.update_banner; ok(b is not None and b.isVisible() and w._main_layout.indexOf(b)==0,"bandeau affiché tout en haut de la fenêtre")
txt=" ".join(l.text() for l in b.findChildren(QLabel)); ok("0.13.197" in txt and "À propos" in txt and "F1" in txt,"bandeau : version et rappel du chemin « À propos »")
boutons={x.text():x for x in b.findChildren(QPushButton)}; ok(set(boutons)=={"Télécharger" if miseajour.MISE_A_JOUR_APPIMAGE else "Mettre à jour","Plus tard"} and all(x.toolTip() for x in boutons.values()) and b.findChild(QLabel).toolTip(),"bandeau : deux boutons et info-bulles")
boutons["Plus tard"].click(); app.processEvents()
ok(not miseajour.bandeau_a_afficher("0.13.197") and w.update_banner is None,"« Plus tard » : fermé et mémorisé")
w.show_update_banner("0.13.197"); ok(w.update_banner is None,"bandeau fermé : pas réaffiché dans la même semaine")
# --- anglais
r=subprocess.run([sys.executable,"-c","import os,sys;os.environ['DOLPHIN_LANG']='en';sys.path.insert(0,%r);import i18n;i18n._langue='en';print(i18n.tr('Nouvelle version 0.13.197 disponible. Si vous choisissez « Plus tard », elle reste accessible dans « À propos » (F1), bouton « Rechercher une mise à jour ».'))"%(_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"),)],capture_output=True,text=True)
ok("New version 0.13.197 available" in r.stdout and "\"Later\"" in r.stdout,"anglais : bandeau traduit")
