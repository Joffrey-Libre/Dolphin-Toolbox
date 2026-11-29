import os as _o, tempfile as _t
# Droits d'un seul élément (clic droit) : refus des chemins sensibles, commande ciblée sans shell, récursif séparé.
import os, sys, stat, pwd, grp, getpass
os.environ["QT_QPA_PLATFORM"]="offscreen"
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
import file_rights as fr
d=_t.mkdtemp()
# --- contrôle de la cible
for p,t in (("/","racine"),("/etc","/etc"),("/usr","/usr"),("/home","/home"),(os.path.expanduser("~"),"dossier personnel"),("/etc/passwd","un élément directement sous /etc ? non : seulement /etc lui-même")):
    r,m=fr.controle_cible(p)
    if p=="/etc/passwd": ok(r,"un fichier à l'intérieur de /etc reste permis (à l'utilisateur de savoir)")
    else: ok(not r and m,f"refusé : {t}")
ok(not fr.controle_cible(f"{d}/absent")[0],"élément absent refusé")
open(f"{d}/f","w").write("x"); os.symlink(f"{d}/f",f"{d}/lien")
r,m=fr.controle_cible(f"{d}/lien"); ok(not r and "lien symbolique" in m and f"{d}/f" in m,"lien symbolique refusé, la cible est indiquée")
ok(fr.controle_cible(f"{d}/f")[0],"fichier ordinaire accepté")
# --- lecture
os.chmod(f"{d}/f",0o754); a=fr.lire(f"{d}/f")
ok(a["mode"]==0o754 and not a["dossier"] and a["proprietaire"]==getpass.getuser(),"lecture : droits et propriétaire")
ok(fr.mode_texte(0o754)=="rwxr-xr--" and fr.mode_texte(0o600)=="rw-------","mode_texte")
ok(any(t=="Rendre exécutable" and m==0o755 for t,m,_e in fr.preregles(False,0o644)),"préréglage « exécutable » sur un fichier")
ok(not any(t=="Rendre exécutable" for t,m,_e in fr.preregles(True,0o755)),"pas de préréglage « exécutable » sur un dossier")
# --- commande
moi=pwd.getpwuid(os.getuid()).pw_name; gr=grp.getgrgid(os.getgid()).gr_name
ok(fr.commande(f"{d}/f",0o754,moi,gr,a) is None,"rien à changer : pas de commande")
c=fr.commande(f"{d}/f",0o600,moi,gr,a,elevation=True)
ok(c[0]=="pkexec" and "chmod" in c[3] and "chown" not in c[3],"droits seuls : chmod seul, avec pkexec demandé")
c2=fr.commande(f"{d}/f",0o600,moi,gr,a,elevation=False); ok(c2[0]=="sh" and c2[-1]==f"{d}/f","sans élévation (déjà administrateur) : exécution directe")
for mauvais in (0o1777,-1,"755"):
    try: fr.commande(f"{d}/f",mauvais,moi,gr,a); ok(False,f"mode invalide {mauvais!r} refusé")
    except ValueError: ok(True,f"mode invalide {mauvais!r} refusé")
try: fr.commande(f"{d}/f",0o600,"compte-inexistant-x",gr,a); ok(False,"compte inconnu refusé")
except ValueError: ok(True,"compte inconnu refusé")
# --- exécution réelle (nous sommes administrateur ici, donc sans pkexec), nom piégé
piege=f"{d}/a b; touch pwned `id` $(id) 'q'"; open(piege,"w").write("x"); os.chmod(piege,0o644)
ca=fr.lire(piege); cmd=fr.commande(piege,0o600,moi,gr,ca,elevation=False); r,ann,msg=fr.executer(cmd)
ok(r and stat.S_IMODE(os.stat(piege).st_mode)==0o600,"nom de fichier piégé : droits appliqués")
ok(not os.path.exists(f"{d}/pwned") and not os.path.exists("pwned"),"nom de fichier piégé : rien n'est interprété par un shell")
nom=pwd.getpwnam("nobody") if any(p.pw_name=="nobody" for p in pwd.getpwall()) else None
if nom and os.geteuid()==0:
    ng=next((g.gr_name for g in grp.getgrall() if g.gr_name in ("nobody","nogroup")),gr)
    cmd=fr.commande(f"{d}/f",0o640,"nobody",ng,fr.lire(f"{d}/f"),elevation=False); r,_a,_m=fr.executer(cmd)
    b=fr.lire(f"{d}/f"); ok(r and b["proprietaire"]=="nobody" and b["mode"]==0o640,"changement de propriétaire et de droits en une commande")
# --- récursif : dossiers → mode, fichiers → mode sans exécution ; seul l'élément visé si non récursif
os.makedirs(f"{d}/R/sous"); open(f"{d}/R/a.sh","w").write("#!/bin/sh"); open(f"{d}/R/sous/b.txt","w").write("b")
os.chmod(f"{d}/R/a.sh",0o755); os.chmod(f"{d}/R/sous/b.txt",0o644); os.chmod(f"{d}/R",0o755); os.chmod(f"{d}/R/sous",0o755)
ar=fr.lire(f"{d}/R"); fr.executer(fr.commande(f"{d}/R",0o750,moi,gr,ar,elevation=False))
ok(stat.S_IMODE(os.stat(f"{d}/R").st_mode)==0o750 and stat.S_IMODE(os.stat(f"{d}/R/a.sh").st_mode)==0o755 and stat.S_IMODE(os.stat(f"{d}/R/sous").st_mode)==0o755,"non récursif : seul le dossier visé change")
ar=fr.lire(f"{d}/R"); fr.executer(fr.commande(f"{d}/R",0o750,moi,gr,ar,recursif=True,elevation=False))
ok(stat.S_IMODE(os.stat(f"{d}/R/sous").st_mode)==0o750 and stat.S_IMODE(os.stat(f"{d}/R/a.sh").st_mode)==0o640 and stat.S_IMODE(os.stat(f"{d}/R/sous/b.txt").st_mode)==0o640,"récursif : sous-dossiers 750, fichiers 640 (sans exécution)")
ok(fr.compter(f"{d}/R")==3,"compter : éléments contenus")
# --- exécution : échec et annulation
class F:  
    def __init__(s,rc,err=""): s.returncode=rc; s.stderr=err; s.stdout=""
ok(fr.executer(["pkexec","x"],lambda *a,**k:F(126))[1],"fenêtre de mot de passe fermée = annulé, pas une erreur")
r,ann,msg=fr.executer(["sh","-c","exit 3"],lambda *a,**k:F(1,"chmod: refusé")); ok(not r and not ann and "refusé" in msg,"échec : le message de chmod est rendu")
# --- interface
from PyQt6.QtWidgets import QApplication, QMessageBox, QDialog
# --- avertissement propriétaire (0.13.111)
ok(fr.zone_systeme("/etc/passwd") and fr.zone_systeme("/usr/bin/env") and fr.zone_systeme("/var/log/syslog"),"fichiers sous /etc, /usr, /var : zone système")
ok(not fr.zone_systeme(f"{d}/f") and not fr.zone_systeme("/home/quelquun/doc.txt") and not fr.zone_systeme("/etcetera/x"),"fichier ordinaire : pas de zone système (et /etcetera n'est pas /etc)")
G={"alice"}
def _boom(*a,**k): raise FileNotFoundError(2,"No such file","pkexec")
r=fr.executer(["pkexec","true"],_boom); ok(r[0] is False and r[1] is False and "pkexec" in r[2],"pkexec absent : message clair, pas d'exception")
ok(fr.acces_moi(0o600,"root","root","alice",G)==(False,False),"root + 600 : ni lire ni modifier")
ok(fr.acces_moi(0o644,"root","root","alice",G)==(True,False),"root + 644 : lire seulement")
ok(fr.acces_moi(0o640,"root","alice","alice",G)==(True,False),"groupe à moi en lecture : lire seulement")
ok(fr.acces_moi(0o600,"alice","root","alice",G)==(True,True),"propriétaire moi : tout")
ok(fr.acces_moi(0o644,"root","root","alice",G,True)==(False,False),"dossier root 644 : sans droit d'entrer, rien")
ok(fr.acces_moi(0o755,"root","root","alice",G,True)==(True,False),"dossier root 755 : lire seulement")
ok(fr.perd_acces_ecriture(0o644,"root","root","alice",{"alice"}),"root + 644 : on perd l'écriture")
ok(not fr.perd_acces_ecriture(0o644,"alice","root","alice",{"alice"}),"propriétaire = moi : rien à signaler")
ok(not fr.perd_acces_ecriture(0o664,"root","alice","alice",{"alice"}),"groupe à moi avec écriture : ok")
ok(fr.perd_acces_ecriture(0o664,"root","autre","alice",{"alice"}),"groupe étranger avec écriture : on perd")
ok(not fr.perd_acces_ecriture(0o666,"root","root","alice",set()),"écriture pour tous : ok")
ok(any(t=="Lisible par tous" for t,_m,_e in fr.preregles(False,0o644)),"nouveaux intitulés")
app=QApplication([]); msgs=[]
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QMessageBox
def _clique(nom):
    def f():
        for w in app.topLevelWidgets():
            if isinstance(w,QMessageBox) and w.isVisible():
                for b in w.buttons():
                    if b.text().startswith(nom): b.click(); return
    return f
for nom,att in (("Oui","moi"),("Non","garder"),("Annuler","annuler")):
    QTimer.singleShot(150,_clique(nom)); ok(fr.demander_proprietaire(None,"root",False)==att,f"question propriétaire : {nom} → {att}")

QMessageBox.warning=staticmethod(lambda *a,**k:msgs.append(a[2])); QMessageBox.information=QMessageBox.warning; QMessageBox.critical=QMessageBox.warning
ok(fr.main(["/etc"])==1 and "système" in msgs[-1],"fenêtre : /etc refusé")
ok(fr.main(["a","b"])==1 and "un seul" in msgs[-1].lower(),"fenêtre : plusieurs éléments refusés")
QDialog.exec=lambda self:0
ok(fr.main([f"{d}/f"])==0,"fenêtre : se construit pour un fichier")
ok(fr.main([f"{d}/R"])==0,"fenêtre : se construit pour un dossier")
sys.stdout.flush(); _o._exit(0)
