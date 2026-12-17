"""Éléments communs des fenêtres de la Boîte à outils Dolphin (renommage, doublons, droits, chiffrement, CD, DVD…) :
logo, info-bulles jaunes, thème (Automatique / Clair / Sombre, le même réglage que l'éditeur de PDF) et style commun repris de
l'éditeur de PDF. Tout est déduit de la palette de Plasma. Un outil n'a qu'à appeler logo_boite(app) juste après avoir créé
l'application : le thème et le style sont alors posés. Encarts colorés : encart() ; couleurs de texte : couleur()."""
import os
import tempfile

try:                                  # traduction (anglais) : sans effet en français
    import i18n
    i18n.installer()
except ImportError:
    pass

try:
    from PyQt6.QtCore import Qt, QPointF, QObject, QEvent
    from PyQt6.QtGui import QColor, QPalette, QPixmap, QPainter, QPen, QIcon
    from PyQt6.QtWidgets import QApplication, QComboBox, QDialog, QFileDialog, QMessageBox, QPushButton
except ImportError:                                      # sans Qt : seules les fonctions de texte restent utilisables
    QObject = object

# Thème : suit automatiquement celui de KDE (clair/sombre + couleur
# d'accent), ou peut être forcé en clair / sombre depuis la barre d'état.
# Toutes les couleurs de la feuille de style sont DÉDUITES de la palette
# de l'application : plus aucune couleur de fond codée en dur.
# ─────────────────────────────────────────────────────────────────────
THEME_FILE = os.path.expanduser("~/.config/dolphin-scripts/pdf_editor_theme.txt")
THEME_MODES = (
    ("auto", "Automatique (thème KDE)"),
    ("light", "Clair"),
    ("dark", "Sombre"),
)


def load_theme_mode():
    """Thème mémorisé : « auto », « light » ou « dark » (auto par défaut)."""
    try:
        with open(THEME_FILE, encoding="utf-8") as fh:
            value = fh.read().strip()
    except OSError:
        return "auto"
    return value if value in ("auto", "light", "dark") else "auto"


def save_theme_mode(mode):
    """Mémorise le thème choisi (échec silencieux : rien de grave)."""
    try:
        os.makedirs(os.path.dirname(THEME_FILE), exist_ok=True)
        with open(THEME_FILE, "w", encoding="utf-8") as fh:
            fh.write(mode + "\n")
    except OSError:
        pass   # pas grave : le choix ne sera juste pas mémorisé


_SYSTEM_LOOK = {"palette": None, "style": None}


def _forced_palette(dark):
    """Palette claire ou sombre utilisée quand le thème est forcé (style Fusion)."""
    p = QPalette()
    R = QPalette.ColorRole
    if dark:
        colors = {
            R.Window: "#232629", R.WindowText: "#eff0f1", R.Base: "#31363b",
            R.AlternateBase: "#2a2e32", R.Text: "#eff0f1", R.Button: "#31363b",
            R.ButtonText: "#eff0f1", R.Highlight: "#3daee9",
            R.HighlightedText: "#0b1a22", R.ToolTipBase: "#fff9c4",
            R.ToolTipText: "#333333", R.PlaceholderText: "#9aa0a8",
            R.Link: "#3daee9",
        }
    else:
        colors = {
            R.Window: "#eff0f1", R.WindowText: "#232629", R.Base: "#ffffff",
            R.AlternateBase: "#f7f7f8", R.Text: "#232629", R.Button: "#fcfcfc",
            R.ButtonText: "#232629", R.Highlight: "#3daee9",
            R.HighlightedText: "#0b1a22", R.ToolTipBase: "#fff9c4",
            R.ToolTipText: "#333333", R.PlaceholderText: "#6b7078",
            R.Link: "#2980b9",
        }
    for role, value in colors.items():
        p.setColor(role, QColor(value))
    muted = QColor("#7f8489")
    for role in (R.WindowText, R.Text, R.ButtonText):
        p.setColor(QPalette.ColorGroup.Disabled, role, muted)
    return p


def apply_theme_mode(app, mode):
    """"auto" = on garde exactement le style et la palette de KDE ;
    "light"/"dark" = style Fusion + palette claire/sombre."""
    if _SYSTEM_LOOK["palette"] is None:
        _SYSTEM_LOOK["palette"] = QPalette(app.palette())
        _SYSTEM_LOOK["style"] = app.style().objectName()
    if mode == "auto":
        if _SYSTEM_LOOK["style"] and app.style().objectName() != _SYSTEM_LOOK["style"]:
            app.setStyle(_SYSTEM_LOOK["style"])
        app.setPalette(_SYSTEM_LOOK["palette"])
    else:
        app.setStyle("Fusion")
        app.setPalette(_forced_palette(mode == "dark"))


def _mix(a, b, t):
    """Mélange a -> b (t = 0 : a, t = 1 : b)."""
    return QColor(
        round(a.red() * (1 - t) + b.red() * t),
        round(a.green() * (1 - t) + b.green() * t),
        round(a.blue() * (1 - t) + b.blue() * t),
    )


def theme_colors(pal):
    """Couleurs de la feuille de style, toutes déduites de la palette (fond, texte, accent...)."""
    R = QPalette.ColorRole
    bg, base, fg = pal.color(R.Window), pal.color(R.Base), pal.color(R.WindowText)
    accent = pal.color(R.Highlight)
    dark = bg.lightness() < 128
    accent_fg = QColor("#0b1a22") if accent.lightness() > 120 else QColor("#ffffff")
    c = {
        "dark": dark,
        "bg": bg, "card": base, "fg": fg, "accent": accent, "accent_fg": accent_fg,
        "panel": _mix(bg, base, 0.5),
        "muted": _mix(fg, bg, 0.42),
        "line": _mix(bg, fg, 0.17),
        "hover": _mix(bg, accent, 0.25),
        "grid_bg": _mix(bg, QColor("#000000") if dark else fg, 0.22 if dark else 0.05),
        "accent_hover": _mix(accent, QColor("#000000" if not dark else "#ffffff"), 0.15),
        "danger": QColor("#f2788a") if dark else QColor("#da4453"),
    }
    return {k: (v.name() if isinstance(v, QColor) else v) for k, v in c.items()}


def _check_icon_path():
    """Petite coche blanche (PNG) pour les cases cochées - une feuille de
    style Qt ne peut pas dessiner de coche sans image."""
    path = os.path.join(tempfile.gettempdir(), "pdf-editor-check-v2.png")
    if not os.path.isfile(path):
        pix = QPixmap(28, 28)
        pix.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pix)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(QColor("#ffffff"))
        pen.setWidthF(3.4)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.drawPolyline([
            QPointF(7, 14.5),
            QPointF(12, 19.5),
            QPointF(21, 8.5),
        ])
        painter.end()
        pix.save(path, "PNG")
    return path.replace("\\", "/")


def _point_icon_path():
    """Petit point blanc (PNG) au centre des boutons radio cochés."""
    path = os.path.join(tempfile.gettempdir(), "dolphin-outils-point-v1.png")
    if not os.path.isfile(path):
        pix = QPixmap(28, 28)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QPointF(14, 14), 5.5, 5.5)
        p.end()
        pix.save(path, "PNG")
    return path.replace("\\", "/")


def _chevron_icon_path(color_hex):
    """Petite flèche vers le bas, à la couleur du texte du thème."""
    path = os.path.join(tempfile.gettempdir(), f"pdf-editor-chevron-{color_hex.lstrip('#')}.png")
    if not os.path.isfile(path):
        pix = QPixmap(24, 24)
        pix.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pix)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(QColor(color_hex))
        pen.setWidthF(2.6)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.drawPolyline([QPointF(6, 9), QPointF(12, 15), QPointF(18, 9)])
        painter.end()
        pix.save(path, "PNG")
    return path.replace("\\", "/")



_STYLE_COMMUN = """
QToolTip { background-color: #fff9c4; color: #333333; border: 1px solid #d4c430; padding: 5px; border-radius: 4px; }
QDialog, QMainWindow { background-color: @bg@; color: @fg@; }
QLabel { color: @fg@; }
QLabel#header { font-size: 16px; font-weight: 600; padding: 2px 0; }
QLabel#subheader, QLabel#statusText { color: @muted@; font-size: 12px; }
QGroupBox { background-color: @panel@; border: 1px solid @line@; border-radius: 12px; margin-top: 14px; padding: 12px 8px 8px 8px; }
QGroupBox::title { subcontrol-origin: margin; subcontrol-position: top left; left: 14px; padding: 0 6px; color: @fg@; font-weight: 600; background-color: transparent; border: none; }
QLineEdit, QSpinBox, QPlainTextEdit, QTextEdit { background-color: @card@; border: 1px solid @line@; border-radius: 8px; padding: 5px 8px; color: @fg@;
    selection-background-color: @accent@; selection-color: @accent_fg@; }
QLineEdit:focus, QSpinBox:focus { border-color: @accent@; }
QLineEdit:disabled, QSpinBox:disabled { color: @muted@; }
QTableWidget, QTableView, QListWidget { background-color: @card@; alternate-background-color: @panel@; border: 1px solid @line@; border-radius: 10px;
    padding: 4px; outline: 0; color: @fg@; gridline-color: transparent; }
QTableWidget::item { padding: 3px 6px; border: none; }
QTableWidget::item:selected, QListWidget::item:selected { background-color: @accent@; color: @accent_fg@; }
QListWidget::item { border-radius: 8px; padding: 3px; }
QListWidget::item:hover:!selected { background-color: @hover@; }
QHeaderView::section { background-color: transparent; color: @muted@; border: none; border-bottom: 1px solid @line@; padding: 5px 6px; font-weight: 600; }
QTableCornerButton::section { background-color: transparent; border: none; }
QProgressBar { background-color: @panel@; border: 1px solid @line@; border-radius: 8px; text-align: center; color: @fg@; min-height: 16px; }
QProgressBar::chunk { background-color: @accent@; border-radius: 7px; }
QCheckBox, QRadioButton { color: @fg@; spacing: 8px; }
QRadioButton::indicator { width: 18px; height: 18px; border: 2px solid @muted@; border-radius: 10px; background-color: @card@; }
QRadioButton::indicator:hover { border-color: @accent@; }
QRadioButton::indicator:checked { border-color: @accent@; background-color: @accent@; image: url(@point@); }
QCheckBox:disabled, QRadioButton:disabled { color: @muted@; }
QCheckBox::indicator { width: 18px; height: 18px; border: 2px solid @muted@; border-radius: 6px; background-color: @card@; }
QCheckBox::indicator:hover { border-color: @accent@; }
QCheckBox::indicator:checked { border-color: @accent@; background-color: @accent@; image: url(@check@); }
QCheckBox::indicator:disabled { border-color: @line@; }
QComboBox { background-color: @card@; border: 1px solid @line@; border-radius: 8px; padding: 5px 10px; color: @fg@; }
QComboBox:hover { border-color: @accent@; }
QComboBox:disabled { color: @muted@; }
QComboBox::drop-down { subcontrol-origin: padding; subcontrol-position: center right; width: 24px; border: none; }
QComboBox::down-arrow { image: url(@chevron@); width: 12px; height: 12px; }
QComboBox QAbstractItemView { background-color: @card@; color: @fg@; selection-background-color: @accent@; selection-color: @accent_fg@; border: 1px solid @line@; }
QPushButton { background-color: @card@; border: 1px solid @line@; border-radius: 8px; padding: 6px 14px; color: @fg@; }
QPushButton:hover { background-color: @hover@; }
QPushButton:disabled { color: @muted@; }
QPushButton#primary { background-color: @accent@; color: @accent_fg@; font-weight: 600; border: none; }
QPushButton#primary:hover { background-color: @accent_hover@; }
QPushButton#primary:disabled { background-color: @line@; color: @muted@; }
QPushButton#dangerButton { background-color: transparent; color: @danger@; border: 1px solid @danger@; }
QPushButton#dangerButton:hover { background-color: @danger@; color: @accent_fg@; }
"""


def build_style(colors):
    """Feuille de style : le modèle avec les couleurs du thème."""
    text = _STYLE_COMMUN.replace("@check@", _check_icon_path()).replace("@point@", _point_icon_path())
    text = text.replace("@chevron@", _chevron_icon_path(colors.get("fg", "#232629")))
    for key, value in colors.items():
        if isinstance(value, str):
            text = text.replace(f"@{key}@", value)
    return text



TOOLTIP_QSS = (
    "QToolTip { background-color: #fff9c4; color: #333333; "
    "border: 1px solid #d4c430; padding: 5px; border-radius: 4px; }"
)


def tt(text):
    """Texte d'info-bulle en rectangle compact (un tableau de largeur fixe : « max-width » n'est pas pris en compte par Qt)."""
    return f'<table width="300"><tr><td>{text}</td></tr></table>'


def info_bulle(widget, text):
    """Info-bulle à fond jaune, comme dans l'éditeur de PDF. Le style est posé sur le widget même, car celui de
    l'application ne s'applique pas toujours aux widgets imbriqués ; idempotent (rien ne s'empile si on la repose)."""
    widget.setToolTip(tt(text))
    courant = widget.styleSheet() or ""
    if TOOLTIP_QSS not in courant:
        widget.setStyleSheet(courant + TOOLTIP_QSS)



_ETAT = {"couleurs": None}


def couleurs():
    """Couleurs du thème en cours (calculées d'après la palette de l'application)."""
    if _ETAT["couleurs"] is None:
        _ETAT["couleurs"] = theme_colors(QApplication.instance().palette())
    return _ETAT["couleurs"]


def couleur(nom):
    """Couleur de texte lisible sur le fond du thème : « ok » (vert), « erreur » (rouge), « info » (bleu), « attention » (orange),
    « muet » (gris discret). Remplace les #888, #2e7d32… écrits en dur, illisibles en thème sombre."""
    try:
        c = couleurs()
    except Exception:                                    # noqa: BLE001
        c = {"dark": False, "muted": "#7f8489", "accent": "#3daee9"}
    sombre = c["dark"]
    return {"ok": "#5fd38a" if sombre else "#1e7a3c", "erreur": "#f2788a" if sombre else "#c0392b",
            "info": "#6cb6ff" if sombre else "#2a6db0", "attention": "#f0b24a" if sombre else "#9a6a00",
            "muet": c["muted"]}[nom]


def encart(genre):
    """Style d'un encart coloré (fond teinté + texte de la même teinte), lisible en clair comme en sombre.
    genre : « info », « ok », « erreur » ou « attention »."""
    c = couleurs()
    texte = couleur(genre)
    fond = _mix(QColor(c["bg"]), QColor(texte), 0.16 if c["dark"] else 0.12).name()
    return "background-color: %s; color: %s; padding: 8px 10px; border-radius: 8px;" % (fond, texte)


def appliquer_style(app):
    """(Re)calcule les couleurs d'après la palette actuelle et pose la feuille de style sur toute l'application."""
    _ETAT["couleurs"] = theme_colors(app.palette())
    app.setStyleSheet(build_style(_ETAT["couleurs"]))


class _Suivi(QObject):
    """Garde le style à jour quand le thème de Plasma change pendant que la fenêtre est ouverte (fenêtre laissée des heures),
    et fait de chaque bouton par défaut d'une boîte de dialogue le bouton principal (bleu plein)."""
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        app.installEventFilter(self)

    def eventFilter(self, obj, ev):                      # noqa: N802
        t = ev.type()
        if t == QEvent.Type.ApplicationPaletteChange:
            try:
                nouveau = theme_colors(self.app.palette())
                if nouveau != _ETAT["couleurs"]:         # rien n'a changé : pas de boucle
                    appliquer_style(self.app)
            except Exception:                            # noqa: BLE001
                pass
        elif t == QEvent.Type.Show and isinstance(obj, QDialog) and not isinstance(obj, (QMessageBox, QFileDialog)):
            try:                                         # jamais d'erreur dans un filtre d'événements : elle fermerait le programme
                boutons = obj.findChildren(QPushButton)
                if not any(b.objectName() == "primary" for b in boutons):
                    for b in boutons:
                        if b.isDefault() and not b.objectName():
                            b.setObjectName("primary")
                            b.style().unpolish(b)
                            b.style().polish(b)
                            break
            except Exception:                            # noqa: BLE001
                pass
        return False


def demarrer(app):
    """Thème mémorisé (Automatique par défaut) + style commun sur toute l'application."""
    apply_theme_mode(app, load_theme_mode())
    appliquer_style(app)
    app._suivi_style = _Suivi(app)


def selecteur_theme(parent=None):
    """Liste « Automatique / Clair / Sombre » : applique le choix tout de suite et le mémorise (réglage commun à tous les outils)."""
    liste = QComboBox(parent)
    for cle, nom in THEME_MODES:
        liste.addItem(nom, cle)
    liste.setCurrentIndex([k for k, _ in THEME_MODES].index(load_theme_mode()))

    def change(_):
        mode = liste.currentData()
        save_theme_mode(mode)
        app = QApplication.instance()
        apply_theme_mode(app, mode)
        appliquer_style(app)
    liste.currentIndexChanged.connect(change)
    return liste


def logo_boite(app):
    """Logo « Boîte à outils Dolphin » sur la fenêtre et dans la barre des tâches (icône et fichier .desktop posés par
    l'installation), puis thème et style communs. Un élément en moins ne bloque jamais l'outil."""
    try:
        app.setDesktopFileName("dolphin-scripts-installer")
        ico = os.path.expanduser("~/.local/share/icons/dolphin-scripts-installer.png")
        if os.path.isfile(ico):
            app.setWindowIcon(QIcon(ico))
    except Exception:                                   # noqa: BLE001
        pass
    try:
        demarrer(app)
    except Exception:                                   # noqa: BLE001
        pass
