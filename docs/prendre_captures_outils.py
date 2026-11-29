#!/usr/bin/env python3
"""Captures des fenêtres « Droits d'accès », « Chiffrement GnuPG », « Extraire un CD audio » et « Graver un CD audio » (avec sa pochette PDF) (éléments, comptes, clés et album FICTIFS).
Usage : python3 prendre_captures_outils.py [dossier]. Nécessite PyQt6 et gpg."""
import os, subprocess, sys, tempfile, getpass
os.environ["QT_QPA_PLATFORM"] = "offscreen"
ICI = os.path.dirname(os.path.abspath(__file__))
SORTIE = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(ICI, "captures")
os.environ["HOME"] = tempfile.mkdtemp()
GH = tempfile.mkdtemp(prefix="g", dir="/tmp"); os.chmod(GH, 0o700); os.environ["GNUPGHOME"] = GH
sys.path.insert(0, os.path.join(os.path.dirname(ICI), "scripts"))
from PyQt6.QtWidgets import QApplication, QDialog
app = QApplication([])
suite = []
def prise(nom):
    def exec_(self):
        app.processEvents(); self.show(); app.processEvents()
        self.grab().save(os.path.join(SORTIE, nom + ".png")); print("  capture :", nom, flush=True)
        return 1 if nom.startswith("43") else 0       # l'explication est validée, les autres fenêtres sont fermées
    return exec_
def avec(noms, fonction):
    """Remplace QDialog.exec : chaque fenêtre ouverte est photographiée sous le nom suivant de la liste."""
    liste = list(noms)
    def exec_(self):
        return prise(liste.pop(0) if liste else "inutile")(self)
    QDialog.exec = exec_
    fonction()
d = "/tmp/Documents-exemple"; os.makedirs(d, exist_ok=True)
# --- droits d'accès : élément et comptes fictifs
import file_rights as fr
fichier = os.path.join(d, "Lettre-exemple.pdf"); open(fichier, "w").write("x")
getpass.getuser = lambda: "alice"
fr.utilisateurs = lambda: ["alice", "bob", "root"]
fr.groupes = lambda: ["alice", "famille", "root"]
fr.lire = lambda c: {"proprietaire": "root", "groupe": "root", "mode": 0o644, "dossier": False}
avec(["41-droits-fenetre"], lambda: fr.main([fichier]))
avec(["42-droits-avertissement"], lambda: fr.demander_proprietaire(None, "root", False, False))
# --- chiffrement : une clé de démonstration dans un trousseau jetable
subprocess.run(["gpg", "--batch", "--pinentry-mode", "loopback", "--passphrase", "demo", "--quick-gen-key",
                "Marie Exemple <marie@example.org>", "default", "default", "never"], capture_output=True)
import file_crypt as fc
fc.commande_installer_kleopatra = lambda *a: "sudo dnf install kleopatra"      # capture de référence : Fedora
note = os.path.join(d, "Note-exemple.txt"); open(note, "w").write("exemple")
avec(["43-chiffrer-explication", "44-chiffrer-fenetre"], lambda: fc.main(["encrypt", note]))
# --- extraction de CD : faux lecteur, album et pochette fictifs
from PyQt6.QtCore import QEventLoop, QTimer
from PyQt6.QtGui import QImage, QPainter, QLinearGradient, QColor, QFont
bac = tempfile.mkdtemp(); fake = os.path.join(bac, "cdparanoia")
secteurs = [16488, 15000, 18750, 14250, 20100]
lignes = "\n".join("  %d.    %d [00:00.00]    %d [00:00.00]    no   no  2" % (i + 1, n, sum(secteurs[:i])) for i, n in enumerate(secteurs))
open(fake, "w").write("#!/bin/bash\ncat >&2 <<T\n" + lignes + "\nT\n"); os.chmod(fake, 0o755)
os.environ["PATH"] = bac + ":" + os.environ["PATH"]
import cd_rip as cr
img = QImage(500, 500, QImage.Format.Format_RGB32); pt = QPainter(img); gr = QLinearGradient(0, 0, 500, 500)
gr.setColorAt(0, QColor("#1f4e79")); gr.setColorAt(1, QColor("#e8a33d")); pt.fillRect(0, 0, 500, 500, gr)
pt.setPen(QColor("white")); pt.setFont(QFont("DejaVu Sans", 38, QFont.Weight.Bold)); pt.drawText(40, 270, "Album"); pt.drawText(40, 330, "d'exemple"); pt.end()
jpg = os.path.join(bac, "c.jpg"); img.save(jpg, "JPG"); octets = open(jpg, "rb").read()
titres = ["Premier titre", "Au bord de l'eau", "Chanson d'exemple", "Interlude", "Dernier titre"]
rep = {"releases": [{"id": "x", "title": "Album d'exemple", "date": "2019-05-03", "artist-credit": [{"name": "Artiste Exemple"}],
                     "media": [{"tracks": [{"title": t} for t in titres]}]}]}
cr.interroger_musicbrainz = lambda toc, *a: rep
cr.telecharger_pochette = lambda mbid, *a: octets
def exec_cd(self):
    boucle = QEventLoop(); QTimer.singleShot(2500, boucle.quit); boucle.exec()
    self.grab().save(os.path.join(SORTIE, "45-extraction-cd.png")); print("  capture : 45-extraction-cd", flush=True); return 0
QDialog.exec = exec_cd
open(os.path.join(bac, "cdrdao"), "w").write("#!/bin/bash\nexit 0\n"); os.chmod(os.path.join(bac, "cdrdao"), 0o755)
import cd_burn as cb
cb.graveurs = lambda *a: [{"device": "/dev/sr0", "nom": "sr0"}]          # graveur fictif : la case « Faire une copie » est active
cr.main(["x", "/dev/sr0"])
# --- gravure : musique fictive (sons de synthèse), graveur fictif, pochette PDF
import shutil
musique = os.path.join(tempfile.mkdtemp(), "Album d'exemple"); os.makedirs(musique)
for i, t in enumerate(titres, 1):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=%d:duration=%d" % (300 + 40 * i, 170 + 17 * i),
                    "-metadata", "title=" + t, "-metadata", "artist=Artiste Exemple", "-metadata", "album=Album d'exemple", "-metadata", "track=%d" % i,
                    "-metadata", "date=2019", os.path.join(musique, "%02d.flac" % i)], check=True)
shutil.copy(jpg, os.path.join(musique, "cover.jpg"))
def exec_gr(self):
    boucle = QEventLoop(); QTimer.singleShot(2500, boucle.quit); boucle.exec()
    self.grab().save(os.path.join(SORTIE, "46-graver-cd.png")); print("  capture : 46-graver-cd", flush=True)
    pdf = self._faire_pdf(tempfile.mkdtemp())
    subprocess.run(["pdftoppm", "-r", "80", "-png", "-singlefile", pdf, os.path.join(SORTIE, "47-pochette-pdf")], check=True)
    print("  capture : 47-pochette-pdf", flush=True); return 0
QDialog.exec = exec_gr
cb.main(["x", musique])
# --- installeur sans lecteur de CD/DVD : ligne grisée avec explication et case « Installer quand même »
import re as _re
import install_choice as ic
_src = open(os.path.join(os.path.dirname(ICI), "install.sh"), encoding="utf-8").read()
_cat = _re.search(r"CATALOG_EOF'?\n(.*?)\nCATALOG_EOF", _src, _re.S).group(1)
_lignes = [l for l in _cat.split("\n") if l.split("\t")[0] in ("video", "audio", "cd_rip")]
_lignes = [(l.split("\t")[:6] + ["blocked", "aucun lecteur de CD/DVD n'a été détecté sur cet ordinateur, c'est la raison pour laquelle cette option est grisée. "
           "Vous pouvez l'installer quand même (lecteur externe branché plus tard, par exemple).", "force"]) if l.startswith("cd_rip") else l.split("\t") for l in _lignes]
_tsv = os.path.join(tempfile.mkdtemp(), "c.tsv"); open(_tsv, "w", encoding="utf-8").write("\n".join("\t".join(l) for l in _lignes) + "\n")
_dlg = ic.ChoiceDialog(ic.load_catalog(_tsv)); _dlg.resize(680, 430); _dlg.show(); app.processEvents()
_dlg.grab().save(os.path.join(SORTIE, "48-installeur-sans-lecteur.png")); print("  capture : 48-installeur-sans-lecteur", flush=True)
sys.stdout.flush(); os._exit(0)
