"""Cartes de la grille de miniatures (PageCard) et liste « Ordre final » (OrderListWidget).

Module de l'éditeur de PDF (Boîte à outils Dolphin), extrait de pdf_page_picker.py : le code est identique."""
import sys
import os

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
    from PyQt6.QtWidgets import QApplication, QVBoxLayout, QLabel, QWidget, QCheckBox, QListWidget, QFrame, QRubberBand, QAbstractItemView
    from PyQt6.QtCore import Qt, QObject, QEvent, QTimer, QRect
    from PyQt6.QtGui import QPixmap, QTransform, QPainter, QImageReader, QColor, QPalette, QPen
    from PyQt6.QtGui import QCursor
except ImportError:
    print("ERREUR: python3-pyqt6 n'est pas installé.", file=sys.stderr)
    print(__import__("projet").CONSEIL_PYQT, file=sys.stderr)
    sys.exit(2)


from pdf_ui import (
    set_tooltip, with_page_border,
)


# Taille des miniatures de la grille de gauche : réglable (curseur « Taille »),
# mémorisée d'une session à l'autre. On ne règle que la largeur de la
# miniature ; la hauteur (format portrait 3:4) et la largeur de la carte
# (miniature + marges) en découlent.
THUMB_W_MIN, THUMB_W_MAX, THUMB_W_DEFAULT = 120, 460, 220
CARD_PAD = 22         # marges + cadre autour de la miniature
GRID_SPACING = 12
LONG_DOCUMENT = 200   # au-delà, les images des pages ne sont lues que lorsqu'elles apparaissent à l'écran
THUMB_W = THUMB_W_DEFAULT
THUMB_H = round(THUMB_W * 4 / 3)
CARD_W = THUMB_W + CARD_PAD
THUMB_SIZE_FILE = os.path.expanduser("~/.config/dolphin-scripts/pdf_editor_thumb_size.txt")


ORDER_WIDTH_FILE = os.path.expanduser("~/.config/dolphin-scripts/pdf_editor_order_width.txt")
ORDER_W_MIN, ORDER_W_MAX, ORDER_W_DEFAULT = 260, 900, 340


def load_order_width():
    """Largeur mémorisée du panneau « Ordre final »."""
    try:
        with open(ORDER_WIDTH_FILE, encoding="utf-8") as fh:
            value = int(fh.read().strip())
    except (OSError, ValueError):
        return ORDER_W_DEFAULT
    return max(ORDER_W_MIN, min(ORDER_W_MAX, value))


def save_order_width(value):
    """Mémorise la largeur du panneau « Ordre final »."""
    try:
        os.makedirs(os.path.dirname(ORDER_WIDTH_FILE), exist_ok=True)
        with open(ORDER_WIDTH_FILE, "w", encoding="utf-8") as fh:
            fh.write(f"{int(value)}\n")
    except OSError:
        pass


ORDER_SIDE_FILE = os.path.expanduser("~/.config/dolphin-scripts/pdf_editor_order_side.txt")


def load_order_side():
    """Côté mémorisé du panneau « Ordre final » : « gauche » ou « droite » (par défaut)."""
    try:
        with open(ORDER_SIDE_FILE, encoding="utf-8") as fh:
            return "gauche" if fh.read().strip() == "gauche" else "droite"
    except OSError:
        return "droite"


def save_order_side(cote):
    """Mémorise le côté du panneau « Ordre final »."""
    try:
        os.makedirs(os.path.dirname(ORDER_SIDE_FILE), exist_ok=True)
        with open(ORDER_SIDE_FILE, "w", encoding="utf-8") as fh:
            fh.write(cote + "\n")
    except OSError:
        pass


def load_thumb_width():
    """Taille mémorisée des miniatures de la grille."""
    try:
        with open(THUMB_SIZE_FILE, encoding="utf-8") as fh:
            value = int(fh.read().strip())
    except (OSError, ValueError):
        return THUMB_W_DEFAULT
    return max(THUMB_W_MIN, min(THUMB_W_MAX, value))


def save_thumb_width(value):
    """Mémorise la taille des miniatures de la grille."""
    try:
        os.makedirs(os.path.dirname(THUMB_SIZE_FILE), exist_ok=True)
        with open(THUMB_SIZE_FILE, "w", encoding="utf-8") as fh:
            fh.write(f"{int(value)}\n")
    except OSError:
        pass


class GrilleCartes(QWidget):
    """Fond de la grille : place lui-même les cartes, toutes de même taille, en lignes de `colonnes` cartes.
    Un QGridLayout ne convient pas : il ne dépasse pas 524 287 points de haut et écrase les cartes d'un très long document."""
    MARGE = 14
    HAUTEUR_MAX = 16777215          # limite de Qt pour une fenêtre ou un cadre (plus de 80 000 pages à la taille normale)

    def placer(self, carte, rang, colonnes):
        """Place la carte au rang donné (à partir de 0)."""
        if carte.parent() is not self:
            carte.setParent(self)
            carte.show()
        pas_x, pas_y = self._pas
        ligne, colonne = divmod(rang, colonnes)
        carte.setGeometry(self.MARGE + colonne * pas_x, self.MARGE + ligne * pas_y, pas_x - GRID_SPACING, pas_y - GRID_SPACING)

    def mesurer(self, carte, nombre, colonnes):
        """Taille des cartes (d'après l'une d'elles) et taille de la grille pour ce nombre de cartes."""
        carte.layout().invalidate()
        self._pas = (carte.maximumWidth() + GRID_SPACING, carte.sizeHint().height() + GRID_SPACING)
        lignes = -(-nombre // colonnes)
        self.setMinimumSize(2 * self.MARGE + min(nombre, colonnes) * self._pas[0] - GRID_SPACING,
                            min(self.HAUTEUR_MAX, 2 * self.MARGE + lignes * self._pas[1] - GRID_SPACING))

    def disposer(self, cartes, colonnes):
        """Place toutes les cartes, dans l'ordre donné."""
        if not cartes:
            self.setMinimumSize(0, 0)
            return
        self.mesurer(cartes[0], len(cartes), colonnes)
        for rang, carte in enumerate(cartes):
            self.placer(carte, rang, colonnes)


class GridRubberBand(QObject):
    """Sélection à la souris : on glisse sur le FOND de la grille (pas sur une vignette, qui reste le
    glisser-déposer pour réordonner) et un cadre se trace ; toutes les vignettes touchées sont cochées
    comme si on avait cliqué dessus. Sans Ctrl la sélection est remplacée, avec Ctrl elle s'ajoute à celle
    qui existe. La grille défile toute seule quand le cadre approche d'un bord."""

    def __init__(self, win, scroll, container):
        super().__init__(container)
        self.win, self.scroll, self.container = win, scroll, container
        self.band = QRubberBand(QRubberBand.Shape.Rectangle, container)
        self.start = None
        self.last = None
        self.active = False
        self.timer = QTimer(self)
        self.timer.setInterval(30)
        self.timer.timeout.connect(self._autoscroll)
        container.installEventFilter(self)

    def _reset(self):
        self.timer.stop()
        self.band.hide()
        self.start, self.last, self.active = None, None, False

    def _rect(self):
        return QRect(self.start, self.last).normalized().intersected(self.container.rect())

    def _autoscroll(self):
        if not self.active:
            return
        vp = self.scroll.viewport()
        y = vp.mapFromGlobal(QCursor.pos()).y()
        bar = self.scroll.verticalScrollBar()
        edge = 28
        if y < edge:
            bar.setValue(bar.value() - max(6, (edge - y) // 2))
        elif y > vp.height() - edge:
            bar.setValue(bar.value() + max(6, (y - (vp.height() - edge)) // 2))
        else:
            return
        self.last = self.container.mapFromGlobal(QCursor.pos())
        self.band.setGeometry(self._rect())

    def eventFilter(self, obj, ev):
        if obj is not self.container:
            return False
        t = ev.type()
        if t == QEvent.Type.Resize:
            self.win.update_grid_hint()      # le message « grille vide » suit la taille de la grille
            return False
        if t == QEvent.Type.MouseButtonPress and ev.button() == Qt.MouseButton.LeftButton:
            pos = ev.position().toPoint()
            # un clic qui vient d'une vignette (remonté jusqu'ici) ne lance pas de cadre
            self.start = pos if self.container.childAt(pos) is None else None
            self.last, self.active = pos, False
            return False
        if self.start is None:
            return False
        if t == QEvent.Type.MouseMove and (ev.buttons() & Qt.MouseButton.LeftButton):
            self.last = ev.position().toPoint()
            if not self.active and (self.last - self.start).manhattanLength() >= QApplication.startDragDistance() + 2:
                self.active = True
                self.timer.start()
            if self.active:
                self.band.setGeometry(self._rect())
                self.band.show()
                return True
            return False
        if t == QEvent.Type.MouseButtonRelease and ev.button() == Qt.MouseButton.LeftButton:
            was_active = self.active
            if was_active:
                self.last = ev.position().toPoint()
                self._select(self._rect(), bool(ev.modifiers() & Qt.KeyboardModifier.ControlModifier))
            self._reset()
            return was_active
        return False

    def _select(self, rect, add):
        win = self.win
        touched = {eid for eid, card in win.cards.items() if card.isVisible() and card.geometry().intersects(rect)}
        if not touched and add:
            return
        win._bulk_update = True
        try:
            for eid, card in win.cards.items():
                want = eid in touched or (add and card.checkbox.isChecked())
                if card.checkbox.isChecked() != want:
                    card.checkbox.setChecked(want)
        finally:
            win._bulk_update = False
        win.refresh_order_list()


class MarksOverlay(QWidget):
    """Couche transparente posée sur la miniature d'une carte : y dessine les numéros et
    le filigrane (réglés dans « Finitions ») tels qu'ils seront dans le PDF final.
    Laisse passer tous les clics ; ne modifie aucun fichier."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.info = None     # None, ou dict(rank, total, numbering, watermark, wm_pages, w_pt, h_pt)

    def set_info(self, info):
        """Nouveaux réglages à dessiner (None : rien). Ne redessine que si ça change."""
        if info != self.info:
            self.info = info
            self.update()

    def paintEvent(self, event):
        info = self.info
        thumb = self.parentWidget()
        pix = thumb.pixmap() if thumb is not None else None
        if not info or pix is None or pix.isNull() or pdf_finish is None:
            return
        w_pt, h_pt = info["w_pt"], info["h_pt"]
        if (pix.width() > pix.height()) != (w_pt > h_pt):      # page pivotée : on suit la miniature
            w_pt, h_pt = h_pt, w_pt
        # la miniature est centrée dans la case ; on retire sa fine bordure de 2 px
        x0 = (self.width() - pix.width()) / 2.0 + 2
        y0 = (self.height() - pix.height()) / 2.0 + 2
        pw, ph = pix.width() - 4, pix.height() - 4
        if pw <= 0 or ph <= 0:
            return
        painter = QPainter(self)
        painter.translate(x0, y0)
        painter.scale(pw / w_pt, ph / h_pt)
        pdf_finish.draw_marks(painter, w_pt, h_pt, info["rank"], info["total"],
                              info["numbering"], info["watermark"], info["wm_pages"])
        painter.end()


def lire_reduit(chemin, largeur, hauteur):
    """Lit une image en la réduisant dès la lecture pour tenir dans largeur x hauteur (bien plus rapide que tout lire)."""
    reader = QImageReader(chemin)
    size = reader.size()
    if size.isValid() and size.width() > 0 and size.height() > 0:
        target = size.scaled(largeur, hauteur, Qt.AspectRatioMode.KeepAspectRatio)
        if target.width() < size.width():
            reader.setScaledSize(target)
    image = reader.read()
    return QPixmap.fromImage(image) if not image.isNull() else QPixmap(chemin)


class PageCard(QFrame):
    """Une case représentant une page : miniature (avec la case à cocher et
    les repères ⇅ / ✎ posés dessus) et son numéro dessous, avec un cadre
    qui change selon l'état coché. La rotation se fait depuis la
    visionneuse (double-clic), pas directement sur la carte."""

    def __init__(self, page_num, image_path, on_toggle, on_preview=None,
                 thumb_w=THUMB_W_DEFAULT, on_drag=None, on_menu=None, a_la_demande=False, on_click=None):
        """a_la_demande : l'image n'est lue que lorsque la carte apparaît à l'écran (très long document)."""
        super().__init__()
        self.page_num = page_num
        self.on_toggle = on_toggle
        self.on_preview = on_preview
        self.on_drag = on_drag      # callback(phase, carte, position écran)
        self.on_menu = on_menu      # callback(carte, position écran)
        self.on_click = on_click    # callback(page_num, touches enfoncées)
        self.image_path = image_path
        self.thumb_w = thumb_w
        self.thumb_h = round(thumb_w * 4 / 3)
        self.rotation = 0
        self._highlighted = False
        self._press_pos = None
        self._dragging = False
        self.setObjectName("pageCard")
        self.setFixedWidth(self.thumb_w + CARD_PAD)

        layout = QVBoxLayout()
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        self.thumb = QLabel()
        self.thumb.setObjectName("thumb")
        self.thumb.setFixedSize(self.thumb_w, self.thumb_h)
        self.thumb.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.base_pixmap = None
        self._a_charger = a_la_demande
        layout.addWidget(self.thumb, alignment=Qt.AlignmentFlag.AlignHCenter)
        self.marks = MarksOverlay(self.thumb)       # numéros / filigrane (Finitions)
        self.marks.setGeometry(0, 0, self.thumb_w, self.thumb_h)

        self.number_label = QLabel(str(page_num))
        self.number_label.setObjectName("pageNumber")
        self.number_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.number_label)

        # Case à cocher posée EN HAUT À GAUCHE de la miniature
        self.checkbox = QCheckBox(self.thumb)
        self.checkbox.setFixedSize(22, 22)
        self.checkbox.move(7, 7)
        self.checkbox.stateChanged.connect(self._toggled)

        # Repères en pastilles, en haut à droite de la miniature : ✎ (orange)
        # = contenu modifié (rotation, recadrage, luminosité/contraste) ;
        # ⇅ (rouge) = page déplacée dans l'ordre final. Deux infos, deux
        # couleurs, deux symboles : pas de confusion sur un long document.
        self.modified_marker = QLabel("✎", self.thumb)
        self.modified_marker.setObjectName("modifiedBadge")
        self.moved_marker = QLabel("⇅", self.thumb)
        self.moved_marker.setObjectName("movedBadge")
        for badge in (self.modified_marker, self.moved_marker):
            badge.setFixedSize(20, 20)
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            badge.setVisible(False)
        self._place_markers()

        self.setLayout(layout)
        self.checkbox.raise_()
        if not a_la_demande:
            self._montrer_miniature()
            self._poser_infobulles()

    def _poser_infobulles(self):
        """Info-bulles de la carte (en même temps que l'image : leur style coûte cher sur des milliers de cartes)."""
        set_tooltip(self.thumb,
            "<b>Cliquez</b> pour choisir la page (cadre rouge), sans changer sa case.<br>"
            "<b>Glissez</b> la page pour la déplacer (un trait montre où elle ira).<br>"
            "Clic droit : déplacer au début / à la fin / à une position.<br>"
            "Double-cliquez pour ouvrir la visionneuse :<br>"
            "• Voir cette page en grand<br>"
            "• 🖨️ Imprimer<br>"
            "• 🖼️ Enregistrer la page en image (JPG / PNG)<br>"
            "• ↻ Pivoter par 90°<br>"
            "• ✂️ Rogner : garder seulement un cadre (remplace la page)<br>"
            "• Régler la luminosité et le contraste"
        )
        set_tooltip(self.checkbox,
            "Cochez pour ajouter cette page à l'ordre final (à droite). "
            "<b>Ctrl + clic</b> n'importe où sur la page fait la même chose.<br>"
            "<b>Maj + clic</b> : cochez (ou décochez) d'un coup toutes les pages "
            "entre la dernière page cliquée et celle-ci."
        )
        set_tooltip(self.modified_marker,
            "Page modifiée (rotation, recadrage/capture de zone, "
            "luminosité/contraste, ou « Nettoyer et rogner »).<br>"
            "« Restaurer » ou « Revenir à la page d'origine » dans la "
            "visionneuse la remet comme avant."
        )
        if not self.moved_marker.toolTip():
            set_tooltip(self.moved_marker, "Page déplacée dans l'ordre final.")

    def _montrer_miniature(self):
        """Lit l'image de la page et l'affiche."""
        self._a_charger = False
        self.base_pixmap = self._load(self.image_path)
        if not self.base_pixmap.isNull():
            self.thumb.setPixmap(self.base_pixmap)
        else:
            # Le chargement de la miniature a échoué (fichier absent,
            # permissions, format non supporté...) - on l'affiche
            # explicitement au lieu de laisser une case blanche
            # silencieuse qui ressemble à un bug indétectable.
            self.thumb.setObjectName("thumbMissing")
            self.thumb.setText(f"⚠️ Miniature\nindisponible\n\n{os.path.basename(self.image_path)}")
            self.thumb.setWordWrap(True)

    def _charger_si_visible(self):
        """Carte à l'écran dont l'image n'est pas encore lue : on la lit, puis on remet la rotation choisie."""
        if self._a_charger:
            self._montrer_miniature()
            self._poser_infobulles()
            if self.rotation:
                self.set_rotation(self.rotation)

    def paintEvent(self, event):
        """Qt ne dessine que les cartes visibles : c'est le moment de lire l'image de celles qui attendent."""
        super().paintEvent(event)
        if self._a_charger:
            QTimer.singleShot(0, self._charger_si_visible)

    def _place_markers(self):
        """Place les pastilles ✎ et ⇅ en haut à droite de la miniature."""
        self.modified_marker.move(self.thumb_w - 27, 7)
        self.moved_marker.move(self.thumb_w - 51, 7)

    def _fit(self, pixmap):
        """Réduit une image à la taille de la miniature, avec une fine bordure."""
        return with_page_border(pixmap.scaled(
            self.thumb_w - 4, self.thumb_h - 4, Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        ))

    def _load(self, image_path):
        """Lit l'image directement à la taille voulue (lecture réduite, donc
        rapide et peu gourmande en mémoire même avec un gros document)."""
        pix = lire_reduit(image_path, self.thumb_w * 2 - 8, self.thumb_h * 2 - 8)
        if pix.isNull():
            return pix
        return self._fit(pix)

    def set_size(self, thumb_w):
        """Change la taille de la miniature (curseur « Taille »)."""
        if thumb_w == self.thumb_w:
            return
        self.thumb_w = thumb_w
        self.thumb_h = round(thumb_w * 4 / 3)
        self.setFixedWidth(self.thumb_w + CARD_PAD)
        self.thumb.setFixedSize(self.thumb_w, self.thumb_h)
        self.marks.setGeometry(0, 0, self.thumb_w, self.thumb_h)
        self._place_markers()
        if self._a_charger or self.base_pixmap.isNull():
            return
        self.base_pixmap = self._load(self.image_path)
        self.set_rotation(self.rotation)

    def set_display_number(self, display_num):
        """Change uniquement le numéro affiché sous la miniature.
        Ne touche PAS à self.page_num (l'identifiant interne stable
        utilisé pour la sélection/prévisualisation) - seul le texte
        visible change, pour refléter la position réelle de la carte
        dans la grille plutôt que son identifiant de création."""
        self.number_label.setText(str(display_num))

    def set_moved_marker(self, active, tooltip_text=None):
        """Affiche ou cache la pastille ⇅ (page déplacée)."""
        self.moved_marker.setVisible(active)
        if active and tooltip_text:
            set_tooltip(self.moved_marker, tooltip_text)

    def set_modified_marker(self, active):
        """Affiche ou cache la pastille ✎ (page retouchée)."""
        self.modified_marker.setVisible(active)

    def set_highlighted(self, highlighted):
        """Entoure la carte d'un cadre rouge quand la page correspondante
        est sélectionnée dans le panneau \"Ordre final\" - le seul moyen de
        repérer visuellement, dans la grille, quelle page on déplace avec
        ▲/▼. Couleur volontairement différente de celle de l'état "coché".
        Passe par une propriété dynamique + une règle du STYLE global
        (jamais setStyleSheet sans sélecteur sur la carte : il s'appliquait
        aussi à tous ses enfants). Sans effet si l'état ne change pas."""
        if highlighted == self._highlighted:
            return
        self._highlighted = highlighted
        self.setProperty("inOrderSelection", highlighted)
        # Le cadre passe de 2 à 3 px : on retire 1 px de marge pour que la
        # miniature ne saute pas quand la sélection change.
        margin = 7 if highlighted else 8
        self.layout().setContentsMargins(margin, margin, margin, margin)
        self.style().unpolish(self)
        self.style().polish(self)

    def set_rotation(self, rotation):
        """Met à jour la miniature affichée sur la carte pour refléter
        une rotation décidée depuis la visionneuse."""
        self.rotation = rotation
        if not self._a_charger and not self.base_pixmap.isNull():
            rotated = self.base_pixmap.transformed(
                QTransform().rotate(self.rotation), Qt.TransformationMode.SmoothTransformation
            )
            self.thumb.setPixmap(self._fit(rotated))

    def reload_thumbnail(self, new_image_path):
        """Recharge complètement la miniature depuis une nouvelle
        image (contenu différent, pas juste une rotation) - utilisé
        après une capture de zone qui remplace la page. Réinitialise
        la rotation à 0 : le recadrage se fait sur l'image déjà
        tournée telle qu'affichée, la rotation est donc "absorbée"
        dans le nouveau contenu."""
        self.rotation = 0
        self.image_path = new_image_path
        if self._a_charger:
            self._a_charger = False
            self._poser_infobulles()
        self.base_pixmap = self._load(new_image_path)
        if not self.base_pixmap.isNull():
            self.thumb.setPixmap(self.base_pixmap)

    def _toggled(self):
        """Case cochée/décochée : change le cadre de la carte et prévient la fenêtre."""
        checked = self.checkbox.isChecked()
        self.setObjectName("pageCardChecked" if checked else "pageCard")
        self.style().unpolish(self)
        self.style().polish(self)
        self.on_toggle(self.page_num, checked)

    def mousePressEvent(self, event):
        # Un clic sur la carte choisit la page, sans toucher à sa case : ouvrir une page dans la visionneuse la
        # décochait, et elle manquait ensuite dans le PDF. Un clic sur la case, ou Ctrl + clic sur la page, coche ou décoche.
        # (Le choix se fait au RELÂCHEMENT, et seulement si on n'a pas
        # déplacé la carte : appuyer puis glisser sert à déplacer la page.)
        self._dragging = False
        self._press_pos = None
        if event.button() == Qt.MouseButton.LeftButton:
            self._press_pos = event.position().toPoint()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        """Au-delà d'un petit déplacement, la carte est glissée (déplacement de la page)."""
        if self._press_pos is not None and (event.buttons() & Qt.MouseButton.LeftButton) and self.on_drag:
            gpos = event.globalPosition().toPoint()
            if not self._dragging:
                if (event.position().toPoint() - self._press_pos).manhattanLength() >= QApplication.startDragDistance() + 4:
                    self._dragging = True
                    self.on_drag("start", self, gpos)
            if self._dragging:
                self.on_drag("move", self, gpos)
                return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        """Fin du glisser, ou simple clic : choisit la page."""
        if event.button() == Qt.MouseButton.LeftButton:
            if self._dragging:
                self._dragging = False
                self._press_pos = None
                if self.on_drag:
                    self.on_drag("end", self, event.globalPosition().toPoint())
                return
            if self._press_pos is not None:
                self._press_pos = None
                if self.on_click:
                    self.on_click(self.page_num, event.modifiers())
                return
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        """Double-clic : ouvre la page dans la visionneuse."""
        self._press_pos = None     # rien à faire au relâchement qui suit
        if self.on_preview:
            self.on_preview(self.page_num)
        super().mouseDoubleClickEvent(event)

    def contextMenuEvent(self, event):
        """Clic droit : menu déplacer au début / à la fin / à une position."""
        if self.on_menu:
            self.on_menu(self, event.globalPos())
            event.accept()
        else:
            super().contextMenuEvent(event)


class OrderListWidget(QListWidget):
    """Liste "Ordre final" avec réordonnancement à la souris.

    Le glisser-déposé natif de Qt (QDrag) est volontairement abandonné : selon
    le système (X11, Wayland...) il affichait un « sens interdit » partout et
    refusait tout dépôt. Ici, le déplacement est géré à la main : on appuie sur
    une vignette, on la déplace (un repère montre où elle ira), on relâche.
    Rien ne passe par le mécanisme de glisser-déposé du système.

    Comme avant, la liste ne se réordonne jamais elle-même : on indique juste
    (entry_id, rang visé) à on_drop, et c'est grid_order, côté fenêtre
    principale, qui est modifié puis la liste reconstruite."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.on_drop = None  # callback(entry_id, target_row)
        self._press_pos = None
        self._press_id = None
        self._moving = False
        self._target_row = -1
        self._src_row = -1
        self.setDragEnabled(False)
        self.setAcceptDrops(False)
        self.setDragDropMode(QAbstractItemView.DragDropMode.NoDragDrop)
        self._scroll_timer = QTimer(self)
        self._scroll_timer.setInterval(40)
        self._scroll_timer.timeout.connect(self._auto_scroll)

    # ---- calcul de la destination -------------------------------------
    def _row_at(self, pt):
        """Rang de la vignette visée : celle sous le curseur, sinon la plus proche."""
        row = self.indexAt(pt).row()
        if row != -1:
            return row
        best, best_row = None, -1
        for r in range(self.count()):
            c = self.visualItemRect(self.item(r)).center()
            dist = (c.x() - pt.x()) ** 2 + (c.y() - pt.y()) ** 2
            if best is None or dist < best:
                best, best_row = dist, r
        return best_row

    def _end_move(self):
        """Termine (ou annule) le déplacement en cours dans la liste."""
        self._moving = False
        self._press_pos = None
        self._press_id = None
        self._target_row = -1
        self._scroll_timer.stop()
        self.viewport().unsetCursor()
        self.viewport().update()

    # ---- événements souris --------------------------------------------
    def mousePressEvent(self, event):
        """Mémorise la vignette appuyée (début possible d'un déplacement)."""
        self._moving = False
        self._press_pos = None
        self._press_id = None
        if event.button() == Qt.MouseButton.LeftButton:
            item = self.itemAt(event.position().toPoint())
            if item is not None:
                self._press_pos = event.position().toPoint()
                self._press_id = item.data(Qt.ItemDataRole.UserRole)
                self._src_row = self.row(item)
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        """Déplacement en cours : met à jour la position visée."""
        if self._press_id is None or not (event.buttons() & Qt.MouseButton.LeftButton):
            super().mouseMoveEvent(event)
            return
        pt = event.position().toPoint()
        if not self._moving:
            if (pt - self._press_pos).manhattanLength() < QApplication.startDragDistance():
                return
            self._moving = True
            self.viewport().setCursor(Qt.CursorShape.ClosedHandCursor)
            self._scroll_timer.start()
        self._target_row = self._row_at(pt)
        self.viewport().update()

    def mouseReleaseEvent(self, event):
        """Relâchement : déplace la page à la position visée."""
        if self._moving and event.button() == Qt.MouseButton.LeftButton:
            entry_id, src = self._press_id, self._src_row
            target = self._row_at(event.position().toPoint())
            callback = self.on_drop
            self._end_move()
            if callback and entry_id is not None and target != -1 and target != src:
                # appel différé : la liste est reconstruite par le callback
                QTimer.singleShot(0, lambda: callback(entry_id, target))
            event.accept()
            return
        self._end_move()
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event):
        """Échap annule un déplacement en cours."""
        if self._moving and event.key() == Qt.Key.Key_Escape:
            self._end_move()   # Échap annule le déplacement en cours
            return
        super().keyPressEvent(event)

    def _auto_scroll(self):
        """Fait défiler la liste quand le curseur approche d'un bord."""
        if not self._moving:
            return
        pt = self.viewport().mapFromGlobal(QCursor.pos())
        zone, step = 28, 18
        vbar, hbar = self.verticalScrollBar(), self.horizontalScrollBar()
        if pt.y() < zone:
            vbar.setValue(vbar.value() - step)
        elif pt.y() > self.viewport().height() - zone:
            vbar.setValue(vbar.value() + step)
        if pt.x() < zone:
            hbar.setValue(hbar.value() - step)
        elif pt.x() > self.viewport().width() - zone:
            hbar.setValue(hbar.value() + step)
        self._target_row = self._row_at(pt)
        self.viewport().update()

    # ---- repère visuel -------------------------------------------------
    def paintEvent(self, event):
        """Dessine le trait qui montre où la page sera déposée."""
        super().paintEvent(event)
        if not (self._moving and 0 <= self._target_row < self.count()):
            return
        painter = QPainter(self.viewport())
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        accent = self.palette().color(QPalette.ColorRole.Highlight)
        rect = self.visualItemRect(self.item(self._target_row))
        horizontal = self.flow() == QListWidget.Flow.LeftToRight and self.viewMode() == QListWidget.ViewMode.IconMode
        after = self._target_row > self._src_row   # la page se place À CETTE position
        pen = QPen(accent)
        pen.setWidth(6)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        if horizontal:
            x = rect.right() if after else rect.left()
            painter.drawLine(x, rect.top() + 4, x, rect.bottom() - 4)
        else:
            y = rect.bottom() if after else rect.top()
            painter.drawLine(rect.left() + 2, y, rect.right() - 2, y)
        # le repère de la page déplacée
        src = self.item(self._src_row) if 0 <= self._src_row < self.count() else None
        if src is not None:
            fill = QColor(accent)
            fill.setAlpha(80)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(fill)
            painter.drawRoundedRect(self.visualItemRect(src).adjusted(2, 2, -2, -2), 6, 6)
        painter.end()
