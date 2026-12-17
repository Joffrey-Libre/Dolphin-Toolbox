"""Petites fonctions utiles (info-bulles, attente, appel en arrière-plan), boîtes de saisie, thème clair/sombre, feuille de style, icônes.

Module de l'éditeur de PDF (Boîte à outils Dolphin), extrait de pdf_page_picker.py : le code est identique."""
import sys
import os
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:                                  # traduction (anglais) : sans effet en français
    import i18n
    i18n.installer()
except ImportError:
    pass
try:
    import pdf_compress          # niveaux de compression (module partagé)
except ImportError:
    pdf_compress = None
try:
    import pdf_finish            # numéros, filigrane, mot de passe (module de l'éditeur)
except ImportError:
    pdf_finish = None            # sans lui, les boutons Finitions / Sécurité n'apparaissent pas
try:
    import pdf_ai                # masquage automatique (motifs fixes + assistant IA local facultatif)
except ImportError:
    pdf_ai = None                # sans lui, le bouton « Masquage auto » n'apparaît pas
try:
    import scan_tools            # options annoncées par le scanner, noms lisibles, profils
except ImportError:
    scan_tools = None
try:
    import pdf_print              # volet d'impression : imprimantes lisibles, recto-verso, couleurs, adresse de l'imprimante
except ImportError:
    pdf_print = None
try:
    import printer_calibration    # étalonnage de l'imprimante (mire, lecture du scan, courbes)
except ImportError:
    printer_calibration = None
try:
    import pdf_ai_review         # relecture de l'OCR et traduction par l'assistant IA (boutons visibles seulement si l'assistant est actif)
except ImportError:
    pdf_ai_review = None
try:
    import pdf_forms_ui          # remplir un formulaire (cerfa…) : fenêtre + moteur
except ImportError:
    pdf_forms_ui = None          # sans lui, le bouton Formulaire n'apparaît pas


try:
    from PyQt6.QtWidgets import (
        QApplication, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QCheckBox, QProgressDialog, QComboBox, QInputDialog,
        QDialogButtonBox, QPlainTextEdit, QLineEdit, QSpinBox
    )
    from PyQt6.QtCore import Qt, QObject, QEvent, QEventLoop, QTimer, QByteArray, QPointF
    from PyQt6.QtGui import QPixmap, QPainter, QIcon, QColor, QPalette, QPen
    from PyQt6.QtGui import QFontDatabase
except ImportError:
    print("ERREUR: python3-pyqt6 n'est pas installé.", file=sys.stderr)
    print(__import__("projet").CONSEIL_PYQT, file=sys.stderr)
    sys.exit(2)
import projet                # Boîte à outils ou éditeur seul (AppImage) : textes propres à chacun

try:
    from PyQt6.QtSvg import QSvgRenderer
    HAS_SVG = True
except ImportError:      # icônes alors prises dans le thème d'icônes du système
    HAS_SVG = False



def tt(text):
    """Enveloppe le texte d'une info-bulle en HTML avec une largeur
    maximale, pour obtenir un rectangle compact plutôt qu'une longue
    ligne qui s'étire sur tout l'écran."""
    # « max-width » n'est pas pris en compte par les info-bulles Qt : seul un tableau de largeur fixe les garde compactes.
    return f'<table width="300"><tr><td>{text}</td></tr></table>'


TOOLTIP_QSS = (
    "QToolTip { background-color: #fff9c4; color: #333333; "
    "border: 1px solid #d4c430; padding: 5px; border-radius: 4px; }"
)


def set_tooltip(widget, text):
    """Pose une info-bulle avec fond jaune bien visible - le style
    global QToolTip ne s'applique pas toujours de façon fiable aux
    info-bulles de widgets profondément imbriqués sur certains
    systèmes, donc on le force directement sur chaque widget plutôt
    que de compter uniquement sur l'héritage. Idempotent : un widget
    dont l'info-bulle est reposée plusieurs fois (ex: à chaque
    rafraîchissement de la grille) ne voit pas son style s'empiler à
    l'infini au fil des appels."""
    widget.setToolTip(tt(text))
    current = widget.styleSheet() or ""
    if TOOLTIP_QSS not in current:
        widget.setStyleSheet(current + TOOLTIP_QSS)


def pump_events(ms=150):
    """Laisse vraiment s'écouler un peu de temps (pas juste quelques
    itérations de la boucle d'événements) en gardant celle-ci active -
    nécessaire sous Wayland, où l'affichage effectif d'une fenêtre
    fraîchement montrée (.show()) peut demander un vrai délai, pas
    seulement quelques passages de processEvents() sans temps écoulé,
    avant de lancer un traitement bloquant qui suit."""
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def make_font_combo(detected=None, current=None, light=False, estimated=False, near=()):
    """Liste de polices : celle d'origine détectée (si connue), Arial, Times, puis toutes
    les polices installées. Chaque entrée porte sa valeur : famille (str), True (Times), False (Arial)."""
    combo = QComboBox()
    combo.setMaxVisibleItems(18)
    if detected:
        combo.addItem((f"Police estimée (d'après l'image) : {detected}" if estimated
                       else f"Police d'origine : {detected}" + (" (fine)" if light else "")), detected)
    for fam in near or ():
        combo.addItem(f"≈ Proche : {fam}", fam)
    if near:
        combo.insertSeparator(combo.count())
    combo.addItem("Arial (police simple)", False)
    combo.addItem("Times (à petits traits)", True)
    combo.insertSeparator(combo.count())
    for fam in QFontDatabase.families():
        if fam and not fam.startswith("."):
            combo.addItem(fam, fam)
    for i in range(combo.count()):
        if combo.itemData(i) == current and isinstance(combo.itemData(i), type(current)):
            combo.setCurrentIndex(i)
            break
    set_tooltip(combo, "Police du texte écrit. « Police d'origine » reprend celle du document quand elle est reconnue ; "
                       "sinon choisissez l'une des polices de votre ordinateur (l'aperçu montre le résultat).")
    return combo


class _BadgeFilter(QObject):
    """Garde la pastille « i » collée en haut à droite de l'icône de son bouton."""
    def __init__(self, btn, badge):
        """Pose la pastille et suit les changements de taille du bouton."""
        super().__init__(btn)
        self.btn, self.badge = btn, badge
        btn.installEventFilter(self)
        self._place()

    def _place(self):
        # Doit rester entièrement DANS le bouton : un enfant qui dépasse est rogné
        # et ne reçoit plus la souris (pas d'info-bulle).
        """Place la pastille en haut à droite de l'icône, sans jamais dépasser du bouton."""
        x = min(self.btn.width() // 2 + 6, self.btn.width() - self.badge.width() - 1)
        self.badge.move(max(0, x), 1)
        self.badge.raise_()

    def eventFilter(self, obj, event):
        """Replace la pastille quand le bouton change de taille ou s'affiche."""
        if event.type() in (QEvent.Type.Resize, QEvent.Type.Show):
            self._place()
        return False


def add_info_badge(btn, tooltip):
    """Petit « i » rouge cerclé sur un bouton : attire l'attention sur son info-bulle."""
    badge = QLabel("i", btn)
    badge.setObjectName("infoBadge")
    badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
    badge.setFixedSize(22, 22)
    # Règle limitée au badge (sélecteur #infoBadge) : sinon l'info-bulle héritait
    # du rouge / gras / italique et s'affichait en caractères baveux.
    badge.setStyleSheet(
        "QLabel#infoBadge { background: white; color: #d32f2f; border: 2px solid #d32f2f;"
        " border-radius: 11px; font-weight: bold; font-size: 14px; font-family: 'DejaVu Sans', sans-serif; }")
    set_tooltip(badge, tooltip)
    btn._info_badge = _BadgeFilter(btn, badge)
    badge.show()
    return badge


def _sized(dlg, width=440):
    """Donne à une boîte de saisie une largeur minimale, et une taille qui affiche tout son contenu."""
    dlg.setMinimumWidth(width)
    dlg.resize(max(width, dlg.sizeHint().width()), dlg.sizeHint().height())
    return dlg


def lanceur_antidote():
    """Chemin du programme Antidote installé sur le PC (ou None)."""
    import shutil
    for nom in ("antidote", "Antidote", "antidote11", "antidote10", "AgentAntidote"):
        p = shutil.which(nom)
        if p:
            return p
    return None


def corriger_avec_antidote(ed):
    """Copie le texte (ou la sélection) dans le presse-papiers puis ouvre Antidote : on y colle, on corrige,
    on recopie, et on colle le résultat ici."""
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtGui import QDesktopServices
    from PyQt6.QtCore import QUrl
    if isinstance(ed, QPlainTextEdit):
        texte = ed.textCursor().selectedText().replace("\u2029", "\n") or ed.toPlainText()
    else:
        texte = ed.selectedText() or ed.text()
    QApplication.clipboard().setText(texte)
    prog = lanceur_antidote()
    if prog:
        import subprocess
        try:
            subprocess.Popen([prog], start_new_session=True)
            return "local"
        except OSError:
            pass
    QDesktopServices.openUrl(QUrl("https://web.antidote.info/"))
    return "web"


def ajouter_antidote(ed):
    """Ajoute « Corriger avec Antidote » au clic droit d'une zone de saisie."""
    ed.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)

    def menu(pos):
        m = ed.createStandardContextMenu()
        m.addSeparator()
        act = m.addAction("Corriger avec Antidote")
        act.setToolTip("Copie le texte, puis ouvre Antidote : collez-y le texte (Ctrl+V), corrigez, recopiez, et collez ici.")
        act.triggered.connect(lambda: corriger_avec_antidote(ed))
        m.exec(ed.mapToGlobal(pos))
    ed.customContextMenuRequested.connect(menu)


def ask_text(parent, title, label, text="", multiline=False, width=440):
    """Boîte de saisie toujours assez large pour afficher titre et texte en entier."""
    dlg = QInputDialog(parent)
    dlg.setWindowTitle(title)
    dlg.setLabelText(label)
    dlg.setInputMode(QInputDialog.InputMode.TextInput)
    dlg.setOption(QInputDialog.InputDialogOption.UsePlainTextEditForTextInput, multiline)
    dlg.setTextValue(text)
    if multiline:
        width = max(width, 640)
        dlg.setMinimumHeight(260)
    _sized(dlg, width)
    if multiline:
        # Retour à la ligne automatique : tout le texte reste visible sans défiler.
        for ed in dlg.findChildren(QPlainTextEdit):
            ed.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        dlg.resize(max(width, dlg.width()), max(260, dlg.height()))
    for ed in dlg.findChildren(QPlainTextEdit) + dlg.findChildren(QLineEdit):
        ajouter_antidote(ed)
    ok = dlg.exec() == QDialog.DialogCode.Accepted
    return dlg.textValue(), ok


def ask_edit_text(parent, a, on_change, on_size=None):
    """Boîte de modification d'un texte déjà posé : texte (retour à la ligne automatique),
    gras, police à petits traits. on_change(texte, gras, serif) est appelé à chaque
    changement pour montrer le résultat tout de suite sur la page."""
    dlg = QDialog(parent)
    dlg.setWindowTitle("Modifier le texte" if a["type"] == "text" else "Modifier le tampon")
    dlg.setMinimumWidth(640)
    lay = QVBoxLayout(dlg)
    lay.addWidget(QLabel("Texte :"))
    edit = QPlainTextEdit()
    edit.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
    edit.setPlainText(a["text"])
    edit.setMinimumHeight(140)
    ajouter_antidote(edit)
    lay.addWidget(edit)
    bold = QCheckBox("Gras")
    bold.setChecked(bool(a.get("bold")) or a["type"] == "stamp")
    if a["type"] == "stamp":
        bold.setEnabled(False)
        set_tooltip(bold, "Les tampons sont toujours en gras.")
    else:
        set_tooltip(bold, "Met le texte en gras, ou retire le gras.")
    lay.addWidget(bold)
    frow = QHBoxLayout()
    frow.addWidget(QLabel("Police :"))
    serif = make_font_combo(None, a.get("family") or bool(a.get("serif")))
    frow.addWidget(serif, 1)
    lay.addLayout(frow)
    srow = QHBoxLayout()
    srow.addWidget(QLabel("Taille de la police :"))
    size = QSpinBox()
    size.setRange(1, 150)
    size.setValue(int(round(a.get("size", 14))))
    set_tooltip(size, "Taille du texte (même échelle que le curseur Taille du panneau). Le résultat se voit tout de suite sur la page.")
    srow.addWidget(size)
    srow.addStretch(1)
    lay.addLayout(srow)
    if on_size is not None:
        size.valueChanged.connect(on_size)
    lay.addWidget(QLabel("La couleur se règle dans le panneau, texte sélectionné."))
    box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
    box.accepted.connect(dlg.accept)
    box.rejected.connect(dlg.reject)
    lay.addWidget(box)

    def changed(*_):
        on_change(edit.toPlainText(), bold.isChecked(), serif.currentData())

    edit.textChanged.connect(changed)
    bold.toggled.connect(changed)
    serif.currentIndexChanged.connect(changed)
    edit.setFocus()
    edit.selectAll()
    if dlg.exec() != QDialog.DialogCode.Accepted:
        return None
    return edit.toPlainText(), bold.isChecked(), serif.currentData()


def ask_int(parent, title, label, value, lo, hi, width=380):
    """Demande un nombre entier entre lo et hi. Renvoie (valeur, validé ?)."""
    dlg = QInputDialog(parent)
    dlg.setWindowTitle(title)
    dlg.setLabelText(label)
    dlg.setInputMode(QInputDialog.InputMode.IntInput)
    dlg.setIntRange(lo, hi)
    dlg.setIntValue(value)
    _sized(dlg, width)
    ok = dlg.exec() == QDialog.DialogCode.Accepted
    return dlg.intValue(), ok


def bg_call(func, *args, _tick=None, **kwargs):
    """Exécute func dans un fil secondaire pendant que la boucle d'événements
    de Qt continue de tourner : la fenêtre reste vivante (elle se repeint, ne
    passe plus en « ne répond pas ») pendant une commande externe longue.
    Renvoie le résultat de func, ou relève son exception."""
    import threading
    box = {}

    def runner():
        try:
            box["r"] = func(*args, **kwargs)
        except BaseException as exc:    # noqa: BLE001 - relevée plus bas, dans le fil principal
            box["e"] = exc

    t = threading.Thread(target=runner, daemon=True)
    t.start()
    loop = QEventLoop()
    timer = QTimer()
    timer.setInterval(40)
    def _poll():
        if _tick is not None:
            _tick()
        if not t.is_alive():
            loop.quit()
    timer.timeout.connect(_poll)
    timer.start()
    if t.is_alive():
        loop.exec()
    timer.stop()
    t.join()
    if "e" in box:
        raise box["e"]
    return box.get("r")


def _tr_busy(texte):
    """Texte d'attente traduit (le constructeur de QProgressDialog n'est pas intercepté par la traduction automatique)."""
    try:
        import i18n
        return i18n.tr_msg(texte) if hasattr(i18n, "tr_msg") else i18n.tr(texte)
    except ImportError:
        return texte


class Busy:
    """Fenêtre « Merci de patienter » unique, dont le texte change selon
    l'étape ; fermée avant toute boîte de dialogue, puis ré-affichée au besoin.
    Deux modes : barre qui défile (show) ou vraie barre de progression 0-100 %
    (stage) : chaque étape occupe une tranche de la barre ; dans sa tranche, la
    barre suit l'avancement réel quand l'outil le donne (`real` de 0 à 1), sinon
    elle avance doucement sans jamais atteindre la fin de la tranche avant que
    l'étape soit réellement terminée."""
    BAR_QSS = (
        "QProgressBar{border:0;border-radius:6px;background:palette(midlight);"
        "min-height:12px;max-height:12px;text-align:center;font-size:9px;}"
        "QProgressBar::chunk{border-radius:6px;background:palette(highlight);}")

    def __init__(self, parent):
        self.parent = parent
        self.dlg = None
        self.determinate = False
        self.val = 0.0
        self.start = 0.0
        self.end = 100.0
        self.real = None
        self.title = "Créer le PDF"

    def _make(self, text, determinate):
        """Crée la fenêtre d'attente : barre qui défile, ou barre 0-100 % (determinate)."""
        d = QProgressDialog(_tr_busy(text), None, 0, 100 if determinate else 0, self.parent)
        d.setWindowTitle(self.title)
        d.setWindowModality(Qt.WindowModality.NonModal)
        d.setCancelButton(None)
        d.setMinimumDuration(0)
        d.setAutoClose(False)
        d.setAutoReset(False)
        d.setMinimumWidth(420)
        d.setStyleSheet(self.BAR_QSS)
        self.dlg = d
        self.determinate = determinate
        d.show()

    def show(self, text):
        """Affiche (ou met à jour) la fenêtre avec une barre qui défile."""
        if self.dlg is None:
            self._make(text, False)
        else:
            self.dlg.setLabelText(text)
        pump_events(60)

    def stage(self, text, start, end):
        """Nouvelle étape : occupe la tranche [start, end] (en %) de la barre."""
        if self.dlg is None or not self.determinate:
            self.hide()
            self._make(text, True)
        else:
            self.dlg.setLabelText(text)
        self.start = max(float(start), self.val)   # la barre ne recule jamais
        self.end = max(float(end), self.start + 1)
        self.real = None
        self.val = self.start
        self.dlg.setValue(int(self.val))
        pump_events(60)

    def tick(self):
        """Fait avancer la barre doucement (appelé régulièrement pendant une attente)."""
        if self.dlg is None or not self.determinate:
            return
        if self.real is not None:
            target = self.start + min(max(self.real, 0.0), 1.0) * (self.end - self.start)
            target = min(target, self.end - 0.5)
            self.val += (target - self.val) * 0.35
        else:
            self.val += (self.end - 1 - self.val) * 0.012
        self.dlg.setValue(int(self.val))

    def call(self, func, *args, **kwargs):
        """bg_call qui fait avancer la barre pendant l'attente."""
        return bg_call(func, *args, _tick=self.tick, **kwargs)

    def hide(self):
        """Ferme la fenêtre d'attente."""
        if self.dlg is not None:
            self.dlg.close()
            self.dlg = None


# ────────────────────────────────────────────────────────────────────────
# Thème : clair ou sombre, dans le style maison (Fusion), identique sur toutes les distributions. Au premier
# lancement, on prend celui que le système annonce (clair/sombre) ; ensuite le choix de la personne est gardé.
# Toutes les couleurs de la feuille de style sont DÉDUITES de la palette : plus aucune couleur de fond codée en dur.
# ────────────────────────────────────────────────────────────────────────
THEME_FILE = os.path.expanduser("~/.config/dolphin-scripts/pdf_editor_theme.txt")
# Boîte à outils (KDE) : « Automatique » garde exactement le style et la palette de KDE ; l'AppImage n'a que clair / sombre.
THEME_MODES = ((() if projet.APPIMAGE else (("auto", "Automatique (thème KDE)"),)) +
               (("light", "Clair"), ("dark", "Sombre")))


def fin_du_lancement(app):
    """Curseur « en cours de lancement » de KDE : il s'arrête quand Plasma reconnaît la fenêtre du programme lancé.
    La première vraie fenêtre affichée (choix de départ, progression ou éditeur) demande donc tout de suite à être
    activée : sous Wayland, Qt présente alors le jeton de lancement reçu de Plasma, qui arrête aussitôt le curseur
    au lieu d'attendre la fin de son délai. Une seule fois, puis le filtre se retire."""
    from PyQt6.QtWidgets import QWidget

    class _Premiere(QObject):
        def eventFilter(self, obj, ev):
            if ev.type() == QEvent.Type.Show and isinstance(obj, QWidget) and obj.isWindow() \
                    and obj.windowType() in (Qt.WindowType.Window, Qt.WindowType.Dialog):
                app.removeEventFilter(self)
                QTimer.singleShot(0, obj.activateWindow)
            return False

    filtre = _Premiere(app)
    app.installEventFilter(filtre)
    return filtre


def erreur_ignoree():
    """Dans un « except » où l'éditeur continue volontairement : note l'erreur dans le journal détaillé (mode
    « Enregistrer plus de détails » seulement). Sans effet sinon, et jamais d'exception."""
    try:
        import signalement
        signalement.noter_erreur_ignoree()
    except Exception:                                         # noqa: BLE001
        pass


def theme_du_systeme():
    """« dark » si le système annonce un thème sombre, sinon « light » (réponse inconnue comprise)."""
    try:
        app = QApplication.instance()
        if app is not None and app.styleHints().colorScheme() == Qt.ColorScheme.Dark:
            return "dark"
    except Exception:
        pass
    return "light"


def load_theme_mode():
    """Thème mémorisé. Boîte à outils : « auto » (par défaut), « light » ou « dark ».
    AppImage : « light » ou « dark » ; sans choix mémorisé (ou ancien choix « auto »), celui du système."""
    permis = tuple(k for k, _l in THEME_MODES)
    defaut = permis[0] if not projet.APPIMAGE else None
    try:
        with open(THEME_FILE, encoding="utf-8") as fh:
            value = fh.read().strip()
    except OSError:
        return defaut or theme_du_systeme()
    return value if value in permis else (defaut or theme_du_systeme())


def save_theme_mode(mode):
    """Mémorise le thème choisi (échec silencieux : rien de grave)."""
    try:
        os.makedirs(os.path.dirname(THEME_FILE), exist_ok=True)
        with open(THEME_FILE, "w", encoding="utf-8") as fh:
            fh.write(mode + "\n")
    except OSError:
        pass   # pas grave : le choix ne sera juste pas mémorisé


def _forced_palette(dark):
    """Palette claire ou sombre (style Fusion)."""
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


_SYSTEM_LOOK = {"palette": None, "style": None}


def apply_theme_mode(app, mode):
    """« auto » (Boîte à outils) : on garde exactement le style et la palette de KDE ;
    sinon style Fusion + palette claire ou sombre (toute valeur autre que « dark » donne le clair)."""
    if _SYSTEM_LOOK["palette"] is None:
        _SYSTEM_LOOK["palette"] = QPalette(app.palette())
        _SYSTEM_LOOK["style"] = app.style().objectName()
    if mode == "auto" and not projet.APPIMAGE:
        if _SYSTEM_LOOK["style"] and app.style().objectName() != _SYSTEM_LOOK["style"]:
            app.setStyle(_SYSTEM_LOOK["style"])
        app.setPalette(_SYSTEM_LOOK["palette"])
        return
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


def with_page_border(pixmap):
    """Fine bordure grise autour d'une miniature de page : sans elle, une
    page blanche se confond avec un fond clair."""
    out = QPixmap(pixmap)
    painter = QPainter(out)
    pen = QPen(QColor(0, 0, 0, 55))
    pen.setWidth(1)
    painter.setPen(pen)
    painter.drawRect(0, 0, out.width() - 1, out.height() - 1)
    painter.end()
    return out


_STYLE_TEMPLATE = """
QToolTip { background-color: #fff9c4; color: #333333; border: 1px solid #d4c430;
           padding: 5px; border-radius: 4px; }
QDialog { background-color: @bg@; color: @fg@; }
QLabel { color: @fg@; }
QLabel#header { font-size: 16px; font-weight: 600; padding: 2px 0; }
QLabel#subheader { color: @muted@; font-size: 12px; }
QLabel#panelTitle { font-size: 14px; font-weight: 600; }
QLabel#statusText { color: @muted@; font-size: 12px; }
QFrame#toolbar { background-color: @panel@; border: 1px solid @line@; border-radius: 12px; }
QFrame#toolSep { background-color: @line@; border: none; }
QFrame#statusBar { border-top: 1px solid @line@; }
QFrame#pageCard { background-color: @card@; border: 2px solid @line@; border-radius: 12px; }
QFrame#pageCardChecked { background-color: @card@; border: 2px solid @accent@; border-radius: 12px; }
QFrame#pageCard[inOrderSelection="true"],
QFrame#pageCardChecked[inOrderSelection="true"] { border: 3px solid #e05555; }
QLabel#pageNumber { color: @muted@; font-size: 12px; font-weight: 600; }
QFrame#pageCardChecked QLabel#pageNumber { color: @fg@; }
QLabel#movedBadge, QLabel#modifiedBadge { color: white; font-weight: 600; font-size: 11px;
                                          border-radius: 10px; }
QLabel#movedBadge { background-color: #e05555; }
QLabel#modifiedBadge { background-color: #f39c1f; }
QLabel#thumb { background-color: @grid_bg@; border-radius: 8px; }
QLabel#thumbMissing { color: #a94442; border: 1px dashed #a94442; padding: 8px; }
QScrollArea#gridScroll, QWidget#gridContainer { background-color: @grid_bg@; border: none; }
QScrollArea#gridScroll { border-radius: 10px; }
QListWidget { background-color: @card@; border: 1px solid @line@; border-radius: 10px;
              padding: 4px; outline: 0; color: @fg@; }
QListWidget::item { border-radius: 8px; padding: 3px; }
QListWidget::item:hover:!selected { background-color: @hover@; }
QListWidget::item:selected { background-color: @accent@; color: @accent_fg@; }
QCheckBox { color: @fg@; spacing: 8px; }
QCheckBox::indicator { width: 18px; height: 18px; border: 2px solid @muted@;
                       border-radius: 6px; background-color: @card@; }
QCheckBox::indicator:hover { border-color: @accent@; }
QCheckBox::indicator:checked { border-color: @accent@; background-color: @accent@;
                               image: url(@check@); }
QComboBox { background-color: @card@; border: 1px solid @line@; border-radius: 8px;
            padding: 5px 10px; color: @fg@; }
QComboBox:hover { border-color: @accent@; }
QComboBox::drop-down { subcontrol-origin: padding; subcontrol-position: center right;
                       width: 24px; border: none; }
QComboBox::down-arrow { image: url(@chevron@); width: 12px; height: 12px; }
QComboBox QAbstractItemView { background-color: @card@; color: @fg@;
    selection-background-color: @accent@; selection-color: @accent_fg@; border: 1px solid @line@; }
QPushButton { background-color: @card@; border: 1px solid @line@; border-radius: 8px;
              padding: 6px 14px; color: @fg@; }
QPushButton:hover { background-color: @hover@; }
QPushButton:disabled { color: @muted@; }
QPushButton#primary { background-color: @accent@; color: @accent_fg@; font-weight: 600; border: none; }
QPushButton#primary:hover { background-color: @accent_hover@; }
QPushButton#primary:disabled { background-color: @line@; color: @muted@; }
QPushButton#dangerButton { background-color: transparent; color: @danger@; border: 1px solid @danger@; }
QPushButton#dangerButton:hover { background-color: @danger@; color: @accent_fg@; }
QPushButton#importButton { background-color: @accent@; color: @accent_fg@; font-weight: 600;
                           border: none; padding: 8px 16px; }
QPushButton#importButton:hover { background-color: @accent_hover@; }
QPushButton#utilityButton { background-color: @card@; color: @fg@; border: 1px solid @line@; }
QPushButton#utilityButton:hover { background-color: @hover@; }
QPushButton#arrowButton { min-width: 34px; font-weight: 600; }
QPushButton#arrowButton:pressed { background-color: @hover@; border: 1px solid @accent@; }
QSplitter::handle { background: transparent; border-radius: 3px; }
QSplitter::handle:hover { background-color: @line@; }
QPushButton#tab { background-color: transparent; color: @muted@; border: 1px solid @line@;
                  border-radius: 14px; padding: 4px 16px; font-weight: 600; }
QPushButton#tab:hover { background-color: @hover@; }
QPushButton#tab:checked { background-color: @accent@; color: @accent_fg@; border-color: @accent@; }
QToolButton#tool, QToolButton#toolDanger, QToolButton#toolPrimary {
    background-color: transparent; border: none; border-radius: 9px;
    padding: 6px 4px 4px 4px; color: @fg@; font-size: 12px; }
QToolButton#tool:hover, QToolButton#toolDanger:hover { background-color: @hover@; }
QToolButton#tool:checked { background-color: @hover@; border: 2px solid @accent@; }
QToolButton#tool:pressed, QToolButton#toolDanger:pressed { background-color: @line@; }
QToolButton#tool:disabled, QToolButton#toolDanger:disabled { color: @muted@; }
QToolButton#toolDanger { color: @danger@; }
QToolButton#toolPrimary { background-color: @accent@; color: @accent_fg@; font-weight: 600; }
QToolButton#toolPrimary:hover { background-color: @accent_hover@; }
QToolButton#toolPrimary:disabled { background-color: @line@; color: @muted@; }
"""


def build_style(colors):
    """Feuille de style complète : le modèle _STYLE_TEMPLATE avec les couleurs du thème."""
    text = _STYLE_TEMPLATE.replace("@check@", _check_icon_path())
    text = text.replace("@chevron@", _chevron_icon_path(colors.get("fg", "#232629")))
    for key, value in colors.items():
        if isinstance(value, str):
            text = text.replace(f"@{key}@", value)
    return text


_CURRENT = {"style": "", "colors": None}


def refresh_current_style():
    """Recalcule la feuille de style d'après la palette actuelle de
    l'application ; renvoie le texte (à poser sur la fenêtre)."""
    colors = theme_colors(QApplication.instance().palette())
    _CURRENT["colors"] = colors
    _CURRENT["style"] = build_style(colors)
    return _CURRENT["style"]


def current_style():
    """Feuille de style en cours (calculée au premier appel)."""
    return _CURRENT["style"] or refresh_current_style()


# ─── Icônes de la barre d'outils (traits fins, teintés selon le thème) ───
ICON_SVGS = {
    "new": '<path d="M7 3h7l4 4v14H7z"/><path d="M14 3v4h4"/>',
    "add": '<path d="M12 5v14M5 12h14"/>',
    "scan": '<path d="M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3"/><path d="M4 12h16"/>',
    "merge": '<rect x="4" y="3" width="9" height="12" rx="1.5"/><rect x="11" y="9" width="9" height="12" rx="1.5"/>',
    "all": '<rect x="4" y="4" width="16" height="16" rx="3"/><path d="M8 12l3 3 5-6"/>',
    "none": '<rect x="4" y="4" width="16" height="16" rx="3"/>',
    "del": '<path d="M5 7h14M10 7V4h4v3M7 7l1 13h8l1-13"/>',
    "pdf": '<path d="M7 3h7l4 4v14H7z"/><path d="M14 3v4h4M10 14h5M10 17h5"/>',
    "magic": '<path d="M5 19L15 9"/><path d="M14 4v3M12.5 5.5h3M19 10v3M17.5 11.5h3M8 4v2M7 5h2"/>',
    "select": '<path d="M5 3l14 8-6 1.5L10 19z"/>',
    "highlight": '<path d="M4 20h6M14 4l6 6-8 8-6-6z"/><path d="M7 17l-2 3"/>',
    "pen": '<path d="M4 20l1-4L17 4l3 3L8 19z"/><path d="M14 7l3 3"/>',
    "text": '<path d="M5 6V4h14v2M12 4v16M9 20h6"/>',
    "mark": '<rect x="4" y="4" width="16" height="16" rx="2"/><path d="M8 12.5l3 3 5-7"/>',
    "arrow": '<path d="M5 19L19 5M10 5h9v9"/>',
    "line": '<path d="M4 18L20 6"/>',
    "rect": '<rect x="4" y="6" width="16" height="12" rx="1"/>',
    "ellipse": '<ellipse cx="12" cy="12" rx="8" ry="6"/>',
    "table": '<rect x="4" y="5" width="16" height="14" rx="1"/><path d="M4 10h16M4 14.5h16M10 5v14M15 5v14"/>',
    "paper": '<path d="M7 3h7l4 4v14H7z"/><path d="M14 3v4h4"/><path d="M9.5 15.5l3.5-3.5M9.5 18.5l6-6"/>',
    "copyzone": '<rect x="4" y="4" width="10" height="10" rx="1" stroke-dasharray="2.5 2"/><rect x="10" y="10" width="10" height="10" rx="1"/>',
    "paste": '<rect x="5" y="5" width="14" height="16" rx="2"/><path d="M9 5V3h6v2"/><path d="M9 12h6M9 16h4"/>',
    "image": '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="10" r="1.6"/><path d="M21 16l-5-5-8 8"/>',
    "sign": '<path d="M3 17c3-6 5-9 6-6s-3 8 0 6 3-5 5-4 0 4 3 2M3 21h18"/>',
    "stamp": '<rect x="5" y="13" width="14" height="6" rx="1"/><path d="M9 13c0-4 1-4 1-6a2 2 0 1 1 4 0c0 2 1 2 1 6M5 21h14"/>',
    "redact": '<rect x="4" y="8" width="16" height="8" rx="1" fill="currentColor"/>',
    "fix": '<path d="M4 6V4h10v2M9 4v10M6.5 14h5"/><path d="M13 20l1-3 6-6 2 2-6 6z"/>',
    "view": '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    "finish": '<path d="M7 3h7l4 4v14H7z"/><path d="M14 3v4h4"/><path d="M10 12h5M10 15h5M10 18h3"/>',
    "lock": '<rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
    "form": '<path d="M7 3h7l4 4v14H7z"/><path d="M14 3v4h4"/><rect x="9.5" y="10.5" width="3" height="3"/><path d="M14.5 12h1.5M9.5 17h6"/>',
    "mail": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/>',
    "odt": '<path d="M7 3h7l4 4v14H7z"/><path d="M14 3v4h4"/><path d="M9.5 11l1.2 6 1.3-4 1.3 4 1.2-6"/>',
    "ai": '<path d="M9 3l1.6 4.4L15 9l-4.4 1.6L9 15l-1.6-4.4L3 9l4.4-1.6z" fill="currentColor"/><path d="M18 14l.9 2.1L21 17l-2.1.9L18 20l-.9-2.1L15 17l2.1-.9z" fill="currentColor"/>',
    "automask": '<rect x="3" y="9" width="12" height="7" rx="1" fill="currentColor"/><path d="M19 3l1 3 3 1-3 1-1 3-1-3-3-1 3-1z" fill="currentColor"/>',
    "brush": '<path d="M19 3l2 2-8.5 8.5-2-2z"/><path d="M10.5 11.5C7 11 5.5 13.5 5.5 15.5c0 2-1 3-2 4 4 1 9 0 9-4"/>',
    "proof": '<path d="M4 5h11M4 9h7M4 13h5"/><path d="M13 17l3 3 6-7"/>',
    "translate": '<path d="M3 5h9M7.5 3v2M5 5c1 4 3 6 6 8M11 5c-1 4-3 6-7 8"/><path d="M13 21l4-10 4 10M14.5 18h5"/>',
}
ICON_THEME_NAMES = {
    "new": "document-new", "add": "list-add", "scan": "scanner", "merge": "edit-copy",
    "all": "edit-select-all", "none": "edit-select-none", "del": "edit-delete",
    "pdf": "document-save", "view": "view-preview", "magic": "tools-wizard",
    "finish": "format-list-ordered", "lock": "object-locked", "form": "document-edit", "brush": "draw-brush",
    "select": "edit-select", "highlight": "draw-highlight", "pen": "draw-freehand", "text": "draw-text",
    "arrow": "draw-arrow", "line": "draw-line", "rect": "draw-rectangle", "ellipse": "draw-ellipse", "table": "insert-table", "sign": "document-edit-sign", "image": "view-preview", "copyzone": "edit-copy", "paste": "edit-paste", "paper": "color-management",
    "mark": "dialog-ok", "straighten": "transform-rotate", "filters": "adjustlevels", "stamp": "stamp", "redact": "format-fill-color", "fix": "document-edit", "odt": "x-office-document", "mail": "mail-send",
    "ai": "tools-wizard", "automask": "view-hidden", "proof": "tools-check-spelling", "translate": "languages",
}


def tool_icon(name, color_hex, size=28):
    """Icône dessinée (SVG teinté à la couleur du texte du thème) ; à
    défaut de QtSvg, icône du thème d'icônes du système."""
    if HAS_SVG and name in ICON_SVGS:
        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
            f'color="{color_hex}" stroke="{color_hex}" stroke-width="1.7" stroke-linecap="round" '
            f'stroke-linejoin="round">{ICON_SVGS[name]}</svg>'
        )
        renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
        pix = QPixmap(size * 2, size * 2)
        pix.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pix)
        renderer.render(painter)
        painter.end()
        return QIcon(pix)
    return QIcon.fromTheme(ICON_THEME_NAMES.get(name, ""))


APP_VERSION = "0.13.218"
APP_VERSION = projet.VERSION_EDITION or APP_VERSION     # AppImage : sa propre numérotation (0.1.x), donnée par son projet.py
