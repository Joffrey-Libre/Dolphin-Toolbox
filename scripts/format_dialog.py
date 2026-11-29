#!/usr/bin/env python3
"""
Fenêtre unique de sélection pour le formatage rapide d'un périphérique
amovible : avertissement, choix du périphérique, libellé, système de
fichiers — le tout regroupé en un seul écran.

N'effectue AUCUNE action système : se contente de recueillir les choix
de l'utilisateur et de les afficher sur la sortie standard, sous la
forme :
    DEVICE=/dev/sdg
    FS=fat32
    LABEL=MaCle
    SIZE=14,9G        (taille et modèle affichés : format_removable.sh les
    MODEL=SanDisk      revérifie juste avant de formater, par sécurité)

Le script appelant (format_removable.sh) lit cette sortie et effectue
lui-même le formatage réel avec les droits administrateur.

Usage : format_dialog.py "<device1>|<size1>|<model1>" "<device2>|<size2>|<model2>" ...
"""
import sys

try:
    from PyQt6.QtWidgets import (
        QApplication, QDialog, QVBoxLayout, QHBoxLayout, QLabel,
        QComboBox, QLineEdit, QRadioButton, QButtonGroup, QPushButton,
        QGroupBox, QFrame, QMessageBox
    )
except ImportError:
    print("ERREUR: python3-pyqt6 n'est pas installé.", file=sys.stderr)
    print("Relancez install.sh (il installe ce qui manque), ou installez le paquet python3-pyqt6.", file=sys.stderr)
    sys.exit(2)


from outils_commun import TOOLTIP_QSS, info_bulle, logo_boite, encart


class FormatDialog(QDialog):
    def __init__(self, devices):
        super().__init__()
        self.devices = devices
        self.setWindowTitle("Formatage rapide d'un périphérique amovible")
        self.setMinimumWidth(480)
        self.build_ui()

    def build_ui(self):
        layout = QVBoxLayout()

        # ---- Avertissement ----
        warning = QLabel(
            "⚠️  ATTENTION : cette opération est IRRÉVERSIBLE.\n"
            "Toutes les données du périphérique choisi seront définitivement supprimées."
        )
        warning.setWordWrap(True)
        warning.setStyleSheet(
            encart("attention") + " font-weight: 600;"
        )
        layout.addWidget(warning)

        # ---- Choix du périphérique ----
        device_group = QGroupBox("Périphérique à formater")
        device_layout = QVBoxLayout()
        self.device_combo = QComboBox()
        info_bulle(self.device_combo, 'Périphérique amovible à effacer. Vérifiez bien son nom et sa taille : tout son contenu sera perdu.')
        for dev_path, size, model in self.devices:
            self.device_combo.addItem(f"{dev_path} — {model} ({size})", dev_path)
        device_layout.addWidget(self.device_combo)
        device_group.setLayout(device_layout)
        layout.addWidget(device_group)

        # ---- Libellé ----
        label_group = QGroupBox("Nom du disque (libellé)")
        label_layout = QVBoxLayout()
        self.label_edit = QLineEdit("USB")
        info_bulle(self.label_edit, 'Nom affiché pour le disque une fois formaté.')
        label_layout.addWidget(self.label_edit)
        label_group.setLayout(label_layout)
        layout.addWidget(label_group)

        # ---- Système de fichiers ----
        fs_group = QGroupBox("Système de fichiers")
        fs_layout = QVBoxLayout()
        self.fs_button_group = QButtonGroup(self)

        fs_options = [
            ("fat32", "FAT32 — compatible partout (Windows, Mac, Linux, TV...)"),
            ("exfat", "exFAT — compatible partout, sans limite de taille de fichier"),
            ("ext4", "ext4 — Linux uniquement, plus robuste"),
            ("ntfs", "NTFS — Windows, lecture seule sur Mac par défaut"),
        ]
        for i, (value, text) in enumerate(fs_options):
            radio = QRadioButton(text)
            if i == 0:
                radio.setChecked(True)
            radio.setProperty("fs_value", value)
            info_bulle(radio, {'fat32': 'Lisible partout (Windows, Mac, Linux, téléviseurs, autoradios), mais un fichier ne peut pas dépasser 4 Go.', 'exfat': 'Lisible partout sur ordinateur, sans limite de taille de fichier ; certains vieux appareils ne le lisent pas.', 'ext4': 'Format de Linux : robuste, mais Windows et Mac ne le lisent pas.', 'ntfs': 'Format de Windows ; sur Mac, lecture seule par défaut.'}[value])
            self.fs_button_group.addButton(radio)
            fs_layout.addWidget(radio)

        fs_group.setLayout(fs_layout)
        layout.addWidget(fs_group)

        # ---- Boutons ----
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(line)

        button_layout = QHBoxLayout()
        button_layout.addStretch()
        cancel_btn = QPushButton("Annuler")
        info_bulle(cancel_btn, 'Ferme la fenêtre sans rien effacer.')
        cancel_btn.clicked.connect(self.reject)
        format_btn = QPushButton("Formater"); format_btn.setObjectName("primary")
        info_bulle(format_btn, 'Efface TOUT le périphérique choisi, après une dernière confirmation.')
        format_btn.setStyleSheet("font-weight: 700; padding: 6px 20px;" + TOOLTIP_QSS)
        format_btn.clicked.connect(self.confirm_and_accept)
        button_layout.addWidget(cancel_btn)
        button_layout.addWidget(format_btn)
        layout.addLayout(button_layout)

        self.setLayout(layout)

    def confirm_and_accept(self):
        """Dernière confirmation explicite, qui redit précisément quel
        périphérique va être détruit - pas juste un avertissement
        générique en haut de la fenêtre, qui pourrait passer inaperçu
        si plusieurs périphériques sont branchés en même temps."""
        device, fs_value, label, size, model = self.get_result()
        model_text = self.device_combo.currentText()
        fs_labels = {"fat32": "FAT32", "exfat": "exFAT", "ext4": "ext4", "ntfs": "NTFS"}

        confirm = QMessageBox.warning(
            self, "Confirmer le formatage",
            f"Vous êtes sur le point de formater :\n\n"
            f"    {model_text}\n\n"
            f"Système de fichiers : {fs_labels.get(fs_value, fs_value)}\n"
            f"Nom du disque : {label}\n\n"
            f"TOUTES LES DONNÉES de ce périphérique seront DÉFINITIVEMENT "
            f"SUPPRIMÉES. Cette action est irréversible.\n\n"
            f"Confirmer le formatage de {device} ?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel
        )
        if confirm == QMessageBox.StandardButton.Yes:
            self.accept()

    def get_result(self):
        device = self.device_combo.currentData()
        idx = self.device_combo.currentIndex()
        size, model = self.devices[idx][1], self.devices[idx][2]
        label = self.label_edit.text().strip() or "USB"
        fs_value = "fat32"
        for btn in self.fs_button_group.buttons():
            if btn.isChecked():
                fs_value = btn.property("fs_value")
                break
        return device, fs_value, label, size, model


def main():
    if len(sys.argv) < 2:
        print("Usage: format_dialog.py \"<device>|<size>|<model>\" ...", file=sys.stderr)
        sys.exit(1)

    devices = []
    for arg in sys.argv[1:]:
        parts = arg.split("|", 2)
        if len(parts) == 3:
            devices.append((parts[0], parts[1], parts[2]))

    if not devices:
        print("Aucun périphérique fourni.", file=sys.stderr)
        sys.exit(1)

    _app = QApplication(sys.argv)         # garde la référence : sans elle, Qt ferme l'application

    logo_boite(_app)
    dialog = FormatDialog(devices)

    if dialog.exec() == QDialog.DialogCode.Accepted:
        device, fs_value, label, size, model = dialog.get_result()
        print(f"DEVICE={device}")
        print(f"FS={fs_value}")
        print(f"LABEL={label}")
        print(f"SIZE={size}")
        print(f"MODEL={model}")
        sys.exit(0)
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()
