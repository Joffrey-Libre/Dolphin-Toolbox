"""Bouton « Courriel » : PDF des pages cochées dans le dossier de travail, puis xdg-email avec ce PDF en pièce jointe."""
import os as _o, tempfile as _t; DATA=_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"data")
import os, sys, tempfile, subprocess
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication, QMessageBox
app=QApplication([]); import pdf_page_picker as m
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
src=_t.mkdtemp(); pdf=os.path.join(src,"Facture mutuelle.pdf"); import shutil; shutil.copy(DATA+"/test_ia.pdf",pdf)
before=sorted(os.listdir(src))
w=m.PdfPagePickerWindow(None,[]); w.pdf_path=pdf; w.work_dir_obj=tempfile.TemporaryDirectory(); w.build_ui(); w.show(); app.processEvents()
from PyQt6.QtTest import QTest
w.import_paths([pdf]); QTest.qWait(6000)
for c in w.cards.values(): c.checkbox.setChecked(True)
ok(w.get_visible_order() and w.mail_btn.isEnabled(),"bouton Courriel actif quand des pages sont cochées")
calls=[]
class P:
    def __init__(self,args,**k): calls.append(args)
import subprocess as _sp; _real=_sp.Popen
m.subprocess=__import__("pdf_envoi").subprocess=type('S',(),{'Popen':P,'run':staticmethod(_sp.run),'DEVNULL':_sp.DEVNULL,'PIPE':_sp.PIPE,'STDOUT':_sp.STDOUT,'TimeoutExpired':_sp.TimeoutExpired,'CalledProcessError':_sp.CalledProcessError,'SubprocessError':_sp.SubprocessError,'check_output':staticmethod(_sp.check_output),'call':staticmethod(_sp.call)})
m.shutil.which=lambda n: "/usr/bin/xdg-email" if n=="xdg-email" else None
w.send_by_mail(); app.processEvents()
ok(len(calls)==1 and calls[0][0].endswith("xdg-email"),"xdg-email lancé une seule fois")
att=calls[0][calls[0].index("--attach")+1] if calls and "--attach" in calls[0] else ""
ok(os.path.isfile(att) and att.startswith(w.work_dir_obj.name),"pièce jointe dans le dossier de travail")
ok(os.path.basename(att)=="Facture mutuelle.pdf","la pièce jointe garde le nom du document")
n=int(subprocess.run(["qpdf","--show-npages",att],capture_output=True,text=True).stdout or 0)
ok(n==len(w.get_visible_order()),f"autant de pages que de pages cochées ({n})")
ok(sorted(os.listdir(src))==before,"aucun fichier créé à côté de l'original")
# gros PDF : seuil abaissé pour le test (le vrai est 5 Mo)
from PyQt6.QtWidgets import QMessageBox as QB
m.PdfPagePickerWindow.MAIL_COMPRESS_OVER=1000
choice={"v":"Compresser"}; QB.exec=lambda self:0
QB.clickedButton=lambda self:[b for b in self.buttons() if b.text().startswith(choice["v"])][0]
QB.information=staticmethod(lambda *a,**k:shown.append(a[2]) or 0)
shown=[]; calls.clear(); m.shutil.which=lambda n:"/usr/bin/xdg-email" if n=="xdg-email" else None
w.send_by_mail(); att=calls[0][calls[0].index("--attach")+1]
ok(len(calls)==1 and any("Compression" in x or "rien gagné" in x for x in shown),f"gros PDF, « Compresser » : message de gain puis messagerie ({shown})")
calls.clear(); shown.clear(); choice["v"]="Joindre"; w.send_by_mail()
ok(len(calls)==1 and not shown,"« Joindre tel quel » : messagerie ouverte sans compression")
calls.clear(); choice["v"]="Annuler"; w.send_by_mail()
ok(calls==[],"« Annuler » : rien n'est ouvert")
m.PdfPagePickerWindow.MAIL_COMPRESS_OVER=5*1024*1024; calls.clear(); w.send_by_mail()
ok(len(calls)==1,"petit PDF : aucune question, messagerie ouverte directement")
# pas de xdg-email : message avec le chemin, pas de plantage
shown=[]; QMessageBox.warning=staticmethod(lambda *a,**k:shown.append(a[2]))
m.shutil.which=lambda n:None
w.send_by_mail(); ok(len(shown)==1 and "Facture mutuelle.pdf" in shown[0],"sans xdg-email : message avec l'emplacement du PDF")
sys.stdout.flush(); os._exit(0)
