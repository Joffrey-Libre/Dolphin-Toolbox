import os as _o, tempfile as _t
# Extraction de CD : TOC, MusicBrainz (données d'essai), noms, faux cdparanoia + vrai ffmpeg, étiquettes, pochette, réglages, fenêtre.
import os, sys, shutil, subprocess, json, struct
os.environ["QT_QPA_PLATFORM"]="offscreen"; HOME=_t.mkdtemp(); os.environ["HOME"]=HOME
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
if not shutil.which("ffmpeg"): print("ÉCHEC ffmpeg est un prérequis de ce test"); sys.exit(1)
# faux cdparanoia
B=_t.mkdtemp(); fake=f"{B}/cdparanoia"
open(fake,"w").write('''#!/bin/bash
if [[ " $* " == *" -Q "* ]]; then cat >&2 <<T
cdparanoia III release 10.2 (September 11, 2008)

Table of contents (audio tracks only):
track        length               begin        copy pre ch
===========================================================
  1.    16488 [03:39.63]        0 [00:00.00]    no   no  2
  2.    15000 [03:20.00]    16488 [03:39.63]    no   no  2
TOTAL   31488 [07:00.63]    (audio only)
T
exit 0; fi
for a in "$@"; do last=$a; prev=$p; p=$a; done
[ -n "$FAIL_TRACK" ] && [ "$prev" = "$FAIL_TRACK" ] && { echo "scsi error" >&2; exit 1; }
ffmpeg -nostdin -v error -y -f lavfi -i "sine=frequency=440:duration=1" -ar 44100 -ac 2 -c:a pcm_s16le -f wav "$last"
echo "##: 0 [wrote] @ 0" >&2; echo "##: 0 [wrote] @ 588000" >&2
''')
os.chmod(fake,0o755); os.environ["PATH"]=B+":"+os.environ["PATH"]
import cd_rip as c
p=c.analyser_toc(open(__file__).read() and subprocess.run([fake,"-Q"],capture_output=True,text=True).stderr)
ok(len(p)==2 and p[1]=={"n":2,"secteurs":15000,"debut":16488},"TOC analysée")
ok(c.toc_musicbrainz(p)=="1+2+31638+150+16638","TOC au format MusicBrainz")
ok(c.duree_texte(16488)=="3:40","durée affichée")
ok(len(c.lire_toc("/dev/sr0"))==2,"lire_toc avec cdparanoia")
# MusicBrainz
rep={"releases":[{"id":"abc","title":"Album d'exemple","date":"2019-05-03","artist-credit":[{"name":"Artiste Exemple","joinphrase":""}],
 "media":[{"tracks":[{"title":"Premier/titre","artist-credit":[]},{"title":"Second: titre","artist-credit":[]}]}]},
 {"id":"x","title":"Autre","media":[{"tracks":[{"title":"a"}]}]}]}
a=c.albums_possibles(rep,2)
ok(len(a)==1 and a[0]["annee"]=="2019" and a[0]["pistes"][1]["titre"]=="Second: titre" and a[0]["artiste"]=="Artiste Exemple","albums MusicBrainz filtrés par nombre de pistes")
ok(c.albums_possibles(None,2)==[] and c.albums_possibles({},2)==[],"réponse vide gérée")
import urllib.error
def panne(*a,**k): raise urllib.error.URLError("hors ligne")
ok(c.interroger_musicbrainz("1+1+1+1",panne,dormir=lambda x:None) is None and c.telecharger_pochette("abc",panne) is None,"hors ligne : None, pas de plantage")
# pochette : repli sur l'album en général, puis sur une autre édition
import io
class R(io.BytesIO):
    def __enter__(s): return s
    def __exit__(s,*a): pass
PNG=b"\x89PNG\r\n\x1a\n"+b"x"*20
def ouv(dispo):
    def f(req,timeout=0):
        for k in dispo:
            if k in req.full_url: return R(dispo[k])
        raise urllib.error.HTTPError(req.full_url,404,"nf",None,None)
    return f
ok(c.telecharger_pochette("r1",ouv({"release-group/g1":PNG}),"g1")==PNG,"pochette : repli sur l'album en général")
ok(c.telecharger_pochette("r1",ouv({}),"g1") is None,"pochette : aucune -> None")
ok(c.telecharger_pochette("r1",ouv({"release/r1":b"<html>"}),"")is None,"pochette : réponse non image refusée")
al=[{"album":"X","mbid":"r1","groupe":""},{"album":"x","mbid":"r2","groupe":""},{"album":"Y","mbid":"r3","groupe":""}]
ok(c.pochette_pour(al,al[0],ouv({"release/r2":PNG}))==PNG,"pochette : autre édition du même album")
ok(c.pochette_pour(al,al[0],ouv({"release/r3":PNG})) is None,"pochette : un autre album n'est jamais pris")
ok(c.albums_possibles({"releases":[{"id":"a","release-group":{"id":"g"},"title":"T","media":[{"tracks":[{"title":"u"}]}]}]},1)[0]["groupe"]=="g","identifiant d'album général lu")
# MusicBrainz : pannes passagères, requête refusée, disque inconnu, cache
nul=lambda x:None
class Rj(R): pass
def seq(reponses):
    appels=[]
    def f(req,timeout=0):
        appels.append(req.full_url); r=reponses.pop(0) if reponses else reponses_fin
        if isinstance(r,int): raise urllib.error.HTTPError(req.full_url,r,"e",None,None)
        return R(json.dumps(r).encode())
    f.appels=appels; return f
reponses_fin=503
f=seq([503,rep]); r=c.interroger_musicbrainz("2+2+2+2",f,dormir=nul)
ok(r==rep and len(f.appels)==2 and c.derniere_erreur=="","MusicBrainz : 503 passager, nouvel essai réussi")
f=seq([400,rep]); r=c.interroger_musicbrainz("3+3+3+3",f,dormir=nul)
ok(r==rep and "release-groups" in f.appels[0] and "release-groups" not in f.appels[1],"MusicBrainz : requête refusée -> forme simple")
f=seq([404]); r=c.interroger_musicbrainz("4+4+4+4",f,dormir=nul)
ok(r is None and c.derniere_erreur=="" and len(f.appels)==1,"MusicBrainz : disque inconnu, pas une panne")
reponses_fin=503; f=seq([]); r=c.interroger_musicbrainz("5+5+5+5",f,dormir=nul)
ok(r is None and "503" in c.derniere_erreur and len(f.appels)==3,"MusicBrainz : panne durable signalée après 3 essais (%s)"%c.derniere_erreur)
r=c.interroger_musicbrainz("2+2+2+2",panne,dormir=nul)
ok(r==rep and c.derniere_erreur=="","MusicBrainz : réponse gardée en cache, retrouvée hors ligne")
c.interroger_musicbrainz("6+6+6+6",panne,dormir=nul); ok("injoignable" in c.derniere_erreur,"MusicBrainz : coupure signalée")
pn=[0]
def img_seq(*a,**k):
    pn[0]+=1
    if pn[0]==1: raise urllib.error.HTTPError("u",503,"e",None,None)
    return R(PNG)
ok(c._image("https://x/release/r",img_seq,nul)==PNG and pn[0]==2,"pochette : 503 passager, nouvel essai réussi")
# noms
ok(c.nettoyer_nom("AC/DC: Live?")=="AC-DC Live" and c.nettoyer_nom("..")=="_" and "/" not in c.nettoyer_nom("a/b"),"noms nettoyés")
infos=dict(a[0]); 
ch=c.chemin_piste(c.DEFAUTS["modele"],"/m",infos,1,"../../etc/passwd","flac")
ok(ch.startswith("/m/Artiste Exemple/Album d'exemple (2019)/") and ch.count("/")==4 and "/../" not in ch,"chemin sûr, sans sortie du dossier")
ok(c.chemin_piste(c.DEFAUTS["modele"],"/m",{"artiste":"","album":"","annee":""},3,"","mp3").endswith("Artiste inconnu/CD audio/03 - Piste 03.mp3"),"CD inconnu : noms par défaut, année vide retirée")
d=_t.mkdtemp(); f=f"{d}/x.flac"; open(f,"w").close(); ok(c.nom_libre(f)==f"{d}/x (2).flac","nom jamais écrasé")
# réglages
ok(c.lire_config()["format"]=="flac","réglages par défaut : FLAC")
cfg=c.lire_config(); cfg["format"]="mp3"; c.ecrire_config(cfg); ok(c.lire_config()["format"]=="mp3","réglages enregistrés")
open(c.fichier_config(),"w").write("{pas du json"); ok(c.lire_config()["format"]=="flac","réglages corrompus : défauts")
# extraction réelle (faux CD, vrai ffmpeg)
jpg=f"{d}/p.jpg"; subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-f","lavfi","-i","color=red:s=64x64","-frames:v","1",jpg])
infos["pochette_octets"]=open(jpg,"rb").read()
pistes=p
for fmt,ext in (("flac","flac"),("wav","wav"),("alac","m4a"),("opus","opus"),("mp3","mp3"),("ogg","ogg")):
    if not c.format_disponible(fmt): print("   (encodeur absent ici, ignoré :",fmt+")"); continue
    dest=_t.mkdtemp(); sui=[]
    r=c.extraire_cd("/dev/sr0",pistes,infos,[1,2],{"format":fmt,"qualite":"max","dossier":dest,"modele":c.DEFAUTS["modele"],"pochette":True,"ejecter":False,"verification":False},lambda f,m:sui.append(f))
    alb=f"{dest}/Artiste Exemple/Album d'exemple (2019)"
    fs=sorted(x for x in os.listdir(alb) if x.endswith("."+ext))
    ok(len(r["ok"])==2 and not r["erreurs"] and len(fs)==2,f"{fmt} : 2 pistes créées")
    ok(not [x for x in os.listdir(dest) if x.startswith(".extraction")] and not [x for x in os.listdir(alb) if x.endswith(".partiel")],f"{fmt} : aucun fichier temporaire")
    ok(os.path.exists(f"{alb}/cover.jpg") and sui and sui[-1]==1.0,f"{fmt} : cover.jpg et progression")
    pr=json.loads(subprocess.run(["ffprobe","-v","error","-show_entries","format_tags:stream_tags:stream=codec_type","-of","json",f"{alb}/{fs[0]}"],capture_output=True,text=True).stdout)
    t={k.lower():v for k,v in pr["format"].get("tags",{}).items()}
    for s_ in pr["streams"]: t.update({k.lower():v for k,v in s_.get("tags",{}).items()})
    if fmt!="wav": ok(t.get("title")=="Premier/titre","%s : titre étiqueté (%s)"%(fmt,t.get("title")) ); ok(t.get("artist")=="Artiste Exemple" and t.get("album")=="Album d'exemple","%s : artiste et album étiquetés"%fmt)
    if fmt in("flac","mp3","alac"): ok(any(s["codec_type"]=="video" for s in pr["streams"]),f"{fmt} : pochette intégrée")
# paroles (LRCLIB simulé)
def ouvj(table):
    def f(req,timeout=0):
        for k,v in table.items():
            if k in req.full_url: return R(json.dumps(v).encode())
        raise urllib.error.HTTPError(req.full_url,404,"nf",None,None)
    return f
L={"plainLyrics":"Ligne un\nLigne deux","syncedLyrics":"[00:01.00] Ligne un\n[00:03.50] Ligne deux","duration":220}
r_=c.chercher_paroles("Artiste Exemple","Premier titre","Album",220,ouvj({"/api/get":L}))
ok(r_ and r_["texte"]=="Ligne un\nLigne deux" and r_["synchro"].startswith("[00:01.00]"),"paroles : texte et version synchronisée")
r_=c.chercher_paroles("A","T","Al",220,ouvj({"/api/search":[{"plainLyrics":"x","syncedLyrics":"","duration":400},{"plainLyrics":"bonne","syncedLyrics":"","duration":221}]}))
ok(r_ and r_["texte"]=="bonne","paroles : repli sur la recherche, bonne durée choisie")
ok(c.chercher_paroles("A","T","Al",220,ouvj({"/api/get":{"instrumental":True,"plainLyrics":"","syncedLyrics":""}})) is None,"paroles : instrumental -> None")
ok(c.chercher_paroles("A","T","Al",220,ouvj({})) is None and c.chercher_paroles("A","T","Al",220,panne) is None,"paroles : inconnu ou hors ligne -> None")
ok(c.chercher_paroles("Artiste inconnu","Piste 01")is None,"paroles : CD inconnu, aucune requête")
r_=c.chercher_paroles("A","T","",0,ouvj({"/api/get":{"plainLyrics":"","syncedLyrics":"[00:01.00] Seulement synchro"}}))
ok(r_ and r_["texte"]=="Seulement synchro","paroles : texte déduit de la version synchronisée")
c_orig=c.chercher_paroles
c.chercher_paroles=lambda art,tit,alb="",dur=0,*a:{"texte":L["plainLyrics"],"synchro":L["syncedLyrics"]} if tit=="Premier-titre" or tit=="Premier/titre" else None
dd=_t.mkdtemp(); r=c.extraire_cd("/dev/sr0",pistes,infos,[1,2],{"format":"flac","qualite":"max","dossier":dd,"modele":c.DEFAUTS["modele"],"pochette":False,"ejecter":False,"verification":False,"paroles":True})
alb=os.path.dirname(r["ok"][0]); ls_=sorted(os.listdir(alb))
ok(r["paroles"]==1 and len([x for x in ls_ if x.endswith(".lrc")])==1,"paroles : un seul .lrc (piste trouvée) %s"%ls_)
pr=json.loads(subprocess.run(["ffprobe","-v","error","-show_entries","format_tags","-of","json",r["ok"][0]],capture_output=True,text=True).stdout)
ok("Ligne deux" in {k.lower():v for k,v in pr["format"]["tags"].items()}.get("lyrics",""),"paroles : texte intégré au FLAC")
ok("1 piste" in c.bilan_texte(r,2) and "Paroles trouvées pour 1" in c.bilan_texte(r,2),"paroles : bilan")
def boom(*a,**k): raise RuntimeError("panne")
c.chercher_paroles=boom
r=c.extraire_cd("/dev/sr0",pistes,infos,[1],{"format":"flac","qualite":"max","dossier":_t.mkdtemp(),"modele":c.DEFAUTS["modele"],"pochette":False,"ejecter":False,"verification":False,"paroles":True})
ok(len(r["ok"])==1 and not r["erreurs"],"paroles : une panne n'empêche pas l'extraction")
r=c.extraire_cd("/dev/sr0",pistes,infos,[1],{"format":"flac","qualite":"max","dossier":_t.mkdtemp(),"modele":c.DEFAUTS["modele"],"pochette":False,"ejecter":False,"verification":False,"paroles":False})
ok(len(r["ok"])==1 and "Paroles" not in c.bilan_texte(r,1),"paroles décochées : rien cherché")
c.chercher_paroles=c_orig
# relance : rien d'écrasé
r=c.extraire_cd("/dev/sr0",pistes,infos,[1],{"format":"flac","qualite":"max","dossier":dest if False else _t.mkdtemp(),"modele":c.DEFAUTS["modele"],"pochette":False,"ejecter":False,"verification":False})
dd=_t.mkdtemp(); R={"format":"flac","qualite":"max","dossier":dd,"modele":c.DEFAUTS["modele"],"pochette":False,"ejecter":False,"verification":False}
c.extraire_cd("/dev/sr0",pistes,infos,[1],R); r=c.extraire_cd("/dev/sr0",pistes,infos,[1],R)
ok(r["ok"][0].endswith("(2).flac") and len(os.listdir(os.path.dirname(r["ok"][0])))==2,"seconde extraction : numérotée, rien écrasé")
# piste en erreur : les autres continuent
os.environ["FAIL_TRACK"]="1"; r=c.extraire_cd("/dev/sr0",pistes,infos,[1,2],{**R,"dossier":_t.mkdtemp()}); del os.environ["FAIL_TRACK"]
ok(len(r["ok"])==1 and len(r["erreurs"])==1 and r["erreurs"][0][0]==1 and "piste 1" in r["erreurs"][0][1].lower(),"piste illisible signalée, l'autre extraite")
# annulation
try: c.extraire_cd("/dev/sr0",pistes,infos,[1],{**R,"dossier":_t.mkdtemp()},None,lambda:True); ok(False,"annulation")
except c.ErreurCD as e: ok("annul" in str(e).lower(),"annulation prise en compte")
# encodeur absent
c._encodeurs=set(); 
try: c.encoder_piste("x","/tmp/zz/y.mp3","mp3","max",{}); ok(False,"encodeur absent")
except c.ErreurCD as e: ok("manque" in str(e),"encodeur absent : message clair")
c._encodeurs=None
# pas de cdparanoia
os.environ["PATH"]="/usr/bin:/bin" if not shutil.which("cdparanoia",path="/usr/bin:/bin") else os.environ["PATH"]
if not shutil.which("cdparanoia",path="/usr/bin:/bin"):
    try: c.lire_toc("/dev/sr0"); ok(False,"cdparanoia absent")
    except c.ErreurCD as e: ok("cdparanoia" in str(e),"cdparanoia absent : message clair")
os.environ["PATH"]=B+":"+os.environ["PATH"]
# fenêtre
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer, QEventLoop
import cd_rip
sys.stdout.flush()
app=QApplication.instance() or QApplication(sys.argv)
fen_holder={}
orig=cd_rip.interroger_musicbrainz
cd_rip.interroger_musicbrainz=lambda toc,*a:rep
cd_rip.telecharger_pochette=lambda mbid,*a:infos["pochette_octets"]
# main() ouvre exec() : on l'intercepte
from PyQt6.QtWidgets import QDialog
def faux_exec(self):
    loop=QEventLoop(); QTimer.singleShot(3000,loop.quit); loop.exec()
    fen_holder["f"]=self; return 0
QDialog.exec=faux_exec
cd_rip.main(["x","/dev/sr0"])
f=fen_holder["f"]
ok(f.table.rowCount()==2 and f.table.item(0,2).text()=="Premier/titre","fenêtre : pistes et titres remplis")
ok(f.b_go.isEnabled() and "Album d'exemple" in f.titre.text(),"fenêtre : prête à extraire")
ok(f.img.pixmap() is not None and not f.img.pixmap().isNull(),"fenêtre : pochette affichée")
ok(all(w.toolTip() and "background" in w.styleSheet() for w in (f.b_image,f.c_paroles,f.b_go,f.b_annuler,f.b_dest,f.b_corriger,f.b_relire,f.fmt,f.qual,f.dest)),"fenêtre : info-bulles jaunes")
ok("Artiste Exemple/Album d'exemple (2019)" in f.apercu.text(),"fenêtre : aperçu du chemin")
idx=f.fmt.findData("mp3"); f.fmt.setCurrentIndex(idx if f.fmt.model().item(idx).isEnabled() else 0)
ok(f.qual.count()>=1,"fenêtre : qualités du format")
sys.stdout.flush(); os._exit(0)
