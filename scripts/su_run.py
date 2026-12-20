#!/usr/bin/env python3
"""Exécute une commande en administrateur via « su -c », avec le mot de passe
de root lu sur l'entrée standard (première ligne). Sert aux systèmes sans
sudo configuré (Mageia, Debian). Usage : su_run.py COMMANDE [ARGS…]
Code de sortie : celui de la commande ; 125 = mot de passe refusé."""
import os, pty, re, select, shlex, signal, sys, time

# su (via systemd) peut émettre des séquences de contrôle de terminal (ex. OSC 3008) :
# on les retire pour ne pas polluer les journaux.
ESC_SEQ = re.compile(r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b\[[0-9;?]*[ -/]*[@-~]")

def main():
    if len(sys.argv) < 2:
        return 2
    pw = sys.stdin.readline().rstrip("\n")
    cmd = " ".join(shlex.quote(a) for a in sys.argv[1:])
    pid, fd = pty.fork()
    if pid == 0:
        if os.environ.get("APPDIR_EDITEUR"):       # AppImage : su et la commande lancée n'utilisent pas ses bibliothèques
            ici = os.environ["APPDIR_EDITEUR"]
            for k in ("PATH", "LD_LIBRARY_PATH"):
                os.environ[k] = ":".join(x for x in os.environ.get(k, "").split(":") if x and not os.path.realpath(x).startswith(ici + os.sep))
            if not os.environ["PATH"]:
                os.environ["PATH"] = "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
            else:
                os.environ["PATH"] += ":/usr/sbin:/sbin"
            for k in ("PYTHONHOME", "PYTHONPATH", "QT_PLUGIN_PATH", "TESSDATA_PREFIX", "GS_LIB", "GS_OPTIONS"):
                os.environ.pop(k, None)
        os.execvp("su", ["su", "-c", cmd, "root"])
    sent = False
    buf = b""
    denied = False
    first = True
    pending = ""
    t_sent = None
    verify = sys.argv[1:] == ["true"]     # simple vérification du mot de passe : délai court
    while True:
        r, _, _ = select.select([fd], [], [], 30 if not verify else 5)
        if not r:
            if not sent:
                break
            if verify and t_sent and time.time() - t_sent > 15:
                os.kill(pid, signal.SIGKILL)      # su muet : on abandonne
                denied = True
                break
            continue
        try:
            data = os.read(fd, 4096)
        except OSError:
            break
        if not data:
            break
        if not sent:
            buf += data
            if b":" in buf:
                os.write(fd, (pw + "\n").encode())
                sent = True
                t_sent = time.time()
                buf = b""
            continue
        txt = pending + data.decode(errors="replace")
        pending = ""
        txt = ESC_SEQ.sub("", txt)
        k = txt.rfind("\x1b")
        if k != -1 and len(txt) - k < 400:      # séquence peut-être coupée entre deux lectures
            pending, txt = txt[k:], txt[:k]
        if first:
            txt = txt.lstrip("\r\n")      # retour à la ligne de la saisie du mot de passe
            if not txt:
                continue
            first = False
        if "su:" in txt and not denied and ("chec" in txt.lower() or "fail" in txt.lower() or "incorrect" in txt.lower() or "authent" in txt.lower()):
            denied = True
        sys.stdout.write(txt.replace("\r", ""))
        sys.stdout.flush()
    if pending:
        sys.stdout.write(ESC_SEQ.sub("", pending).replace("\x1b", "").replace("\r", ""))
    _, status = os.waitpid(pid, 0)
    code = os.waitstatus_to_exitcode(status)
    if denied and code != 0:
        return 125
    return code

sys.exit(main())
