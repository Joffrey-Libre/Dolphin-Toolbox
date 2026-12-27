#!/usr/bin/env python3
"""
Fenêtre « Formulaire » de l'éditeur de PDF avancé : remplir un cerfa ou tout autre formulaire.

  • Formulaire avec champs prévus : les champs (texte, cases, cases rondes, listes) apparaissent
    sur la page, on clique ou on tape dedans (Tab passe au suivant).
  • Formulaire sans champs : outils « Texte » et « Croix » pour écrire n'importe où.

Le travail sur le fichier est fait par pdf_forms_engine.py ; ici, seulement l'écran.
"""
import datetime
import os
import re
import subprocess
import time

try:
    import pymupdf
except ImportError:
    try:
        import fitz as pymupdf          # anciennes versions de PyMuPDF
    except ImportError:
        pymupdf = None

from PyQt6.QtCore import QKeyCombination, QRectF, Qt, QTimer
from PyQt6.QtGui import (
    QColor, QCursor, QFont, QFontDatabase, QFontMetricsF, QImage, QKeySequence, QPainter, QPen, QPixmap,
    QShortcut
)
from PyQt6.QtWidgets import (
    QAbstractButton, QApplication, QButtonGroup, QCheckBox, QComboBox, QDialog, QFileDialog,
    QFormLayout, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QListWidget, QMenu,
    QMessageBox, QPlainTextEdit, QPushButton, QScrollArea, QSlider, QSpinBox, QTableWidget,
    QTableWidgetItem, QToolButton, QVBoxLayout, QWidget,
)

import pdf_forms_engine as E
from pdf_finish import run_qpdf


def erreur_ignoree():
    """Mode « Enregistrer plus de détails » : note l'erreur passée dans le journal détaillé (voir signalement.py)."""
    try:
        import signalement
        signalement.noter_erreur_ignoree()
    except Exception:                                         # noqa: BLE001
        pass

RENDER_DPI = 110
BASE_SCALE = 96.0 / 72.0            # 100 % = taille « écran » (96 ppp)
# Couleurs des champs, comme dans les lecteurs de formulaires courants (bleu clair) :
FIELD_BG = "rgba(205, 220, 255, 150)"         # champ à remplir
FIELD_BORDER = "rgba(80, 115, 200, 150)"
FIELD_HOVER = "rgba(185, 205, 255, 190)"      # sous la souris
FIELD_FOCUS_BG = "rgba(232, 240, 255, 235)"   # champ en cours de saisie
FIELD_FOCUS = "#2a5bd7"
FIELD_REQUIRED = "#d23c3c"                    # obligatoire et encore vide


def zoom_sequences():
    """Toutes les façons d'appeler un zoom avant/arrière au clavier : Ctrl + / −, clavier principal et pavé
    numérique, AZERTY (Ctrl + =), touches multimédia zoom (XF86ZoomIn/Out) et séquences standard de Qt."""
    ctrl, pad = Qt.KeyboardModifier.ControlModifier, Qt.KeyboardModifier.KeypadModifier
    K = Qt.Key
    def combo(mod, key):
        return QKeySequence(QKeyCombination(mod, key))
    zin = [QKeySequence(QKeySequence.StandardKey.ZoomIn), combo(ctrl, K.Key_Plus), combo(ctrl, K.Key_Equal),
           combo(ctrl | Qt.KeyboardModifier.ShiftModifier, K.Key_Equal), combo(ctrl | pad, K.Key_Plus),
           combo(Qt.KeyboardModifier.NoModifier, K.Key_ZoomIn), combo(ctrl, K.Key_ZoomIn)]
    zout = [QKeySequence(QKeySequence.StandardKey.ZoomOut), combo(ctrl, K.Key_Minus), combo(ctrl | pad, K.Key_Minus),
            combo(Qt.KeyboardModifier.NoModifier, K.Key_ZoomOut), combo(ctrl, K.Key_ZoomOut)]
    def unique(seqs):                 # deux raccourcis identiques s'annulent (« ambigus ») : on ne garde qu'un exemplaire
        seen, out = set(), []
        for q in seqs:
            if q.toString() not in seen:
                seen.add(q.toString())
                out.append(q)
        return out
    return unique(zin), unique(zout)


def install_zoom_shortcuts(widget, zoom_in, zoom_out, reset=None):
    """Branche les raccourcis de zoom sur une fenêtre ; renvoie la liste des raccourcis créés."""
    zin, zout = zoom_sequences()
    made = []
    for seq in zin:
        made.append(QShortcut(seq, widget, activated=zoom_in))
    for seq in zout:
        made.append(QShortcut(seq, widget, activated=zoom_out))
    if reset:
        made.append(QShortcut(QKeySequence("Ctrl+0"), widget, activated=reset))
        made.append(QShortcut(QKeySequence(QKeyCombination(Qt.KeyboardModifier.ControlModifier
                                                           | Qt.KeyboardModifier.KeypadModifier, Qt.Key.Key_0)),
                              widget, activated=reset))
    return made


# Format attendu de quelques champs du profil : (texte grisé, infobulle, rappel dans le libellé)
PROFILE_HINTS = {
    "naissance": ("jj/mm/aaaa  (ex. 12/03/1977)",
                  "Écrivez la date ainsi : jour/mois/année, par exemple 12/03/1977.\n"
                  "Les cases jour, mois et année des formulaires sont remplies d'après cette date.", "jj/mm/aaaa"),
    "cp": ("5 chiffres  (ex. 75001)", "Code postal à 5 chiffres, par exemple 75001.", ""),
    "telephone": ("ex. 06 12 34 56 78", "Numéro tel que vous l'écrivez d'habitude, par exemple 06 12 34 56 78.", ""),
    "immatriculation": ("ex. AB-123-CD", "Plaque au format actuel, par exemple AB-123-CD.", ""),
    "iban": ("ex. FR76 3000 6000 0112 3456 7890 189", "IBAN complet ; les espaces sont acceptés.", ""),
    "num_secu": ("15 chiffres", "Numéro de sécurité sociale (15 chiffres).", ""),
}


def readable_label(name):
    """Nom technique d'un champ (« txt_IdentitéMandant[0] ») → texte lisible (« Identité Mandant »).
    Sans info-bulle si ce qui reste n'a pas de sens (« Champ_de_texte1 »)."""
    name = re.sub(r"\[\d+\]", "", name or "")
    name = re.sub(r"^(txt|num|ckb|chk|cb|rb|rad|cmb|lst|dat|date)_", "", name, flags=re.I)
    name = name.replace("_", " ")
    name = re.sub(r"(?<=[a-zà-ÿ])(?=[A-ZÀ-Þ])|(?<=[A-ZÀ-Þ])(?=[A-ZÀ-Þ][a-zà-ÿ])", " ", name)
    name = re.sub(r"\s*\d+$", "", name).strip()
    if re.match(r"(?i)^(champ de texte|case à cocher|text ?field|check ?box|champ)\b", name):
        return ""
    return name


# ─────────────────────────────────────────────────────────────────────
# Profil enregistré : fenêtre de saisie
# ─────────────────────────────────────────────────────────────────────
class PasswordDialog(QDialog):
    """Saisie de mot de passe dans une vraie fenêtre : création (deux fois), changement
    (ancien + nouveau deux fois) ou simple ouverture. Le bouton OK reste grisé tant que la saisie
    n'est pas correcte, avec la raison affichée en direct : impossible de se tromper à la création."""
    MIN_LEN = 6

    def __init__(self, parent, mode, intro="", error=""):
        super().__init__(parent)
        self.mode = mode
        titles = {"create": "Protéger les profils par un mot de passe",
                  "change": "Changer le mot de passe des profils",
                  "unlock": "Profils protégés"}
        self.setWindowTitle(titles[mode])
        self.setMinimumWidth(540)
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        if intro:
            head = QLabel(intro)
            head.setWordWrap(True)
            layout.addWidget(head)
        if error:
            err = QLabel("⚠ " + error)
            err.setStyleSheet("color: #c0392b;")
            layout.addWidget(err)
        form = QFormLayout()
        labels = {"create": ["Mot de passe :", "Encore une fois :"],
                  "change": ["Mot de passe actuel :", "Nouveau mot de passe :", "Encore une fois :"],
                  "unlock": ["Mot de passe :"]}[mode]
        self.edits = []
        for text in labels:
            edit = QLineEdit()
            edit.setEchoMode(QLineEdit.EchoMode.Password)
            edit.setMinimumHeight(30)
            edit.textChanged.connect(self._check)
            form.addRow(text, edit)
            self.edits.append(edit)
        layout.addLayout(form)
        self.show_box = QCheckBox("Afficher le mot de passe")
        self.show_box.toggled.connect(self._toggle_echo)
        layout.addWidget(self.show_box)
        if mode != "unlock":
            warn = QLabel("⚠ En cas d'oubli de ce mot de passe, les profils ne pourront pas être récupérés : "
                          "il faudrait les ressaisir. Il n'est enregistré nulle part.")
            warn.setWordWrap(True)
            warn.setStyleSheet("color: #b36b00;")
            layout.addWidget(warn)
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setMinimumHeight(22)
        layout.addWidget(self.status)
        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = QPushButton("Continuer sans profils" if mode == "unlock" else "Annuler")
        cancel.clicked.connect(self.reject)
        self.ok = QPushButton({"create": "Protéger", "change": "Changer", "unlock": "Ouvrir"}[mode])
        self.ok.setDefault(True)
        self.ok.clicked.connect(self.accept)
        buttons.addWidget(cancel)
        buttons.addWidget(self.ok)
        layout.addLayout(buttons)
        self._check()

    def _toggle_echo(self, shown):
        for edit in self.edits:
            edit.setEchoMode(QLineEdit.EchoMode.Normal if shown else QLineEdit.EchoMode.Password)

    def _check(self, *_):
        """Active OK seulement si la saisie est correcte ; dit pourquoi sinon."""
        values = [e.text() for e in self.edits]
        message, good = "", False
        if self.mode == "unlock":
            good = bool(values[0])
        else:
            new, again = values[-2], values[-1]
            if self.mode == "change" and not values[0]:
                message = "Saisissez d'abord le mot de passe actuel."
            elif len(new) < self.MIN_LEN:
                message = f"Le nouveau mot de passe doit faire au moins {self.MIN_LEN} caractères ({len(new)} pour l'instant)."
            elif new != again:
                message = "Les deux saisies sont différentes."
            elif self.mode == "change" and new == values[0]:
                message = "Le nouveau mot de passe est le même que l'ancien."
            else:
                good = True
                message = "✓ Les deux saisies sont identiques."
        self.status.setText(message)
        self.status.setStyleSheet("color: #1e8449;" if good and message else "color: #b36b00;")
        self.ok.setEnabled(good)

    def passwords(self):
        """create/unlock : (mot de passe,) ; change : (actuel, nouveau)."""
        values = [e.text() for e in self.edits]
        return (values[0], values[1]) if self.mode == "change" else (values[0],)


class ProfilesDialog(QDialog):
    """Les personnes enregistrées (vous, votre famille…) : champs habituels + mémo libre."""

    def __init__(self, parent, profiles):
        super().__init__(parent)
        self.setWindowTitle("Mes profils")
        self.profiles = {"people": [dict(p, data=dict(p["data"]), memo=[list(m) for m in p["memo"]])
                                    for p in profiles["people"]], "current": profiles["current"]}
        self._row = -1
        layout = QVBoxLayout(self)
        note = QLabel("Ces informations restent sur votre ordinateur (dossier de configuration) et ne sont "
                      "jamais envoyées nulle part. Dans un formulaire : clic droit dans un champ → "
                      "« Insérer depuis le profil », ou bouton « Préremplir ».")
        note.setWordWrap(True)
        layout.addWidget(note)
        body = QHBoxLayout()
        left = QVBoxLayout()
        self.people = QListWidget()
        self.people.setMinimumWidth(170)
        self.people.currentRowChanged.connect(self._select)
        left.addWidget(self.people, 1)
        for text, slot, tip in (("Ajouter", self._add, "Ajoute une personne (conjoint, enfant…)."),
                                ("Renommer…", self._rename, ""), ("Supprimer", self._delete, ""),
                                ("Importer des contacts (.vcf)…", self._import_vcf,
                                 "Reprend les coordonnées d'un fichier de contacts (.vcf) exporté de KDE Contacts, "
                                 "Thunderbird ou d'un téléphone.")):
            btn = QPushButton(text)
            btn.setToolTip(tip)
            btn.clicked.connect(slot)
            left.addWidget(btn)
        body.addLayout(left)
        right = QVBoxLayout()
        form = QFormLayout()
        self.edits = {}
        for key, label in E.PROFILE_KEYS:
            edit = QLineEdit()
            hint = PROFILE_HINTS.get(key)
            if hint:
                edit.setPlaceholderText(hint[0])           # visible tant que le champ est vide
                edit.setToolTip(hint[1])                    # reste disponible au survol, même rempli
                label = f"{label} ({hint[2]})" if hint[2] else label     # et rappelé dans le libellé
            self.edits[key] = edit
            form.addRow(label + " :", edit)
        right.addLayout(form)
        right.addWidget(QLabel("Mémo (plaque, n° de contrat, employeur… tout ce que vous voulez retrouver) :"))
        self.memo = QTableWidget(0, 2)
        self.memo.setHorizontalHeaderLabels(["Libellé", "Valeur"])
        self.memo.horizontalHeader().setStretchLastSection(True)
        self.memo.setMinimumHeight(130)
        right.addWidget(self.memo)
        row = QHBoxLayout()
        add_line = QPushButton("+ Ligne")
        add_line.clicked.connect(lambda: self.memo.insertRow(self.memo.rowCount()))
        del_line = QPushButton("− Ligne")
        del_line.clicked.connect(lambda: self.memo.removeRow(self.memo.currentRow()) if self.memo.currentRow() >= 0 else None)
        row.addWidget(add_line)
        row.addWidget(del_line)
        row.addStretch()
        right.addLayout(row)
        body.addLayout(right, 1)
        layout.addLayout(body)
        bottom = QHBoxLayout()
        self.lock_btn = QPushButton()
        self.lock_btn.clicked.connect(self._toggle_protection)
        bottom.addWidget(self.lock_btn)
        self.change_btn = QPushButton("🔑 Changer le mot de passe…")
        self.change_btn.clicked.connect(self._change_password)
        bottom.addWidget(self.change_btn)
        bottom.addStretch()
        cancel = QPushButton("Annuler")
        cancel.clicked.connect(self.reject)
        ok = QPushButton("Enregistrer")
        ok.setDefault(True)
        ok.clicked.connect(self._save)
        bottom.addWidget(cancel)
        bottom.addWidget(ok)
        layout.addLayout(bottom)
        self.setMinimumWidth(720)
        self._fill_list(self.profiles["current"])
        self._refresh_lock()

    def _refresh_lock(self):
        """Texte du bouton de protection selon l'état du fichier des profils."""
        self.change_btn.setVisible(E.crypto_available() and E.profiles_protected())
        if not E.crypto_available():
            self.lock_btn.setText("🔒 Protéger par mot de passe…")
            self.lock_btn.setEnabled(False)
            self.lock_btn.setToolTip("Indisponible : la commande « openssl » est introuvable sur cet ordinateur.")
        elif E.profiles_protected():
            self.lock_btn.setText("🔓 Retirer la protection…")
            self.lock_btn.setToolTip("Les profils sont chiffrés (AES-256) : le mot de passe est demandé à "
                                     "l'ouverture d'un formulaire. Ce bouton les remet en clair.")
        else:
            self.lock_btn.setText("🔒 Protéger par mot de passe…")
            self.lock_btn.setToolTip("Chiffre le fichier des profils (AES-256). Conseillé si vous y mettez un IBAN, "
                                     "des numéros de papiers… Le mot de passe n'est enregistré nulle part.")

    def _toggle_protection(self):
        self._store_current()
        self.profiles["current"] = max(0, min(self.people.currentRow(), len(self.profiles["people"]) - 1))
        try:
            if E.profiles_protected():
                if QMessageBox.question(self, "Mes profils", "Retirer la protection ? Les profils seront de "
                                        "nouveau enregistrés en clair sur l'ordinateur.") != QMessageBox.StandardButton.Yes:
                    return
                E.set_protection(self.profiles, None)
            else:
                dlg = PasswordDialog(self, "create", "Choisissez le mot de passe qui protégera vos profils "
                                     "(IBAN, numéros de papiers…). Il vous sera demandé une fois à chaque "
                                     "ouverture de l'éditeur.")
                if dlg.exec() != QDialog.DialogCode.Accepted:
                    return
                E.set_protection(self.profiles, dlg.passwords()[0])
        except (OSError, E.WrongPassword) as exc:
            QMessageBox.warning(self, "Mes profils", f"Impossible de changer la protection : {exc}")
            return
        self._refresh_lock()

    def _fill_list(self, select):
        self.people.blockSignals(True)
        self.people.clear()
        for person in self.profiles["people"]:
            self.people.addItem(person["name"])
        self.people.blockSignals(False)
        self._row = -1
        self.people.setCurrentRow(max(0, min(select, len(self.profiles["people"]) - 1)))

    def _store_current(self):
        if 0 <= self._row < len(self.profiles["people"]):
            person = self.profiles["people"][self._row]
            person["data"] = {k: e.text().strip() for k, e in self.edits.items()}
            memo = []
            for r in range(self.memo.rowCount()):
                label = (self.memo.item(r, 0).text() if self.memo.item(r, 0) else "").strip()
                value = (self.memo.item(r, 1).text() if self.memo.item(r, 1) else "").strip()
                if label or value:
                    memo.append([label, value])
            person["memo"] = memo

    def _select(self, row):
        self._store_current()
        self._row = row
        if not 0 <= row < len(self.profiles["people"]):
            return
        person = self.profiles["people"][row]
        for key, edit in self.edits.items():
            edit.setText(person["data"].get(key, ""))
        self.memo.setRowCount(0)
        for label, value in person["memo"]:
            r = self.memo.rowCount()
            self.memo.insertRow(r)
            self.memo.setItem(r, 0, QTableWidgetItem(label))
            self.memo.setItem(r, 1, QTableWidgetItem(value))

    def _add(self):
        name, ok = QInputDialog.getText(self, "Nouvelle personne", "Prénom ou nom (ex. : Marie) :")
        if ok and name.strip():
            self._store_current()
            self.profiles["people"].append(E.new_person(name.strip()))
            self._fill_list(len(self.profiles["people"]) - 1)

    def _rename(self):
        row = self.people.currentRow()
        if row < 0:
            return
        name, ok = QInputDialog.getText(self, "Renommer", "Nouveau nom :", text=self.profiles["people"][row]["name"])
        if ok and name.strip():
            self._store_current()
            self.profiles["people"][row]["name"] = name.strip()
            self._fill_list(row)

    def _delete(self):
        row = self.people.currentRow()
        if row < 0 or len(self.profiles["people"]) <= 1:
            QMessageBox.information(self, "Mes profils", "Il faut garder au moins une personne.")
            return
        name = self.profiles["people"][row]["name"]
        if QMessageBox.question(self, "Supprimer", f"Supprimer « {name} » ?") == QMessageBox.StandardButton.Yes:
            self._row = -1
            del self.profiles["people"][row]
            self._fill_list(max(0, row - 1))

    def _import_vcf(self):
        path, _ = QFileDialog.getOpenFileName(self, "Fichier de contacts", os.path.expanduser("~"),
                                              "Contacts (*.vcf *.vcard);;Tous les fichiers (*)")
        if not path:
            return
        try:
            found = E.import_vcard(path)
        except OSError as exc:
            QMessageBox.warning(self, "Mes profils", f"Lecture impossible : {exc}")
            return
        if not found:
            QMessageBox.information(self, "Mes profils", "Aucun contact trouvé dans ce fichier.")
            return
        names = [p["name"] for p in found]
        if len(found) > 1:
            chosen, ok = QInputDialog.getItem(self, "Contacts trouvés",
                                              f"{len(found)} contacts trouvés. Lequel ajouter ?",
                                              ["(tous)"] + names, 0, False)
            if not ok:
                return
            if chosen != "(tous)":
                found = [found[names.index(chosen)]]
        self._store_current()
        self.profiles["people"].extend(found)
        self._fill_list(len(self.profiles["people"]) - len(found))

    def _change_password(self):
        """Change le mot de passe : l'ancien est vérifié avant tout."""
        self._store_current()
        self.profiles["current"] = max(0, min(self.people.currentRow(), len(self.profiles["people"]) - 1))
        error = ""
        while True:
            dlg = PasswordDialog(self, "change", error=error)
            if dlg.exec() != QDialog.DialogCode.Accepted:
                return
            old, new = dlg.passwords()
            try:
                E.change_password(self.profiles, old, new)
            except E.WrongPassword:
                error = "Le mot de passe actuel est incorrect."
                continue
            except OSError as exc:
                QMessageBox.warning(self, "Mes profils", f"Impossible de changer le mot de passe : {exc}")
                return
            QMessageBox.information(self, "Mes profils", "Mot de passe changé. Il servira dès la prochaine "
                                    "ouverture de l'éditeur.")
            return

    def _save(self):
        self._store_current()
        self.profiles["current"] = max(0, min(self.people.currentRow(), len(self.profiles["people"]) - 1))
        try:
            E.save_profiles(self.profiles)
        except OSError as exc:
            QMessageBox.warning(self, "Mes profils", f"Impossible d'enregistrer : {exc}")
            return
        self.accept()


# ─────────────────────────────────────────────────────────────────────
# Éléments posés sur la page
# ─────────────────────────────────────────────────────────────────────
class SmartEdit(QLineEdit):
    """Champ de texte avec, au clic droit, l'insertion depuis le profil et la date du jour."""

    def __init__(self, dialog, on_delete=None, parent=None):
        super().__init__(parent)
        self.dialog = dialog
        self.on_delete = on_delete
        self.comb_cells = 0             # champ « une lettre par case » : nombre de cases à dessiner
        self.comb_color = QColor(80, 115, 200, 110)

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.comb_cells > 1:
            p = QPainter(self)
            p.setPen(QPen(self.comb_color, 1))
            cell = self.width() / self.comb_cells
            for i in range(1, self.comb_cells):
                x = int(round(i * cell))
                p.drawLine(x, 2, x, self.height() - 3)
            p.end()

    def event(self, event):
        # Ctrl+Z / Ctrl+Maj+Z / Ctrl+Y : ceux de la fenêtre (annulent tout, pas à pas), pas ceux du champ
        if event.type() == event.Type.ShortcutOverride and (
                event.matches(QKeySequence.StandardKey.Undo) or event.matches(QKeySequence.StandardKey.Redo)):
            event.ignore()
            return True
        return super().event(event)

    def contextMenuEvent(self, event):
        menu = self.createStandardContextMenu()
        menu.addSeparator()
        self.dialog.add_insert_menu(menu, self.insert)
        if self.on_delete:
            menu.addSeparator()
            menu.addAction("Supprimer ce texte", self.on_delete)
        menu.exec(event.globalPos())
        menu.deleteLater()


class SmartMultiEdit(QPlainTextEdit):
    def __init__(self, dialog, parent=None):
        super().__init__(parent)
        self.dialog = dialog
        self.setUndoRedoEnabled(False)

    def contextMenuEvent(self, event):
        menu = self.createStandardContextMenu()
        menu.addSeparator()
        self.dialog.add_insert_menu(menu, self.insertPlainText)
        menu.exec(event.globalPos())
        menu.deleteLater()


class MarkButton(QAbstractButton):
    """Case à cocher (✕) ou case ronde (●) posée sur le formulaire."""

    def __init__(self, radio=False, parent=None, mark=None):
        super().__init__(parent)
        self.radio = radio
        self.mark = mark or ("circle" if radio else "check")
        self.highlight = True
        self.required = False
        self.alert = False              # obligatoire et pas encore rempli (calculé par la fenêtre)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)      # Tab passe aussi par les cases

    def enterEvent(self, event):
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        if self.highlight:
            fond = QColor(185, 205, 255, 190) if self.underMouse() else QColor(205, 220, 255, 150)
            if self.hasFocus():
                bord = QPen(QColor(FIELD_FOCUS), 2)
            elif self.alert:
                bord = QPen(QColor(FIELD_REQUIRED), 1.5)
            else:
                bord = QPen(QColor(80, 115, 200, 150), 1)
            p.setBrush(fond)
            p.setPen(bord)
            p.drawEllipse(r) if self.radio else p.drawRect(r)
        elif self.hasFocus():
            p.setPen(QPen(QColor(FIELD_FOCUS), 2))
            p.drawEllipse(r) if self.radio else p.drawRect(r)
        if self.isChecked():
            p.setPen(QPen(QColor("#000000")))
            E.draw_mark(p, self.mark, r.left(), r.top(), r.right(), r.bottom())
        p.end()

    def focusInEvent(self, event):
        self.update()
        super().focusInEvent(event)

    def focusOutEvent(self, event):
        self.update()
        super().focusOutEvent(event)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Space:                   # espace coche / décoche, comme partout
            self.click()
            return
        super().keyPressEvent(event)


class FreeItem(QWidget):
    """Texte ou croix posé librement (formulaire sans champs). Position et taille en points."""

    HANDLE = 14

    def __init__(self, page_view, kind, x, y, size, text="", image_path=""):
        super().__init__(page_view)
        self.page_view, self.kind, self.x, self.y, self.size = page_view, kind, x, y, size
        self.image_path = image_path
        self.image = QImage(image_path) if kind == "image" else None
        self._drag = None
        self.dialog = page_view.dialog
        self.edit = None
        if kind == "text":
            self.edit = SmartEdit(self.dialog, on_delete=self.remove, parent=self)
            self.edit.setText(text)
            self.edit.textChanged.connect(self.place)
            self.edit.textChanged.connect(lambda *_: self.dialog.changed())
            self.edit.installEventFilter(self)
            self.setCursor(Qt.CursorShape.SizeAllCursor)
        else:
            self.setCursor(Qt.CursorShape.SizeAllCursor)
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.show()
        self.place()

    def text(self):
        return self.edit.text() if self.edit else ""

    def set_size(self, size):
        """Change la taille en gardant le centre (croix, signature) ou le milieu de la ligne (texte) en place :
        agrandir ou réduire une croix posée dans une case ne la fait plus glisser vers le bas et la droite."""
        old = self.size
        d = size - old
        if self.kind == "cross":
            self.x, self.y = max(0.0, self.x - d / 2.0), max(0.0, self.y - d / 2.0)
        elif self.kind == "image":
            ratio = self.image.height() / self.image.width() if self.image and self.image.width() else 0.4
            self.x, self.y = max(0.0, self.x - d / 2.0), max(0.0, self.y - d * ratio / 2.0)
        elif self.kind == "text":
            self.y = max(0.0, self.y - d * 0.75)
        self.size = size
        self.place()
        self.dialog.changed()

    def place(self, *_):
        scale = self.page_view.scale
        px = max(6.0, self.size * scale)
        if self.kind == "image":
            ratio = self.image.height() / self.image.width() if self.image and self.image.width() else 0.4
            self.setGeometry(int(self.x * scale), int(self.y * scale), max(12, int(px)), max(8, int(px * ratio)))
            return
        if self.kind == "cross":
            side = max(12, int(px))
            self.setGeometry(int(self.x * scale), int(self.y * scale), side, side)
            return
        font = QFont()
        font.setPixelSize(max(6, int(px)))
        self.edit.setFont(font)
        width = int(QFontMetricsF(font).horizontalAdvance(self.edit.text() or "          ") + 18)
        height = int(px * 1.5)
        self.setGeometry(int(self.x * scale) - self.HANDLE, int(self.y * scale), width + self.HANDLE, height)
        self.edit.setGeometry(self.HANDLE, 0, width, height)
        self.edit.setStyleSheet(f"QLineEdit {{ background: {FIELD_BG}; border: 1px solid {FIELD_BORDER};"
                                " padding: 0px; margin: 0px; }")

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        if self.kind == "image":
            if self.image and not self.image.isNull():
                p.drawImage(QRectF(self.rect()), self.image)
            if self.hasFocus():
                p.setPen(QPen(QColor("#2a7fff"), 1, Qt.PenStyle.DashLine))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawRect(self.rect().adjusted(0, 0, -1, -1))
        elif self.kind == "cross":
            r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
            p.setPen(QPen(QColor("#000000"), max(1.4, r.width() * 0.12), Qt.PenStyle.SolidLine,
                          Qt.PenCapStyle.RoundCap))
            p.drawLine(r.topLeft(), r.bottomRight())
            p.drawLine(r.topRight(), r.bottomLeft())
            if self.hasFocus():
                p.setPen(QPen(QColor("#2a7fff"), 1, Qt.PenStyle.DashLine))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawRect(self.rect().adjusted(0, 0, -1, -1))
        else:
            p.setPen(QColor("#555555"))
            p.drawText(QRectF(0, 0, self.HANDLE, self.height()), Qt.AlignmentFlag.AlignCenter, "✥")
        p.end()

    def nudge(self, dx, dy):
        """Décale l'élément de dx, dy points (touches fléchées : placement précis)."""
        width_pt, height_pt = self.page_view.size_pt
        self.x = min(max(0.0, self.x + dx), width_pt - 4)
        self.y = min(max(0.0, self.y + dy), height_pt - 4)
        self.place()
        self.dialog.changed()

    STEPS = {Qt.Key.Key_Left: (-1, 0), Qt.Key.Key_Right: (1, 0), Qt.Key.Key_Up: (0, -1), Qt.Key.Key_Down: (0, 1)}

    def _nudge_key(self, event):
        """Flèche (Alt + flèche dans un texte) = 1 point ; avec Maj = 5 points."""
        step = self.STEPS.get(event.key())
        if step is None:
            return False
        k = 5 if event.modifiers() & Qt.KeyboardModifier.ShiftModifier else 1
        self.nudge(step[0] * k, step[1] * k)
        return True

    def eventFilter(self, obj, event):
        if (obj is self.edit and event.type() == event.Type.KeyPress
                and event.modifiers() & Qt.KeyboardModifier.AltModifier and self._nudge_key(event)):
            return True
        if obj is self.edit and event.type() == event.Type.FocusIn:
            self.dialog.select_item(self)
        elif obj is self.edit and event.type() == event.Type.FocusOut and not self.edit.text().strip():
            QTimer.singleShot(0, self._remove_if_empty)
        return super().eventFilter(obj, event)

    def _remove_if_empty(self):
        if self.edit and not self.edit.text().strip() and not self.edit.hasFocus():
            self.remove()

    def remove(self):
        self.page_view.items.remove(self) if self in self.page_view.items else None
        self.dialog.forget_item(self)
        self.setParent(None)
        self.deleteLater()
        self.dialog.changed()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.setFocus()
            self.dialog.select_item(self)
            self._drag = (event.globalPosition(), self.pos())
        event.accept()

    def mouseMoveEvent(self, event):
        if self._drag:
            delta = event.globalPosition() - self._drag[0]
            scale = self.page_view.scale
            handle = self.HANDLE if self.kind == "text" else 0
            new = self._drag[1] + delta.toPoint()
            width_pt, height_pt = self.page_view.size_pt
            self.x = min(max(0.0, (new.x() + handle) / scale), width_pt - 4)
            self.y = min(max(0.0, new.y() / scale), height_pt - 4)
            self.place()
        event.accept()

    def mouseReleaseEvent(self, event):
        if self._drag is not None:
            self.dialog.changed()
        self._drag = None
        event.accept()

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace) and self.kind in ("cross", "image"):
            self.remove()
        elif self._nudge_key(event):
            pass
        else:
            super().keyPressEvent(event)

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        menu.addAction("Supprimer", self.remove)
        menu.exec(event.globalPos())
        menu.deleteLater()


# ─────────────────────────────────────────────────────────────────────
# Une page
# ─────────────────────────────────────────────────────────────────────
class PageView(QWidget):
    def __init__(self, dialog, index, image_path, size_pt):
        super().__init__()
        self.dialog, self.index, self.size_pt = dialog, index, size_pt
        self.pix = QPixmap(image_path)
        self.scale = 1.0
        self._cache = None
        self.fields = []        # (champ, widget)
        self.items = []

    def set_scale(self, scale):
        self.scale = scale
        self._cache = None
        self.setFixedSize(int(self.size_pt[0] * scale), int(self.size_pt[1] * scale))
        for field, widget in self.fields:
            self.place_field(field, widget)
        for item in self.items:
            item.place()
        self.update()

    def place_field(self, field, widget):
        x0, y0, x1, y1 = field["rect"]
        s = self.scale
        widget.setGeometry(int(x0 * s), int(y0 * s), max(6, int((x1 - x0) * s)), max(6, int((y1 - y0) * s)))
        self.dialog.style_field(field, widget, s)

    def paintEvent(self, _event):
        if self.pix.isNull():
            return
        if self._cache is None or self._cache.size() != self.size():
            self._cache = self.pix.scaled(self.size(), Qt.AspectRatioMode.IgnoreAspectRatio,
                                          Qt.TransformationMode.SmoothTransformation)
        p = QPainter(self)
        p.drawPixmap(0, 0, self._cache)
        p.setPen(QPen(QColor(0, 0, 0, 60), 1))
        p.drawRect(0, 0, self.width() - 1, self.height() - 1)
        p.end()

    def mousePressEvent(self, event):
        mode = self.dialog.mode
        if event.button() != Qt.MouseButton.LeftButton or mode not in ("text", "cross", "sign"):
            return
        size = float(self.dialog.size_spin.value())
        x = event.position().x() / self.scale
        y = event.position().y() / self.scale
        image_path = ""
        if mode == "sign":
            image_path = self.dialog.current_signature_path()
            if not image_path:
                self.dialog.choose_signature()
                return
            ratio = (QImage(image_path).height() / max(1, QImage(image_path).width()))
            x, y, mode = x - size / 2, y - size * ratio / 2, "image"
        elif mode == "cross":
            x, y = x - size / 2, y - size / 2
        else:
            y = y - size * 0.75
        item = FreeItem(self, mode, max(0.0, x), max(0.0, y), size, image_path=image_path)
        self.items.append(item)
        self.dialog.select_item(item)
        item.setFocus()
        if item.edit:
            item.edit.setFocus()
        self.dialog.changed()
        if mode == "text":
            click_x, click_y = event.position().x() / self.scale, event.position().y() / self.scale
            self.dialog.pick_from_profile(item, self.index, click_x, click_y, event.globalPosition().toPoint())


# ─────────────────────────────────────────────────────────────────────
# La fenêtre
# ─────────────────────────────────────────────────────────────────────
class FormDialog(QDialog):
    def __init__(self, parent, pdf_path, work_dir, display_name, origin_path=None, signatures=None):
        """signatures : accès aux signatures de l'éditeur (None = bouton absent) :
        {"list": noms, "path": nom → fichier PNG, "dialog": fenêtre de gestion}."""
        super().__init__(parent)
        # Vraie fenêtre et non « boîte de dialogue » : Cinnamon et GNOME n'y mettent sinon que la croix (ni réduire, ni agrandir)
        self.setWindowFlags(Qt.WindowType.Window)
        self.signatures = signatures
        self._restoring = False
        self._force_close = False
        self.history, self.hist_pos = [], -1
        self._mode_sizes = {"text": 11, "cross": 11, "sign": 120}
        self.pdf_path, self.work_dir = pdf_path, work_dir
        self.display_name = display_name
        self.origin_path = origin_path or pdf_path
        self.saved_path = None
        self.grid_path = ""               # « Mettre dans la grille » : document rempli, que la fenêtre principale reprend
        self.filled_pages = set()         # numéros des pages où quelque chose a été rempli ou ajouté
        self.form_pages = set()           # numéros des pages du formulaire (vide : tout le document)
        self.mode = "fill"
        self.selected = None
        self.by_key = {}            # clé du champ → widgets (un champ répété sur plusieurs pages)
        self.pages = []
        self.setWindowTitle(f"Formulaire — {display_name}")
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            self.info = E.scan(pdf_path)
            images = self._render(pdf_path)
        finally:
            QApplication.restoreOverrideCursor()
        self.profiles_locked = False
        self.profiles = self._load_profiles()
        self._build_ui(images)

    # ---- profils protégés ----
    def _load_profiles(self, ask=False):
        """Profils de l'ordinateur. S'ils sont protégés : sans « ask », ils restent verrouillés (le mot de
        passe n'est demandé que quand on en a besoin) ; avec « ask », il est demandé (3 essais)."""
        try:
            return E.load_profiles()
        except E.ProfilesLocked:
            pass
        error = ""
        for _attempt in range(3 if ask else 0):
            dlg = PasswordDialog(self, "unlock", "Les profils de cet ordinateur sont protégés par un mot de passe.",
                                 error=error)
            if dlg.exec() != QDialog.DialogCode.Accepted:
                break
            try:
                return E.unlock(dlg.passwords()[0])
            except E.WrongPassword:
                error = "Mot de passe incorrect."
        self.profiles_locked = True            # profils verrouillés : liste vide, rien n'est enregistré
        return {"people": [E.new_person("🔒 Profils protégés")], "current": 0}

    def _ensure_unlocked(self):
        """Redemande le mot de passe si l'utilisateur a renoncé au début. Vrai si les profils sont lisibles."""
        if not self.profiles_locked:
            return True
        self.profiles_locked = False
        self.profiles = self._load_profiles(ask=True)
        if not self.profiles_locked:
            self._fill_people()
            return True
        self._fill_people()
        return False

    # ---- construction ----
    def goto_page(self, n):
        """Fait défiler la fenêtre jusqu'à la page n (1 = première), une fois la fenêtre affichée."""
        def go():
            if 1 <= n <= len(self.pages):
                page = self.pages[n - 1]
                if page.isHidden():                # page sans champ, masquée : la première du formulaire
                    page = next(p for p in self.pages if not p.isHidden())
                self.scroll.verticalScrollBar().setValue(max(0, page.y() - 6))
        QTimer.singleShot(300, go)

    def _render(self, pdf_path):
        prefix = os.path.join(self.work_dir, f"formulaire-page{id(self) % 100000}")
        affiche = os.path.join(self.work_dir, f"formulaire-affichage{id(self) % 100000}.pdf")
        try:                    # champs d'origine masqués : pas de texte en double sous les champs de saisie
            if E.copy_for_display(pdf_path, affiche, self.info["fields"]):
                pdf_path = affiche
        except Exception:       # noqa: BLE001 — à défaut, on affiche la page telle quelle
            erreur_ignoree()
        subprocess.run(["pdftoppm", "-r", str(RENDER_DPI), "-jpeg", pdf_path, prefix],
                       capture_output=True, timeout=300)
        base = os.path.basename(prefix)
        found = [f for f in os.listdir(self.work_dir) if re.fullmatch(re.escape(base) + r"-\d+\.jpg", f)]
        found.sort(key=lambda f: int(re.findall(r"\d+", f)[-1]))
        return [os.path.join(self.work_dir, f) for f in found]

    def _tool(self, text, mode, tip):
        btn = QToolButton()
        btn.setText(text)
        btn.setCheckable(True)
        btn.setToolTip(tip)
        btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        btn.setMinimumHeight(32)
        btn.clicked.connect(lambda _=False, m=mode: self.set_mode(m))
        self.mode_group.addButton(btn)
        self.mode_buttons[mode] = btn
        return btn

    def _build_ui(self, images):
        layout = QVBoxLayout(self)
        bar = QHBoxLayout()
        self.btn_undo = QPushButton("↶ Annuler")
        self.btn_undo.setToolTip("Annule la dernière action, une par une (Ctrl+Z)")
        self.btn_undo.clicked.connect(self.undo)
        self.btn_redo = QPushButton("↷ Rétablir")
        self.btn_redo.setToolTip("Rétablit l'action annulée (Ctrl+Maj+Z)")
        self.btn_redo.clicked.connect(self.redo)
        bar.addWidget(self.btn_undo)
        bar.addWidget(self.btn_redo)
        bar.addSpacing(10)
        QShortcut(QKeySequence("Ctrl+Z"), self, activated=self.undo)
        QShortcut(QKeySequence("Ctrl+Shift+Z"), self, activated=self.redo)
        QShortcut(QKeySequence("Ctrl+Y"), self, activated=self.redo)
        install_zoom_shortcuts(self, lambda: self.zoom_by(10), lambda: self.zoom_by(-10), lambda: self.zoom.setValue(100))
        self.mode_group = QButtonGroup(self)
        self.mode_group.setExclusive(True)
        self.mode_buttons = {}
        bar.addWidget(self._tool("Remplir les champs", "fill",
                                 "Cliquez ou écrivez directement dans les champs du formulaire."))
        bar.addWidget(self._tool("✎ Ajouter du texte", "text",
                                 "Le curseur est une barre de la hauteur du texte : le texte commence "
                                 "à la barre et se centre sur elle. Cliquez, puis écrivez.\n"
                                 "Pour ajuster : glissez le repère ✥, ou Alt + flèches (1 point, avec Maj : 5)."))
        bar.addWidget(self._tool("✕ Ajouter une croix", "cross",
                                 "Cliquez dans une case pour y mettre une croix. Glissez la croix pour "
                                 "la déplacer ; touche Suppr (ou clic droit) pour l'enlever."))
        self.mode_buttons["fill"].setChecked(True)
        if self.signatures:
            bar.addWidget(self._tool("✍ Signature", "sign",
                                     "Cliquez sur la page à l'endroit voulu pour y poser la signature choisie "
                                     "à droite. Glissez-la pour la déplacer ; « Taille » règle sa largeur."))
            self.sig_combo = QComboBox()
            self.sig_combo.setToolTip("Signature à poser.")
            self.sig_combo.setMinimumWidth(110)
            bar.addWidget(self.sig_combo)
            manage = QPushButton("Gérer…")
            manage.setToolTip("Dessiner une signature, en importer une depuis une photo ou un scan, "
                              "les renommer ou les supprimer.")
            manage.clicked.connect(self.choose_signature)
            bar.addWidget(manage)
            self.refresh_signatures()
        self.mode_buttons["fill"].setChecked(True)
        bar.addSpacing(10)
        bar.addWidget(QLabel("Taille :"))
        self.size_spin = QSpinBox()
        self.size_spin.setRange(6, 400)
        self.size_spin.setValue(11)
        self.size_spin.setSuffix(" pt")
        self.size_spin.setToolTip("Taille du texte et des croix que vous ajoutez, largeur d'une signature "
                                  "(change aussi l'élément sélectionné).")
        self.size_spin.valueChanged.connect(self._size_changed)
        bar.addWidget(self.size_spin)
        self.size_slider = QSlider(Qt.Orientation.Horizontal)
        self.size_slider.setFixedWidth(110)
        self.size_slider.setToolTip("Curseur de taille : agrandit ou réduit en direct l'élément sélectionné "
                                    "(la croix ou le texte que vous venez de poser), sans le déplacer.")
        self.size_slider.valueChanged.connect(self.size_spin.setValue)
        self.size_spin.valueChanged.connect(self._sync_size_slider)
        bar.addWidget(self.size_slider)
        self._sync_size_slider(self.size_spin.value())
        bar.addStretch()
        layout.addLayout(bar)
        bar = QHBoxLayout()              # deuxième ligne : personne, profils, affichage
        bar.addWidget(QLabel("Personne :"))
        self.person_combo = QComboBox()
        self.person_combo.setToolTip("Qui remplit ce formulaire : ses informations servent au clic droit "
                                     "« Insérer depuis le profil » et à « Préremplir ».")
        self.person_combo.currentIndexChanged.connect(self._person_changed)
        bar.addWidget(self.person_combo)
        profile_btn = QPushButton("Profils…")
        profile_btn.setToolTip("Ajouter, modifier ou importer les coordonnées (vous, votre famille…), avec un mémo libre. "
                               "Elles restent sur votre ordinateur.")
        profile_btn.clicked.connect(self.edit_profile)
        bar.addWidget(profile_btn)
        self.prefill_btn = QPushButton("Préremplir")
        self.prefill_btn.setToolTip("Remplit les champs vides que le profil permet de deviner (nom, adresse, "
                                    "code postal, date du jour…). À vérifier ensuite.")
        self.prefill_btn.clicked.connect(self.prefill)
        bar.addWidget(self.prefill_btn)
        self.suggest_box = QCheckBox("Menu profil au clic")
        self.suggest_box.setChecked(True)
        self.suggest_box.setToolTip("Mode « Ajouter du texte » : au clic sur la page, un menu propose les infos du "
                                    "profil (celle qui correspond au mot écrit à gauche est en premier). "
                                    "Décochez pour écrire librement.")
        bar.addWidget(self.suggest_box)
        self._fill_people()
        self.highlight_box = QCheckBox("Surligner les champs")
        self.highlight_box.setChecked(True)
        self.highlight_box.toggled.connect(lambda _: self.restyle())
        bar.addWidget(self.highlight_box)
        bar.addStretch()
        bar.addWidget(QLabel("Zoom :"))
        self.zoom = QSlider(Qt.Orientation.Horizontal)
        self.zoom.setRange(50, 220)
        self.zoom.setValue(110)
        self.zoom.setFixedWidth(170)
        self.zoom.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.zoom.setTickInterval(50)                      # repères à 50, 100, 150, 200 %
        self.zoom.valueChanged.connect(self.apply_zoom)
        bar.addWidget(self.zoom)
        self.zoom_label = QLabel("110 %")
        self.zoom_label.setMinimumWidth(46)
        bar.addWidget(self.zoom_label)
        layout.addLayout(bar)

        n_fields = len([f for f in self.info["fields"] if not f["readonly"]])
        if self.info["xfa_only"]:
            note = ("Ce formulaire est de type « dynamique » (XFA) : ses champs ne peuvent pas être lus "
                    "ici. Utilisez « Ajouter du texte » et « Ajouter une croix ».")
        elif n_fields:
            note = (f"{n_fields} champ(s) à remplir sur {len(self.info['pages'])} page(s). "
                    "Tab passe au champ suivant. Clic droit dans un champ : insérer depuis votre profil, la date…")
        else:
            note = ("Aucun champ prévu dans ce PDF : utilisez « Ajouter du texte » et « Ajouter une croix » "
                    "puis cliquez sur la page.")
        self.note = QLabel(note)
        self.note.setWordWrap(True)
        layout.addWidget(self.note)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        container = QWidget()
        col = QVBoxLayout(container)
        col.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        col.setSpacing(14)
        for i, size in enumerate(self.info["pages"]):
            image = images[i] if i < len(images) else ""
            view = PageView(self, i, image, size)
            self.pages.append(view)
            col.addWidget(view, alignment=Qt.AlignmentFlag.AlignHCenter)
        self.scroll.setWidget(container)
        layout.addWidget(self.scroll, 1)
        self._create_fields()
        widest = max((w for w, _h in self.info["pages"]), default=595.0)
        fit = int((min(980, QApplication.primaryScreen().availableGeometry().width() - 80)
                   if QApplication.primaryScreen() else 980) - 60) / (widest * BASE_SCALE) * 100
        self.zoom.setValue(int(max(50, min(110, fit))))       # page entière en largeur, sans défilement horizontal
        self.apply_zoom(self.zoom.value())
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(600)
        self._timer.timeout.connect(self._commit)
        self._commit()               # état de départ
        self._saved_state = self.history[0]

        bottom = QHBoxLayout()
        self.keep_box = QCheckBox("Garder le formulaire modifiable")
        self.keep_box.setToolTip("Coché : les champs restent remplissables dans le PDF obtenu (l'aspect "
                                 "peut varier selon le lecteur).\nDécoché (conseillé) : le formulaire est "
                                 "figé, il s'affiche et s'imprime pareil partout.")
        self.keep_box.setEnabled(bool(n_fields))
        bottom.addWidget(self.keep_box)
        self.only_box = QCheckBox("Seulement les pages du formulaire")
        self.only_box.setChecked(True)
        self.only_box.setToolTip("Coché : seules les pages qui ont des champs, ou que vous avez remplies, sont affichées et enregistrées.\n"
                                 "Décoché : le document entier est affiché et enregistré.")
        champs = {f["page"] for f in self.info["fields"]}
        self.only_box.setVisible(bool(champs) and len(champs) < len(self.info["pages"]))      # sans objet si tout est formulaire
        self.only_box.toggled.connect(self._afficher_pages)
        self._afficher_pages()
        bottom.addWidget(self.only_box)
        bottom.addSpacing(16)
        self.progress_label = QLabel()
        self.progress_label.setToolTip("Champs de texte et listes déjà remplis (les cases à cocher ne comptent pas).")
        bottom.addWidget(self.progress_label)
        self.next_empty_btn = QPushButton("Champ vide suivant")
        self.next_empty_btn.setToolTip("Va au prochain champ encore vide (les champs obligatoires d'abord).")
        self.next_empty_btn.clicked.connect(self.next_empty)
        bottom.addWidget(self.next_empty_btn)
        bottom.addStretch()
        cancel = QPushButton("Annuler")
        cancel.clicked.connect(self.reject)
        save = QPushButton("Enregistrer sous…")
        save.clicked.connect(lambda: self.save())
        save.setToolTip("Enregistre le formulaire rempli dans un nouveau fichier PDF. La grille de vignettes ne change pas.")
        self.grid_btn = QPushButton("Mettre dans la grille")
        self.grid_btn.setObjectName("primary")
        self.grid_btn.setDefault(True)
        self.grid_btn.setToolTip("Referme cette fenêtre et montre les pages remplies dans la grille de vignettes, à la place des pages vides.\n"
                                 "Les autres pages ne changent pas. Vous enregistrerez le PDF à la fin, avec tout le reste.")
        self.grid_btn.clicked.connect(self.to_grid)
        bottom.addWidget(cancel)
        bottom.addWidget(save)
        bottom.addWidget(self.grid_btn)
        layout.addLayout(bottom)
        self._update_progress()

        screen = QApplication.primaryScreen().availableGeometry() if QApplication.primaryScreen() else None
        width = min(980, (screen.width() - 80) if screen else 980)
        height = min(860, (screen.height() - 80) if screen else 860)
        self.resize(width, height)

    def _create_fields(self):
        groups = {}
        for field in self.info["fields"]:
            if field["readonly"]:
                continue
            view = self.pages[field["page"] - 1]
            kind = field["kind"]
            if kind == "text":
                if field.get("multiline"):
                    widget = SmartMultiEdit(self, view)
                    widget.setPlainText(field["value"])
                    widget.textChanged.connect(lambda w=widget, k=field["key"]: self._sync_text(k, w, w.toPlainText()))
                else:
                    widget = SmartEdit(self, parent=view)
                    widget.setText(field["value"])
                    if field.get("password"):
                        widget.setEchoMode(QLineEdit.EchoMode.Password)
                    if field.get("maxlen"):
                        widget.setMaxLength(field["maxlen"])
                    widget.textChanged.connect(lambda t, w=widget, k=field["key"]: self._sync_text(k, w, t))
                    widget.textChanged.connect(lambda _t, f=field, w=widget, v=view: self.style_field(f, w, v.scale))
            elif kind in ("check", "radio"):
                widget = MarkButton(radio=(kind == "radio"), parent=view, mark=field.get("mark"))
                widget.required = bool(field.get("required"))
                widget.setChecked(field["checked"])
                if kind == "radio":
                    groups.setdefault(field["key"], []).append(widget)
                    widget.toggled.connect(lambda on, w=widget, k=field["key"]: self._radio_toggled(k, w, on))
            else:
                widget = QComboBox(view)
                widget.setEditable(bool(field.get("editable")))
                widget.addItem("")
                widget.addItems(field["choices"])
                widget.setCurrentText(field["value"])
            if kind in ("check", "radio"):
                widget.toggled.connect(lambda *_: self.changed())
            elif kind == "choice":
                widget.currentTextChanged.connect(lambda *_: self.changed())
            elif isinstance(widget, QPlainTextEdit):
                widget.textChanged.connect(self.changed)
            else:
                widget.textChanged.connect(lambda *_: self.changed())
            # obligatoire (bordure rouge tant qu'il est vide) et compteur « champs remplis »
            if isinstance(widget, MarkButton):
                widget.toggled.connect(lambda *_, f=field, w=widget, v=view: self._field_edited(f, w, v))
            elif isinstance(widget, QComboBox):
                widget.currentTextChanged.connect(lambda *_, f=field, w=widget, v=view: self._field_edited(f, w, v))
            else:
                widget.textChanged.connect(lambda *_, f=field, w=widget, v=view: self._field_edited(f, w, v))
            tip = readable_label(field["label"])
            if field.get("required"):
                tip = (tip + "\n" if tip else "") + "Champ obligatoire."
            widget.setToolTip(tip)
            widget.show()
            view.fields.append((field, widget))
            self.by_key.setdefault(field["key"], []).append((field, widget))
        self._radio_groups = groups

    # ---- champs remplis / champ vide suivant ----
    def _fields_to_fill(self):
        """Champs de texte et listes à remplir, dans l'ordre des pages (les cases à cocher ne comptent pas)."""
        return [(f, w) for page in self.pages for f, w in page.fields if not isinstance(w, MarkButton)]

    def _field_edited(self, field, widget, view):
        if field.get("required") and not isinstance(widget, QLineEdit):
            self.style_field(field, widget, view.scale)
        self._update_progress()

    def _update_progress(self):
        if not hasattr(self, "progress_label"):
            return
        champs = self._fields_to_fill()
        remplis = sum(1 for _f, w in champs if self.field_value(w))
        oblig = sum(1 for f, w in champs if f.get("required") and not self.field_value(w))
        # cases obligatoires : une case à cocher doit l'être ; un groupe de cases rondes, avoir un choix
        groupes = {}
        for page in self.pages:
            for f, w in page.fields:
                if isinstance(w, MarkButton):
                    groupes.setdefault((f["kind"], f["key"] if f["kind"] == "radio" else id(w)), []).append((f, w))
        for membres in groupes.values():
            requis = any(f.get("required") for f, _w in membres)
            vide = not any(w.isChecked() for _f, w in membres)
            for _f, w in membres:
                if w.alert != (requis and vide):
                    w.alert = requis and vide
                    w.update()
            oblig += 1 if requis and vide else 0
        texte = f"Champs remplis : {remplis} sur {len(champs)}"
        if oblig:
            texte += " — " + f"{oblig} obligatoire(s) à remplir"
        self.progress_label.setText(texte)
        self.progress_label.setVisible(bool(champs))
        self.next_empty_btn.setVisible(bool(champs))
        self.next_empty_btn.setEnabled(remplis < len(champs))

    def next_empty(self):
        """Va au champ vide suivant (après celui en cours), en commençant par les obligatoires."""
        champs = self._fields_to_fill()
        vides = [(f, w) for f, w in champs if not self.field_value(w)]
        if not vides:
            return
        actuel = QApplication.focusWidget()
        ordre = [w for _f, w in champs]
        depart = ordre.index(actuel) + 1 if actuel in ordre else 0
        suite = [(f, w) for f, w in vides if ordre.index(w) >= depart] + \
                [(f, w) for f, w in vides if ordre.index(w) < depart]
        oblig = [x for x in suite if x[0].get("required")]
        _f, cible = (oblig or suite)[0]
        self.scroll.ensureWidgetVisible(cible, 60, 120)
        cible.setFocus(Qt.FocusReason.TabFocusReason)

    # ---- comportement ----
    def set_mode(self, mode):
        self.mode = mode
        if mode in self._mode_sizes:
            self.size_spin.blockSignals(True)
            self.size_spin.setValue(self._mode_sizes[mode])
            self.size_spin.blockSignals(False)
        for page in self.pages:
            for _field, widget in page.fields:
                widget.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, mode != "fill")
        self._sync_size_slider(self.size_spin.value())
        self.update_cursor()

    def text_cursor(self):
        """Curseur du mode Texte : une barre verticale de la hauteur du texte à l'écran. Son centre
        est l'endroit cliqué : le texte commence à la barre, centré sur elle en hauteur."""
        scale = self.pages[0].scale if self.pages else BASE_SCALE
        height = max(14, min(96, int(self.size_spin.value() * scale * 1.25)))
        width = 11
        pix = QPixmap(width, height + 4)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        for color, w in ((QColor("white"), 3), (QColor("black"), 1)):      # liseré blanc : visible sur fond noir
            p.setPen(QPen(color, w))
            p.drawLine(5, 2, 5, height + 1)
            p.drawLine(2, 2, 8, 2)
            p.drawLine(2, height + 1, 8, height + 1)
        p.end()
        return QCursor(pix, 5, 2 + height // 2)

    def update_cursor(self):
        """Curseur de la page selon l'outil (et la taille du texte, qui change la barre)."""
        if self.mode == "text":
            cursor = self.text_cursor()
        elif self.mode in ("cross", "sign"):
            cursor = QCursor(Qt.CursorShape.CrossCursor)
        else:
            cursor = QCursor(Qt.CursorShape.ArrowCursor)
        for page in self.pages:
            page.setCursor(cursor)

    def _sync_text(self, key, source, text):
        for _field, widget in self.by_key.get(key, []):
            if widget is source:
                continue
            widget.blockSignals(True)
            if isinstance(widget, QPlainTextEdit):
                widget.setPlainText(text)
            else:
                widget.setText(text)
            widget.blockSignals(False)

    def _radio_toggled(self, key, widget, on):
        if on:
            for other in self._radio_groups.get(key, []):
                if other is not widget and other.isChecked():
                    other.blockSignals(True)
                    other.setChecked(False)
                    other.blockSignals(False)
                    other.update()

    def select_item(self, item):
        self.selected = item
        self.size_spin.blockSignals(True)
        self.size_spin.setValue(int(round(item.size)))
        self.size_spin.blockSignals(False)
        self._sync_size_slider(self.size_spin.value())

    def forget_item(self, item):
        if self.selected is item:
            self.selected = None

    def _sync_size_slider(self, value):
        """Le curseur couvre 6 à 80 pt (texte, croix) ou 20 à 400 pt (signature) ; la case reste exacte."""
        lo, hi = (20, 400) if self.mode == "sign" else (6, 80)
        self.size_slider.blockSignals(True)
        self.size_slider.setRange(lo, hi)
        self.size_slider.setValue(max(lo, min(hi, int(value))))
        self.size_slider.blockSignals(False)

    def _size_changed(self, value):
        if self.mode in self._mode_sizes:
            self._mode_sizes[self.mode] = value
        if self.mode == "text":
            self.update_cursor()
        if self.selected is not None:
            self.selected.set_size(float(value))

    def zoom_by(self, delta):
        """Zoom du formulaire par pas (raccourcis clavier)."""
        self.zoom.setValue(max(self.zoom.minimum(), min(self.zoom.maximum(), self.zoom.value() + delta)))

    def apply_zoom(self, value):
        self.zoom_label.setText(f"{int(value)} %")
        scale = BASE_SCALE * value / 100.0
        for page in self.pages:
            page.set_scale(scale)
        if getattr(self, "mode", "") == "text":
            self.update_cursor()

    @staticmethod
    def field_value(widget):
        if isinstance(widget, MarkButton):
            return widget.isChecked()
        if isinstance(widget, QPlainTextEdit):
            return widget.toPlainText().strip()
        if isinstance(widget, QComboBox):
            return widget.currentText().strip()
        return widget.text().strip()

    def style_field(self, field, widget, scale):
        highlight = self.highlight_box.isChecked() if hasattr(self, "highlight_box") else True
        bg = FIELD_BG if highlight else "transparent"
        border = FIELD_BORDER if highlight else "transparent"
        hover = FIELD_HOVER if highlight else "rgba(205, 220, 255, 90)"
        if field.get("required") and not self.field_value(widget):
            border = FIELD_REQUIRED                 # obligatoire et encore vide : bordure rouge, même sans surlignage
        px = max(6, int(E.auto_font_size(field) * scale))
        if isinstance(widget, MarkButton):
            widget.highlight = highlight
            widget.update()
            return
        font = QFont()
        font.setPixelSize(px)
        if field["kind"] == "text" and field.get("comb") and field.get("maxlen", 0) > 0 \
                and isinstance(widget, QLineEdit):
            cell = widget.width() / field["maxlen"]
            font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
            font.setPixelSize(max(6, min(px, int(cell / 0.66))))
            advance = QFontMetricsF(font).horizontalAdvance("M")
            margin = max(0.0, (cell - advance) / 2)
            # espacement exact = une case par lettre (sinon les lettres dérivent vers la gauche, jusqu'à
            # 6 pixels sur 11 cases) ; la marge droite négative empêche le texte de défiler
            font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, cell - advance)
            widget.setTextMargins(int(round(margin)), 0, -int(round(margin)) - 2, 0)
            widget.comb_cells = field["maxlen"] if isinstance(widget, SmartEdit) else 0
        elif isinstance(widget, QLineEdit):
            # alignement prévu par le PDF (montant à droite, code centré…) dès la saisie
            widget.setAlignment({1: Qt.AlignmentFlag.AlignHCenter, 2: Qt.AlignmentFlag.AlignRight}.get(
                field.get("align", 0), Qt.AlignmentFlag.AlignLeft) | Qt.AlignmentFlag.AlignVCenter)
            # texte trop long pour le champ : on réduit la police pour qu'il y tienne en entier
            avail = max(10, widget.width() - 4)
            while font.pixelSize() > 6 and QFontMetricsF(font).horizontalAdvance(widget.text()) > avail:
                font.setPixelSize(font.pixelSize() - 1)
        widget.setFont(font)
        epais = "1.5px" if border == FIELD_REQUIRED else "1px"
        widget.setStyleSheet(
            f"QLineEdit, QPlainTextEdit, QComboBox {{ background: {bg}; border: {epais} solid {border};"
            " padding: 0px; margin: 0px; color: #000000; }"
            f"QLineEdit:hover, QPlainTextEdit:hover, QComboBox:hover {{ background: {hover}; }}"
            f"QLineEdit:focus, QPlainTextEdit:focus, QComboBox:focus {{ background: {FIELD_FOCUS_BG};"
            f" border: 2px solid {FIELD_FOCUS}; }}")

    def restyle(self):
        for page in self.pages:
            for field, widget in page.fields:
                self.style_field(field, widget, page.scale)

    @property
    def person(self):
        return self.profiles["people"][self.profiles["current"]]

    def _fill_people(self):
        self.person_combo.blockSignals(True)
        self.person_combo.clear()
        self.person_combo.addItems([p["name"] for p in self.profiles["people"]])
        self.person_combo.setCurrentIndex(self.profiles["current"])
        self.person_combo.blockSignals(False)
        longest = max((self.person_combo.fontMetrics().horizontalAdvance(p["name"]) for p in self.profiles["people"]),
                      default=0)
        self.person_combo.setMinimumWidth(max(130, longest + 50))          # les prénoms ne sont plus coupés
        self.person_combo.view().setMinimumWidth(longest + 30)

    def _person_changed(self, index):
        if 0 <= index < len(self.profiles["people"]):
            self.profiles["current"] = index

    def add_insert_menu(self, menu, insert):
        """Ajoute « Insérer depuis le profil » (et la date du jour) à un menu contextuel."""
        def fill(sub, person):
            entries = E.person_entries(person)
            for label, value in entries:
                sub.addAction(f"{label} : {value}", lambda v=value: insert(v))
            if not entries:
                sub.addAction("(rien d'enregistré — « Profils… »)").setEnabled(False)
        if self.profiles_locked:
            menu.addAction("🔒 Déverrouiller les profils…", self._ensure_unlocked)
            menu.addAction("Insérer la date du jour", lambda: insert(datetime.date.today().strftime("%d/%m/%Y")))
            return
        fill(menu.addMenu(f"Insérer depuis le profil de {self.person['name']}"), self.person)
        others = [p for i, p in enumerate(self.profiles["people"]) if i != self.profiles["current"]]
        if others:
            more = menu.addMenu("Insérer depuis une autre personne")
            for person in others:
                fill(more.addMenu(person["name"]), person)
        menu.addAction("Insérer la date du jour", lambda: insert(datetime.date.today().strftime("%d/%m/%Y")))

    # ---- texte libre : choix dans le profil au clic ----
    def _page_words(self, index):
        """Mots imprimés de la page (x0, y0, x1, y1, mot), en points depuis le coin haut-gauche ;
        vide si on ne sait pas les lire (pas de PyMuPDF, page tournée)."""
        cache = self.__dict__.setdefault("_words_cache", {})
        if index not in cache:
            words = []
            if pymupdf is not None:
                try:
                    with pymupdf.open(self.pdf_path) as doc:
                        page = doc[index]
                        if not page.rotation:
                            words = [(w[0], w[1], w[2], w[3], w[4]) for w in page.get_text("words")]
                except Exception:
                    words = []
            cache[index] = words
        return cache[index]

    def label_near(self, index, x, y):
        """Mots imprimés qui décrivent l'endroit cliqué : sur la même ligne à gauche (« Nom : ____ »),
        sinon juste au-dessus (« Nom » écrit sous ou au-dessus de la case). Liste de mots, ou []."""
        words = self._page_words(index)
        left = sorted((w for w in words if abs((w[1] + w[3]) / 2 - y) < 7 and w[2] <= x + 6 and x - w[2] < 260),
                      key=lambda w: w[0])
        group = []
        for w in reversed(left):                  # on remonte depuis le clic tant que les mots se suivent
            if group and group[0][0] - w[2] > 14:
                break
            group.insert(0, w)
        if group:
            return [w[4] for w in group]
        above = sorted((w for w in words if y - 24 < (w[1] + w[3]) / 2 < y - 3 and w[0] - 6 <= x <= w[2] + 40),
                       key=lambda w: w[0])
        return [w[4] for w in above][-3:]

    def suggest_for(self, words):
        """Valeur du profil qui correspond au libellé, en partant du dernier mot (« NOM NAISSANCE PRÉNOM » →
        « PRÉNOM ») puis en en ajoutant (« Date de naissance »). Renvoie (libellé, valeur) ou None."""
        if not words or self.profiles_locked:
            return None
        for size in range(1, min(len(words), 6) + 1):          # d'abord le dernier mot seul, puis de plus en plus de mots
            label = " ".join(words[-size:]).strip(" :.*_-")
            if not label:
                continue
            value = E.guess_value(self.person, {"kind": "text", "key": "libre", "label": label})
            if value:
                return label, value
        return None

    def pick_from_profile(self, item, page_index, x, y, global_pos):
        """Après un clic en mode texte : menu des informations du profil, la plus probable en premier."""
        if not self.suggest_box.isChecked() or item.edit is None:
            return
        menu = QMenu(self)
        chosen = {}

        def take(value):
            chosen["v"] = value

        menu.addAction("✎ Écrire moi-même")          # en haut : le plus rapide quand le profil n'a pas l'info
        menu.addSeparator()

        if self.profiles_locked:
            menu.addAction("🔒 Déverrouiller les profils…", lambda: chosen.setdefault("unlock", True))
        else:
            suggestion = self.suggest_for(self.label_near(page_index, x, y))
            if suggestion:
                label, value = suggestion
                act = menu.addAction(f"★ {label} → {value}", lambda v=value: take(v))
                font = act.font()
                font.setBold(True)
                act.setFont(font)
                menu.setActiveAction(act)
                menu.addSeparator()
            entries = E.person_entries(self.person)
            for label, value in entries:
                menu.addAction(f"{label} : {value}", lambda v=value: take(v))
            if not entries:
                menu.addAction("(profil vide — « Profils… »)").setEnabled(False)
            others = [p for i, p in enumerate(self.profiles["people"]) if i != self.profiles["current"]]
            if others:
                more = menu.addMenu("Autre personne")
                for person in others:
                    sub = more.addMenu(person["name"])
                    for label, value in E.person_entries(person):
                        sub.addAction(f"{label} : {value}", lambda v=value: take(v))
        menu.addSeparator()
        menu.addAction("Date du jour", lambda: take(datetime.date.today().strftime("%d/%m/%Y")))
        menu.exec(global_pos)
        menu.deleteLater()
        if chosen.get("unlock") and self._ensure_unlocked():
            self.pick_from_profile(item, page_index, x, y, global_pos)
        elif "v" in chosen:
            item.edit.setText(chosen["v"])
        item.edit.setFocus()
        item.edit.setCursorPosition(len(item.edit.text()))

    def edit_profile(self):
        if not self._ensure_unlocked():
            return
        dlg = ProfilesDialog(self, self.profiles)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.profiles = E.load_profiles()
            self._fill_people()

    def _line_words(self, field, side):
        """Mots imprimés sur la même ligne que le champ, à gauche (« left ») ou à droite (« right »)."""
        rect = field.get("rect")
        if not rect:
            return []
        x0, y0, x1, y1 = rect
        cy = (y0 + y1) / 2
        words = self._page_words(field["page"] - 1)
        if side == "left":
            line = [w for w in words if abs((w[1] + w[3]) / 2 - cy) < 5 and w[2] <= x0 + 2]
            return sorted(line, key=lambda w: w[0])
        line = sorted((w for w in words if abs((w[1] + w[3]) / 2 - cy) < 5 and w[0] >= x1 - 2), key=lambda w: w[0])
        group = []
        for w in line:                        # on garde les mots qui se suivent (le libellé de la case)
            if group and w[0] - group[-1][2] > 10:
                break
            group.append(w)
        return group

    def _words_before(self, field):
        """Mots qui se suivent juste avant le champ, sur sa ligne (libellé écrit à gauche de la case)."""
        left = self._line_words(field, "left")
        group = []
        for w in reversed(left):
            if group and group[0][0] - w[2] > 10:
                break
            group.insert(0, w)
        return group

    def _born_here(self, field):
        """Vrai si le champ se trouve sur une ligne « Né(e) à … » (commune de naissance, pas d'adresse)."""
        if not re.search(r"commune|ville", E._plain(field.get("label") or field["key"])):
            return False
        return any(E._plain(w[4]) in ("ne", "nee", "naissance") for w in self._line_words(field, "left"))

    def _tick_physical_person(self):
        """Coche « Personne physique » quand le formulaire propose ce choix et que rien n'est coché."""
        ticked = 0
        for entries in self.by_key.values():
            if entries[0][0]["kind"] != "radio" or any(w.isChecked() for _f, w in entries):
                continue
            for field, widget in entries:
                after = E._plain("".join(w[4] for w in self._line_words(field, "right")))
                before = E._plain("".join(w[4] for w in self._words_before(field)))
                if after.startswith("personnephysique") or before.endswith("personnephysique"):
                    widget.setChecked(True)
                    ticked += 1
                    break
        return ticked

    def prefill(self):
        """Remplit les champs de texte VIDES que le profil permet de deviner."""
        if not self._ensure_unlocked():
            return
        filled = 0
        for field_widgets in self.by_key.values():
            field, widget = field_widgets[0]
            if field["kind"] != "text" or field["readonly"] or isinstance(widget, QPlainTextEdit):
                continue
            if widget.text().strip():
                continue
            value = E.guess_value(self.person, field)
            if value and self._born_here(field) and value == self.person["data"].get("ville"):
                value = self.person["data"].get("lieu_naissance", "")     # « Né(e) à … Commune » : lieu de naissance
            if not value or (field.get("maxlen") and len(value) > field["maxlen"]):
                continue
            widget.setText(value)
            filled += 1
        filled += self._tick_physical_person()
        QMessageBox.information(
            self, "Préremplir",
            f"{filled} champ(s) rempli(s) d'après le profil de {self.person['name']}.\n"
            "Vérifiez-les : seuls les champs vides, dont le sens est clair, sont remplis."
            if filled else "Aucun champ à préremplir : ils sont déjà remplis, ou le profil ne dit rien "
                           "sur ce qu'ils demandent (« Profils… » pour le compléter).")

    # ---- signature ----
    def refresh_signatures(self, select=None):
        names = self.signatures["list"]()
        self.sig_combo.clear()
        self.sig_combo.addItems(names)
        if select in names:
            self.sig_combo.setCurrentText(select)

    def current_signature_path(self):
        name = self.sig_combo.currentText() if self.signatures else ""
        return self.signatures["path"](name) if name else ""

    def choose_signature(self):
        """Fenêtre de gestion des signatures (dessiner, importer, renommer, supprimer)."""
        if not self.signatures:
            return
        dlg = self.signatures["dialog"](self, self.sig_combo.currentText() or None)
        dlg.exec()
        self.refresh_signatures(dlg.selected)

    # ---- annuler / rétablir ----
    def _state(self):
        values, items = self.collect()
        items = [it for it in items if not (it["kind"] == "text" and not it["text"].strip())]
        return {"values": values, "items": items}

    def changed(self, *_):
        """Quelque chose a changé : on note l'état dans l'historique (après une courte pause,
        pour qu'une phrase tapée ne fasse qu'une seule étape)."""
        if not self._restoring and hasattr(self, "_timer"):
            self._timer.start()
            self._refresh_undo_buttons()

    def _commit(self):
        if self._restoring:
            return
        state = self._state()
        if self.hist_pos >= 0 and self.history[self.hist_pos] == state:
            self._refresh_undo_buttons()
            return
        del self.history[self.hist_pos + 1:]
        self.history.append(state)
        del self.history[:-100]
        self.hist_pos = len(self.history) - 1
        self._refresh_undo_buttons()

    def _refresh_undo_buttons(self):
        pending = hasattr(self, "_timer") and self._timer.isActive()
        self.btn_undo.setEnabled(self.hist_pos > 0 or (pending and self.hist_pos >= 0))
        self.btn_redo.setEnabled(self.hist_pos < len(self.history) - 1 and not pending)

    def has_changes(self):
        if hasattr(self, "_timer") and self._timer.isActive():
            self._timer.stop()
            self._commit()
        return self._state() != self._saved_state

    def undo(self):
        if self._timer.isActive():
            self._timer.stop()
            self._commit()
        if self.hist_pos > 0:
            self.hist_pos -= 1
            self._restore(self.history[self.hist_pos])

    def redo(self):
        if self._timer.isActive():
            self._timer.stop()
            self._commit()
        if self.hist_pos < len(self.history) - 1:
            self.hist_pos += 1
            self._restore(self.history[self.hist_pos])

    def _restore(self, state):
        self._restoring = True
        try:
            for key, entries in self.by_key.items():
                value = state["values"].get(key)
                for field, widget in entries:
                    widget.blockSignals(True)
                    kind = field["kind"]
                    if kind == "text":
                        (widget.setPlainText if isinstance(widget, QPlainTextEdit) else widget.setText)(value or "")
                    elif kind == "check":
                        widget.setChecked(bool(value))
                    elif kind == "radio":
                        widget.setChecked(bool(value) and value == field["on"])
                    else:
                        widget.setCurrentText(value or "")
                    widget.blockSignals(False)
                    widget.update()
            for page in self.pages:
                for item in list(page.items):
                    item.setParent(None)
                    item.deleteLater()
                page.items.clear()
            self.selected = None
            for d in state["items"]:
                view = self.pages[d["page"] - 1]
                view.items.append(FreeItem(view, d["kind"], d["x"], d["y"], d["size"], d.get("text", ""),
                                           d.get("path", "")))
        finally:
            self._restoring = False
        self._afficher_pages()
        self._refresh_undo_buttons()

    # ---- fermeture ----
    def _ask_close(self):
        """« save », « close » ou « stay »."""
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle("Fermer le formulaire ?")
        box.setText("Le formulaire rempli n'a pas été enregistré : ce que vous avez saisi sera perdu.")
        save = box.addButton("Enregistrer sous…", QMessageBox.ButtonRole.AcceptRole)
        grid = box.addButton("Mettre dans la grille", QMessageBox.ButtonRole.AcceptRole)
        close = box.addButton("Fermer sans enregistrer", QMessageBox.ButtonRole.DestructiveRole)
        stay = box.addButton("Continuer", QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(stay)
        box.setEscapeButton(stay)
        box.exec()
        return {save: "save", grid: "grid", close: "close"}.get(box.clickedButton(), "stay")

    def reject(self):
        """Annuler, Échap, croix ou fermeture depuis la barre des tâches : propose d'enregistrer
        quand il y a du travail non enregistré."""
        if not self._force_close and self.has_changes():
            choice = self._ask_close()
            if choice == "stay":
                return
            if choice in ("save", "grid"):
                (self.save if choice == "save" else self.to_grid)()
                return
        super().reject()

    def close_for_main(self):
        """Appelé quand la fenêtre principale doit se fermer : True si ce formulaire est fermé."""
        self.reject()
        return not self.isVisible()

    # ---- valeurs et enregistrement ----
    def collect(self):
        """(valeurs des champs, éléments libres) tels que les attend E.fill()."""
        values = {}
        for key, entries in self.by_key.items():
            field = entries[0][0]
            kind = field["kind"]
            if kind == "text":
                widget = entries[0][1]
                values[key] = widget.toPlainText() if isinstance(widget, QPlainTextEdit) else widget.text()
            elif kind == "check":
                values[key] = any(w.isChecked() for _f, w in entries)
            elif kind == "radio":
                values[key] = next((f["on"] for f, w in entries if w.isChecked()), "")
            else:
                values[key] = entries[0][1].currentText()
        items = []
        for page in self.pages:
            for item in page.items:
                items.append({"page": page.index + 1, "kind": item.kind, "x": item.x, "y": item.y,
                              "size": item.size, "text": item.text(), "path": item.image_path})
        return values, items

    def _pages_remplies(self, values, items):
        """Numéros (à partir de 1) des pages dont un champ a changé ou qui ont reçu un élément."""
        avant = self.history[0]["values"]
        changes = {key for key, value in values.items() if value != avant.get(key)}
        pages = {f["page"] for key in changes for f, _w in self.by_key[key]}
        return pages | {it["page"] for it in items if it["kind"] != "text" or it["text"].strip()}

    def _pages_du_formulaire(self):
        """Pages à garder si « Seulement les pages du formulaire » est coché ; ensemble vide : le document entier."""
        if self.only_box.isHidden() or not self.only_box.isChecked():
            return set()
        return {f["page"] for f in self.info["fields"]} | self._pages_remplies(*self.collect())

    def _afficher_pages(self):
        """Montre à l'écran les pages qui seront enregistrées : celles du formulaire, ou le document entier."""
        seulement = self._pages_du_formulaire()
        for n, page in enumerate(self.pages, start=1):
            page.setVisible(not seulement or n in seulement)

    def _remplir(self, path, seulement=()):
        """Écrit le document rempli dans path (seulement : numéros des pages à garder, toutes si vide). Faux, avec un message, si
        c'est impossible."""
        values, items = self.collect()
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        tmp_out = path + ".tmp-formulaire.pdf"
        try:
            E.fill(self.pdf_path, tmp_out, values, items, self.work_dir, self.keep_box.isChecked())
            if seulement:                 # depuis un document vide : ni signets ni restes des autres pages dans le fichier
                extrait = path + ".tmp-pages.pdf"
                res = run_qpdf(["--empty", "--pages", tmp_out, ",".join(str(p) for p in sorted(seulement)), "--", extrait])
                if res.returncode not in (0, 3) or not os.path.isfile(extrait):
                    raise RuntimeError(res.stderr.strip()[-200:])
                os.replace(extrait, tmp_out)
            os.replace(tmp_out, path)
        except (RuntimeError, OSError) as exc:
            QApplication.restoreOverrideCursor()
            for reste in (tmp_out, path + ".tmp-pages.pdf"):
                try:
                    os.remove(reste)
                except OSError:
                    pass
            QMessageBox.warning(self, "Formulaire", f"Impossible d'enregistrer : {exc}")
            return False
        QApplication.restoreOverrideCursor()
        return True

    def to_grid(self):
        """Bouton « Mettre dans la grille »."""
        path = os.path.join(self.work_dir, f"formulaire-rempli-{time.time_ns()}.pdf")
        if self._remplir(path):
            self.grid_path = path
            self.filled_pages = self._pages_remplies(*self.collect())
            self.form_pages = self._pages_du_formulaire()
            self._force_close = True
            self.accept()

    def save(self):
        """Bouton « Enregistrer sous… »."""
        base = os.path.splitext(os.path.basename(self.origin_path))[0]
        folder = os.path.dirname(self.origin_path) or os.path.expanduser("~")
        path, _ = QFileDialog.getSaveFileName(self, "Enregistrer le formulaire rempli",
                                              os.path.join(folder, base + "-rempli.pdf"), "PDF (*.pdf)")
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        ecrase = os.path.abspath(path) == os.path.abspath(self.origin_path)
        if ecrase:
            answer = QMessageBox.question(
                self, "Écraser le fichier d'origine ?",
                "Le formulaire rempli va REMPLACER le fichier d'origine.\nContinuer ?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
            if answer != QMessageBox.StandardButton.Yes:
                return
        if not self._remplir(path, set() if ecrase else self._pages_du_formulaire()):       # jamais de page retirée au fichier d'origine
            return
        self.saved_path = path
        self._force_close = True
        self.accept()
