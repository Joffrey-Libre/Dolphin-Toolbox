"""Éditeur seul (AppImage) : annonce de mise à jour + téléchargement vérifié (empreinte SHA-256 obligatoire), sans rien remplacer."""
import hashlib
import http.server
import os
import sys
import tempfile
import threading
import time
os.environ["QT_QPA_PLATFORM"] = "offscreen"; HOME = tempfile.mkdtemp(); os.environ["HOME"] = HOME
ICI = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(ICI, "..", "..", "scripts"); sys.path.insert(0, S)
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
import miseajour, projet

ok(miseajour.MISE_A_JOUR_APPIMAGE and not miseajour.MISE_A_JOUR_INTEGREE, "mode AppImage : annonce + téléchargement, pas d'installeur de la boîte à outils")
ok(miseajour.actif() is True, "actif par défaut")
ok(miseajour.INTERVALLE_VERIF == 24 * 3600, "une vérification par jour")
miseajour.regler_actif(False); ok(miseajour.actif() is False, "case décochée : plus aucune vérification")
appels = []; miseajour.interroger = lambda *a, **k: appels.append(1) or ("9.9.9", "http://x", "")
ok(miseajour.verifier("0.1.0") is None and not appels, "désactivé : aucune requête réseau")
miseajour.regler_actif(True)

# --- fausse réponse de l'API : une fois par jour
NOM = "Editeur-PDF-avance-0.1.99-x86_64.AppImage"
fich = {NOM: "https://github.com/%s/releases/download/v0.1.99/%s" % (projet.DEPOT_GITHUB, NOM)}
fich[NOM + ".sha256"] = fich[NOM] + ".sha256"
miseajour.interroger = lambda *a, **k: appels.append(1) or ("0.1.99", "https://github.com/x/releases/tag/v0.1.99", "FR\n---\nEN", fich)
r = miseajour.verifier("0.1.14"); ok(r and r[0] == "0.1.99" and len(appels) == 1, "nouvelle version annoncée (1 requête)")
miseajour.verifier("0.1.14"); ok(len(appels) == 1, "pas de seconde requête dans la journée")
e = miseajour._etat(); e["derniere"] = time.time() - 25 * 3600; miseajour._ecrire(e)
miseajour.verifier("0.1.14"); ok(len(appels) == 2, "nouvelle requête après un jour")
ok(miseajour.verifier("0.1.99") is None and miseajour.verifier("0.2.0") is None, "pas d'annonce si on a déjà cette version ou une plus récente")
ok(miseajour._etat().get("fichiers", {}).get(NOM), "adresses des fichiers mémorisées")

# --- empreinte
h = hashlib.sha256(b"abc").hexdigest()
ok(miseajour.empreinte_attendue(h + "  " + NOM + "\n") == h, "lecture du .sha256")
ok(miseajour.empreinte_attendue("pas une empreinte") == "" and miseajour.empreinte_attendue(h[:60]) == "", "empreinte invalide refusée")

# --- adresses permises
ok(miseajour._adresse_permise("https://github.com/a/b") and miseajour._adresse_permise("https://objects.githubusercontent.com/x"), "GitHub accepté")
ok(not miseajour._adresse_permise("http://github.com/a") and not miseajour._adresse_permise("https://evil.example/a")
   and not miseajour._adresse_permise("https://github.com.evil.example/a") and not miseajour._adresse_permise("file:///etc/passwd"), "http, autres sites et file:// refusés")

# --- téléchargement simulé (serveur local, hôtes permis détournés vers 127.0.0.1)
contenu_ok = b"\x7fELF\x02\x01\x01\x00AI\x02" + os.urandom(300000)
contenu_mauvais = b"\x7fELF\x02\x01\x01\x00AI\x02" + os.urandom(1000)
etat_srv = {"corps": contenu_ok, "sha": hashlib.sha256(contenu_ok).hexdigest()}
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        corps = (etat_srv["sha"] + "  " + NOM + "\n").encode() if self.path.endswith(".sha256") else etat_srv["corps"]
        self.send_response(200); self.send_header("Content-Length", str(len(corps))); self.end_headers(); self.wfile.write(corps)
srv = http.server.HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
miseajour._adresse_permise = lambda u: u.startswith("http://127.0.0.1:%d/" % srv.server_port) or u.startswith("https://github.com/")
orig_ouvrir = miseajour._ouvrir
import urllib.request
miseajour._ouvrir = lambda url, delai=30: urllib.request.urlopen("http://127.0.0.1:%d%s" % (srv.server_port, "/" + url.rsplit("/", 1)[1]), timeout=delai)
DL = os.path.join(HOME, "Téléchargements"); os.makedirs(DL)
ok(miseajour.dossier_telechargements() == DL, "dossier Téléchargements trouvé")
ok(miseajour.dossier_propose() == DL, "dossier proposé : Téléchargements faute d'autre")
AUTRE = os.path.join(HOME, "Logiciels"); os.makedirs(AUTRE); os.environ["APPIMAGE"] = os.path.join(AUTRE, "ancienne.AppImage")
ok(miseajour.dossier_propose() == AUTRE, "dossier proposé : celui de l'AppImage actuelle")
miseajour.memoriser_dossier(DL); ok(miseajour.dossier_propose() == DL, "dernier dossier choisi mémorisé")
os.environ.pop("APPIMAGE")
suivi = []
chemin = miseajour.telecharger("0.1.99", lambda a, b: suivi.append((a, b)))
ok(chemin == os.path.join(DL, NOM) and os.path.getsize(chemin) == len(contenu_ok), "fichier vérifié rangé dans Téléchargements")
ok(os.access(chemin, os.X_OK) and not os.path.exists(chemin + ".part"), "exécutable, pas de fichier partiel")
ok(suivi and suivi[-1][0] == len(contenu_ok), "progression signalée")
os.remove(chemin)
ch2 = miseajour.telecharger("0.1.99", None, None, AUTRE)
ok(ch2 == os.path.join(AUTRE, NOM), "enregistré dans le dossier choisi"); os.remove(ch2)
try: miseajour.telecharger("0.1.99", None, None, os.path.join(HOME, "inexistant")); ok(False, "dossier inexistant accepté")
except miseajour.ErreurTelechargement as err: ok("dossier" in str(err), "dossier inexistant : refusé")
# empreinte fausse
etat_srv["sha"] = hashlib.sha256(b"autre").hexdigest()
try: miseajour.telecharger("0.1.99"); ok(False, "empreinte fausse acceptée !")
except miseajour.ErreurTelechargement as err: ok("ne correspond pas" in str(err), "empreinte fausse : refusé")
ok(os.listdir(DL) == [], "rien ne reste sur le disque après un refus")
# pas un AppImage, même avec la bonne empreinte
etat_srv["corps"] = b"#!/bin/sh\necho piege\n" * 100; etat_srv["sha"] = hashlib.sha256(etat_srv["corps"]).hexdigest()
try: miseajour.telecharger("0.1.99"); ok(False, "faux fichier accepté !")
except miseajour.ErreurTelechargement as err: ok("AppImage valide" in str(err), "fichier qui n'est pas une AppImage : refusé")
ok(os.listdir(DL) == [], "rien ne reste après ce refus non plus")
# empreinte absente de la publication
e = miseajour._etat(); e["fichiers"] = {NOM: fich[NOM]}; miseajour._ecrire(e)
try: miseajour.telecharger("0.1.99"); ok(False, "sans empreinte accepté !")
except miseajour.ErreurTelechargement as err: ok("empreinte" in str(err), "sans fichier .sha256 publié : refusé")
# adresse hors du dépôt du projet
e["fichiers"] = {NOM: "https://github.com/autre/depot/releases/download/v0.1.99/" + NOM, NOM + ".sha256": "https://github.com/autre/depot/releases/download/v0.1.99/" + NOM + ".sha256"}; miseajour._ecrire(e)
try: miseajour.telecharger("0.1.99"); ok(False, "autre dépôt accepté !")
except miseajour.ErreurTelechargement as err: ok("inattendue" in str(err), "fichier d'un autre dépôt : refusé")
# nom de version piégé
try: miseajour.telecharger("../../etc/passwd"); ok(False, "nom piégé accepté !")
except miseajour.ErreurTelechargement: ok(True, "version au nom piégé : refusée")
# annulation
e["fichiers"] = fich; miseajour._ecrire(e); etat_srv["corps"] = contenu_ok; etat_srv["sha"] = hashlib.sha256(contenu_ok).hexdigest()
try: miseajour.telecharger("0.1.99", None, lambda: True); ok(False, "annulation ignorée")
except miseajour.ErreurTelechargement as err: ok("annulé" in str(err) and os.listdir(DL) == [], "annulation : rien ne reste")

# --- interface (bandeau + fenêtre « À propos »)
from PyQt6.QtWidgets import QApplication
app = QApplication([])
src = open(os.path.join(S, "pdf_page_picker.py"), encoding="utf-8").read() + open(os.path.join(S, "pdf_dialogs.py"), encoding="utf-8").read()
ok('"Télécharger" if direct' in src and "telecharger_mise_a_jour" in src, "bandeau « Télécharger » et fenêtre de téléchargement présents")
ok("miseajour.disponible() and projet.DEPOT_GITHUB" in src, "boutons de recherche affichés dans « À propos »")
print("fin")
