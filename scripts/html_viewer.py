#!/usr/bin/env python3
"""
Visualiseur HTML générique — affiche un fichier HTML local dans une
fenêtre native, sans barre d'adresse ni onglets (pas un navigateur).
Réutilisable par n'importe quel script du projet ayant besoin d'un
rapport visuel riche (comparaison de dossiers, doublons, etc.).

Usage : html_viewer.py <fichier.html> [titre_fenetre] [--button "Libellé|programme␟arg1␟arg2[|close]"]...

Chaque --button ajoute un bouton en bas de la fenêtre qui lance le programme
donné avec ses arguments (séparés par le caractère de contrôle \x1f, noté ␟
ci-dessus, jamais par des espaces : un chemin peut en contenir). Aucun shell
n'est utilisé. Avec « |close », la fenêtre se ferme après le clic ; sinon elle
reste ouverte.
"""
import os
import sys
import subprocess

try:
    from PyQt6.QtWidgets import (
        QApplication, QMainWindow, QWidget, QVBoxLayout,
        QHBoxLayout, QPushButton
    )
    from PyQt6.QtWebEngineWidgets import QWebEngineView
    from PyQt6.QtCore import QUrl
except ImportError:
    print("ERREUR: python3-pyqt6-webengine n'est pas installé.")
    print("Relancez install.sh (il installe ce qui manque), ou installez PyQt6 WebEngine (python3-pyqt6-webengine).")
    sys.exit(1)


from outils_commun import logo_boite


def run_command(argv):
    """Lance un programme avec ses arguments directement (pas de
    bash -c) - aucune chaîne shell n'est jamais reconstruite ni
    interprétée, donc aucun caractère spécial dans un chemin ou nom
    de fichier ne peut être interprété comme une commande."""
    log_dir = os.environ.get("XDG_RUNTIME_DIR") or os.path.expanduser("~/.cache")
    os.makedirs(log_dir, exist_ok=True)
    log_path = os.path.join(log_dir, "html-viewer-button.log")
    with open(log_path, "a") as log:
        log.write(f"\n===== Commande lancée =====\n{argv}\n")
        log.flush()
        subprocess.Popen(argv, stdout=log, stderr=subprocess.STDOUT)


def main():
    if len(sys.argv) < 2:
        print("Usage: html_viewer.py <fichier.html> [titre_fenetre] [--button \"Label|programme\\x1fargument1\\x1fargument2|close\"]...")
        sys.exit(1)

    path = sys.argv[1]
    title = "Rapport"
    buttons = []

    i = 2
    while i < len(sys.argv):
        arg = sys.argv[i]
        if arg == "--button" and i + 1 < len(sys.argv):
            spec = sys.argv[i + 1]
            parts = spec.split("|")
            if len(parts) >= 2:
                label = parts[0]
                # Le programme et ses arguments sont séparés par le
                # caractère de contrôle \x1f (jamais présent dans un
                # vrai chemin de fichier), pas par un espace - pour
                # rester correct même si un chemin contient lui-même
                # des espaces.
                argv = parts[1].split("\x1f")
                close_after = len(parts) >= 3 and parts[2] == "close"
                buttons.append((label, argv, close_after))
            i += 2
        else:
            title = arg
            i += 1

    app = QApplication(sys.argv)

    logo_boite(app)
    window = QMainWindow()
    window.setWindowTitle(title)
    window.resize(1000, 750)

    central = QWidget()
    layout = QVBoxLayout()
    layout.setContentsMargins(0, 0, 0, 0)
    central.setLayout(layout)

    view = QWebEngineView()
    view.load(QUrl.fromLocalFile(path))
    layout.addWidget(view, stretch=1)

    if buttons:
        bar = QWidget()
        bar_layout = QHBoxLayout()
        bar.setLayout(bar_layout)
        bar_layout.addStretch()
        for label, argv, close_after in buttons:
            btn = QPushButton(label)
            btn.setMinimumHeight(36)
            if not bar_layout.count() > 1:
                btn.setObjectName("primary")      # le premier bouton est l'action principale
            btn.setStyleSheet("padding: 6px 18px; font-weight: 600;")
            if close_after:
                btn.clicked.connect(lambda checked, a=argv: (run_command(a), window.close()))
            else:
                btn.clicked.connect(lambda checked, a=argv: run_command(a))
            bar_layout.addWidget(btn)
        layout.addWidget(bar)

    window.setCentralWidget(central)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
