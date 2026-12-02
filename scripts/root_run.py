#!/usr/bin/env python3
"""Exécute une commande en administrateur par l'intermédiaire de root_broker.py (voir ce fichier).
Usage : root_run.py COMMANDE [ARGS…]   |   root_run.py --quit
Le socket est donné par la variable DOLPHIN_ROOT_SOCK. Code de sortie : celui de la commande (125 = courtier injoignable)."""
import json
import os
import socket
import struct
import sys

EN_TETE = struct.Struct(">cI")


def lire_exact(conn, n):
    morceaux = b""
    while len(morceaux) < n:
        bloc = conn.recv(n - len(morceaux))
        if not bloc:
            raise EOFError
        morceaux += bloc
    return morceaux


def main():
    chemin = os.environ.get("DOLPHIN_ROOT_SOCK", "")
    if len(sys.argv) < 2 or not chemin:
        sys.stderr.write("root_run : socket ou commande manquants\n")
        return 125
    requete = {"quit": True} if sys.argv[1:] == ["--quit"] else {"argv": sys.argv[1:]}
    donnees = json.dumps(requete).encode("utf-8")
    try:
        conn = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        conn.connect(chemin)
        conn.sendall(struct.pack(">I", len(donnees)) + donnees)
        while True:
            type_, taille = EN_TETE.unpack(lire_exact(conn, EN_TETE.size))
            bloc = lire_exact(conn, taille) if taille else b""
            if type_ == b"O":
                sys.stdout.buffer.write(bloc)
                sys.stdout.buffer.flush()
            elif type_ == b"E":
                sys.stderr.buffer.write(bloc)
                sys.stderr.buffer.flush()
            elif type_ == b"X":
                return int(bloc.decode() or 0)
    except (OSError, EOFError, ValueError, BrokenPipeError):
        return 125


if __name__ == "__main__":
    sys.exit(main())
