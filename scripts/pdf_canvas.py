"""Zone d'image de la visionneuse (ImageCanvas) et protection des fenêtres (_BlockInput, _DialogGuard).

Module de l'éditeur de PDF (Boîte à outils Dolphin), extrait de pdf_page_picker.py : le code est identique."""
import sys
import os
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
    from PyQt6.QtWidgets import QApplication, QDialog, QLabel, QWidget, QMessageBox, QFileDialog, QInputDialog, QColorDialog, QLineEdit, QProgressDialog
    from PyQt6.QtCore import Qt, QObject, QEvent, QEventLoop, QTimer, QRect, QSize, QPointF, QRectF
    from PyQt6.QtGui import QPixmap, QPainter, QColor, QPen
    from PyQt6.QtGui import QPainterPath, QCursor
    from PyQt6.QtPrintSupport import QPrintDialog
except ImportError:
    print("ERREUR: python3-pyqt6 n'est pas installé.", file=sys.stderr)
    print(__import__("projet").CONSEIL_PYQT, file=sys.stderr)
    sys.exit(2)




def make_eraser_cursor():
    """Curseur « petite gomme » du rectangle de Gommer : une gomme en haut à droite et, tout en
    bas à gauche, une fine croix qui est le VRAI point de clic (le coin du rectangle tracé)."""
    size, hot = 40, QPointF(9, 31)
    pix = QPixmap(size, size)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    # gomme : un petit bloc penché, bout posé sur la croix
    p.save()
    p.translate(hot)
    p.rotate(-45)
    p.setPen(QPen(QColor(30, 30, 30), 1.4))
    p.setBrush(QColor(240, 120, 140))
    p.drawRoundedRect(QRectF(3, -6, 17, 12), 2, 2)       # corps rose
    p.setBrush(QColor(250, 250, 250))
    p.drawRoundedRect(QRectF(3, -6, 7, 12), 2, 2)        # bout blanc, côté croix
    p.restore()
    # croix fine : noir bordé de blanc, visible sur tout fond
    for color, width in ((QColor(255, 255, 255), 3.0), (QColor(0, 0, 0), 1.0)):
        p.setPen(QPen(color, width))
        p.drawLine(QPointF(hot.x() - 6, hot.y()), QPointF(hot.x() + 6, hot.y()))
        p.drawLine(QPointF(hot.x(), hot.y() - 6), QPointF(hot.x(), hot.y() + 6))
    p.end()
    return QCursor(pix, int(hot.x()), int(hot.y()))


class ImageCanvas(QLabel):
    """Image de la visionneuse : se déplace à la souris quand elle est plus
    grande que la fenêtre ; en mode « sélection », trace un rectangle."""

    def __init__(self, scroll):
        super().__init__()
        self.scroll = scroll
        self.select_mode = False
        self.brush_mode = False       # « Pinceau gomme » actif
        self.eraser_cursor = False    # rectangle de « Gommer » : curseur petite gomme au lieu de la croix
        self._eraser_cursor_obj = None
        self.brush_radius = 24        # rayon affiché, en pixels de l'écran
        self.brush_points = []        # trait en cours (QPointF)
        self.on_brush = None          # callable(points, rayon) appelé au relâchement
        self.on_selection = None
        self.on_point = None          # callable(QPointF) : simple clic (sans tracé) en mode sélection
        self.on_wheel_zoom = None
        self._origin = None
        self._pan_last = None
        self._band = None
        self.annot_mode = False       # onglet « Annoter » actif
        self.on_annot = None          # callable(kind, QPointF, modifiers) -> bool
        self.overlay = None           # callable(QPainter) : annotations
        self.loupe_source = None      # callable() -> QPixmap | None
        self.grid_on = False
        self._annot_active = False
        self._mouse = None
        self.setMouseTracking(True)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)

    def set_select_mode(self, enabled):
        """Mode « tracer un rectangle » (rogner/gommer) ou déplacement de l'image."""
        self.select_mode = enabled
        if enabled and self.eraser_cursor:
            if self._eraser_cursor_obj is None:
                self._eraser_cursor_obj = make_eraser_cursor()
            self.setCursor(self._eraser_cursor_obj)
        else:
            self.setCursor(Qt.CursorShape.CrossCursor if enabled else Qt.CursorShape.OpenHandCursor)

    def set_brush_mode(self, enabled):
        """Mode « pinceau gomme » : on passe sur ce qu'on veut effacer."""
        self.brush_mode = enabled
        self.brush_points = []
        if enabled:
            self.setCursor(Qt.CursorShape.CrossCursor)
        elif not self.select_mode:
            self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.update()

    def _add_brush_point(self, pos):
        """Ajoute un point au trait, en comblant l'écart avec le précédent pour qu'il reste continu."""
        if self.brush_points:
            last = self.brush_points[-1]
            dx, dy = pos.x() - last.x(), pos.y() - last.y()
            dist = math.hypot(dx, dy)
            step = max(1.0, self.brush_radius / 4.0)
            if dist < step:
                return
            n = int(dist // step)
            for i in range(1, n + 1):
                self.brush_points.append(QPointF(last.x() + dx * i / n, last.y() + dy * i / n))
        else:
            self.brush_points.append(QPointF(pos))

    def paintEvent(self, event):
        """Image, puis annotations, grille d'alignement et loupe par-dessus."""
        super().paintEvent(event)
        p = QPainter(self)
        if self.overlay:
            self.overlay(p)
        if self.select_mode and self._band is not None and self._origin is not None:
            r = QRect(self._band).adjusted(0, 0, -1, -1)
            p.fillRect(r, QColor(255, 80, 60, 55))                    # voile teinté : la zone se voit sur tout fond
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(255, 255, 255, 230), 5))             # liseré blanc dessous, trait rouge dessus :
            p.drawRect(r)                                             # lisible sur un fond clair comme sombre
            p.setPen(QPen(QColor(220, 30, 20), 2, Qt.PenStyle.DashLine))
            p.drawRect(r)
        if self.brush_mode:
            r = float(self.brush_radius)
            if self.brush_points:
                trace = QPainterPath()
                trace.setFillRule(Qt.FillRule.WindingFill)     # recouvrements = une seule teinte
                for pt in self.brush_points:
                    trace.addEllipse(pt, r, r)
                p.fillPath(trace, QColor(42, 130, 218, 90))
            if self._mouse is not None:
                p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                # cercle = zone effacée (anneau noir + liseré blanc, visible sur tout fond),
                # et petit point au centre pour viser, même quand le pinceau est minuscule
                p.setPen(QPen(QColor(0, 0, 0, 220), 1.5))
                p.drawEllipse(self._mouse, r + 1, r + 1)
                p.setPen(QPen(QColor(255, 255, 255, 230), 1))
                p.drawEllipse(self._mouse, r + 2.2, r + 2.2)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(255, 255, 255, 240))
                p.drawEllipse(self._mouse, 2.6, 2.6)
                p.setBrush(QColor(0, 0, 0, 240))
                p.drawEllipse(self._mouse, 1.5, 1.5)
        if self.grid_on and self.width() > 0:
            p.setPen(QPen(QColor(42, 130, 218, 110), 1))
            step = max(20, self.width() / 20.0)
            x = step
            while x < self.width():
                p.drawLine(int(x), 0, int(x), self.height())
                x += step
            y = step
            while y < self.height():
                p.drawLine(0, int(y), self.width(), int(y))
                y += step
        if self.loupe_source and self._mouse is not None:
            src = self.loupe_source()
            if src is not None and not src.isNull() and self.width() > 0:
                radius, zoom = 90.0, 2.5
                k = src.width() / float(self.width())
                size = (2 * radius / zoom) * k
                cx, cy = self._mouse.x() * k, self._mouse.y() * k
                ox = self._mouse.x() + radius + 24
                if ox + radius > self.width():
                    ox = self._mouse.x() - radius - 24
                oy = max(radius, self._mouse.y() - radius - 24)
                target = QRectF(ox - radius, oy - radius, 2 * radius, 2 * radius)
                path = QPainterPath()
                path.addEllipse(target)
                p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                p.save()
                p.setClipPath(path)
                p.fillRect(target, QColor("white"))
                p.drawPixmap(target, src, QRectF(cx - size / 2, cy - size / 2, size, size))
                p.restore()
                p.setPen(QPen(QColor("#2a82da"), 3))
                p.drawEllipse(target)
        p.end()

    def leaveEvent(self, event):
        """La souris quitte l'image : la loupe disparaît."""
        self._mouse = None
        if self.loupe_source or self.brush_mode:
            self.update()
        super().leaveEvent(event)

    def mouseDoubleClickEvent(self, event):
        """Double-clic transmis à l'outil d'annotation (modifier un texte)."""
        if self.annot_mode and self.on_annot and event.button() == Qt.MouseButton.LeftButton:
            self.on_annot("double", event.position(), event.modifiers())
            return
        super().mouseDoubleClickEvent(event)

    def mousePressEvent(self, event):
        """Clic : outil d'annotation, rectangle de sélection, ou début de déplacement de l'image."""
        if event.button() != Qt.MouseButton.LeftButton:
            return super().mousePressEvent(event)
        if self.annot_mode and self.on_annot and self.on_annot("press", event.position(), event.modifiers()):
            self._annot_active = True
            return
        if self.brush_mode:
            self.brush_points = []
            self._add_brush_point(event.position())
            self.update()
            return
        if self.select_mode:
            self._origin = event.pos()
            self._band = QRect(self._origin, QSize())      # cadre dessiné par paintEvent (le QRubberBand du thème est presque invisible)
            self.update()
        else:
            self._pan_last = event.globalPosition().toPoint()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def mouseMoveEvent(self, event):
        """Souris qui bouge : annotation en cours, rectangle, ou déplacement de l'image."""
        self._mouse = event.position()
        if self.loupe_source or self.brush_mode:
            self.update()
        if self._annot_active:
            self.on_annot("move", event.position(), event.modifiers())
            return
        if self.brush_mode:
            if event.buttons() & Qt.MouseButton.LeftButton and self.brush_points:
                self._add_brush_point(event.position())
            return
        if self.select_mode and self._origin is not None and self._band is not None:
            self._band = QRect(self._origin, event.pos()).normalized()
            self.update()
        elif self._pan_last is not None:
            now = event.globalPosition().toPoint()
            delta = now - self._pan_last
            self._pan_last = now
            hbar, vbar = self.scroll.horizontalScrollBar(), self.scroll.verticalScrollBar()
            hbar.setValue(hbar.value() - delta.x())
            vbar.setValue(vbar.value() - delta.y())
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        """Relâchement : termine l'annotation, le rectangle ou le déplacement."""
        if self._annot_active:
            self._annot_active = False
            self.on_annot("release", event.position(), event.modifiers())
            return
        if self.brush_mode:
            points, self.brush_points = self.brush_points, []
            self.update()
            if points and self.on_brush:
                self.on_brush(points, self.brush_radius)
            return
        if self.select_mode and self._origin is not None and self._band is not None:
            rect = QRect(self._origin, event.pos()).normalized()
            self._band = None
            self._origin = None
            self.update()
            self.repaint()                      # le rectangle disparaît tout de suite, avant le calcul de la zone
            if self.on_selection and rect.width() > 5 and rect.height() > 5:
                self.on_selection(rect)
            elif self.on_point and rect.width() <= 5 and rect.height() <= 5:
                self.on_point(event.position())
        elif self._pan_last is not None:
            self._pan_last = None
            self.setCursor(Qt.CursorShape.OpenHandCursor)
        else:
            super().mouseReleaseEvent(event)

    def wheelEvent(self, event):
        # Ctrl + molette = zoom ; molette seule = défilement normal
        """Ctrl + molette = zoom ; la molette seule fait défiler."""
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier and self.on_wheel_zoom:
            self.on_wheel_zoom(1 if event.angleDelta().y() > 0 else -1)
            event.accept()
        else:
            event.ignore()


class _BlockInput(QObject):
    """Ignore souris, molette, clavier et glisser-déposer sur la fenêtre principale
    pendant que la visionneuse est ouverte (les autres fenêtres ne sont pas touchées)."""
    BLOCKED = (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonRelease,
               QEvent.Type.MouseButtonDblClick, QEvent.Type.Wheel, QEvent.Type.KeyPress,
               QEvent.Type.KeyRelease, QEvent.Type.ContextMenu, QEvent.Type.DragEnter,
               QEvent.Type.DragMove, QEvent.Type.Drop, QEvent.Type.ShortcutOverride)

    def __init__(self, main):
        """main = fenêtre principale à protéger."""
        super().__init__(main)
        self.main = main

    def eventFilter(self, obj, event):
        """Bloque les événements de souris/clavier destinés à la fenêtre principale."""
        if event.type() in self.BLOCKED and isinstance(obj, QWidget) and obj.window() is self.main:
            return True
        return False


class _DialogGuard(QObject):
    """Rend TOUTES les fenêtres secondaires (Sécurité, messages, progression, saisies…) non modales
    pour Qt, tout en gardant le comportement « modal » pour l'utilisateur : la fenêtre principale
    et les fenêtres en dessous ignorent souris et clavier, seule la dernière ouverte répond.
    Pourquoi : une vraie fenêtre modale fait ignorer en silence toute demande de fermeture de la
    fenêtre qu'elle bloque, donc « Fermer » dans la barre des tâches ne faisait rien."""
    INPUT = _BlockInput.BLOCKED

    def __init__(self, main):
        """main = fenêtre principale."""
        super().__init__(main)
        self.main = main
        self.stack = []

    def visible(self):
        """Fenêtres secondaires actuellement affichées, la plus récente en dernier."""
        # Les sélecteurs de fichiers du système (KDE) sont affichés par une autre fenêtre ; la
        # fenêtre Qt « fantôme » qui les représente (WA_DontShowOnScreen) ne doit jamais passer
        # pour la fenêtre du dessus, sinon la vraie fenêtre serait bloquée.
        # Une fenêtre détruite côté Qt (supprimée après fermeture) reste dans la liste côté Python :
        # l'interroger relève RuntimeError, ce qui rendait Annuler, la croix et la barre des tâches
        # inopérants pour toute la session. On l'oublie simplement.
        vivantes = []
        for w in self.stack:
            try:
                if w.isVisible() and not w.testAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen):
                    vivantes.append(w)
            except RuntimeError:
                continue
        self.stack = vivantes
        return self.stack

    def eventFilter(self, obj, event):
        """Note les fenêtres qui s'ouvrent ; bloque la saisie sur celles qui ne sont pas au premier plan."""
        t = event.type()
        if t == QEvent.Type.Show and isinstance(obj, QDialog) and obj is not self.main and obj.isWindow():
            if obj not in self.stack:
                self.stack.append(obj)
            return False
        if t not in self.INPUT or not isinstance(obj, QWidget):
            return False
        stack = self.visible()
        if not stack:
            return False
        win = obj.window()
        top = stack[-1]
        if win is top or not (win is self.main or win in stack):
            return False
        if t == QEvent.Type.MouseButtonPress:
            QTimer.singleShot(0, lambda: (top.raise_(), top.activateWindow()))
        return True


try:
    from i18n import tr as _tr
except ImportError:
    def _tr(x):
        return x


def install_dialog_guard(main):
    """Installe la garde (voir _DialogGuard) : exec() des fenêtres et boîtes de dialogue
    « statiques » (messages, saisie de texte, couleur) passent par une boucle non modale.
    Les sélecteurs de fichiers du système ne sont pas concernés."""
    guard = _DialogGuard(main)
    QApplication.instance().installEventFilter(guard)
    main._guard = guard

    def make_exec():
        def exec_(self):
            if self is main:
                return _ORIG_EXEC(self)
            self.setWindowModality(Qt.WindowModality.NonModal)
            # Une fenêtre d'attente modale (import en cours…) bloquerait celle-ci : la question du mot de passe s'affichait, mais on
            # ne pouvait rien y écrire. Elle se cache le temps de la réponse.
            attentes = []
            while isinstance(QApplication.activeModalWidget(), QProgressDialog):
                attentes.append(QApplication.activeModalWidget())
                attentes[-1].hide()
            loop = QEventLoop()
            self.finished.connect(loop.quit)
            self.show()
            self.raise_()
            self.activateWindow()
            loop.exec()
            try:
                self.finished.disconnect(loop.quit)
            except (TypeError, RuntimeError):
                pass
            for attente in attentes:
                attente.show()
            return QDialog.result(self)          # pas self.result : certaines fenêtres ont un attribut « result »
        return exec_

    global _ORIG_EXEC
    if _ORIG_EXEC is None:
        _ORIG_EXEC = QDialog.exec
        QDialog.exec = make_exec()
        QMessageBox.exec = QDialog.exec

        def box_static(icon, default_buttons):
            def f(parent, title, text, buttons=default_buttons,
                  defaultButton=QMessageBox.StandardButton.NoButton):
                box = QMessageBox(icon, _tr(title), _tr(text), buttons, parent)
                if defaultButton != QMessageBox.StandardButton.NoButton:
                    box.setDefaultButton(defaultButton)
                return QMessageBox.StandardButton(box.exec())
            return staticmethod(f)
        ok_ = QMessageBox.StandardButton.Ok
        QMessageBox.information = box_static(QMessageBox.Icon.Information, ok_)
        QMessageBox.warning = box_static(QMessageBox.Icon.Warning, ok_)
        QMessageBox.critical = box_static(QMessageBox.Icon.Critical, ok_)
        QMessageBox.question = box_static(
            QMessageBox.Icon.Question, QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)

        def get_text(parent, title, label, echo=QLineEdit.EchoMode.Normal, text="", *_a, **_k):
            d = QInputDialog(parent)
            d.setInputMode(QInputDialog.InputMode.TextInput)
            d.setWindowTitle(title)
            d.setLabelText(label)
            d.setTextEchoMode(echo)
            d.setTextValue(text)
            ok = d.exec() == QDialog.DialogCode.Accepted
            return d.textValue(), ok

        def get_item(parent, title, label, items, current=0, editable=True, *_a, **_k):
            d = QInputDialog(parent)
            d.setInputMode(QInputDialog.InputMode.TextInput)
            d.setWindowTitle(title)
            d.setLabelText(label)
            d.setComboBoxItems(list(items))
            d.setComboBoxEditable(editable)
            if 0 <= current < len(items):
                d.setTextValue(items[current])
            ok = d.exec() == QDialog.DialogCode.Accepted
            return d.textValue(), ok

        def get_color(initial=None, parent=None, title="", *_a, **_k):
            d = QColorDialog(QColor(initial) if initial is not None else QColor("white"), parent)
            if title:
                d.setWindowTitle(title)
            return d.selectedColor() if d.exec() == QDialog.DialogCode.Accepted else QColor()

        def file_static(mode, accept, multiple):
            def f(parent=None, caption="", directory="", filter="", initialFilter="", options=None):
                d = QFileDialog(parent, caption, directory, filter)
                d.setFileMode(mode)
                d.setAcceptMode(accept)
                if initialFilter:
                    d.selectNameFilter(initialFilter)
                if options is not None:
                    d.setOptions(options)
                if d.exec() != QDialog.DialogCode.Accepted:
                    return ([], "") if multiple else ("", "")
                files = d.selectedFiles()
                return (files, d.selectedNameFilter()) if multiple else (files[0] if files else "", d.selectedNameFilter())
            return staticmethod(f)
        QFileDialog.getOpenFileName = file_static(
            QFileDialog.FileMode.ExistingFile, QFileDialog.AcceptMode.AcceptOpen, False)
        QFileDialog.getOpenFileNames = file_static(
            QFileDialog.FileMode.ExistingFiles, QFileDialog.AcceptMode.AcceptOpen, True)
        QFileDialog.getSaveFileName = file_static(
            QFileDialog.FileMode.AnyFile, QFileDialog.AcceptMode.AcceptSave, False)
        try:
            QPrintDialog.exec = QDialog.exec
        except NameError:
            pass

        QInputDialog.getText = staticmethod(get_text)
        QInputDialog.getItem = staticmethod(get_item)
        QColorDialog.getColor = staticmethod(get_color)


_ORIG_EXEC = None
