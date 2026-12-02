"""Visionneuse d'une page de l'éditeur de PDF avancé (Boîte à outils Dolphin).

Double-clic sur une page : voir en grand (zoom, déplacement), passer à la page précédente ou suivante, et
retoucher la page (pivoter, redresser, filtres, luminosité/contraste, rogner, gommer, annoter, corriger le
texte), avec annulation pas à pas. Les retouches sont enregistrées dans la page en quittant la visionneuse.

Ce module a été sorti de pdf_page_picker.py sans changer le code de la classe (version 0.13.72)."""
import sys
import os
import re
import subprocess
import shutil
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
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
    import pymupdf
    HAS_PYMUPDF = True
except ImportError:
    try:
        import fitz as pymupdf      # anciennes versions de PyMuPDF (ex. Ubuntu 24.04 : python3-fitz)
        HAS_PYMUPDF = True
    except ImportError:
        HAS_PYMUPDF = False

try:
    from PyQt6.QtWidgets import (
        QApplication, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QWidget, QGridLayout,
        QCheckBox, QDoubleSpinBox, QFrame, QMessageBox, QFileDialog, QButtonGroup, QComboBox, QToolButton,
        QSizePolicy, QStackedWidget, QSlider, QColorDialog, QDialogButtonBox, QPlainTextEdit, QTextEdit, QLineEdit, QSpinBox, QMenu, QSplitter
    )
    from PyQt6.QtCore import Qt, QTimer, QRect, QSize, QPointF, QRectF
    from PyQt6.QtGui import QPixmap, QTransform, QPainter, QImageReader, QColor, QImage, QPen
    from PyQt6.QtGui import QFontMetricsF
    from PyQt6.QtPrintSupport import QPrinter
except ImportError:
    print("ERREUR: python3-pyqt6 n'est pas installé.", file=sys.stderr)
    print("Relancez install.sh (il installe ce qui manque), ou installez le paquet python3-pyqt6.", file=sys.stderr)
    sys.exit(2)

try:
    from PyQt6.QtSvg import QSvgRenderer
    HAS_SVG = True
except ImportError:      # icônes alors prises dans le thème d'icônes du système
    HAS_SVG = False
# --- parties de l'éditeur déplacées dans des modules (code inchangé) ---
try:
    from i18n import tr
except ImportError:
    def tr(x):
        return x

from pdf_ui import set_tooltip, ask_text, ask_edit_text, bg_call, Busy, theme_colors, _CURRENT, tool_icon, APP_VERSION
from pdf_render import pdf_page_dpi
from pdf_fixtext import (
    fix_words_pdf_many, guess_font_family, _same_text_line, fix_font_runs, fix_words_and_fonts, resolve_pdf_font,
    merge_sparse_words, join_words_in_lines, fix_words_image, fix_sample_colors, human_size, paint_erase, erase_blended, erase_cloned,
    ask_fix_text
)
from pdf_scanclean import clean_fold_region, clean_image
from pdf_annot import (
    DEFAULT_PARAMS, FILTER_CHOICES, params_are_default, render_pipeline, paper_color, ALPHA_TYPES, LINE_STEP, ANNOT_COLORS, HIGHLIGHT_COLORS, HIGHLIGHT_SHAPES,
    ANNOT_DEFAULT_SIZE, ANNOT_DEFAULT_COLOR, image_handles, image_resize, MARK_SHAPES, stamp_items, stamp_text, annot_font, annot_baseline_offset,
    annot_bounds, ROTATABLE, annot_local_point, rotation_handle, annot_rotate_to, snap_line_end, annot_move, paint_annots, table_even, list_signatures, load_signature
)
from pdf_canvas import ImageCanvas
from pdf_dialogs import (
    CropPreview, SignatureDialog, AutoMaskDialog, CleanTrimDialog, StraightenDialog, ImageExportDialog
)




SIDE_MIN_WIDTH, SIDE_MAX_WIDTH, SIDE_DEFAULT_WIDTH = 272, 640, 330
SIDE_WIDTH_FILE = os.path.expanduser("~/.config/dolphin-scripts/viewer_panel_width.txt")


def load_panel_width():
    """Largeur mémorisée du panneau de droite de la visionneuse (entre le minimum et le maximum), ou la largeur par défaut."""
    try:
        with open(SIDE_WIDTH_FILE, encoding="utf-8") as fh:
            return max(SIDE_MIN_WIDTH, min(SIDE_MAX_WIDTH, int(fh.read().strip())))
    except (OSError, ValueError):
        return SIDE_DEFAULT_WIDTH


def save_panel_width(width):
    """Mémorise la largeur du panneau de droite ; échec silencieux (pas critique)."""
    try:
        os.makedirs(os.path.dirname(SIDE_WIDTH_FILE), exist_ok=True)
        with open(SIDE_WIDTH_FILE, "w", encoding="utf-8") as fh:
            fh.write(str(int(width)))
    except OSError:
        pass


def formats_image_lisibles(extensions=False):
    """Formats d'image que cette installation sait lire (PNG, JPG, BMP... selon les modules de Qt)."""
    from PyQt6.QtGui import QImageReader
    dispo = {bytes(f).decode().lower() for f in QImageReader.supportedImageFormats()}
    ordre = ["png", "jpg", "jpeg", "bmp", "webp", "gif", "tif", "tiff"]
    ext = [f for f in ordre if f in dispo]
    if extensions:
        return ext
    noms = []
    for f in ext:
        n = {"jpeg": "JPG", "jpg": "JPG", "tiff": "TIFF", "tif": "TIFF"}.get(f, f.upper())
        if n not in noms:
            noms.append(n)
    return noms


class PageViewer(QDialog):
    """Visionneuse d'une page : voir en grand (zoom, déplacement), passer à la
    page précédente/suivante, et retoucher la page - pivoter, retourner,
    redresser, filtres, luminosité/contraste, rogner le blanc, rogner à la main ou
    gommer une zone - avec annulation, rétablissement et retour à l'original.
    Les retouches sont enregistrées dans la page en quittant la visionneuse
    (ou en changeant de page)."""

    MAX_UNDO = 12

    @staticmethod
    def history_budget():
        """(nombre de pages, octets) d'historique d'annulation gardés pour les pages quittées, selon la mémoire
        vive disponible au moment où la visionneuse s'ouvre."""
        avail = 0
        try:
            with open("/proc/meminfo", encoding="ascii") as fh:
                for line in fh:
                    if line.startswith("MemAvailable:"):
                        avail = int(line.split()[1]) * 1024
                        break
        except (OSError, ValueError):
            pass
        gb = 1024 ** 3
        if avail <= 0:
            return 6, 700 * 1024 ** 2
        if avail < 4 * gb:
            return 3, 300 * 1024 ** 2
        if avail < 8 * gb:
            return 6, 700 * 1024 ** 2
        if avail < 16 * gb:
            return 10, 1536 * 1024 ** 2
        return 15, 2560 * 1024 ** 2

    def __init__(self, window, entry_id):
        """Visionneuse ouverte sur la page entry_id de la fenêtre principale `window`."""
        super().__init__(window)
        self.win = window
        self.entry_id = entry_id
        self.base_pix = None
        self.rotation = 0
        self.params = dict(DEFAULT_PARAMS)
        self.pixel_dirty = False      # pixels réellement modifiés (rogner, gommer, miroir...)
        self.history, self.redo_stack = [], []
        # historique d'annulation des pages quittées : entry_id → {history, redo, sig}. Gardé par la fenêtre principale :
        # fermer la visionneuse puis rouvrir la page laisse Annuler (Ctrl+Z) fonctionner sur ce qui a été posé juste avant.
        self._page_hist = window.__dict__.setdefault("_viewer_page_hist", {}) if hasattr(window, "__dict__") else {}
        self._revisit = False         # historique rendu après un retour sur une page déjà quittée
        self.hist_pages, self.hist_bytes = self.history_budget()
        self.baseline = dict(DEFAULT_PARAMS)
        self.zoom_fit = True
        self.zoom = 1.0
        self._tool_buttons = []
        self.tool = None
        self.annots = []
        self.sel = None
        self._cur = None
        self._drag = None
        self.annot_tool = "select"
        self._fix_boxes, self._fix_key, self._fix_rect, self._fix_start, self._grp = [], None, None, None, 0
        self.tool_color = dict(ANNOT_DEFAULT_COLOR)
        self.tool_size = dict(ANNOT_DEFAULT_SIZE)
        self.tool_alpha = {"table": 70}
        self._tag = 0
        self.highres_path = None
        self.setWindowTitle("Visionneuse")
        self.resize(1100, 900)
        self.setMinimumSize(1060, 680)      # la barre d'outils (avec Annuler / Rétablir) doit tenir en entier
        self._build()
        self._render_timer = QTimer(self)
        self._render_timer.setSingleShot(True)
        self._render_timer.setInterval(90)
        self._render_timer.timeout.connect(self.refresh_display)
        self.load_entry(entry_id)

    # ---------- construction de l'interface ----------
    def _tb(self, text, icon, slot, tooltip, role="tool", checkable=False, width=70):
        """Bouton de la barre d'outils de la visionneuse (icône au-dessus du texte)."""
        btn = QToolButton()
        btn.setObjectName({"tool": "tool", "danger": "toolDanger", "primary": "toolPrimary"}[role])
        btn.setText(text)
        btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        btn.setIconSize(QSize(24, 24))
        # largeur mini = celle du texte le plus long avec la police réelle (une police plus large que celle de
        # développement faisait se chevaucher « Filtres et luminosité » et « Nettoyer et rogner »)
        fm = QFontMetricsF(btn.font())
        need = int(max(fm.horizontalAdvance(t) for t in text.split("\n"))) + 14
        btn.setMinimumSize(max(width, need), 56 + 14 * (text.count("\n")))
        btn.setCheckable(checkable)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        set_tooltip(btn, tooltip)
        if checkable:
            btn.toggled.connect(slot)
        elif slot is not None:
            btn.clicked.connect(lambda _c=False: slot())
        self._tool_buttons.append((btn, icon, role))
        return btn

    def _build(self):
        """Construit la fenêtre : barre d'outils, image, panneau à onglets, boutons du bas, raccourcis."""
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 10, 12, 10)
        root.setSpacing(8)

        bar = QFrame()
        bar.setObjectName("toolbar")
        tb = QHBoxLayout(bar)
        tb.setContentsMargins(8, 4, 8, 4)
        tb.setSpacing(2)
        self.btn_prev = self._tb("Précédente", "prev", self.go_prev, "Page précédente (←)", width=84)
        self.btn_next = self._tb("Suivante", "next", self.go_next, "Page suivante (→)", width=76)
        tb.addWidget(self.btn_prev)
        tb.addWidget(self.btn_next)
        self.page_label = QLabel("")
        self.page_label.setObjectName("panelTitle")
        self.page_label.setMinimumWidth(110)
        self.page_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tb.addWidget(self.page_label)
        tb.addSpacing(4); tb.addWidget(self._sep()); tb.addSpacing(4)

        tb.addWidget(self._tb("Zoom −", "zoom_out", lambda: self.zoom_step(-1), "Réduit l'image (ou Ctrl + molette)", width=62))
        self.zoom_label = QLabel("100 %")
        self.zoom_label.setMinimumWidth(52)
        self.zoom_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tb.addWidget(self.zoom_label)
        tb.addWidget(self._tb("Zoom +", "zoom_in", lambda: self.zoom_step(1), "Agrandit l'image (ou Ctrl + molette). Glissez l'image pour la déplacer.", width=62))
        tb.addWidget(self._tb("Ajuster", "fit", self.zoom_to_fit, "Adapte l'image à la fenêtre", width=62))
        tb.addSpacing(4); tb.addWidget(self._sep()); tb.addSpacing(4)

        self.btn_rotate = self._tb("Pivoter", "rot", self.rotate, "Fait pivoter cette page de 90° à chaque clic (R). S'applique au PDF final.", width=62)
        self.btn_straighten = self._tb("Redresser", "straighten", self.straighten,
            "Redresse une page scannée de travers : une fenêtre propose un angle fin (de −10° à +10°) avec aperçu en direct et "
            "grille d'alignement, et un bouton <b>Détecter l'inclinaison</b> qui mesure l'angle des lignes de texte. "
            "Pour tourner d'un quart de tour, utilisez « Pivoter ».", width=72)
        self.btn_filters = self._tb("Filtres et\nluminosité", "filters", self.toggle_adjust_window,
            "Ouvre une fenêtre qui reste à côté de la page : <b>filtre</b> (Auto « netteté », Auto « couleurs conservées », "
            "niveaux de gris, noir et blanc, document), <b>luminosité</b> et <b>contraste</b>. Les changements se voient en direct sur la page ; "
            "« Réinitialiser » les remet à zéro (sans toucher au redressement).", width=108)
        self.btn_paper = self._tb("Fond et\ntransparence", "paper", self.toggle_paper_window,
            "Ouvre une fenêtre qui reste à côté de la page : <b>transparence du papier</b> (atténue le verso qui se voit à travers une feuille fine) "
            "et <b>couleur du fond</b> : <b>Conserver</b>, <b>Uniformiser</b> (le papier prend la couleur d'une autre page, utile quand quelques feuilles "
            "ont une autre teinte) ou <b>Blanc</b>. Les changements se voient en direct ; « Appliquer à toutes les pages » les étend au document.", width=108)
        self.btn_flip = self._tb("Retourner", "flip", self.flip, "Retourne la page en miroir (gauche/droite).", width=70)
        self.btn_trim = self._tb("Nettoyer\net rogner", "magic", self.clean_trim, "Ouvre une fenêtre à cinq choix combinables, avec un aperçu avant / après : <b>netteté</b> (papier blanc, texte net ; les couleurs sont gardées ou non automatiquement, réglable), <b>bandes du scan</b> (repeintes, la taille de la page ne change pas), <b>bords du scan</b> (bandes noires ou grises enlevées et page rognée), <b>blanc</b> autour du contenu (marge de 6 mm gardée) et <b>marge fixe</b> (millimètres par côté). « Annuler » revient en arrière.", width=84)
        self.btn_capture = self._tb("Rogner", "crop", lambda c: self.set_tool("capture", c), "Trace un rectangle autour de ce qui doit rester : une fenêtre permet ensuite d'affiner le cadre (haut, bas, gauche, droite, en millimètres) avant de valider. Le reste de la page est supprimé.", checkable=True, width=66)
        self.btn_erase = self._tb("Gommer", "erase", lambda c: self.set_tool("erase", c), "Efface une zone en la remplissant de la <b>couleur du fond autour</b> (blanc sur une page blanche, rose sur un fond rose...), par exemple pour retirer un numéro ou un montant.<br>Par défaut en <b>rectangle</b> ; le panneau de droite propose aussi un <b>pinceau</b> de taille réglable, plus précis.", checkable=True, width=62)
        self.btn_copytext = self._tb("Copier\nle texte", "copytext", lambda c: self.set_tool("copytext", c), "Trace un rectangle autour d'un texte ou d'un numéro de la page : le texte lu s'affiche pour vérification, puis il est copié. Vous pouvez ensuite le <b>coller</b> avec l'outil Texte (onglet Texte), ou avec Ctrl+V dans n'importe quelle boîte de saisie. Texte du PDF lu tel quel ; sur un scan, lecture par OCR à vérifier.", checkable=True, width=70)
        self.btn_copyzone = self._tb("Copier\nla zone", "copyzone", lambda c: self.set_tool("copyzone", c),
            "Trace un rectangle autour d'une partie de la page (un trait, un tampon, une signature, un cadre...) : elle est <b>copiée comme une image</b>. "
            "Passez ensuite à une autre page, ou à un autre document, et cliquez sur <b>Coller</b> pour la poser ; vous pourrez la déplacer et la redimensionner par les poignées.", checkable=True, width=66)
        self.btn_paste = self._tb("Coller", "paste", self.paste_zone,
            "Pose sur la page la <b>zone copiée</b> (bouton « Copier la zone ») ou toute image copiée ailleurs, au milieu de la partie visible ; "
            "déplacez-la, redimensionnez-la par les poignées (Ctrl+V fait la même chose).", width=56)
        fmts = formats_image_lisibles()
        self.btn_insert = self._tb("Insérer", "image", self.insert_image,
                                   "Insère une <b>image</b> dans la page (croquis, photo, logo, schéma de constat...). Formats acceptés : <b>"
                                   + ", ".join(fmts) + "</b>. Elle se pose au milieu de la page visible : déplacez-la avec la souris, "
                                   "redimensionnez-la avec le curseur Taille du panneau (les proportions sont conservées).", width=62)
        for b in (self.btn_rotate, self.btn_straighten, self.btn_flip, self.btn_filters, self.btn_paper, self.btn_trim, self.btn_capture,
                  self.btn_erase, self.btn_copytext, self.btn_copyzone, self.btn_paste, self.btn_insert):
            tb.addWidget(b)
        tb.addSpacing(4); tb.addWidget(self._sep()); tb.addSpacing(4)
        # Annuler / Rétablir en haut, bien visibles (même effet que Ctrl+Z / Ctrl+Maj+Z)
        self.btn_undo = self._tb("Annuler", "undo", self.undo, "Annule la dernière action, une par une (Ctrl+Z)", width=62)
        self.btn_redo = self._tb("Rétablir", "redo", self.redo, "Rétablit l'action annulée (Ctrl+Maj+Z)", width=62)
        tb.addWidget(self.btn_undo)
        tb.addWidget(self.btn_redo)
        tb.addStretch()
        # Barre d'outils dans une bande qui défile en largeur : quand la fenêtre est plus étroite que la barre
        # (police plus large, petit écran), une barre de défilement apparaît au lieu de laisser les boutons se
        # marcher dessus.
        bar_scroll = QScrollArea()
        bar_scroll.setObjectName("toolbarScroll")
        bar_scroll.setWidget(bar)
        bar_scroll.setWidgetResizable(True)
        bar_scroll.setFrameShape(QFrame.Shape.NoFrame)
        bar_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        bar_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        bar_scroll.viewport().setAutoFillBackground(False)
        bar_scroll.setStyleSheet("QScrollArea#toolbarScroll { background: transparent; border: none; }")
        bar_scroll.setFixedHeight(bar.sizeHint().height() + bar_scroll.horizontalScrollBar().sizeHint().height() + 2)
        self.toolbar_scroll = bar_scroll
        root.addWidget(bar_scroll)
        # taille d'ouverture : assez large pour que la barre tienne en entier, sans dépasser l'écran
        avail = QApplication.primaryScreen().availableGeometry().width() if QApplication.primaryScreen() else 1600
        self.resize(max(self.width(), min(bar.sizeHint().width() + 60, avail - 40)), self.height())

        self.split_main = QSplitter(Qt.Orientation.Horizontal)      # page | panneau de droite : séparation déplaçable
        self.split_main.setChildrenCollapsible(False)
        self.split_main.setHandleWidth(10)

        self.scroll = QScrollArea()
        self.scroll.setObjectName("gridScroll")
        self.scroll.setWidgetResizable(False)
        self.scroll.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.canvas = ImageCanvas(self.scroll)
        self.canvas.set_select_mode(False)
        self.canvas.on_selection = self.on_zone_selected
        self.canvas.on_point = self._on_canvas_point
        self.canvas.on_brush = self.on_brush_stroke
        self.canvas.on_wheel_zoom = self.zoom_step
        self.canvas.on_annot = self.on_annot
        self.canvas.overlay = self.paint_overlay
        self.scroll.setWidget(self.canvas)
        self.split_main.addWidget(self.scroll)

        side = QFrame()
        side.setObjectName("toolbar")
        side.setMinimumWidth(SIDE_MIN_WIDTH)
        side.setMaximumWidth(SIDE_MAX_WIDTH)
        outer = QVBoxLayout(side)
        outer.setContentsMargins(10, 10, 10, 10)
        outer.setSpacing(6)
        tab_row = QHBoxLayout()
        tab_row.setSpacing(6)
        self.tab_annot = QPushButton("Annoter")
        self.tab_text = QPushButton("Texte")
        for n, b in ((1, self.tab_annot), (2, self.tab_text)):       # aucun des deux n'est coché pendant Rogner / Gommer
            b.setObjectName("tab")
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _c=False, k=n: (self.set_side_tab(k), self._sync_tab_buttons()))
            tab_row.addWidget(b)
        tab_row.addStretch()
        outer.addLayout(tab_row)
        self.side_stack = QStackedWidget()
        outer.addWidget(self.side_stack, 1)
        page_zone = QWidget()                 # visible pendant « Rogner » / « Gommer » : options du gommage
        sl = QVBoxLayout(page_zone)
        sl.setContentsMargins(2, 4, 2, 0)
        sl.setSpacing(6)

        # options de « Gommer » : rectangle ou pinceau (visibles seulement quand Gommer est actif)
        self.erase_mode = "rect"
        self.erase_box = QWidget()
        el = QVBoxLayout(self.erase_box)
        el.setContentsMargins(0, 0, 0, 6)
        el.setSpacing(4)
        el.addWidget(QLabel("Gommer avec :"))
        mode_row = QHBoxLayout()
        mode_row.setSpacing(6)
        mode_group = QButtonGroup(self)
        mode_group.setExclusive(True)
        self.btn_mode_rect = self._mode_button(
            "Rectangle", "rect", "Trace un rectangle : toute la zone est effacée. Pratique pour effacer en gros.")
        self.btn_mode_brush = self._mode_button(
            "Pinceau", "brush", "Passe sur ce que vous voulez effacer, avec la taille réglée juste en dessous. "
            "Plus précis. Un trait = une action à annuler.")
        for key, b in (("rect", self.btn_mode_rect), ("brush", self.btn_mode_brush)):
            mode_group.addButton(b)
            b.clicked.connect(lambda _c=False, k=key: self.set_erase_mode(k))
            mode_row.addWidget(b)
        mode_row.addStretch()
        self.btn_mode_rect.setChecked(True)
        el.addLayout(mode_row)
        self.erase_rect_opts = QWidget()
        ro = QVBoxLayout(self.erase_rect_opts)
        ro.setContentsMargins(0, 2, 0, 0)
        ro.setSpacing(2)
        self.erase_fold_box = QCheckBox("Pli ou traits seulement : garder le texte")
        set_tooltip(self.erase_fold_box,
            "La zone n'est pas remplie d'un coup : seuls les <b>traits fins et longs</b> (pli du papier, trait "
            "de scanner) et les nuances grises du fond sont effacés ; le texte de la zone reste intact.<br>"
            "À utiliser sur une bande tracée le long d'un pli, même si du texte passe dessus.<br>"
            "<b>Attention</b> : un vrai trait fin et long dans la zone (bord d'un tableau) est effacé aussi.")
        self.erase_clone_box = QCheckBox("Cloner un morceau de papier")
        set_tooltip(self.erase_clone_box,
            "Après avoir tracé la zone, <b>cliquez sur un endroit de papier propre</b> : la zone reçoit une copie de ce papier "
            "(même taille que la zone, centrée sur votre clic), ajustée aux teintes qui la bordent. Cliquez ailleurs pour "
            "changer de source ; le curseur règle le fondu des bords.<br>Sans clic, la zone est gommée comme d'habitude.")
        self.erase_blend_label = QLabel("Fondu avec le papier : 40")
        self.erase_blend = QSlider(Qt.Orientation.Horizontal)
        self.erase_blend.setRange(0, 100)
        self.erase_blend.setValue(40)
        set_tooltip(self.erase_blend,
            "Casse l'effet « rectangle » : à 0, la zone est remplie du fond comme avant ; en montant, les <b>bords</b> de la zone "
            "s'estompent vers l'extérieur (sans jamais recouvrir une lettre voisine) et le <b>grain du papier</b> est recréé "
            "dans la zone, à partir d'un morceau de papier voisin sans écriture. Sans effet avec « Pli ou traits seulement ».")
        self.erase_blend.valueChanged.connect(self._on_blend_changed)
        self.erase_fold_box.toggled.connect(self._on_fold_toggled)
        self.erase_clone_box.toggled.connect(self._on_clone_toggled)
        self._erase_pending = None                          # zone posée, pas encore validée (voir _erase_zone)
        self._erase_timer = QTimer(self)
        self._erase_timer.setSingleShot(True)
        self._erase_timer.setInterval(140)
        self._erase_timer.timeout.connect(self._erase_redo)
        self._erase_batch = []                              # zones posées en gommage simple, en attente de leur fondu (voir _erase_zone)
        self._erase_idle = QTimer(self)                     # le fondu n'est calculé que quand on s'arrête : on peut enchaîner les zones sans à-coup
        self._erase_idle.setSingleShot(True)
        self._erase_idle.setInterval(800)
        self._erase_idle.timeout.connect(self._erase_refine_batch)
        self.erase_all_box = QCheckBox("Sur toutes les pages (même zone)")
        set_tooltip(self.erase_all_box,
            "Après avoir tracé la zone, la <b>même zone</b> (à la même place sur la page) est appliquée à toutes "
            "les autres pages du document, après confirmation. Idéal pour un pli ou une marque qui revient au "
            "même endroit sur toutes les feuilles numérisées avec le chargeur.<br>"
            "Annulation page par page avec « Restaurer » (pas d'annulation globale).")
        ro.addWidget(self.erase_fold_box)
        ro.addWidget(self.erase_clone_box)
        ro.addWidget(self.erase_blend_label)
        ro.addWidget(self.erase_blend)
        self.erase_pending_box = QWidget()
        pb = QVBoxLayout(self.erase_pending_box)
        pb.setContentsMargins(0, 4, 0, 0)
        pb.setSpacing(4)
        pend_hint = QLabel("Zone posée : bougez le curseur pour voir le rendu sur la page, puis validez.")
        self.erase_pend_hint = pend_hint
        pend_hint.setWordWrap(True)
        pb.addWidget(pend_hint)
        pbr = QHBoxLayout()
        self.btn_erase_ok = QPushButton("Valider la zone")
        self.btn_erase_ok.clicked.connect(self._erase_accept)
        self.btn_erase_cancel = QPushButton("Annuler la zone")
        self.btn_erase_cancel.clicked.connect(self._erase_cancel)
        pbr.addWidget(self.btn_erase_ok)
        pbr.addWidget(self.btn_erase_cancel)
        pb.addLayout(pbr)
        self.erase_pending_box.setVisible(False)
        ro.addWidget(self.erase_pending_box)
        ro.addWidget(self.erase_all_box)
        el.addWidget(self.erase_rect_opts)
        self.brush_size_box = QWidget()
        bl = QVBoxLayout(self.brush_size_box)
        bl.setContentsMargins(0, 2, 0, 0)
        bl.setSpacing(4)
        brow = QHBoxLayout()
        brow.addWidget(QLabel("Taille du pinceau :"))
        brow.addStretch()
        self.lb_brush = QLabel(str(self.canvas.brush_radius * 2))
        brow.addWidget(self.lb_brush)
        bl.addLayout(brow)
        self.sl_brush = QSlider(Qt.Orientation.Horizontal)
        self.sl_brush.setRange(1, 60)
        self.sl_brush.setValue(self.canvas.brush_radius)
        set_tooltip(self.sl_brush, "Taille du pinceau (le cercle suit la souris sur la page).")
        self.sl_brush.valueChanged.connect(self.on_brush_size)
        bl.addWidget(self.sl_brush)
        el.addWidget(self.brush_size_box)
        self.brush_size_box.setVisible(False)
        self.erase_box.setVisible(False)
        sl.addWidget(self.erase_box)

        sl.addStretch()
        self.hint_label = QLabel("")
        self.hint_label.setObjectName("subheader")
        self.hint_label.setWordWrap(True)
        self.side_stack.addWidget(page_zone)
        self.side_stack.addWidget(self._build_annot_page())
        self._side_n = 0
        self._last_tab = 1                    # onglet retrouvé en quittant Rogner / Gommer
        self._build_adjust_window()
        self._build_paper_window()
        outer.addWidget(self.hint_label)
        self.split_main.addWidget(side)
        self.split_main.setStretchFactor(0, 1)
        self.split_main.setStretchFactor(1, 0)
        self._side = side
        self.split_main.setSizes([2000, load_panel_width()])
        self.split_main.splitterMoved.connect(self._save_side_width)
        root.addWidget(self.split_main, stretch=1)

        bottom = QHBoxLayout()
        self.btn_revert = self._tb("Original", "revert", self.revert_original,
            "Revient à la page d'origine, avant toutes les retouches faites avec la visionneuse (rotation comprise).", width=62)
        self.btn_print = self._tb("Imprimer", "print", self.print_page, "Imprime la page telle qu'elle apparaît ici.", width=62)
        self.btn_saveimg = self._tb("En image", "saveimg", self.save_as_image,
            "Enregistre la page telle qu'elle apparaît ici (retouches comprises) en fichier image JPG ou PNG : "
            "vous choisissez la qualité avec un curseur et vous voyez le poids du fichier avant d'enregistrer.", width=62)
        self.btn_form = None
        if pdf_forms_ui is not None:
            self.btn_form = self._tb("Formulaire", "form", self.open_form,
                "Remplir cette page comme un formulaire (cerfa ou autre PDF à champs) : la visionneuse se ferme en "
                "enregistrant vos retouches, puis le formulaire s'ouvre directement sur le fichier d'où vient la page. "
                "Attention : le formulaire est lu depuis le fichier d'origine, donc les retouches faites ici "
                "(annotations, rotation, filtres) n'y apparaissent pas.", width=62)
        self.btn_ai = self.btn_automask = self.btn_proof = self.btn_translate = None
        # Assistant IA installé et activé (case de l'installeur) : un seul bouton « IA » regroupe masquage, relecture,
        # traduction et résumé ; sans l'assistant, il reste le masquage automatique (formats connus).
        ai_on = pdf_ai is not None and hasattr(pdf_ai, "OllamaClient") and pdf_ai.ai_enabled()
        if pdf_ai is not None:
            review_on = pdf_ai_review is not None and ai_on
            tip = ("<b>Assistant IA</b> (il tourne sur votre ordinateur, rien n'est envoyé à l'extérieur) : "
                   if ai_on else "<b>Masquage automatique</b> : ")
            tip += ("<br>• <b>Masquer les données personnelles</b> : cherche IBAN, téléphone, e-mail, plaque, n° de "
                    "sécurité sociale, carte bancaire"
                    + (", noms et adresses" if ai_on else "")
                    + " et vous propose de les masquer ; vous validez avant que quoi que ce soit soit masqué.")
            if review_on:
                tip += ("<br>• <b>Relire le texte</b> : relecture de l'OCR d'un scan, avec les changements en couleur."
                        "<br>• <b>Traduire</b> : traduit la page ou tout le document dans la langue de votre choix."
                        "<br>• <b>Résumer le document</b> : l'essentiel, les points importants et les petites lignes à "
                        "surveiller, avec les pages citées ; exportable en PDF.")
            elif hasattr(pdf_ai, "OllamaClient"):
                tip += "<br>Avec l'assistant IA (option de l'installeur), il chercherait aussi les noms et adresses."
            self.btn_ai = self._tb("IA" if ai_on else "Masquage auto", "ai" if ai_on else "automask", None, tip, width=78)
            menu = QMenu(self.btn_ai)

            def _pair(parent, label, func):
                sub = parent.addMenu(label)
                sub.addAction("Sur cette page", lambda: func(False))
                sub.addAction("Sur toutes les pages", lambda: func(True))

            _pair(menu, "Masquer les données personnelles", self.auto_mask)
            if review_on:
                _pair(menu, "Relire le texte (OCR)", self.ai_proofread)
                _pair(menu, "Traduire", self.ai_translate)
                menu.addSeparator()
                menu.addAction("Résumer le document…", self.ai_summarize)
            self.btn_ai.setMenu(menu)
            self.btn_ai.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        for b in (self.btn_revert, self.btn_print, self.btn_saveimg, self.btn_form, self.btn_ai):
            if b is not None:
                bottom.addWidget(b)
        bottom.addStretch()
        discard_btn = QPushButton("Quitter sans enregistrer")
        discard_btn.setObjectName("dangerButton")
        set_tooltip(discard_btn, "Ferme la visionneuse en abandonnant les retouches de la page affichée (annotations, filtres, rotation...). Les pages déjà quittées avec « Précédente / Suivante » restent enregistrées : pour elles, utilisez « Original ».")
        discard_btn.clicked.connect(self.discard_and_close)
        bottom.addWidget(discard_btn)
        close_btn = QPushButton("Terminer")
        close_btn.setObjectName("primary")
        set_tooltip(close_btn, "Ferme la visionneuse en gardant toutes vos retouches, y compris celles des pages que vous avez quittées avec « Précédente / Suivante » (la croix de la fenêtre et Échap font pareil). Rien n'est écrit dans un PDF avant « Enregistrer ».")
        close_btn.clicked.connect(self.accept)
        bottom.addWidget(close_btn)
        root.addLayout(bottom)

        from PyQt6.QtGui import QShortcut, QKeySequence
        QShortcut(QKeySequence("Left"), self, activated=self.go_prev)
        QShortcut(QKeySequence("Right"), self, activated=self.go_next)
        QShortcut(QKeySequence("R"), self, activated=self.rotate)
        QShortcut(QKeySequence("Ctrl+Z"), self, activated=self.undo)
        QShortcut(QKeySequence("Ctrl+V"), self, activated=self.paste_zone)
        QShortcut(QKeySequence("Ctrl+Shift+Z"), self, activated=self.redo)
        try:
            from pdf_forms_ui import install_zoom_shortcuts
        except ImportError:
            install_zoom_shortcuts = None
        if install_zoom_shortcuts:        # Ctrl +/−/0, pavé numérique et touches multimédia zoom comprises
            install_zoom_shortcuts(self, lambda: self.zoom_step(1), lambda: self.zoom_step(-1), self.zoom_to_fit)
        else:
            QShortcut(QKeySequence("Ctrl++"), self, activated=lambda: self.zoom_step(1))
            QShortcut(QKeySequence("Ctrl+="), self, activated=lambda: self.zoom_step(1))
            QShortcut(QKeySequence("Ctrl+-"), self, activated=lambda: self.zoom_step(-1))
            QShortcut(QKeySequence("Ctrl+0"), self, activated=self.zoom_to_fit)
        QShortcut(QKeySequence("Delete"), self, activated=self.delete_selected)
        QShortcut(QKeySequence("Escape"), self, activated=self.deselect_annot)
        self.refresh_tool_icons()
        self.set_side_tab(1)              # au départ : onglet Annoter, outil Sélection (glisser sur le vide déplace l'image)

    @staticmethod
    def _sep():
        """Petit trait vertical entre deux groupes de boutons."""
        sep = QFrame()
        sep.setObjectName("toolSep")
        sep.setFixedWidth(1)
        sep.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        return sep

    def _slider(self, layout, name, lo, hi, value, tip, fmt=None):
        """Curseur de la fenêtre « Filtres et luminosité » avec son libellé et sa valeur affichée."""
        fmt = fmt or (lambda v: str(v))
        row = QHBoxLayout()
        lab = QLabel(name + " :")
        val = QLabel(fmt(value))
        val.setAlignment(Qt.AlignmentFlag.AlignRight)
        row.addWidget(lab)
        row.addStretch()
        row.addWidget(val)
        layout.addLayout(row)
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setRange(lo, hi)
        slider.setValue(value)
        set_tooltip(slider, tip)
        slider.valueChanged.connect(lambda v, vl=val, f=fmt: (vl.setText(f(v)), self.on_params_moved()))
        slider.sliderReleased.connect(self.commit_params_history)
        layout.addWidget(slider)
        return slider, val

    # ---------- annotations ----------
    ANNOT_TOOLS = [
        ("select", "Sélection", "Cliquez sur une annotation pour la sélectionner : vous pouvez la déplacer, changer sa couleur ou sa taille, la supprimer (Suppr). Double-clic sur un texte pour le modifier. Sur le vide, glissez pour déplacer l'image."),
        ("highlight", "Surligneur", "Surligne un passage en couleur fluo : le texte reste lisible dessous. Choisissez la forme dans le panneau : <b>Rectangle</b> (cliquez-glissez, un rectangle bien droit par ligne) ou <b>Trait à main levée</b> (Maj enfoncé = trait bien droit). Plusieurs couleurs fluo au choix."),
        ("pen", "Stylo", "Dessin à main levée : entourer, souligner, barrer, faire une croix dans une case..."),
        ("text", "Texte", "Cliquez à l'endroit voulu, puis tapez le texte (par exemple pour remplir un formulaire scanné). Un clic sur un texte déjà posé le déplace ; double-clic pour le modifier."),
        ("mark", "Coche", "Pose une croix, une coche ou un rond plein, centré sur le point cliqué : idéal pour cocher une case d'un formulaire scanné. Choisissez la forme dans la liste, ajustez la taille avec le curseur ; l'outil reste actif pour cocher plusieurs cases d'affilée."),
        ("line", "Trait", "Trace un trait droit : cliquez-glissez d'un bout à l'autre. Le curseur « Épaisseur » règle la finesse (idéal pour refaire la ligne d'un tableau). Un trait presque horizontal ou vertical est redressé tout seul ; Maj enfoncé = angles de 45° aussi. Choisissez la couleur (noir par défaut) ; Sélection permet ensuite de le déplacer ou de changer son épaisseur."),
        ("arrow", "Flèche", "Cliquez-glissez du début vers la pointe de la flèche."),
        ("rect", "Rectangle", "Cliquez-glissez pour encadrer une zone."),
        ("ellipse", "Ovale", "Cliquez-glissez pour entourer une zone."),
        ("table", "Tableau", "Redessine un tableau dont les traits sont trop pâles ou ont disparu : choisissez le nombre de colonnes et de lignes, puis cliquez-glissez pour tracer le cadre. Avec l'outil Sélection, tirez chaque trait (cadre ou séparation) pour le caler exactement sur le tableau d'origine ; tirez depuis l'intérieur d'une case pour déplacer tout le tableau. « Épaisseur » (jusqu'à très fin) et « Opacité » règlent la légèreté des traits ; changer le nombre de colonnes ou de lignes d'un tableau sélectionné remet les séparations à égale distance."),
        ("sign", "Signature", "Choisissez votre signature dans la liste « Signature » du panneau (plusieurs possibles), puis cliquez à l'endroit voulu. Ensuite, vous pouvez la déplacer et l'agrandir avec le curseur Taille."),
        ("image", "Image", "Insère une image (PNG, JPG : croquis, photo, logo) dans la page : choisissez le fichier, puis cliquez à l'endroit voulu. Ensuite, déplacez-la avec l'outil Sélection et redimensionnez-la avec le curseur Taille. Case « Fond blanc transparent » pour un croquis sans cadre blanc."),
        ("stamp", "Tampon", "Cliquez pour poser le tampon choisi dans la liste (REÇU, PAYÉ, PAYÉ le…, NUMÉRISÉ, NUMÉRISÉ ET ENVOYÉ le…, date du jour...)."),
        ("redact", "Masquer", "Cliquez-glissez pour cacher une information par un rectangle plein (noir par défaut). Une fois la page enregistrée, ce qui est dessous n'existe plus dans le PDF."),
        ("fix", "Corriger le texte", "Corrige un mot, un nombre, une date ou une ligne entière : cliquez sur un mot (les mots reconnus sont entourés), ou entourez-en plusieurs en glissant, puis tapez le texte correct. Case « Corriger toute la ligne » pour modifier la phrase d'un coup. L'aperçu se met à jour pendant que vous tapez. Sur une zone sans texte reconnu, glisse un rectangle pour écrire par-dessus.<br><b>L'ancien texte est effacé pour de bon</b> : la page devient une image (son texte n'est alors plus sélectionnable ; l'OCR peut le rétablir). Annuler (Ctrl+Z) défait la correction."),
    ]

    # Outils de chaque onglet : « Annoter » (dessiner, masquer) et « Texte » (écrire, signer, corriger).
    ANNOT_TAB_TOOLS = {
        1: ("select", "highlight", "pen", "line", "arrow", "rect", "ellipse", "table", "redact"),
        2: ("select", "text", "mark", "sign", "image", "stamp", "fix"),
    }

    def _build_annot_page(self):
        """Panneau partagé par les onglets Annoter et Texte : outils, couleur, taille, tampon, signature."""
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(2, 4, 2, 0)
        lay.setSpacing(6)
        specs = {key: (text, tip) for key, text, tip in self.ANNOT_TOOLS}
        self.annot_group = QButtonGroup(self)
        self.annot_group.setExclusive(True)
        self.annot_buttons = {}
        self.annot_grids = {}
        self.annot_extra_select = None
        for tab, keys in self.ANNOT_TAB_TOOLS.items():
            wrap = QWidget()
            grid = QGridLayout(wrap)
            grid.setContentsMargins(0, 0, 0, 0)
            grid.setSpacing(4)
            for i, key in enumerate(keys):
                text, tip = specs[key]
                b = QToolButton()
                b.setObjectName("tool")
                b.setText(text)
                b.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
                b.setIconSize(QSize(18, 18))
                b.setCheckable(True)
                b.setMinimumHeight(34)
                b.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
                b.setCursor(Qt.CursorShape.PointingHandCursor)
                set_tooltip(b, tip)
                if key in self.annot_buttons:           # « Sélection » existe dans les deux onglets
                    self.annot_extra_select = b         # 2e bouton, géré à la main (hors groupe)
                else:
                    self.annot_group.addButton(b)
                    self.annot_buttons[key] = b
                b.clicked.connect(lambda _c=False, k=key: self.set_annot_tool(k))
                self._tool_buttons.append((b, key, "tool"))
                grid.addWidget(b, i // 2, i % 2)
            wrap.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
            self.annot_grids[tab] = wrap
            lay.addWidget(wrap)
        self.annot_buttons["select"].setChecked(True)
        if self.annot_extra_select is not None:
            self.annot_extra_select.setChecked(True)

        self.fix_note = QLabel("Police, gras et couleur d'origine repris automatiquement. "
                               "Cliquez sur un mot ; « Corriger toute la ligne » dans la fenêtre pour la phrase.")
        self.fix_note.setWordWrap(True)
        self.fix_note.setStyleSheet("QLabel { background: #fff9c4; color: #333333; border: 1px solid #d4c430; "
                                    "border-radius: 4px; padding: 6px; }")
        lay.addWidget(self.fix_note)

        self.color_box = QWidget()
        cb = QVBoxLayout(self.color_box)
        cb.setContentsMargins(0, 0, 0, 0)
        cb.setSpacing(6)
        cb.addWidget(QLabel("Couleur :"))
        self.color_buttons = []
        self.std_colors = QWidget()                       # couleurs habituelles
        self.fluo_colors = QWidget()                      # couleurs fluo : surligneur seulement
        for holder, colors in ((self.std_colors, ANNOT_COLORS), (self.fluo_colors, HIGHLIGHT_COLORS)):
            crow = QHBoxLayout(holder)
            crow.setContentsMargins(0, 0, 0, 0)
            crow.setSpacing(4)
            for name, hexa in colors:
                c = QPushButton()
                c.setFixedSize(24, 24)
                c.setCursor(Qt.CursorShape.PointingHandCursor)
                set_tooltip(c, name)
                c.clicked.connect(lambda _c=False, h=hexa: self.set_color(h))
                crow.addWidget(c)
                self.color_buttons.append((c, hexa))
            more = QPushButton("+")
            more.setFixedSize(28, 24)
            more.setStyleSheet("QPushButton { padding: 0; min-width: 0; font-weight: 700; }")
            set_tooltip(more, "Choisir une autre couleur")
            more.clicked.connect(self.pick_custom_color)
            crow.addWidget(more)
            crow.addStretch()
            cb.addWidget(holder)
        self.fluo_colors.setVisible(False)

        srow = QHBoxLayout()
        self.lb_size_name = QLabel("Taille :")
        srow.addWidget(self.lb_size_name)
        srow.addStretch()
        self.lb_annot_size = QLabel("4")
        srow.addWidget(self.lb_annot_size)
        cb.addLayout(srow)
        self.sl_annot_size = QSlider(Qt.Orientation.Horizontal)
        self.sl_annot_size.setRange(1, 60)
        self.sl_annot_size.setValue(ANNOT_DEFAULT_SIZE["select"])
        set_tooltip(self.sl_annot_size, "Épaisseur du trait, taille du texte ou de la signature. S'applique à l'annotation sélectionnée.")
        self.sl_annot_size.valueChanged.connect(self.on_annot_size)
        cb.addWidget(self.sl_annot_size)
        self.alpha_box = QWidget()
        al = QVBoxLayout(self.alpha_box)
        al.setContentsMargins(0, 0, 0, 0)
        al.setSpacing(2)
        arow = QHBoxLayout()
        arow.addWidget(QLabel("Opacité :"))
        arow.addStretch()
        self.lb_annot_alpha = QLabel("100 %")
        arow.addWidget(self.lb_annot_alpha)
        al.addLayout(arow)
        self.sl_annot_alpha = QSlider(Qt.Orientation.Horizontal)
        self.sl_annot_alpha.setRange(5, 100)
        self.sl_annot_alpha.setValue(100)
        set_tooltip(self.sl_annot_alpha,
            "100 % : plein. Moins : plus pâle, pour s'accorder avec un courrier dont l'encre est grise "
            "(trait, texte, tampon, coche, signature…). "
            "S'applique à l'annotation sélectionnée (ou à la dernière posée).")
        self.sl_annot_alpha.valueChanged.connect(self.on_annot_alpha)
        al.addWidget(self.sl_annot_alpha)
        cb.addWidget(self.alpha_box)
        self.color_box.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        lay.addWidget(self.color_box)

        self.stamp_box = QWidget()
        sb = QVBoxLayout(self.stamp_box)
        sb.setContentsMargins(0, 0, 0, 0)
        sb.addWidget(QLabel("Tampon :"))
        self.stamp_combo = QComboBox()
        for key, name in stamp_items():
            self.stamp_combo.addItem(name, key)
        sb.addWidget(self.stamp_combo)
        self.stamp_box.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        lay.addWidget(self.stamp_box)

        self.hl_box = QWidget()
        hb = QVBoxLayout(self.hl_box)
        hb.setContentsMargins(0, 0, 0, 0)
        hb.addWidget(QLabel("Forme :"))
        self.hl_combo = QComboBox()
        for label, key in HIGHLIGHT_SHAPES:
            self.hl_combo.addItem(label, key)
        self.hl_combo.setCurrentIndex(1)                  # rectangle par défaut : surlignage propre
        set_tooltip(self.hl_combo, "Rectangle : cliquez-glissez, un rectangle bien droit couvre le passage (un par ligne). Trait à main levée : passez sur le texte à la souris. Si un surlignage est sélectionné, il change de forme.")
        self.hl_combo.currentIndexChanged.connect(self.on_hl_shape)
        hb.addWidget(self.hl_combo)
        self.hl_box.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        lay.addWidget(self.hl_box)

        self.mark_box = QWidget()
        mb = QVBoxLayout(self.mark_box)
        mb.setContentsMargins(0, 0, 0, 0)
        mb.addWidget(QLabel("Forme :"))
        self.mark_combo = QComboBox()
        for label, key in MARK_SHAPES:
            self.mark_combo.addItem(label, key)
        set_tooltip(self.mark_combo, "Forme posée au prochain clic avec l'outil Coche. Si une coche est sélectionnée, elle change de forme.")
        self.mark_combo.currentIndexChanged.connect(self.on_mark_shape)
        mb.addWidget(self.mark_combo)
        self.mark_box.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        lay.addWidget(self.mark_box)

        self.table_box = QWidget()
        tb = QVBoxLayout(self.table_box)
        tb.setContentsMargins(0, 0, 0, 0)
        trow = QHBoxLayout()
        trow.addWidget(QLabel("Colonnes :"))
        self.sp_cols = QSpinBox()
        self.sp_cols.setRange(1, 30)
        self.sp_cols.setValue(4)
        trow.addWidget(self.sp_cols)
        trow.addWidget(QLabel("Lignes :"))
        self.sp_rows = QSpinBox()
        self.sp_rows.setRange(1, 60)
        self.sp_rows.setValue(6)
        trow.addWidget(self.sp_rows)
        tb.addLayout(trow)
        for sp in (self.sp_cols, self.sp_rows):
            set_tooltip(sp, "Nombre de colonnes et de lignes du tableau tracé au prochain cliqué-glissé. Sur un tableau sélectionné, "
                            "changer ce nombre remet les séparations à égale distance.")
            sp.valueChanged.connect(self.on_table_counts)
        self.btn_table_even = QPushButton("Répartir à égale distance")
        set_tooltip(self.btn_table_even, "Remet toutes les séparations du tableau sélectionné à égale distance les unes des autres.")
        self.btn_table_even.clicked.connect(self.table_make_even)
        tb.addWidget(self.btn_table_even)
        self.table_box.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        lay.addWidget(self.table_box)

        self.sign_box = QWidget()
        gb = QVBoxLayout(self.sign_box)
        gb.setContentsMargins(0, 0, 0, 0)
        sigrow = QHBoxLayout()
        sigrow.addWidget(QLabel("Signature :"))
        self.sign_combo = QComboBox()
        set_tooltip(self.sign_combo, "Signature qui sera posée au prochain clic avec l'outil Signature.")
        sigrow.addWidget(self.sign_combo, 1)
        gb.addLayout(sigrow)
        btn_sig = QPushButton("Mes signatures...")
        set_tooltip(btn_sig, "Ajoute, renomme ou supprime des signatures (dessinées ou importées depuis une image). Elles sont enregistrées pour les prochaines fois.")
        btn_sig.clicked.connect(self.edit_signature)
        gb.addWidget(btn_sig)
        self.sign_box.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        lay.addWidget(self.sign_box)
        self.refresh_sign_combo()

        self.image_box = QWidget()
        ib = QVBoxLayout(self.image_box)
        ib.setContentsMargins(0, 0, 0, 0)
        self.image_label = QLabel("Aucune image choisie")
        self.image_label.setWordWrap(True)
        ib.addWidget(self.image_label)
        btn_img = QPushButton("Choisir l'image...")
        set_tooltip(btn_img, "Choisit le fichier image (PNG, JPG) qui sera posé au prochain clic.")
        btn_img.clicked.connect(self.choose_image)
        ib.addWidget(btn_img)
        self.image_transp = QCheckBox("Fond blanc transparent")
        set_tooltip(self.image_transp, "Rend le blanc de l'image transparent : le texte de la page reste visible autour du dessin.")
        self.image_transp.toggled.connect(lambda _c: self._image_reload())
        ib.addWidget(self.image_transp)
        self.image_box.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        lay.addWidget(self.image_box)
        self._image_path = None
        self._image_src = None

        self.btn_del_annot = QPushButton("Supprimer")
        self.btn_del_annot.setObjectName("dangerButton")
        set_tooltip(self.btn_del_annot, "Supprime l'annotation sélectionnée (touche Suppr). Pour défaire la dernière annotation : Annuler (Ctrl+Z).")
        self.btn_del_annot.clicked.connect(self.delete_selected)
        lay.addWidget(self.btn_del_annot)

        self.chk_loupe = QCheckBox("Loupe")
        set_tooltip(self.chk_loupe, "Une loupe suit la souris et agrandit la zone sous le curseur, sans changer le zoom de la page.")
        self.chk_loupe.toggled.connect(self.toggle_loupe)
        self.chk_grid = QCheckBox("Grille d'alignement")
        set_tooltip(self.chk_grid, "Affiche une grille pour aligner ou vérifier qu'une page est droite. Elle n'est pas enregistrée dans le PDF.")
        self.chk_grid.toggled.connect(self.toggle_grid)
        lay.addWidget(self.chk_loupe)
        lay.addWidget(self.chk_grid)
        lay.addStretch()
        self.update_annot_layout()
        return page

    def update_annot_layout(self):
        """Affiche seulement ce qui sert à l'outil et à l'onglet courants."""
        tab = getattr(self, "_side_n", 1) if getattr(self, "_side_n", 0) in (1, 2) else 1
        tool = getattr(self, "annot_tool", "select")
        for t, w in self.annot_grids.items():
            w.setVisible(t == tab)
        self.color_box.setVisible(tool not in ("sign", "image", "fix"))
        self.stamp_box.setVisible(tool == "stamp")
        self.mark_box.setVisible(tool == "mark")
        self.hl_box.setVisible(tool == "highlight" or (self.sel is not None and self.sel.get("type") == "highlight"))
        self.table_box.setVisible(self._table_panel_wanted())
        self.sign_box.setVisible(tool == "sign")
        self.image_box.setVisible(tool == "image")
        self.fix_note.setVisible(tool == "fix")
        if self.annot_extra_select is not None:
            self.annot_extra_select.setChecked(tool == "select")

    def _build_adjust_window(self):
        """Fenêtre « Filtres et luminosité » : reste ouverte à côté de la page, les changements se voient en direct."""
        self.adjust_win = QDialog(self)
        self.adjust_win.setWindowTitle("Filtres et luminosité")
        self.adjust_win.setWindowFlag(Qt.WindowType.Tool, True)
        self.adjust_win.setMinimumWidth(300)
        sl = QVBoxLayout(self.adjust_win)
        sl.setContentsMargins(14, 12, 14, 12)
        sl.setSpacing(6)
        sl.addWidget(QLabel("Filtre :"))
        self.filter_combo = QComboBox()
        for key, label in FILTER_CHOICES:
            self.filter_combo.addItem(label, key)
        set_tooltip(self.filter_combo,
            "Niveaux de gris : supprime les couleurs.<br>Noir et blanc : "
            "texte bien noir sur fond blanc (idéal pour un courrier).<br>"
            "Document : blanchit le fond et garde les nuances, même avec "
            "une ombre ou un éclairage inégal.<br>Auto : pour une photo ou "
            "un scan de mauvaise qualité (papier gris, ombre, texte pâle) : "
            "nettoie le fond et rend le texte net, sans réglage.")
        self.filter_combo.currentIndexChanged.connect(self.on_filter_changed)
        sl.addWidget(self.filter_combo)

        self.sl_brightness, self.lb_brightness = self._slider(sl, "Luminosité", -100, 100, 0, "Éclaircit ou assombrit la page.")
        self.sl_contrast, self.lb_contrast = self._slider(sl, "Contraste", -100, 100, 0, "Accentue ou atténue l'écart entre clair et foncé.")

        self.sl_denoise, self.lb_denoise = self._slider(sl, "Atténuer le grain", 0, 100, 0,
            "Lisse le grain du papier et du scan (marbrures, petits points, carrés de compression) là où la page est plate, "
            "et garde intacts les lettres et les traits. Augmentez jusqu'à ce que le papier soit propre ; trop fort, "
            "il peut adoucir les très petits caractères. 0 = aucun effet.",
            fmt=lambda v: "aucun" if not v else f"{v} %")
        all_btn = QPushButton("Appliquer ces réglages à toutes les pages")
        set_tooltip(all_btn, "Applique à toutes les autres pages les réglages de cette page : filtre, luminosité, contraste, grain, transparence et couleur du fond "
                             "(pas le redressement, propre à chaque page). « Restaurer » (par page) permet de revenir en arrière.")
        all_btn.clicked.connect(self.apply_params_everywhere)
        sl.addWidget(all_btn)
        reset_btn = QPushButton("Réinitialiser")
        reset_btn.clicked.connect(self.reset_params)
        sl.addWidget(reset_btn)
        close_btn = QPushButton("Fermer")
        close_btn.clicked.connect(self.adjust_win.hide)
        sl.addWidget(close_btn)

    def _build_paper_window(self):
        """Fenêtre « Fond et transparence » : transparence du papier et couleur du fond (conserver, uniformiser, blanc)."""
        self.paper_win = QDialog(self)
        self.paper_win.setWindowTitle("Fond et transparence")
        self.paper_win.setWindowFlag(Qt.WindowType.Tool, True)
        self.paper_win.setMinimumWidth(320)
        sl = QVBoxLayout(self.paper_win)
        sl.setContentsMargins(14, 12, 14, 12)
        sl.setSpacing(6)
        self.sl_ghost, self.lb_ghost = self._slider(sl, "Transparence du papier", 0, 100, 0,
            "Atténue le verso qui se voit à travers une feuille fine : ce qui est à peine plus foncé que le papier "
            "reprend la couleur du papier. Augmentez jusqu'à ce que le verso disparaisse, sans toucher au texte. "
            "Les traits droits longs (tableaux, cadres) et les aplats de couleur (fond d'encadré, surlignage) sont protégés. "
            "Montez peu : le plus faible réglage qui fait disparaître le verso est le meilleur. 0 = aucun effet.",
            fmt=lambda v: "aucune" if not v else f"{v} %")
        sl.addWidget(QLabel("Couleur du fond :"))
        self.paper_combo = QComboBox()
        self.paper_combo.addItem("Conserver", "keep")
        self.paper_combo.addItem("Uniformiser", "match")
        self.paper_combo.addItem("Blanc", "white")
        set_tooltip(self.paper_combo,
            "<b>Conserver</b> : la couleur du papier n'est pas touchée.<br>"
            "<b>Uniformiser</b> : le papier prend la couleur de la page choisie dessous (utile quand quelques feuilles ont une autre teinte).<br>"
            "<b>Blanc</b> : le papier devient blanc. Dans les deux cas les marbrures et les taches du papier sont aplanies.")
        self.paper_combo.currentIndexChanged.connect(self.on_paper_changed)
        sl.addWidget(self.paper_combo)
        row = QHBoxLayout()
        self.lb_paper_ref = QLabel("Couleur de la page :")
        self.paper_ref = QComboBox()
        set_tooltip(self.paper_ref, "Toutes les pages prennent la couleur de papier de la page choisie ici.")
        self.paper_ref.currentIndexChanged.connect(self.on_paper_changed)
        row.addWidget(self.lb_paper_ref)
        row.addWidget(self.paper_ref, 1)
        sl.addLayout(row)
        self._paper_ref_cache = {}
        self.lb_paper_ref.setEnabled(False)
        self.paper_ref.setEnabled(False)
        all_btn = QPushButton("Appliquer à toutes les pages")
        set_tooltip(all_btn, "Applique à toutes les autres pages la transparence et la couleur du fond réglées ici. "
                             "« Restaurer » (par page) permet de revenir en arrière.")
        all_btn.clicked.connect(self.apply_paper_everywhere)
        sl.addWidget(all_btn)
        reset_btn = QPushButton("Réinitialiser")
        set_tooltip(reset_btn, "Remet la transparence à zéro et la couleur du fond sur « Conserver » (sans toucher aux autres réglages).")
        reset_btn.clicked.connect(self.reset_paper)
        sl.addWidget(reset_btn)
        close_btn = QPushButton("Fermer")
        close_btn.clicked.connect(self.paper_win.hide)
        sl.addWidget(close_btn)

    def toggle_paper_window(self):
        """Bouton « Fond et transparence » : ouvre la fenêtre (à droite de la page) ou la referme."""
        if self.paper_win.isVisible():
            self.paper_win.hide()
            return
        self._fill_paper_refs()
        self.paper_win.show()
        corner = self.mapToGlobal(self.rect().topRight())
        self.paper_win.move(max(0, corner.x() - self.paper_win.width() - 24), corner.y() + 120)
        self.paper_win.raise_()

    def _fill_paper_refs(self):
        """Liste des pages du document (page modèle de « Uniformiser »), page affichée par défaut."""
        order = self.win.grid_order
        self.paper_ref.blockSignals(True)
        cur = self.paper_ref.currentData()
        self.paper_ref.clear()
        for n, eid in enumerate(order, 1):
            self.paper_ref.addItem(f"Page {n}", eid)
        want = cur if cur in order else (order[0] if order else None)
        i = self.paper_ref.findData(want)
        self.paper_ref.setCurrentIndex(max(0, i))
        self.paper_ref.blockSignals(False)

    def _paper_ref_color(self):
        """Couleur du papier de la page modèle (r, g, b), calculée une fois par page."""
        eid = self.paper_ref.currentData()
        if eid is None or eid not in self.win.page_entries:
            return None
        if eid not in self._paper_ref_cache:
            col = None
            path = self.win.get_highres_path_for_entry(self.win.page_entries[eid])
            img = QImage(path) if path else QImage()
            if not img.isNull():
                rot = self.win.page_entries[eid].get("rotation", 0) or 0
                if rot % 360:
                    img = img.transformed(QTransform().rotate(rot), Qt.TransformationMode.SmoothTransformation)
                col = paper_color(img.scaled(600, 600, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation), 0.5)
            self._paper_ref_cache[eid] = col
        return self._paper_ref_cache[eid]

    def on_paper_changed(self, *_):
        """Choix « Couleur du fond » ou page modèle modifié : aperçu mis à jour, une entrée d'historique."""
        mode = self.paper_combo.currentData()
        self.lb_paper_ref.setEnabled(mode == "match")
        self.paper_ref.setEnabled(mode == "match")
        self.ensure_flat()
        if mode == "white":
            self.params["paper"] = "white"
        elif mode == "match":
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            try:
                self.params["paper"] = self._paper_ref_color()
            finally:
                QApplication.restoreOverrideCursor()
        else:
            self.params["paper"] = None
        self.commit_params_history()
        self.refresh_display()

    def paper_settings(self):
        """Réglages de ce volet : transparence et couleur du fond, tels qu'affichés."""
        return {"ghost": self.params.get("ghost", 0), "paper": self.params.get("paper")}

    def apply_paper_everywhere(self):
        """Bouton « Appliquer à toutes les pages » du volet Fond et transparence."""
        self.ensure_flat()
        self.win.apply_params_to_pages(dict(DEFAULT_PARAMS, **self.paper_settings()), self.entry_id, parent=self.paper_win)

    def reset_paper(self):
        """Bouton « Réinitialiser » du volet Fond et transparence."""
        self.ensure_flat()
        if not self.params.get("ghost", 0) and not self.params.get("paper"):
            return
        self.push_history()
        self.params["ghost"], self.params["paper"] = 0, None
        self.baseline = dict(self.params)
        self.sync_controls()
        self.refresh_display()

    def toggle_adjust_window(self):
        """Bouton « Filtres et luminosité » : ouvre la fenêtre (à droite de la page) ou la referme."""
        if self.adjust_win.isVisible():
            self.adjust_win.hide()
            return
        self.adjust_win.show()
        corner = self.mapToGlobal(self.rect().topRight())
        self.adjust_win.move(max(0, corner.x() - self.adjust_win.width() - 24), corner.y() + 120)
        self.adjust_win.raise_()

    def _sync_tab_buttons(self):
        """Coche l'onglet actif (aucun pendant Rogner / Gommer)."""
        self.tab_annot.setChecked(self._side_n == 1)
        self.tab_text.setChecked(self._side_n == 2)

    def set_side_tab(self, n):
        """n : 0 = Rogner / Gommer (options du gommage), 1 = Annoter, 2 = Texte (les deux derniers partagent
        le même panneau)."""
        if self._side_n == n and (n > 0) == self.canvas.annot_mode:
            return
        self._side_n = n
        if n > 0:
            self._last_tab = n
        self.side_stack.setCurrentIndex(0 if n == 0 else 1)
        self._sync_tab_buttons()
        if n > 0:
            for b in (self.btn_capture, self.btn_erase, self.btn_copytext, self.btn_copyzone):
                b.blockSignals(True)
                b.setChecked(False)
                b.blockSignals(False)
            self.tool = None
            self.canvas.set_select_mode(False)
            self.canvas.set_brush_mode(False)
            self.erase_box.setVisible(False)
            self.canvas.annot_mode = True
            self.hint_label.setText("")
            if self.annot_tool not in self.ANNOT_TAB_TOOLS[n]:
                self.set_annot_tool("select")       # l'outil actif n'existe pas dans cet onglet
            self.update_annot_layout()
            self.refresh_annot_cursor()
        else:
            self.ensure_flat()
            self.canvas.annot_mode = False
            self.canvas.set_select_mode(self._zone_tool_on())
            self._apply_zone_mode()
            self.canvas.update()

    def refresh_annot_cursor(self):
        """Flèche pour l'outil Sélection, curseur de saisie (I) pour le texte, croix pour les autres outils."""
        shape = {"select": Qt.CursorShape.ArrowCursor, "text": Qt.CursorShape.IBeamCursor}.get(
            self.annot_tool, Qt.CursorShape.CrossCursor)
        self.canvas.setCursor(shape)

    def _table_panel_wanted(self):
        sel = getattr(self, "sel", None)
        return getattr(self, "annot_tool", "select") == "table" or (sel is not None and sel.get("type") == "table")

    def on_table_counts(self, _v=0):
        """Colonnes / Lignes : valeurs de l'outil et, si un tableau est sélectionné, nouvelle répartition de ses séparations."""
        t = self.sel
        if t is not None and t.get("type") == "table":
            cols, rows = self.sp_cols.value(), self.sp_rows.value()
            if (t.get("cols"), t.get("rows")) != (cols, rows):
                self.push_history()
                t["cols"], t["rows"] = cols, rows
                t["xs"], t["ys"] = table_even(cols), table_even(rows)
                self.canvas.update()

    def table_make_even(self):
        """Bouton « Répartir à égale distance » du tableau sélectionné."""
        t = self.sel
        if t is not None and t.get("type") == "table":
            self.push_history()
            t["xs"], t["ys"] = table_even(t.get("cols", 1)), table_even(t.get("rows", 1))
            self.canvas.update()

    def _hit_table_line(self, ip):
        """Trait d'un tableau sous ip : (tableau, axe, rang) ; axe « x » / « y » pour une séparation (rang = sa position
        dans la liste), « L », « R », « T », « B » pour un côté du cadre. Le tableau sélectionné est examiné d'abord."""
        tol = 6.0 / (self._scale() or 1.0)
        tables = [a for a in self.annots if a["type"] == "table"]
        if self.sel in tables:
            tables.remove(self.sel)
            tables.insert(0, self.sel)
        for t in tables:
            r = QRectF(t["pts"][0], t["pts"][-1]).normalized()
            if not r.adjusted(-tol, -tol, tol, tol).contains(ip):
                continue
            for i, fx in enumerate(t.get("xs", ())):
                if abs(ip.x() - (r.left() + fx * r.width())) <= tol:
                    return t, "x", i
            for i, fy in enumerate(t.get("ys", ())):
                if abs(ip.y() - (r.top() + fy * r.height())) <= tol:
                    return t, "y", i
            for axis, dist in (("L", abs(ip.x() - r.left())), ("R", abs(ip.x() - r.right())),
                               ("T", abs(ip.y() - r.top())), ("B", abs(ip.y() - r.bottom()))):
                if dist <= tol:
                    return t, axis, 0
        return None

    def _drag_table_line(self, hit, ip):
        """Tire un trait de tableau jusqu'à ip (une séparation reste entre ses voisines, un côté du cadre ne passe pas le côté opposé)."""
        t, axis, i = hit
        r = QRectF(t["pts"][0], t["pts"][-1]).normalized()
        gap = 0.01
        if axis in ("x", "y"):
            vals = list(t["xs" if axis == "x" else "ys"])
            span, start = (r.width(), r.left()) if axis == "x" else (r.height(), r.top())
            f = ((ip.x() if axis == "x" else ip.y()) - start) / max(span, 1.0)
            lo = vals[i - 1] + gap if i > 0 else gap
            hi = vals[i + 1] - gap if i + 1 < len(vals) else 1.0 - gap
            vals[i] = min(max(f, lo), hi)
            t["xs" if axis == "x" else "ys"] = tuple(vals)
            return
        l, tp, rr, b = r.left(), r.top(), r.right(), r.bottom()
        m = 12.0
        if axis == "L":
            l = min(ip.x(), rr - m)
        elif axis == "R":
            rr = max(ip.x(), l + m)
        elif axis == "T":
            tp = min(ip.y(), b - m)
        else:
            b = max(ip.y(), tp + m)
        t["pts"] = [QPointF(l, tp), QPointF(rr, b)]

    def set_annot_tool(self, key, keep_selection=False):
        """Choisit l'outil d'annotation actif (et prépare la détection des mots pour « Corriger »)."""
        self.annot_tool = key
        self._last_placed = None
        self.annot_buttons[key].setChecked(True)
        if key != "select" and self.annot_extra_select is not None:
            self.annot_extra_select.setChecked(False)
        if not keep_selection and key != "select":
            self.sel = None
        if key == "fix" and self._prepare_annot():
            self._ensure_fix_boxes()
        self.sync_annot_panel()
        self.update_annot_layout()
        self.refresh_annot_cursor()
        self.canvas.update()

    def _ensure_fix_boxes(self, quiet=False):
        """Repère les mots de la page (texte du PDF, sinon OCR) pour l'outil « Corriger ».
        quiet : pas de petite fenêtre « Détection du texte » (une fenêtre de progression est déjà ouverte)."""
        if self.base_pix is None:
            return
        key = (self.entry_id, self.base_pix.cacheKey())
        if key == self._fix_key:
            return
        self._fix_key = key
        self._fix_boxes = []
        self._fix_runs = []
        self._fix_source = "pdf"
        entry = self.win.page_entries.get(self.entry_id) or {}
        busy = None if quiet else Busy(self)
        if busy is not None:
            busy.show("Détection du texte de la page...\nMerci de patienter.")
        try:
            words = []
            if entry and not entry.get("is_image") and not self.pixel_dirty:
                words, self._fix_runs = bg_call(fix_words_and_fonts, entry["source_path"], entry["source_page"],
                                                self.base_pix.width(), self.base_pix.height())
            if not words:
                self._fix_source = "ocr"
                tmp = os.path.join(self.win.work_dir_obj.name, "fix-ocr.png")
                self.base_pix.save(tmp, "PNG")
                words = bg_call(fix_words_image, tmp)
                if entry and not entry.get("is_image") and entry.get("source_path") and not (self.rotation % 360):
                    # Page déjà retouchée (ou sans texte exploitable) : les mots viennent de l'OCR,
                    # mais les polices peuvent encore être lues dans le PDF d'origine (même taille de page).
                    self._fix_runs = bg_call(fix_font_runs, entry["source_path"], entry["source_page"],
                                             self.base_pix.width(), self.base_pix.height())
            self._fix_boxes = words
            if not words:
                self._fix_runs = []
        finally:
            if busy is not None:
                busy.hide()
        if not self._fix_boxes and shutil.which("tesseract") is None and not getattr(self.win, "_warned_no_ocr", False):
            self.win._warned_no_ocr = True           # une seule fois par session
            QMessageBox.information(
                self, "Corriger le texte",
                "Aucun texte lisible directement sur cette page : c'est une image (scan, ou page imprimée en image).\n\n"
                "Pour corriger du texte dans une image, il faut l'OCR (reconnaissance de texte) : "
                "installez le paquet « tesseract » et sa langue française (relancez install.sh, il s'en charge), "
                "puis rouvrez l'outil.\n\n"
                "En attendant, glissez un rectangle sur la zone pour écrire par-dessus.")

    def sync_annot_panel(self):
        """Remet curseur de taille et libellés d'accord avec l'outil ou la sélection."""
        size = self.sel["size"] if self.sel is not None else self.tool_size[self.annot_tool]
        kind = self.sel["type"] if self.sel is not None else self.annot_tool
        self.lb_size_name.setText("Épaisseur :" if kind in ("pen", "line", "arrow", "rect", "ellipse", "table") else "Taille :")
        self.sl_annot_size.blockSignals(True)
        if kind in ("line", "table"):
            self.sl_annot_size.setRange(1, 240)
            self.sl_annot_size.setValue(max(1, round(size / LINE_STEP)))
            self.lb_annot_size.setText(f"{size:g}".replace(".", ","))
        else:
            self.sl_annot_size.setRange(1, 60)
            self.sl_annot_size.setValue(int(size))
            self.lb_annot_size.setText(str(int(size)))
        self.sl_annot_size.blockSignals(False)
        tgt = self.sel if self.sel is not None else None
        alpha = (tgt.get("alpha", 100) if tgt is not None else self.tool_alpha.get(self.annot_tool, 100))
        self.sl_annot_alpha.blockSignals(True)
        self.sl_annot_alpha.setValue(int(alpha))
        self.sl_annot_alpha.blockSignals(False)
        self.lb_annot_alpha.setText(f"{int(alpha)} %")
        self.alpha_box.setVisible(kind in ALPHA_TYPES)
        self.std_colors.setVisible(kind != "highlight")
        self.fluo_colors.setVisible(kind == "highlight")
        self.hl_box.setVisible(kind == "highlight")
        if self.sel is not None and self.sel.get("type") == "highlight":
            self.hl_combo.blockSignals(True)
            self.hl_combo.setCurrentIndex(1 if self.sel.get("shape") == "box" else 0)
            self.hl_combo.blockSignals(False)
        self.btn_del_annot.setEnabled(self.sel is not None)
        if self.sel is not None and self.sel.get("type") == "table":       # le panneau montre les nombres du tableau sélectionné
            for sp, v in ((self.sp_cols, self.sel.get("cols", 1)), (self.sp_rows, self.sel.get("rows", 1))):
                sp.blockSignals(True)
                sp.setValue(v)
                sp.blockSignals(False)
        self.table_box.setVisible(self._table_panel_wanted())
        self.refresh_swatches()

    def refresh_swatches(self):
        """Entoure la pastille de la couleur en cours."""
        current = (self.sel["color"] if self.sel is not None else self.tool_color[self.annot_tool]).lower()
        for btn, hexa in self.color_buttons:
            border = "3px solid #2a82da" if hexa.lower() == current else "2px solid #808080"
            btn.setStyleSheet(f"QPushButton {{ background-color: {hexa}; border: {border}; "
                              "border-radius: 12px; min-width: 0; padding: 0; }")

    def _target(self):
        """Annotation visée par le curseur de taille : la sélectionnée, sinon le dernier élément posé avec l'outil
        actif (texte, tampon, signature, coche) tant qu'on n'a pas recliqué ailleurs : on le pose puis on ajuste
        sa taille au curseur, sans cadre de sélection. (La couleur et la forme, elles, ne visent que la sélection :
        les changer avant la pose suivante ne doit pas toucher à ce qui vient d'être posé.)"""
        if self.sel is not None:
            return self.sel
        a = getattr(self, "_last_placed", None)
        if a is not None and a in self.annots and a["type"] == self.annot_tool:
            return a
        return None

    def set_color(self, hexa):
        """Couleur de l'outil, et de l'annotation sélectionnée s'il y en a une."""
        self.tool_color[self.annot_tool] = hexa
        if self.sel is not None and self.sel["type"] not in ("sign", "image"):
            self.push_history()
            self.sel["color"] = hexa
        self.refresh_swatches()
        self.canvas.update()

    def pick_custom_color(self):
        """Choisir une couleur libre (bouton « + »)."""
        start = QColor(self.sel["color"] if self.sel is not None else self.tool_color[self.annot_tool])
        color = QColorDialog.getColor(start, self, "Choisir une couleur")
        if color.isValid():
            self.set_color(color.name())

    def on_hl_shape(self, _index=0):
        """Liste « Forme » du surligneur : change la forme du surlignage sélectionné (sinon, elle vaut pour les prochains)."""
        if self.sel is not None and self.sel.get("type") == "highlight":
            self.push_history()
            if self.hl_combo.currentData() == "box":
                self.sel["shape"] = "box"
                self.sel["pts"] = [self.sel["pts"][0], self.sel["pts"][-1]]
            else:
                self.sel.pop("shape", None)
            self.canvas.update()

    def on_mark_shape(self, _index=0):
        """Liste « Forme » : change la forme de la coche sélectionnée (sinon, elle vaut pour les prochaines)."""
        if self.sel is not None and self.sel["type"] == "mark":
            self.push_history()
            self.sel["shape"] = self.mark_combo.currentData() or "cross"
            self.canvas.update()

    def on_annot_alpha(self, value):
        """Curseur Opacité : outil courant et annotation visée (un seul pas d'annulation par geste)."""
        self.lb_annot_alpha.setText(f"{value} %")
        if self.annot_tool in ALPHA_TYPES:
            self.tool_alpha[self.annot_tool] = value
        tgt = self._target()
        if tgt is not None and tgt["type"] in ALPHA_TYPES:
            if getattr(self, "_last_prop", None) != (id(tgt), "alpha"):
                self.push_history()
                self._last_prop = (id(tgt), "alpha")
            if value >= 100:
                tgt.pop("alpha", None)
            else:
                tgt["alpha"] = value
        self.canvas.update()

    def on_annot_size(self, value):
        """Curseur Taille : outil courant et annotation sélectionnée (un seul pas d'annulation par geste)."""
        kind = self.sel["type"] if self.sel is not None else self.annot_tool
        if kind in ("line", "table"):
            value = round(value * LINE_STEP, 2)            # le trait avance par quarts : jusqu'à un quart d'unité (très fin)
            self.lb_annot_size.setText(f"{value:g}".replace(".", ","))
        else:
            self.lb_annot_size.setText(str(value))
        self.tool_size[self.annot_tool] = value
        tgt = self._target()
        if tgt is not None:
            if getattr(self, "_last_prop", None) != (id(tgt), "size"):
                self.push_history()          # un seul pas d'annulation par réglage de taille
                self._last_prop = (id(tgt), "size")
            tgt["size"] = value
        self.canvas.update()

    def toggle_loupe(self, on):
        """Affiche ou cache la loupe qui suit la souris."""
        self.canvas.loupe_source = self.loupe_pixmap if on else None
        self.canvas.update()

    def toggle_grid(self, on):
        """Affiche ou cache la grille d'alignement."""
        self.canvas.grid_on = bool(on)
        self.canvas.update()

    def loupe_pixmap(self):
        """Image agrandie par la loupe : la page pleine résolution si possible."""
        if self.base_pix is not None and not (self.rotation % 360) and params_are_default(self.params):
            return self.base_pix
        return self.canvas.pixmap()

    def _scale(self):
        """Rapport entre la taille affichée et la taille réelle de l'image."""
        if self.base_pix is None or self.base_pix.width() == 0:
            return 1.0
        return self.canvas.width() / float(self.base_pix.width())

    def _img_pt(self, pos):
        """Position à l'écran -> position dans l'image pleine résolution."""
        s = self._scale() or 1.0
        return QPointF(pos.x() / s, pos.y() / s)

    def _u(self):
        """Unité des annotations : 1/1000 du grand côté de la page (tailles indépendantes de la résolution)."""
        return max(self.base_pix.width(), self.base_pix.height()) / 1000.0

    def paint_overlay(self, painter):
        """Dessine les annotations et, pour « Corriger », les mots détectés et la zone tracée."""
        if self.annots and self.base_pix is not None:
            paint_annots(painter, self.annots, self._scale(), self.sel)
        if getattr(self, "_mask_preview", None) and self.base_pix is not None:
            sc = self._scale()
            painter.save()
            painter.setPen(QPen(QColor(220, 30, 30), 2))
            painter.setBrush(QColor(220, 30, 30, 70))
            for r in self._mask_preview:
                painter.drawRect(QRectF(r.x() * sc, r.y() * sc, r.width() * sc, r.height() * sc))
            painter.restore()
        if self.annot_tool == "fix" and self.base_pix is not None:
            sc = self._scale()
            painter.save()
            painter.setPen(QPen(QColor(42, 130, 218, 150), 1))
            painter.setBrush(QColor(42, 130, 218, 28))
            for r, _t in self._fix_boxes:
                painter.drawRect(QRectF(r.x() * sc, r.y() * sc, r.width() * sc, r.height() * sc))
            if self._fix_rect is not None:
                r = self._fix_rect
                painter.setPen(QPen(QColor("#2a82da"), 1.5, Qt.PenStyle.DashLine))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawRect(QRectF(r.x() * sc, r.y() * sc, r.width() * sc, r.height() * sc))
            painter.restore()

    def _prepare_annot(self):
        """Les annotations se placent sur la page « à plat » : rotation et
        réglages en cours sont d'abord figés dans l'image."""
        if self.base_pix is None:
            return False
        if (self.rotation % 360) or not params_are_default(self.params):
            return bool(self._destructive(lambda pix: pix))
        return True

    def _hit(self, ip):
        """Annotation sous le point ip (la plus récente d'abord), ou None."""
        margin = 8.0 / (self._scale() or 1.0)
        for a in reversed(self.annots):
            if annot_bounds(a).adjusted(-margin, -margin, margin, margin).contains(annot_local_point(a, ip)):
                return a
        return None

    def _hit_placed(self, ip):
        """Élément posé (texte, tampon, signature, coche) exactement sous ip, le plus récent d'abord, ou None."""
        sc = self._scale() or 1.0
        for a in reversed(self.annots):
            if a["type"] not in ("text", "stamp", "sign", "image", "mark"):
                continue
            # Un texte est un rectangle serré autour des lettres : on tolère quelques pixels autour, sinon un
            # double-clic légèrement à côté posait un nouveau texte (la boîte « Texte à écrire » s'ouvrait vide).
            margin = (7.0 if a["type"] in ("text", "stamp") else 2.0) / sc
            if annot_bounds(a).adjusted(-margin, -margin, margin, margin).contains(annot_local_point(a, ip)):
                return a
        return None

    def on_annot(self, kind, pos, mods):
        """Souris sur la page en mode annotation. Renvoie True si l'événement
        est pris en charge (sinon : déplacement de l'image)."""
        if self.base_pix is None:
            return False
        tool = self.annot_tool
        if kind == "press":
            self._last_placed = None
            if tool != "select" and not self._prepare_annot():
                return False
            ip = self._img_pt(pos)
            if tool == "fix":
                self._fix_start = ip
                self._fix_rect = QRectF(ip, ip)
                self.canvas.update()
                return True
            hit_placed = None
            if tool in ("text", "stamp", "sign", "image", "mark"):
                # Outil de pose actif : un clic SUR un élément déjà posé (texte, tampon, signature, coche) le
                # sélectionne pour le déplacer, au lieu d'en poser un autre par-dessus ; ailleurs, on pose.
                hit_placed = self._hit_placed(ip)
            self._tdrag = None
            self._idrag = None
            self._rdrag = False
            if (tool in ("select", "sign", "image") and self.sel is not None and self.sel in self.annots
                    and self.sel["type"] in ROTATABLE):
                rh, sc_ = rotation_handle(self.sel), self._scale() or 1.0
                if math.hypot(rh.x() - ip.x(), rh.y() - ip.y()) <= 9.0 / sc_:      # poignée ronde : rotation libre
                    self._rdrag = True
                    self._rdrag_moved = False
                    self._drag = None
                    self._drag_hist = False
                    self.push_history()
                    return True
            if tool == "select" and self.sel is not None and self.sel in self.annots and self.sel["type"] == "image":
                sc_ = self._scale() or 1.0
                for name, pt in image_handles(self.sel).items():
                    if abs(pt.x() - ip.x()) <= 8.0 / sc_ and abs(pt.y() - ip.y()) <= 8.0 / sc_:
                        self._idrag = (name, QRectF(annot_bounds(self.sel)))      # poignée de l'image sélectionnée
                        self._idrag_moved = False
                        self._drag = None
                        self._drag_hist = False
                        self.push_history()
                        return True
            if tool == "select":
                th = self._hit_table_line(ip)
                if th is not None:                      # un trait de tableau : on le tire sans déplacer le tableau
                    self.sel = th[0]
                    self._tdrag = th
                    self._tdrag_moved = False
                    self._drag = None
                    self._drag_hist = False
                    self.push_history()
                    self.sync_annot_panel()
                    self.canvas.update()
                    return True
            if tool == "select" or hit_placed is not None:
                hit = hit_placed if hit_placed is not None else self._hit(ip)
                self.sel = hit
                self._drag = ip if hit is not None else None
                self._drag_hist = hit is not None
                self._drag_moved = False
                if hit is not None:
                    self.push_history()
                self.sync_annot_panel()
                self.canvas.update()
                return hit is not None
            if tool in ("text", "stamp", "sign", "image", "mark"):
                self._place(tool, ip)
                return True
            a = {"type": tool, "pts": [ip], "color": self.tool_color[tool],
                 "size": self.tool_size[tool], "u": self._u()}
            if tool == "highlight" and self.hl_combo.currentData() == "box":
                a["shape"] = "box"
            if tool == "table":
                a["cols"], a["rows"] = self.sp_cols.value(), self.sp_rows.value()
                a["xs"], a["ys"] = table_even(a["cols"]), table_even(a["rows"])
            if tool in ALPHA_TYPES and self.tool_alpha.get(tool, 100) < 100:
                a["alpha"] = self.tool_alpha[tool]
            self.push_history()
            self.annots.append(a)
            self._cur = a
            self.sel = None
            self.update_buttons()
            self.canvas.update()
            return True
        ip = self._img_pt(pos)
        if tool == "fix":
            if kind == "move" and self._fix_start is not None:
                self._fix_rect = QRectF(self._fix_start, ip).normalized()
                self.canvas.update()
                return True
            if kind == "release" and self._fix_start is not None:
                self._fix_finish()
                return True
        if kind == "move":
            if getattr(self, "_rdrag", False) and self.sel is not None:
                annot_rotate_to(self.sel, ip, bool(mods & Qt.KeyboardModifier.ShiftModifier))
                self._rdrag_moved = True
            elif getattr(self, "_idrag", None) is not None:
                name, start = self._idrag
                image_resize(self.sel, name, ip, start)
                self._idrag = (name, QRectF(annot_bounds(self.sel)))
                self._idrag_moved = True
            elif getattr(self, "_tdrag", None) is not None:
                self._drag_table_line(self._tdrag, ip)
                self._tdrag_moved = True
            elif self._drag is not None and self.sel is not None:
                annot_move(self.sel, ip.x() - self._drag.x(), ip.y() - self._drag.y())
                self._drag_moved = True
                self._drag = ip
            elif self._cur is not None:
                a = self._cur
                if a["type"] == "highlight" and a.get("shape") == "box":
                    a["pts"] = [a["pts"][0], ip]
                elif a["type"] == "pen" or (a["type"] == "highlight" and not (mods & Qt.KeyboardModifier.ShiftModifier)):
                    last = a["pts"][-1]
                    if math.hypot(ip.x() - last.x(), ip.y() - last.y()) >= 1.5:
                        a["pts"].append(ip)
                elif a["type"] == "line":
                    a["pts"] = [a["pts"][0], snap_line_end(a["pts"][0], ip, bool(mods & Qt.KeyboardModifier.ShiftModifier))]
                else:
                    a["pts"] = [a["pts"][0], ip]
            self.canvas.update()
            return True
        if kind == "release":
            a = self._cur
            if getattr(self, "_rdrag", False):
                if not getattr(self, "_rdrag_moved", False) and self.history:
                    self.history.pop()          # simple clic sur la poignée : rien à annuler
                self._rdrag = False
                self.sync_annot_panel()
                self.update_buttons()
                self.canvas.update()
                return True
            if getattr(self, "_idrag", None) is not None:
                if not getattr(self, "_idrag_moved", False) and self.history:
                    self.history.pop()          # simple clic sur une poignée : rien à annuler
                self._idrag = None
                self.sync_annot_panel()
                self.update_buttons()
                self.canvas.update()
                return True
            if getattr(self, "_tdrag", None) is not None:
                if not getattr(self, "_tdrag_moved", False) and self.history:
                    self.history.pop()          # simple clic sur un trait : rien à annuler
                self._tdrag = None
                self.update_buttons()
                self.canvas.update()
                return True
            if a is not None and (a["type"] in ("arrow", "line", "rect", "ellipse", "redact", "table")
                                  or (a["type"] == "highlight" and a.get("shape") == "box")):
                d = math.hypot(a["pts"][-1].x() - a["pts"][0].x(), a["pts"][-1].y() - a["pts"][0].y())
                if d < 4.0 / (self._scale() or 1.0) and a in self.annots:
                    self.annots.remove(a)
                    if self.history:
                        self.history.pop()
            if a is not None and a["type"] == "table" and a in self.annots:
                r0 = QRectF(a["pts"][0], a["pts"][-1]).normalized()
                a["pts"] = [r0.topLeft(), r0.bottomRight()]
            if a is not None and a["type"] in ("line", "table") and a in self.annots:
                self._last_placed = a           # le trait qui vient d'être tracé suit tout de suite les curseurs d'épaisseur et d'opacité
            if getattr(self, "_drag_hist", False) and not getattr(self, "_drag_moved", False) and self.history:
                self.history.pop()      # simple clic de sélection : rien à annuler
            self._drag_hist = False
            self._cur = None
            self._drag = None
            if tool in ("text", "stamp", "sign", "image", "mark") and self.sel is not None and self.sel["type"] not in ROTATABLE:
                self.sel = None             # outil de pose : le cadre bleu de sélection ne reste pas affiché
                self.sync_annot_panel()
            self.update_buttons()
            self.canvas.update()
            return True
        if kind == "double" and tool in ("select", "text", "stamp", "sign", "image", "mark"):
            hit = self._hit(ip) if tool == "select" else self._hit_placed(ip)
            if hit is not None and hit["type"] in ("text", "stamp"):
                self.edit_text_annot(hit)
            return True
        return False

    def _fix_finish(self):
        """« Corriger le texte » : fin du clic ou du glissé (voir _fix_finish_inner). Si on corrige une ligne
        déjà corrigée, l'ancienne correction est retirée le temps de la fenêtre ; elle revient si on annule."""
        self._fix_removed = []
        try:
            self._fix_finish_inner()
        finally:
            rem = getattr(self, "_fix_removed", [])
            if rem:
                for i, b in rem:
                    self.annots.insert(min(i, len(self.annots)), b)
                self._fix_removed = []
                self.canvas.update()

    def _fix_finish_inner(self):
        """« Corriger le texte » : fin du clic ou du glissé. Trouve le ou les mots visés,
        la police d'origine, ouvre la fenêtre de correction et applique le résultat."""
        r = self._fix_rect if self._fix_rect is not None else QRectF()
        self._fix_start, self._fix_rect = None, None
        self.canvas.update()
        sc = self._scale() or 1.0
        words = self._fix_boxes or []
        if r.width() * sc < 6 and r.height() * sc < 6:          # simple clic : le mot touché
            hit = [w for w in words if w[0].adjusted(-3, -3, 3, 3).contains(r.center())]
            if not hit:
                return
            # Les rectangles de lignes serrées se chevauchent : on prend le mot dont le centre est le plus proche du clic.
            box, old = min(hit, key=lambda w: (w[0].center().y() - r.center().y()) ** 2 + (w[0].center().x() - r.center().x()) ** 2 * 0.05)
        else:                                                    # glissé : tous les mots entourés
            sel = []
            for rr, t in words:
                inter = rr.intersected(r)
                if inter.width() * inter.height() >= 0.5 * rr.width() * rr.height():
                    sel.append((rr, t))
            if sel:
                sel.sort(key=lambda w: (round(w[0].center().y() / max(w[0].height() * 0.6, 1)), w[0].x()))
                box = sel[0][0]
                for rr, _t in sel[1:]:
                    box = box.united(rr)
                old = " ".join(t for _r, t in sel)
            else:
                box, old = r, ""
        # Un texte déjà corrigé est visé : on repart de la page d'origine (l'ancienne correction est retirée
        # le temps de la fenêtre) avec le texte déjà écrit pré-rempli, au lieu de lire du texte qui n'existe plus.
        prev, prev_text = None, None
        c0 = r.center()
        for a0 in reversed(self.annots):
            if a0.get("fix") and a0.get("type") == "text" and a0.get("grp") and annot_bounds(a0).adjusted(-3, -3, 3, 3).contains(c0):
                prev = a0
                break
        if prev is not None:
            group = [(i, b) for i, b in enumerate(self.annots) if b.get("grp") == prev["grp"]]
            zone = annot_bounds(prev)
            for _i, b in group:
                zone = zone.united(annot_bounds(b))
            ws = self._fix_words_in(zone)
            if ws:
                ws.sort(key=lambda w: (round(w[0].center().y() / max(w[0].height() * 0.6, 1)), w[0].x()))
                box = ws[0][0]
                for rr, _t in ws[1:]:
                    box = box.united(rr)
                old = " ".join(t for _r, t in ws)
                prev_text = prev["text"]
                self._fix_removed = group
                ids = {id(b) for _i, b in group}
                self.annots[:] = [b for b in self.annots if id(b) not in ids]
            else:
                prev = None
        modes = [("Ce texte", box, old)]
        line = self._fix_line_of(box) if prev is None else None
        if line is not None and line[1].strip() != old.strip():
            modes.append(("Toute la ligne", line[0], line[1]))
        if self.base_pix is not None:
            # Image de travail = la page telle qu'elle apparaît (avec les corrections déjà faites) :
            # les couleurs, l'aperçu « Avant » et l'encre des lignes voisines en tiennent compte.
            self._fix_img = self._fix_work_image()
        det = self._fix_font_at(box)
        default_font, init_bold, det_name = False, False, None
        self._fix_italic = False
        self._fix_light = False
        self._fix_color = None
        self._fix_cc = {}
        self._fix_ink = {}
        self._fix_weight = 0
        font_raw = None
        font_note = "Police d'origine non détectée (scan, ou texte illisible dans cette page) : choisissez-la dans la liste si besoin."
        if det is not None:
            family, serif_guess, init_bold, self._fix_italic, self._fix_color, self._fix_light, raw_name = det
            default_font = family if family else serif_guess      # famille installée, sinon Times/Arial
            det_name = family
            font_raw = None if family else raw_name
            font_note = None if family else (
                f"La police d'origine ({re.sub('^[A-Z]{6}[+]', '', raw_name)}) n'est pas installée sur cet ordinateur : "
                "la plus proche est utilisée. L'installer donnerait un résultat identique.")
        if prev is not None:                 # on garde la police, le gras et l'italique choisis la première fois
            det_name, default_font = None, (prev.get("family") or bool(prev.get("serif")))
            init_bold = bool(prev.get("bold"))
            self._fix_italic = bool(prev.get("italic"))
            self._fix_light = bool(prev.get("light"))
            self._fix_color = None
            font_note, font_raw = None, None
        estimated = False
        g_others = []
        if (det is None or det[0] is None) and self._fix_img is not None and prev is None:
            # Police inconnue (scan) ou non installée : on cherche, parmi TOUTES les polices de l'ordinateur,
            # celle dont le dessin ressemble le plus au texte de la page.
            busy = Busy(self)
            busy.title = "Recherche de la police"
            busy.show("Recherche de la police la plus ressemblante...\nMerci de patienter.")
            gbox, gold = box, old
            if not old.strip():
                ref_near = self._fix_ref_words(box)      # mot non détecté : on imite la police du mot voisin
                if ref_near:
                    gbox, gold = ref_near[0]
            try:
                guess = self._fix_guess_font(gbox, gold)
            finally:
                busy.hide()
            if guess:
                g_fam, g_bold, g_italic, g_others = guess
                det_name, default_font, estimated = g_fam, g_fam, True
                init_bold = init_bold or g_bold
                self._fix_italic = self._fix_italic or g_italic
                what = f"« {g_fam} »" + (" en gras" if g_bold else "") + (" italique" if g_italic else "")
                near = f" Autres proches : {', '.join(g_others)}." if g_others else ""
                if det is None:
                    font_note = ("Police d'origine non détectée (scan, ou texte illisible dans cette page) : "
                                 f"{what} est la plus ressemblante parmi toutes les polices de votre ordinateur.{near} "
                                 "Changez-la dans la liste si besoin.")
                else:
                    font_note = (font_note or "") + (f" En attendant : {what} est la plus ressemblante parmi les polices installées.{near}")
        try:
            answer = ask_fix_text(self, modes, self._fix_preview, det_name, default_font, init_bold, self._fix_light,
                                  font_note, font_raw, estimated, self._fix_guess_font if self._fix_img is not None else None,
                                  g_others if estimated else None, prev_text)
        finally:
            self._fix_img = None
            self._fix_cc = None
            self._fix_ink = None
        if answer is None:
            self._fix_weight = 0
            return
        new, bold, serif, mode = answer
        _label, box, old = modes[mode]
        if new == old and bold == init_bold and serif == default_font and not self._fix_weight:
            self._fix_italic = False
            self._fix_weight = 0
            return
        if not old and not new.strip():
            return
        self._fix_apply(box, new, bold, serif, old)
        self._fix_italic = False
        self._fix_weight = 0

    # ---------- masquage automatique ----------

    def _ai_client(self):
        """(client Ollama prêt, '') ou (None, explication) : l'IA est facultative."""
        if not hasattr(pdf_ai, "OllamaClient"):
            return None, ""                  # assistant IA absent ou désactivé : formats connus seulement, rien à signaler
        if not pdf_ai.ai_enabled():
            return None, ("L'assistant IA n'est pas installé : seules les données à format connu sont cherchées "
                          "(les noms et adresses demandent l'assistant IA, option de l'installeur).")
        c = pdf_ai.OllamaClient(model=pdf_ai.ai_model())
        try:
            c.check()
        except pdf_ai.OllamaError as e:
            return None, f"Assistant IA indisponible ({e}) : seules les données à format connu sont cherchées."
        return c, ""

    def _automask_scan_current(self, client, busy=None):
        """Éléments sensibles de la page affichée : [{kind, text, boxes normalisées}] (coordonnées 0-1)."""
        if not self._prepare_annot():
            return [], None
        self._ensure_fix_boxes()
        boxes = list(self._fix_boxes)
        if boxes and self._fix_source == "ocr" and shutil.which("tesseract"):
            # Scan : seconde lecture « texte épars », qui retrouve ce que la lecture normale saute sur un
            # formulaire à cases (adresse, nom écrits dans un cadre) ; seuls les mots manquants sont ajoutés.
            try:
                tmp = os.path.join(self.win.work_dir_obj.name, "mask-ocr.png")
                self.base_pix.save(tmp, "PNG")
                extra = (busy.call if busy is not None else bg_call)(fix_words_image, tmp, 11)
                boxes, _n = merge_sparse_words(boxes, extra)
            except Exception:       # noqa: BLE001 - la lecture complémentaire est un plus, jamais un blocage
                pass
        words = [((r.x(), r.y(), r.width(), r.height()), t) for r, t in boxes]
        if not words:
            return [], None
        items, err = (busy.call if busy is not None else bg_call)(pdf_ai.detect_page, words, client)
        w, h = float(self.base_pix.width()), float(self.base_pix.height())
        for it in items:
            it["boxes"] = [(x / w, y / h, bw / w, bh / h) for x, y, bw, bh in it["boxes"]]
        return items, err

    def _automask_show(self, item):
        """Aperçu rouge de l'élément choisi dans la fenêtre de validation (change de page si besoin)."""
        if item["eid"] != self.entry_id:
            self.commit()
            self.load_entry(item["eid"], keep_zoom=True)
        w, h = self.base_pix.width(), self.base_pix.height()
        self._mask_preview = [QRectF(x * w, y * h, bw * w, bh * h) for x, y, bw, bh in item["boxes"]]
        self.canvas.update()

    def auto_mask(self, all_pages=False):
        if pdf_ai is None or self.base_pix is None:
            return
        start = self.entry_id
        eids = list(self.win.grid_order) if all_pages else [start]
        busy = Busy(self)
        busy.title = "Masquage automatique"
        busy.show("Recherche de l'assistant IA...\nMerci de patienter.")
        client, note = self._ai_client()
        found, ai_err = [], None
        try:
            for k, eid in enumerate(eids, 1):
                # Message clair sur ce qui se passe : au premier passage l'IA charge son modèle en mémoire.
                hint = ""
                if client is not None:
                    hint = ("\n\nL'assistant IA lit le texte. Au premier passage, il charge son modèle en mémoire : "
                            "cela peut prendre quelques secondes." if k == 1 else "\n\nL'assistant IA lit le texte.")
                busy.stage(f"Recherche des informations personnelles : page {k} sur {len(eids)}...{hint}\n"
                           "Merci de patienter.", 100.0 * (k - 1) / len(eids), 100.0 * k / len(eids))
                if eid != self.entry_id:
                    self.commit()
                    self.load_entry(eid, keep_zoom=True)
                order = self.win.grid_order
                items, err = self._automask_scan_current(client, busy)
                ai_err = ai_err or err
                for it in items:
                    it["eid"] = eid
                    it["page"] = order.index(eid) + 1 if eid in order else 0
                    it["on"] = pdf_ai.KIND_DEFAULT_ON.get(it["kind"], True)
                    found.append(it)
            busy.hide()                      # fermée avant toute boîte de dialogue
            if ai_err is not None:
                note = (note + " " if note else "") + f"L'assistant IA a rencontré un problème ({ai_err}) : résultats sans IA."
            if not found:
                if start != self.entry_id:
                    self.commit()
                    self.load_entry(start, keep_zoom=True)
                QMessageBox.information(self, "Masquage automatique",
                    "Aucune information personnelle reconnue." + (("\n\n" + note) if note else ""))
                return
            dlg = AutoMaskDialog(self, found, note, self._automask_show)
            ok = dlg.exec() == QDialog.DialogCode.Accepted
            self._mask_preview = []
            chosen = dlg.checked() if ok else []
            by_page = {}
            for it in chosen:
                by_page.setdefault(it["eid"], []).append(it)
            before = {}
            if by_page:
                self.commit()                # état de la page affichée enregistré avant de prendre la photo « avant »
                before = {e: dict(self.win.page_entries[e]) for e in by_page if e in self.win.page_entries}
            for eid, its in by_page.items():
                if eid != self.entry_id:
                    self.commit()
                    self.load_entry(eid, keep_zoom=True)
                if not self._prepare_annot():
                    continue
                self.push_history()
                w, h = self.base_pix.width(), self.base_pix.height()
                u = self._u()
                for it in its:
                    for x, y, bw, bh in it["boxes"]:
                        self.annots.append({"type": "redact", "color": "#000000", "size": 4, "u": u,
                                            "pts": [QPointF(x * w, y * h), QPointF((x + bw) * w, (y + bh) * h)]})
                self.update_buttons()
            if start != self.entry_id:
                self.commit()
                self.load_entry(start, keep_zoom=True)
            self.canvas.update()
            if chosen:
                npages = len(by_page)
                if npages > 1:
                    self.win.status_saved.setText(
                        f"✓ Masquage automatique : {len(chosen)} élément(s) masqué(s) sur {npages} pages "
                        "(bouton « Annuler le masquage » à côté, une fois la visionneuse fermée)")
                    self.win.offer_bulk_undo("Annuler le masquage", before)
                else:
                    self.win.status_saved.setText(f"✓ Masquage automatique : {len(chosen)} élément(s) masqué(s) "
                                                  "(Annuler pour revenir en arrière)")
        finally:
            busy.hide()
            self._mask_preview = []
            self.canvas.update()

    def _ai_page_words(self, quiet=False):
        """Mots de la page affichée [((x, y, w, h), texte)] et leur origine (« pdf » : vrai texte, « ocr »)."""
        self._ensure_fix_boxes(quiet=quiet)
        return [((r.x(), r.y(), r.width(), r.height()), t) for r, t in self._fix_boxes], self._fix_source

    def _fast_words(self, eids, busy, label):
        """Texte des pages d'un PDF numérique, lu directement dans le PDF (un seul passage en arrière-plan) sans afficher
        les pages dans la visionneuse : plus de clignotement, plus de ralentissement. Renvoie {id de page : mots} pour les
        pages qui ont du vrai texte ; les autres (scans, pages retouchées, page affichée) se lisent page par page."""
        jobs = []
        for eid in eids:
            e = self.win.page_entries.get(eid) or {}
            if eid == self.entry_id or e.get("is_image") or not e.get("source_path") or not e.get("thumb_path"):
                continue
            size = QImageReader(e["thumb_path"]).size()
            if size.isValid():
                jobs.append((eid, e["source_path"], e["source_page"], size.width(), size.height()))
        done, prog = {}, [0]

        def work():
            by_file = {}
            for eid, path, page, w, h in jobs:
                by_file.setdefault(path, []).append((eid, page, w, h))
            base = 0
            for path, items in by_file.items():                       # une seule lecture par fichier source
                found = fix_words_pdf_many(path, [(pg, w, h) for _e, pg, w, h in items],
                                           progress=lambda n, b=base: prog.__setitem__(0, b + n))
                base += len(items)
                for eid, pg, _w, _h in items:
                    words = found.get(pg)
                    if words:
                        done[eid] = [((r.x(), r.y(), r.width(), r.height()), t) for r, t in words]
        if jobs:
            bg_call(work, _tick=lambda: busy.show(f"{label} : page {min(prog[0] + 1, len(jobs))} sur {len(jobs)}..."))
        return done

    def open_form(self):
        """Bouton « Formulaire » de la visionneuse : ferme la visionneuse (retouches enregistrées) puis ouvre le
        formulaire du fichier d'où vient cette page."""
        win, eid = self.win, self.entry_id
        path = win.form_source_for(eid)
        page = (win.page_entries.get(eid) or {}).get("source_page")
        if path is None:
            QMessageBox.information(
                self, "Formulaire",
                "Cette page est une image : elle n'a pas de champs de formulaire.\n"
                "Pour la remplir, utilisez les outils « Texte » et « Coche » de l'onglet Texte.")
            return
        self.accept()
        QTimer.singleShot(0, lambda: win.open_form_dialog(path, page))

    def ai_proofread(self, all_pages=False):
        """Bouton « Relire (IA) » : relecture de l'OCR des scans, dans une fenêtre à deux volets."""
        title = "Relecture de l'OCR"
        if pdf_ai_review is None or self.base_pix is None:
            return
        client, note = self._ai_client()
        if client is None:
            QMessageBox.information(self, title, note or "L'assistant IA n'est pas disponible.")
            return
        start = self.entry_id
        eids = list(self.win.grid_order) if all_pages else [start]
        busy = Busy(self)
        busy.title = title
        pages, skipped, err = [], 0, None
        try:
            for k, eid in enumerate(eids, 1):
                busy.stage(f"Lecture et relecture du texte : page {k} sur {len(eids)}...\n\nL'OCR lit d'abord la "
                           "page, puis l'assistant IA relit le texte. Au premier passage, il charge son modèle en "
                           "mémoire : cela peut prendre quelques secondes.\nMerci de patienter.", 100.0 * (k - 1) / len(eids), 100.0 * k / len(eids))
                if eid != self.entry_id:
                    self.commit()
                    self.load_entry(eid, keep_zoom=True)
                words, source = self._ai_page_words(quiet=True)
                if source != "ocr" or not words:
                    skipped += 1
                    continue
                text, pos = pdf_ai.words_text(words)
                corrections = busy.call(pdf_ai.ai_ocr_corrections, text, client)
                order = self.win.grid_order
                pages.append({"label": f"Page {order.index(eid) + 1 if eid in order else k}", "text": text,
                              "corrections": corrections, "words": words, "pos": pos,
                              "image": self.base_pix.toImage()})
        except pdf_ai.OllamaError as e:
            err = str(e)
        finally:
            busy.hide()
            if start != self.entry_id:
                self.commit()
                self.load_entry(start, keep_zoom=True)
        if err:
            QMessageBox.warning(self, title, f"L'assistant IA a rencontré un problème : {err}")
            return
        if not pages:
            QMessageBox.information(
                self, title, "Cette page contient du vrai texte (elle n'est pas un scan) : son texte est exact, "
                "il n'y a rien à relire." if len(eids) == 1 else
                "Aucune de ces pages n'est un scan : leur texte est exact, il n'y a rien à relire.")
            return
        dlg = pdf_ai_review.ReviewDialog(self, pages, single=(len(pages) == 1))
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        base = os.path.splitext(os.path.basename(self.win.pdf_path or "document.pdf"))[0] or "document"
        folder = os.path.dirname(os.path.abspath(self.win.pdf_path)) if self.win.pdf_path else ""
        path = pdf_ai_review.save_text_as(self, dlg.result_text(), base + "-texte-corrigé", folder, bg_call)
        if path:
            self.win.status_saved.setText(f"✓ Texte relu enregistré : {os.path.basename(path)}")

    def ai_translate(self, all_pages=False):
        """Bouton « Traduire (IA) » : traduction du texte de la page (ou de toutes), langue au choix."""
        title = "Traduction"
        if pdf_ai_review is None or self.base_pix is None:
            return
        client, note = self._ai_client()
        if client is None:
            QMessageBox.information(self, title, note or "L'assistant IA n'est pas disponible.")
            return
        start = self.entry_id
        eids = list(self.win.grid_order) if all_pages else [start]
        busy = Busy(self)
        busy.title = title
        busy.show("Lecture du texte de la page...\nMerci de patienter.")
        paragraphs, source, err = [], ("", ""), None
        try:
            fast = self._fast_words(eids, busy, "Lecture du texte") if len(eids) > 1 else {}
            for k, eid in enumerate(eids, 1):
                busy.show(f"Lecture du texte : page {k} sur {len(eids)}...\nMerci de patienter.")
                if eid in fast:
                    words = fast[eid]
                else:
                    if eid != self.entry_id:
                        self.commit()
                        self.load_entry(eid, keep_zoom=True)
                    words, _src = self._ai_page_words(quiet=True)
                paragraphs += pdf_ai.split_paragraphs(pdf_ai.paragraph_text(words))
            if paragraphs:
                busy.show("L'assistant IA reconnaît la langue du document...\nAu premier passage, il charge son "
                          "modèle en mémoire : cela peut prendre quelques secondes.")
                try:
                    source = busy.call(pdf_ai.ai_detect_language, "\n\n".join(paragraphs), client)
                except pdf_ai.OllamaError as e:
                    err = str(e)
        finally:
            busy.hide()
            if start != self.entry_id:
                self.commit()
                self.load_entry(start, keep_zoom=True)
        if err:
            QMessageBox.warning(self, title, f"L'assistant IA a rencontré un problème : {err}")
            return
        if not paragraphs:
            QMessageBox.information(self, title, "Aucun texte trouvé à traduire sur cette page (ou ces pages).")
            return
        default, auto = "en", False
        if source[0] and source[0] != "fr":
            box = QMessageBox(self)
            box.setWindowTitle(title)
            box.setIcon(QMessageBox.Icon.Question)
            box.setText(f"Ce document est en {source[1].lower()}.\n\nVeux-vous le traduire en français ?")
            yes = box.addButton("Traduire en français", QMessageBox.ButtonRole.AcceptRole)
            other = box.addButton("Choisir une autre langue…", QMessageBox.ButtonRole.ActionRole)
            box.addButton("Annuler", QMessageBox.ButtonRole.RejectRole)
            box.exec()
            if box.clickedButton() is yes:
                default, auto = "fr", True
            elif box.clickedButton() is other:
                default = "fr"
            else:
                return
        base = os.path.splitext(os.path.basename(self.win.pdf_path or "document.pdf"))[0] or "document"
        folder = os.path.dirname(os.path.abspath(self.win.pdf_path)) if self.win.pdf_path else ""
        dlg = pdf_ai_review.TranslateDialog(self, paragraphs, source, client, bg_call, default,
                                            base, folder)
        if auto:
            QTimer.singleShot(200, dlg.start)
        dlg.exec()

    def ai_summarize(self):
        """Menu IA > « Résumer le document… » : lit le texte de toutes les pages, propose le type de document
        détecté, puis ouvre la fenêtre du résumé (pages citées cliquables, export en PDF)."""
        title = "Résumer le document"
        if pdf_ai_review is None or self.base_pix is None:
            return
        client, note = self._ai_client()
        if client is None:
            QMessageBox.information(self, title, note or "L'assistant IA n'est pas disponible.")
            return
        start = self.entry_id
        eids = list(self.win.grid_order)
        pages, err, kind = [], None, "autre"
        busy = Busy(self)
        busy.title = title
        busy.show("Lecture du texte du document...\nMerci de patienter.")
        try:
            fast = self._fast_words(eids, busy, "Lecture du texte")
            for k, eid in enumerate(eids, 1):
                busy.show(f"Lecture du texte : page {k} sur {len(eids)}...\nSur un scan, la lecture (OCR) prend "
                          "quelques secondes par page.")
                if eid in fast:
                    words = fast[eid]
                else:
                    if eid != self.entry_id:
                        self.commit()
                        self.load_entry(eid, keep_zoom=True)
                    words, _src = self._ai_page_words(quiet=True)
                pages.append((k, pdf_ai.paragraph_text(words)))
            sample = "\n\n".join(t for _n, t in pages if t.strip())[:3500]
            if sample.strip():
                busy.show("L'assistant IA reconnaît le type de document...\nAu premier passage, il charge son modèle "
                          "en mémoire : cela peut prendre quelques secondes.")
                try:
                    kind = busy.call(pdf_ai.ai_detect_doc_type, sample, client)
                except pdf_ai.OllamaError as e:
                    err = str(e)
        finally:
            busy.hide()
            if start != self.entry_id:
                self.commit()
                self.load_entry(start, keep_zoom=True)
        if err:
            QMessageBox.warning(self, title, f"L'assistant IA a rencontré un problème : {err}")
            return
        if sum(len(t.strip()) for _n, t in pages) < 40:
            QMessageBox.information(self, title, "Aucun texte lisible n'a été trouvé dans ce document : il n'y a rien à résumer.")
            return
        names = pdf_ai.DOC_TYPES
        opt = pdf_ai_review.SummaryOptionsDialog(
            self, kind, tr("L'IA pense que ce document est : « %s ». "
                           "Si ce n'est pas le cas, choisissez le bon type ci-dessous.") % tr(names.get(kind, names['autre'])), len(eids))
        if opt.exec() != QDialog.DialogCode.Accepted:
            return
        doc_type, length = opt.choice()
        rubriques = opt.rubriques()
        if doc_type == "perso" and not rubriques:
            QMessageBox.information(self, title, "Écris au moins une rubrique (une par ligne) pour le type « Personnalisé ».")
            return
        base = os.path.splitext(os.path.basename(self.win.pdf_path or "document.pdf"))[0] or "document"
        folder = os.path.dirname(os.path.abspath(self.win.pdf_path)) if self.win.pdf_path else ""

        def goto(n):
            if 1 <= n <= len(eids) and eids[n - 1] != self.entry_id:
                self.commit()
                self.load_entry(eids[n - 1], keep_zoom=True)

        dlg = pdf_ai_review.SummaryDialog(self, pages, doc_type, length, client, bg_call, base, folder, goto, len(eids),
                                          rubriques)
        self._summary_dlg = dlg                      # fenêtre non bloquante : la visionneuse reste utilisable derrière
        dlg.show()
        QTimer.singleShot(200, dlg.start)

    def _fix_neighbour_ink(self, cover, box, bg, img):
        """Encre des lignes voisines que la zone effacée (cover) recouvrirait à tort.

        Le rectangle d'un mot (donné par le PDF) est souvent plus haut que l'interligne : sur un
        texte serré, il déborde sur la ligne du dessus ou du dessous (points des i, hampes des
        l, queues des p…). On repère ces morceaux d'encre pour les remettre par-dessus l'effacement.
        En bas : tout ce qui, sous la ligne de base, n'est pas relié aux lettres de la ligne
        (queues de p, g, y…) appartient à la ligne du dessous. En haut : ce qui vient d'en haut
        sans toucher nos lettres appartient à la ligne du dessus.
        Renvoie (QImage transparente avec l'encre à restituer, coin haut-gauche) ou None."""
        words = getattr(self, "_fix_boxes", None) or []
        has_up = has_down = False
        for rr, _t in words:
            if rr.right() < box.left() or rr.left() > box.right():
                continue
            if rr.center().y() < box.center().y() - 0.25 * box.height() and rr.bottom() > box.top():
                has_up = True
            elif rr.center().y() > box.center().y() + 0.25 * box.height() and rr.top() < box.bottom():
                has_down = True
        if not (has_up or has_down):
            return None
        W, H = img.width(), img.height()
        X0, X1 = max(0, int(cover.left())), min(W - 1, int(math.ceil(cover.right())))
        Y0, Y1 = max(0, int(cover.top())), min(H - 1, int(math.ceil(cover.bottom())) - 1)
        if X1 <= X0 or Y1 <= Y0:
            return None
        bgl = bg.lightness()

        def lum(px):
            """Luminosité 0..255 d'un pixel (même définition que QColor.lightness), sans objet QColor."""
            r, g, b = (px >> 16) & 255, (px >> 8) & 255, px & 255
            return (max(r, g, b) + min(r, g, b)) // 2

        # Profil d'encre par rangée (échantillonné) pour situer le corps des lettres.
        step = max(1, (X1 - X0) // 400)
        cols = range(X0, X1 + 1, step)
        ink = {y: sum(1 for x in cols if abs(lum(img.pixel(x, y)) - bgl) > 70)
               for y in range(Y0, Y1 + 1)}
        peak = max(ink.values())
        if peak <= 0:
            return None
        # Centre de NOTRE ligne : la rangée la plus chargée près du milieu du rectangle.
        c0 = int(box.center().y())
        near = [y for y in range(max(Y0, c0 - int(box.height() * 0.25)), min(Y1, c0 + int(box.height() * 0.25)) + 1)]
        mid = max(near, key=lambda y: ink[y]) if near else min(max(c0, Y0), Y1)

        def body_end(rows):
            """Rangée où finit le corps de nos lettres, en s'éloignant du centre (rows). Entre deux
            lignes il y a un creux d'encre (queues de lettres, espace) ; on y repère la sortie du corps."""
            vals = [ink[y] for y in rows]
            low = min(vals[0], peak)
            entered = False
            for n in vals:
                if n < 0.3 * peak:
                    entered = True
                if entered and n > 0.6 * peak:
                    break                       # on entre dans le corps de la ligne voisine
                low = min(low, n)
            if not entered:
                return None                     # le corps des lettres couvre toute la zone
            for y, n in zip(rows, vals, strict=False):
                if n <= low + 0.12 * (peak - low) and n < 0.3 * peak:
                    return y
            return None

        base = body_end(list(range(mid, Y1 + 1)))
        xtop = body_end(list(range(mid, Y0 - 1, -1)))

        def components(ya, yb):
            """Composantes d'encre (8 voisins) dans les rangées ya..yb : liste de (pixels, touche_haut, touche_bas)."""
            dark = set()
            for y in range(ya, yb + 1):
                for x in range(X0, X1 + 1):
                    if abs(lum(img.pixel(x, y)) - bgl) > 40:
                        dark.add((x, y))
            comps = []
            while dark:
                seed = dark.pop()
                stack, pix = [seed], [seed]
                while stack:
                    cx, cy = stack.pop()
                    for dx in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            q = (cx + dx, cy + dy)
                            if q in dark:
                                dark.discard(q)
                                stack.append(q)
                                pix.append(q)
                comps.append((pix, any(y == ya for _x, y in pix), any(y == yb for _x, y in pix)))
            return comps

        theirs = []
        if has_down and base is not None and base < Y1:
            for pix, top, _bot in components(base, Y1):
                if not top:                 # pas relié au corps de notre ligne : c'est la ligne du dessous
                    theirs += pix
        if has_up and xtop is not None and xtop > Y0:
            for pix, top, bot in components(Y0, xtop):
                if top and not bot:         # arrive d'en haut sans toucher nos lettres : ligne du dessus
                    theirs += pix
        if not theirs:
            return None
        out = QImage(X1 - X0 + 1, Y1 - Y0 + 1, QImage.Format.Format_ARGB32)
        out.fill(0)
        for (px, py) in theirs:             # l'encre + 1 pixel autour (bords adoucis)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    x, y = px + dx, py + dy
                    if X0 <= x <= X1 and Y0 <= y <= Y1:
                        out.setPixel(x - X0, y - Y0, img.pixel(x, y) | 0xFF000000)
        return out, QPointF(X0, Y0)

    def _fix_room_right(self, box):
        """Largeur disponible à partir du bord gauche de box, sur sa ligne : jusqu'au mot
        suivant (moins un espace) ou, s'il n'y en a pas, jusqu'à la marge de droite."""
        words = self._fix_boxes or []
        gap = max(3.0, box.height() * 0.25)
        limit = None
        for rr, t in words:
            if not re.search(r"\w", t) or rr.width() < 0.35 * rr.height():
                continue            # tache ou point isolé reconnu comme un « mot » sur un scan : ce n'est pas un obstacle
            same_line = _same_text_line(rr, box)
            if same_line and rr.left() >= box.right() - 1 and (limit is None or rr.left() < limit):
                limit = rr.left()
        if limit is not None:
            return max(box.width(), limit - gap - box.x())
        page_w = self.base_pix.width() if self.base_pix is not None else box.right()
        # Rien à droite sur la ligne : on peut écrire jusqu'au bord de la page (petite marge), pas seulement
        # jusqu'à la fin de la ligne la plus longue. Le texte garde ainsi la taille du reste du document.
        right = page_w - max(6.0, page_w * 0.02)
        return max(box.width(), right - box.x())

    def edit_text_annot(self, a):
        """Modifie un texte ou un tampon déjà posé : texte, gras, police à petits traits,
        avec effet immédiat sur la page ; Annuler remet tout comme avant."""
        orig = {k: a.get(k) for k in ("text", "bold", "serif", "family", "size")}
        before = self.snapshot()

        def live(text, bold, serif):
            a["text"] = text if text.strip() else orig["text"]
            if a["type"] != "stamp":
                a["bold"] = bold
            a["serif"] = serif if isinstance(serif, bool) else False
            if isinstance(serif, str):
                a["family"] = serif
            else:
                a.pop("family", None)
            self.canvas.update()

        def live_size(n):
            a["size"] = n
            self.canvas.update()

        res = ask_edit_text(self, a, live, live_size)
        if res is None or not res[0].strip():
            for k, v in orig.items():
                if v is None:
                    a.pop(k, None)
                else:
                    a[k] = v
            self.canvas.update()
            return
        if all((a.get(k) or None) == (orig[k] or None) for k in orig):
            return          # rien n'a changé : pas d'entrée d'historique
        after = {k: a.get(k) for k in orig}
        for k, v in orig.items():          # l'historique garde l'état d'avant
            if v is None:
                a.pop(k, None)
            else:
                a[k] = v
        self.history.append(before)
        self._trim_history()
        self.redo_stack.clear()
        for k, v in after.items():
            if v is not None:
                a[k] = v
        self.update_buttons()
        self.canvas.update()

    def _fix_guess_font(self, box, old):
        """Police installée la plus ressemblante au texte de la zone (voir guess_font_family), d'après ses mots
        les plus larges. Sert pour un scan (police inconnue) comme pour un PDF dont la police n'est pas installée."""
        img = self._fix_img
        words = self._fix_words_in(box)
        cand = [(rr, t) for rr, t in words if len(t) >= 4 and t.isalpha()]
        cand.sort(key=lambda w: -w[0].width())
        if not cand and len(words) == 1 and len(old.strip()) >= 3:
            cand = words
        if not cand:
            return None
        try:
            bg, _fg = fix_sample_colors(img, cand[0][0])
            items = []
            for rr, t in cand[:3]:
                base = self._fix_baseline_of(rr, bg, img)
                if base is not None:
                    items.append((rr, t, base))
            return guess_font_family(img, items, bg) if items else None
        except Exception:
            return None

    def _fix_work_image(self):
        """Page telle qu'elle apparaît (corrections déjà faites comprises), en RGB32."""
        img = self.base_pix.toImage().convertToFormat(QImage.Format.Format_RGB32)
        if self.annots:
            pt = QPainter(img)
            paint_annots(pt, self.annots, 1.0)
            pt.end()
        return img

    def _fix_baseline_of(self, rect, bg, img):
        """Rangée de la ligne de base du texte dans rect (dernière rangée bien chargée en encre), ou None."""
        W, H = img.width(), img.height()
        xa, xb = max(0, int(rect.left())), min(W - 1, int(math.ceil(rect.right())))
        ya, yb = max(0, int(rect.top()) - 2), min(H - 1, int(math.ceil(rect.bottom())) + 2)
        if xb <= xa or yb <= ya:
            return None
        bgl = bg.lightness()
        counts = []
        for y in range(ya, yb + 1):
            counts.append(sum(1 for x in range(xa, xb + 1) if abs(QColor(img.pixel(x, y)).lightness() - bgl) > 70))
        top = max(counts)
        if top <= 0:
            return None
        last = max(i for i, n in enumerate(counts) if n >= 0.4 * top)
        return ya + last + 1.0

    def _fix_words_in(self, box):
        """Mots (rectangle, texte) de la page dont le centre est dans box."""
        zone = box.adjusted(-2, -2, 2, 2)
        words = [(rr, t) for rr, t in (self._fix_boxes or []) if zone.contains(rr.center())]
        if len(words) >= 3:
            # Sur un rectangle haut (icônes), le bord d'une ligne voisine peut entrer dans la zone :
            # on ne garde que les mots alignés sur la ligne majoritaire.
            tops = sorted(rr.top() for rr, _t in words)
            hs = sorted(rr.height() for rr, _t in words)
            mt, mh = tops[len(tops) // 2], hs[len(hs) // 2]
            words = [(rr, t) for rr, t in words if abs(rr.top() - mt) <= 0.45 * mh]
        return words

    def _fix_ref_words(self, box):
        """Mots de référence quand le rectangle tracé à la main ne contient AUCUN mot détecté (chiffre manqué
        par l'OCR…) : les mots voisins de la même ligne, les plus proches d'abord. Ils donnent la taille du
        texte, la ligne de base et la police à imiter."""
        words = [(rr, t) for rr, t in (self._fix_boxes or [])
                 if len(t.strip()) >= 2 and not rr.intersects(box) and _same_text_line(rr, box)]
        words.sort(key=lambda w: abs(w[0].center().x() - box.center().x()))
        return words[:6]

    def _fix_typical_box(self, box, words=None):
        """Rectangle du TEXTE de la zone, sans les pastilles d'icônes. Quand une ligne contient de
        petites images (touches « shift », « EXE »…) leur rectangle est plus haut que les lettres :
        l'union de tous les mots dépasse sur les lignes voisines. Ici on prend la hauteur et la
        position habituelles (médianes) des mots, pour régler la taille et la place du nouveau texte."""
        words = self._fix_words_in(box) if words is None else words
        if len(words) < 3:
            return QRectF(box)
        tops = sorted(rr.top() for rr, _t in words)
        heights = sorted(rr.height() for rr, _t in words)
        top, height = tops[len(tops) // 2], heights[len(heights) // 2]
        if height <= 0 or height >= box.height():
            return QRectF(box)
        # Rectangles de texte numérique : presque tous de la même hauteur. Sur un scan (OCR), chaque
        # mot est cerné au plus près de ses lettres et les hauteurs varient : on garde alors la zone entière.
        same = sum(1 for h in heights if abs(h - height) <= 0.06 * height)
        if same < 0.6 * len(heights):
            return QRectF(box)
        return QRectF(box.x(), top, box.width(), height)

    def _fix_build(self, box, new, bold=False, serif=False, old="", grp=0, img=None, italic=False):
        """Prépare les deux annotations d'une correction (zone effacée + nouveau texte)
        sans rien modifier à la page : sert à l'appliquer et à l'aperçu en direct."""
        if img is None:
            img = self._fix_work_image()
        italic = italic or getattr(self, "_fix_italic", False)
        cache = getattr(self, "_fix_cc", None)
        ckey = (round(box.x()), round(box.y()), round(box.width()), round(box.height()))
        if cache is not None and ckey in cache:
            bg, fg = cache[ckey]            # couleurs déjà mesurées pour cette zone : pas besoin de relire les pixels
        else:
            bg, fg = fix_sample_colors(img, box)
            if cache is not None:
                cache[ckey] = (bg, fg)
        exact = getattr(self, "_fix_color", None)      # couleur exacte lue dans le PDF numérique
        if exact:
            fg = QColor(exact)
        cover = QRectF(box).adjusted(-1.5, -1, 1.5, 1)
        line_words = self._fix_words_in(box)
        tb = self._fix_typical_box(box, line_words)          # hauteur du texte, sans les rectangles trop hauts des icônes
        ref_words = self._fix_ref_words(box) if (not old.strip() and not line_words) else []
        tbt = tb                                             # rectangle du NOUVEAU texte (le blanc effacé reste tb)
        if ref_words:
            # Mot non détecté, rectangle tracé à la main : le texte prend la hauteur des mots voisins de la ligne
            # (et non celle du rectangle, souvent plus haut que les chiffres).
            hs = sorted(rr.height() for rr, _t in ref_words)
            tps = sorted(rr.top() for rr, _t in ref_words)
            tbt = QRectF(box.x(), tps[len(tps) // 2], box.width(), hs[len(hs) // 2])
        if tb.height() < box.height():
            pad_v = max(1.0, tb.height() * 0.12)
            cover.setTop(max(cover.top(), tb.top() - pad_v))
            cover.setBottom(min(cover.bottom(), tb.bottom() + pad_v))
        u = self._u()
        self._fix_last_shrink = 1.0              # lu par la fenêtre : avertit quand le texte doit être réduit
        self._fix_last_overflow = False
        made = [{"type": "redact", "pts": [cover.topLeft(), cover.bottomRight()],
                 "color": bg.name(), "size": 4, "u": u, "grp": grp}]
        if new.strip():
            a = {"type": "text", "pos": QPointF(box.x(), tbt.y()), "text": new, "color": fg.name(),
                 "size": max(6.0, tbt.height() * 0.9) / u, "u": u, "grp": grp,
                 "bold": bold, "serif": serif if isinstance(serif, bool) else False, "fix": True}
            if isinstance(serif, str):
                a["family"] = serif
            if italic:
                a["italic"] = True
            if getattr(self, "_fix_light", False):
                a["light"] = True
            old_w = box.width()
            if ref_words:
                # Pas d'ancien texte à mesurer : on règle la taille d'après les mots voisins, comme pour une ligne détectée.
                fm0 = QFontMetricsF(annot_font(a))
                ratios = sorted(rr.width() / fm0.horizontalAdvance(t) for rr, t in ref_words
                                if len(t) >= 3 and fm0.horizontalAdvance(t) > 0)
                if len(ratios) >= 2:
                    a["size"] *= min(1.6, max(0.75, ratios[len(ratios) // 2]))
            elif old.strip() and old_w > 0:
                # Calibrage : on règle la taille pour que l'ANCIEN texte, écrit dans la police
                # choisie, ait la largeur qu'il avait. Le nouveau texte prend alors la même taille
                # réelle que le reste de la ligne (au plus ±25 % de l'estimation).
                fm0 = QFontMetricsF(annot_font(a))
                ratios = sorted(rr.width() / fm0.horizontalAdvance(t) for rr, t in line_words
                                if len(t) >= 3 and fm0.horizontalAdvance(t) > 0)
                if len(line_words) >= 3 and len(ratios) >= 2:
                    k = ratios[len(ratios) // 2]      # plusieurs mots : médiane, car les icônes faussent la largeur totale
                else:
                    w_old = fm0.horizontalAdvance(old.strip())
                    k = old_w / w_old if w_old > 0 else 1.0
                # Sur un scan, le rectangle d'un mot est collé aux lettres (sans la place des hampes) : l'estimation
                # de départ est trop petite, d'où une marge de correction plus large qu'avant (0,8 – 1,25).
                a["size"] *= min(1.6, max(0.75, k))
            # Épaisseur : mesurée UNE fois à la taille calibrée (avant tout rétrécissement dû à un texte plus long),
            # pour que la frappe reste fluide (la mesure coûte ~0,5 s sur une ligne entière).
            if old.strip():
                ibox, iold = box, old                  # mesure sur le mot le plus large (pas sur les icônes ni les flèches)
                cand = [(rr, t) for rr, t in line_words if len(t) >= 4 and t.isalpha()]
                if len(line_words) >= 3 and cand:
                    ibox, iold = max(cand, key=lambda w: w[0].width())
                ratio = self._fix_ink_ratio(ibox, iold, a, bg, QColor(a["color"]), img)
                if ratio > 1.1 and a.get("light"):
                    # Notre texte « Light » est plus pâle que l'original : on passe en graisse normale.
                    a.pop("light", None)
                    ratio = self._fix_ink_ratio(ibox, iold, a, bg, QColor(a["color"]), img)
                if ratio < 0.85:      # notre police trace des traits nettement plus épais : on allège un peu l'encre
                    k = max(0.8, ratio)
                    c0 = QColor(a["color"])
                    a["color"] = QColor(round(bg.red() + (c0.red() - bg.red()) * k),
                                        round(bg.green() + (c0.green() - bg.green()) * k),
                                        round(bg.blue() + (c0.blue() - bg.blue()) * k)).name()
            width = QFontMetricsF(annot_font(a)).horizontalAdvance(new)
            if old_w and width > old_w * 1.02:
                # Texte plus long que l'ancien : on agrandit la zone effacée vers la droite,
                # jusqu'au mot suivant de la ligne (ou à la marge de droite de la page).
                avail = self._fix_room_right(box)
                if width <= avail:
                    cover.setRight(box.x() + width + 1.5)
                else:                         # vraiment pas la place : on réduit (au plus de moitié)
                    self._fix_last_shrink = max(0.5, avail / width)
                    self._fix_last_overflow = avail / width < 0.5
                    a["size"] *= max(0.5, avail / width)
                    width = QFontMetricsF(annot_font(a)).horizontalAdvance(new)
                    cover.setRight(box.x() + min(width, avail) + 1.5)
                made[0]["pts"] = [cover.topLeft(), cover.bottomRight()]
            fm = QFontMetricsF(annot_font(a))
            a["pos"] = QPointF(box.x(), tbt.y() + (tbt.height() - fm.height()) / 2)
            ibox = ibox if old.strip() else (ref_words[0][0] if ref_words else box)    # mot dont on copie la ligne de base
            if old.strip() or ref_words:
                # Même ligne de base que l'ancien texte (mesurée sur l'image), au lieu d'un simple centrage :
                # sinon un texte un peu plus haut ou plus bas que l'original chevauche la ligne voisine.
                bkey = ("base", ckey)
                if cache is not None and bkey in cache:
                    base = cache[bkey]
                else:
                    base = self._fix_baseline_of(ibox, bg, img)
                    if cache is not None:
                        cache[bkey] = base
                if base is not None:
                    a["pos"] = QPointF(box.x(), base - annot_baseline_offset(a))
            wt = getattr(self, "_fix_weight", 0)       # curseur « Épaisseur » de la fenêtre (-5 … +5)
            if wt > 0:
                a["embolden"] = wt * 0.004 * max(4, round(a["size"] * a["u"]))
            elif wt < 0:
                c0 = QColor(a["color"])
                k = 1 + wt * 0.1
                a["color"] = QColor(round(bg.red() + (c0.red() - bg.red()) * k),
                                    round(bg.green() + (c0.green() - bg.green()) * k),
                                    round(bg.blue() + (c0.blue() - bg.blue()) * k)).name()
            made.append(a)
        # Sur un texte serré, ne pas effacer l'encre des lignes voisines (voir _fix_neighbour_ink).
        fin = QRectF(made[0]["pts"][0], made[0]["pts"][1]).normalized()
        fin.setRight(max(fin.right(), box.x() + self._fix_room_right(box) + 1.5))   # étendue maximale : calcul fait une seule fois
        kkey = ("keep", ckey)
        if cache is not None and kkey in cache:
            keep = cache[kkey]
        else:
            keep = self._fix_neighbour_ink(fin, tb, bg, img)
            if cache is not None:
                cache[kkey] = keep
        if keep:
            made[0]["keep"], made[0]["keep_pos"] = keep
        return made

    def _fix_ink_ratio(self, box, old, a, bg, fg, img):
        """Quantité d'encre de l'ancien mot (dans l'image) / quantité d'encre du même mot
        écrit avec notre police. < 1 : notre texte serait plus gras que l'original."""
        cache = getattr(self, "_fix_ink", None)
        key = (round(box.x()), round(box.y()), round(box.width()), round(box.height()),
               a.get("family"), bool(a.get("bold")), bool(a.get("light")), bool(a.get("italic")),
               round(a["size"], 2), old)
        if cache is not None and key in cache:
            return cache[key]
        ratio = 1.0
        try:
            bw = max(1, int(math.ceil(box.width())) + 2)
            bh = max(1, int(math.ceil(box.height())) + 2)
            def ink(im, ref):
                tot = 0
                step = max(1, int(math.sqrt(bw * bh / 40000.0)))
                for y in range(0, im.height(), step):
                    for x in range(0, im.width(), step):
                        c = QColor(im.pixel(x, y))
                        tot += max(0, ref.lightness() - c.lightness())
                return tot
            x0, y0 = int(box.x()) - 1, int(box.y()) - 1
            orig = img.copy(x0, y0, bw, bh)
            ref = QImage(bw, bh, QImage.Format.Format_RGB32)
            ref.fill(bg)
            b = dict(a); b["text"] = old.strip(); b["pos"] = QPointF(1, 1 + (box.height() - QFontMetricsF(annot_font(a)).height()) / 2)
            pt = QPainter(ref)
            paint_annots(pt, [b], 1.0)
            pt.end()
            i_old, i_new = ink(orig, bg), ink(ref, bg)
            if i_new > 0 and i_old > 0:
                ratio = i_old / i_new
        except Exception:
            ratio = 1.0
        if cache is not None:
            cache[key] = ratio
        return ratio

    def _fix_font_at(self, box):
        """Police d'origine du texte sous box, ou None si inconnue. Sinon un tuple :
        (famille installée ou None, petits traits ?, gras, italique, couleur exacte
        ou None, fine (Light), nom de la police dans le PDF)."""
        c = box.center()
        for rect, fam, is_bold, is_italic, color in getattr(self, "_fix_runs", []) or []:
            if rect.adjusted(-2, -2, 2, 2).contains(c):
                family, serif = resolve_pdf_font(fam)
                low = fam.lower()
                is_bold = is_bold or any(k in low for k in ("bold", "black", "heavy", "semibold"))
                light = any(k in low for k in ("light", "thin", "extralight", "ultralight")) and not is_bold
                return family, serif, is_bold, is_italic or ("italic" in low or "oblique" in low), color, light, fam
        return None

    def _fix_line_of(self, box):
        """Toute la ligne qui contient la zone box : (rectangle, texte), ou None.
        On s'arrête aux grands vides (autre colonne)."""
        words = [(rr, t) for rr, t in (self._fix_boxes or [])
                 if _same_text_line(rr, box)]
        if not words:
            return None
        words.sort(key=lambda w: w[0].left())
        maxgap = 2.5 * max(box.height(), 1.0)
        idx = [i for i, (rr, _t) in enumerate(words) if rr.intersects(box)]
        if not idx:
            return None
        lo = hi = idx[0]
        for i in idx:
            lo, hi = min(lo, i), max(hi, i)
        while lo > 0 and words[lo][0].left() - words[lo - 1][0].right() <= maxgap:
            lo -= 1
        while hi < len(words) - 1 and words[hi + 1][0].left() - words[hi][0].right() <= maxgap:
            hi += 1
        part = words[lo:hi + 1]
        rect = part[0][0]
        for rr, _t in part[1:]:
            rect = rect.united(rr)
        return rect, " ".join(t for _r, t in part)

    def _fix_preview(self, box, new, bold, serif, old):
        """Images « avant » et « après » du passage corrigé, pour l'aperçu en direct."""
        if self.base_pix is None:
            return None, None
        tb = self._fix_typical_box(box)                  # seulement la ligne, sans déborder sur les voisines
        pad = max(3.0, tb.height() * 0.12)
        made = self._fix_build(box, new, bold, serif, old, 0, getattr(self, "_fix_img", None))
        right = box.right()
        for a in made:
            right = max(right, annot_bounds(a).right())
        # En bas : juste de quoi montrer les queues des lettres (j, p, g, virgule…) du nouveau texte, sans
        # aller jusqu'à la ligne du dessous (qui est toute proche).
        low = tb.bottom()
        for a in made:
            if a["type"] == "text":
                low = max(low, annot_bounds(a).bottom() - 0.1 * tb.height())
        extra = min(max(2.0, low - tb.bottom() + 2), max(4.0, 0.3 * tb.height()))
        crop = QRectF(box.left() - pad, tb.top() - pad, right - box.left() + 2 * pad,
                      tb.height() + pad + extra).intersected(QRectF(self.base_pix.rect()))
        cr = crop.toAlignedRect()
        cur = getattr(self, "_fix_img", None)
        before = QPixmap.fromImage(cur.copy(cr)) if cur is not None else self.base_pix.copy(cr)
        after = QPixmap(before)
        painter = QPainter(after)
        painter.translate(-cr.x(), -cr.y())
        paint_annots(painter, made, 1.0)
        painter.end()
        return before, after

    def _fix_apply(self, box, new, bold=False, serif=False, old=""):
        """Efface la zone (couleur du fond) et écrit le nouveau texte par-dessus, à la
        même taille et à la même couleur. Deux annotations liées : une seule annulation."""
        self._grp += 1
        made = self._fix_build(box, new, bold, serif, old, self._grp)
        rem = getattr(self, "_fix_removed", [])
        if rem:                                  # correction d'un texte déjà corrigé : l'ancienne remplace-t-elle la nouvelle
            for i, b in rem:
                self.annots.insert(min(i, len(self.annots)), b)
            self._fix_removed = []
        self.push_history()
        if rem:
            ids = {id(b) for _i, b in rem}
            self.annots[:] = [b for b in self.annots if id(b) not in ids]
        self.annots += made
        self.sel = made[-1]
        self.sync_annot_panel()             # l'outil reste actif : c'est l'utilisateur qui en change
        self.update_buttons()

    def _place(self, tool, ip, img=None, size=None):
        """Pose un texte, un tampon ou une signature au point ip (clic de l'utilisateur)."""
        u = self._u()
        a = {"type": tool, "pos": ip, "color": self.tool_color[tool], "size": self.tool_size[tool], "u": u}
        if tool == "text":
            pre = getattr(self.win, "_copied_text_once", "")
            self.win._copied_text_once = ""
            txt, ok = ask_text(self, "Texte", "Texte à écrire :" + ("\n(le texte copié est déjà inséré)" if pre else ""),
                               text=pre, multiline=True)
            if not ok or not txt.strip():
                return
            a["text"] = txt
            # Le curseur est une barre « I » : le texte se pose avec le milieu de sa première ligne sur le clic
            # (son bord gauche au clic), pas avec son coin haut-gauche sous le curseur.
            a["pos"] = QPointF(ip.x(), ip.y() - QFontMetricsF(annot_font(a)).height() / 2.0)
        elif tool == "mark":
            a["shape"] = self.mark_combo.currentData() or "cross"
        elif tool == "stamp":
            key = self.stamp_combo.currentData() or "received"
            txt = stamp_text(key)
            if key == "paid_on":
                day, ok = ask_text(self, "Tampon « Payé le »", "Date du paiement :",
                                   text=stamp_text("today"))
                if not ok or not day.strip():
                    return
                txt = stamp_text(key, day.strip())
            elif key == "custom":
                txt, ok = ask_text(self, "Tampon", "Texte du tampon :")
                if not ok or not txt.strip():
                    return
            a["text"] = txt
        elif tool == "image":
            if img is not None:                       # zone copiée : image toute prête, pleine opacité
                a["img"] = img
                a["size"] = size
            else:
                if self._image_src is None and not self.choose_image():
                    return
                a["img"] = self._image_made()
                a["size"] = self._image_fit_size(a["img"], ip)
        else:
            img = self.signature_image()
            if img is None:
                return
            a["img"] = img
        if self.tool_alpha.get(tool, 100) < 100:
            a["alpha"] = self.tool_alpha[tool]
        if tool in ("stamp", "sign", "image"):
            b = annot_bounds(a)
            annot_move(a, ip.x() - b.center().x(), ip.y() - b.center().y())
        self.push_history()
        self.annots.append(a)
        self._last_placed = a   # le curseur de taille (et la couleur, la forme) agit sur lui jusqu'au clic suivant
        self._last_prop = None
        # l'outil reste actif et ses réglages valent pour les suivants (Sélection pour retoucher) ; une signature ou une image
        # posée reste sélectionnée : sa poignée ronde de rotation est tout de suite visible
        self.sel = a if tool in ROTATABLE else None
        self.sync_annot_panel()
        self.update_buttons()

    def copy_zone_in(self, rect):
        """« Copier la zone » : le rectangle tracé (page telle qu'affichée, retouches comprises, pleine résolution) est gardé comme
        image : dans la mémoire du programme (pour « Coller » sur une autre page ou un autre document ouvert) et dans le
        presse-papiers du système."""
        if self.canvas.width() < 1 or self.canvas.height() < 1:
            return
        baked = self.baked_full()
        if baked is None or baked.isNull():
            return
        kx, ky = baked.width() / self.canvas.width(), baked.height() / self.canvas.height()
        area = QRect(int(rect.x() * kx), int(rect.y() * ky), int(rect.width() * kx), int(rect.height() * ky)).intersected(baked.rect())
        if area.width() < 5 or area.height() < 5:
            return
        img = baked.copy(area).toImage().convertToFormat(QImage.Format.Format_ARGB32)
        self.win._zone_clip = {"img": img, "frac": area.width() / float(baked.width())}
        QApplication.clipboard().setImage(img)
        self.hint_label.setText("")
        self.btn_copyzone.setChecked(False)
        self.win.status_saved.setText("✓ Zone copiée : allez sur la page voulue puis « Coller » (ou Ctrl+V)")

    def paste_zone(self, _checked=False):
        """« Coller » : pose la zone copiée (ou une image du presse-papiers) au milieu de la partie visible, sélectionnée :
        on la déplace à la souris et on la redimensionne par ses poignées."""
        if self.base_pix is None:
            return
        focus = QApplication.focusWidget()
        if isinstance(focus, (QLineEdit, QPlainTextEdit, QTextEdit)):
            return                                                   # Ctrl+V dans une zone de saisie : c'est du texte
        clip = getattr(self.win, "_zone_clip", None)
        sys_img = QApplication.clipboard().image()
        img = None
        frac = None
        if sys_img is not None and not sys_img.isNull() and (clip is None or sys_img.size() != clip["img"].size()):
            img = sys_img.convertToFormat(QImage.Format.Format_ARGB32)       # image copiée ailleurs, plus récente
        elif clip is not None:
            img, frac = clip["img"], clip["frac"]
        if img is None:
            self.win.status_saved.setText("Rien à coller : utilisez d'abord « Copier la zone »")
            return
        W = float(self.base_pix.width())
        u = self._u() or 1.0
        width = (frac * W) if frac else float(img.width())
        width = max(8.0 * u, min(width, 0.95 * W))
        size = max(1.0, width / (12.0 * u))
        self.tab_text.click()
        vp = self.scroll.viewport()
        sc = self._scale() or 1.0
        c = self.canvas.mapFrom(vp, vp.rect().center())
        cx = min(max(c.x(), 0), self.canvas.width()); cy = min(max(c.y(), 0), self.canvas.height())
        self._place("image", QPointF(cx / sc, cy / sc), img=img, size=size)
        placed = self.annots[-1] if self.annots and self.annots[-1]["type"] == "image" else None
        self.set_annot_tool("select")
        if placed is not None:
            self.sel = placed
            self.sync_annot_panel()
            self.canvas.update()

    def insert_image(self, _checked=False):
        """Bouton « Insérer » : choisit une image et la pose au milieu de la partie visible de la page, sélectionnée
        (on la déplace à la souris, on la redimensionne avec le curseur Taille)."""
        if self.base_pix is None:
            return
        if not self.choose_image():
            return
        self.tab_text.click()
        vp = self.scroll.viewport()
        sc = self._scale() or 1.0
        c = self.canvas.mapFrom(vp, vp.rect().center())           # centre de la partie visible, dans le repère de la page
        cx = min(max(c.x(), 0), self.canvas.width()); cy = min(max(c.y(), 0), self.canvas.height())
        self._place("image", QPointF(cx / sc, cy / sc))
        placed = self.annots[-1] if self.annots and self.annots[-1]["type"] == "image" else None
        self.set_annot_tool("select")
        if placed is not None:
            self.sel = placed
            self.sync_annot_panel()
            self.canvas.update()

    def choose_image(self):
        """Choisit le fichier image à insérer ; renvoie True si une image est prête."""
        start = os.path.dirname(self._image_path) if self._image_path else os.path.expanduser("~")
        path, _f = QFileDialog.getOpenFileName(self, "Choisir une image", start,
                                               "Images (" + " ".join("*." + f.lower() for f in formats_image_lisibles(True)) + ");;Tous les fichiers (*)")
        if not path:
            return False
        img = QImage(path)
        if img.isNull():
            QMessageBox.warning(self, "Image", "Ce fichier n'est pas une image lisible.")
            return False
        self._image_path = path
        self._image_src = img.convertToFormat(QImage.Format.Format_ARGB32)
        self.image_label.setText(os.path.basename(path))
        return True

    def _image_made(self):
        img = self._image_src.copy()
        if self.image_transp.isChecked():
            for y in range(img.height()):
                for x in range(img.width()):
                    c = QColor.fromRgba(img.pixel(x, y))
                    m = min(c.red(), c.green(), c.blue())
                    if m >= 235:
                        img.setPixel(x, y, 0)
                    elif m >= 200:
                        c.setAlpha(int(255 * (235 - m) / 35))
                        img.setPixel(x, y, c.rgba())
        return img

    def _image_reload(self):
        """Case « fond transparent » : s'applique aussi à l'image sélectionnée."""
        if self._image_src is None:
            return
        if self.sel is not None and self.sel["type"] == "image":
            self.push_history()
            self.sel["img"] = self._image_made()
            self.canvas.update()

    def _image_fit_size(self, img, ip):
        """Taille de départ : environ 40 % de la largeur de la page (poignées et curseur Taille l'ajustent ensuite)."""
        u = self._u() or 1.0
        W = self.base_pix.width() if self.base_pix is not None else 1000
        return max(4, min(60, int(round(0.4 * W / (12.0 * u)))))

    def refresh_sign_combo(self, select=None):
        """Recharge la liste des signatures du panneau."""
        names = list_signatures()
        cur = select or self.sign_combo.currentText() or getattr(self.win, "_last_signature", None)
        self.sign_combo.blockSignals(True)
        self.sign_combo.clear()
        for n in names:
            self.sign_combo.addItem(n)
        if cur in names:
            self.sign_combo.setCurrentIndex(names.index(cur))
        self.sign_combo.blockSignals(False)

    def signature_image(self):
        """Image de la signature choisie ; ouvre « Mes signatures » s'il n'y en a aucune."""
        name = self.sign_combo.currentText() or None
        img = load_signature(name)
        if img is None:
            self.edit_signature()
            name = self.sign_combo.currentText() or None
            img = load_signature(name)
        if img is not None and name:
            self.win._last_signature = name
        return img

    def edit_signature(self):
        """Ouvre la gestion des signatures, puis met la liste à jour."""
        dlg = SignatureDialog(self, self.sign_combo.currentText() or None)
        dlg.exec()
        self.refresh_sign_combo(dlg.selected)

    def delete_selected(self):
        """Supprime l'annotation sélectionnée (touche Suppr)."""
        if self.sel is not None and self.sel in self.annots:
            self.push_history()
            self.annots.remove(self.sel)
            self.sel = None
            self.sync_annot_panel()
            self.update_buttons()
            self.canvas.update()

    def deselect_annot(self):
        """Désélectionne l'annotation (touche Échap)."""
        if self.sel is not None:
            self.sel = None
            self.sync_annot_panel()
            self.canvas.update()

    def ensure_flat(self):
        """Fond les annotations en attente dans l'image de la page."""
        if not self.annots or self.base_pix is None:
            self.annots, self.sel = [], None
            return False
        self.push_history()
        self.history[-1]["flat_step"] = True       # étape de simple fusion (rien ne change à l'écran) : Annuler la saute
        out = QPixmap(self.base_pix)
        painter = QPainter(out)
        paint_annots(painter, self.annots, 1.0)
        painter.end()
        self.base_pix = out
        self.annots, self.sel, self._cur, self._drag = [], None, None, None
        self.pixel_dirty = True
        self.sync_annot_panel()
        self.refresh_display()
        return True


    def refresh_tool_icons(self):
        """(Re)dessine les icônes aux couleurs du thème courant."""
        colors = _CURRENT["colors"] or theme_colors(self.palette())
        for btn, icon_name, role in self._tool_buttons:
            color = {"tool": colors["fg"], "danger": colors["danger"], "primary": colors["accent_fg"]}[role]
            btn.setIcon(tool_icon(icon_name, color, 24))

    # ---------- chargement d'une page ----------
    def load_entry(self, entry_id, keep_zoom=False):
        """Charge une page (haute résolution) et remet la visionneuse à zéro pour elle.
        keep_zoom : on passe à la page voisine, le niveau de zoom choisi (ou le mode « Ajuster ») est gardé."""
        self.entry_id = entry_id
        entry = self.win.page_entries.get(entry_id)
        if entry is None:
            return
        self.win.original_entries.setdefault(entry_id, dict(entry))
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            self.highres_path = self.win.get_highres_path_for_entry(entry)
        finally:
            QApplication.restoreOverrideCursor()
        pix = QPixmap(self.highres_path) if self.highres_path else None
        self.base_pix = pix if pix is not None and not pix.isNull() else None
        self.rotation = entry.get("rotation", 0) or 0
        self.params = dict(DEFAULT_PARAMS)
        self.baseline = dict(DEFAULT_PARAMS)
        self.pixel_dirty = False
        self.history, self.redo_stack = [], []
        self._revisit = False
        reopen_flat = False
        saved = self._page_hist.pop(entry_id, None)
        if saved is not None and saved["sig"] == self._page_sig(entry):
            self.history, self.redo_stack = saved["history"], saved["redo"]      # la page est telle qu'on l'a quittée
            self._revisit = True
            reopen_flat = bool(saved.get("flat"))
        self.annots, self.sel, self._cur, self._drag = [], None, None, None
        if not keep_zoom:      # page voisine (←/→) : l'outil choisi (Gommer, Rogner, texte…) reste actif ; sinon on repart à zéro
            self.btn_capture.setChecked(False)
            self.btn_erase.setChecked(False)
            self.btn_copytext.setChecked(False)
            self.btn_copyzone.setChecked(False)
        self.sync_controls()
        if not keep_zoom:
            self.zoom_fit = True
        self.update_nav()
        ok = self.base_pix is not None
        for b in (self.btn_rotate, self.btn_straighten, self.btn_flip, self.btn_filters, self.btn_paper, self.btn_trim, self.btn_capture, self.btn_erase, self.btn_copytext, self.btn_copyzone, self.btn_paste, self.btn_print, self.btn_saveimg, self.btn_ai):
            if b is not None:
                b.setEnabled(ok)
        for w in (self.filter_combo, self.sl_brightness, self.sl_contrast, self.sl_ghost, self.sl_denoise, self.paper_combo):
            w.setEnabled(ok)
        self.update_buttons()
        if reopen_flat and self.history:
            self.restore(self.history.pop())       # annotations posées avant de quitter la page : de nouveau modifiables
        QTimer.singleShot(0, self.refresh_display)

    def update_nav(self):
        """Numéro de page, titre et boutons précédente/suivante/reculer/avancer."""
        order = self.win.grid_order
        entry_id = self.entry_id
        pos = order.index(entry_id) + 1 if entry_id in order else 0
        self.page_label.setText(f"Page {pos} / {len(order)}")
        self.setWindowTitle(f"Visionneuse — page {pos} · version {APP_VERSION}")
        self.btn_prev.setEnabled(pos > 1)
        self.btn_next.setEnabled(0 < pos < len(order))

    def sync_controls(self):
        """Remet les curseurs/le filtre en accord avec self.params (sans
        déclencher de nouveau rendu)."""
        for w in (self.filter_combo, self.sl_brightness, self.sl_contrast, self.sl_ghost, self.sl_denoise):
            w.blockSignals(True)
        self.filter_combo.setCurrentIndex([k for k, _ in FILTER_CHOICES].index(self.params["filter"]))
        self.sl_brightness.setValue(self.params["brightness"])
        self.sl_contrast.setValue(self.params["contrast"])
        self.sl_ghost.setValue(self.params.get("ghost", 0))
        self.sl_denoise.setValue(self.params.get("denoise", 0))
        for w in (self.filter_combo, self.sl_brightness, self.sl_contrast, self.sl_ghost, self.sl_denoise):
            w.blockSignals(False)
        self.lb_denoise.setText("aucun" if not self.params.get("denoise", 0) else f"{self.params['denoise']} %")
        self.lb_brightness.setText(str(self.params["brightness"]))
        self.lb_contrast.setText(str(self.params["contrast"]))
        self.lb_ghost.setText("aucune" if not self.params.get("ghost", 0) else f"{self.params['ghost']} %")
        pp = self.params.get("paper")
        self.paper_combo.blockSignals(True)
        self.paper_combo.setCurrentIndex(self.paper_combo.findData("white" if pp == "white" else ("match" if pp else "keep")))
        self.paper_combo.blockSignals(False)
        self.lb_paper_ref.setEnabled(bool(pp) and pp != "white")
        self.paper_ref.setEnabled(bool(pp) and pp != "white")

    def update_buttons(self):
        """Active Annuler / Rétablir / Original selon ce qui est possible."""
        self.btn_undo.setEnabled(bool(self.history))
        self.btn_redo.setEnabled(bool(self.redo_stack))
        self.btn_revert.setEnabled(self.has_changes() or self.saved_changes())

    # ---------- état / historique ----------
    def snapshot(self):
        """État complet de la page (image, rotation, réglages, annotations) pour l'historique."""
        return {"base": self.base_pix, "rotation": self.rotation,
                "params": dict(self.params), "dirty": self.pixel_dirty,
                "annots": [dict(a, pts=list(a["pts"])) if "pts" in a else dict(a) for a in self.annots]}

    def restore(self, snap):
        """Remet un état enregistré par snapshot()."""
        self.base_pix = snap["base"]
        self.rotation = snap["rotation"]
        self.params = dict(snap["params"])
        self.baseline = dict(snap["params"])
        self.pixel_dirty = snap["dirty"] or self._revisit      # après un retour sur la page, on réécrit toujours l'image
        self.annots = [dict(a, pts=list(a["pts"])) if "pts" in a else dict(a) for a in snap.get("annots", [])]
        self.sel, self._cur, self._drag = None, None, None
        self.sync_annot_panel()
        self.sync_controls()
        self.refresh_display()
        self.update_buttons()

    def _trim_history(self):
        """Limite l'historique : MAX_UNDO pas, et surtout une réserve de mémoire (une page scannée à 600 dpi pèse
        ~140 Mo : douze copies feraient plusieurs Go et ralentiraient tout le PC). On garde au moins 3 pas."""
        del self.history[:-self.MAX_UNDO]
        try:
            with open("/proc/meminfo") as f:
                avail = next(int(l.split()[1]) for l in f if l.startswith("MemAvailable")) * 1024
        except (OSError, StopIteration, ValueError):
            avail = 4 * 2**30
        budget = max(300 * 2**20, min(1200 * 2**20, avail // 5))

        def poids():
            vus, tot = {}, 0
            for s in self.history + self.redo_stack:
                p = s.get("base")
                if p is not None and p.cacheKey() not in vus:
                    vus[p.cacheKey()] = 1
                    tot += p.width() * p.height() * 4
            return tot
        while len(self.history) > 3 and poids() > budget:
            del self.history[0]

    def push_history(self):
        """À appeler AVANT chaque modification : mémorise l'état pour Annuler."""
        self.history.append(self.snapshot())
        self._trim_history()
        self.redo_stack.clear()
        self._last_prop = None
        self.baseline = dict(self.params)
        self.update_buttons()

    def undo(self):
        """Annule la dernière action, une par une (ajout, déplacement, suppression
        d'un élément, rotation, réglage...), dans l'ordre inverse où elles ont été faites."""
        if not self.history:
            return
        self.redo_stack.append(self.snapshot())
        snap = self.history.pop()
        self.restore(snap)
        if snap.get("flat_step") and self.history:
            # Étape de fusion des annotations dans la page, invisible : Annuler irait « sans effet » (le texte posé est encore là).
            # On continue d'un cran : c'est bien le texte qu'on veut retirer.
            self.redo_stack.append(self.snapshot())
            self.restore(self.history.pop())
        self.canvas.update()

    def redo(self):
        """Rétablit la dernière action annulée."""
        if not self.redo_stack:
            return
        self.history.append(self.snapshot())
        self.restore(self.redo_stack.pop())
        self.canvas.update()

    def has_changes(self):
        """Y a-t-il des retouches pas encore enregistrées dans la page ?"""
        entry = self.win.page_entries.get(self.entry_id) or {}
        return (self.pixel_dirty or bool(self.annots) or not params_are_default(self.params)
                or self.rotation != (entry.get("rotation", 0) or 0))

    # ---------- rendu ----------
    def rotated_base(self):
        """Image de la page avec la rotation en cours."""
        if self.base_pix is None:
            return None
        if self.rotation % 360:
            return self.base_pix.transformed(
                QTransform().rotate(self.rotation), Qt.TransformationMode.SmoothTransformation)
        return self.base_pix

    def baked_full(self):
        """Page pleine résolution avec rotation et tous les réglages."""
        self._tag += 1
        return render_pipeline(self.rotated_base(), self.params, self.win.work_dir_obj.name, f"full{self._tag}")

    def fit_scale(self, rotated):
        """Zoom qui fait tenir l'image entière dans la fenêtre."""
        vp = self.scroll.viewport().size()
        return max(0.02, min((vp.width() - 8) / rotated.width(), (vp.height() - 8) / rotated.height()))

    def refresh_display(self):
        """Recalcule l'image affichée (zoom, rotation, filtres) à partir de la page."""
        rotated = self.rotated_base()
        if rotated is None:
            self.canvas.setText("Impossible de générer l'aperçu de cette page.")
            self.canvas.adjustSize()
            return
        if self.zoom_fit:
            self.zoom = min(self.fit_scale(rotated), 4.0)
        w, h = rotated.width(), rotated.height()
        target_w, target_h = max(1, round(w * self.zoom)), max(1, round(h * self.zoom))
        # Image de travail : juste assez grande pour l'affichage (≤ 3600 px)
        side = max(target_w, target_h)
        work_side = min(max(w, h), max(700, min(3600, side)))
        if work_side < max(w, h):
            work = rotated.scaled(work_side, work_side, Qt.AspectRatioMode.KeepAspectRatio,
                                  Qt.TransformationMode.SmoothTransformation)
        else:
            work = rotated
        self._tag += 1
        shown = render_pipeline(work, self.params, self.win.work_dir_obj.name, f"view{self._tag}", ref=rotated)
        if shown.size() != QSize(target_w, target_h) and not params_are_default(self.params):
            # le redressement agrandit un peu le canevas : on garde le rapport réel
            ratio = shown.width() / max(1, work.width())
            target_w = round(target_w * ratio)
            target_h = round(shown.height() * target_w / max(1, shown.width()))
        final = shown.scaled(target_w, target_h, Qt.AspectRatioMode.IgnoreAspectRatio,
                             Qt.TransformationMode.SmoothTransformation) if shown.size() != QSize(target_w, target_h) else shown
        self.canvas.setPixmap(final)
        self.canvas.resize(final.size())
        self.zoom_label.setText(f"{round(self.zoom * 100)} %")
        self.update_buttons()

    def schedule_refresh(self):
        """Rafraîchissement différé (pendant qu'on bouge un curseur)."""
        self._render_timer.start()

    def resizeEvent(self, event):
        """Fenêtre redimensionnée : l'image se réajuste si le zoom est « ajusté »."""
        super().resizeEvent(event)
        if getattr(self, "zoom_fit", False) and self.base_pix is not None:
            QTimer.singleShot(0, self.refresh_display)

    # ---------- zoom ----------
    def zoom_step(self, direction):
        """Zoom avant (+1) ou arrière (-1)."""
        rotated = self.rotated_base()
        if rotated is None:
            return
        factor = 1.25 if direction > 0 else 0.8
        fit = self.fit_scale(rotated)
        self.zoom = max(fit, min(4.0, self.zoom * factor))
        self.zoom_fit = abs(self.zoom - fit) < 1e-3
        self.refresh_display()

    def zoom_to_fit(self):
        """Revient au zoom qui fait tenir la page dans la fenêtre."""
        self.zoom_fit = True
        self.refresh_display()

    # ---------- réglages continus ----------
    def on_params_moved(self):
        """Un curseur de réglage bouge : aperçu mis à jour (l'historique se fait au relâchement)."""
        self.ensure_flat()
        self.params["brightness"] = self.sl_brightness.value()
        self.params["contrast"] = self.sl_contrast.value()
        self.params["ghost"] = self.sl_ghost.value()
        self.params["denoise"] = self.sl_denoise.value()
        self.schedule_refresh()

    def commit_params_history(self):
        """Fin d'un geste sur un curseur : une seule entrée d'historique."""
        if self.params != self.baseline:
            snap = self.snapshot()
            snap["params"] = dict(self.baseline)
            self.history.append(snap)
            self._trim_history()
            self.redo_stack.clear()
            self.baseline = dict(self.params)
            self.update_buttons()

    def on_filter_changed(self):
        """Nouveau filtre choisi dans la liste."""
        self.ensure_flat()
        self.params["filter"] = self.filter_combo.currentData()
        self.commit_params_history()
        self.refresh_display()

    def apply_params_everywhere(self):
        """Bouton « Appliquer ces réglages à toutes les pages » : filtre, luminosité, contraste et transparence."""
        self.ensure_flat()
        wanted = {k: self.params.get(k, 0) for k in ("filter", "brightness", "contrast", "ghost", "denoise")}
        wanted["filter"] = self.params["filter"]
        wanted["paper"] = self.params.get("paper")
        self.win.apply_params_to_pages(dict(wanted, angle=0.0), self.entry_id, parent=self.adjust_win)

    def reset_params(self):
        """Bouton « Réinitialiser » de la fenêtre Filtres et luminosité."""
        self.ensure_flat()
        fresh = dict(DEFAULT_PARAMS, angle=self.params["angle"])      # le redressement a son propre bouton : on le garde
        if self.params == fresh:
            return
        self.push_history()
        self.params = fresh
        self.baseline = dict(self.params)
        self.sync_controls()
        self.refresh_display()

    # ---------- actions ----------
    def rotate(self):
        """Pivote la page de 90° (touche R)."""
        if self.base_pix is None:
            return
        self.ensure_flat()
        self.push_history()
        self.rotation = (self.rotation + 90) % 360
        self.refresh_display()

    def straighten(self):
        """Bouton « Redresser » : fenêtre d'angle fin avec aperçu et détection (un seul pas d'annulation)."""
        if self.base_pix is None:
            return
        self.ensure_flat()
        dlg = StraightenDialog(self, self.rotated_base(), self.params["angle"])
        if dlg.exec() != QDialog.DialogCode.Accepted or abs(dlg.angle() - self.params["angle"]) < 0.01:
            return
        self.params["angle"] = dlg.angle()
        self.commit_params_history()
        self.schedule_refresh()

    def _destructive(self, func):
        """Fige rotation + réglages dans l'image, puis applique func (qui prend
        et renvoie un QPixmap)."""
        if self.base_pix is None:
            return False
        # Un seul pas d'annulation : si des annotations viennent d'être fondues dans la page, leur état d'avant sert aussi
        # d'état d'avant l'action (Ctrl+Z redonne d'un coup les annotations modifiables, sans étape intermédiaire).
        fondu = self.ensure_flat()
        if fondu:
            self.history[-1].pop("flat_step", None)      # cette entrée sert d'état d'avant l'action : elle compte
        else:
            self.push_history()
        baked = self.baked_full()
        new_pix = func(baked)
        if new_pix is None or new_pix.isNull():
            if not fondu:
                self.history.pop()
            return False
        self.base_pix = new_pix
        self.rotation = 0
        self.params = dict(DEFAULT_PARAMS)
        self.baseline = dict(self.params)
        self.pixel_dirty = True
        self.sync_controls()
        self.refresh_display()
        return True

    def flip(self):
        """Retourne la page en miroir (gauche/droite)."""
        self._destructive(lambda pix: QPixmap.fromImage(pix.toImage().mirrored(True, False)))

    def current_dpi(self):
        """Résolution de la page affichée (pour les marges en millimètres)."""
        entry = self.win.page_entries.get(self.entry_id) or {}
        if entry.get("dpi"):
            return entry["dpi"]
        if entry.get("is_image"):
            return 150
        return pdf_page_dpi(entry["source_path"], entry["source_page"])

    def clean_trim(self):
        """Bouton « Nettoyer et rogner » : fenêtre à cinq cases (netteté, bandes du scan, bords du scan, blanc, marge fixe)
        avec aperçu avant / après, appliquée à la page affichée."""
        if self.base_pix is None:
            return
        self.ensure_flat()
        baked = self.baked_full()
        if baked is None or baked.isNull():
            return
        dpi, work_dir, tag = self.current_dpi(), self.win.work_dir_obj.name, f"{self.entry_id}-{self._tag}"
        dlg = CleanTrimDialog(self, baked.toImage(), dpi, 1, work_dir, single=True)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        opts = dlg.options()
        busy = Busy(self)
        busy.show("Nettoyage de la page en cours...\nMerci de patienter.")
        try:
            self._destructive(lambda pix: QPixmap.fromImage(
                clean_image(pix.toImage(), opts, dpi, work_dir, tag, responsive=True)))
        finally:
            busy.hide()

    def _mode_button(self, text, icon_name, tip):
        """Petit bouton à icône du panneau de droite (choix rectangle / pinceau)."""
        btn = QToolButton()
        btn.setObjectName("tool")
        btn.setText(text)
        btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        btn.setIconSize(QSize(20, 20))
        btn.setCheckable(True)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        set_tooltip(btn, tip)
        self._tool_buttons.append((btn, icon_name, "tool"))
        return btn

    def _zone_tool_on(self):
        """Vrai si « Rogner », « Gommer » ou « Copier le texte » est actif."""
        return (self.btn_capture.isChecked() or self.btn_erase.isChecked() or self.btn_copytext.isChecked()
                or self.btn_copyzone.isChecked())

    def _zone_hint(self):
        """Texte d'aide sous le panneau, selon l'outil de zone actif."""
        if self.btn_capture.isChecked():
            return "Cliquez-glissez sur l'image pour tracer le cadre à garder ; vous pourrez l'affiner ensuite."
        if self.btn_copytext.isChecked():
            return "Cliquez-glissez autour du texte ou du numéro à copier."
        if self.btn_copyzone.isChecked():
            return "Cliquez-glissez autour de la partie de la page à copier ; puis « Coller » sur une autre page."
        if self.btn_erase.isChecked():
            if self.erase_mode == "brush":
                return ("Passe sur ce que vous voulez effacer en gardant le bouton enfoncé. "
                        "Le pinceau prend la couleur du fond autour.")
            return "Cliquez-glissez sur l'image pour délimiter la zone à effacer."
        return ""

    def _apply_zone_mode(self):
        """Met la zone d'image, le panneau et l'aide en accord avec l'outil actif."""
        erase = self.btn_erase.isChecked()
        brush = erase and self.erase_mode == "brush"
        self.canvas.eraser_cursor = erase and not brush and not self.btn_capture.isChecked() and not self.btn_copytext.isChecked() and not self.btn_copyzone.isChecked()
        self.canvas.set_select_mode(self.btn_capture.isChecked() or self.btn_copytext.isChecked() or self.btn_copyzone.isChecked() or (erase and not brush))
        self.canvas.set_brush_mode(brush)
        self.erase_box.setVisible(erase)
        self.erase_rect_opts.setVisible(erase and not brush)
        self.brush_size_box.setVisible(brush)
        self.hint_label.setText(self._zone_hint())

    def set_erase_mode(self, mode):
        """Choix « Rectangle » ou « Pinceau » pour Gommer (retenu jusqu'à la fermeture)."""
        self.erase_mode = mode
        self.btn_mode_rect.setChecked(mode == "rect")
        self.btn_mode_brush.setChecked(mode == "brush")
        self._apply_zone_mode()

    def set_tool(self, tool, checked):
        """Active ou coupe « Rogner » / « Gommer » (un seul des deux à la fois)."""
        self._erase_accept()                                  # une zone posée est validée en changeant d'outil
        if checked:
            self.set_side_tab(0)
            mine = {"capture": self.btn_capture, "erase": self.btn_erase, "copytext": self.btn_copytext, "copyzone": self.btn_copyzone}[tool]
            for other in (self.btn_capture, self.btn_erase, self.btn_copytext, self.btn_copyzone):
                if other is not mine:
                    other.blockSignals(True)
                    other.setChecked(False)
                    other.blockSignals(False)
            self.tool = tool
        elif not self._zone_tool_on():
            self.tool = None
            if self._side_n == 0:
                self.set_side_tab(self._last_tab)          # fin de Rogner / Gommer : retour à l'onglet d'avant
                return
        self._apply_zone_mode()

    # --- Gommer (rectangle) : la zone posée reste ajustable (curseur de fondu en direct) jusqu'à validation ---
    def _erase_apply(self, rect, fold, blend, clone=None):
        """Gomme la zone `rect` (pixels du canevas) avec le fondu `blend` ; renvoie les fractions de la page (x, y, l, h)
        si c'est fait, sinon None. Une action annulable."""
        frac = {}

        def map_rect(pix):
            kx, ky = pix.width() / self.canvas.width(), pix.height() / self.canvas.height()
            return QRect(int(rect.x() * kx), int(rect.y() * ky), int(rect.width() * kx), int(rect.height() * ky)).intersected(pix.rect())

        def do_erase(pix):
            # remplie avec la couleur du fond tout autour de la zone (blanc sur du blanc, rose sur du rose...)
            area = map_rect(pix)
            frac["r"] = (area.x() / pix.width(), area.y() / pix.height(), area.width() / pix.width(), area.height() / pix.height())
            if fold:
                return QPixmap.fromImage(clean_fold_region(pix.toImage(), area, self.current_dpi() or 150))
            if clone is not None:                        # clone = (x, y) du clic, en pixels du canevas
                c = (clone[0] * pix.width() / self.canvas.width(), clone[1] * pix.height() / self.canvas.height())
                return QPixmap.fromImage(erase_cloned(pix.toImage(), QRectF(area), c, blend))
            if blend:
                return QPixmap.fromImage(erase_blended(pix.toImage(), QRectF(area), blend))
            out = QPixmap(pix)
            painter = QPainter(out)
            paint_erase(painter, pix.toImage(), area)
            painter.end()
            return out
        return frac.get("r") if self._destructive(do_erase) else None

    def _erase_zone(self, rect):
        """Rectangle tracé avec Gommer : la zone est gommée tout de suite et reste « posée » ; le curseur de fondu la
        refait en direct. « Valider la zone » (ou tracer une autre zone, changer d'outil, quitter) la fige ; si
        « Sur toutes les pages » est coché, elle est alors appliquée aux autres pages."""
        self._erase_accept(refine=False)                     # le fondu des zones précédentes attend qu'on s'arrête (pas d'à-coup en enchaînant)
        fold = self.erase_fold_box.isChecked()
        blend = 0 if fold else self.erase_blend.value()
        # La zone s'efface tout de suite avec le gommage simple (instantané) ; le fondu avec le papier, long à calculer sur une page
        # scannée, est appliqué quand on s'arrête (800 ms) à toutes les zones posées depuis, d'un seul coup.
        fondu_apres = blend > 0 and not fold and not self.erase_clone_box.isChecked()
        frac = self._erase_apply(rect, fold, 0 if fondu_apres else blend)
        if not frac:
            return
        clone = self.erase_clone_box.isChecked() and not fold
        self._erase_pending = {"rect": QRectF(rect), "frac": frac, "fold": fold, "everywhere": self.erase_all_box.isChecked(),
                               "hist": len(self.history), "clone": clone, "src": None}
        self.erase_pend_hint.setText("Zone posée : cliquez sur un endroit de papier propre à copier, puis validez." if clone else
                                     "Zone posée : bougez le curseur pour voir le rendu sur la page, puis validez.")
        self.erase_pending_box.setVisible(True)
        if fondu_apres:
            self._erase_batch.append({"rect": QRectF(rect), "hist": len(self.history)})
            self._erase_idle.start()

    def _on_clone_toggled(self, on):
        if on:
            self.erase_fold_box.setChecked(False)               # clonage et « Pli ou traits seulement » s'excluent

    def _on_canvas_point(self, pos):
        """Simple clic sur la page : avec une zone posée en mode clonage, c'est le papier à copier."""
        pend = self._erase_pending
        if getattr(self, "tool", None) != "erase" or pend is None or not pend.get("clone") or not self._erase_pending_ok():
            return
        pend["src"] = (pos.x(), pos.y())
        self._erase_redo()

    def _erase_pending_ok(self):
        """La zone posée est-elle toujours la dernière action (rien n'a été annulé ni ajouté depuis) ?"""
        pend = self._erase_pending
        return pend is not None and len(self.history) == pend["hist"]

    def _on_fold_toggled(self, on):
        if on:
            self.erase_clone_box.setChecked(False)
        """Avec « Pli ou traits seulement », le fondu ne sert pas : le curseur est grisé plutôt que de bouger pour rien."""
        self.erase_blend.setEnabled(not on)
        self.erase_blend_label.setEnabled(not on)

    def _on_blend_changed(self, value):
        self.erase_blend_label.setText(f"Fondu avec le papier : {value}")
        if self._erase_pending is not None and not self._erase_pending["fold"]:
            self._erase_timer.start()                        # on attend un court instant que le curseur se stabilise

    def _erase_refine_batch(self):
        """Applique le fondu avec le papier aux zones posées en gommage simple (elles se suivent dans l'historique) : retour à la
        page d'avant la première, puis chaque zone refaite avec le fondu du curseur. Rien n'est fait si autre chose a été fait depuis."""
        self._erase_idle.stop()
        batch, self._erase_batch = self._erase_batch, []
        n = len(batch)
        if not n or n > len(self.history) or batch[-1]["hist"] != len(self.history) or \
                any(batch[i]["hist"] != batch[0]["hist"] + i for i in range(n)):
            return
        self.redo_stack.clear()
        snap = self.history[-n]
        del self.history[-n:]
        self.restore(snap)
        blend = self.erase_blend.value()
        frac = None
        for z in batch:
            frac = self._erase_apply(z["rect"], False, blend)
        pend = self._erase_pending
        if pend is not None:
            if frac:
                pend["frac"], pend["hist"] = frac, len(self.history)
            else:
                self._erase_pending = None
                self.erase_pending_box.setVisible(False)

    def _erase_redo(self):
        """Curseur déplacé : la zone posée est refaite avec le nouveau fondu."""
        if self._erase_batch:
            self._erase_refine_batch()                       # des zones attendent encore leur fondu : toutes prennent le nouveau réglage
            return
        if not self._erase_pending_ok():
            self._erase_pending = None
            self.erase_pending_box.setVisible(False)
            return
        pend = self._erase_pending
        self.redo_stack.clear()
        self.restore(self.history.pop())                     # revient à la page d'avant la zone
        frac = self._erase_apply(pend["rect"], False, self.erase_blend.value(), pend.get("src"))
        if frac:
            pend["frac"], pend["hist"] = frac, len(self.history)
        else:
            self._erase_pending = None
            self.erase_pending_box.setVisible(False)

    def _erase_accept(self, *_, refine=True):
        """Fige la zone posée ; l'applique aux autres pages si « Sur toutes les pages » était coché à ce moment-là.
        refine=False : sert seulement à enchaîner une nouvelle zone (le fondu des précédentes reste en attente)."""
        if getattr(self, "_erase_timer", None) is None:
            return
        if refine and self._erase_batch:
            self._erase_refine_batch()
        self._erase_timer.stop()
        pend, ok = self._erase_pending, self._erase_pending_ok()
        self._erase_pending = None
        self.erase_pending_box.setVisible(False)
        if pend and ok and pend["everywhere"]:
            self.commit()
            src = pend.get("src")
            src_frac = (src[0] / self.canvas.width(), src[1] / self.canvas.height()) if src else None
            self.win.apply_zone_to_pages(pend["frac"], pend["fold"], self.entry_id, self, 0 if pend["fold"] else self.erase_blend.value(), src_frac)

    def _erase_cancel(self):
        """Annule la zone posée (la page revient comme avant)."""
        self._erase_timer.stop()
        ok = self._erase_pending_ok()
        self._erase_pending = None
        self.erase_pending_box.setVisible(False)
        if ok:
            self.redo_stack.clear()
            self.restore(self.history.pop())
            if self._erase_batch:
                self._erase_batch.pop()                       # la zone annulée n'attend plus de fondu

    def _save_side_width(self, _pos=0, _index=0):
        """La séparation page | panneau a été déplacée : on retient la largeur du panneau."""
        save_panel_width(self._side.width())

    def on_brush_size(self, value):
        """Curseur de taille du pinceau (rayon, en pixels de l'écran)."""
        self.canvas.brush_radius = value
        self.lb_brush.setText(str(value * 2))
        self.canvas.update()

    def on_brush_stroke(self, points, radius):
        """Un trait de pinceau est terminé : chaque « coup de pinceau » est rempli avec la
        couleur du fond juste autour de lui (médiane de pixels échantillonnés sur un cercle,
        lus dans l'image d'origine), puis le tout est une seule action annulable."""
        shown = self.canvas.pixmap()
        if shown is None or shown.isNull() or self.canvas.width() <= 0:
            return
        def do_brush(pix):
            scale = pix.width() / float(self.canvas.width())
            r = max(2.0, radius * scale)
            image = pix.toImage()
            W, H = image.width(), image.height()
            ring_r = r * 1.5 + 2
            angles = [(math.cos(k * math.pi / 8), math.sin(k * math.pi / 8)) for k in range(16)]
            def median(values):
                values = sorted(values)
                return values[len(values) // 2]
            out = QPixmap(pix)
            painter = QPainter(out)
            painter.setPen(Qt.PenStyle.NoPen)
            for pt in points:
                cx, cy = pt.x() * scale, pt.y() * scale
                samples = []
                for ca, sa in angles:
                    x = min(W - 1, max(0, int(cx + ring_r * ca)))
                    y = min(H - 1, max(0, int(cy + ring_r * sa)))
                    samples.append(QColor(image.pixel(x, y)))
                painter.setBrush(QColor(median([c.red() for c in samples]),
                                        median([c.green() for c in samples]),
                                        median([c.blue() for c in samples])))
                painter.drawEllipse(QPointF(cx, cy), r, r)
            painter.end()
            return out
        self._destructive(do_brush)

    def on_zone_selected(self, rect):
        """Rectangle tracé à la souris : gomme la zone, ou garde seulement cette zone (après confirmation)."""
        shown = self.canvas.pixmap()
        if shown is None or shown.isNull():
            return
        tool = getattr(self, "tool", None)
        if tool == "copytext":
            self.copy_text_in(rect)
            return
        if tool == "copyzone":
            self.copy_zone_in(rect)
            return
        def map_rect(pix):
            scale_x, scale_y = pix.width() / self.canvas.width(), pix.height() / self.canvas.height()
            return QRect(int(rect.x() * scale_x), int(rect.y() * scale_y),
                         int(rect.width() * scale_x), int(rect.height() * scale_y)).intersected(pix.rect())

        if tool == "erase":
            self._erase_zone(rect)
            return
        if tool == "capture":
            baked = self.baked_full()
            cropped = baked.copy(map_rect(baked))
            if cropped.isNull() or cropped.width() < 5 or cropped.height() < 5:
                return
            area = self._crop_adjust_dialog(baked, map_rect(baked))
            if area is None:
                return
            def crop_final(pix):
                kx, ky = pix.width() / baked.width(), pix.height() / baked.height()
                return pix.copy(QRect(int(area.x() * kx), int(area.y() * ky), int(area.width() * kx), int(area.height() * ky))
                                .intersected(pix.rect()))
            done = self._destructive(crop_final)
            self.btn_capture.setChecked(False)
            if done and getattr(self, "_crop_all", False):
                self.commit()
                self.win.apply_crop_to_pages((area.x() / baked.width(), area.y() / baked.height(),
                                              area.width() / baked.width(), area.height() / baked.height()),
                                             self.entry_id, self)

    def _crop_adjust_dialog(self, baked, area):
        """Fenêtre « Rogner la page » : le cadre tracé à la souris peut être affiné (marges haut, bas, gauche, droite
        en millimètres, aperçu en direct) avant de valider. Renvoie le cadre final (pixels de `baked`) ou None."""
        W, H = baked.width(), baked.height()
        dpi = self.current_dpi() or 150
        mm_px = dpi / 25.4
        if area.width() < 5 or area.height() < 5:
            return None
        dlg = QDialog(self)
        dlg.setWindowTitle("Rogner la page")
        lay = QVBoxLayout(dlg)
        lay.addWidget(QLabel("Réglez le cadre à garder : ce qui est <b>assombri</b> sera supprimé. "
                             "Tirez un bord ou un coin à la souris (ou déplacez le cadre en le glissant) ; les marges retirées, en millimètres, se règlent aussi dans les cases."))
        scale = min(1.0, 560 / W, 640 / H)
        small = baked.scaled(max(1, int(W * scale)), max(1, int(H * scale)), Qt.AspectRatioMode.KeepAspectRatio,
                             Qt.TransformationMode.SmoothTransformation)
        preview = CropPreview(small, QRectF(area))
        preview.set_geometry(scale, (W, H))
        preview.setMinimumSize(small.width() + 10, small.height() + 10)
        lay.addWidget(preview, 1)
        grid = QGridLayout()
        spins = {}
        start = {"top": area.y(), "bottom": H - (area.y() + area.height()),
                 "left": area.x(), "right": W - (area.x() + area.width())}
        for col, (key, label) in enumerate((("top", "Haut"), ("bottom", "Bas"), ("left", "Gauche"), ("right", "Droite"))):
            sp = QDoubleSpinBox()
            sp.setRange(0.0, 1000.0)
            sp.setDecimals(1)
            sp.setSingleStep(0.5)
            sp.setSuffix(" mm")
            sp.setValue(round(start[key] / mm_px, 1))
            spins[key] = sp
            grid.addWidget(QLabel(label), 0, col)
            grid.addWidget(sp, 1, col)
        lay.addLayout(grid)
        everywhere = QCheckBox("Appliquer le même cadre à toutes les pages")
        set_tooltip(everywhere,
            "Après avoir validé, le <b>même cadre</b> (à la même place sur la page) est appliqué à toutes les autres "
            "pages du document, après confirmation. Utile quand un défaut revient au même endroit sur chaque feuille "
            "numérisée avec le chargeur (trait noir en bas, bande sur un côté).<br>"
            "Retour en arrière page par page avec « Restaurer ».")
        lay.addWidget(everywhere)
        self._crop_all = False
        def frame():
            left = min(round(spins["left"].value() * mm_px), W - 10)
            top = min(round(spins["top"].value() * mm_px), H - 10)
            right = min(round(spins["right"].value() * mm_px), W - left - 5)
            bottom = min(round(spins["bottom"].value() * mm_px), H - top - 5)
            return QRect(left, top, max(5, W - left - right), max(5, H - top - bottom))

        def redraw(from_spins=True):
            if from_spins:
                f = frame()
                preview.frame = QRectF(f)
            else:
                f = QRect(round(preview.frame.x()), round(preview.frame.y()),
                          round(preview.frame.width()), round(preview.frame.height()))
            out = QPixmap(small)
            p = QPainter(out)
            shade = QColor(0, 0, 0, 120)
            fr = QRectF(f.x() * scale, f.y() * scale, f.width() * scale, f.height() * scale)
            p.fillRect(QRectF(0, 0, out.width(), fr.top()), shade)
            p.fillRect(QRectF(0, fr.bottom(), out.width(), out.height() - fr.bottom()), shade)
            p.fillRect(QRectF(0, fr.top(), fr.left(), fr.height()), shade)
            p.fillRect(QRectF(fr.right(), fr.top(), out.width() - fr.right(), fr.height()), shade)
            p.setPen(QPen(QColor(220, 40, 40), 2, Qt.PenStyle.DashLine))
            p.drawRect(fr)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(220, 40, 40))
            for hx, hy in ((fr.left(), fr.top()), (fr.right(), fr.top()), (fr.left(), fr.bottom()), (fr.right(), fr.bottom()),
                           (fr.center().x(), fr.top()), (fr.center().x(), fr.bottom()),
                           (fr.left(), fr.center().y()), (fr.right(), fr.center().y())):
                p.drawRect(QRectF(hx - 4, hy - 4, 8, 8))
            p.end()
            preview.setPixmap(out)
            info.setText(f"Page gardée : {round(f.width() / mm_px)} × {round(f.height() / mm_px)} mm")

        info = QLabel("")
        lay.addWidget(info)
        for sp in spins.values():
            sp.valueChanged.connect(lambda _v: redraw())

        def from_mouse():
            f = preview.frame
            values = {"left": f.x(), "top": f.y(), "right": W - (f.x() + f.width()), "bottom": H - (f.y() + f.height())}
            for key, sp in spins.items():
                sp.blockSignals(True)
                sp.setValue(round(values[key] / mm_px, 1))
                sp.blockSignals(False)
            redraw(False)
        preview.changed.connect(from_mouse)
        row = QHBoxLayout()
        row.addStretch(1)
        no = QPushButton("Annuler")
        no.clicked.connect(dlg.reject)
        yes = QPushButton("Rogner")
        yes.setObjectName("primary")
        yes.setDefault(True)
        yes.clicked.connect(dlg.accept)
        row.addWidget(no)
        row.addWidget(yes)
        lay.addLayout(row)
        redraw()
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return None
        self._crop_all = everywhere.isChecked()
        f = preview.frame
        return QRect(round(f.x()), round(f.y()), round(f.width()), round(f.height())).intersected(QRect(0, 0, W, H))

    def copy_text_in(self, rect):
        """« Copier le texte » : lit le texte (PDF, sinon OCR) sous le rectangle tracé, le montre pour vérification,
        puis le place dans le presse-papiers et le garde pour l'outil Texte."""
        if self.base_pix is None or self.canvas.width() < 1 or self.canvas.height() < 1:
            return
        kx, ky = self.base_pix.width() / self.canvas.width(), self.base_pix.height() / self.canvas.height()
        zone = QRectF(rect.x() * kx, rect.y() * ky, rect.width() * kx, rect.height() * ky)
        if zone.width() < 4 or zone.height() < 4:
            return
        self._ensure_fix_boxes()
        source = self._fix_source
        text = join_words_in_lines([(rr, t) for rr, t in (self._fix_boxes or [])
                                    if zone.adjusted(-2, -2, 2, 2).contains(rr.center())])
        if not text.strip():
            source = "ocr"
            text = self._ocr_zone_text(zone)
        if not text.strip():
            QMessageBox.information(self, "Copier le texte",
                                    "Aucun texte n'a été lu dans ce cadre.\nTracez-le un peu plus large, autour du texte.")
            return
        dlg = QDialog(self)
        dlg.setWindowTitle("Copier le texte")
        dlg.setMinimumWidth(520)
        lay = QVBoxLayout(dlg)
        head = QLabel("<b>Lu par l'OCR : vérifiez chaque chiffre</b> (1 et 7, 0 et O se confondent parfois). "
                      "Corrigez ci-dessous si besoin :" if source == "ocr" else
                      "Texte lu dans le PDF (exact). Vous pouvez le modifier avant de le copier :")
        head.setWordWrap(True)
        lay.addWidget(head)
        edit = QPlainTextEdit()
        edit.setPlainText(text)
        edit.setMinimumHeight(110)
        edit.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        lay.addWidget(edit)
        nospace = QCheckBox("Retirer les espaces (numéro collé d'un seul bloc)")
        lay.addWidget(nospace)
        orig = text
        nospace.toggled.connect(lambda on: edit.setPlainText(re.sub(r"\s+", "", orig) if on else orig))
        box = QDialogButtonBox()
        ok_btn = box.addButton("Copier", QDialogButtonBox.ButtonRole.AcceptRole)
        ok_btn.setObjectName("primary")
        box.addButton("Annuler", QDialogButtonBox.ButtonRole.RejectRole)
        box.accepted.connect(dlg.accept)
        box.rejected.connect(dlg.reject)
        lay.addWidget(box)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        final = edit.toPlainText().strip()
        if not final:
            return
        QApplication.clipboard().setText(final)
        self.win._copied_text_once = final
        self.hint_label.setText("")
        self.btn_copytext.setChecked(False)
        self.win.status_saved.setText("✓ Texte copié : outil « Texte » pour le poser sur la page (ou Ctrl+V dans une boîte)")

    def _ocr_zone_text(self, zone):
        """Lecture OCR directe d'un cadre (agrandi) quand les mots de la page n'y suffisent pas."""
        if shutil.which("tesseract") is None or self.base_pix is None:
            return ""
        crop = self.base_pix.copy(zone.toRect().adjusted(-4, -4, 4, 4).intersected(self.base_pix.rect()))
        if crop.isNull():
            return ""
        k = max(1.0, 90.0 / max(1, crop.height()))
        if k > 1.0:
            crop = crop.scaled(int(crop.width() * k), int(crop.height() * k), Qt.AspectRatioMode.KeepAspectRatio,
                               Qt.TransformationMode.SmoothTransformation)
        tmp = os.path.join(self.win.work_dir_obj.name, "copie-zone.png")
        crop.save(tmp, "PNG")
        try:
            langs = subprocess.run(["tesseract", "--list-langs"], capture_output=True, text=True, timeout=30).stdout.split()
            lang = ["-l", "fra"] if "fra" in langs else []
            out = subprocess.run(["tesseract", tmp, "stdout"] + lang + ["--psm", "6"], capture_output=True, text=True,
                                 timeout=60).stdout
        except (OSError, subprocess.SubprocessError):
            return ""
        return "\n".join(line.strip() for line in out.splitlines() if line.strip())

    def print_page(self):
        """Imprime la page telle qu'elle est affichée."""
        self.ensure_flat()
        pix = self.baked_full()
        self.win.print_image(pix, self)

    def save_as_image(self):
        """« En image » : enregistre la page telle qu'elle apparaît (retouches comprises) en fichier JPG ou PNG.
        Petite fenêtre pour le format et la qualité (curseur à 92 au départ, poids réel affiché), puis
        choix du nom et du dossier. Le PDF en cours et la page ne sont pas modifiés."""
        self.ensure_flat()
        pix = self.baked_full()
        if pix is None or pix.isNull():
            QMessageBox.warning(self, "Enregistrer en image", "Impossible de préparer l'image de cette page.")
            return
        dlg = ImageExportDialog(self, pix)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        fmt = dlg.fmt()
        exts = (".png",) if fmt == "png" else (".jpg", ".jpeg")
        base = os.path.splitext(self.win.pdf_path or os.path.expanduser("~/page"))[0]
        try:
            num = self.win.grid_order.index(self.entry_id) + 1
        except ValueError:
            num = 1
        path, _flt = QFileDialog.getSaveFileName(
            self, "Enregistrer l'image", f"{base}-page{num}.{fmt}",
            "Image PNG (*.png)" if fmt == "png" else "Image JPEG (*.jpg *.jpeg)")
        if not path:
            return
        if os.path.splitext(path)[1].lower() not in exts:
            path += "." + fmt
            if os.path.exists(path):
                r = QMessageBox.question(self, "Enregistrer l'image",
                    f"« {os.path.basename(path)} » existe déjà. Le remplacer ?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No)
                if r != QMessageBox.StandardButton.Yes:
                    return
        if not dlg.save_to(path) or not os.path.isfile(path):
            QMessageBox.warning(self, "Enregistrer en image",
                f"L'image n'a pas pu être écrite dans :\n{path}\n\nVérifiez les droits d'écriture du dossier et l'espace disque.")
            return
        QMessageBox.information(self, "Enregistrer en image",
            f"Image enregistrée :\n{path}\n\nPoids : {human_size(os.path.getsize(path))}")

    # ---------- navigation ----------
    def _neighbor(self, step):
        """Page voisine dans l'ordre de la grille (step = -1 ou +1), ou None."""
        order = self.win.grid_order
        if self.entry_id not in order:
            return None
        i = order.index(self.entry_id) + step
        return order[i] if 0 <= i < len(order) and order[i] in self.win.page_entries else None

    def go_prev(self):
        """Page précédente (←) ; les retouches de la page quittée sont enregistrées."""
        self._goto(self._neighbor(-1))

    def go_next(self):
        """Page suivante (→) ; les retouches de la page quittée sont enregistrées."""
        self._goto(self._neighbor(1))

    def _goto(self, target):
        """Enregistre la page en cours, puis affiche la page `target`."""
        if target is None:
            return
        self.commit()
        self._stash_history()
        self.load_entry(target, keep_zoom=True)

    @staticmethod
    def _page_sig(entry):
        """Empreinte de la page enregistrée : l'historique n'est rendu que si la page n'a pas changé entre-temps."""
        return (entry.get("source_path"), entry.get("source_page"), entry.get("rotation", 0) or 0)

    def _stash_history(self):
        """Garde l'historique d'annulation de la page quittée (dans la limite de mémoire), pour Annuler au retour."""
        entry = self.win.page_entries.get(self.entry_id)
        if entry is None or not (self.history or self.redo_stack):
            return
        self._page_hist.pop(self.entry_id, None)
        self._page_hist[self.entry_id] = {"history": self.history, "redo": self.redo_stack, "sig": self._page_sig(entry),
                                          "flat": getattr(self, "_flat_on_leave", False)}
        self._flat_on_leave = False
        while len(self._page_hist) > self.hist_pages or (len(self._page_hist) > 1 and self._hist_size() > self.hist_bytes):
            self._page_hist.pop(next(iter(self._page_hist)))           # la page quittée il y a le plus longtemps d'abord

    def _hist_size(self):
        """Mémoire approximative des historiques gardés (une image partagée n'est comptée qu'une fois)."""
        seen, total = set(), 0
        for h in self._page_hist.values():
            for snap in h["history"] + h["redo"]:
                pm = snap.get("base")
                if pm is not None and pm.cacheKey() not in seen:
                    seen.add(pm.cacheKey())
                    total += pm.width() * pm.height() * 4
        return total

    # ---------- enregistrement dans la page ----------
    def commit(self):
        """Écrit les retouches dans la page (entrée de la grille)."""
        if getattr(self, "_erase_pending", None) is not None:
            self._erase_accept()                            # une zone de Gommer encore posée est validée d'abord
        self._flat_on_leave = bool(self.ensure_flat())     # des annotations viennent d'être fondues : on pourra les rouvrir au retour
        entry = self.win.page_entries.get(self.entry_id)
        if entry is None or self.base_pix is None or not self.has_changes():
            return
        win, eid = self.win, self.entry_id
        if not self.pixel_dirty and params_are_default(self.params):
            # Simple rotation : on garde la page telle quelle et on la fait
            # pivoter au moment de créer le PDF (aucune perte de qualité).
            entry["rotation"] = self.rotation
            if eid in win.cards:
                win.cards[eid].set_rotation(self.rotation)
        else:
            final = self.baked_full()
            if final is None or final.isNull():
                return
            ext = "png" if self.params["filter"] == "bw" else "jpg"
            path = os.path.join(win.work_dir_obj.name, f"edited-{eid}-{win.next_entry_id}.{ext}")
            final.save(path, "PNG" if ext == "png" else "JPEG", -1 if ext == "png" else 92)
            win.next_entry_id += 1
            if not entry["is_image"]:
                entry["dpi"] = pdf_page_dpi(entry["source_path"], entry["source_page"])
            entry["source_path"] = path
            entry["thumb_path"] = path
            entry["is_image"] = True
            entry["source_page"] = None
            entry["rotation"] = 0
            if eid in win.cards:
                win.cards[eid].reload_thumbnail(path)
            # la page est maintenant figée : l'état de la visionneuse repart de là
            self.base_pix, self.rotation = final, 0
            self.params, self.baseline = dict(DEFAULT_PARAMS), dict(DEFAULT_PARAMS)
            self.pixel_dirty = False
        win.modified_entries.add(eid)
        if eid in win.cards:
            win.cards[eid].set_modified_marker(True)
        win.refresh_order_list()

    def saved_changes(self):
        """La page a-t-elle déjà été modifiée et enregistrée (par la visionneuse
        ou par « Nettoyer et rogner ») par rapport à son état d'origine ?"""
        entry = self.win.page_entries.get(self.entry_id)
        original = self.win.original_entries.get(self.entry_id)
        return bool(entry and original and (
            entry.get("source_path") != original.get("source_path")
            or (entry.get("rotation", 0) or 0) != (original.get("rotation", 0) or 0)))

    def revert_original(self):
        """Revient à la page d'origine (avant toute retouche)."""
        reply = QMessageBox.question(
            self, "Revenir à l'original",
            "Annuler toutes les retouches de cette page (pivoter, filtre, rognage, "
            "gomme...) et revenir à la page d'origine ?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        if reply != QMessageBox.StandardButton.Yes:
            return
        self.win.restore_original(self.entry_id)
        self.load_entry(self.entry_id)

    def discard_and_close(self):
        """Ferme sans enregistrer les retouches de la page affichée."""
        if self.has_changes():
            reply = QMessageBox.question(
                self, tr("Quitter sans enregistrer"),
                tr("Abandonner les retouches de cette page et fermer la visionneuse ?"),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)
            if reply != QMessageBox.StandardButton.Yes:
                return
        elif self.saved_changes():
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Icon.Question)
            box.setWindowTitle("Fermer la visionneuse")
            box.setText(
                "Cette page a déjà été modifiée (« Nettoyer et rogner » ou retouche enregistrée).\n"
                "Vous n'avez fait aucune nouvelle retouche depuis.\n\n"
                "Que voulez-vous faire de cette page ?")
            keep_btn = box.addButton("Garder la page modifiée", QMessageBox.ButtonRole.AcceptRole)
            origin_btn = box.addButton("Revenir à la page d'origine", QMessageBox.ButtonRole.DestructiveRole)
            cancel_btn = box.addButton("Annuler", QMessageBox.ButtonRole.RejectRole)
            box.setDefaultButton(keep_btn)
            box.setEscapeButton(cancel_btn)
            box.exec()
            clicked = box.clickedButton()
            if clicked is cancel_btn or clicked is None:
                return          # on reste dans la visionneuse
            if clicked is origin_btn:
                self.win.restore_original(self.entry_id)
        self._discard = True
        self.reject()

    def done(self, result):
        """Fermeture : les retouches sont enregistrées, sauf après « Quitter sans enregistrer »."""
        if not getattr(self, "_discard", False):
            self._erase_accept()
            self.commit()
            self._stash_history()
        super().done(result)
