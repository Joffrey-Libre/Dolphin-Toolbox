"""Nettoyage « Garder les couleurs » : fond blanchi, couleurs conservées ; sans la case, la page passe en gris."""
import os as _o, sys, tempfile
os=_o; os.environ["QT_QPA_PLATFORM"]="offscreen"; os.environ["HOME"]=tempfile.mkdtemp()
sys.path.insert(0,_o.path.join(_o.path.dirname(_o.path.abspath(__file__)),"..","..","scripts"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QImage, QPainter, QColor, QFont
from PyQt6.QtCore import QRect, Qt
from PyQt6.QtTest import QTest
app=QApplication([]); import pdf_scanclean as S, pdf_annot as A, pdf_dialogs as D
ok=lambda c,t:print(("OK  " if c else "ÉCHEC"),t)
# page de test : papier jauni, texte noir, logo rouge et bleu
img=QImage(1240,1754,QImage.Format.Format_RGB32); img.fill(QColor(236,230,205))
p=QPainter(img); p.setPen(QColor(20,20,20)); f=QFont("DejaVu Sans"); f.setPixelSize(30); p.setFont(f)
for i in range(18): p.drawText(120,360+i*60,"Texte de la lettre numéro %d : résultats et conclusion" % i)
p.fillRect(QRect(120,100,260,140),QColor(200,30,30)); p.fillRect(QRect(420,100,200,140),QColor(30,60,190)); p.end()
d=tempfile.mkdtemp()
def px(im,x,y): c=QColor(im.pixel(x,y)); return c.red(),c.green(),c.blue()
gray=S.clean_image(img,{"sharp":True},150,d,"g")
col=S.clean_image(img,{"sharp":True,"color":True},150,d,"c")
spread=lambda im:max(max(px(im,x,y))-min(px(im,x,y)) for x in range(100,700,25) for y in range(80,260,10))
ok(spread(gray)<4,f"sans la case : la page passe en gris (écart maximal entre canaux : {spread(gray)})")
r,g,b=px(col,200,170); ok(r>150 and g<90 and b<90,f"avec la case : le logo reste rouge {px(col,200,170)}")
r,g,b=px(col,500,170); ok(b>140 and r<90,f"avec la case : le logo bleu reste bleu {px(col,500,170)}")
r,g,b=px(col,800,60); ok(min(r,g,b)>235 and max(r,g,b)-min(r,g,b)<8,f"le papier jauni devient blanc {px(col,800,60)}")
dark=min(sum(px(col,x,y))//3 for x in range(120,420) for y in range(340,380))
ok(dark<90,f"le texte reste foncé (plus sombre : {dark})")
# même fichier de travail réécrit dans la même seconde : l'aperçu ne doit pas rester sur l'image précédente
a=S.clean_image(img,{"sharp":True},150,d,"mm"); b=S.clean_image(img,{"sharp":True,"color":True},150,d,"mm")
ok(spread(a)<4 and spread(b)>100,f"réglage changé aussitôt : l'image suit (gris {spread(a)}, couleur {spread(b)})")
# filtre « Auto (couleurs conservées) » de la visionneuse
ok(("autocolor","Auto (couleurs conservées)") in A.FILTER_CHOICES,"filtre proposé dans la visionneuse")
from PyQt6.QtGui import QPixmap
prm=dict(A.DEFAULT_PARAMS); prm["filter"]="autocolor"
res=A.render_pipeline(QPixmap.fromImage(img),prm,d,"v").toImage()
r,g,b=px(res,200,170); ok(r>150 and g<90,f"filtre de la visionneuse : couleurs conservées {px(res,200,170)}")
# réglage automatique : couleurs franches -> couleur ; lettre noir et blanc -> gris
bw=QImage(1240,1754,QImage.Format.Format_RGB32); bw.fill(QColor(236,230,205))
p2=QPainter(bw); p2.setPen(QColor(20,20,20)); p2.setFont(f)
for i in range(18): p2.drawText(120,360+i*60,"Texte de la lettre numéro %d : résultats et conclusion" % i)
p2.end()
ok(S.page_has_color(img) and not S.page_has_color(bw),"détection : la page à logos est en couleur, la lettre jaunie non")
auto_c=S.clean_image(img,{"sharp":True,"color":"auto"},150,d,"au1"); auto_g=S.clean_image(bw,{"sharp":True,"color":"auto"},150,d,"au2")
ok(spread(auto_c)>100 and spread(auto_g)<4,f"automatique : couleur pour la page à logos ({spread(auto_c)}), gris pour la lettre ({spread(auto_g)})")
# facture : fond teinté (bandeau bleuté) GARDÉ mais propre, papier blanc, texte net, logo et tampon coloré gardés
fac=QImage(1240,1754,QImage.Format.Format_RGB32); fac.fill(QColor(240,240,238))
pf=QPainter(fac); pf.fillRect(QRect(300,300,150,900),QColor(205,213,238)); pf.setPen(QColor(25,25,25)); pf.setFont(f)
for i in range(18): pf.drawText(120,400+i*60,"Ligne %d de la facture : référence et montant" % i)
pf.fillRect(QRect(120,100,300,120),QColor(230,110,30)); pf.setPen(QColor(200,80,120)); pf.drawText(700,900,"PAYÉ"); pf.end()
fc=S.clean_image(fac,{"sharp":True,"color":"auto"},150,d,"fac")
band=px(fc,375,1020); ok(band[2]-band[0]>=12 and min(band)>=150,f"bandeau bleu gardé, propre {band}")
pap=px(fc,800,1500); ok(min(pap)>=235 and max(pap)-min(pap)<8,f"papier blanc {pap}")
bl=[px(fc,375,400+60*i+20) for i in range(8,13)]; ok(max(c[2]-c[0] for c in bl)-min(c[2]-c[0] for c in bl)<14,"bandeau uniforme")
ok(px(fc,200,160)[0]>180 and px(fc,200,160)[2]<100,f"logo orange gardé {px(fc,200,160)}")
dk=min(sum(px(fc,x,y))//3 for x in range(120,420) for y in range(440,470)); ok(dk<80,f"texte noir net (plus sombre {dk})")
# très large aplat pâle (plus de 5 cm de large, comme sur une vraie facture) : gardé aussi
big=QImage(1240,1754,QImage.Format.Format_RGB32); big.fill(QColor(250,250,250))
pb=QPainter(big); pb.fillRect(QRect(200,300,700,1100),QColor(205,206,224)); pb.setPen(QColor(25,25,25)); pb.setFont(f)
for i in range(10): pb.drawText(250,400+i*60,"Ligne %d : texte sur grand aplat" % i)
pb.fillRect(QRect(900,100,200,100),QColor(230,110,30)); pb.end()
bc=S.clean_image(big,{"sharp":True,"color":"auto"},150,d,"big")
v=px(bc,550,1300); ok(v[2]-v[0]>=12 and min(v)>=150,f"très grand aplat bleuté gardé {v}")
pp=px(bc,1100,1500); ok(min(pp)>=240,f"papier blanc à côté {pp}")
# bord propre (aucune bande de scanner) : « Nettoyer les bords » ne rogne rien, même avec du pâle collé au bas de la page
edg=QImage(1240,1754,QImage.Format.Format_RGB32); edg.fill(QColor(250,250,250))
pe=QPainter(edg); pe.fillRect(QRect(900,1700,300,54),QColor(250,200,170)); pe.setPen(QColor(25,25,25)); pe.setFont(f)
pe.drawText(120,1000,"Texte au milieu"); pe.end()
ok(S.scan_edge_rect(edg,150,2.0) is None,"bord propre : aucune coupe, le logo pâle du bas est gardé")
# cadres noirs dont le bord droit est proche du bord de la page (facture) : ce n'est pas un trait de scanner, aucune coupe à droite
cad=QImage(1240,1754,QImage.Format.Format_RGB32); cad.fill(QColor(250,250,250))
pc=QPainter(cad); pc.setPen(QColor(0,0,0))
for y0 in (300,700,1100):
    pc.drawRect(40,y0,1160,300)                       # bord droit à 40 px du bord de la page, (3 cadres : 64 % de la zone analysée)
pc.setFont(f); pc.drawText(100,200,"Texte"); pc.end()
rc=S.scan_edge_rect(cad,150,2.0); ok(rc is None or rc[2]>=1199,f"cadres près du bord droit : pas de coupe dans le contenu ({rc})")
# filigrane / logo très pâle (vert très clair) : la page est reconnue « en couleur », donc il est gardé
fil=QImage(1240,1754,QImage.Format.Format_RGB32); fil.fill(QColor(250,250,250))
pw=QPainter(fil); pw.setPen(Qt.PenStyle.NoPen); pw.setBrush(QColor(228,244,230)); pw.drawEllipse(300,500,640,640); pw.setPen(QColor(25,25,25)); pw.setFont(f)
for i in range(10): pw.drawText(120,300+i*60,"Texte de la facture ligne %d" % i)
pw.end()
ok(S.page_has_color(fil),"logo ou filigrane très pâle : page reconnue en couleur")
# scan déjà propre, en couleur (facture de contrôle technique) : traitement léger, titres grisés et filigrane gardés
cl=QImage(1240,1754,QImage.Format.Format_RGB32); cl.fill(QColor(250,250,250))
pq=QPainter(cl); pq.setPen(Qt.PenStyle.NoPen); pq.setBrush(QColor(205,205,205)); pq.drawRect(100,100,1000,50)       # titre grisé
pq.setBrush(QColor(224,238,226)); pq.drawEllipse(300,600,640,640)                                                  # filigrane pâle
pq.setPen(QColor(25,25,25)); pq.setFont(f)
for i in range(10): pq.drawText(120,300+i*60,"Ligne %d de la facture propre" % i)
pq.end()
ok(S.page_is_clean(cl),"scan propre reconnu")
voile=QImage(1240,1754,QImage.Format.Format_RGB32); voile.fill(QColor(250,250,250))
pv=QPainter(voile)
for i in range(6): pv.fillRect(QRect(100+i*190,300,120,1100),QColor(208,212,232))        # larges bandes teintées : beaucoup de voile
pv.fillRect(QRect(0,0,1240,300),QColor(222,222,226)); pv.end()
ok(not S.page_is_clean(voile),"page à fonds teintés étendus : pas « propre »")
cc=S.clean_image(cl,{"sharp":True,"color":"auto"},150,d,"cln")
tg=px(cc,600,125); ok(120<=tg[0]<=225 and max(tg)-min(tg)<8,f"titre grisé gardé (pas blanchi ni noirci) {tg}")
wm=px(cc,620,900); ok(wm[1]-wm[0]>=6 and wm[0]<=245,f"filigrane pâle gardé {wm}")
pp=px(cc,50,1600); ok(min(pp)>=248,f"papier blanc {pp}")
# fenêtre « Nettoyer et rogner »
dlg=D.CleanTrimDialog(None,img,150,1,d,single=True); dlg.show(); app.processEvents()
o=dlg.options(); ok(o["sharp"] and o["color"]=="auto","par défaut : netteté, couleurs en automatique (case cochée)")
ok(dlg.cmb_color.isEnabled(),"réglage « Couleurs » actif avec la netteté")
def apercu():
    o=dlg.options(); key=(o["sharp"], o["sharp"] and o["color"], o["keep_paper"], o["erase"], o["edges"], o["blank"], o["bite"], tuple(sorted((o["fixed"] or {}).items())))
    av=dlg._after_cache[key][0]      # (image, position dans la page) depuis la 0.13.159
    return sum(1 for x in range(0,av.width(),4) for y in range(0,av.height(),4) if px(av,x,y)[0]>150 and px(av,x,y)[1]<90)
app.processEvents(); QTest.qWait(300)
ok(apercu()>200,"aperçu automatique : le logo rouge est gardé")
dlg.cmb_color.setChecked(False); app.processEvents(); QTest.qWait(300)
ok(dlg.options()["color"] is False and apercu()==0,"case décochée : niveaux de gris, plus de rouge")
dlg.cmb_color.setChecked(True); app.processEvents(); QTest.qWait(300)
ok(dlg.options()["color"]=="auto" and apercu()>200,"case recochée : automatique, le rouge revient")
dlg.cb_sharp.setChecked(False); app.processEvents(); ok(not dlg.cmb_color.isEnabled(),"sans netteté, le réglage couleur est grisé")
sys.stdout.flush(); os._exit(0)
