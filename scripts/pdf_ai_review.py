#!/usr/bin/env python3
"""Fenêtres de l'assistant IA de l'éditeur PDF : relecture de l'OCR (vue scindée) et traduction.

 - ReviewDialog    : à gauche le texte brut de l'OCR, à droite le texte corrigé par l'IA ; chaque changement est
                     coloré, se garde / se reprend / se modifie à la main par clic droit, avec le scan sous les yeux.
 - TranslateDialog : texte d'origine à gauche, traduction à droite, choix de la langue, enregistrement en
                     ODT, PDF ou texte.
 - save_text_as    : enregistre un texte en .txt, .odt ou .pdf (LibreOffice pour les deux derniers).
Le module ne touche jamais au PDF d'origine ; la logique de l'IA est dans pdf_ai.py.
"""
import bisect
import datetime
import html as _html
import os
import shutil
import subprocess
import tempfile

from PyQt6.QtCore import Qt, QRectF
from PyQt6.QtGui import (QColor, QFont, QGuiApplication, QPageSize, QPainter, QPen, QPixmap, QTextCharFormat,
                         QTextCursor, QTextDocument, QTextFormat)
from PyQt6.QtPrintSupport import QPrinter
from PyQt6.QtWidgets import (
    QApplication, QComboBox, QDialog, QFileDialog, QHBoxLayout, QInputDialog, QLineEdit, QLabel, QMenu,
    QMessageBox, QPlainTextEdit, QProgressBar, QPushButton, QScrollArea, QSplitter, QTextBrowser, QTextEdit,
    QVBoxLayout, QWidget
)

import pdf_ai
from pdf_ai import tr as _T

SEG_PROP = int(QTextFormat.Property.UserProperty) + 1

# Couleurs (translucides : lisibles en thème clair comme sombre)
C_RED = QColor(220, 60, 60, 95)        # passage d'origine que l'IA propose de changer
C_GREEN = QColor(46, 160, 67, 100)     # proposition de l'IA acceptée
C_ORANGE = QColor(240, 150, 20, 130)   # nombre / date / montant : à vérifier
C_GREY = QColor(128, 128, 128, 90)     # proposition refusée : l'original est gardé
C_BLUE = QColor(50, 120, 230, 100)     # modifié à la main


def _fmt(bg=None, bold=False, strike=False):
    f = QTextCharFormat()
    if bg is not None:
        f.setBackground(bg)
    if bold:
        f.setFontWeight(QFont.Weight.Bold)
    if strike:
        f.setFontStrikeOut(True)
    return f


def _legend():
    box = QLabel(
        '<span style="background:rgba(220,60,60,0.38)">&nbsp;rouge&nbsp;</span> texte d\'origine changé &nbsp; '
        '<span style="background:rgba(46,160,67,0.4)">&nbsp;vert&nbsp;</span> proposition acceptée &nbsp; '
        '<span style="background:rgba(240,150,20,0.5)">&nbsp;orange&nbsp;</span> chiffre à vérifier (gardé tel quel '
        'tant que vous ne l\'acceptes pas) &nbsp; '
        '<span style="background:rgba(128,128,128,0.35)">&nbsp;gris&nbsp;</span> proposition refusée &nbsp; '
        '<span style="background:rgba(50,120,230,0.4)">&nbsp;bleu&nbsp;</span> modifié à la main')
    box.setWordWrap(True)
    box.setObjectName("subheader")
    return box


def save_text_as(parent, text, base_name, folder, run=None):
    """Demande où enregistrer `text` (ODT, PDF ou texte) et l'écrit. `run(func, *args)` exécute une tâche
    longue sans figer la fenêtre (bg_call de l'éditeur). Renvoie le chemin écrit ou None."""
    run = run or (lambda f, *a: f(*a))
    start = os.path.join(folder or os.path.expanduser("~"), base_name)
    path, flt = QFileDialog.getSaveFileName(
        parent, "Enregistrer", start + ".odt",
        "Document LibreOffice (*.odt);;PDF (*.pdf);;Texte (*.txt)")
    if not path:
        return None
    ext = os.path.splitext(path)[1].lower()
    if ext not in (".odt", ".pdf", ".txt"):
        ext = {"Document LibreOffice (*.odt)": ".odt", "PDF (*.pdf)": ".pdf"}.get(flt, ".txt")
        path += ext
    if ext == ".txt":
        try:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
        except OSError as e:
            QMessageBox.warning(parent, "Enregistrer", f"Impossible d'écrire le fichier :\n{e}")
            return None
        return path
    import office as _office
    if not _office.libreoffice_present():
        QMessageBox.warning(parent, "Enregistrer",
                            "LibreOffice n'est pas installé : il faut lui pour créer un ODT ou un PDF.\n"
                            "Enregistrez en texte (.txt) à la place.")
        return None
    tmp = tempfile.mkdtemp(prefix="dolphin-txt-")
    try:
        src = os.path.join(tmp, "texte.txt")
        with open(src, "w", encoding="utf-8") as fh:
            fh.write(text)
        profile = "file://" + os.path.join(tmp, "profile")
        target = ext[1:]
        run(subprocess.run, _office.commande_libreoffice([f"-env:UserInstallation={profile}", "--headless", "--convert-to",
                                                          target, "--outdir", tmp, src]), capture_output=True, timeout=300)
        out = os.path.join(tmp, "texte." + target)
        if not os.path.isfile(out):
            QMessageBox.warning(parent, "Enregistrer", "LibreOffice n'a pas pu créer le fichier.")
            return None
        shutil.move(out, path)
        return path
    except (OSError, subprocess.SubprocessError) as e:
        QMessageBox.warning(parent, "Enregistrer", f"Impossible de créer le fichier :\n{e}")
        return None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


class ReviewDialog(QDialog):
    """Relecture de l'OCR : vue scindée, texte brut à gauche, texte corrigé à droite.
    pages = [{"label", "text", "corrections", "words", "pos", "image"}] (image : QImage de la page)."""

    def __init__(self, parent, pages, single=True):
        super().__init__(parent)
        # Réduire / agrandir aussi hors de KDE (Cinnamon, GNOME… n'ajoutent ces boutons qu'aux fenêtres qui les demandent)
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowMinMaxButtonsHint)
        self.setWindowTitle("Relecture de l'OCR par l'IA")
        self.setMinimumSize(1000, 640)
        self.pages = pages
        self.segs = []                 # {"kind": text|header|change, "orig", "new", "state", "check", "page", "start", "end"}
        self._build_segments(single)
        self.changes = [i for i, s in enumerate(self.segs) if s["kind"] == "change"]
        self.cur = 0
        self._ranges = {"L": ([], []), "R": ([], [])}      # (débuts, [(fin, index)])
        root = QVBoxLayout(self)
        top = QHBoxLayout()
        self.counter = QLabel("")
        f = self.counter.font()
        f.setBold(True)
        self.counter.setFont(f)
        self.btn_prev = QPushButton("◀ Précédente")
        self.btn_next = QPushButton("Suivante ▶")
        self.btn_prev.clicked.connect(lambda: self.go(-1))
        self.btn_next.clicked.connect(lambda: self.go(1))
        self.btn_scan = QPushButton("Voir le scan ▸")
        self.btn_scan.setCheckable(True)
        self.btn_scan.toggled.connect(self._toggle_scan)
        top.addWidget(self.btn_prev)
        top.addWidget(self.btn_next)
        top.addWidget(self.counter, 1)
        top.addWidget(self.btn_scan)
        root.addLayout(top)
        root.addWidget(_legend())

        mid = QHBoxLayout()
        left, right = QVBoxLayout(), QVBoxLayout()
        left.addWidget(QLabel("<b>Texte lu par l'OCR</b> (brut)"))
        right.addWidget(QLabel("<b>Texte corrigé par l'IA</b> (clic droit sur un passage coloré pour le changer)"))
        self.edL, self.edR = QTextEdit(), QTextEdit()
        for ed in (self.edL, self.edR):
            ed.setReadOnly(True)
            ed.setAcceptRichText(False)
        self.edR.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.edR.customContextMenuRequested.connect(self._menu_right)
        self.edL.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.edL.customContextMenuRequested.connect(self._menu_left)
        left.addWidget(self.edL)
        right.addWidget(self.edR)
        mid.addLayout(left, 1)
        mid.addLayout(right, 1)
        # volet du scan, replié au départ
        self.scan_box = QScrollArea()
        self.scan_box.setWidgetResizable(True)
        self.scan_label = QLabel("Choisissez une correction pour voir le scan à cet endroit.")
        self.scan_label.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        self.scan_label.setWordWrap(True)
        self.scan_box.setWidget(self.scan_label)
        self.scan_box.setMinimumWidth(380)
        self.scan_box.hide()
        mid.addWidget(self.scan_box, 1)
        root.addLayout(mid, 1)
        # défilement synchronisé des deux textes
        self.edL.verticalScrollBar().valueChanged.connect(lambda v: self._sync(self.edL, self.edR))
        self.edR.verticalScrollBar().valueChanged.connect(lambda v: self._sync(self.edR, self.edL))
        self._syncing = False

        self.detail = QLabel("")
        self.detail.setWordWrap(True)
        root.addWidget(self.detail)
        row = QHBoxLayout()
        self.btn_all = QPushButton("Tout accepter")
        self.btn_all.setToolTip("Accepte toutes les propositions de l'IA, y compris celles qui touchent un chiffre.")
        self.btn_all.clicked.connect(self.accept_all)
        self.btn_copy = QPushButton("Copier le texte")
        self.btn_copy.clicked.connect(self._copy)
        cancel = QPushButton("Annuler")
        cancel.clicked.connect(self.reject)
        self.ok = QPushButton("Valider et enregistrer…")
        self.ok.setObjectName("primary")
        self.ok.setDefault(True)
        self.ok.clicked.connect(self.accept)
        row.addWidget(self.btn_all)
        row.addWidget(self.btn_copy)
        row.addStretch()
        row.addWidget(cancel)
        row.addWidget(self.ok)
        root.addLayout(row)
        self.btn_prev.setEnabled(bool(self.changes))
        self.btn_next.setEnabled(bool(self.changes))
        self.btn_all.setEnabled(bool(self.changes))
        self.render()
        if self.changes:
            self.select(0)
        self.resize(1100, 700)

    # ---- données
    def _build_segments(self, single):
        for pi, pg in enumerate(self.pages):
            if not single:
                self.segs.append({"kind": "header", "orig": ("\n\n" if pi else "") + f"──── {pg['label']} ────\n"})
            text, pos = pg["text"], 0
            for c in pg["corrections"]:
                if c["start"] > pos:
                    self.segs.append({"kind": "text", "orig": text[pos:c["start"]]})
                self.segs.append({"kind": "change", "orig": c["orig"], "new": c["new"], "check": c["check"],
                                  "state": "orig" if c["check"] else "ai", "page": pi,
                                  "start": c["start"], "end": c["end"], "hand": ""})
                pos = c["end"]
            if pos < len(text):
                self.segs.append({"kind": "text", "orig": text[pos:]})

    def result_text(self, with_headers=False):
        parts = []
        for s in self.segs:
            if s["kind"] == "header":
                parts.append(s["orig"] if with_headers else ("\n\n" if s["orig"].startswith("\n") else ""))
            elif s["kind"] == "text":
                parts.append(s["orig"])
            else:
                parts.append({"ai": s["new"], "orig": s["orig"], "hand": s["hand"]}[s["state"]])
        return "".join(parts)

    def stats(self):
        n = len(self.changes)
        acc = sum(1 for i in self.changes if self.segs[i]["state"] in ("ai", "hand"))
        return n, acc

    # ---- affichage
    def _seg_text_fmt(self, s, side):
        k = s["kind"]
        if k == "header":
            return s["orig"], _fmt(bold=True)
        if k == "text":
            return s["orig"], _fmt()
        if side == "L":
            return s["orig"], _fmt(C_ORANGE if s["check"] else C_RED)
        st = s["state"]
        if st == "ai":
            return s["new"], _fmt(C_GREEN)
        if st == "hand":
            return s["hand"], _fmt(C_BLUE)
        return s["orig"], _fmt(C_ORANGE if s["check"] else C_GREY)

    def render(self):
        for side, ed in (("L", self.edL), ("R", self.edR)):
            sv = ed.verticalScrollBar().value()
            self._syncing = True
            ed.clear()
            cur = QTextCursor(ed.document())
            starts, ends = [], []
            at = 0
            for i, s in enumerate(self.segs):
                txt, fmt = self._seg_text_fmt(s, side)
                fmt = QTextCharFormat(fmt)
                if s["kind"] == "change":
                    fmt.setProperty(SEG_PROP, i)
                cur.insertText(txt, fmt)
                starts.append(at)
                at += len(txt)
                ends.append((at, i))
            self._ranges[side] = (starts, ends)
            ed.verticalScrollBar().setValue(sv)
            self._syncing = False
        self._update_status()
        self._mark_current()

    def _seg_at(self, side, pos):
        starts, ends = self._ranges[side]
        j = bisect.bisect_right(starts, pos) - 1
        if j < 0:
            return None
        end, i = ends[j]
        return i if (pos < end or pos == starts[j]) and self.segs[i]["kind"] == "change" else None

    def _update_status(self):
        n, acc = self.stats()
        if not n:
            self.counter.setText("Aucune correction proposée : le texte lu par l'OCR paraît bon.")
            self.detail.setText("")
            return
        pending = sum(1 for i in self.changes if self.segs[i]["check"] and self.segs[i]["state"] == "orig")
        self.counter.setText(_T("Correction %d sur %d") % (self.cur + 1, n) + "   ·   " + _T("%d acceptée(s)") % acc
                             + ("   ·   " + _T("%d chiffre(s) à vérifier") % pending if pending else ""))
        s = self.segs[self.changes[self.cur]]
        etat = {"ai": _T("proposition de l'IA acceptée"), "orig": _T("original gardé") + (" " + _T(
                "(chiffre à vérifier : accepte-le vous-même par clic droit)") if s["check"] else ""),
                "hand": _T("modifié à la main")}[s["state"]]
        self.detail.setText(f"<b>{_T('Original :')}</b> « {s['orig']} »  →  <b>{_T('Proposition :')}</b> « {s['new']} »"
                            + (f"  →  <b>{_T('À la main :')}</b> « {s['hand']} »" if s["state"] == "hand" else "")
                            + f"   —   {etat}")

    def _mark_current(self):
        if not self.changes:
            return
        i = self.changes[self.cur]
        for side, ed in (("L", self.edL), ("R", self.edR)):
            starts, ends = self._ranges[side]
            a, b = starts[i], ends[i][0]
            cur = QTextCursor(ed.document())
            cur.setPosition(a)
            cur.setPosition(b, QTextCursor.MoveMode.KeepAnchor)
            sel = QTextEdit.ExtraSelection()
            sel.cursor = cur
            sel.format.setFontUnderline(True)
            sel.format.setUnderlineColor(QColor(30, 100, 220))
            sel.format.setUnderlineStyle(QTextCharFormat.UnderlineStyle.WaveUnderline)
            ed.setExtraSelections([sel])

    def select(self, k):
        self.cur = max(0, min(len(self.changes) - 1, k))
        self._update_status()
        self._mark_current()
        i = self.changes[self.cur]
        for side, ed in (("L", self.edL), ("R", self.edR)):
            starts, _e = self._ranges[side]
            cur = QTextCursor(ed.document())
            cur.setPosition(starts[i])
            self._syncing = True
            ed.setTextCursor(cur)
            ed.ensureCursorVisible()
            self._syncing = False
        if self.btn_scan.isChecked():
            self.show_scan(i)

    def go(self, d):
        if self.changes:
            self.select((self.cur + d) % len(self.changes))

    def _sync(self, src, dst):
        if self._syncing:
            return
        a, b = src.verticalScrollBar(), dst.verticalScrollBar()
        if a.maximum() > 0:
            self._syncing = True
            b.setValue(round(a.value() * b.maximum() / a.maximum()))
            self._syncing = False

    # ---- actions
    def set_state(self, i, state, hand=None):
        s = self.segs[i]
        s["state"] = state
        if hand is not None:
            s["hand"] = hand
        self.render()

    def accept_all(self):
        for i in self.changes:
            if self.segs[i]["state"] == "orig":
                self.segs[i]["state"] = "ai"
        self.render()

    def _copy(self):
        QGuiApplication.clipboard().setText(self.result_text())

    def _menu(self, side, pt, ed):
        cur = ed.cursorForPosition(pt)
        i = self._seg_at(side, cur.position())
        if i is None:
            return
        self.cur = self.changes.index(i)
        self._update_status()
        self._mark_current()
        s = self.segs[i]
        m = QMenu(self)
        a_orig = m.addAction("Garder l'original")
        a_ai = m.addAction("Reprendre la proposition de l'IA")
        a_hand = m.addAction("Modifier à la main…")
        m.addSeparator()
        a_scan = m.addAction("Voir le scan à cet endroit")
        a_orig.setEnabled(s["state"] != "orig")
        a_ai.setEnabled(s["state"] != "ai")
        act = m.exec(ed.viewport().mapToGlobal(pt))
        if act is a_orig:
            self.set_state(i, "orig")
        elif act is a_ai:
            self.set_state(i, "ai")
        elif act is a_hand:
            base = {"ai": s["new"], "orig": s["orig"], "hand": s["hand"]}[s["state"]]
            txt, ok = QInputDialog.getText(self, "Modifier à la main",
                                           f"Texte lu par l'OCR : « {s['orig']} »\nProposition de l'IA : « {s['new']} »\n\n"
                                           "Votre texte pour ce passage :", text=base)
            if ok:
                self.set_state(i, "hand", txt)
        elif act is a_scan:
            self.btn_scan.setChecked(True)
            self.show_scan(i)

    def _menu_right(self, pt):
        self._menu("R", pt, self.edR)

    def _menu_left(self, pt):
        self._menu("L", pt, self.edL)

    # ---- scan
    def _toggle_scan(self, on):
        self.scan_box.setVisible(on)
        self.btn_scan.setText("Masquer le scan ◂" if on else "Voir le scan ▸")
        if on and self.changes:
            self.show_scan(self.changes[self.cur])

    def show_scan(self, i):
        s = self.segs[i]
        pg = self.pages[s["page"]]
        img = pg.get("image")
        if img is None or img.isNull() or not pg.get("words"):
            self.scan_label.setText("Pas d'image disponible pour cette page.")
            return
        boxes = pdf_ai.spans_to_boxes(pg["words"], pg["pos"], s["start"], s["end"])
        if not boxes:
            self.scan_label.setText("Position introuvable sur le scan.")
            return
        y0 = min(b[1] for b in boxes)
        y1 = max(b[1] + b[3] for b in boxes)
        h = max(b[3] for b in boxes)
        band = QRectF(0, max(0, y0 - 2.5 * h), img.width(), min(img.height(), y1 + 2.5 * h) - max(0, y0 - 2.5 * h))
        pm = QPixmap.fromImage(img.copy(band.toRect()))
        p = QPainter(pm)
        p.setPen(QPen(QColor(220, 30, 30), max(2, int(h / 10))))
        for bx, by, bw, bh in boxes:
            p.drawRect(QRectF(bx - band.x(), by - band.y(), bw, bh))
        p.end()
        w = max(300, self.scan_box.width() - 34)
        self.scan_label.setPixmap(pm.scaledToWidth(w, Qt.TransformationMode.SmoothTransformation))


class TranslateDialog(QDialog):
    """Traduction : texte d'origine à gauche, traduction à droite (modifiable), langue au choix."""

    def __init__(self, parent, paragraphs, source, client, runner, default_target, base_name, folder):
        super().__init__(parent)
        # Réduire / agrandir aussi hors de KDE (Cinnamon, GNOME… n'ajoutent ces boutons qu'aux fenêtres qui les demandent)
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowMinMaxButtonsHint)
        self.setWindowTitle("Traduction par l'IA")
        self.setMinimumSize(1000, 620)
        self.paragraphs = paragraphs
        self.source = source                       # (code, nom) ou ("", "")
        self.client, self.run = client, runner
        self.base_name, self.folder = base_name, folder
        self.result = [""] * len(paragraphs)
        self.para_faits = [False] * len(paragraphs)
        self._stop = False
        self._busy = False
        root = QVBoxLayout(self)
        top = QHBoxLayout()
        src_txt = (_T("Langue du document : <b>%s</b> (reconnue par l'IA)") % _T(source[1]) if source[0]
                   else _T("Langue du document : non reconnue"))
        top.addWidget(QLabel(src_txt))
        top.addStretch()
        top.addWidget(QLabel("Traduire vers :"))
        self.combo = QComboBox()
        for code, name in pdf_ai.LANGUAGES:
            if code != source[0]:
                self.combo.addItem(name, code)
        i = self.combo.findData(default_target)
        self.combo.setCurrentIndex(max(0, i))
        top.addWidget(self.combo)
        top.addWidget(QLabel("Qualité :"))
        self.combo_q = QComboBox()
        self.combo_q.addItem("Rapide", False)
        self.combo_q.addItem("Soignée (plus lente)", True)
        self.combo_q.setToolTip(
            "Rapide : quelques secondes par page ; une traduction qui paraît ratée est refaite automatiquement en mode soigné.\n"
            "Soignée : l'IA réfléchit plus longtemps avant de répondre, un peu plus naturelle, mais bien plus lente "
            "(compte une vingtaine de secondes par lot de texte).")
        top.addWidget(self.combo_q)
        self.btn_go = QPushButton("Traduire")
        self.btn_go.setObjectName("primary")
        self.btn_go.clicked.connect(self.start)
        top.addWidget(self.btn_go)
        root.addLayout(top)
        self.bar = QProgressBar()
        self.bar.setRange(0, max(1, len(paragraphs)))
        self.bar.setTextVisible(False)
        self.bar.setMaximumHeight(10)
        root.addWidget(self.bar)
        self.status = QLabel("Choisissez la langue puis cliquez sur « Traduire ». Le texte d'origine n'est jamais modifié.")
        self.status.setObjectName("subheader")
        self.status.setWordWrap(True)
        root.addWidget(self.status)
        mid = QHBoxLayout()
        l, r = QVBoxLayout(), QVBoxLayout()
        l.addWidget(QLabel("<b>Texte d'origine</b>"))
        r.addWidget(QLabel("<b>Traduction</b> (vous pouvez la corriger à la main)"))
        self.edL, self.edR = QPlainTextEdit(), QPlainTextEdit()
        self.edL.setReadOnly(True)
        self.edL.setPlainText("\n\n".join(paragraphs))
        l.addWidget(self.edL)
        r.addWidget(self.edR)
        mid.addLayout(l, 1)
        mid.addLayout(r, 1)
        root.addLayout(mid, 1)
        self.edL.verticalScrollBar().valueChanged.connect(lambda v: self._sync(self.edL, self.edR))
        self.edR.verticalScrollBar().valueChanged.connect(lambda v: self._sync(self.edR, self.edL))
        self._syncing = False
        row = QHBoxLayout()
        self.btn_save = QPushButton("Enregistrer…")
        self.btn_save.setToolTip("Enregistre la traduction en document LibreOffice (ODT), en PDF ou en texte. "
                                 "Le PDF d'origine n'est pas touché.")
        self.btn_save.clicked.connect(self.save)
        self.btn_copy = QPushButton("Copier la traduction")
        self.btn_copy.clicked.connect(lambda: QGuiApplication.clipboard().setText(self.edR.toPlainText()))
        self.btn_close = QPushButton("Fermer")
        self.btn_close.clicked.connect(self.reject)
        row.addWidget(self.btn_save)
        row.addWidget(self.btn_copy)
        row.addStretch()
        row.addWidget(self.btn_close)
        root.addLayout(row)
        self.btn_save.setEnabled(False)
        self.btn_copy.setEnabled(False)
        self.resize(1100, 680)

    def _sync(self, src, dst):
        if self._syncing:
            return
        a, b = src.verticalScrollBar(), dst.verticalScrollBar()
        if a.maximum() > 0:
            self._syncing = True
            b.setValue(round(a.value() * b.maximum() / a.maximum()))
            self._syncing = False

    def _show_result(self):
        self.edR.setPlainText("\n\n".join(t if d else "…" for t, d in zip(self.result, self.para_faits, strict=False)))

    def start(self):
        if self._busy:
            self._stop = True                       # le bouton sert aussi à arrêter
            self.status.setText("Arrêt en cours, à la fin du paragraphe lancé...")
            return
        self._busy, self._stop = True, False
        self.btn_go.setText("Arrêter")
        self.combo.setEnabled(False)
        self.combo_q.setEnabled(False)
        careful = bool(self.combo_q.currentData())
        self.client.skipped = 0
        self.result = [""] * len(self.paragraphs)
        self.para_faits = [False] * len(self.paragraphs)
        target = self.combo.currentText()
        chunks = pdf_ai.translation_chunks(self.paragraphs)
        err = None
        try:
            for n, idxs in enumerate(chunks):
                if self._stop:
                    break
                first = " " + _T("Au premier passage, l'IA charge son modèle en mémoire : quelques secondes de plus.") if n == 0 else ""
                self.status.setText(_T("Traduction vers : %s — lot %d sur %d.") % (_T(target), n + 1, len(chunks)) + first)
                try:
                    out = self.run(pdf_ai.ai_translate_chunk, [self.paragraphs[i] for i in idxs], self.client,
                                   target, self.source[1], careful=careful)
                except pdf_ai.OllamaError as e:
                    err = str(e)
                    break
                for i, t in zip(idxs, out, strict=False):
                    self.result[i], self.para_faits[i] = t, True
                self.bar.setValue(sum(self.para_faits))
                self._show_result()
                QApplication.processEvents()
        finally:
            self._busy = False
            self.btn_go.setText("Traduire")
            self.combo.setEnabled(True)
            self.combo_q.setEnabled(True)
        ok = sum(self.para_faits)
        if err:
            self.status.setText(f"La traduction s'est arrêtée : {err} ({ok} paragraphe(s) sur "
                                f"{len(self.paragraphs)} traduits).")
        elif self._stop:
            self.status.setText(f"Arrêtée : {ok} paragraphe(s) sur {len(self.paragraphs)} traduits.")
        else:
            skipped = getattr(self.client, "skipped", 0)
            note = (f" ⚠ {skipped} paragraphe(s) n'ont pas pu être traduits et sont restés dans la langue d'origine : à reprendre à la main."
                    if skipped else "")
            self.status.setText(f"Terminé : {ok} paragraphe(s) traduits vers : {_T(target)}. Relisez, corrige si besoin, "
                                f"puis enregistrez.{note}")
        self.btn_save.setEnabled(ok > 0)
        self.btn_copy.setEnabled(ok > 0)

    def translated_text(self):
        paras = [t for t in self.edR.toPlainText().split("\n\n") if t.strip() and t.strip() != "…"]
        return "\n\n".join(paras).strip() + "\n"

    def save(self):
        suffix = "-" + (self.combo.currentData() or "trad")
        p = save_text_as(self, self.translated_text(), self.base_name + suffix, self.folder, self.run)
        if p:
            self.status.setText(f"Enregistré : {p}")


# ───────────────────────── Résumé du document ─────────────────────────
class SummaryOptionsDialog(QDialog):
    """Avant le résumé : type de document détecté (à confirmer ou corriger) et longueur."""

    def __init__(self, parent, detected, note, pages_total, length="normal", rubriques=""):
        super().__init__(parent)
        self.setWindowTitle("Résumer le document")
        self.setMinimumWidth(520)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(f"Document de {pages_total} page(s)."))
        msg = QLabel(note)
        msg.setWordWrap(True)
        lay.addWidget(msg)
        lay.addWidget(QLabel("<b>Type de document</b> (c'est lui qui décide de ce que l'IA cherche) :"))
        self.type_combo = QComboBox()
        for key, name in pdf_ai.DOC_TYPES.items():
            self.type_combo.addItem(name, key)
        self.type_combo.setCurrentIndex(max(0, self.type_combo.findData(detected)))
        lay.addWidget(self.type_combo)
        self.rub_label = QLabel("<b>Vos rubriques</b> (une par ligne : l'IA range les points dans ces rubriques) :")
        self.rub_edit = QPlainTextEdit(rubriques)
        self.rub_edit.setPlaceholderText("Ex. :\nDates limites\nMontants à payer\nPièces à fournir")
        self.rub_edit.setFixedHeight(90)
        lay.addWidget(self.rub_label)
        lay.addWidget(self.rub_edit)
        self.type_combo.currentIndexChanged.connect(self._type_changed)
        self._type_changed()
        lay.addWidget(QLabel("<b>Longueur du résumé</b> :"))
        self.len_combo = QComboBox()
        for key, name in pdf_ai.SUMMARY_LENGTHS.items():
            self.len_combo.addItem(name, key)
        self.len_combo.setCurrentIndex(max(0, self.len_combo.findData(length)))
        lay.addWidget(self.len_combo)
        warn = QLabel("L'IA tourne sur votre ordinateur : rien n'est envoyé à l'extérieur. Un long document prend "
                      "plusieurs minutes.")
        warn.setWordWrap(True)
        warn.setObjectName("subheader")
        lay.addWidget(warn)
        row = QHBoxLayout()
        row.addStretch()
        cancel = QPushButton("Annuler")
        cancel.clicked.connect(self.reject)
        go = QPushButton("Résumer")
        go.setObjectName("primary")
        go.setDefault(True)
        go.clicked.connect(self.accept)
        row.addWidget(cancel)
        row.addWidget(go)
        lay.addLayout(row)
        self.adjustSize()                                   # l'avertissement (texte long en anglais) ne doit pas être coupé

    def _type_changed(self):
        perso = self.type_combo.currentData() == "perso"
        self.rub_label.setVisible(perso)
        self.rub_edit.setVisible(perso)
        self.adjustSize()

    def choice(self):
        return self.type_combo.currentData(), self.len_combo.currentData()

    def rubriques(self):
        """Rubriques saisies (type « Personnalisé » seulement)."""
        if self.type_combo.currentData() != "perso":
            return []
        return pdf_ai.parse_rubriques(self.rub_edit.toPlainText())


class SummaryDialog(QDialog):
    """Résumé du document : l'essentiel, les points importants, les petites lignes, avec les pages citées
    (un clic sur « p. 3 » affiche la page). Exportable en PDF."""

    WARNING = ("Résumé automatique : à vérifier dans le document. Il peut manquer des éléments ou contenir des "
               "erreurs ; cliquez sur un numéro de page pour contrôler le passage.")

    WARNING_PRINT = ("Résumé automatique : à vérifier dans le document. Il peut manquer des éléments ou contenir des "
                     "erreurs ; les numéros de page indiquent où contrôler chaque passage.")
    # (les deux textes sont traduits à l'affichage et à l'export : voir _T(self.WARNING_PRINT))

    def __init__(self, parent, pages, doc_type, length, client, runner, base_name, folder, goto=None, total=None,
                 rubriques=None):
        super().__init__(parent)
        # Réduire / agrandir aussi hors de KDE (Cinnamon, GNOME… n'ajoutent ces boutons qu'aux fenêtres qui les demandent)
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowMinMaxButtonsHint)
        self.setWindowTitle("Résumé du document")
        self.rubriques = list(rubriques or [])
        self.pages, self.doc_type, self.length = pages, doc_type, length
        self.client, self.run, self.goto = client, runner, goto
        self.base_name, self.folder = base_name, folder
        self.total = total or len(pages)
        self.result, self.risk = None, []
        self._stop = self._busy = False
        root = QVBoxLayout(self)
        banner = QLabel(self.WARNING)
        banner.setWordWrap(True)
        banner.setStyleSheet("QLabel{background:rgba(240,150,20,45);border:1px solid rgba(240,150,20,140);"
                             "border-radius:6px;padding:6px 8px;}")
        root.addWidget(banner)
        self.status = QLabel("")
        self.status.setObjectName("subheader")
        self.status.setWordWrap(True)
        root.addWidget(self.status)
        row = QHBoxLayout()
        self.bar = QProgressBar()
        self.bar.setTextVisible(False)
        self.bar.setMaximumHeight(10)
        row.addWidget(self.bar, 1)
        self.btn_stop = QPushButton("Arrêter")
        self.btn_stop.clicked.connect(self._on_stop)
        row.addWidget(self.btn_stop)
        root.addLayout(row)
        self.view = QTextBrowser()
        self.view.setOpenLinks(False)
        self.view.anchorClicked.connect(self._link)
        # résumé en haut, questions et réponses en bas : la poignée entre les deux se déplace à la souris
        self.split = QSplitter(Qt.Orientation.Vertical)
        self.split.setChildrenCollapsible(False)
        self.split.addWidget(self.view)
        bottom = QWidget()
        bl = QVBoxLayout(bottom)
        bl.setContentsMargins(0, 0, 0, 0)
        qrow = QHBoxLayout()
        self.ask_edit = QLineEdit()
        self.ask_edit.setPlaceholderText("Une question sur ce document ? (ex. : jusqu'à quel âge suis-je couvert ?)")
        self.ask_edit.setToolTip("L'assistant relit le document pour répondre et cite les passages : "
                                 "chaque réponse est à vérifier sur la page indiquée. Tu peux coller plusieurs "
                                 "questions d'un coup : elles sont posées une par une.")
        self.ask_edit.returnPressed.connect(self.ask)
        qrow.addWidget(self.ask_edit, 1)
        self.btn_ask = QPushButton("Demander")
        self.btn_ask.clicked.connect(self.ask)
        qrow.addWidget(self.btn_ask)
        self.btn_opinion = QPushButton("💬 Avis")
        self.btn_opinion.setToolTip("L'assistant donne son avis sur le document : ce qui est favorable, les points de vigilance, "
                                    "les questions à poser. Un avis à prendre avec recul, pas un conseil.")
        self.btn_opinion.clicked.connect(self.give_opinion)
        qrow.addWidget(self.btn_opinion)
        bl.addLayout(qrow)
        self.qa_view = QTextBrowser()
        self.qa_view.setOpenLinks(False)
        self.qa_view.anchorClicked.connect(self._link)
        self.qa_view.setMinimumHeight(120)
        self.qa_view.setVisible(False)
        bl.addWidget(self.qa_view, 1)
        self.split.addWidget(bottom)
        self.split.setStretchFactor(0, 1)
        self.split.setStretchFactor(1, 1)
        root.addWidget(self.split, 1)
        self.qa_blocks = []
        self._set_ask_enabled(False)
        buttons = QHBoxLayout()
        self.btn_pdf = QPushButton("Exporter en PDF…")
        self.btn_pdf.setToolTip("Enregistre le résumé en PDF, à l'endroit de votre choix.")
        self.btn_pdf.clicked.connect(self.export_dialog)
        self.btn_beside = QPushButton("Enregistrer à côté du document")
        self.btn_beside.setToolTip("Crée tout de suite « nom-resume.pdf » dans le dossier du document.")
        self.btn_beside.clicked.connect(self.save_beside)
        self.btn_copy = QPushButton("Copier le texte")
        self.btn_copy.clicked.connect(lambda: QGuiApplication.clipboard().setText(self.text()))
        close = QPushButton("Fermer")
        close.clicked.connect(self.close)
        for b in (self.btn_pdf, self.btn_beside, self.btn_copy):
            b.setEnabled(False)
            buttons.addWidget(b)
        buttons.addStretch()
        buttons.addWidget(close)
        root.addLayout(buttons)
        self.resize(900, 820)

    # --- question libre ---
    def _set_ask_enabled(self, on):
        ok = bool(on and self.client is not None)
        for w in (self.ask_edit, self.btn_ask, self.btn_opinion):
            w.setEnabled(ok)
        if self.client is None:
            self.ask_edit.setPlaceholderText("Les questions demandent l'assistant IA (non disponible).")

    def qa_html(self, block, link=True):
        esc = _html.escape
        ct = _T("J'ai compris :")
        out = [f'<p><small>🧭 {ct} <i>{esc(block["comprise"])}</i></small></p>']
        if block["trouve"]:
            out.append(f'<p><b>{esc(block["reponse"])}</b></p>')
        else:
            out.append('<p><font color="#b7791f"><b>' + _T("Non mentionné dans le document.") + '</b></font><br>'
                       f'{esc(block["reponse"])}</p>')
        if any(not c["verifie"] for c in block["citations"]):
            out.append('<p><font color="#c53030">⚠️ <b>' + _T("Réponse peu sûre") + '</b> : ' + _T(
                "au moins un extrait cité n'existe pas tel quel dans la page indiquée. Contrôle sur la page avant de t'y fier.") + '</font></p>')
        if block.get("suspects"):
            out.append('<p><font color="#c53030">⚠️ ' + _T("Chiffre(s) de la réponse introuvable(s) dans le texte :") + ' '
                       f'<b>{esc(", ".join(block["suspects"]))}</b>. ' + _T("À vérifier sur la page avant de t'y fier.") + '</font></p>')
        for c in block["citations"]:
            pg = (f'<a href="page:{c["page"]}">p. {c["page"]}</a>' if link and c["page"] else f'p. {c["page"] or "?"}')
            warn = "" if c["verifie"] else ' <font color="#c53030">⚠️ ' + _T("extrait non retrouvé tel quel : à vérifier") + '</font>'
            out.append(f'<table width="100%" cellpadding="4"><tr><td width="10%" valign="top"><small>{pg}</small></td>'
                       f'<td bgcolor="#eef1f4"><i>« {esc(c["extrait"])} »</i>{warn}</td></tr></table>')
        return "".join(out)

    def ask(self):
        text = self.ask_edit.text().strip()
        if not text or self._busy or self.client is None:
            return
        questions = pdf_ai.split_questions(text)
        self._busy = True
        self._set_ask_enabled(False)
        fail = False
        try:
            for k, q in enumerate(questions, 1):
                self.status.setText("L'assistant relit le document pour répondre"
                                    + (f" (question {k} sur {len(questions)})" if len(questions) > 1 else "") + "...")
                QApplication.processEvents()
                try:
                    block = self.run(pdf_ai.ask_document, q, self.pages, self.client)
                except pdf_ai.OllamaError as e:
                    self.status.setText(f"L'assistant n'a pas pu répondre : {e}")
                    fail = True
                    break
                self.qa_blocks.insert(0, f"<p><b>❓ {_html.escape(q)}</b></p>" + self.qa_html(block))
                self._show_qa()
        finally:
            self._busy = False
            self._set_ask_enabled(True)
        if not fail:
            self.status.setText("Réponse(s) prête(s) : vérifie-les sur la page citée.")
            self.ask_edit.clear()

    def _show_qa(self):
        self.qa_view.setHtml("<hr>".join(self.qa_blocks))
        if not self.qa_view.isVisible():
            self.qa_view.setVisible(True)
            total = max(300, sum(self.split.sizes()))
            self.split.setSizes([total // 2, total // 2])          # à la première réponse : moitié-moitié (réglable à la souris)

    def opinion_html(self, op, link=True):
        esc = _html.escape

        def part(title, color, pale, items):
            if not items:
                return ""
            rows = "".join(f'<tr><td width="10%" valign="top"><small>{self._tags(it["pages"], link)}</small></td>'
                           f'<td bgcolor="{pale}">{esc(it["texte"])}</td></tr>' for it in items)
            return (f'<p><font color="{color}"><b>{title}</b></font></p><table width="100%" cellpadding="4">{rows}</table>')

        out = ['<p><b>💬 ' + _T("Avis de l'assistant") + '</b></p>',
               '<table width="100%" cellpadding="6"><tr><td bgcolor="#fff4d6"><small>⚠️ ' + _T(
                   "Un avis, pas un fait : il ne repose que sur le texte de ce document, ne connaît pas les prix du marché "
                   "et peut se tromper. Ce n'est pas un conseil juridique ou financier.") + '</small></td></tr></table>']
        out.append(part("👍 " + _T("Plutôt favorable"), "#2f855a", "#e6f5ec", op["favorable"]))
        out.append(part("⚠️ " + _T("Points de vigilance"), "#c05621", "#fdeee3", op["vigilance"]))
        if op["questions"]:
            qs = "".join(f"<li>{esc(q)}</li>" for q in op["questions"])
            out.append('<p><font color="#2b6cb0"><b>❓ ' + _T("Questions à poser à l'assureur ou à la banque") + f'</b></font></p><ul>{qs}</ul>')
        if not (op["favorable"] or op["vigilance"] or op["questions"]):
            out.append("<p>" + _T("L'assistant n'a rien de particulier à signaler d'après ce texte.") + "</p>")
        return "".join(out)

    def _opinion_hints(self):
        """Chiffres clés et anomalies déjà relevés par le résumé : donnés à l'assistant pour qu'il n'oublie pas de comparer."""
        try:
            lay = pdf_ai.summary_layout(self.result or {}, [], self.doc_type)
        except Exception:               # noqa: BLE001 - un indice en moins ne doit jamais empêcher l'avis
            return ""
        lines = []
        for label, vals in lay["chiffres"]:
            lines.append(f"{label} : " + " ; ".join(f"{v} ({pdf_ai.pages_label(pg)})" for v, pg in vals))
        for it in lay["anomalies"]:
            lines.append("À contrôler : " + it["texte"])
        return "\n".join(lines)

    def give_opinion(self):
        if self._busy or self.client is None:
            return
        self._busy = True
        self._set_ask_enabled(False)
        self.status.setText("L'assistant relit le document pour donner son avis...")
        QApplication.processEvents()
        try:
            op = self.run(pdf_ai.ai_opinion, self.pages, self.client, self.doc_type, self._opinion_hints())
        except pdf_ai.OllamaError as e:
            self.status.setText(f"L'assistant n'a pas pu donner son avis : {e}")
            op = None
        finally:
            self._busy = False
            self._set_ask_enabled(True)
        if op is None:
            return
        self.status.setText("Avis prêt : c'est une piste de réflexion, à vérifier sur les pages citées.")
        self.qa_blocks.insert(0, self.opinion_html(op))
        self._show_qa()

    # --- déroulement ---
    def _on_stop(self):
        if self._busy:
            self._stop = True
            self.status.setText("Arrêt en cours, à la fin du morceau lancé...")

    def _link(self, url):
        s = url.toString()
        if s.startswith("page:") and self.goto is not None:
            try:
                self.goto(int(s[5:]))
            except ValueError:
                pass

    def start(self):
        if self._busy:
            return
        self._busy, self._stop = True, False
        if self.doc_type == "comptes":
            return self._start_accounts()
        chunks = pdf_ai.summary_chunks(self.pages)
        self.bar.setRange(0, max(1, len(chunks) + 1))
        self.bar.setValue(0)
        self.btn_stop.setEnabled(True)
        parts, err = [], None
        try:
            for n, ch in enumerate(chunks, 1):
                if self._stop:
                    break
                first = (" " + _T("Au premier passage, l'IA charge son modèle en mémoire : quelques secondes de plus.")
                         if n == 1 else "")
                self.status.setText(_T("Lecture par l'IA : partie %d sur %d.") % (n, len(chunks)) + first)
                QApplication.processEvents()
                try:
                    parts.append(self.run(pdf_ai.ai_summarize_chunk, ch, self.client, self.doc_type, self.length,
                                          self.rubriques))
                except pdf_ai.OllamaError as e:
                    err = str(e)
                    break
                self.bar.setValue(n)
                QApplication.processEvents()
            if parts and err is None and not self._stop:
                self.status.setText("Rédaction de la synthèse...")
                QApplication.processEvents()
            if parts:
                try:
                    self.result = self.run(pdf_ai.merge_summaries, parts, self.client, self.length)
                except pdf_ai.OllamaError as e:
                    err = err or str(e)
                    self.result = pdf_ai.merge_summaries(parts, None, self.length)
        finally:
            self._busy = False
            self.btn_stop.setEnabled(False)
        self.bar.setValue(self.bar.maximum())
        self.risk = pdf_ai.scan_risk_words(self.pages) if self.doc_type in pdf_ai.RISK_SCAN_TYPES else []
        done = len(parts)
        if self.result is None:
            self.result = {"essentiel": "", "points": [], "petites_lignes": []}
        self.result["rubriques"] = self.rubriques
        if err:
            self.status.setText(f"Le résumé s'est arrêté : {err} ({done} partie(s) sur {len(chunks)} lues). "
                                "Ce qui a été lu est affiché ci-dessous.")
        elif self._stop:
            self.status.setText(f"Arrêté : {done} partie(s) sur {len(chunks)} lues. Le résultat est partiel.")
        else:
            self.status.setText(f"Terminé : {self.total} page(s) lues en {done} partie(s).")
        self.render()
        ok = bool(self.result.get("essentiel") or self.result.get("points") or self.result.get("petites_lignes")
                  or self.risk)
        for b in (self.btn_pdf, self.btn_beside, self.btn_copy):
            b.setEnabled(ok)
        self._set_ask_enabled(True)

    def _start_accounts(self):
        """Rapport de comptes : chiffres lus et sommes recalculées par le programme, commentaire rédigé par l'IA."""
        import pdf_accounts
        self.bar.setRange(0, 0)
        self.btn_stop.setEnabled(False)
        self.status.setText("Lecture des chiffres et contrôle des totaux par le programme...")
        QApplication.processEvents()
        err = None
        try:
            rows = pdf_accounts.parse_rows(self.pages)
            self.status.setText(f"{len(rows)} lignes de chiffres lues. Rédaction du commentaire par l'IA...")
            QApplication.processEvents()
            self.result = self.run(pdf_accounts.build_result, self.pages, self.client)
        except pdf_ai.OllamaError as e:
            err = str(e)
            self.result = pdf_accounts.build_result(self.pages, None)
        finally:
            self._busy = False
            self.btn_stop.setEnabled(False)
        self.bar.setRange(0, 1)
        self.bar.setValue(1)
        self.risk = []
        if err:
            self.status.setText(f"Chiffres et contrôles faits ; le commentaire de l'IA n'a pas pu être rédigé : {err}")
        else:
            self.status.setText(f"Terminé : {self.result.get('rows', 0)} lignes lues, {self.result.get('checked', 0)} total(aux) "
                                "recalculés par le programme (l'IA n'a fait que le commentaire).")
        self.render()
        for b in (self.btn_pdf, self.btn_beside, self.btn_copy):
            b.setEnabled(True)
        self._set_ask_enabled(True)

    # --- présentation ---

    def _tags(self, pages, link):
        """« p. 2, 6 » (chaque numéro cliquable à l'écran)."""
        if not pages:
            return "p. ?"
        return "p. " + ", ".join(f'<a href="page:{g}">{g}</a>' if link else str(g) for g in pages)

    def html(self, link=True, title=True):
        esc = _html.escape
        lay = pdf_ai.summary_layout(self.result or {}, self.risk, self.doc_type)
        t_ess = _T("L'essentiel")
        out = []
        ic = (lambda e: e + " ") if link else (lambda e: "")      # pictogrammes à l'écran seulement : le PDF n'imprime pas les émojis en couleur
        if title:
            out.append(f"<h2>{esc(_T('Résumé :'))} {esc(self.base_name)}</h2>")
            out.append(f"<p><i>{esc(_T(pdf_ai.DOC_TYPES.get(self.doc_type, '')))} · {_T('%d page(s)') % self.total} · "
                       f"{datetime.date.today().strftime('%d/%m/%Y')}</i></p>")
        if not link:                       # à l'écran, l'avertissement est déjà dans le bandeau du haut de la fenêtre
            out.append('<table width="100%" cellpadding="6" cellspacing="0"><tr><td bgcolor="#fff4d6">'
                       f"<small>{esc(_T(self.WARNING_PRINT))}</small></td></tr></table>")
        out.append(f"<h3>{ic('📝')}{t_ess}</h3>")
        out.append('<table width="100%" cellpadding="9" cellspacing="0"><tr><td bgcolor="#e8f0fb">'
                   f"{esc(lay['essentiel'] or _T('(rien de notable lu)'))}</td></tr></table>")
        if lay["chiffres"]:
            out.append(f"<h3>{ic('🔑')}{_T('Chiffres clés')}</h3>")
            out.append('<table width="100%" cellpadding="6" cellspacing="4"><tr>')
            for label, vals in lay["chiffres"]:
                icon, strong, pale = pdf_ai.SUM_FIGURE_STYLE.get(label, pdf_ai.SUM_STYLE_DEFAULT)
                body = "<br>".join(f"<b>{esc(v)}</b> <small>({self._tags(pg, link)})</small>" for v, pg in vals)
                out.append(f'<td bgcolor="{pale}" valign="top"><font color="{strong}"><b>{ic(icon)}{esc(_T(label))}</b></font><br>{body}</td>')
            out.append("</tr></table>")
        if lay["anomalies"]:
            out.append(f"<h3>{ic('⚠️')}{_T('À contrôler')}</h3>")
            out.append('<table width="100%" cellpadding="6" cellspacing="0">')
            for it in lay["anomalies"]:
                out.append(f'<tr><td width="12%" valign="top" bgcolor="#fde8e8"><small>{self._tags(it["pages"], link)}</small></td>'
                           f'<td bgcolor="#fde8e8">{esc(it["texte"])}</td></tr>')
            out.append("</table>")

        def table(icon, name, strong, pale, items, extra=False):
            out.append('<br><table width="100%" cellpadding="5" cellspacing="0">')
            out.append(f'<tr><td colspan="2" bgcolor="{strong}"><font color="#ffffff"><b>{ic(icon)}{esc(_T(name))}</b></font></td></tr>')
            for n, it in enumerate(items):
                bg = pale if n % 2 == 0 else "#ffffff"
                flag = ("⚠️ " if link else "(!) ") if it.get("alerte") else ""
                out.append(f'<tr><td width="12%" valign="top" bgcolor="{bg}"><small>{self._tags(it["pages"], link)}</small></td>'
                           f'<td bgcolor="{bg}">{flag}{esc(it["texte"])}</td></tr>')
            out.append("</table>")

        if not lay["groupes"]:
            out.append(f"<h3>{ic('📌')}{_T('Points importants')}</h3><p>{_T('(aucun)')}</p>")
        for name, items in lay["groupes"]:
            icon, strong, pale = pdf_ai.SUM_STYLE.get(name, pdf_ai.SUM_STYLE_DEFAULT)
            table(icon, name, strong, pale, items)
        s_icon, s_title, s_none = pdf_ai._SMALL_TITLES.get(self.doc_type, pdf_ai._SMALL_TITLE_DEFAULT)
        if lay["petites"]:
            table(s_icon, s_title, "#c53030", "#fdeaea", lay["petites"])
        else:
            out.append(f"<h3>{ic(s_icon)}{esc(_T(s_title))}</h3><p>{esc(_T(s_none))}</p>")
        if lay["lignes"]:
            table("📋", _T("Lignes lues par le programme (à comparer avec la page)"), "#2b6cb0", "#ebf4ff", lay["lignes"])
        if lay["risque"]:
            items = [{"pages": [it["page"]], "texte": f"({it['mot']}) {it['texte']}"} for it in lay["risque"]]
            table("🔍", _T("Passages repérés par mots-clés (sans IA, à relire)"), "#718096", "#eef1f4", items)
        return "".join(out)

    def render(self):
        self.view.setHtml(self.html(link=True, title=False))

    def text(self):
        return pdf_ai.summary_to_text(self.result or {}, f"{_T('Résumé :')} {self.base_name}", self.doc_type,
                                      self.total, self.risk)

    # --- export ---
    def write_pdf(self, path):
        """Écrit le résumé en PDF (A4, sans LibreOffice). Renvoie True si le fichier existe."""
        doc = QTextDocument()
        doc.setDefaultFont(QFont("Sans Serif", 10))
        doc.setHtml(self.html(link=False, title=True))
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
        printer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
        printer.setOutputFileName(path)
        doc.print(printer)
        return os.path.isfile(path)

    def _unique(self, path):
        if not os.path.exists(path):
            return path
        root, ext = os.path.splitext(path)
        n = 2
        while os.path.exists(f"{root}-{n}{ext}"):
            n += 1
        return f"{root}-{n}{ext}"

    def export_dialog(self):
        start = os.path.join(self.folder or os.path.expanduser("~"), f"{self.base_name}-resume.pdf")
        path, _f = QFileDialog.getSaveFileName(self, "Exporter le résumé en PDF", start, "PDF (*.pdf)")
        if not path:
            return None
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        return self._write_and_report(path)

    def save_beside(self):
        if not self.folder:
            QMessageBox.information(self, "Enregistrer", "Ce document n'a pas de dossier : utilisez « Exporter en PDF… ».")
            return None
        return self._write_and_report(self._unique(os.path.join(self.folder, f"{self.base_name}-resume.pdf")))

    def _write_and_report(self, path):
        try:
            ok = self.write_pdf(path)
        except OSError as e:
            QMessageBox.warning(self, "Enregistrer", f"Impossible d'écrire le fichier :\n{e}")
            return None
        if not ok:
            QMessageBox.warning(self, "Enregistrer", "Le PDF n'a pas pu être créé.")
            return None
        self.status.setText(f"Enregistré : {path}")
        return path
