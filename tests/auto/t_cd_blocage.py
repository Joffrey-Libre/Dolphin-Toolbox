import os as _o, tempfile as _t
# Lecture bloquée : une piste qui n'avance plus est abandonnée (le disque continue), une piste lue presque en entier est gardée,
# et l'arrêt garde les pistes déjà terminées.
import os, sys, time, shutil, subprocess
os.environ["QT_QPA_PLATFORM"] = "offscreen"; HOME = _t.mkdtemp(); os.environ["HOME"] = HOME
sys.path.insert(0, _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), "..", "..", "scripts"))
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
if not shutil.which("ffmpeg"): print("ÉCHEC ffmpeg est un prérequis de ce test"); sys.exit(1)
B = _t.mkdtemp()
def faux(nom, corps):
    open(f"{B}/{nom}", "w").write("#!/bin/bash\n" + corps); os.chmod(f"{B}/{nom}", 0o755)
# faux cdparanoia : -Q donne 3 pistes de 3 s ; la lecture dépend de $COMPORTEMENT_<n> (ok | bloque50 | bloque99 | lent)
faux("cdparanoia", '''
if [[ " $* " == *" -Q "* ]]; then cat >&2 <<T
Table of contents (audio tracks only):
track        length               begin        copy pre ch
===========================================================
  1.      225 [00:03.00]        0 [00:00.00]    no   no  2
  2.      225 [00:03.00]      225 [00:03.00]    no   no  2
  3.      225 [00:03.00]      450 [00:06.00]    no   no  2
TOTAL      675 [00:09.00]    (audio only)
T
exit 0; fi
for a in "$@"; do l=$a; q=$p; p=$a; done
n=$q; var="COMPORTEMENT_$n"; mode="${!var:-ok}"
ffmpeg -nostdin -v error -y -f lavfi -i "sine=frequency=440:duration=3" -ar 44100 -ac 2 -c:a pcm_s16le -f wav "$l"
case "$mode" in
  ok) echo "##: 0 [wrote] @ 264600" >&2 ;;
  bloque50) truncate -s 260000 "$l"; echo "##: 0 [wrote] @ 130000" >&2; sleep 60 ;;
  bloque99) truncate -s 520000 "$l"; echo "##: 0 [wrote] @ 262000" >&2; sleep 60 ;;
  lent) for i in 1 2 3 4 5 6; do echo "##: 0 [wrote] @ $((i*40000))" >&2; sleep 0.5; done ;;
esac
''')
os.environ["PATH"] = B + ":" + os.environ["PATH"]
import cd_rip as c
c.DELAI_BLOCAGE = 1.5
pistes = c.lire_toc("/dev/sr0")
# 1. blocage détecté, avec la part déjà lue
os.environ["COMPORTEMENT_1"] = "bloque50"
t0 = time.time()
try: c.extraire_piste("/dev/sr0", 1, f"{B}/a.wav", False, None, None, 225); ok(False, "blocage non détecté")
except c.PisteBloquee as e: ok(0.4 < e.fraction < 0.6 and time.time() - t0 < 6 and "n'avance plus" in str(e), "blocage détecté après le délai, part lue ≈ %.0f %%" % (e.fraction * 100))
ok(isinstance(c.PisteBloquee("x"), c.ErreurCD), "PisteBloquee est une ErreurCD (les autres pistes continuent)")
# 2. une lecture lente mais qui avance n'est jamais interrompue, même si elle dépasse le délai au total
os.environ["COMPORTEMENT_1"] = "lent"; c.DELAI_BLOCAGE = 1.2
t0 = time.time(); c.extraire_piste("/dev/sr0", 1, f"{B}/b.wav", False, None, None, 225)
ok(time.time() - t0 > 2.5 and os.path.getsize(f"{B}/b.wav") > 100000, "lecture lente qui avance : jamais interrompue (%.1f s, plus que le délai)" % (time.time() - t0))
c.DELAI_BLOCAGE = 1.5
# 3. extraction complète : piste 1 ok, piste 2 bloquée à mi-piste (abandonnée), piste 3 bloquée presque à la fin (gardée)
os.environ.update(COMPORTEMENT_1="ok", COMPORTEMENT_2="bloque50", COMPORTEMENT_3="bloque99")
infos = c.infos_par_defaut(3); infos.update(artiste="Art", album="Alb")
reg = {"format": "flac", "qualite": "max", "dossier": HOME + "/Musique", "modele": c.DEFAUTS["modele"], "pochette": False, "ejecter": True, "verification": False, "paroles": False}
res = c.extraire_cd("/dev/sr0", pistes, infos, [1, 2, 3], reg)
ok([os.path.basename(f)[:2] for f in res["ok"]] == ["01", "03"] and [e[0] for e in res["erreurs"]] == [2] and res["incompletes"] == [3], "piste 2 abandonnée, pistes 1 et 3 gardées, piste 3 marquée incomplète")
ok(all(os.path.getsize(f) > 1000 for f in res["ok"]), "fichiers de la piste complète et de la piste incomplète bien écrits")
dur = lambda f: float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout)
ok(2.5 < dur(res["ok"][1]) < 3.0 and 2.9 < dur(res["ok"][0]) < 3.1, "piste incomplète : un peu plus courte (%.2f s au lieu de 3)" % dur(res["ok"][1]))
bt = c.bilan_texte(res, 3)
ok("incomplète" in bt and "piste 2" in bt and "2 piste(s) sur 3" in bt, "bilan : piste incomplète et piste en échec expliquées")
ok(not [x for x in os.listdir(HOME + "/Musique") if x.startswith(".extraction-")], "dossier temporaire supprimé")
# 4. arrêt pendant une piste bloquée : les pistes déjà terminées sont gardées et signalées
os.environ.update(COMPORTEMENT_1="ok", COMPORTEMENT_2="bloque50", COMPORTEMENT_3="ok"); c.DELAI_BLOCAGE = 0
reg2 = dict(reg, dossier=HOME + "/Musique2")
debut = time.time()
def arret(): return os.path.exists(f"{HOME}/Musique2") and time.time() - debut > 4
try: c.extraire_cd("/dev/sr0", pistes, infos, [1, 2, 3], reg2, None, arret); ok(False, "arrêt")
except c.ErreurCD as e:
    r = getattr(e, "resultat", None)
    ok(r and len(r["ok"]) == 1 and os.path.exists(r["ok"][0]) and "annulée" in str(e), "arrêt : la piste 1 déjà terminée est gardée et signalée à l'appelant")
# 5. fenêtre : message après un arrêt
from PyQt6.QtWidgets import QApplication, QDialog
app = QApplication.instance() or QApplication(sys.argv)
tenu = {}
QDialog.exec = lambda self: tenu.update(f=self) or 0
rep = {"releases": []}; c.interroger_musicbrainz = lambda toc, *a: rep; c.telecharger_pochette = lambda *a: None
c.main(["x", "/dev/sr0"]); f = tenu["f"]; f.attente.stop()
f._extraction_finie({"ok": ["/x/01.flac"], "dossier": "/x/Album"}, "Extraction annulée.", 3)
ok("1 piste(s) déjà terminée(s) sont gardée(s)" in f.statut.text() and "/x/Album" in f.statut.text(), "fenêtre : après l'arrêt, les pistes gardées et leur dossier sont indiqués")
f._extraction_finie(None, "Erreur inattendue", 3); ok("gardée" not in f.statut.text(), "fenêtre : rien n'est affirmé quand aucune piste n'est terminée")
sys.stdout.flush(); os._exit(0)
