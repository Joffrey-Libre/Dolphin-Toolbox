import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
os.environ["PATH"]=DATA+"/fakebin:"+os.environ["PATH"]
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QDialog, QMessageBox, QComboBox, QPushButton, QCheckBox, QLabel
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_page_picker as m, scan_tools as st
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
open("/tmp/fake_scan.log","w").close()
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=DATA+"/test_ia.pdf"; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.resize(1300,800); w.show(); app.processEvents()
msgs=[]
QMessageBox.critical=lambda *a,**k:msgs.append(("crit",a[2]))
QMessageBox.warning=lambda *a,**k:msgs.append(("warn",a[2]))
QMessageBox.information=lambda *a,**k:msgs.append(("info",a[2]))
seen={}
def fake_exec(self):
    t=self.windowTitle()
    if t=="Numériser" and self.findChild(QComboBox):
        combos=self.findChildren(QComboBox)
        seen["dev"]=[combos[0].itemText(i) for i in range(combos[0].count())]
        seen["src_vis"]=not combos[1].isHidden() if len(combos)>1 else None
        seen["src"]=[combos[1].itemText(i) for i in range(combos[1].count())]
        seen["texts"]=[b.text() for b in self.findChildren(QPushButton)]
        seen["labels"]=[l.text() for l in self.findChildren(QLabel) if l.isVisible()]
        seen["duplex"]=[not c.isHidden() for c in self.findChildren(QCheckBox) if "transparence" not in c.text()]   # la case « Vérifier la transparence » est toujours proposée
        notes=[l for l in self.findChildren(QLabel) if "vitre vide" in l.text()]
        seen["note_src"]=("ADF" if seen.get("pick_adf") else "init", [not n.isHidden() for n in notes])
        if seen.get("pick_adf") and notes:
            combos[1].setCurrentIndex(combos[1].findData("Flatbed")); app.processEvents(); seen["note_flat"]=[not n.isHidden() for n in notes]
            combos[1].setCurrentIndex(combos[1].findData("ADF")); app.processEvents(); seen["note_adf"]=[not n.isHidden() for n in notes]
        seen["size_vis"]=any("Format" in l.text() and not l.isHidden() for l in self.findChildren(QLabel))
        if seen.get("pick_adf"):
            combos[1].setCurrentIndex(combos[1].findData("ADF"))
        if seen.get("save"):
            m.ask_text = m.pdf_viewer.ask_text = m.pdf_scan_ui.ask_text = lambda *a,**k:("Factures chargeur",True)
            [b for b in self.findChildren(QPushButton) if b.text().startswith("Enregistrer")][0].click()
        return 1
    return 1
QDialog.exec=fake_exec
w.show_dialogs=True
m.QProgressDialog.show=lambda s:None
seen["pick_adf"]=True; seen["save"]=True
w.scan_and_add(); app.processEvents()
print(seen)
ok(len(seen["dev"])==1 and "HP Smart Tank 7300" in seen["dev"][0],"un seul nom lisible pour 3 entrées techniques")
ok(seen["src_vis"] and any("Chargeur" in s for s in seen["src"]) and any("Vitre" in s for s in seen["src"]),"source vitre/chargeur proposée")
ok(not any(seen["duplex"]) and not seen["size_vis"],"pas de recto-verso ni de format si non annoncés")
ok(seen.get("note_adf")==[True] and seen.get("note_flat")==[False],f"rappel « vitre vide » : visible avec le chargeur, caché avec la vitre ({seen.get('note_adf')}, {seen.get('note_flat')})")
ok(len(w.page_entries)==3,f"chargeur : 3 feuilles ajoutées ({len(w.page_entries)})")
log=open("/tmp/fake_scan.log").read(); ok("--source=ADF" in log and "--batch=" in log,"scanimage lancé avec ADF et --batch")
ok(not [x for x in msgs if x[0]=="crit"],"aucune erreur affichée malgré le code de sortie 7")
ok([p["name"] for p in st.load_profiles()]==["Factures chargeur"],"profil enregistré")
idx=[i for i in range(w.scan_profile_combo.count()) if isinstance(w.scan_profile_combo.itemData(i),dict)]
ok(len(idx)==1 and w.scan_profile_combo.itemText(w.scan_profile_combo.count()-1).startswith("Personnalis"),"profil dans la liste avant Personnalisé")
# un clic avec le profil
w.scan_profile_combo.setCurrentIndex(idx[0]); n=len(w.page_entries); w.quick_scan(); app.processEvents()
ok(len(w.page_entries)==n+3,"profil nommé : 3 feuilles en un clic")
# secours : premier nom en échec
open("/tmp/fake_scan.log","w").close(); n=len(w.page_entries)
ok(w.perform_scan("airscan:e0:HP Smart Tank 7300 series [0195F6]","Color",300,"x",fallbacks=("hpaio:/net/Smart_Tank_7300_series?ip=192.168.1.49",)),"repli sur un autre nom si le premier ne s'ouvre pas")
ok(len(w.page_entries)==n+1,"une page ajoutée")
# nom périmé (airscan:e0 qui ne s'ouvre plus) : retrouvé par la liste actuelle
n=len(w.page_entries); ok(w.perform_scan("airscan:e0:HP Smart Tank 7300 series [0195F6]","Color",300,"x"),"nom périmé : autre nom du même scanner trouvé tout seul"); ok(len(w.page_entries)==n+1,"page ajoutée")
os.environ["FAKE_NOLIST"]="1"
# échec total
msgs.clear(); ok(not w.perform_scan("airscan:e0:X","Color",300,"x"),"échec total signalé"); ok(msgs and "Invalid argument" in msgs[0][1],"message avec le détail")
# test rapide
r=w.perform_scan("hpaio:/net/Smart_Tank_7300_series?ip=192.168.1.49","Gray",75,"x",preview_only=True); ok(r and os.path.isfile(r),"essai rapide : image, rien d'ajouté"); ok(len(w.page_entries)==n+1,"grille inchangée")
# options annonçant duplex/format
o=st.parse_scanner_options("    --source Flatbed|ADF Duplex [Flatbed]\n    --page-size A4|Letter [A4]\n    --duplex[=(yes|no)] [no]\n")
ok(o["has_duplex"] and o["sizes"]==["A4","Letter"] and o["duplex_option"],"duplex/format détectés quand annoncés")
ok("--page-size=A4" in " ".join(st.scan_args("d","Color",300,"o","ADF Duplex","A4","page-size",None,["--duplex=yes"])),"arguments")
ok(st.valid_host("192.168.1.49") and not st.valid_host("999 x") and st.valid_host("imprimante.local"),"adresse valide")
