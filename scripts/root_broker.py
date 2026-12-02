#!/usr/bin/env python3
"""Courtier d'administration de la Boîte à outils Dolphin.

Lancé UNE seule fois par pkexec (polkit) : c'est la fenêtre d'autorisation du SYSTÈME qui demande le mot de passe, ce
programme et l'installeur ne le voient jamais. Il écoute ensuite sur un socket Unix privé (dossier en 700, fichier en 600)
les commandes que l'installeur lui envoie via root_run.py, les exécute en administrateur et renvoie leur sortie.

Sécurité :
 - n'accepte que les connexions du même utilisateur que celui qui a lancé pkexec (SO_PEERCRED, variable PKEXEC_UID) ;
 - s'arrête dès que l'installeur le demande, ou dès que le processus de l'installeur disparaît ;
 - ne garde rien sur le disque : le socket est supprimé à la sortie.

Usage : root_broker.py CHEMIN_DU_SOCKET PID_DE_L_INSTALLEUR"""
import json
import os
import socket
import struct
import subprocess
import sys
import threading

EN_TETE = struct.Struct(">cI")


def envoyer(conn, verrou, type_, donnees):
    with verrou:
        conn.sendall(EN_TETE.pack(type_, len(donnees)) + donnees)


def lire_exact(conn, n):
    morceaux = b""
    while len(morceaux) < n:
        bloc = conn.recv(n - len(morceaux))
        if not bloc:
            raise EOFError
        morceaux += bloc
    return morceaux


def pomper(flux, conn, verrou, type_):
    try:
        while True:
            bloc = os.read(flux.fileno(), 65536)
            if not bloc:
                break
            envoyer(conn, verrou, type_, bloc)
    except OSError:
        pass


def servir(conn, uid_autorise, arret):
    verrou = threading.Lock()
    try:
        pid, uid, _gid = struct.unpack("3i", conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i")))
        if uid not in (uid_autorise, 0):
            return
        taille = struct.unpack(">I", lire_exact(conn, 4))[0]
        if taille > 1 << 20:
            return
        requete = json.loads(lire_exact(conn, taille).decode("utf-8"))
        if requete.get("quit"):
            envoyer(conn, verrou, b"X", b"0")
            arret.set()
            return
        argv = requete.get("argv")
        if not isinstance(argv, list) or not argv or not all(isinstance(a, str) for a in argv):
            envoyer(conn, verrou, b"E", b"requete invalide\n")
            envoyer(conn, verrou, b"X", b"2")
            return
        try:
            p = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd="/")
        except FileNotFoundError:
            envoyer(conn, verrou, b"E", ("%s : commande introuvable\n" % argv[0]).encode())
            envoyer(conn, verrou, b"X", b"127")
            return
        except OSError as e:
            envoyer(conn, verrou, b"E", ("%s : %s\n" % (argv[0], e)).encode())
            envoyer(conn, verrou, b"X", b"126")
            return
        fils = [threading.Thread(target=pomper, args=(p.stdout, conn, verrou, b"O")),
                threading.Thread(target=pomper, args=(p.stderr, conn, verrou, b"E"))]
        for t in fils:
            t.start()
        for t in fils:
            t.join()
        envoyer(conn, verrou, b"X", str(p.wait()).encode())
    except (OSError, EOFError, ValueError):
        pass
    finally:
        try:
            conn.close()
        except OSError:
            pass


def parent_vivant(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def main():
    if len(sys.argv) != 3:
        return 2
    chemin, ppid = sys.argv[1], int(sys.argv[2])
    try:
        uid_autorise = int(os.environ.get("PKEXEC_UID", ""))
    except ValueError:
        return 2                                  # pas lancé par pkexec : on refuse de servir
    if os.geteuid() != 0:
        return 2
    try:
        os.unlink(chemin)
    except OSError:
        pass
    srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    ancien = os.umask(0o177)
    try:
        srv.bind(chemin)
    finally:
        os.umask(ancien)
    os.chown(chemin, uid_autorise, -1, follow_symlinks=False)
    os.chmod(chemin, 0o600)
    srv.listen(8)
    srv.settimeout(1.0)
    arret = threading.Event()
    try:
        while not arret.is_set() and parent_vivant(ppid):
            try:
                conn, _ = srv.accept()
            except socket.timeout:
                continue
            threading.Thread(target=servir, args=(conn, uid_autorise, arret), daemon=True).start()
    finally:
        srv.close()
        try:
            os.unlink(chemin)
        except OSError:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
