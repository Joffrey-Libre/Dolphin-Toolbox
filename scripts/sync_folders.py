#!/usr/bin/env python3
"""
Synchronisation de deux dossiers, en mode Miroir ou Bidirectionnel,
avec filtre d'exclusion par extension et aperçu visuel (miniatures)
systématique avant toute action - jamais rien n'est fait sans
validation explicite. Suppression toujours vers la corbeille.

Usage : sync_folders.py <dossier_source>
"""
import sys
import os
import subprocess
import fnmatch

try:
    from PyQt6.QtWidgets import (
        QApplication, QDialog, QVBoxLayout, QHBoxLayout, QLabel,
        QLineEdit, QPushButton, QRadioButton, QButtonGroup,
        QFormLayout, QFileDialog, QTableWidget, QTableWidgetItem,
        QMessageBox, QProgressDialog, QFileIconProvider
    )
    from PyQt6.QtCore import Qt, QFileInfo
    from PyQt6.QtGui import QPixmap
except ImportError:
    print("ERREUR: python3-pyqt6 n'est pas installé.", file=sys.stderr)
    print(__import__("projet").CONSEIL_PYQT, file=sys.stderr)
    sys.exit(2)


DEFAULT_EXCLUDED = ".tmp,.temp,.log,.cache,Thumbs.db,.DS_Store,desktop.ini,~*,.swp,.bak"
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}
RAW_EXTS = {".nef", ".cr2", ".cr3", ".arw", ".raf", ".orf", ".rw2", ".dng"}


from outils_commun import TOOLTIP_QSS, info_bulle, logo_boite, couleur


def extract_raw_preview(filepath):
    """Extrait la miniature JPEG intégrée d'un fichier RAW. Renvoie
    un QPixmap ou None si l'extraction échoue."""
    try:
        result = subprocess.run(
            ["exiftool", "-b", "-PreviewImage", filepath],
            capture_output=True, timeout=10
        )
        if result.returncode == 0 and result.stdout:
            pix = QPixmap()
            if pix.loadFromData(result.stdout, "JPEG"):
                return pix
    except Exception:
        pass
    return None


def is_excluded(filename, patterns):
    """Vérifie si un nom de fichier correspond à un des motifs
    d'exclusion (extensions ou motifs avec *)."""
    for pattern in patterns:
        pattern = pattern.strip()
        if not pattern:
            continue
        if pattern.startswith("."):
            if filename.lower().endswith(pattern.lower()):
                return True
        elif fnmatch.fnmatch(filename, pattern):
            return True
        elif filename == pattern:
            return True
    return False


def scan_folder(folder, excluded_patterns):
    """Scanne récursivement un dossier, renvoie un dict
    {chemin_relatif: (mtime, taille)} en ignorant les fichiers exclus."""
    result = {}
    for root, _dirs, files in os.walk(folder):
        for name in files:
            if is_excluded(name, excluded_patterns):
                continue
            full_path = os.path.join(root, name)
            rel_path = os.path.relpath(full_path, folder)
            try:
                stat = os.stat(full_path)
                result[rel_path] = (stat.st_mtime, stat.st_size)
            except OSError:
                continue
    return result


def compute_actions(source, dest, mode, excluded_patterns):
    """Calcule la liste des actions à effectuer pour synchroniser
    source -> dest selon le mode choisi ('miroir' ou 'bidirectionnel').
    Renvoie une liste de tuples (action, rel_path, description).

    Une tolérance de quelques secondes est appliquée sur la comparaison
    des dates de modification : selon le système de fichiers (exFAT,
    FAT32...), une copie parfaitement identique peut se retrouver avec
    une date légèrement différente d'un système à l'autre, sans que le
    contenu ait réellement changé."""
    MTIME_TOLERANCE = 2  # secondes

    files_a = scan_folder(source, excluded_patterns)
    files_b = scan_folder(dest, excluded_patterns)

    actions = []
    all_paths = set(files_a.keys()) | set(files_b.keys())

    for rel_path in sorted(all_paths):
        in_a = rel_path in files_a
        in_b = rel_path in files_b

        if mode == "miroir":
            if in_a and not in_b:
                actions.append(("copier_vers_b", rel_path, "Nouveau (à copier vers la destination)"))
            elif in_b and not in_a:
                actions.append(("supprimer_b", rel_path, "N'existe plus dans la source (à supprimer)"))
            elif in_a and in_b:
                mtime_a, size_a = files_a[rel_path]
                mtime_b, size_b = files_b[rel_path]
                if abs(mtime_a - mtime_b) > MTIME_TOLERANCE or size_a != size_b:
                    actions.append(("copier_vers_b", rel_path, "Modifié dans la source (à mettre à jour)"))

        elif mode == "bidirectionnel":
            if in_a and not in_b:
                actions.append(("copier_vers_b", rel_path, "Absent de la destination (à copier)"))
            elif in_b and not in_a:
                actions.append(("copier_vers_a", rel_path, "Absent de la source (à copier)"))
            elif in_a and in_b:
                mtime_a, size_a = files_a[rel_path]
                mtime_b, size_b = files_b[rel_path]
                mtime_diff = abs(mtime_a - mtime_b)
                if size_a != size_b and mtime_diff <= MTIME_TOLERANCE:
                    # Tailles différentes (donc vraiment des contenus
                    # différents), mais dates trop proches pour
                    # déterminer de façon fiable lequel des deux est
                    # réellement le plus récent (l'écart peut n'être
                    # qu'un bruit de précision du système de
                    # fichiers) - on ne devine pas, on signale le
                    # conflit pour une décision manuelle.
                    actions.append(("conflit_ambigu", rel_path,
                                     f"Tailles différentes mais dates très proches "
                                     f"(écart {mtime_diff:.1f}s) - à vérifier manuellement"))
                elif mtime_diff > MTIME_TOLERANCE or size_a != size_b:
                    if mtime_a > mtime_b:
                        actions.append(("copier_vers_b", rel_path, "Plus récent côté source"))
                    else:
                        actions.append(("copier_vers_a", rel_path, "Plus récent côté destination"))

    return actions


def execute_actions(source, dest, actions):
    """Applique la liste d'actions calculée par compute_actions.
    Les copies préservent la date de modification. Les suppressions
    passent toujours par la corbeille. Renvoie (succès, erreurs)."""
    import shutil
    done = 0
    errors = []

    for action, rel_path, _ in actions:
        try:
            # "conflit_ambigu" ne correspond à aucune branche ci-dessous
            # et est donc intentionnellement ignoré ici : on ne copie
            # ni ne supprime rien tant que l'utilisateur n'a pas
            # vérifié et réglé le conflit lui-même (voir compute_actions).
            if action == "copier_vers_b":
                src_file = os.path.join(source, rel_path)
                dst_file = os.path.join(dest, rel_path)
                os.makedirs(os.path.dirname(dst_file), exist_ok=True)
                shutil.copy2(src_file, dst_file)
                done += 1
            elif action == "copier_vers_a":
                src_file = os.path.join(dest, rel_path)
                dst_file = os.path.join(source, rel_path)
                os.makedirs(os.path.dirname(dst_file), exist_ok=True)
                shutil.copy2(src_file, dst_file)
                done += 1
            elif action == "supprimer_b":
                target = os.path.join(dest, rel_path)
                result = subprocess.run(["gio", "trash", target], capture_output=True, text=True)
                if result.returncode == 0:
                    done += 1
                else:
                    errors.append(f"{rel_path} : {result.stderr.strip()}")
        except Exception as e:
            errors.append(f"{rel_path} : {e}")

    return done, errors


# ============================================================
# Étape 1 - Fenêtre principale
# ============================================================
class SyncWindow(QDialog):
    def __init__(self, source_folder):
        super().__init__()
        # Réduire / agrandir aussi hors de KDE (Cinnamon, GNOME… n'ajoutent ces boutons qu'aux fenêtres qui les demandent)
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowMinMaxButtonsHint)
        self.source_folder = source_folder
        self.dest_folder = ""
        self.last_actions = []
        self.setWindowTitle("Synchronisation de dossiers")
        self.setMinimumWidth(600)
        self.build_ui()

    def build_ui(self):
        layout = QVBoxLayout()

        form = QFormLayout()

        source_row = QHBoxLayout()
        self.source_edit = QLineEdit(self.source_folder)
        info_bulle(self.source_edit, 'Dossier de départ : celui sur lequel vous avez fait le clic droit.')
        source_row.addWidget(self.source_edit)
        form.addRow("Dossier source :", source_row)

        dest_row = QHBoxLayout()
        self.dest_edit = QLineEdit()
        self.dest_edit.setPlaceholderText("Choisissez le dossier de destination...")
        info_bulle(self.dest_edit, 'Dossier à mettre en phase avec la source.')
        dest_browse_btn = QPushButton("Parcourir...")
        info_bulle(dest_browse_btn, 'Choisir le dossier de destination dans une fenêtre.')
        dest_browse_btn.clicked.connect(self.browse_dest)
        dest_row.addWidget(self.dest_edit)
        dest_row.addWidget(dest_browse_btn)
        form.addRow("Dossier destination :", dest_row)

        mode_row = QHBoxLayout()
        self.mode_group = QButtonGroup(self)
        self.radio_miroir = QRadioButton("Miroir (destination = copie exacte de la source)")
        self.radio_bidir = QRadioButton("Bidirectionnel (garde le plus récent des deux côtés)")
        info_bulle(self.radio_miroir, "La destination devient une copie exacte de la source : ce qui n'existe plus dans la source est mis à la corbeille côté destination.")
        info_bulle(self.radio_bidir, "Les deux dossiers se mettent à jour l'un l'autre : pour chaque fichier, la version la plus récente est gardée des deux côtés.")
        self.radio_miroir.setChecked(True)
        self.mode_group.addButton(self.radio_miroir)
        self.mode_group.addButton(self.radio_bidir)
        mode_row.addWidget(self.radio_miroir)
        form.addRow("Mode :", mode_row)
        form.addRow("", self.radio_bidir)

        self.excluded_edit = QLineEdit(DEFAULT_EXCLUDED)
        info_bulle(self.excluded_edit, 'Extensions ou noms à ignorer, séparés par des virgules (ex. .tmp, Thumbs.db). Ces fichiers ne sont ni copiés ni supprimés.')
        form.addRow("Extensions/motifs exclus :", self.excluded_edit)

        layout.addLayout(form)

        mirror_note = QLabel(
            "⚠️ En mode Miroir, les fichiers absents de la source sont "
            "supprimés de la destination (vers la corbeille, récupérables)."
        )
        mirror_note.setWordWrap(True)
        mirror_note.setStyleSheet(f"color: {couleur('erreur')}; font-size: 11px; padding: 4px;")
        layout.addWidget(mirror_note)

        analyze_btn = QPushButton("Analyser")
        analyze_btn.setObjectName("primary")
        info_bulle(analyze_btn, 'Compare les deux dossiers et montre ce qui serait fait, sans rien modifier.')
        analyze_btn.setStyleSheet("font-weight: 700; padding: 6px;" + TOOLTIP_QSS)
        analyze_btn.clicked.connect(self.analyze)
        layout.addWidget(analyze_btn)

        self.status_label = QLabel("")
        layout.addWidget(self.status_label)

        self.setLayout(layout)

    def browse_dest(self):
        folder = QFileDialog.getExistingDirectory(self, "Choisir le dossier de destination")
        if folder:
            self.dest_edit.setText(folder)

    def get_excluded_patterns(self):
        return [p.strip() for p in self.excluded_edit.text().split(",") if p.strip()]

    def analyze(self):
        source = self.source_edit.text().strip()
        dest = self.dest_edit.text().strip()

        if not source or not os.path.isdir(source):
            QMessageBox.warning(self, "Dossier source invalide", "Vérifiez le chemin du dossier source.")
            return
        if not dest or not os.path.isdir(dest):
            QMessageBox.warning(self, "Dossier destination invalide", "Choisissez un dossier de destination valide.")
            return
        if os.path.abspath(source) == os.path.abspath(dest):
            QMessageBox.warning(self, "Dossiers identiques", "La source et la destination doivent être différentes.")
            return

        mode = "miroir" if self.radio_miroir.isChecked() else "bidirectionnel"
        excluded = self.get_excluded_patterns()

        self.status_label.setText("Analyse en cours...")
        QApplication.processEvents()

        actions = compute_actions(source, dest, mode, excluded)
        self.last_actions = actions
        self.dest_folder = dest

        if not actions:
            self.status_label.setText("✅ Rien à synchroniser, les dossiers sont déjà à jour.")
            return

        # Toujours l'aperçu visuel avec miniatures avant toute action,
        # peu importe le nombre de fichiers concernés - pour éviter
        # toute erreur, même sur une petite synchronisation.
        self.show_preview(source, dest, mode, actions)

    def show_preview(self, source, dest, mode, actions):
        preview = QDialog(self)
        preview.setWindowTitle(f"Aperçu — {len(actions)} action(s)")
        preview.resize(820, 550)
        playout = QVBoxLayout()

        header = QLabel(f"<b>{len(actions)} action(s) seront effectuées</b>")
        playout.addWidget(header)

        table = QTableWidget()
        table.setAlternatingRowColors(True)
        table.setColumnCount(4)
        table.setHorizontalHeaderLabels(["Aperçu", "Action", "Fichier", "Raison"])
        table.setRowCount(len(actions))
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setColumnWidth(0, 70)
        table.verticalHeader().setDefaultSectionSize(60)

        action_labels = {
            "copier_vers_b": "→ Copier vers destination",
            "copier_vers_a": "← Copier vers source",
            "supprimer_b": "🗑 Supprimer (corbeille)",
            "conflit_ambigu": "⚠️ Conflit ambigu - ignoré (à vérifier manuellement)",
        }

        icon_provider = QFileIconProvider()
        MAX_THUMBS = 150
        thumb_count = 0

        for row, (action, rel_path, desc) in enumerate(actions):
            # Détermine quel exemplaire du fichier (source ou destination)
            # est le bon pour générer la miniature, selon l'action
            if action == "copier_vers_a" or action == "supprimer_b":
                relevant_path = os.path.join(dest, rel_path)
            else:  # copier_vers_b
                relevant_path = os.path.join(source, rel_path)

            thumb_label = QLabel()
            thumb_label.setFixedSize(60, 60)
            ext = os.path.splitext(rel_path)[1].lower()
            thumb_set = False

            if os.path.isfile(relevant_path):
                if ext in IMAGE_EXTS and thumb_count < MAX_THUMBS:
                    pix = QPixmap(relevant_path)
                    if not pix.isNull():
                        pix = pix.scaled(60, 60, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                          Qt.TransformationMode.SmoothTransformation)
                        thumb_label.setPixmap(pix)
                        thumb_count += 1
                        thumb_set = True
                elif ext in RAW_EXTS and thumb_count < MAX_THUMBS:
                    pix = extract_raw_preview(relevant_path)
                    if pix is not None and not pix.isNull():
                        pix = pix.scaled(60, 60, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                          Qt.TransformationMode.SmoothTransformation)
                        thumb_label.setPixmap(pix)
                        thumb_count += 1
                        thumb_set = True

                if not thumb_set:
                    icon = icon_provider.icon(QFileInfo(relevant_path))
                    thumb_label.setPixmap(icon.pixmap(40, 40))

            thumb_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            table.setCellWidget(row, 0, thumb_label)

            table.setItem(row, 1, QTableWidgetItem(action_labels.get(action, action)))
            table.setItem(row, 2, QTableWidgetItem(rel_path))
            table.setItem(row, 3, QTableWidgetItem(desc))

        table.horizontalHeader().setStretchLastSection(True)
        playout.addWidget(table)

        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel_btn = QPushButton("Annuler")
        info_bulle(cancel_btn, 'Ferme la fenêtre sans rien modifier.')
        cancel_btn.clicked.connect(preview.reject)
        confirm_btn = QPushButton("Exécuter la synchronisation")
        confirm_btn.setObjectName("primary")
        info_bulle(confirm_btn, 'Applique les changements affichés ci-dessus.')
        confirm_btn.setStyleSheet("font-weight: 700; padding: 6px 16px;" + TOOLTIP_QSS)
        confirm_btn.clicked.connect(preview.accept)
        buttons.addWidget(cancel_btn)
        buttons.addWidget(confirm_btn)
        playout.addLayout(buttons)

        preview.setLayout(playout)

        if preview.exec() == QDialog.DialogCode.Accepted:
            self.run_sync(source, dest, actions)

    def run_sync(self, source, dest, actions):
        progress = QProgressDialog("Synchronisation en cours...", None, 0, len(actions))
        progress.setWindowTitle("Synchronisation")
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.show()
        QApplication.processEvents()

        done, errors = execute_actions(source, dest, actions)
        progress.setValue(len(actions))

        if errors:
            QMessageBox.warning(
                self, "Terminé avec des erreurs",
                f"{done} action(s) réussie(s).\n\nErreurs :\n" + "\n".join(errors[:10])
            )
        else:
            QMessageBox.information(self, "Terminé", f"{done} action(s) effectuée(s) avec succès.")

        self.status_label.setText(f"Dernière synchronisation : {done} action(s), {len(errors)} erreur(s).")


def main():
    if len(sys.argv) < 2:
        print("Usage: sync_folders.py <dossier_source>", file=sys.stderr)
        sys.exit(1)

    source_folder = sys.argv[1]
    if not os.path.isdir(source_folder):
        print(f"Dossier introuvable : {source_folder}", file=sys.stderr)
        sys.exit(1)

    _app = QApplication(sys.argv)         # garde la référence : sans elle, Qt ferme l'application

    logo_boite(_app)
    window = SyncWindow(source_folder)
    window.exec()
    sys.exit(0)


if __name__ == "__main__":
    main()
