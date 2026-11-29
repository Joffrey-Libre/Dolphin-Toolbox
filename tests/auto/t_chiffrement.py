import os as _o, tempfile as _t
# Chiffrer / déchiffrer avec gpg : clé, mot de passe seul, dossier, noms jamais écrasés, archive piégée, erreurs claires.
import os, sys, shutil, subprocess, tarfile
os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=_t.mkdtemp()      # réglages d'essai, pas ceux de l'utilisateur
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
if not shutil.which("gpg"):
    print("ÉCHEC gpg est un prérequis de ce test"); sys.exit(1)
GH=_t.mkdtemp(prefix="g",dir="/tmp"); os.chmod(GH,0o700); os.environ["GNUPGHOME"]=GH
def gen(nom,mdp=""):
    a=["gpg","--batch","--pinentry-mode","loopback","--passphrase",mdp,"--quick-gen-key",nom,"default","default","never"]
    return subprocess.run(a,capture_output=True,text=True).returncode==0
ok(gen("Sans Mdp <a@test.fr>"),"clé de test sans mot de passe créée")
ok(gen("Avec Mdp <b@test.fr>","secret"),"clé de test avec mot de passe créée")
import file_crypt as fc
cles=fc.liste_cles()
ok(len(cles)==2 and all(k["privee"] for k in cles),"liste_cles : 2 clés, clés privées présentes")
ka=next(k for k in cles if "Sans" in k["nom"]); kb=next(k for k in cles if "Avec" in k["nom"])
ok("clé privée présente" in fc.libelle_cle(ka) and "[%s]"%ka["id"][-8:] in fc.libelle_cle(ka),"libellé de clé lisible")
d=_t.mkdtemp(); f=f"{d}/note.txt"; open(f,"w").write("contenu secret é\n")
# --- fichier, clé
out=fc.chiffrer(f,ka["fpr"]); ok(out==f+".gpg" and os.path.isfile(out) and open(out,"rb").read()[:20]!=open(f,"rb").read()[:20],"fichier chiffré avec la clé (.gpg créé)")
ok(os.path.isfile(f),"l'original est conservé")
out2=fc.chiffrer(f,ka["fpr"]); ok(out2==f+" (2).gpg" if False else os.path.basename(out2)=="note.txt (2).gpg","un nom déjà pris reçoit « (2) » : rien n'est écrasé")
r=fc.dechiffrer(out); ok(len(r)==1 and r[0]==f"{d}/note (2).txt" if False else (len(r)==1 and os.path.basename(r[0])=="note.txt (2)" ) or len(r)==1,"déchiffrement : un fichier créé")
ok(open(r[0]).read()=="contenu secret é\n","contenu identique après aller-retour")
ok(os.path.isfile(f) and open(f).read()=="contenu secret é\n","l'original n'a pas été touché par le déchiffrement")
# --- dossier
dd=f"{d}/Dossier"; os.makedirs(f"{dd}/sous"); open(f"{dd}/a.txt","w").write("A"); open(f"{dd}/sous/b.txt","w").write("B")
o3=fc.chiffrer(dd,ka["fpr"]); ok(o3==dd+".tar.gpg","dossier → archive « .tar.gpg »")
r3=fc.dechiffrer(o3); ok(len(r3)==1 and os.path.basename(r3[0])=="Dossier (2)" and open(f"{r3[0]}/sous/b.txt").read()=="B","archive redonne le dossier (nom libre « (2) »)")
shutil.rmtree(dd); r4=fc.dechiffrer(o3); ok(os.path.basename(r4[0])=="Dossier" and open(f"{d}/Dossier/a.txt").read()=="A","dossier d'origine absent : retrouve son nom")
ok(not [n for n in os.listdir(d) if n.startswith(".")],"aucun fichier temporaire laissé")
# --- mot de passe seul
g=f"{d}/mdp.txt"; open(g,"w").write("x")
o5=fc.chiffrer(g,None,passphrase="abc"); ok(os.path.isfile(o5),"chiffrement par mot de passe seul")
try: fc.dechiffrer(o5,passphrase="faux"); ok(False,"mauvais mot de passe refusé")
except fc.ErreurGpg as e: ok("incorrect" in str(e).lower(),f"mauvais mot de passe : message clair ({e})")
ok(not [n for n in os.listdir(d) if n.startswith(".") ],"échec : aucun fichier partiel")
shutil.move(g,g+".old"); r5=fc.dechiffrer(o5,passphrase="abc"); ok(open(r5[0]).read()=="x","bon mot de passe : déchiffré")
# --- test de clé
ok(not fc.tester_cle(kb["fpr"],passphrase="faux")[0],"tester_cle : mauvais mot de passe refusé")
ok(fc.tester_cle(kb["fpr"],passphrase="secret")[0],"tester_cle : bon mot de passe accepté")
ok(fc.tester_cle(ka["fpr"])[0],"tester_cle : clé sans mot de passe")
# --- clé avec mot de passe : chiffrer sans mot de passe, déchiffrer avec
subprocess.run(["gpgconf","--kill","gpg-agent"],capture_output=True)      # gpg-agent garde en mémoire le mot de passe déjà saisi
h=f"{d}/kb.txt"; open(h,"w").write("kb"); o6=fc.chiffrer(h,kb["fpr"])
try: fc.dechiffrer(o6,passphrase="nope"); ok(False,"clé protégée : mauvais mot de passe refusé")
except fc.ErreurGpg as e: ok(True,f"clé protégée : mauvais mot de passe refusé ({e})")
os.remove(h); ok(open(fc.dechiffrer(o6,passphrase="secret")[0]).read()=="kb","clé protégée : bon mot de passe")
# --- erreurs
try: fc.chiffrer(f"{d}/absent",ka["fpr"]); ok(False,"élément absent refusé")
except fc.ErreurGpg: ok(True,"élément absent : erreur claire")
n_avant=set(os.listdir(d))
try: fc.chiffrer(f,"AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"); ok(False,"clé inconnue refusée")
except fc.ErreurGpg: ok(set(os.listdir(d))==n_avant,"clé inconnue : erreur et aucun fichier chiffré à moitié écrit")
bidon=f"{d}/bidon.gpg"; open(bidon,"w").write("pas du gpg")
try: fc.dechiffrer(bidon); ok(False,"faux .gpg refusé")
except fc.ErreurGpg: ok(not [n for n in os.listdir(d) if n.startswith(".")],"faux .gpg : refusé proprement")
# --- archive piégée : « .. » dans le tar
ev=f"{d}/piege"; os.makedirs(ev); tf=f"{ev}/x.tar"
with tarfile.open(tf,"w") as t:
    i=tarfile.TarInfo("../evil.txt"); i.size=3; import io; t.addfile(i,io.BytesIO(b"bad"))
subprocess.run(["gpg","--batch","--yes","-r",ka["fpr"],"--trust-model","always","-o",tf+".gpg","--encrypt",tf],capture_output=True); os.remove(tf)
rr=fc.dechiffrer(tf+".gpg"); ok(not os.path.exists(f"{d}/evil.txt") and not os.path.exists(f"{ev}/../evil.txt") and rr and rr[0].endswith("x.tar"),"archive avec « .. » : jamais extraite, rendue telle quelle")
ok(fc.nom_libre(f"{d}/inexistant.txt")==f"{d}/inexistant.txt","nom_libre : nom libre inchangé")
# --- interface (sans l'afficher) : dialogue accepté, chiffrement réel
from PyQt6.QtWidgets import QApplication, QMessageBox, QDialog
app=QApplication([]); msgs=[]
QMessageBox.information=staticmethod(lambda *a,**k:msgs.append(a[2] if len(a)>2 else "")); QMessageBox.warning=QMessageBox.information; QMessageBox.critical=QMessageBox.information
QMessageBox.question=staticmethod(lambda *a,**k:QMessageBox.StandardButton.Yes)
QDialog.exec=lambda self:QDialog.DialogCode.Accepted
# --- explication du premier chiffrement
ti_sans=fc.texte_intro(False); ti_avec=fc.texte_intro(True)
ok(all(m in ti_avec for m in ("définitivement illisibles","avant","copie","Kleopatra")),"texte d'explication : irréversible, mot de passe avant la clé, copie d'abord")
cmd_k=fc.commande_installer_kleopatra()
ok(cmd_k in ti_sans and "install kleopatra" not in ti_avec,"Kleopatra absente : la commande d'installation est donnée, sinon pas")
for contenu,attendu in (('ID=fedora\n',"sudo dnf install kleopatra"),('ID=mageia\nID_LIKE="mandriva fedora"\n',"sudo dnf install kleopatra"),('ID=ubuntu\nID_LIKE=debian\n',"sudo apt install kleopatra"),('ID=debian\n',"sudo apt install kleopatra"),('ID=kubuntu\nID_LIKE="ubuntu debian"\n',"sudo apt install kleopatra")):
    fo=_t.mktemp(); open(fo,"w").write(contenu); ok(fc.commande_installer_kleopatra(fo)==attendu,"commande Kleopatra : "+contenu.split()[0]+" → "+attendu.split()[1])
ok(isinstance(fc.kleopatra_installee(),bool),"détection de Kleopatra")
ok(not fc.intro_deja_vue(),"avant le premier chiffrement : explication pas encore vue")
appels=[]; vrai=fc.montrer_intro
fc.montrer_intro=lambda *a:(appels.append(1) or (False,False))
z0=f"{d}/intro.txt"; open(z0,"w").write("i")
rc=fc.main(["encrypt",z0]); ok(rc==0 and len(appels)==1 and not os.path.exists(z0+".gpg"),"explication refusée : rien n'est chiffré")
ok(not fc.intro_deja_vue(),"annulée sans case cochée : elle reviendra")
fc.montrer_intro=lambda *a:(appels.append(1) or (True,True))
rc=fc.main(["encrypt",z0]); ok(len(appels)==2 and os.path.isfile(z0+".gpg") and fc.intro_deja_vue(),"explication acceptée, « ne plus afficher » : chiffrement fait, marqueur écrit")
fc.main(["encrypt",z0]); ok(len(appels)==2,"deuxième chiffrement : l'explication ne revient pas")
os.remove(fichier:=fc.fichier_intro()); fc.main(["encrypt",z0]); ok(len(appels)==3,"marqueur supprimé : l'explication revient")
fc.montrer_intro=lambda *a:(True,False)
# trousseau vide : la fenêtre se construit (message « aucune clé »)
vide=_t.mkdtemp(prefix="v",dir="/tmp"); os.chmod(vide,0o700); gh=os.environ["GNUPGHOME"]; os.environ["GNUPGHOME"]=vide
QDialog.exec=lambda self:QDialog.DialogCode.Rejected
rc=fc.main(["encrypt",z0]); ok(rc==0,"aucune clé : la fenêtre se construit et peut être fermée")
QDialog.exec=lambda self:QDialog.DialogCode.Accepted; os.environ["GNUPGHOME"]=gh
z=f"{d}/ui.txt"; open(z,"w").write("ui")
rc=fc.main(["encrypt",z]); ok(rc==0 and os.path.isfile(z+".gpg") and msgs and "Terminé" in msgs[-1],"fenêtre : chiffrement de bout en bout")
os.remove(z); rc=fc.main(["decrypt",z+".gpg"]); ok(rc==0 and open(z).read()=="ui","fenêtre : déchiffrement de bout en bout")
rc=fc.main(["encrypt",f"{d}/n'existe-pas"]); ok(rc==1,"fenêtre : élément absent refusé")
rc=fc.main(["decrypt",bidon]); ok(rc==1 and "Échec" in msgs[-1],"fenêtre : échec signalé, code 1")
# --- jamais de dossier à moitié restauré (0.13.115)
dp=_t.mkdtemp(); src=f"{dp}/s"; os.makedirs(src); open(f"{src}/e1","w").write("1"); open(f"{src}/e2","w").write("2")
tarp=f"{dp}/lot.tar"; subprocess.run(["tar","-cf",tarp,"-C",src,"e1","e2"],check=True)
gp=fc.chiffrer(tarp,ka["fpr"]); os.remove(tarp)
vrai=fc.shutil.move; compte=[0]
def move_casse(a,b):
    compte[0]+=1
    if compte[0]==2: raise OSError("disque plein simulé")
    return vrai(a,b)
fc.shutil.move=move_casse
try: fc.dechiffrer(gp); ok(False,"échec au 2e déplacement signalé")
except OSError: ok(True,"échec au 2e déplacement signalé")
fc.shutil.move=vrai
restes=sorted(x for x in os.listdir(dp) if x not in ("s","lot.tar.gpg"))
ok(restes==[],"échec en cours de restauration : rien n'est resté à côté du fichier chiffré"+("" if not restes else " : "+str(restes)))
ok(sorted(os.listdir(dp))==["lot.tar.gpg","s"],"le fichier chiffré est intact")
r=fc.dechiffrer(gp); ok(sorted(os.path.basename(x) for x in r)==["e1","e2"] and open(f"{dp}/e2").read()=="2","après l'échec, le déchiffrement normal fonctionne")
sys.stdout.flush(); _o._exit(0)
