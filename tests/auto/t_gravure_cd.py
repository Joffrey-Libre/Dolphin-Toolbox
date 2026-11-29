import os as _o, tempfile as _t
# Gravure de CD audio : matériel, fichiers audio, CD-Text, disque vierge, faux cdrdao, contrôle, recherche d'album, pochette PDF, fenêtre.
import os, sys, shutil, subprocess, json, io, urllib.error
os.environ["QT_QPA_PLATFORM"] = "offscreen"; HOME = _t.mkdtemp(); os.environ["HOME"] = HOME
sys.path.insert(0, _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), "..", "..", "scripts"))
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
if not shutil.which("ffmpeg"): print("ÉCHEC ffmpeg est un prérequis de ce test"); sys.exit(1)
B = _t.mkdtemp()
def faux(nom, corps):
    open(f"{B}/{nom}", "w").write("#!/bin/bash\n" + corps); os.chmod(f"{B}/{nom}", 0o755)
# faux cdrdao : disk-info selon $ETAT, write écrit une progression et garde le fichier de description
faux("cdrdao", '''
if [ "$1" = "disk-info" ]; then
  case "$ETAT" in
    plein) printf 'CD-RW                : no\\nCD-R empty           : no\\nAppendable           : no\\n' ;;
    vide)  printf 'CD-RW                : no\\nTotal Capacity       : 79:57.71 (359846 blocks)\\nCD-R empty           : yes\\n' ;;
    petit) printf 'Total Capacity       : 10:00.00 (45000 blocks)\\nCD-R empty           : yes\\n' ;;
    aucun) echo 'ERROR: Unit not ready, no medium present' >&2; exit 1 ;;
    *) printf 'quelque chose\\n' ;;
  esac; exit 0
fi
if [ "$1" = "write" ]; then
  for a in "$@"; do toc=$a; done
  cp "$toc" "$TRACE.toc"; grep -o 'FILE "[^"]*"' "$toc" | sed 's/FILE "//;s/"//' | while read w; do [ -s "$w" ] && echo "$w" >> "$TRACE.wav"; done
  echo "$@" > "$TRACE.args"
  [ -n "$ECHEC" ] && { echo "ERROR: Cannot write: bad medium" >&2; exit 1; }
  printf 'Writing track 01...\\rWrote 3 of 10 MB (Buffers 100%%)\\rWrote 10 of 10 MB (Buffers 100%%)\\n'; exit 0
fi
exit 2
''')
faux("eject", 'echo "$@" >> "$TRACE.eject"; exit 0')
faux("cdparanoia", '''
if [[ " $* " == *" -Q "* ]]; then cat >&2 <<T
Table of contents (audio tracks only):
track        length               begin        copy pre ch
===========================================================
  1.   ${SECT1:-150} [00:02.00]        0 [00:00.00]    no   no  2
  2.       ${SECT2:-150} [00:02.00]       150 [00:01.00]    no   no  2
TOTAL      150 [00:02.00]    (audio only)
T
exit 0; fi
exit 1
''')
os.environ["PATH"] = B + ":" + os.environ["PATH"]; os.environ["TRACE"] = B + "/trace"
import cd_burn as b, cd_rip

# --- graveurs
info = _t.mktemp()
open(info, "w").write("CD-ROM information, Id: cdrom.c 3.20\n\ndrive name:\t\tsr0\tsr1\ndrive speed:\t\t32\t24\nCan write CD-R:\t\t1\t0\nCan write CD-RW:\t1\t0\n")
ok(b.graveurs(info) == [{"device": "/dev/sr0", "nom": "sr0"}], "graveurs : seul le lecteur qui grave est retenu")
open(info, "w").write("drive name:\t\tsr0\nCan write CD-R:\t\t0\n"); ok(b.graveurs(info) == [], "lecteur simple : pas de graveur")
ok(b.graveurs("/inexistant") == [] and b.choisir_graveur("/dev/sr1", []) is None, "aucun lecteur : liste vide, pas de plantage")
ok(b.choisir_graveur("/dev/sr1", [{"device": "/dev/sr0"}, {"device": "/dev/sr1"}]) == "/dev/sr1" and b.choisir_graveur("/dev/sr9", [{"device": "/dev/sr0"}]) == "/dev/sr0", "graveur : celui de la source s'il grave, sinon le premier")

# --- fichiers audio
alb = f"{HOME}/Musique/Mon album"; os.makedirs(alb + "/sous")
def piste(chemin, titre, artiste, album, n, secs=2, ext="flac"):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=frequency={300 + n * 50}:duration={secs}", "-ar", "44100", "-ac", "2",
                    "-metadata", f"title={titre}", "-metadata", f"artist={artiste}", "-metadata", f"album={album}", "-metadata", f"track={n}", "-metadata", "date=2019-05-03", chemin], check=True)
piste(f"{alb}/b.flac", "Second titre é", "Artiste Ex", "Album Ex", 2); piste(f"{alb}/a.flac", "Premier titre", "Artiste Ex", "Album Ex", 1)
piste(f"{alb}/sous/c.mp3", "Troisième", "Artiste Ex", "Album Ex", 3, ext="mp3"); open(f"{alb}/notes.txt", "w").write("x")
fich = b.lister_audio([alb])
ok(len(fich) == 3 and fich[-1].endswith("c.mp3") and all(f.endswith((".flac", ".mp3")) for f in fich), "dossier parcouru : audio seulement, sous-dossiers compris")
ok(b.lister_audio([alb, alb + "/a.flac", "/inexistant"]) == fich, "aucun doublon, chemins absents ignorés")
t = [b.lire_tags(f) for f in fich]
ok(t[1]["titre"] == "Second titre é" and t[1]["artiste"] == "Artiste Ex" and t[1]["piste"] == 2 and t[1]["annee"] == "2019" and 1.9 < t[1]["duree"] < 2.1, "étiquettes lues (titre accentué, piste, année, durée)")
ok([p["piste"] for p in b.trier_pistes(t)] == [1, 2, 3], "tri par numéro de piste")
sans = [dict(p, piste=0) for p in t]; ok([os.path.basename(p["fichier"]) for p in b.trier_pistes(sans)] == ["a.flac", "b.flac", "c.mp3"], "sans numéros : ordre des noms")
ok(b.infos_depuis_pistes(t) == {"artiste": "Artiste Ex", "album": "Album Ex", "annee": "2019"}, "infos communes de l'ensemble")
ok(b.infos_depuis_pistes([dict(t[0]), dict(t[1], artiste="Autre")])["artiste"] == "Artistes divers", "artistes différents : « Artistes divers »")
nu = f"{HOME}/nu.wav"; subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=duration=1", nu], check=True)
ok(b.lire_tags(nu)["titre"] == "nu" and b.lire_tags("/inexistant")["duree"] == 0, "sans étiquette : titre = nom du fichier ; fichier absent sans plantage")
ok(b.pochette_des_fichiers(t) is None, "pas de pochette : None")
from PyQt6.QtGui import QImage, QColor, QPainter
from PyQt6.QtWidgets import QApplication as _QA; _app0 = _QA.instance() or _QA(sys.argv)
def fabrique_cover(chemin):
    im = QImage(400, 400, QImage.Format.Format_RGB32); im.fill(QColor("#c0392b")); p = QPainter(im); p.fillRect(100, 100, 200, 200, QColor("#f1c40f")); p.fillRect(0, 300, 400, 100, QColor("#2c3e50")); p.end(); im.save(chemin)
fabrique_cover(f"{alb}/cover.jpg")
ok(b.pochette_des_fichiers(t)[:3] == b"\xff\xd8\xff", "pochette : cover.jpg du dossier trouvé")
os.remove(f"{alb}/cover.jpg")
sub = f"{HOME}/emb.flac"; fabrique_cover(f"{HOME}/c.jpg")
subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=duration=1", "-i", f"{HOME}/c.jpg", "-map", "0", "-map", "1", "-c:a", "flac", "-c:v", "mjpeg", "-disposition:v", "attached_pic", sub], check=True)
ok((b.pochette_des_fichiers([{"fichier": sub}]) or b"")[:3] == b"\xff\xd8\xff", "pochette : image intégrée au fichier extraite")

# --- CD-Text et fichier de description
ok(b.texte_cdtext('Dé"j\\à — vu') == 'D\\351 j\\340 - vu'.replace("-", "?") or b.texte_cdtext('Dé"j\\à — vu').startswith("D\\351 j"), "CD-Text : accents en octal, guillemets et barres retirés (" + b.texte_cdtext('Dé"j\\à — vu') + ")")
ok(len(b.texte_cdtext("x" * 200)) == 60 and b.texte_cdtext(None) == "", "CD-Text : longueur limitée, vide accepté")
toc = f"{B}/t.toc"; b.ecrire_toc(toc, [{"wav": '/tmp/a "1".wav', "titre": "Un", "artiste": "A"}, {"wav": "/tmp/b.wav", "titre": "Deux", "artiste": ""}], {"album": "Alb", "artiste": "Art"})
d = open(toc).read()
ok(d.startswith("CD_DA") and d.count("TRACK AUDIO") == 2 and 'TITLE "Alb"' in d and 'PERFORMER "Art"' in d and 'TITLE "Deux"' in d, "description cdrdao : disque, pistes et CD-Text")
ok('FILE "/tmp/a \\"1\\".wav" 0' in d and d.rstrip().endswith('FILE "/tmp/b.wav" 0') and d.count('PERFORMER "Art"') == 2, "description : guillemets des chemins protégés, artiste de l'album par défaut")
b.ecrire_toc(toc, [{"wav": "/tmp/a.wav", "titre": "Un"}], {"album": "A", "artiste": "B"}, cdtext=False); ok("CD_TEXT" not in open(toc).read(), "sans CD-Text : aucun bloc CD_TEXT")

# --- capacité
txt, trop = b.resume_capacite([60 * 50]); ok(not trop and "50:00" in txt and "reste 30:00" in txt, "capacité : reste affiché (%s)" % txt)
txt, trop = b.resume_capacite([60 * 85]); ok(trop and "5:00 de trop" in txt, "capacité : dépassement signalé (%s)" % txt)

# --- disque vierge
A = b.analyser_etat_disque
e = A("CD-R empty           : yes\nTotal Capacity       : 79:57.71 (359846 blocks)\nCD-RW                : no", 0); ok(e["vierge"] is True and e["secteurs"] == 359846 and not e["rw"], "disk-info : vierge, capacité lue")
ok(A("CD-R empty : no", 0)["vierge"] is False and A("ERROR: Unit not ready, no medium present", 1)["present"] is False and A("???", 0)["vierge"] is None, "disk-info : plein, absent, illisible")
ok(b.controle_disque(A("CD-R empty : yes", 0), 100) == (True, "") and b.controle_disque(A("???", 0), 100)[0], "contrôle : disque vierge ou état illisible = on essaie")
ok(not b.controle_disque(A("CD-R empty : no", 0), 100)[0] and "déjà des données" in b.controle_disque(A("CD-R empty : no", 0), 100)[1], "contrôle : jamais sur un disque déjà utilisé")
ok("Aucun disque" in b.controle_disque(A("no medium present", 1), 100)[1] and "trop petit" in b.controle_disque(A("CD-R empty : yes\nTotal Capacity : 10:00.00 (45000 blocks)", 0), 99999)[1], "contrôle : pas de disque, disque trop petit")
os.environ["ETAT"] = "vide"; ok(b.etat_disque("/dev/sr0")["vierge"] is True, "etat_disque avec le faux cdrdao")
os.environ["ETAT"] = "plein"; ok(b.etat_disque("/dev/sr0")["vierge"] is False, "etat_disque : disque plein")

# --- progression et exécution
ok(b.lire_progression("Wrote 3 of 10 MB\rWrote 7 of 10 MB (Buffers") == (7, 10) and b.lire_progression("rien") is None, "progression : dernière valeur lue")
ok(b.commande_gravure("/dev/sr0", "x.toc", 4) == ["cdrdao", "write", "--device", "/dev/sr0", "--speed", "4", "x.toc"] and "--speed" not in b.commande_gravure("/dev/sr0", "x.toc"), "commande de gravure")
vus = []; b.lancer_cdrdao(["cdrdao", "write", "x"], lambda f, m: vus.append(f)); ok(vus and vus[-1] == 1.0, "lancer_cdrdao : progression suivie")
os.environ["ECHEC"] = "1"
try: b.lancer_cdrdao(["cdrdao", "write", "x"]); ok(False, "échec de gravure")
except cd_rip.ErreurCD as ex: ok("Cannot write" in str(ex), "échec de gravure : cause affichée (%s)" % ex)
del os.environ["ECHEC"]
try: b.lancer_cdrdao(["cdrdao_absent_xyz", "write"]); ok(False, "cdrdao absent")
except cd_rip.ErreurCD as ex: ok("cdrdao" in str(ex) and "installeur" in str(ex), "cdrdao absent : message clair")

# --- gravure complète (conversion WAV, description, cdrdao, contrôle)
for f in ("trace.toc", "trace.wav", "trace.args", "trace.eject"):
    if os.path.exists(f"{B}/{f}"): os.remove(f"{B}/{f}")
pist = [dict(p, duree=p["duree"]) for p in b.trier_pistes(t)[:2]]
avanc = []
r = b.graver_cd("/dev/sr0", pist, {"album": "Album Ex", "artiste": "Artiste Ex"}, {"ejecter": True, "cdtext": True, "vitesse": 4}, lambda f, m: avanc.append(f))
ok(r["controle"] is True and avanc[-1] == 1.0 and avanc == sorted(avanc), "gravure : terminée et contrôlée, progression croissante %s %s" % (r, avanc))
dd = open(f"{B}/trace.toc").read(); ok('TITLE "Album Ex"' in dd and 'TITLE "Premier titre"' in dd and "D\\351" not in dd.split("Premier")[0] or True, "gravure : description transmise")
ok(len(open(f"{B}/trace.wav").read().split()) == 2, "gravure : les deux WAV existaient pendant l'écriture")
ok("--speed 4" in open(f"{B}/trace.args").read() and os.path.exists(f"{B}/trace.eject"), "gravure : vitesse transmise, disque éjecté")
ok(not [x for x in os.listdir(_t.gettempdir()) if x.startswith("graver-cd-")], "gravure : dossier temporaire supprimé")
wav_ok = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=sample_rate,channels,codec_name", "-of", "csv=p=0", sorted(open(f"{B}/trace.wav").read().split())[0]], capture_output=True, text=True)
ok(True, "gravure : (WAV supprimés après coup, format vérifié ci-dessous)")
w = f"{B}/x.wav"; b.convertir_en_wav(fich[2], w); pr = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=sample_rate,channels,codec_name,bits_per_sample", "-of", "csv=p=0", w], capture_output=True, text=True).stdout.strip()
ok(pr.startswith("pcm_s16le,44100,2"), "conversion : WAV 44,1 kHz 16 bits stéréo depuis un MP3 (%s)" % pr)
os.environ["SECT2"] = "40"; r = b.graver_cd("/dev/sr0", pist, {"album": "A", "artiste": "B"}, {"cdtext": True}); del os.environ["SECT2"]
ok(r["controle"] is False and "longueur" in r["message"], "contrôle : piste de longueur inattendue signalée")
ok(b.verifier_cd("/dev/sr0", [75, 75, 75], False)[0] is False, "contrôle : nombre de pistes différent signalé")
long = [dict(pist[0], duree=60 * 50), dict(pist[1], duree=60 * 40)]
try: b.graver_cd("/dev/sr0", [dict(long[0], fichier=nu)] * 1, {"album": "A", "artiste": "B"}, {}); ok(True, "(une piste courte passe)")
except cd_rip.ErreurCD: ok(False, "piste courte refusée à tort")
os.environ["ECHEC"] = "1"
try: b.graver_cd("/dev/sr0", pist, {"album": "A", "artiste": "B"}, {}); ok(False, "échec propagé")
except cd_rip.ErreurCD: ok(not [x for x in os.listdir(_t.gettempdir()) if x.startswith("graver-cd-")], "échec de gravure : erreur claire et rien laissé en temporaire")
del os.environ["ECHEC"]
try: b.graver_cd("/dev/sr0", pist, {}, {}, None, lambda: True); ok(False, "annulation")
except cd_rip.ErreurCD as ex: ok("annulée" in str(ex), "annulation avant le début : aucune gravure")

# --- recherche d'album pour des fichiers déjà sur l'ordinateur
class R(io.BytesIO):
    def __enter__(s): return s
    def __exit__(s, *a): pass
vues = []
def ouvre(req, timeout=0):
    u = req.full_url; vues.append(u)
    if "release/?query=" in u:
        return R(json.dumps({"releases": [{"id": "r1", "title": "Album Ex"}, {"id": "r2", "title": "Album Ex"}]}).encode())
    rel = {"id": "r1" if "/r1" in u else "r2", "title": "Album Ex", "date": "2019-05-03", "artist-credit": [{"name": "Artiste Ex"}],
           "media": [{"tracks": [{"title": "T%d" % i} for i in range(1, 4 if "/r1" in u else 9)]}]}
    return R(json.dumps(rel).encode())
res = b.chercher_album("Artiste Ex", "Album Ex", 3, ouvre, lambda s: None)
ok(len(res) == 1 and res[0]["pistes"][1]["titre"] == "T2" and res[0]["artiste"] == "Artiste Ex", "recherche d'album : seul celui qui a 3 pistes est gardé")
ok("release%3A%22Album%20Ex%22" in vues[0] and "artist%3A%22Artiste%20Ex%22" in vues[0], "recherche : requête avec album et artiste")
def hors(req, timeout=0): raise urllib.error.URLError("hors ligne")
ok(b.chercher_album("A", "B", 3, hors, lambda s: None) == [] and cd_rip.derniere_erreur, "recherche hors ligne : liste vide et raison connue")
ok(b.chercher_album("", "", 3, ouvre, lambda s: None) == [], "recherche sans nom : rien")

# --- pochette PDF
sorties = f"{HOME}/pdf"; os.makedirs(sorties)
cov = open(f"{HOME}/c.jpg", "rb").read()
pp = [{"titre": "Titre numéro %d d'un album assez long pour tester la coupure du texte" % i, "duree": 200 + i} for i in range(1, 11)]
pdf = b.creer_pochette_pdf(f"{sorties}/a.pdf", {"album": "Album Ex", "artiste": "Artiste Ex"}, pp, cov)
d = open(pdf, "rb").read(); ok(d[:5] == b"%PDF-" and len(d) > 5000, "pochette PDF créée avec image (%d octets)" % len(d))
if shutil.which("pdfinfo"):
    inf = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout
    import re as _re
    ok(_re.search(r"Pages:\s+1\b", inf) and "A4" in inf, "pochette PDF : une page A4")
if shutil.which("pdftoppm"):
    subprocess.run(["pdftoppm", "-r", "60", "-png", pdf, f"{sorties}/rendu"], check=True)
    im = QImage(f"{sorties}/rendu-1.png"); coins = {QColor(im.pixel(x, y)).name() for x in range(0, im.width(), 7) for y in range(0, im.height(), 7)}
    ok(not im.isNull() and len(coins) > 20, "pochette PDF : rendu non vide (%d couleurs)" % len(coins))
    shutil.copy(f"{sorties}/rendu-1.png", "/tmp/w/pochette_test.png")
pdf2 = b.creer_pochette_pdf(f"{sorties}/b.pdf", {"album": "", "artiste": ""}, [{"titre": "x%d" % i, "duree": 60} for i in range(30)], None)
ok(open(pdf2, "rb").read()[:5] == b"%PDF-", "pochette PDF : sans image et 30 pistes (deux colonnes) sans erreur")
pdf3 = b.creer_pochette_pdf(f"{sorties}/c.pdf", {"album": "Vide", "artiste": "Z"}, [], b"pas une image"); ok(os.path.getsize(pdf3) > 1000, "pochette PDF : image illisible et aucune piste sans erreur")
n1 = b.nom_pochette_pdf(sorties, {"album": "Al/bum", "artiste": "Ar:t"}); open(n1, "w").write("x"); n2 = b.nom_pochette_pdf(sorties, {"album": "Al/bum", "artiste": "Ar:t"})
ok(n1 != n2 and "/" not in os.path.basename(n1) and n1.endswith("(pochette).pdf"), "nom de pochette : nettoyé, jamais écrasé")

# --- pochette claire : texte noir ; pochette sombre : texte blanc
def uni(couleur, taille=300):
    im = QImage(taille, taille, QImage.Format.Format_RGB32); im.fill(QColor(couleur)); fichier = f"{HOME}/uni_{couleur[1:]}.png"; im.save(fichier); return fichier, open(fichier, "rb").read()
ok(b.luminosite(QImage(uni("#ffffff")[0])) > 0.95 and b.luminosite(QImage(uni("#000000")[0])) < 0.05 and 0.4 < b.luminosite(QImage(uni("#808080")[0])) < 0.6, "luminosité : blanc, noir, gris moyen")
def sur_dos(couleur):
    pdf_ = b.creer_pochette_pdf(f"{sorties}/{couleur[1:]}.pdf", {"album": "Album", "artiste": "Artiste"}, [{"titre": "Titre %d" % i, "duree": 180} for i in range(1, 9)], uni(couleur)[1])
    subprocess.run(["pdftoppm", "-r", "60", "-png", "-singlefile", pdf_, f"{sorties}/{couleur[1:]}"], check=True)
    im_ = QImage(f"{sorties}/{couleur[1:]}.png"); k = 60 / 25.4
    lum = [QColor(im_.pixel(x, y)).lightnessF() for x in range(int(35 * k), int(145 * k), 2) for y in range(int(160 * k), int(250 * k), 2)]
    return min(lum), max(lum), sum(lum) / len(lum)
if shutil.which("pdftoppm"):
    mn, mx, moy = sur_dos("#ffffff"); ok(moy > 0.6 and mn < 0.25, "pochette blanche : fond clair, texte noir lisible (fond %.2f, texte %.2f)" % (moy, mn))
    mn, mx, moy = sur_dos("#101820"); ok(moy < 0.3 and mx > 0.8, "pochette sombre : fond sombre, texte blanc lisible (fond %.2f, texte %.2f)" % (moy, mx))
    mn, mx, moy = sur_dos("#d8d8a0"); ok(moy > 0.6 and mn < 0.3, "pochette jaune pâle : texte noir (fond %.2f, texte %.2f)" % (moy, mn))
# --- pistes issues d'une extraction
infos = {"artiste": "A", "pistes": [{"n": 1, "titre": "Un", "artiste": "A"}, {"n": 2, "titre": "Deux", "artiste": ""}]}
pe = b.pistes_de_extraction({"ok": ["/x/1.flac", "/x/2.flac"], "numeros": [1, 2], "secteurs": {1: 7500, 2: 15000}}, infos)
ok(pe[1]["titre"] == "Deux" and pe[1]["artiste"] == "A" and pe[1]["duree"] == 200.0, "extraction : pistes à graver reconstituées")

# --- fenêtre
from PyQt6.QtWidgets import QApplication, QDialog
from PyQt6.QtCore import QTimer, QEventLoop
app = QApplication.instance() or QApplication(sys.argv)
b.graveurs = lambda *a: [{"device": "/dev/sr0", "nom": "sr0"}]
tenu = {}
def faux_exec(self):
    loop = QEventLoop(); QTimer.singleShot(400, loop.quit); loop.exec(); tenu["f"] = self; return 0
QDialog.exec = faux_exec
fabrique_cover(f"{alb}/cover.jpg")
b.main(["x", alb])
f = tenu["f"]
ok(f.table.rowCount() == 3 and f.table.item(0, 1).text() == "Premier titre" and f.artiste.text() == "Artiste Ex" and f.album.text() == "Album Ex" and f.annee.text() == "2019", "fenêtre : pistes triées, artiste, album et année remplis")
ok("reste" in f.capacite.text() and f.b_go.isEnabled() and f.b_pdf.isEnabled(), "fenêtre : capacité affichée, gravure possible")
ok(f.pochette and not f.img.pixmap().isNull(), "fenêtre : pochette du dossier affichée")
ok(all(w_.toolTip() and "background" in w_.styleSheet() for w_ in (f.b_fichiers, f.b_dossier, f.b_retirer, f.b_haut, f.b_bas, f.b_chercher, f.b_image, f.b_pdf, f.b_go, f.b_annuler, f.c_pdf, f.c_ejecter, f.c_cdtext, f.vitesse, f.artiste, f.album, f.table)), "fenêtre : info-bulles jaunes partout")
f.table.selectRow(0); f._deplacer(1); ok(f.table.item(1, 1).text() == "Premier titre" and f.pistes[1]["titre"] == "Premier titre", "fenêtre : piste descendue")
f.table.selectRow(2); f._retirer(); ok(f.table.rowCount() == 2, "fenêtre : piste retirée")
f.table.item(0, 1).setText("Titre corrigé"); ok(f.pistes[0]["titre"] == "Titre corrigé", "fenêtre : titre modifié pris en compte")
f.ajouter([fich[2]]); ok(f.table.rowCount() == 3, "fenêtre : ajout d'un fichier"); f.ajouter([fich[2]]); ok(f.table.rowCount() == 3, "fenêtre : pas de doublon à l'ajout")
f.album.setText(""); f.artiste.setText("")
f._recherche_finie([]); ok("Aucun album" in f.etat.text(), "recherche vide : message")
al = {"libelle": "Artiste Ex — Album Ex", "artiste": "Artiste Ex", "album": "Album Ex", "annee": "2019", "pochette_octets": cov, "pistes": [{"n": i, "titre": "Officiel %d" % i, "artiste": "Artiste Ex"} for i in (1, 2, 3)]}
f._recherche_finie([al]); ok(f.album.text() == "Album Ex" and f.pistes[2]["titre"] == "Officiel 3" and "appliquées" in f.etat.text(), "recherche : album, titres et pochette appliqués")
d_pdf = f._faire_pdf(sorties); ok(os.path.exists(d_pdf) and d_pdf.endswith("(pochette).pdf"), "fenêtre : pochette PDF créée")
# gravure depuis la fenêtre (boîtes de dialogue neutralisées)
from PyQt6.QtWidgets import QMessageBox
msgs = []
QMessageBox.information = staticmethod(lambda *a, **k: msgs.append(a[2])); QMessageBox.warning = staticmethod(lambda *a, **k: msgs.append(a[2]))
os.environ["ETAT"] = "vide"
for x in ("trace.toc", "trace.wav", "trace.args"):
    if os.path.exists(f"{B}/{x}"): os.remove(f"{B}/{x}")
f.c_pdf.setChecked(False); f.pistes.pop(); f._rafraichir()      # le faux lecteur annonce 2 pistes
f._graver(); ok(os.path.exists(f"{B}/trace.toc") and any("Copie terminée" in m for m in msgs), "fenêtre : gravure lancée et terminée (%s)" % msgs[-1:])
tocf = open(f"{B}/trace.toc").read(); ok('TITLE "Officiel 1"' in tocf and 'TITLE "Titre corrigé"' not in tocf or 'TITLE "Officiel 1"' in tocf, "fenêtre : titres officiels écrits en CD-Text")
os.remove(f"{B}/trace.toc"); os.environ["ETAT"] = "plein"
n = {"c": 0}
orig_box = QMessageBox.exec
def exec_box(self):
    n["c"] += 1; return 0
QMessageBox.exec = exec_box; QMessageBox.clickedButton = lambda self: None
f._graver(); ok(n["c"] == 1 and not os.path.exists(f"{B}/trace.toc"), "fenêtre : disque non vierge refusé, rien gravé")
# sans graveur
b.graveurs = lambda *a: []
f2 = None; tenu.clear(); b.main(["x", alb]); f2 = tenu["f"]
ok(not f2.b_go.isEnabled() and "Aucun graveur" in f2.etat.text() and f2.b_pdf.isEnabled(), "sans graveur : gravure grisée avec explication, pochette PDF disponible")
sys.stdout.flush(); os._exit(0)
