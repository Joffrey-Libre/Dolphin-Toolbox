"""Éditeur seul (AppImage) : présentation de la Boîte à outils Dolphin sous KDE Plasma (2e lancement, une fois),
critères de l'assistant IA, téléchargement vérifié du zip (empreinte obligatoire, rien n'est installé)."""
import hashlib, http.server, io, os, sys, tempfile, threading, urllib.request, zipfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"; HOME = tempfile.mkdtemp(); os.environ["HOME"] = HOME
ICI = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(ICI, "..", "..", "scripts"); sys.path.insert(0, S)
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
import proposition_boite as P
import miseajour
import projet

# --- conditions
def os_release(contenu):
    f = os.path.join(HOME, "os-release-%d" % abs(hash(contenu))); open(f, "w").write(contenu); return f
FED, DEB, SUSE, ARCH = (os_release("ID=fedora\n"), os_release("ID=ubuntu\nID_LIKE=debian\n"),
                        os_release("ID=opensuse-tumbleweed\nID_LIKE=suse\n"), os_release("ID=manjaro\nID_LIKE=arch\n"))
KDE, GNOME = {"XDG_CURRENT_DESKTOP": "KDE"}, {"XDG_CURRENT_DESKTOP": "GNOME"}
ok(P.bureau_kde(KDE) and not P.bureau_kde(GNOME) and not P.bureau_kde({"XDG_CURRENT_DESKTOP": "X-Cinnamon"}), "KDE reconnu, GNOME et Cinnamon non")
MGA = os_release('ID=mageia\nID_LIKE="mandriva fedora"\n')
ok(P.concernee(KDE, FED) and P.concernee(KDE, DEB) and P.concernee(KDE, MGA), "KDE + Fedora, Ubuntu ou Mageia : concerné")
ok(not P.concernee(GNOME, FED), "GNOME : jamais proposé")
ok(not P.concernee(KDE, SUSE) and not P.concernee(KDE, ARCH), "openSUSE, Manjaro (pas encore pris en charge) : pas proposé")
ok(not P.a_proposer(1, KDE, FED), "premier lancement : rien (place à l'assistant des composants)")
ok(P.a_proposer(2, KDE, FED), "deuxième lancement sous KDE : proposé")
P.noter_montree(); ok(not P.a_proposer(3, KDE, FED), "déjà montrée : plus jamais d'elle-même")
os.remove(P._chemin())
os.makedirs(os.path.join(HOME, "Logiciels", "dolphin-scripts"))
ok(not P.concernee(KDE, FED), "Boîte à outils déjà installée : pas proposé"); os.rmdir(os.path.join(HOME, "Logiciels", "dolphin-scripts"))
ok(P.noter_lancement() == 1 and P.noter_lancement() == 2, "lancements comptés")
appels = []; P.proposer = lambda parent=None: appels.append(1)
os.environ.pop("DOLPHIN_COMPOSANTS", None); P.au_demarrage(); ok(not appels, "hors AppImage : jamais de fenêtre")

# --- assistant IA
ok(P.bilan_ia((16000, 12000, 100)) == (True, ""), "16 Go / 12 Go vidéo / 100 Go : convient")
ok(not P.bilan_ia((16000, 0, 100))[0] and "vidéo" in P.bilan_ia((16000, 0, 100))[1], "sans carte graphique : ne convient pas (mémoire vidéo)")
ok("vive" in P.bilan_ia((4000, 12000, 100))[1] and "disque" in P.bilan_ia((16000, 12000, 10))[1], "mémoire vive et disque vérifiés")
ram, vram, libre = P.materiel(); ok(ram > 0 and libre >= 0, "mesure du matériel")

# --- téléchargement vérifié (serveur local)
tampon = io.BytesIO()
with zipfile.ZipFile(tampon, "w") as z: z.writestr("Boite-a-outils-Dolphin-0.13.215/install.sh", "#!/bin/bash\n")
ZIP = tampon.getvalue(); NOM = "Boite-a-outils-Dolphin-0.13.215.zip"
srv_etat = {"corps": ZIP, "sha": hashlib.sha256(ZIP).hexdigest()}
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        corps = (srv_etat["sha"] + "  " + NOM + "\n").encode() if self.path.endswith(".sha256") else srv_etat["corps"]
        self.send_response(200); self.send_header("Content-Length", str(len(corps))); self.end_headers(); self.wfile.write(corps)
srv = http.server.HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
miseajour._ouvrir = lambda url, delai=30: urllib.request.urlopen("http://127.0.0.1:%d/%s" % (srv.server_port, url.rsplit("/", 1)[1]), timeout=delai)
base = "https://github.com/%s/releases/download/v0.13.215/" % projet.DEPOT_BOITE
INFOS = ("0.13.215", "https://github.com/x", {NOM: base + NOM, NOM + ".sha256": base + NOM + ".sha256", "Mode-d-emploi.pdf": base + "Mode-d-emploi.pdf"})
DL = os.path.join(HOME, "Téléchargements"); os.makedirs(DL)
ch = P.telecharger(DL, infos=INFOS)
ok(ch == os.path.join(DL, NOM) and open(ch, "rb").read() == ZIP, "zip vérifié rangé dans le dossier choisi")
ok(not os.path.exists(ch + ".part"), "pas de fichier partiel")
ch2 = P.telecharger(DL, infos=INFOS); ok(ch2.endswith("(2).zip") and open(ch, "rb").read() == ZIP, "un fichier déjà là n'est jamais écrasé")
os.remove(ch); os.remove(ch2)
srv_etat["sha"] = hashlib.sha256(b"autre").hexdigest()
try: P.telecharger(DL, infos=INFOS); ok(False, "empreinte fausse acceptée !")
except miseajour.ErreurTelechargement as e: ok("ne correspond pas" in str(e) and os.listdir(DL) == [], "empreinte fausse : refusé, rien ne reste")
srv_etat["corps"] = b"pas un zip" * 50; srv_etat["sha"] = hashlib.sha256(srv_etat["corps"]).hexdigest()
try: P.telecharger(DL, infos=INFOS); ok(False, "faux zip accepté !")
except miseajour.ErreurTelechargement as e: ok("zip" in str(e) and os.listdir(DL) == [], "fichier qui n'est pas un zip : refusé")
try: P.telecharger(DL, infos=("1", "", {NOM: base + NOM})); ok(False, "sans empreinte accepté !")
except miseajour.ErreurTelechargement as e: ok("empreinte" in str(e), "publication sans .sha256 : refusé")
autre = "https://github.com/pirate/depot/releases/download/v1/"
try: P.telecharger(DL, infos=("1", "", {NOM: autre + NOM, NOM + ".sha256": autre + NOM + ".sha256"})); ok(False, "autre dépôt accepté !")
except miseajour.ErreurTelechargement as e: ok("inattendue" in str(e), "fichier d'un autre dépôt : refusé")
try: P.telecharger(os.path.join(HOME, "nulle-part"), infos=INFOS); ok(False, "dossier inexistant accepté")
except miseajour.ErreurTelechargement as e: ok("dossier" in str(e), "dossier inexistant : refusé")

# --- fenêtre
for nom, _t in P.DIAPOS:
    for lg in ("fr", "en"):
        ok(os.path.isfile(os.path.join(S, "boite_outils", "%s-%s.jpg" % (nom, lg))), "image %s (%s)" % (nom, lg))
from PyQt6.QtWidgets import QApplication
app = QApplication([])
d = P.fenetre(None, (16000, 12000, 100))
ok(d.convient_ia and set(d.boutons) == {"rester", "page", "telecharger"}, "fenêtre : trois boutons, ordinateur compatible IA")
d.montrer(len(P.DIAPOS)); ok(d.diapo == 0, "carrousel : après la dernière image, retour à la première")
d.montrer(-1); ok(d.diapo == len(P.DIAPOS) - 1, "carrousel : flèche gauche depuis la première")
d2 = P.fenetre(None, (16000, 0, 100)); ok(not d2.convient_ia, "ordinateur sans carte graphique : encart orange")
src = open(os.path.join(S, "pdf_dialogs.py"), encoding="utf-8").read() + open(os.path.join(S, "pdf_page_picker.py"), encoding="utf-8").read()
ok("Découvrir la Boîte à outils Dolphin" in src and "proposition_boite.au_demarrage" in src, "bouton dans « À propos » et appel au démarrage")
ok("install.sh" not in open(os.path.join(S, "proposition_boite.py"), encoding="utf-8").read().split("def _telecharger_ui")[0]
   .split("def telecharger")[1], "le téléchargement ne lance jamais l'installation")
print("fin")
