#!/usr/bin/env python3
"""
Renommage avancé : empile plusieurs opérations de renommage (supprimer,
insérer, remplacer, casse, nettoyage, date, numérotation) et applique
le tout en une fois sur les fichiers sélectionnés, avec aperçu en
direct et détection de conflits avant validation.

Usage : advanced_rename.py fichier1 [fichier2 ...]
"""
import sys
import os
import re
import subprocess
import shutil

try:
    from i18n import tr as _tr
except ImportError:
    def _tr(x):
        return x
try:
    from PyQt6.QtWidgets import (
        QApplication, QDialog, QVBoxLayout, QHBoxLayout, QLabel,
        QPushButton, QComboBox, QLineEdit, QSpinBox, QTableWidget,
        QTableWidgetItem, QListWidget, QGroupBox,
        QFrame, QMessageBox, QFormLayout
    )
    from PyQt6.QtCore import Qt
except ImportError:
    print("ERREUR: python3-pyqt6 n'est pas installé.", file=sys.stderr)
    print(__import__("projet").CONSEIL_PYQT, file=sys.stderr)
    sys.exit(2)


# ============================================================
# Nettoyage des accents (même table que clean_filenames.sh,
# reprise ici en Python pour rester cohérent entre les deux outils)
# ============================================================
ACCENT_MAP = str.maketrans(
    "àáâãäåāăąèéêëēĕėęěìíîïĩīĭįıòóôõöøōŏőùúûüũūŭůűųçćĉċčñńņňŉýÿŷ"
    "ÀÁÂÃÄÅĀĂĄÈÉÊËĒĔĖĘĚÌÍÎÏĨĪĬĮİÒÓÔÕÖØŌŎŐÙÚÛÜŨŪŬŮŰŲÇĆĈĊČÑŃŅŇÝŸŶ",
    "aaaaaaaaaeeeeeeeeeiiiiiiiiiooooooooouuuuuuuuuucccccnnnnnyyy"
    "AAAAAAAAAEEEEEEEEEIIIIIIIIIOOOOOOOOOUUUUUUUUUUCCCCCNNNNYYY"
)


from outils_commun import TOOLTIP_QSS, info_bulle, logo_boite, couleur


def get_default_date_format():
    """Devine un ordre de date sensé selon la langue du système
    (l'ordre jour/mois/année varie énormément d'un pays à l'autre).
    Reste toujours modifiable manuellement dans la fenêtre."""
    import locale
    try:
        loc = locale.setlocale(locale.LC_TIME, "")
    except Exception:
        loc = ""
    if loc.startswith("en_US"):
        return "MM-JJ-AAAA"
    return "JJ-MM-AAAA"


def format_date(dt, fmt):
    if fmt == "AAAA-MM-JJ":
        return dt.strftime("%Y-%m-%d")
    elif fmt == "MM-JJ-AAAA":
        return dt.strftime("%m-%d-%Y")
    else:  # "JJ-MM-AAAA"
        return dt.strftime("%d-%m-%Y")


def strip_accents(text):
    return text.translate(ACCENT_MAP)


_EXIF_DATE_CACHE = {}


def get_exif_date(filepath):
    """Récupère la date de prise de vue depuis les métadonnées EXIF
    (DateTimeOriginal). Renvoie un objet datetime, ou None si absente,
    si le fichier n'a pas d'EXIF (document, capture d'écran...), ou si
    exiftool n'est pas installé - dans tous ces cas, l'appelant doit
    prévoir un repli sur la date de modification du fichier.

    Le résultat est mémorisé (cache) : exiftool est assez lent à
    démarrer (Perl), et la fenêtre recalcule l'aperçu à chaque petit
    changement du pipeline - sans cache, ça relancerait exiftool sur
    tous les fichiers à chaque clic, ce qui devient très long sur de
    grosses sélections."""
    if filepath in _EXIF_DATE_CACHE:
        return _EXIF_DATE_CACHE[filepath]

    result = None
    try:
        proc = subprocess.run(
            ["exiftool", "-DateTimeOriginal", "-s3", filepath],
            capture_output=True, text=True, timeout=10
        )
        if proc.returncode == 0 and proc.stdout.strip():
            raw = proc.stdout.strip()
            import datetime
            result = datetime.datetime.strptime(raw, "%Y:%m:%d %H:%M:%S")
    except Exception:
        pass

    _EXIF_DATE_CACHE[filepath] = result
    return result


def preload_exif_dates(filepaths):
    """Charge en une seule fois (un seul appel exiftool pour tous les
    fichiers, plutôt qu'un appel par fichier) la date de prise de vue
    de tous les fichiers donnés qui ne sont pas déjà en cache. C'est
    BEAUCOUP plus rapide sur de grandes sélections : exiftool est lent
    à démarrer (Perl), donc le relancer une fois pour 100 photos plutôt
    que 100 fois change tout. Le format JSON identifie chaque fichier
    individuellement (SourceFile), donc ça reste fiable même quand
    certains fichiers n'ont pas cette métadonnée."""
    import json
    import datetime

    to_fetch = [f for f in filepaths if f not in _EXIF_DATE_CACHE]
    if not to_fetch:
        return

    try:
        proc = subprocess.run(
            ["exiftool", "-DateTimeOriginal", "-j"] + to_fetch,
            capture_output=True, text=True, timeout=120
        )
        if proc.returncode == 0 and proc.stdout.strip():
            data = json.loads(proc.stdout)
            for entry in data:
                source = entry.get("SourceFile")
                raw = entry.get("DateTimeOriginal")
                dt = None
                if raw:
                    try:
                        dt = datetime.datetime.strptime(raw, "%Y:%m:%d %H:%M:%S")
                    except Exception:
                        dt = None
                if source:
                    _EXIF_DATE_CACHE[source] = dt
    except Exception:
        pass

    # Sécurité : si un fichier n'apparaît pas dans la sortie (cas rare),
    # on le marque quand même "pas de date" pour ne jamais retenter un
    # appel individuel dessus plus tard.
    for f in to_fetch:
        if f not in _EXIF_DATE_CACHE:
            _EXIF_DATE_CACHE[f] = None


def strip_copy_mentions(text):
    """Retire les mentions automatiques de copie ajoutées par Dolphin
    (ou d'autres gestionnaires de fichiers) lors d'une duplication :
    "-copie", "copie2", "copy", "(1)"... en français comme en anglais."""
    text = re.sub(r'[\s\-_]*copie\s*\d*[\s\-_]*', ' ', text, flags=re.IGNORECASE)
    text = re.sub(r'[\s\-_]*copy\s*\d*[\s\-_]*', ' ', text, flags=re.IGNORECASE)
    text = re.sub(r'\s*\(\d+\)\s*', ' ', text)
    text = re.sub(r'\s{2,}', ' ', text)
    return text.strip(' -_')


def clean_name(text):
    """Supprime accents, remplace espaces/underscores par des tirets,
    retire les caractères spéciaux. Identique à clean_filenames.sh."""
    text = strip_accents(text)
    text = re.sub(r'[ _]+', '-', text)
    text = re.sub(r'[^a-zA-Z0-9.-]', '', text)
    text = re.sub(r'-{2,}', '-', text)
    text = text.strip('-')
    return text


# ============================================================
# Étape 1 - Les opérations disponibles dans le pipeline
# ============================================================
class Operation:
    """Représente une opération de renommage configurée, avec sa
    propre petite interface de paramètres et sa fonction d'application."""

    TYPES = [
        "Remplacer complètement le nom",
        "Supprimer",
        "Insérer du texte",
        "Remplacer du texte",
        "Mettre en majuscules ou minuscules",
        "Nettoyer (accents, espaces, caractères spéciaux)",
        "Retirer les mentions de copie",
        "Insérer une date",
        "Numéroter",
    ]

    def __init__(self, op_type):
        self.op_type = op_type
        self.params = {}
        self.set_defaults()

    def set_defaults(self):
        if self.op_type == "Remplacer complètement le nom":
            self.params = {"text": _tr("Nouveau nom")}
        elif self.op_type == "Supprimer":
            self.params = {"mode": "début", "count": 1, "text": ""}
        elif self.op_type == "Insérer du texte":
            self.params = {"position": "début", "text": ""}
        elif self.op_type == "Remplacer du texte":
            self.params = {"search": "", "replace": ""}
        elif self.op_type == "Mettre en majuscules ou minuscules":
            self.params = {"mode": "minuscules"}
        elif self.op_type == "Nettoyer (accents, espaces, caractères spéciaux)":
            self.params = {}
        elif self.op_type == "Retirer les mentions de copie":
            self.params = {}
        elif self.op_type == "Insérer une date":
            self.params = {"source": "prise_de_vue", "position": "début", "format": get_default_date_format()}
        elif self.op_type == "Numéroter":
            self.params = {"position": "début", "start": 1, "digits": 3}

    def label(self):
        return self.op_type

    def apply(self, name, index, filepath):
        """Applique l'opération sur le nom (sans extension) et renvoie
        le nouveau nom. `index` est la position du fichier dans l'ordre
        de numérotation choisi (0-based)."""
        p = self.params

        if self.op_type == "Remplacer complètement le nom":
            return p["text"]

        if self.op_type == "Supprimer":
            if p["mode"] == "début":
                return name[p["count"]:]
            elif p["mode"] == "fin":
                return name[:-p["count"]] if p["count"] > 0 else name
            elif p["mode"] == "texte":
                return name.replace(p["text"], "")

        elif self.op_type == "Insérer du texte":
            if p["position"] == "début":
                return p["text"] + name
            elif p["position"] == "fin":
                return name + p["text"]

        elif self.op_type == "Remplacer du texte":
            if p["search"]:
                return name.replace(p["search"], p["replace"])
            return name

        elif self.op_type == "Mettre en majuscules ou minuscules":
            if p["mode"] == "minuscules":
                return name.lower()
            elif p["mode"] == "majuscules":
                return name.upper()
            elif p["mode"] == "titre":
                return name.title()

        elif self.op_type == "Nettoyer (accents, espaces, caractères spéciaux)":
            return clean_name(name)

        elif self.op_type == "Retirer les mentions de copie":
            return strip_copy_mentions(name)

        elif self.op_type == "Insérer une date":
            import datetime
            fmt = p.get("format", "JJ-MM-AAAA")
            dt = None
            if p["source"] == "prise_de_vue":
                dt = get_exif_date(filepath)
            if dt is None:
                try:
                    if p["source"] == "creation":
                        ts = os.path.getctime(filepath)
                    else:
                        ts = os.path.getmtime(filepath)
                    dt = datetime.datetime.fromtimestamp(ts)
                except Exception:
                    dt = None
            date_str = format_date(dt, fmt) if dt else "date-inconnue"
            if p["position"] == "début":
                return f"{date_str}-{name}"
            else:
                return f"{name}-{date_str}"

        elif self.op_type == "Numéroter":
            num = str(p["start"] + index).zfill(p["digits"])
            if p["position"] == "début":
                return f"{num}-{name}"
            else:
                return f"{name}-{num}"

        return name


# ============================================================
# Étape 2 - Petite fenêtre de configuration d'une opération
# ============================================================
class OperationConfigDialog(QDialog):
    def __init__(self, operation, parent=None):
        super().__init__(parent)
        self.operation = operation
        self.setWindowTitle(f"Configurer : {operation.op_type}")
        self.setMinimumWidth(380)
        self.build_ui()

    def build_ui(self):
        layout = QVBoxLayout()
        form = QFormLayout()
        self.widgets = {}
        p = self.operation.params
        op_type = self.operation.op_type

        if op_type == "Remplacer complètement le nom":
            text_edit = QLineEdit(p["text"])
            form.addRow("Nouveau nom de base :", text_edit)
            info_bulle(text_edit, "Le nom de chaque fichier est remplacé par ce texte (l'extension est conservée).")
            self.widgets["text"] = text_edit

            warning = QLabel(
                "⚠️ Cette étape efface tout nom précédent. Placez-la en\n"
                "première position dans la liste des étapes."
            )
            warning.setStyleSheet(f"color: {couleur('erreur')}; font-size: 12px;")
            form.addRow(warning)

        elif op_type == "Supprimer":
            mode_combo = QComboBox()
            mode_combo.addItems(["début", "fin", "texte"])
            mode_combo.setCurrentText(p["mode"])
            form.addRow("Où supprimer :", mode_combo)
            info_bulle(mode_combo, 'Supprimer au début du nom, à la fin, ou un texte précis.')
            self.widgets["mode"] = mode_combo

            count_spin = QSpinBox()
            count_spin.setRange(0, 200)
            count_spin.setValue(p["count"])
            form.addRow("Nombre de caractères :", count_spin)
            info_bulle(count_spin, 'Nombre de caractères retirés.')
            self.widgets["count"] = count_spin

            text_edit = QLineEdit(p["text"])
            form.addRow("Texte précis à supprimer :", text_edit)
            info_bulle(text_edit, 'Ce texte est retiré du nom, partout où il apparaît.')
            self.widgets["text"] = text_edit

        elif op_type == "Insérer du texte":
            pos_combo = QComboBox()
            pos_combo.addItems(["début", "fin"])
            pos_combo.setCurrentText(p["position"])
            form.addRow("Où insérer :", pos_combo)
            info_bulle(pos_combo, "Au début ou à la fin du nom (avant l'extension).")
            self.widgets["position"] = pos_combo

            text_edit = QLineEdit(p["text"])
            form.addRow("Texte à insérer :", text_edit)
            info_bulle(text_edit, 'Texte ajouté au nom.')
            self.widgets["text"] = text_edit

        elif op_type == "Remplacer du texte":
            search_edit = QLineEdit(p["search"])
            form.addRow("Rechercher :", search_edit)
            info_bulle(search_edit, 'Texte à chercher dans les noms.')
            self.widgets["search"] = search_edit

            replace_edit = QLineEdit(p["replace"])
            form.addRow("Remplacer par :", replace_edit)
            info_bulle(replace_edit, 'Texte mis à la place (laisser vide pour simplement supprimer).')
            self.widgets["replace"] = replace_edit

        elif op_type == "Mettre en majuscules ou minuscules":
            mode_combo = QComboBox()
            mode_combo.addItem("tout en minuscules", "minuscules")
            mode_combo.addItem("TOUT EN MAJUSCULES", "majuscules")
            mode_combo.addItem("Première Lettre En Majuscule", "titre")
            idx = mode_combo.findData(p["mode"])
            if idx >= 0:
                mode_combo.setCurrentIndex(idx)
            form.addRow("Mode :", mode_combo)
            info_bulle(mode_combo, 'Façon de changer les majuscules et minuscules du nom.')
            self.widgets["mode"] = mode_combo

        elif op_type == "Nettoyer (accents, espaces, caractères spéciaux)":
            info = QLabel(
                "Supprime les accents, remplace les espaces par des\n"
                "tirets, retire les caractères spéciaux problématiques.\n"
                "Aucun réglage nécessaire."
            )
            form.addRow(info)

        elif op_type == "Retirer les mentions de copie":
            info = QLabel(
                "Retire les mentions automatiques ajoutées par Dolphin\n"
                "lors d'une duplication de fichier : \"copie\", \"copie2\",\n"
                "\"copy\", \"(1)\"... Aucun réglage nécessaire."
            )
            form.addRow(info)

        elif op_type == "Insérer une date":
            source_combo = QComboBox()
            source_combo.addItem("Date de prise de vue (photos avec EXIF)", "prise_de_vue")
            source_combo.addItem("Date de modification du fichier", "modification")
            source_combo.addItem("Date de création du fichier", "creation")
            idx = source_combo.findData(p["source"])
            if idx >= 0:
                source_combo.setCurrentIndex(idx)
            form.addRow("Quelle date :", source_combo)
            info_bulle(source_combo, "D'où vient la date : prise de vue (photos), modification ou création du fichier.")
            self.widgets["source"] = source_combo

            date_note = QLabel(
                "Note : la date de prise de vue nécessite une photo avec\n"
                "métadonnées EXIF (JPEG/RAW d'appareil photo). Si absente\n"
                "(document, capture d'écran, vieil appareil...), la date\n"
                "de modification du fichier est utilisée à la place."
            )
            date_note.setStyleSheet(f"color: {couleur('muet')}; font-size: 11px;")
            form.addRow(date_note)

            pos_combo = QComboBox()
            pos_combo.addItems(["début", "fin"])
            pos_combo.setCurrentText(p["position"])
            form.addRow("Où insérer :", pos_combo)
            info_bulle(pos_combo, "Au début ou à la fin du nom (avant l'extension).")
            self.widgets["position"] = pos_combo

            format_combo = QComboBox()
            format_combo.addItem("26-08-2026 (jour-mois-année)", "JJ-MM-AAAA")
            format_combo.addItem("2026-08-26 (année-mois-jour)", "AAAA-MM-JJ")
            format_combo.addItem("08-26-2026 (mois-jour-année)", "MM-JJ-AAAA")
            idx = format_combo.findData(p.get("format", "JJ-MM-AAAA"))
            if idx >= 0:
                format_combo.setCurrentIndex(idx)
            form.addRow("Format :", format_combo)
            info_bulle(format_combo, "Façon d'écrire la date dans le nom.")
            self.widgets["format"] = format_combo

        elif op_type == "Numéroter":
            pos_combo = QComboBox()
            pos_combo.addItems(["début", "fin"])
            pos_combo.setCurrentText(p["position"])
            form.addRow("Où placer le numéro :", pos_combo)
            info_bulle(pos_combo, "Au début ou à la fin du nom (avant l'extension).")
            self.widgets["position"] = pos_combo

            start_spin = QSpinBox()
            start_spin.setRange(0, 99999)
            start_spin.setValue(p["start"])
            form.addRow("Commencer à :", start_spin)
            info_bulle(start_spin, 'Premier numéro attribué.')
            self.widgets["start"] = start_spin

            digits_spin = QSpinBox()
            digits_spin.setRange(1, 6)
            digits_spin.setValue(p["digits"])
            form.addRow("Nombre de chiffres (ex: 3 -> 001) :", digits_spin)
            info_bulle(digits_spin, 'Nombre de chiffres du numéro, complété par des zéros (3 donne 001).')
            self.widgets["digits"] = digits_spin

        layout.addLayout(form)

        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel_btn = QPushButton("Annuler")
        info_bulle(cancel_btn, 'Ferme la fenêtre sans rien changer.')
        cancel_btn.clicked.connect(self.reject)
        ok_btn = QPushButton("Valider")
        info_bulle(ok_btn, 'Enregistre les réglages de cette étape.')
        ok_btn.clicked.connect(self.accept_config)
        buttons.addWidget(cancel_btn)
        buttons.addWidget(ok_btn)
        layout.addLayout(buttons)

        self.setLayout(layout)

    def accept_config(self):
        for key, widget in self.widgets.items():
            if isinstance(widget, QComboBox):
                data = widget.currentData()
                self.operation.params[key] = data if data is not None else widget.currentText()
            elif isinstance(widget, QLineEdit):
                self.operation.params[key] = widget.text()
            elif isinstance(widget, QSpinBox):
                self.operation.params[key] = widget.value()
        self.accept()


# ============================================================
# Étape 3 - Fenêtre principale
# ============================================================
class RenameWindow(QDialog):
    def __init__(self, filepaths):
        super().__init__()
        # Réduire / agrandir aussi hors de KDE (Cinnamon, GNOME… n'ajoutent ces boutons qu'aux fenêtres qui les demandent)
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowMinMaxButtonsHint)
        self.original_paths = filepaths
        self.operations = []
        self.setWindowTitle("Renommage avancé")
        self.resize(900, 650)
        self.build_ui()
        self.update_preview()

    def build_ui(self):
        layout = QVBoxLayout()

        header = QLabel(f"<b>{len(self.original_paths)} fichier(s) sélectionné(s)</b>")
        header.setStyleSheet("font-size: 14px; padding: 4px;")
        layout.addWidget(header)

        order_row = QHBoxLayout()
        order_row.addWidget(QLabel("Ordre de numérotation :"))
        self.order_combo = QComboBox()
        info_bulle(self.order_combo, "Ordre dans lequel les fichiers sont numérotés (utile avec l'étape « Numéroter »).")
        self.order_combo.addItem("Dans l'ordre actuel de la sélection", "selection")
        self.order_combo.addItem("Par ordre alphabétique", "alphabetique")
        self.order_combo.addItem("Par date de prise de vue", "date")
        self.order_combo.currentIndexChanged.connect(self.update_preview)
        order_row.addWidget(self.order_combo)
        order_row.addStretch()
        layout.addLayout(order_row)

        preset_row = QHBoxLayout()
        preset_row.addWidget(QLabel("Modèles prêts à l'emploi :"))
        photo_preset_btn = QPushButton("📷 Photos")
        info_bulle(photo_preset_btn, 'Modèle pour des photos : nom « Photo », date de prise de vue, puis numéro.')
        photo_preset_btn.clicked.connect(lambda: self.load_preset("photos"))
        preset_row.addWidget(photo_preset_btn)
        doc_preset_btn = QPushButton("📄 Documents")
        info_bulle(doc_preset_btn, 'Modèle pour des documents : retire les mentions de copie, nettoie les accents et espaces, ajoute la date.')
        doc_preset_btn.clicked.connect(lambda: self.load_preset("documents"))
        preset_row.addWidget(doc_preset_btn)
        preset_row.addStretch()
        layout.addLayout(preset_row)

        date_note = QLabel(
            "ℹ️ Pour \"par date de prise de vue\" : vérifiez que la date de\n"
            "votre appareil était bien réglée au moment de la photo."
        )
        date_note.setStyleSheet(f"color: {couleur('muet')}; font-size: 10px;")
        layout.addWidget(date_note)

        # ---- Pipeline d'opérations ----
        pipeline_group = QGroupBox("Étapes de renommage (appliquées dans l'ordre)")
        pipeline_layout = QVBoxLayout()

        pipeline_help = QLabel(
            "Ajoutez des étapes une par une avec le menu ci-dessous : elles "
            "s'appliquent dans l'ordre affiché, du haut vers le bas, chacune "
            "sur le résultat de la précédente. Utilisez ▲/▼ pour changer l'ordre "
            "si besoin.\n"
            "⚠️ \"Remplacer complètement le nom\" efface tout ce qui précède : "
            "place-le toujours en première étape si vous l'utilisez."
        )
        pipeline_help.setWordWrap(True)
        pipeline_help.setStyleSheet(f"color: {couleur('muet')}; font-size: 13px; padding: 4px;")
        pipeline_layout.addWidget(pipeline_help)

        self.pipeline_list = QListWidget()
        self.pipeline_list.setMaximumHeight(150)
        pipeline_layout.addWidget(self.pipeline_list)

        pipeline_buttons = QHBoxLayout()
        add_combo = QComboBox()
        info_bulle(add_combo, "Choisissez le type d'étape à ajouter à la liste ; les étapes s'appliquent dans l'ordre, de haut en bas.")
        add_combo.addItems(Operation.TYPES)
        self.add_combo = add_combo
        pipeline_buttons.addWidget(add_combo)

        add_btn = QPushButton("+ Ajouter cette étape")
        info_bulle(add_btn, "Ajoute l'étape choisie à la liste.")
        add_btn.clicked.connect(self.add_operation)
        pipeline_buttons.addWidget(add_btn)

        edit_btn = QPushButton("Modifier")
        info_bulle(edit_btn, "Modifie les réglages de l'étape sélectionnée.")
        edit_btn.clicked.connect(self.edit_operation)
        pipeline_buttons.addWidget(edit_btn)

        remove_btn = QPushButton("Retirer")
        info_bulle(remove_btn, "Retire l'étape sélectionnée de la liste (les fichiers ne sont pas touchés).")
        remove_btn.clicked.connect(self.remove_operation)
        pipeline_buttons.addWidget(remove_btn)

        up_btn = QPushButton("▲")
        info_bulle(up_btn, "Remonte l'étape sélectionnée : elle sera appliquée plus tôt.")
        up_btn.setMaximumWidth(35)
        up_btn.clicked.connect(self.move_up)
        pipeline_buttons.addWidget(up_btn)

        down_btn = QPushButton("▼")
        info_bulle(down_btn, "Descend l'étape sélectionnée : elle sera appliquée plus tard.")
        down_btn.setMaximumWidth(35)
        down_btn.clicked.connect(self.move_down)
        pipeline_buttons.addWidget(down_btn)

        pipeline_layout.addLayout(pipeline_buttons)
        pipeline_group.setLayout(pipeline_layout)
        layout.addWidget(pipeline_group)

        # ---- Aperçu ----
        preview_label = QLabel("<b>Aperçu</b>")
        layout.addWidget(preview_label)

        self.table = QTableWidget()
        self.table.setAlternatingRowColors(True)
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(["Ancien nom", "Nouveau nom"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        layout.addWidget(self.table, stretch=1)

        self.conflict_label = QLabel("")
        self.conflict_label.setStyleSheet(f"color: {couleur('erreur')}; font-weight: 700;")
        layout.addWidget(self.conflict_label)

        # ---- Boutons finaux ----
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(line)

        button_layout = QHBoxLayout()
        krename_btn = QPushButton("Besoin de plus ? KRename...")
        info_bulle(krename_btn, "KRename offre en plus : métadonnées audio/vidéo, scripts\n"
            "personnalisés, copie/déplacement vers un autre dossier.")
        krename_btn.clicked.connect(self.open_krename)
        button_layout.addWidget(krename_btn)
        button_layout.addStretch()
        cancel_btn = QPushButton("Annuler")
        info_bulle(cancel_btn, 'Ferme la fenêtre sans rien changer.')
        cancel_btn.clicked.connect(self.reject)
        self.rename_btn = QPushButton("Renommer")
        self.rename_btn.setObjectName("primary")
        info_bulle(self.rename_btn, "Renomme les fichiers selon les étapes. L'aperçu au-dessus montre le résultat avant de valider.")
        self.rename_btn.setStyleSheet("font-weight: 700; padding: 6px 20px;" + TOOLTIP_QSS)
        self.rename_btn.clicked.connect(self.do_rename)
        button_layout.addWidget(cancel_btn)
        button_layout.addWidget(self.rename_btn)
        layout.addLayout(button_layout)

        self.setLayout(layout)

    def open_krename(self):
        if shutil.which("krename") is None:
            QMessageBox.warning(
                self, "KRename non installé",
                "KRename n'est pas installé sur ce système.\n\n"
                "Installez le paquet « krename » avec le gestionnaire de logiciels\nde votre distribution, puis réessayez."
            )
            return
        subprocess.Popen(["krename"] + list(self.original_paths))
        self.accept()

    def load_preset(self, preset_name):
        if self.operations:
            reply = QMessageBox.question(
                self, "Remplacer les étapes actuelles ?",
                "Charger ce modèle va remplacer les étapes déjà en place.\n\nContinuer ?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )
            if reply != QMessageBox.StandardButton.Yes:
                return

        self.operations = []

        if preset_name == "photos":
            op1 = Operation("Remplacer complètement le nom")
            op1.params = {"text": "Photo"}
            self.operations.append(op1)

            op2 = Operation("Insérer une date")
            op2.params = {"source": "prise_de_vue", "position": "début", "format": get_default_date_format()}
            self.operations.append(op2)

            op3 = Operation("Numéroter")
            op3.params = {"position": "fin", "start": 1, "digits": 3}
            self.operations.append(op3)

        elif preset_name == "documents":
            op1 = Operation("Retirer les mentions de copie")
            self.operations.append(op1)

            op2 = Operation("Nettoyer (accents, espaces, caractères spéciaux)")
            self.operations.append(op2)

            op3 = Operation("Insérer une date")
            op3.params = {"source": "modification", "position": "début", "format": get_default_date_format()}
            self.operations.append(op3)

        self.refresh_pipeline_list()
        self.update_preview()
        QMessageBox.information(
            self, "Modèle chargé",
            "Le modèle a été chargé. Pensez à cliquer \"Modifier\" sur "
            "l'étape \"Remplacer complètement le nom\" (si présente) pour "
            "choisir le texte qui vous convient, puis vérifiez l'aperçu."
        )

    def add_operation(self):
        op_type = self.add_combo.currentText()
        operation = Operation(op_type)
        dialog = OperationConfigDialog(operation, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.operations.append(operation)
            self.refresh_pipeline_list()
            self.update_preview()

    def edit_operation(self):
        row = self.pipeline_list.currentRow()
        if row < 0:
            return
        dialog = OperationConfigDialog(self.operations[row], self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.refresh_pipeline_list()
            self.update_preview()

    def remove_operation(self):
        row = self.pipeline_list.currentRow()
        if row < 0:
            return
        del self.operations[row]
        self.refresh_pipeline_list()
        self.update_preview()

    def move_up(self):
        row = self.pipeline_list.currentRow()
        if row <= 0:
            return
        self.operations[row - 1], self.operations[row] = self.operations[row], self.operations[row - 1]
        self.refresh_pipeline_list()
        self.pipeline_list.setCurrentRow(row - 1)
        self.update_preview()

    def move_down(self):
        row = self.pipeline_list.currentRow()
        if row < 0 or row >= len(self.operations) - 1:
            return
        self.operations[row + 1], self.operations[row] = self.operations[row], self.operations[row + 1]
        self.refresh_pipeline_list()
        self.pipeline_list.setCurrentRow(row + 1)
        self.update_preview()

    def refresh_pipeline_list(self):
        self.pipeline_list.clear()
        for i, op in enumerate(self.operations):
            self.pipeline_list.addItem(f"{i + 1}. {op.label()}")

    def get_ordered_paths(self):
        mode = self.order_combo.currentData()
        paths = list(self.original_paths)
        if mode == "alphabetique":
            paths.sort(key=lambda p: os.path.basename(p).lower())
        elif mode == "date":
            def get_date(p):
                try:
                    return os.path.getmtime(p)
                except OSError:
                    return 0
            paths.sort(key=get_date)
        # "selection" : on garde l'ordre d'origine
        return paths

    def compute_new_names(self):
        ordered_paths = self.get_ordered_paths()

        # Précharge les dates EXIF en un seul appel exiftool pour tous
        # les fichiers d'un coup, si le pipeline en a besoin - beaucoup
        # plus rapide que de le faire fichier par fichier plus loin.
        needs_exif = any(
            op.op_type == "Insérer une date" and op.params.get("source") == "prise_de_vue"
            for op in self.operations
        )
        if needs_exif:
            preload_exif_dates(ordered_paths)

        raw = []
        for index, filepath in enumerate(ordered_paths):
            directory = os.path.dirname(filepath)
            filename = os.path.basename(filepath)
            base, ext = os.path.splitext(filename)

            new_base = base
            for op in self.operations:
                new_base = op.apply(new_base, index, filepath)

            raw.append((filepath, directory, new_base, ext))

        # Résolution automatique des conflits : si plusieurs fichiers
        # finiraient avec le même nom (ou un nom déjà existant sur le
        # disque), on ajoute discrètement un suffixe numérique (-1, -2...)
        # uniquement à ceux qui en ont besoin, pour ne jamais rien écraser.
        used_paths = set()
        results = []
        self.auto_resolved_count = 0

        for filepath, directory, new_base, ext in raw:
            candidate_path = os.path.join(directory, new_base + ext)
            original_candidate = candidate_path
            suffix = 1
            while candidate_path in used_paths or (
                os.path.exists(candidate_path) and candidate_path != filepath
            ):
                candidate_path = os.path.join(directory, f"{new_base}-{suffix}{ext}")
                suffix += 1

            if candidate_path != original_candidate:
                self.auto_resolved_count += 1

            used_paths.add(candidate_path)
            results.append((filepath, candidate_path))

        return results

    def update_preview(self):
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            results = self.compute_new_names()
        finally:
            QApplication.restoreOverrideCursor()

        self.table.setRowCount(len(results))

        for row, (old_path, new_path) in enumerate(results):
            old_item = QTableWidgetItem(os.path.basename(old_path))
            new_item = QTableWidgetItem(os.path.basename(new_path))
            self.table.setItem(row, 0, old_item)
            self.table.setItem(row, 1, new_item)

        if self.auto_resolved_count > 0:
            self.conflict_label.setStyleSheet(f"color: {couleur('info')}; font-weight: 700;")
            self.conflict_label.setText(
                f"ℹ️ {self.auto_resolved_count} fichier(s) auraient porté le même nom : "
                f"un numéro a été ajouté automatiquement pour éviter tout écrasement "
                f"(regardez l'aperçu pour vérifier que ça vous convient)."
            )
        else:
            self.conflict_label.setText("")

        self.rename_btn.setEnabled(True)

    def do_rename(self):
        results = self.compute_new_names()
        actual_changes = [(old, new) for old, new in results if old != new]

        if not actual_changes:
            QMessageBox.information(self, "Rien à renommer", "Aucun changement à appliquer.")
            return

        reply = QMessageBox.question(
            self, "Confirmer le renommage",
            f"{len(actual_changes)} fichier(s) vont être renommés.\n\nContinuer ?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        done = []
        errors = []
        for old_path, new_path in actual_changes:
            try:
                os.rename(old_path, new_path)
                done.append((old_path, new_path))
            except Exception as e:
                errors.append(f"{os.path.basename(old_path)} : {e}")

        if errors:
            QMessageBox.warning(
                self, "Terminé avec des erreurs",
                f"{len(done)} fichier(s) renommé(s).\n\nErreurs :\n" + "\n".join(errors[:10])
            )
        else:
            QMessageBox.information(self, "Terminé", f"{len(done)} fichier(s) renommé(s) avec succès.")

        if done:
            self.offer_undo(done)

        self.accept()

    def offer_undo(self, done):
        reply = QMessageBox.question(
            self, "Annuler ?",
            "voulez-vous annuler ce renommage tout de suite et revenir aux noms d'origine ?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            errors = []
            for old_path, new_path in done:
                try:
                    os.rename(new_path, old_path)
                except Exception as e:
                    errors.append(f"{os.path.basename(new_path)} : {e}")
            if errors:
                QMessageBox.warning(self, "Erreurs à l'annulation", "\n".join(errors[:10]))
            else:
                QMessageBox.information(self, "Annulé", "Les fichiers ont retrouvé leur nom d'origine.")


def main():
    if len(sys.argv) < 2:
        print("Usage: advanced_rename.py fichier1 [fichier2 ...]", file=sys.stderr)
        sys.exit(1)

    filepaths = [p for p in sys.argv[1:] if os.path.isfile(p)]
    if not filepaths:
        print("Aucun fichier valide fourni.", file=sys.stderr)
        sys.exit(1)

    _app = QApplication(sys.argv)         # garde la référence : sans elle, Qt ferme l'application

    logo_boite(_app)
    window = RenameWindow(filepaths)
    window.exec()
    sys.exit(0)


if __name__ == "__main__":
    main()
