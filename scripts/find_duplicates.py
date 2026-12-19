#!/usr/bin/env python3
"""
Détection de doublons dans un dossier (récursif), via fdupes.
Fenêtre unique : progression du scan, puis résultats avec miniatures,
cases à cocher, compteur d'espace récupérable en direct, et suppression
vers la corbeille.

Dépendances externes (outils système appelés via subprocess, pas des
paquets Python) :
  - fdupes    : moteur de détection des fichiers identiques
  - exiftool  : extraction de la miniature intégrée aux fichiers RAW
                (NEF, CR2...), optionnel - sans lui, ces fichiers
                affichent simplement leur icône système générique
  - gio       : envoi vers la corbeille (fait partie de glib2,
                présent par défaut sur toute installation KDE/GNOME)

Usage : find_duplicates.py <dossier>
"""
import sys
import os
import subprocess
import re

try:
    from PyQt6.QtWidgets import (
        QApplication, QDialog, QVBoxLayout, QHBoxLayout, QLabel,
        QCheckBox, QPushButton, QGroupBox, QFrame, QScrollArea,
        QWidget, QProgressDialog, QMessageBox, QFileIconProvider
    )
    from PyQt6.QtCore import Qt, QTimer, QFileInfo
    from PyQt6.QtGui import QPixmap
except ImportError:
    print("ERREUR: python3-pyqt6 n'est pas installé.", file=sys.stderr)
    print(__import__("projet").CONSEIL_PYQT, file=sys.stderr)
    sys.exit(2)


from outils_commun import TOOLTIP_QSS, info_bulle, logo_boite, couleur, encart


try:
    from i18n import tr as _tr
except ImportError:
    def _tr(x):
        return x


def get_dynamic_thumb_cap():
    """Estime une limite de miniatures raisonnable selon la RAM
    disponible sur la machine. C'est une heuristique prudente, pas un
    calcul scientifique précis : la mémoire retenue par les miniatures
    elles-mêmes est en réalité négligeable (chaque miniature réduite
    ne pèse que quelques dizaines de Ko) ; la vraie limite vient plutôt
    du temps de calcul (décodage des photos avant réduction) et du
    nombre de cases à cocher que la fenêtre doit afficher. On utilise
    quand même la RAM disponible comme indicateur global de la
    puissance de la machine, avec des bornes de sécurité (jamais moins
    de 60, jamais plus de 2000 pour éviter une fenêtre trop lourde à
    faire défiler)."""
    try:
        with open('/proc/meminfo') as f:
            for line in f:
                if line.startswith('MemAvailable:'):
                    kb = int(line.split()[1])
                    mb_available = kb / 1024
                    break
            else:
                return 60
    except Exception:
        return 60

    estimated_cap = int(mb_available / 10)
    return max(60, min(estimated_cap, 2000))


MAX_THUMBS = get_dynamic_thumb_cap()
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}
RAW_EXTS = {".nef", ".cr2", ".cr3", ".arw", ".raf", ".orf", ".rw2", ".dng"}


def extract_raw_preview(filepath):
    """Extrait la miniature JPEG déjà intégrée dans un fichier RAW
    (la plupart des appareils photo en enregistrent une), sans avoir
    à décoder toute l'image RAW. Renvoie un QPixmap ou None si
    l'extraction échoue (exiftool absent, pas de miniature intégrée...)."""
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


def human_size(num_bytes):
    if num_bytes is None:
        return ""
    for unit in ["o", "Ko", "Mo", "Go", "To"]:
        if num_bytes < 1024:
            return f"{num_bytes:.1f} {unit}" if unit != "o" else f"{int(num_bytes)} {unit}"
        num_bytes /= 1024
    return f"{num_bytes:.1f} Po"


def human_date(timestamp):
    import datetime
    try:
        return datetime.datetime.fromtimestamp(timestamp).strftime("%d/%m/%Y %H:%M")
    except Exception:
        return ""


def suspicion_score(filename):
    """Plus le score est élevé, plus le nom ressemble à une copie
    générée automatiquement (donc candidat à la suppression)."""
    score = 0
    name = os.path.basename(filename)

    # Motif UUID entre accolades : {EC4D74BC-6FE7-4725-8402-...}
    if re.search(r'\{[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}\}', name):
        score += 10

    # Motifs "copie", "copy", "(1)", "(2)"...
    if re.search(r'\(\d+\)\.\w+$', name):
        score += 6
    if re.search(r'(?i)\bcopy\b|\bcopie\b', name):
        score += 6

    # Suffixes de variantes générées (_Small, _Large, _thumb...)
    if re.search(r'(?i)_(small|large|thumb|thumbnail)\.\w+$', name):
        score += 3

    # Léger avantage à un nom plus court (départage en cas d'égalité)
    score += len(name) * 0.01

    return score


def pick_best_index(group):
    """Renvoie l'index du fichier à garder (le moins suspect)."""
    scores = [suspicion_score(f) for f in group]
    return scores.index(min(scores))


# ============================================================
# Étape 1 - Scan avec fdupes (progression en direct)
# ============================================================
class ScanProgress(QProgressDialog):
    def __init__(self, folder):
        super().__init__("Analyse en cours...", _tr("Annuler"), 0, 100)
        self.setWindowTitle("Détection de doublons")
        self.setMinimumWidth(420)
        self.setWindowModality(Qt.WindowModality.WindowModal)
        self.folder = folder
        self.output_lines = []
        self.proc = None
        self.stderr_buffer = ""
        self.cancelled_by_user = False

    def run(self):
        self.proc = subprocess.Popen(
            ["fdupes", "-r", self.folder],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )
        os.set_blocking(self.proc.stderr.fileno(), False)
        os.set_blocking(self.proc.stdout.fileno(), False)

        timer = QTimer()
        timer.timeout.connect(self._poll)
        timer.start(150)
        self._timer = timer

    def _poll(self):
        if self.wasCanceled():
            self.cancelled_by_user = True
            if self.proc:
                self.proc.terminate()
            self._timer.stop()
            self.close()
            return

        try:
            chunk = self.proc.stderr.read()
            if chunk:
                self.stderr_buffer += chunk
                match = re.findall(r"Progress \[(\d+)/(\d+)\]\s+(\d+)%", self.stderr_buffer)
                if match:
                    cur, tot, pct = match[-1]
                    self.setLabelText(f"Analyse en cours...\n{cur} / {tot} fichiers examinés ({pct}%)")
                    self.setValue(int(pct))
                self.stderr_buffer = self.stderr_buffer[-200:]
        except Exception:
            pass

        try:
            chunk = self.proc.stdout.read()
            if chunk:
                self.output_lines.append(chunk)
        except Exception:
            pass

        if self.proc.poll() is not None:
            self._timer.stop()
            try:
                remaining = self.proc.stdout.read()
                if remaining:
                    self.output_lines.append(remaining)
            except Exception:
                pass
            self.setValue(100)
            self.close()


# ============================================================
# Étape 2 - Fenêtre de résultats
# ============================================================
class ResultsWindow(QDialog):
    def __init__(self, groups):
        super().__init__()
        # Réduire / agrandir aussi hors de KDE (Cinnamon, GNOME… n'ajoutent ces boutons qu'aux fenêtres qui les demandent)
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowMinMaxButtonsHint)
        self.groups = groups
        self.checkboxes = []  # (checkbox, filepath, size)
        self.thumb_count = 0
        self.icon_provider = QFileIconProvider()
        self.setWindowTitle("Doublons détectés")
        self.resize(850, 700)
        self.build_ui()

    def build_ui(self):
        layout = QVBoxLayout()

        header = QLabel(f"<b>{len(self.groups)} groupe(s) de doublons trouvé(s)</b>")
        header.setStyleSheet("font-size: 15px; padding: 6px;")
        layout.addWidget(header)

        # Espace total occupé par les doublons (potentiel de récupération
        # si on garde un seul exemplaire par groupe) - calculé une fois,
        # avant toute sélection de l'utilisateur.
        potential_total = 0
        for group in self.groups:
            best_idx = pick_best_index(group)
            for i, filepath in enumerate(group):
                if i == best_idx:
                    continue
                try:
                    potential_total += os.path.getsize(filepath)
                except OSError:
                    pass
        potential_label = QLabel(
            f"📦 Espace total occupé par les doublons (potentiel) : {human_size(potential_total)}"
        )
        potential_label.setStyleSheet(
            encart("info") + " font-size: 12px;"
        )
        layout.addWidget(potential_label)

        global_btn = QPushButton("☑ Cocher tout sauf l'original probable, dans TOUS les groupes")
        info_bulle(global_btn, "Dans chaque groupe de fichiers identiques, coche tous les exemplaires sauf celui que le programme juge le plus probable d'être l'original (nom le moins suspect). Rien n'est supprimé tant que vous ne validez pas.")
        global_btn.setStyleSheet("font-weight: 600; padding: 8px;" + TOOLTIP_QSS)
        global_btn.clicked.connect(self.check_all_groups)
        layout.addWidget(global_btn)

        self.total_label = QLabel("Espace qui sera libéré : 0 o")
        self.total_label.setStyleSheet(
            encart("ok") + " font-weight: 700; font-size: 14px;"
        )
        layout.addWidget(self.total_label)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        content_layout = QVBoxLayout()

        for group_idx, group in enumerate(self.groups):
            box = QGroupBox(f"Groupe {group_idx + 1} ({len(group)} fichiers identiques)")
            box_layout = QVBoxLayout()

            check_all_btn = QPushButton("Cocher tout sauf l'original probable")
            info_bulle(check_all_btn, "Dans ce groupe seulement, coche tous les exemplaires sauf l'original probable.")
            check_all_btn.clicked.connect(lambda checked, g=group_idx: self.check_all_but_first(g))
            box_layout.addWidget(check_all_btn)

            best_idx = pick_best_index(group)

            for file_idx, filepath in enumerate(group):
                row = QHBoxLayout()

                thumb_label = QLabel()
                thumb_label.setFixedSize(60, 60)
                ext = os.path.splitext(filepath)[1].lower()
                thumb_set = False
                if ext in IMAGE_EXTS and self.thumb_count < MAX_THUMBS and os.path.isfile(filepath):
                    pix = QPixmap(filepath)
                    if not pix.isNull():
                        pix = pix.scaled(60, 60, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                          Qt.TransformationMode.SmoothTransformation)
                        thumb_label.setPixmap(pix)
                        self.thumb_count += 1
                        thumb_set = True
                elif ext in RAW_EXTS and self.thumb_count < MAX_THUMBS and os.path.isfile(filepath):
                    pix = extract_raw_preview(filepath)
                    if pix is not None and not pix.isNull():
                        pix = pix.scaled(60, 60, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                          Qt.TransformationMode.SmoothTransformation)
                        thumb_label.setPixmap(pix)
                        self.thumb_count += 1
                        thumb_set = True
                if not thumb_set:
                    # Icône système réelle du type de fichier (celle que
                    # Dolphin utilise), plutôt qu'un pictogramme générique
                    icon = self.icon_provider.icon(QFileInfo(filepath))
                    thumb_label.setPixmap(icon.pixmap(48, 48))
                thumb_label.setStyleSheet("border: 1px solid palette(mid); border-radius: 4px;")
                thumb_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                row.addWidget(thumb_label)

                info_layout = QVBoxLayout()
                try:
                    size = os.path.getsize(filepath)
                    mtime = os.path.getmtime(filepath)
                except OSError:
                    size = 0
                    mtime = None
                name_text = f"<b>{os.path.basename(filepath)}</b>"
                if file_idx == best_idx:
                    name_text += f"  <span style='color:{couleur('ok')}; font-weight:700;'>✓ suggestion : garder</span>"
                name_label = QLabel(name_text)
                path_label = QLabel(filepath)
                path_label.setStyleSheet(f"color: {couleur('muet')}; font-size: 10px;")
                path_label.setWordWrap(True)
                meta_label = QLabel(f"{human_size(size)} • {human_date(mtime)}")
                meta_label.setStyleSheet(f"color: {couleur('muet')}; font-size: 10px;")
                info_layout.addWidget(name_label)
                info_layout.addWidget(path_label)
                info_layout.addWidget(meta_label)
                row.addLayout(info_layout, stretch=1)

                checkbox = QCheckBox("Supprimer")
                info_bulle(checkbox, 'Coché : ce fichier ira à la corbeille quand vous validerez.')
                checkbox.stateChanged.connect(self.update_total)
                row.addWidget(checkbox)

                self.checkboxes.append((checkbox, filepath, size))
                box_layout.addLayout(row)

            box.setLayout(box_layout)
            content_layout.addWidget(box)

        content.setLayout(content_layout)
        scroll.setWidget(content)
        layout.addWidget(scroll, stretch=1)

        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(line)

        button_layout = QHBoxLayout()
        button_layout.addStretch()
        cancel_btn = QPushButton("Annuler")
        info_bulle(cancel_btn, 'Ferme la fenêtre sans rien supprimer.')
        cancel_btn.clicked.connect(self.reject)
        review_btn = QPushButton("👁 Voir la sélection")
        info_bulle(review_btn, 'Montre la liste des fichiers cochés avant de supprimer quoi que ce soit.')
        review_btn.clicked.connect(self.show_review)
        delete_btn = QPushButton("Supprimer la sélection (vers la corbeille)")
        info_bulle(delete_btn, 'Met à la corbeille tous les fichiers cochés (récupérables depuis la corbeille).')
        delete_btn.setStyleSheet("font-weight: 700; padding: 6px 16px;" + TOOLTIP_QSS)
        delete_btn.setObjectName("dangerButton")
        delete_btn.clicked.connect(self.do_delete)
        button_layout.addWidget(cancel_btn)
        button_layout.addWidget(review_btn)
        button_layout.addWidget(delete_btn)
        layout.addLayout(button_layout)

        self.setLayout(layout)
        self.update_total()

    def check_all_but_first(self, group_idx, skip_update=False):
        start = sum(len(g) for g in self.groups[:group_idx])
        group = self.groups[group_idx]
        best_idx = pick_best_index(group)
        for offset in range(len(group)):
            checkbox, _, _ = self.checkboxes[start + offset]
            checkbox.blockSignals(True)
            checkbox.setChecked(offset != best_idx)
            checkbox.blockSignals(False)
        if not skip_update:
            self.update_total()

    def check_all_groups(self):
        for group_idx in range(len(self.groups)):
            self.check_all_but_first(group_idx, skip_update=True)
        self.update_total()

    def update_total(self):
        total = sum(size for cb, _, size in self.checkboxes if cb.isChecked())
        count = sum(1 for cb, _, _ in self.checkboxes if cb.isChecked())
        self.total_label.setText(f"Espace qui sera libéré : {human_size(total)} ({count} fichier(s) sélectionné(s))")

    def show_review(self):
        selected = [(fp, size) for cb, fp, size in self.checkboxes if cb.isChecked()]

        review = QDialog(self)
        review.setWindowTitle("Fichiers sélectionnés pour suppression")
        review.resize(750, 550)
        rlayout = QVBoxLayout()

        if not selected:
            rlayout.addWidget(QLabel("Aucun fichier sélectionné pour l'instant."))
        else:
            total_size = sum(size for _, size in selected)
            summary = QLabel(
                f"<b>{len(selected)} fichier(s) sélectionné(s) — {human_size(total_size)} au total</b>"
            )
            summary.setStyleSheet(
                encart("erreur") + " font-size: 13px;"
            )
            rlayout.addWidget(summary)

            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            content = QWidget()
            content_layout = QVBoxLayout()

            # Trie par dossier pour une lecture plus claire
            selected_sorted = sorted(selected, key=lambda x: x[0])
            for filepath, size in selected_sorted:
                row = QLabel(
                    f"<b>{os.path.basename(filepath)}</b> — {human_size(size)}<br>"
                    f"<span style='color:{couleur('muet')}; font-size:10px;'>{filepath}</span>"
                )
                row.setStyleSheet("padding: 4px 6px; border-bottom: 1px solid palette(midlight);")
                row.setWordWrap(True)
                content_layout.addWidget(row)

            content.setLayout(content_layout)
            scroll.setWidget(content)
            rlayout.addWidget(scroll, stretch=1)

        close_btn = QPushButton("Fermer")
        info_bulle(close_btn, 'Ferme cette liste et revient à la sélection.')
        close_btn.clicked.connect(review.accept)
        close_row = QHBoxLayout()
        close_row.addStretch()
        close_row.addWidget(close_btn)
        rlayout.addLayout(close_row)

        review.setLayout(rlayout)
        review.exec()

    def do_delete(self):
        selected = [fp for cb, fp, _ in self.checkboxes if cb.isChecked()]
        if not selected:
            QMessageBox.information(self, "Rien à supprimer", "Aucun fichier sélectionné.")
            return

        total_size = sum(size for cb, _, size in self.checkboxes if cb.isChecked())
        reply = QMessageBox.question(
            self, "Confirmer la suppression",
            f"{len(selected)} fichier(s) ({human_size(total_size)}) vont être envoyés "
            f"à la corbeille.\n\nCette action est réversible (récupérable depuis la corbeille).\n\nContinuer ?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        errors = []
        success_count = 0
        for filepath in selected:
            try:
                result = subprocess.run(["gio", "trash", filepath], capture_output=True, text=True)
                if result.returncode == 0:
                    success_count += 1
                else:
                    errors.append(f"{filepath} : {result.stderr.strip()}")
            except Exception as e:
                errors.append(f"{filepath} : {e}")

        if errors:
            QMessageBox.warning(
                self, "Terminé avec des erreurs",
                f"{success_count} fichier(s) envoyé(s) à la corbeille.\n\n"
                f"Erreurs :\n" + "\n".join(errors[:10])
            )
        else:
            QMessageBox.information(
                self, "Terminé",
                f"{success_count} fichier(s) envoyé(s) à la corbeille avec succès."
            )
        self.accept()


def parse_fdupes_output(output):
    """Découpe la sortie brute de fdupes en groupes de fichiers
    identiques (un groupe par bloc séparé par une ligne vide)."""
    groups = []
    current_group = []
    for line in output.splitlines():
        line = line.rstrip()
        if line == "":
            if current_group:
                groups.append(current_group)
                current_group = []
        else:
            current_group.append(line)
    if current_group:
        groups.append(current_group)
    return groups


# ============================================================
# Étape 3 - Point d'entrée
# ============================================================
def main():
    if len(sys.argv) < 2:
        print("Usage: find_duplicates.py <dossier>", file=sys.stderr)
        sys.exit(1)

    folder = sys.argv[1]
    if not os.path.isdir(folder):
        print(f"Dossier introuvable : {folder}", file=sys.stderr)
        sys.exit(1)

    app = QApplication(sys.argv)

    logo_boite(app)

    progress = ScanProgress(folder)
    progress.show()
    progress.run()

    while progress.isVisible():
        app.processEvents()

    if progress.cancelled_by_user:
        sys.exit(0)

    full_output = "".join(progress.output_lines)
    groups = parse_fdupes_output(full_output)

    if not groups:
        QMessageBox.information(None, "Aucun doublon", "Aucun doublon détecté dans ce dossier.")
        sys.exit(0)

    window = ResultsWindow(groups)
    window.exec()

    sys.exit(0)


if __name__ == "__main__":
    main()
