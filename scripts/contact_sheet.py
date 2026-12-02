#!/usr/bin/env python3
"""
Planche contact : génère une grille de miniatures à partir des photos
d'un dossier ou d'une sélection précise, en image unique ou en PDF.
Découpe automatiquement en plusieurs planches/pages si trop de photos
pour rester lisible. Gère les fichiers RAW (NEF...) via exiftool.

Usage : contact_sheet.py <dossier_ou_fichiers...>
"""
import sys
import os
import subprocess
import tempfile
import shutil

try:
    from i18n import tr as _tr
except ImportError:
    def _tr(x):
        return x
try:
    from PyQt6.QtWidgets import (
        QApplication, QDialog, QVBoxLayout, QHBoxLayout, QLabel,
        QLineEdit, QComboBox, QCheckBox, QPushButton,
        QRadioButton, QButtonGroup, QFormLayout,
        QProgressDialog, QMessageBox
    )
    from PyQt6.QtCore import Qt
except ImportError:
    print("ERREUR: python3-pyqt6 n'est pas installé.", file=sys.stderr)
    print("Relancez install.sh (il installe ce qui manque), ou installez le paquet python3-pyqt6.", file=sys.stderr)
    sys.exit(2)


IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}
RAW_EXTS = {".nef", ".cr2", ".cr3", ".arw", ".raf", ".orf", ".rw2", ".dng"}

THUMB_SIZES = {"Petite": 150, "Moyenne": 250, "Grande": 350}
MAX_PER_PAGE = 60  # au-delà, on découpe en plusieurs planches/pages


from outils_commun import TOOLTIP_QSS, info_bulle, logo_boite, couleur


def extract_raw_preview(filepath, dest_path):
    """Extrait la miniature JPEG intégrée d'un fichier RAW vers
    dest_path (même logique que pour la détection de doublons).
    Renvoie True si réussi."""
    try:
        result = subprocess.run(
            ["exiftool", "-b", "-PreviewImage", filepath],
            capture_output=True, timeout=10
        )
        if result.returncode == 0 and result.stdout:
            with open(dest_path, "wb") as f:
                f.write(result.stdout)
            return True
    except Exception:
        pass
    return False


def collect_images(paths):
    """À partir des chemins fournis (dossier ou fichiers), renvoie la
    liste des vraies images/RAW trouvées."""
    files = []
    if len(paths) == 1 and os.path.isdir(paths[0]):
        folder = paths[0]
        for name in os.listdir(folder):
            ext = os.path.splitext(name)[1].lower()
            if ext in IMAGE_EXTS or ext in RAW_EXTS:
                files.append(os.path.join(folder, name))
    else:
        for p in paths:
            if os.path.isfile(p):
                ext = os.path.splitext(p)[1].lower()
                if ext in IMAGE_EXTS or ext in RAW_EXTS:
                    files.append(p)
    return files


def sort_files(files, order):
    if order == "alphabetique":
        return sorted(files, key=lambda f: os.path.basename(f).lower())
    elif order == "date":
        def get_date(f):
            try:
                return os.path.getmtime(f)
            except OSError:
                return 0
        return sorted(files, key=get_date)
    return files


def chunk_list(items, size):
    return [items[i:i + size] for i in range(0, len(items), size)]


def compute_columns(count):
    """Grille à peu près carrée pour un nombre 'automatique' de colonnes."""
    import math
    return max(1, min(8, round(math.sqrt(count * 1.4))))


# ============================================================
# Étape 1 - Fenêtre de configuration
# ============================================================
class ConfigWindow(QDialog):
    def __init__(self, files, default_title):
        super().__init__()
        self.files = files
        self.setWindowTitle("Planche contact")
        self.setMinimumWidth(420)
        self.result_config = None
        self.build_ui(default_title)

    def build_ui(self, default_title):
        layout = QVBoxLayout()

        header = QLabel(f"<b>{len(self.files)} photo(s) trouvée(s)</b>")
        layout.addWidget(header)

        form = QFormLayout()

        self.title_edit = QLineEdit(default_title)
        info_bulle(self.title_edit, 'Titre écrit en haut de la planche.')
        form.addRow("Titre de la planche :", self.title_edit)

        self.format_group = QButtonGroup(self)
        format_row = QHBoxLayout()
        self.radio_image = QRadioButton("Image unique")
        self.radio_pdf = QRadioButton("PDF")
        info_bulle(self.radio_image, 'Produit une seule image qui contient toutes les miniatures.')
        info_bulle(self.radio_pdf, 'Produit un fichier PDF qui contient les miniatures (pratique pour imprimer).')
        self.radio_image.setChecked(True)
        self.format_group.addButton(self.radio_image)
        self.format_group.addButton(self.radio_pdf)
        format_row.addWidget(self.radio_image)
        format_row.addWidget(self.radio_pdf)
        form.addRow("Format :", format_row)

        self.columns_combo = QComboBox()
        self.columns_combo.addItem("Automatique", 0)
        for n in [3, 4, 5, 6, 8]:
            self.columns_combo.addItem(f"{n} colonnes", n)
        form.addRow("Colonnes :", self.columns_combo)
        info_bulle(self.columns_combo, 'Nombre de miniatures par ligne. « Automatique » choisit selon le nombre de photos.')

        self.size_combo = QComboBox()
        self.size_combo.addItems(list(THUMB_SIZES.keys()))
        self.size_combo.setCurrentText("Moyenne")
        form.addRow("Taille des miniatures :", self.size_combo)
        info_bulle(self.size_combo, 'Taille de chaque miniature : plus grande, la planche est plus lisible mais plus grande aussi.')

        self.order_combo = QComboBox()
        self.order_combo.addItem("Par ordre alphabétique", "alphabetique")
        self.order_combo.addItem("Par date", "date")
        form.addRow("Ordre :", self.order_combo)
        info_bulle(self.order_combo, 'Ordre des photos sur la planche : par nom de fichier, ou par date.')

        self.labels_check = QCheckBox("Afficher le nom du fichier sous chaque photo")
        info_bulle(self.labels_check, 'Écrit le nom du fichier sous chaque miniature.')
        self.labels_check.setChecked(True)
        form.addRow(self.labels_check)

        layout.addLayout(form)

        if len(self.files) > MAX_PER_PAGE:
            import math
            n_pages = math.ceil(len(self.files) / MAX_PER_PAGE)
            note = QLabel(
                f"ℹ️ {len(self.files)} photos, c'est beaucoup pour une seule "
                f"planche lisible : le résultat sera automatiquement découpé "
                f"en {n_pages} planches/pages."
            )
            note.setWordWrap(True)
            note.setStyleSheet(f"color: {couleur('info')}; font-size: 11px; padding: 4px;")
            layout.addWidget(note)

        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel_btn = QPushButton("Annuler")
        info_bulle(cancel_btn, 'Ferme la fenêtre sans rien créer.')
        cancel_btn.clicked.connect(self.reject)
        ok_btn = QPushButton("Générer"); ok_btn.setObjectName("primary")
        info_bulle(ok_btn, 'Crée la planche avec ces réglages.')
        ok_btn.setStyleSheet("font-weight: 700; padding: 6px 16px;" + TOOLTIP_QSS)
        ok_btn.clicked.connect(self.accept_config)
        buttons.addWidget(cancel_btn)
        buttons.addWidget(ok_btn)
        layout.addLayout(buttons)

        self.setLayout(layout)

    def accept_config(self):
        self.result_config = {
            "title": self.title_edit.text().strip() or _tr("Planche contact"),
            "format": "pdf" if self.radio_pdf.isChecked() else "image",
            "columns": self.columns_combo.currentData(),
            "thumb_size": THUMB_SIZES[self.size_combo.currentText()],
            "order": self.order_combo.currentData(),
            "show_labels": self.labels_check.isChecked(),
        }
        self.accept()


# ============================================================
# Étape 2 - Génération (avec fenêtre de progression)
# ============================================================
def build_page(files, thumb_size, columns, show_labels, output_path, work_dir):
    """Construit une planche (une page) avec ImageMagick montage.
    Les fichiers RAW sont d'abord convertis en aperçu JPEG temporaire."""
    montage_inputs = []
    for f in files:
        ext = os.path.splitext(f)[1].lower()
        if ext in RAW_EXTS:
            tmp_jpg = os.path.join(work_dir, os.path.basename(f) + ".preview.jpg")
            if extract_raw_preview(f, tmp_jpg):
                montage_inputs.append(tmp_jpg)
            else:
                montage_inputs.append(f)  # tentative directe, peu probable de fonctionner
        else:
            montage_inputs.append(f)

    cols = columns if columns > 0 else compute_columns(len(files))
    geometry = f"{thumb_size}x{thumb_size}+6+6"

    cmd = ["montage"]
    if show_labels:
        cmd += ["-label", "%f"]
    cmd += montage_inputs
    cmd += [
        "-tile", f"{cols}x",
        "-geometry", geometry,
        "-background", "#f0f0f0",
        "-shadow",
        output_path,
    ]

    result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    return result.returncode == 0, result.stderr


def main():
    if len(sys.argv) < 2:
        print("Usage: contact_sheet.py <dossier_ou_fichiers...>", file=sys.stderr)
        sys.exit(1)

    if shutil.which("montage") is None:
        print("ERREUR: ImageMagick (montage) n'est pas installé.", file=sys.stderr)
        print("Relancez install.sh (il installe ce qui manque), ou installez le paquet ImageMagick.", file=sys.stderr)
        sys.exit(2)

    paths = sys.argv[1:]
    files = collect_images(paths)

    app = QApplication(sys.argv)

    logo_boite(app)

    if not files:
        QMessageBox.information(None, "Aucune photo", "Aucune image trouvée dans cette sélection.")
        sys.exit(0)

    if len(paths) == 1 and os.path.isdir(paths[0]):
        default_title = os.path.basename(paths[0].rstrip("/"))
        output_dir = paths[0]
    else:
        default_title = _tr("Planche contact")
        output_dir = os.path.dirname(paths[0])

    config_window = ConfigWindow(files, default_title)
    if config_window.exec() != QDialog.DialogCode.Accepted:
        sys.exit(0)

    config = config_window.result_config
    sorted_files = sort_files(files, config["order"])
    pages = chunk_list(sorted_files, MAX_PER_PAGE)

    safe_title = "".join(c if c.isalnum() or c in " -_" else "_" for c in config["title"]).strip() or "planche-contact"

    progress = QProgressDialog("Génération de la planche contact...", _tr("Annuler"), 0, len(pages))
    progress.setWindowTitle("Planche contact")
    progress.setWindowModality(Qt.WindowModality.WindowModal)
    progress.show()

    with tempfile.TemporaryDirectory() as work_dir:
        page_outputs = []
        errors = []

        for i, page_files in enumerate(pages):
            if progress.wasCanceled():
                sys.exit(0)
            progress.setLabelText(f"Génération de la planche {i + 1}/{len(pages)}...")
            progress.setValue(i)
            app.processEvents()

            page_path = os.path.join(work_dir, f"page{i}.jpg")

            success, err = build_page(
                page_files, config["thumb_size"], config["columns"],
                config["show_labels"], page_path, work_dir
            )
            if success:
                page_outputs.append(page_path)
            else:
                errors.append(f"Planche {i + 1} : {err[:200]}")

        progress.setValue(len(pages))

        if not page_outputs:
            QMessageBox.critical(
                None, "Échec",
                "Impossible de générer la planche contact.\n\n" + "\n".join(errors[:5])
            )
            sys.exit(1)

        final_paths = []

        def unique_path(path):
            """Évite d'écraser silencieusement une planche contact déjà
            existante avec le même nom - ajoute -1, -2, etc. jusqu'à
            trouver un nom encore libre."""
            if not os.path.exists(path):
                return path
            base, ext = os.path.splitext(path)
            n = 1
            while os.path.exists(f"{base}-{n}{ext}"):
                n += 1
            return f"{base}-{n}{ext}"

        if config["format"] == "pdf":
            pdf_path = unique_path(os.path.join(output_dir, f"{safe_title}.pdf"))
            cmd = ["magick"] + page_outputs + [pdf_path]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            if result.returncode == 0:
                final_paths.append(pdf_path)
            else:
                errors.append(f"Assemblage PDF : {result.stderr[:200]}")
        else:
            for i, page_path in enumerate(page_outputs):
                suffix = f"-{i + 1}" if len(page_outputs) > 1 else ""
                dest = unique_path(os.path.join(output_dir, f"{safe_title}{suffix}.jpg"))
                shutil.copy(page_path, dest)
                final_paths.append(dest)

    if final_paths:
        msg = f"{len(final_paths)} fichier(s) créé(s) :\n\n" + "\n".join(final_paths)
        if errors:
            msg += "\n\nAvertissements :\n" + "\n".join(errors[:5])
        QMessageBox.information(None, "Terminé", msg)
    else:
        QMessageBox.critical(None, "Échec", "\n".join(errors[:5]))

    sys.exit(0)


if __name__ == "__main__":
    main()
