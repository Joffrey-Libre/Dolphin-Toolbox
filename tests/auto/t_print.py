import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data"); TMP=_t.gettempdir()
import os, sys, tempfile, subprocess, json
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
SC=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"); sys.path.insert(0,SC)
from PyQt6.QtWidgets import QApplication, QDialog, QMessageBox
from PyQt6.QtGui import QPixmap, QColor, QImage
from PyQt6.QtPrintSupport import QPrinter
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_print as P
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
LPSTAT="""device for Imprimer_en_PDF_(Boite_a_outils_Dolphin): cups-pdf:/
device for Smart_Tank_7300-HP: hp:/net/Smart_Tank_7300_series?ip=192.168.1.23
device for Smart_Tank_7300-USB: hp:/usb/Smart_Tank_7300_series?serial=CN1B1370KQ
"""
AVAHI=('=;enp6s0;IPv4;HP Smart Tank 7300 series [0195F6];_ipp._tcp;local;HPE070EA0195F6.local;192.168.1.49;631;"Fax=F" "Scan=T" "Duplex=T" "Color=T" "ty=HP Smart Tank 7300 series" "UUID=93a5"\n'
       '=;enp6s0;IPv6;HP Smart Tank 7300 series [0195F6];_ipp._tcp;local;HPE070EA0195F6.local;fe80::1;631;"Duplex=T"\n'
       '=;lo;IPv4;HP Smart Tank 7300 series [0195F6] (USB);_ipp._tcp;local;fedora.local;127.0.0.1;60000;"usb_SER=CN1B1370KQ"\n')
orig_run=P._run
P._run=lambda cmd,timeout=6:(0,LPSTAT) if cmd[:2]==["lpstat","-v"] else (0,"Duplex/Double-Sided Printing: DuplexNoTumble DuplexTumble *None\n") if cmd[:1]==["lpoptions"] and "Smart_Tank_7300-HP" in cmd else (0,"PageSize/Media Size: *A4\n") if cmd[:1]==["lpoptions"] else orig_run(cmd,timeout)
q=P.real_queues(); ok(set(q)=={"Imprimer_en_PDF_(Boite_a_outils_Dolphin)","Smart_Tank_7300-HP","Smart_Tank_7300-USB"},"files installées lues")
ok(P.friendly_name("Smart_Tank_7300-HP",q["Smart_Tank_7300-HP"])=="Smart Tank 7300 — réseau","nom lisible réseau")
ok(P.friendly_name("Smart_Tank_7300-USB",q["Smart_Tank_7300-USB"])=="Smart Tank 7300 — USB","nom lisible USB")
ok("fichier PDF" in P.friendly_name("Imprimer_en_PDF_(Boite_a_outils_Dolphin)","cups-pdf:/"),"nom lisible PDF")
ok(P.uri_host(q["Smart_Tank_7300-HP"])=="192.168.1.23" and P.uri_host("ipp://imp.local:631/ipp/print")=="imp.local","adresse de la file")
ok(P.queue_supports_duplex("Smart_Tank_7300-HP") and not P.queue_supports_duplex("autre"),"recto-verso détecté")
d=P.parse_avahi(AVAHI); ok(len(d)==3 and d[0]["address"]=="192.168.1.49" and d[0]["txt"].get("Duplex")=="T","avahi lu")
ip,why=P.find_new_address(q["Smart_Tank_7300-HP"],d); ok(ip=="192.168.1.49","nouvelle adresse retrouvée par le modèle")
d2=d+[dict(d[0],address="192.168.1.77")]; ok(P.find_new_address(q["Smart_Tank_7300-HP"],d2)==("","plusieurs"),"deux imprimantes : on ne touche à rien")
ok(P.find_new_address(q["Smart_Tank_7300-HP"],[d[1],d[2]])==("","aucune"),"aucune imprimante trouvée")
ok(P.find_new_address("ipp://x/ipp/print",d)==("","autre"),"file non-HP : non concernée")
ok(P.new_uri(q["Smart_Tank_7300-HP"],"192.168.1.49")=="hp:/net/Smart_Tank_7300_series?ip=192.168.1.49","nouvelle adresse de file")
# couleurs
ok(P.color_args("none")==[] and "-modulate" in P.color_args("medium"),"niveaux")
t=tempfile.mkdtemp(); src=os.path.join(t,"a.png"); im=QImage(50,50,QImage.Format.Format_RGB32); im.fill(QColor(205,229,208)); im.save(src)
res={}
for lv in ("light","medium","strong"):
    dst=os.path.join(t,lv+".png"); ok(P.apply_color(src,dst,lv),f"correction {lv}")
    c=QImage(dst).pixelColor(10,10); res[lv]=(c.red(),c.green(),c.blue())
print("   vert de fond 205,229,208 ->",res)
ok(res["light"][2]>208 and res["strong"][2]>res["medium"][2]>res["light"][2],"le bleu monte avec le niveau")
ok(not P.apply_color(src,os.path.join(t,"n.png"),"none"),"Aucune : image inchangée")
tp=os.path.join(t,"essai.png"); out=P.make_test_page(tp); ok(out and QImage(tp).width()==1240,"page d'essai créée")
import shutil; shutil.copy(tp,TMP+"/essai-couleurs.png")
# panneau
P.PrintPanel._qt_names=lambda self:["HP_Smart_Tank_7300_series_0195F6","HP_Smart_Tank_7300_series_0195F6_USB","Imprimer_en_PDF_(Boite_a_outils_Dolphin)","Smart_Tank_7300-HP","Smart_Tank_7300-USB"]
P.probe_host=lambda h,*a,**k: h!="192.168.1.23"
P.discover_printers=lambda timeout=8:d
calls=[]; P.run_privileged=lambda args,timeout=120:(calls.append(args) or (0,""))
shown=[]; 
class FakeBox(QMessageBox): pass
QMessageBox.exec=lambda self:shown.append(self.text()) or 0
QMessageBox.clickedButton=lambda self:None
QMessageBox.information=staticmethod(lambda *a,**k:shown.append(a[2])); QMessageBox.warning=staticmethod(lambda *a,**k:shown.append(a[2]))
p=P.PrintPanel(None,3,True,"Imprimer"); p.show(); app.processEvents()
items=[p.printer_combo.itemText(i) for i in range(p.printer_combo.count())]
ok(len(items)==3 and "Smart Tank 7300 — réseau" in items, f"liste : {items}")
p.show_auto.setChecked(True); ok(p.printer_combo.count()==5,"doublons automatiques affichés sur demande"); p.show_auto.setChecked(False)
p.printer_combo.setCurrentIndex(p.printer_combo.findData("Smart_Tank_7300-HP")); p.duplex_combo.setCurrentIndex(1)
ok(p.duplex_combo.isEnabled() and p.duplex_combo.currentData()=="long","recto-verso disponible sur la file HP")
p.refresh(); app.processEvents()
ok(p.fix_box.isVisibleTo(p) and "192.168.1.49" in p.fix_box.text(), "adresse changée : proposition affichée")
ok(not calls,"rien n'est modifié sans clic")
p.apply_fix()
ok(calls and calls[0]==["lpadmin","-p","Smart_Tank_7300-HP","-v","hp:/net/Smart_Tank_7300_series?ip=192.168.1.49"], f"commande lpadmin : {calls[:1]}")
ok(os.path.isfile(P.ADDR_BACKUP_FILE) and json.load(open(P.ADDR_BACKUP_FILE))["uri"].endswith("ip=192.168.1.23"),"ancienne adresse gardée")
ok(P.undo_queue_address()[0] and calls[-1][-1].endswith("ip=192.168.1.23"),"annulation : ancienne adresse remise")
# PDF virtuel / USB
p.printer_combo.setCurrentIndex(p.printer_combo.findData("Smart_Tank_7300-USB")); p.check_printer(False)
ok("USB" in p.status.text() and not p.duplex_combo.isEnabled(),"USB : état affiché, pas de recto-verso sans option")
# réglages et mémoire
p.printer_combo.setCurrentIndex(p.printer_combo.findData("Smart_Tank_7300-HP")); p.duplex_combo.setCurrentIndex(2); p.color_combo.setCurrentIndex(2)
p.r_range.setChecked(True); p.p_from.setValue(3); p.p_to.setValue(2); p.copies.setValue(2)
r=p.settings(); ok(r["printer"]=="Smart_Tank_7300-HP" and r["duplex"]=="short" and r["level"]=="medium" and (r["first"],r["last"])==(2,3) and r["copies"]==2,f"réglages : {r}")
p.accept(); pr=P.load_prefs(); ok(pr["printer"]=="Smart_Tank_7300-HP" and pr["color"]["Smart_Tank_7300-HP"]=="medium","réglages mémorisés par imprimante")
p2=P.PrintPanel(None,1,False); p2.show(); ok(p2.current_queue()=="Smart_Tank_7300-HP" and p2.color_combo.currentData()=="medium" and p2.duplex_combo.currentData()=="short","réouverture : mêmes réglages")
ok(not p2.r_all.isVisibleTo(p2),"une seule page : pas de choix de pages")
# problème de groupe du fichier
P.probe_host=lambda h,*a,**k: True
P.ppd_group_problem=lambda q:"/etc/cups/ppd/%s.ppd"%q
p3=P.PrintPanel(None,1,False); p3.show(); p3.check_printer(False); ok(p3.fix_box.isVisibleTo(p3) and p3.btn_fix.text()=="Réparer","fichier .ppd au mauvais groupe : réparation proposée")
calls.clear(); p3.apply_fix(); ok(calls[0][:2]==["chgrp","lp"],f"réparation : {calls[0] if calls else None}")
