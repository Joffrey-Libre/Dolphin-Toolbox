import os as _o, tempfile as _t
# Annulation fiable : programmes silencieux, qui ignorent SIGTERM, ou lents. Rien ne doit rester en route.
import os
import sys
import time
import threading
os.environ["QT_QPA_PLATFORM"] = "offscreen"; HOME = _t.mkdtemp(); os.environ["HOME"] = HOME
sys.path.insert(0, _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), "..", "..", "scripts"))
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
B = _t.mkdtemp()
def faux(nom, corps):
    open(f"{B}/{nom}", "w").write("#!/bin/bash\n" + corps); os.chmod(f"{B}/{nom}", 0o755)
faux("silencieux", 'echo $$ > "$PIDFILE"; sleep 60')
faux("tetu", 'trap "" TERM; echo $$ > "$PIDFILE"; while true; do sleep 1; done')
faux("lent", 'echo $$ > "$PIDFILE"; sleep 60; echo fini')
import cd_rip as c, cd_burn as b
def vivant(pid):
    try: os.kill(pid, 0)
    except OSError: return False
    # un processus zombie compte comme terminé
    try: return open(f"/proc/{pid}/stat").read().split(")")[1].split()[0] != "Z"
    except OSError: return False
def essai(nom, appel, delai_max):
    pf = f"{B}/{nom}.pid"; os.environ["PIDFILE"] = pf
    if os.path.exists(pf): os.remove(pf)
    arret = {"v": False}
    threading.Timer(1.0, lambda: arret.update(v=True)).start()
    t0 = time.time()
    try: appel(lambda: arret["v"]); err = None
    except c.ErreurCD as e: err = str(e)
    d = time.time() - t0
    pid = int(open(pf).read()) if os.path.exists(pf) else 0
    time.sleep(0.3)
    return err, d, pid
# 1. extraire_piste : cdparanoia silencieux
c_path = os.environ["PATH"]
faux("cdparanoia", 'exec "$SILENCIEUX" ')
os.environ["SILENCIEUX"] = f"{B}/silencieux"; os.environ["PATH"] = B + ":" + c_path
err, d, pid = essai("rip", lambda an: c.extraire_piste("/dev/sr0", 1, f"{B}/x.wav", False, None, an, 100), 6)
ok(err and "annulée" in err and d < 5 and pid and not vivant(pid), "extraction : annulation en silence (%.1f s), processus arrêté" % d)
# 2. cdparanoia qui ignore SIGTERM : arrêt de force
os.environ["SILENCIEUX"] = f"{B}/tetu"
t_term = c.terminer_processus
c.terminer_processus = lambda p, delai=3.0: t_term(p, 1.0)
err, d, pid = essai("tetu", lambda an: c.extraire_piste("/dev/sr0", 1, f"{B}/x.wav", False, None, an, 100), 8)
ok(err and d < 6 and pid and not vivant(pid), "extraction : programme qui ignore l'arrêt ordinaire tué de force (%.1f s)" % d)
c.terminer_processus = t_term
# 3. cdrdao silencieux
faux("cdrdao", 'exec "$SILENCIEUX"')
os.environ["SILENCIEUX"] = f"{B}/silencieux"
err, d, pid = essai("grav", lambda an: b.lancer_cdrdao(["cdrdao", "write", "x"], None, an), 6)
ok(err and "interrompue" in err and d < 5 and pid and not vivant(pid), "gravure : annulation en silence (%.1f s), cdrdao arrêté" % d)
# 4. conversion lente annulable
err, d, pid = essai("conv", lambda an: c.executer_annulable([f"{B}/lent"], an), 6)
ok(err and "annulée" in err and d < 5 and pid and not vivant(pid), "commande lente : annulable (%.1f s)" % d)
# 5. encodage : fichier partiel supprimé à l'annulation. Le faux ffmpeg répond à « -encoders » (FLAC disponible) ;
#    l'annulation doit donc porter sur l'encodage lui-même, pas sur la détection des encodeurs.
faux("ffmpeg", 'if [[ " $* " == *" -encoders "* ]]; then echo " A....D flac                 FLAC (Free Lossless Audio Codec)"; exit 0; fi\necho $$ > "$PIDFILE"; touch "${@: -1}"; sleep 60')
c._encodeurs = None
ok("flac" in c.encodeurs_disponibles() and c.format_disponible("flac"), "faux ffmpeg : détection des encodeurs rapide, FLAC annoncé")
wav = f"{B}/p.wav"; open(wav, "wb").write(b"x" * 200)
cible = f"{B}/sortie/a.flac"
err, d, pid = essai("enc", lambda an: c.encoder_piste(wav, cible, "flac", "max", {"title": "t"}, None, an), 6)
ok(err and "annulée" in err and d < 5 and pid and not os.path.exists(cible + ".partiel") and not os.path.exists(cible) and not vivant(pid),
   "encodage réellement annulé (%.1f s) : message d'annulation, aucun fichier partiel, rien en route" % d)
# 5b. groupe de processus : les enfants du programme sont arrêtés aussi
faux("parent", 'echo $$ > "$PIDFILE"; (sleep 60 & echo $! > "$PIDFILE.enfant"; wait) ; wait')
err, d, pid = essai("grp", lambda an: c.executer_annulable([f"{B}/parent"], an), 6)
enfant = int(open(f"{B}/grp.pid.enfant").read()) if os.path.exists(f"{B}/grp.pid.enfant") else 0
ok(err and pid and enfant and not vivant(pid) and not vivant(enfant), "groupe de processus : le programme et son enfant sont arrêtés (enfant %s)" % ("arrêté" if enfant and not vivant(enfant) else "VIVANT"))
# 5c. fin du programme entre le contrôle et l'arrêt : aucune erreur
import subprocess as _sp
p_ = _sp.Popen(["true"], start_new_session=True); p_.wait()
try: c.terminer_processus(p_); c.terminer_processus(p_); ok(True, "arrêt d'un programme déjà terminé (deux fois) : aucune erreur")
except Exception as e_: ok(False, "arrêt d'un programme déjà terminé : %r" % e_)
# 5d. ffmpeg qui ne répond pas à la détection des encodeurs : pas de blocage éternel, rien de retenu
c._encodeurs = None
def expire(*a, **k): raise _sp.TimeoutExpired("ffmpeg", 60)
ok(c.encodeurs_disponibles(expire) == set() and c._encodeurs is None, "détection des encodeurs sans réponse : délai de sécurité, rien retenu pour la prochaine fois")
c._encodeurs = None
# 6. conversion WAV de la gravure annulable
err, d, pid = essai("wav", lambda an: b.convertir_en_wav("in.flac", f"{B}/o.wav", annuler=an), 6)
ok(err and d < 5 and not vivant(pid), "gravure : conversion en WAV annulable")
# 7. le fonctionnement normal reste intact
faux("cdparanoia", 'echo "##: 0 [wrote] @ 588000" >&2; for a in "$@"; do l=$a; done; echo data > "$l"; head -c 300 /dev/zero > "$l"; exit 0')
vus = []; c.extraire_piste("/dev/sr0", 1, f"{B}/n.wav", False, lambda f: vus.append(f), None, 100)
ok(os.path.getsize(f"{B}/n.wav") == 300 and vus, "extraction normale : fichier écrit, progression lue")
faux("cdparanoia", 'echo "erreur de lecture" >&2; exit 1')
try: c.extraire_piste("/dev/sr0", 2, f"{B}/m.wav", False); ok(False, "échec de lecture")
except c.ErreurCD as e: ok("piste 2" in str(e) and "erreur de lecture" in str(e), "extraction en échec : message et dernière ligne du programme")
faux("cdrdao", 'printf "Wrote 5 of 10 MB\\rWrote 10 of 10 MB\\n"; exit 0')
v = []; b.lancer_cdrdao(["cdrdao"], lambda f, m: v.append(f)); ok(v and v[-1] == 1.0, "gravure normale : progression lue")
res = c.executer_annulable(["bash", "-c", "echo bonjour; echo erreur >&2; exit 3"]); ok(res.returncode == 3 and "bonjour" in res.stdout and "erreur" in res.stderr, "commande normale : code, sortie et erreurs rendus")
sys.stdout.flush(); os._exit(0)
