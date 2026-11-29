#!/usr/bin/env python3
"""Fenêtre de choix des fonctionnalités de l'installeur (PyQt6).

Appelée par install.sh :   install_choice.py CATALOGUE.tsv
CATALOGUE.tsv : une fonctionnalité par ligne, champs séparés par des tabulations :
    id  groupe  icône  titre  description  pastille  défaut(on/off)

Sortie : les identifiants cochés, un par ligne (stdout).
Code retour : 0 = validé, 10 = annulé, autre = problème (install.sh retombe
alors sur la liste kdialog classique).
Les couleurs suivent le thème de KDE (clair/sombre).
"""
import os
import sys

try:                                  # traduction (anglais) : sans effet en français
    import i18n
    i18n.installer()
    _tr = i18n.tr
except ImportError:
    def _tr(texte):
        return texte

from PyQt6.QtWidgets import (QApplication, QDialog, QVBoxLayout, QHBoxLayout, QLabel,
                             QPushButton, QCheckBox, QFrame, QScrollArea, QWidget)
from PyQt6.QtCore import Qt, QByteArray
from PyQt6.QtGui import QPalette, QColor, QPixmap, QPainter
from PyQt6.QtSvg import QSvgRenderer

ICONS = {
    "pdf": '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h6"/>',
    "print": '<path d="M7 9V3h10v6"/><rect x="4" y="9" width="16" height="8" rx="2"/><path d="M7 14h10v7H7z"/>',
    "ocr": '<path d="M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3"/><path d="M8 9h8M8 12h8M8 15h5"/>',
    "odt": '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 14h6M12 11l3 3-3 3"/>',
    "edit": '<path d="M4 20l1-4L16 5a2 2 0 0 1 3 3L8 19z"/><path d="M14 7l3 3"/>',
    "ai": '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/><path d="M19 16l.7 2 2 .7-2 .7-.7 2-.7-2-2-.7 2-.7z"/>',
    "desktop": '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/>',
    "img": '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="10" r="1.6"/><path d="M21 16l-5-5-8 8"/>',
    "resize": '<path d="M15 4h5v5M9 20H4v-5M20 4l-7 7M4 20l7-7"/>',
    "grid": '<rect x="4" y="4" width="7" height="7" rx="1"/><rect x="13" y="4" width="7" height="7" rx="1"/><rect x="4" y="13" width="7" height="7" rx="1"/><rect x="13" y="13" width="7" height="7" rx="1"/>',
    "video": '<rect x="3" y="6" width="13" height="12" rx="2"/><path d="M16 10l5-3v10l-5-3"/>',
    "audio": '<path d="M9 18V5l11-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="17" cy="16" r="3"/>',
    "heart": '<path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.5A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/>',
    "shield": '<path d="M12 3l7 3v6c0 4.5-3 8-7 9-4-1-7-4.5-7-9V6z"/><path d="M9 12l2 2 4-4"/>',
    "cmp": '<path d="M8 7h11l-3-3M16 17H5l3 3"/>',
    "usb": '<rect x="3" y="12" width="18" height="7" rx="2"/><path d="M7 16h.01M11 16h.01M6 12l2-8h8l2 8"/>',
    "clean": '<path d="M7 20h12M5 14l8-9a2 2 0 0 1 3 0l3 3a2 2 0 0 1 0 3l-7 7H8z"/><path d="M9 11l6 6"/>',
    "dup": '<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/>',
    "rename": '<path d="M4 7V5h16v2M12 5v14M9 19h6"/>',
    "tag": '<path d="M20 12l-8 8-9-9V3h8z"/><circle cx="7.5" cy="7.5" r="1.3"/>',
    "key": '<circle cx="8" cy="15" r="4"/><path d="M11 12l9-9M16 7l3 3"/>',
    "disc": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="2.5"/><path d="M12 3a9 9 0 0 1 9 9"/>',
    "lock": '<rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
    "sync": '<path d="M20 12a8 8 0 0 0-14-5.3L4 9M4 4v5h5M4 12a8 8 0 0 0 14 5.3L20 15M20 20v-5h-5"/>',
}


def mix(a, b, t):
    return QColor(round(a.red() * (1 - t) + b.red() * t), round(a.green() * (1 - t) + b.green() * t),
                  round(a.blue() * (1 - t) + b.blue() * t))


def icon_pixmap(key, color, size=22):
    body = ICONS.get(key, ICONS["pdf"])
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="%s" '
           'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">%s</svg>' % (color, body))
    pm = QPixmap(size * 2, size * 2)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    QSvgRenderer(QByteArray(svg.encode())).render(p)
    p.end()
    pm.setDevicePixelRatio(2)
    return pm


def load_catalog(path):
    items = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line.strip():
                continue
            parts = (line.split("\t") + [""] * 9)[:9]
            # 7e colonne : « on » / « off » (coché ou non à l'installation) ou « uninstall » (ligne réservée
            # à la désinstallation : n'apparaît pas quand on choisit quoi installer)
            items.append(dict(id=parts[0], group=parts[1], icon=parts[2], title=parts[3],
                              desc=parts[4], tag=("" if parts[5] == "-" else parts[5]), on=(parts[6] == "on"),
                              only_uninstall=(parts[6] == "uninstall"),
                              blocked=(parts[6] == "blocked"), reason=parts[7], force=(parts[8] == "force")))
    # Une catégorie ne doit apparaître qu'une fois : on regroupe (ordre de première apparition, ordre interne conservé)
    ordre = []
    for it in items:
        if it["group"] not in ordre:
            ordre.append(it["group"])
    return sorted(items, key=lambda it: ordre.index(it["group"]))


def ajouter_forcage(v, cb, it):
    """Ligne grisée « forçable » (ex. aucun lecteur de CD détecté) : une case « Installer quand même » dégrise la ligne."""
    if not (it.get("blocked") and it.get("force")):
        return None
    force = QCheckBox("Installer quand même")
    force.setToolTip("Dégrise cette option pour l'installer malgré tout.")
    force.toggled.connect(lambda etat: (cb.setEnabled(etat), cb.setChecked(etat)))
    v.addWidget(force)
    return force


class ChoiceDialog(QDialog):
    def __init__(self, items):
        super().__init__()
        pal = QApplication.instance().palette()
        bg, base = pal.color(QPalette.ColorRole.Window), pal.color(QPalette.ColorRole.Base)
        fg, accent = pal.color(QPalette.ColorRole.WindowText), pal.color(QPalette.ColorRole.Highlight)
        dark = bg.lightness() < 128
        if dark and accent.lightness() < 110:
            accent = accent.lighter(140)
        muted = mix(fg, bg, 0.42).name()
        line = mix(bg, fg, 0.17).name()
        chip = mix(bg, fg, 0.12).name()
        row_bg = base.name()
        self.setWindowTitle("Installation — choix des fonctionnalités")
        self.setStyleSheet(
            "QFrame#row{background:%s;border:1px solid %s;border-radius:8px}"
            "QLabel{background:transparent}" % (row_bg, line))
        self.boxes = []
        outer = QVBoxLayout(self)
        outer.setContentsMargins(18, 14, 18, 12)
        outer.setSpacing(6)
        outer.addWidget(QLabel(
            "<span style='font-size:17px;font-weight:600'>Choisissez les fonctionnalités à installer</span><br>"
            "<span style='color:%s'>Tout est optionnel et désinstallable. Une pastille « Qt » indique que "
            "Python/Qt est nécessaire (téléchargement plus gros).</span>" % muted))
        bar = QHBoxLayout()
        b_all, b_none = QPushButton("☑  Tout sélectionner"), QPushButton("☐  Tout désélectionner")
        b_all.clicked.connect(lambda: self.set_all(True))
        b_none.clicked.connect(lambda: self.set_all(False))
        bar.addWidget(b_all)
        bar.addWidget(b_none)
        bar.addStretch()
        outer.addLayout(bar)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        inner = QWidget()
        lay = QVBoxLayout(inner)
        lay.setContentsMargins(0, 0, 6, 0)
        lay.setSpacing(5)
        last_group = None
        for it in items:
            if it["group"] != last_group:
                last_group = it["group"]
                lay.addSpacing(4)
                lay.addWidget(QLabel("<b style='color:%s;font-size:11px'>%s</b>" % (accent.name(), last_group.upper())))
            row = QFrame()
            row.setObjectName("row")
            h = QHBoxLayout(row)
            h.setContentsMargins(10, 5, 10, 5)
            cb = QCheckBox()
            cb.setChecked(it["on"] and not it.get("blocked"))
            cb.toggled.connect(self.update_count)
            cb.setProperty("fid", it["id"])
            if it.get("blocked"):
                cb.setEnabled(False)        # matériel insuffisant : case grisée, raison écrite dessous
            self.boxes.append(cb)
            h.addWidget(cb)
            ic = QLabel()
            ic.setPixmap(icon_pixmap(it["icon"], accent.name()))
            h.addWidget(ic)
            v = QVBoxLayout()
            v.setSpacing(0)
            title = QLabel("<b>%s</b>" % it["title"])
            desc = QLabel(it["desc"])
            desc.setWordWrap(True)
            desc.setStyleSheet("color:%s;font-size:11px" % muted)
            v.addWidget(title)
            v.addWidget(desc)
            if it.get("blocked"):
                why = QLabel(_tr("Option grisée : " if it.get("force") else "Indisponible sur cet ordinateur : ") + _tr(it.get("reason", "")))
                why.setWordWrap(True)
                why.setStyleSheet("color:#c0392b;font-size:11px")
                v.addWidget(why)
                ajouter_forcage(v, cb, it)
            h.addLayout(v, 1)
            if it["tag"]:
                c = QLabel(" %s " % it["tag"])
                c.setStyleSheet("background:%s;border-radius:8px;padding:2px 6px;color:%s;font-size:11px" % (chip, muted))
                h.addWidget(c)
            # un clic n'importe où sur la ligne coche / décoche
            row.mousePressEvent = (lambda e, box=cb: box.toggle() if box.isEnabled() else None)
            lay.addWidget(row)
        lay.addStretch()
        scroll.setWidget(inner)
        outer.addWidget(scroll, 1)

        foot = QHBoxLayout()
        self.count = QLabel()
        foot.addWidget(self.count)
        foot.addStretch()
        cancel = QPushButton("Annuler")
        cancel.clicked.connect(lambda: self.done(10))
        self.ok = QPushButton("Installer")
        self.ok.setDefault(True)
        self.ok.setStyleSheet(
            "QPushButton{background:%s;color:%s;border:0;border-radius:5px;padding:6px 18px;font-weight:600}"
            "QPushButton:disabled{background:%s;color:%s}"
            % (accent.name(), pal.color(QPalette.ColorRole.HighlightedText).name(), chip, muted))
        self.ok.clicked.connect(self.accept)
        foot.addWidget(cancel)
        foot.addWidget(self.ok)
        outer.addLayout(foot)
        self.muted = muted
        self.update_count()
        screen = QApplication.primaryScreen().availableGeometry()
        self.resize(680, min(820, screen.height() - 80))

    def set_all(self, state):
        for cb in self.boxes:
            if cb.isEnabled():
                cb.setChecked(state)

    def update_count(self):
        n = sum(cb.isChecked() for cb in self.boxes)
        self.count.setText("<span style='color:%s'>%d sur %d sélectionnée(s)</span>" % (self.muted, n, len(self.boxes)))
        self.ok.setEnabled(n > 0)

    def selected(self):
        return [cb.property("fid") for cb in self.boxes if cb.isChecked()]


def main():
    if len(sys.argv) != 2:
        return 2
    items = [it for it in load_catalog(sys.argv[1]) if not it["only_uninstall"]]
    if not items:
        return 3
    app = QApplication(sys.argv[:1])
    app.setDesktopFileName("dolphin-scripts-installer")
    _ico = os.path.join(os.path.dirname(os.path.abspath(__file__)), "installer-icon.png")
    if os.path.isfile(_ico):
        from PyQt6.QtGui import QIcon as _QIcon
        app.setWindowIcon(_QIcon(_ico))
    dlg = ChoiceDialog(items)
    if dlg.exec() == QDialog.DialogCode.Accepted:
        print("\n".join(dlg.selected()))
        sys.stdout.flush()
        return 0
    return 10


if __name__ == "__main__":
    sys.exit(main())
