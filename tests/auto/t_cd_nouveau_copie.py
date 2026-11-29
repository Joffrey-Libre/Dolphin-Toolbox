import os as _o, tempfile as _t
# Extraction de CD : bouton « Nouveau CD » (réinitialisation et lecture automatique du disque suivant) et case « Faire une copie ».
import os, sys, shutil, subprocess, json, time
os.environ["QT_QPA_PLATFORM"] = "offscreen"; HOME = _t.mkdtemp(); os.environ["HOME"] = HOME
sys.path.insert(0, _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), "..", "..", "scripts"))
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
if not shutil.which("ffmpeg"): print("ÉCHEC ffmpeg est un prérequis de ce test"); sys.exit(1)
B = _t.mkdtemp()
def faux(nom, corps):
    open(f"{B}/{nom}", "w").write("#!/bin/bash\n" + corps); os.chmod(f"{B}/{nom}", 0o755)
faux("cdparanoia", '''
if [[ " $* " == *" -Q "* ]]; then
  [ -f "$B_SANS_DISQUE" ] && { echo "Unable to open disc." >&2; exit 1; }
  cat >&2 <<T
Table of contents (audio tracks only):
track        length               begin        copy pre ch
===========================================================
  1.      150 [00:02.00]        0 [00:00.00]    no   no  2
  2.      150 [00:02.00]      150 [00:02.00]    no   no  2
TOTAL      300 [00:04.00]    (audio only)
T
exit 0; fi
for a in "$@"; do last=$a; done
ffmpeg -nostdin -v error -y -f lavfi -i "sine=frequency=440:duration=2" -ar 44100 -ac 2 -c:a pcm_s16le -f wav "$last"
''')
faux("eject", 'echo "$@" >> "$B_TRACE"; exit 0')
faux("cdrdao", "exit 0")
os.environ["PATH"] = B + ":" + os.environ["PATH"]; os.environ["B_TRACE"] = B + "/eject.log"; os.environ["B_SANS_DISQUE"] = B + "/sans_disque"
import cd_rip, cd_burn
rep = {"releases": [{"id": "abc", "title": "Album d'exemple", "date": "2019-05-03", "artist-credit": [{"name": "Artiste Exemple"}],
                     "media": [{"tracks": [{"title": "Premier"}, {"title": "Second"}]}]}]}
cd_rip.interroger_musicbrainz = lambda toc, *a: rep
cd_rip.telecharger_pochette = lambda mbid, *a: None
from PyQt6.QtWidgets import QApplication, QDialog, QMessageBox
from PyQt6.QtCore import QTimer, QEventLoop
from PyQt6.QtGui import QImage, QColor
app = QApplication.instance() or QApplication(sys.argv)
def attendre(cond, secs=15):
    t0 = time.time()
    while time.time() - t0 < secs and not cond():
        loop = QEventLoop(); QTimer.singleShot(50, loop.quit); loop.exec()
    return cond()
tenu = {}
def faux_exec(self):
    tenu["f"] = self; return 0
QDialog.exec = faux_exec
vus_msgs = []
cd_rip.afficher_bilan = lambda *a, **k: vus_msgs.append("bilan")
cd_burn.graveurs = lambda *a: [{"device": "/dev/sr0", "nom": "sr0"}]

# --- sans graveur : la case est grisée avec la raison
cd_burn.graveurs = lambda *a: []
cd_rip.main(["x", "/dev/sr0"]); f0 = tenu["f"]
ok(not f0.c_copie.isEnabled() and not f0.c_copie.isChecked() and "indisponible" in f0.c_copie.text() and "graveur" in f0.c_copie.toolTip(), "sans graveur : « Faire une copie » grisée, raison dans l'info-bulle")
f0.attente.stop()
# --- avec graveur
cd_burn.graveurs = lambda *a: [{"device": "/dev/sr0", "nom": "sr0"}]
cd_rip.main(["x", "/dev/sr0"]); f = tenu["f"]
ok(attendre(lambda: f.table.rowCount() == 2), "lecture du CD au démarrage")
ok(f.c_copie.isEnabled() and "Faire une copie" in f.c_copie.text() and f.c_copie.toolTip() and "background" in f.c_copie.styleSheet(), "avec graveur : case « Faire une copie » active avec info-bulle jaune")
ok(f.b_relire.text() == "Nouveau CD" and f.b_relire.toolTip(), "bouton « Nouveau CD » présent avec info-bulle")
f.fmt.setCurrentIndex(max(0, f.fmt.findData("flac")))
f.c_paroles.setChecked(False); f.c_copie.setChecked(True); f.dest.setText(HOME + "/Musique")
# on neutralise la gravure réelle et la boîte « Insérez un CD vierge » (clic sur « Graver »)
gravures = []
cd_burn.graver_avec_dialogue = lambda parent, device, pistes, infos, reg: gravures.append((device, pistes, infos, reg)) or True
QMessageBox.exec = lambda self: 0
QMessageBox.clickedButton = lambda self: self.buttons()[0]
f.lancer()
ok(attendre(lambda: gravures, 30), "extraction puis gravure proposée")
ok(f.fait and gravures[0][0] == "/dev/sr0" and len(gravures[0][1]) == 2 and gravures[0][1][1]["titre"] == "Second" and gravures[0][1][0]["duree"] == 2.0, "copie : les 2 pistes extraites sont à graver, titres et durées justes")
ok(gravures[0][3] == {"ejecter": True, "cdtext": True}, "copie : éjection du CD gravé et CD-Text demandés")
pdfs = [os.path.join(r, x) for r, _d, fs in os.walk(HOME + "/Musique") for x in fs if x.endswith("(pochette).pdf")]
ok(len(pdfs) == 1 and open(pdfs[0], "rb").read()[:5] == b"%PDF-", "copie : pochette PDF créée dans le dossier de l'album")
ok(os.path.exists(B + "/eject.log"), "copie : le CD d'origine est éjecté avant de demander le CD vierge")
os.remove(B + "/eject.log")
# --- Nouveau CD : remise à zéro, éjection du disque terminé, attente puis lecture automatique
open(B + "/sans_disque", "w").write("x")
f.c_ejecter.setChecked(False)
f.nouveau_cd()
ok(f.table.rowCount() == 0 and "suivant" in f.titre.text() and f.barre.value() == 0 and f.statut.text() == "" and not f.b_go.isEnabled(), "Nouveau CD : écran remis à zéro")
ok(os.path.exists(B + "/eject.log"), "Nouveau CD : le disque terminé est éjecté (case « Éjecter » décochée)")
ok(attendre(lambda: not (f.thread and f.thread.isRunning())) and f.attente.isActive(), "Nouveau CD : attente d'un disque (minuteur actif)")
ok(f.fmt.currentData() == "flac" and f.dest.text() == HOME + "/Musique", "Nouveau CD : format et dossier gardés")
os.remove(B + "/sans_disque")
ok(attendre(lambda: (f._sonder() or True) and f.table.rowCount() == 2, 20) and not f.attente.isActive() and f.b_go.isEnabled(), "disque suivant inséré : lu tout seul, attente arrêtée")
ok(all(f.table.item(r, 0).checkState().value == 2 for r in range(2)) and "Album d'exemple" in f.titre.text(), "disque suivant : pistes cochées, titres trouvés")
from PyQt6.QtGui import QCloseEvent
f.closeEvent(QCloseEvent())
ok(not f.attente.isActive(), "fermeture : minuteur arrêté")
sys.stdout.flush(); os._exit(0)
