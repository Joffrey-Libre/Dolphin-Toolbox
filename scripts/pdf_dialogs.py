"""Fenêtres : aperçu de rognage, signatures, masquage automatique, nettoyer et rogner, redresser, export image, raccourcis, finitions, sécurité.

Module de l'éditeur de PDF (Boîte à outils Dolphin), extrait de pdf_page_picker.py : le code est identique."""
import sys
import os
import subprocess
import tempfile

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
    from PyQt6.QtWidgets import (
        QApplication, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QWidget, QGridLayout,
        QCheckBox, QListWidget, QListWidgetItem, QFrame, QMessageBox, QFileDialog, QRadioButton, QComboBox,
        QToolButton, QSlider, QColorDialog, QLineEdit, QGroupBox, QSpinBox, QDoubleSpinBox, QTextBrowser
    )
    from PyQt6.QtCore import Qt, QTimer, QPointF, QRect, QRectF, QBuffer, QIODevice, pyqtSignal
    from PyQt6.QtGui import QPixmap, QTransform, QPainter, QColor, QImage, QPen, QRegion
    from PyQt6.QtGui import QFont, QFontDatabase, QPageSize, QTextDocument
    from PyQt6.QtPrintSupport import QPrinter, QPrintDialog
except ImportError:
    print("ERREUR: python3-pyqt6 n'est pas installé.", file=sys.stderr)
    print(__import__("projet").CONSEIL_PYQT, file=sys.stderr)
    sys.exit(2)
import projet                # Boîte à outils ou éditeur seul (AppImage) : textes propres à chacun


from pdf_ui import (
    APP_VERSION, ask_text, bg_call, set_tooltip,
)
from pdf_fixtext import (
    human_size,
)
from pdf_photo import est_photo
from pdf_scanclean import (
    clean_image, detect_skew, scan_edge_rect,
)
from pdf_annot import (
    DEFAULT_PARAMS, render_pipeline, params_are_default, paper_color,
    SIG_THICK_MAX, SIG_THICK_MIN, SignatureDrawCanvas, _clean_sig_name, _save_signature_from_file, _sig_path,
    delete_signature, list_signatures, load_signature, rename_signature, set_signature_thickness,
    signature_thickness,
)


try:
    from i18n import tr
except ImportError:
    def tr(x):
        return x

class CropPreview(QLabel):
    """Aperçu de la page avec un cadre de rognage que l'on règle à la souris : glisser un bord ou un coin pour le
    déplacer, glisser l'intérieur pour déplacer tout le cadre. Le cadre est exprimé en pixels de la page entière."""
    changed = pyqtSignal()
    GRAB = 9                                   # tolérance de saisie, en pixels d'écran

    def __init__(self, base, frame, parent=None):
        super().__init__(parent)
        self.base = base                       # QPixmap réduit de la page
        self.k = 1.0                           # pixels de l'aperçu par pixel de la page entière
        self.frame = QRectF(frame)             # (x, y, largeur, hauteur) en pixels de la page entière
        self.full = (1, 1)
        self.drag = None
        self.setMouseTracking(True)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)

    def set_geometry(self, k, full):
        self.k, self.full = k, full

    def _origin(self):
        """Coin haut-gauche de l'image dans le widget (elle est centrée)."""
        return (self.width() - self.base.width()) / 2.0, (self.height() - self.base.height()) / 2.0

    def _screen_frame(self):
        ox, oy = self._origin()
        f = self.frame
        return QRectF(ox + f.x() * self.k, oy + f.y() * self.k, f.width() * self.k, f.height() * self.k)

    def _hit(self, pos):
        r = self._screen_frame()
        g = self.GRAB
        near = lambda v, edge: abs(v - edge) <= g                       # noqa: E731
        inside_x = r.left() - g <= pos.x() <= r.right() + g
        inside_y = r.top() - g <= pos.y() <= r.bottom() + g
        left = near(pos.x(), r.left()) and inside_y
        right = near(pos.x(), r.right()) and inside_y
        top = near(pos.y(), r.top()) and inside_x
        bottom = near(pos.y(), r.bottom()) and inside_x
        if left or right or top or bottom:
            return (left, right, top, bottom)
        if r.contains(QPointF(pos)):
            return "move"
        return None

    def mouseMoveEvent(self, event):
        pos = event.position()
        if self.drag is None:
            hit = self._hit(pos)
            cursor = Qt.CursorShape.ArrowCursor
            if hit == "move":
                cursor = Qt.CursorShape.SizeAllCursor
            elif hit:
                l_, r_, t_, b_ = hit
                if (l_ or r_) and (t_ or b_):
                    cursor = Qt.CursorShape.SizeFDiagCursor if (l_ and t_) or (r_ and b_) else Qt.CursorShape.SizeBDiagCursor
                elif l_ or r_:
                    cursor = Qt.CursorShape.SizeHorCursor
                else:
                    cursor = Qt.CursorShape.SizeVerCursor
            self.setCursor(cursor)
            return
        hit, start, orig = self.drag
        dx, dy = (pos.x() - start.x()) / self.k, (pos.y() - start.y()) / self.k
        W, H = self.full
        x0, y0, x1, y1 = orig.left(), orig.top(), orig.right(), orig.bottom()
        minimum = 10.0
        if hit == "move":
            w_, h_ = orig.width(), orig.height()
            x0 = min(max(0.0, orig.left() + dx), W - w_)
            y0 = min(max(0.0, orig.top() + dy), H - h_)
            x1, y1 = x0 + w_, y0 + h_
        else:
            l_, r_, t_, b_ = hit
            if l_:
                x0 = min(max(0.0, orig.left() + dx), x1 - minimum)
            if r_:
                x1 = max(min(float(W), orig.right() + dx), x0 + minimum)
            if t_:
                y0 = min(max(0.0, orig.top() + dy), y1 - minimum)
            if b_:
                y1 = max(min(float(H), orig.bottom() + dy), y0 + minimum)
        self.frame = QRectF(x0, y0, x1 - x0, y1 - y0)
        self.changed.emit()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            hit = self._hit(event.position())
            if hit:
                self.drag = (hit, event.position(), QRectF(self.frame))

    def mouseReleaseEvent(self, event):
        self.drag = None


class SignatureDialog(QDialog):
    """Gestion des signatures : en enregistrer plusieurs (dessinées ou importées),
    les renommer, les supprimer, et choisir celle à utiliser."""

    def __init__(self, parent, current=None):
        super().__init__(parent)
        self.setWindowTitle("Mes signatures")
        self.setMinimumWidth(560)
        self.selected = current
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Vos signatures sont enregistrées sur cet ordinateur et réutilisables dans tous les documents."))
        body = QHBoxLayout()
        self.list = QListWidget()
        self.list.setMinimumWidth(190)
        self.list.currentTextChanged.connect(self._show)
        body.addWidget(self.list)
        self.preview = QLabel()
        self.preview.setMinimumSize(340, 150)
        self.preview.setWordWrap(True)
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setFrameShape(QFrame.Shape.StyledPanel)
        body.addWidget(self.preview, 1)
        lay.addLayout(body)
        thick = QHBoxLayout()
        thick.addWidget(QLabel("Épaisseur du trait :"))
        self.thick_label_min = QLabel("fin")
        thick.addWidget(self.thick_label_min)
        self.thick = QSlider(Qt.Orientation.Horizontal)
        self.thick.setRange(SIG_THICK_MIN, SIG_THICK_MAX)
        self.thick.setPageStep(1)
        set_tooltip(self.thick, "Vers la gauche : affine le trait. Vers la droite : épaissit et fonce un trait trop léger "
                                "(fond transparent conservé). Le réglage est gardé avec la signature. Au-delà d'un certain "
                                "niveau, les boucles se remplissent.")
        thick.addWidget(self.thick, 1)
        thick.addWidget(QLabel("épais"))
        self.thick_value = QLabel()
        self.thick_value.setMinimumWidth(self.thick_value.fontMetrics().horizontalAdvance("trait d'origine") + 8)
        self.thick.valueChanged.connect(self._montrer_niveau)
        thick.addWidget(self.thick_value)
        self.thick_timer = QTimer(self)
        self.thick_timer.setSingleShot(True)
        self.thick_timer.setInterval(250)
        self.thick_timer.timeout.connect(self._apply_thickness)
        self.thick.valueChanged.connect(lambda _v: self.thick_timer.start())
        lay.addLayout(thick)
        row = QHBoxLayout()
        self.btn_draw = QPushButton("Dessiner...")
        self.btn_draw.clicked.connect(self.draw)
        self.btn_import = QPushButton("Importer une image...")
        self.btn_import.clicked.connect(self.import_image)
        self.btn_rename = QPushButton("Renommer...")
        self.btn_rename.clicked.connect(self.rename)
        self.btn_delete = QPushButton("Supprimer")
        self.btn_delete.clicked.connect(self.delete)
        for b in (self.btn_draw, self.btn_import, self.btn_rename, self.btn_delete):
            row.addWidget(b)
        lay.addLayout(row)
        close = QPushButton("Utiliser cette signature")
        close.setObjectName("primary")
        close.clicked.connect(self._use)
        lay.addWidget(close)
        self.btn_use = close
        self.refresh(current)

    def _use(self):
        """Bouton « Utiliser cette signature »."""
        item = self.list.currentItem()
        self.selected = item.text() if item else None
        self.accept()

    def refresh(self, select=None):
        """Recharge la liste des signatures et sélectionne `select` si possible."""
        names = list_signatures()
        self.list.blockSignals(True)
        self.list.clear()
        for n in names:
            self.list.addItem(n)
        self.list.blockSignals(False)
        if names:
            want = select if select in names else names[0]
            self.list.setCurrentRow(names.index(want))
        self._show(self.list.currentItem().text() if self.list.currentItem() else "")

    def _montrer_niveau(self, niveau):
        """Niveau du curseur, écrit à côté : « trait d'origine » au milieu, sinon -5 à +10."""
        self.thick_value.setText("trait d'origine" if niveau == 0 else f"{niveau:+d}")

    def _apply_thickness(self):
        """Applique le niveau du curseur à la signature choisie, puis rafraîchit l'aperçu."""
        item = self.list.currentItem()
        if item is None:
            return
        set_signature_thickness(item.text(), self.thick.value())
        self._show(item.text(), keep_slider=True)

    def _show(self, name, keep_slider=False):
        """Aperçu de la signature choisie (ou message s'il n'y en a aucune)."""
        if not keep_slider:
            self.thick.blockSignals(True)
            self.thick.setValue(signature_thickness(name) if name else 0)
            self.thick.blockSignals(False)
            self._montrer_niveau(self.thick.value())
        img = load_signature(name) if name else None
        if img is None:
            self.preview.setPixmap(QPixmap())
            self.preview.setText("Aucune signature enregistrée.\nDessinez-la ou importez une photo / un scan de votre signature.")
        else:
            bg = QImage(img.size(), QImage.Format.Format_ARGB32)
            bg.fill(QColor("white"))
            pt = QPainter(bg)
            pt.drawImage(0, 0, img)
            pt.end()
            self.preview.setPixmap(QPixmap.fromImage(bg).scaled(
                330, 140, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        has = img is not None
        for b in (self.btn_delete, self.btn_rename, self.btn_use, self.thick):
            b.setEnabled(has)

    def _ask_name(self, default):
        """Demande un nom de signature ; propose de remplacer s'il existe déjà. None si annulé."""
        while True:
            name, ok = ask_text(self, "Nom de la signature", "Nom (ex. : Marie, Paul...) :", text=default, width=380)
            if not ok:
                return None
            name = _clean_sig_name(name)
            if not name:
                continue
            if os.path.exists(_sig_path(name)):
                r = QMessageBox.question(self, "Signature", f"« {name} » existe déjà. La remplacer ?",
                                         QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                         QMessageBox.StandardButton.No)
                if r != QMessageBox.StandardButton.Yes:
                    continue
            return name

    def draw(self):
        """Dessiner une nouvelle signature à la souris, puis l'enregistrer sous un nom."""
        dlg = QDialog(self)
        dlg.setWindowTitle("Dessiner ma signature")
        lay = QVBoxLayout(dlg)
        lay.addWidget(QLabel("Signez dans le cadre avec la souris (ou un stylet) :"))
        canvas = SignatureDrawCanvas()
        lay.addWidget(canvas)
        row = QHBoxLayout()
        clear = QPushButton("Effacer")
        clear.clicked.connect(canvas.clear)
        cancel = QPushButton("Annuler")
        cancel.clicked.connect(dlg.reject)
        ok = QPushButton("Enregistrer")
        ok.setObjectName("primary")
        ok.clicked.connect(dlg.accept)
        row.addWidget(clear)
        row.addStretch()
        row.addWidget(cancel)
        row.addWidget(ok)
        lay.addLayout(row)
        if dlg.exec() != QDialog.DialogCode.Accepted or not canvas.has_ink:
            return
        name = self._ask_name("Ma signature" if not list_signatures() else "")
        if name is None:
            return
        tmp = os.path.join(tempfile.gettempdir(), f"signature-draw-{os.getpid()}.png")
        canvas.image.save(tmp, "PNG")
        ok_save = _save_signature_from_file(tmp, True, name)
        try:
            os.remove(tmp)
        except OSError:
            pass
        if not ok_save:
            QMessageBox.warning(self, "Signature", "Impossible d'enregistrer la signature.")
        self.refresh(name)

    def import_image(self):
        """Importer une signature depuis une photo ou un scan (fond blanc rendu transparent)."""
        path, _ = QFileDialog.getOpenFileName(
            self, "Choisir l'image de votre signature", os.path.expanduser("~"),
            "Images (*.png *.jpg *.jpeg *.bmp *.webp *.gif *.tif *.tiff)")
        if not path:
            return
        img = QImage(path)
        if img.isNull():
            QMessageBox.warning(self, "Signature", "Ce fichier n'est pas une image lisible.")
            return
        name = self._ask_name(os.path.splitext(os.path.basename(path))[0])
        if name is None:
            return
        already_transparent = img.hasAlphaChannel() and img.pixelColor(0, 0).alpha() < 10
        if not _save_signature_from_file(path, not already_transparent, name):
            QMessageBox.warning(self, "Signature", "Impossible de traiter cette image.")
        self.refresh(name)

    def rename(self):
        """Renommer la signature sélectionnée."""
        item = self.list.currentItem()
        if item is None:
            return
        old = item.text()
        new, ok = ask_text(self, "Renommer", "Nouveau nom :", text=old, width=380)
        if not ok:
            return
        if not rename_signature(old, new):
            QMessageBox.warning(self, "Signature", "Nom vide ou déjà utilisé.")
            return
        self.refresh(_clean_sig_name(new))

    def delete(self):
        """Supprimer la signature sélectionnée (après confirmation)."""
        item = self.list.currentItem()
        if item is None:
            return
        r = QMessageBox.question(self, "Signature", f"Supprimer la signature « {item.text()} » ?",
                                 QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                 QMessageBox.StandardButton.No)
        if r != QMessageBox.StandardButton.Yes:
            return
        delete_signature(item.text())
        self.refresh()


class AutoMaskDialog(QDialog):
    """Validation du masquage automatique : la liste de ce qui a été trouvé (IBAN, téléphone, noms...),
    une case par élément ; en cliquant une ligne, la zone s'affiche en rouge sur la page. Rien n'est
    masqué avant « Masquer »."""

    def __init__(self, parent, items, note, on_select):
        super().__init__(parent)
        self.setWindowTitle("Masquage automatique")
        self.setMinimumSize(560, 460)
        self.items = items
        self._on_select = on_select
        lay = QVBoxLayout(self)
        lay.setSpacing(8)
        lay.addWidget(QLabel(f"<b>{len(items)} élément(s) trouvé(s).</b> Décochez ce que vous voulez garder visible, "
                             "puis « Masquer » : chaque zone cochée est recouverte d'un rectangle noir "
                             "(le texte dessous disparaît vraiment du PDF)."))
        if note:
            n = QLabel(note)
            n.setWordWrap(True)
            n.setObjectName("subheader")
            lay.addWidget(n)
        self.listw = QListWidget()
        for it in items:
            label = f"Page {it['page']}  ·  {tr(pdf_ai.KIND_LABELS.get(it['kind'], it['kind']))}  ·  {it['text']}"
            li = QListWidgetItem(label)
            li.setFlags(li.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            li.setCheckState(Qt.CheckState.Checked if it.get("on", True) else Qt.CheckState.Unchecked)
            self.listw.addItem(li)
        self.listw.currentRowChanged.connect(self._row)
        lay.addWidget(self.listw, 1)
        row = QHBoxLayout()
        b_all = QPushButton("Tout cocher")
        b_none = QPushButton("Tout décocher")
        b_all.clicked.connect(lambda: self._set_all(True))
        b_none.clicked.connect(lambda: self._set_all(False))
        row.addWidget(b_all)
        row.addWidget(b_none)
        row.addStretch()
        cancel = QPushButton("Annuler")
        cancel.clicked.connect(self.reject)
        ok = QPushButton("Masquer")
        ok.setObjectName("primary")
        ok.setDefault(True)
        ok.clicked.connect(self.accept)
        row.addWidget(cancel)
        row.addWidget(ok)
        lay.addLayout(row)
        if items:
            self.listw.setCurrentRow(0)

    def _set_all(self, on):
        for i in range(self.listw.count()):
            self.listw.item(i).setCheckState(Qt.CheckState.Checked if on else Qt.CheckState.Unchecked)

    def _row(self, r):
        if 0 <= r < len(self.items):
            self._on_select(self.items[r])

    def checked(self):
        return [it for i, it in enumerate(self.items)
                if self.listw.item(i).checkState() == Qt.CheckState.Checked]


class CleanTrimDialog(QDialog):
    """Fenêtre unique « Nettoyer et rogner » (barre d'outils : scans cochés ; visionneuse : page affichée).
    Cinq cases combinables : netteté, effacement des bandes du scan, rognage des bords, blanc autour du contenu, marge fixe. Un aperçu
    avant / après de la première page montre l'effet des cases cochées."""

    def __init__(self, parent, preview_image, dpi, count, work_dir, skipped=0, single=False):
        super().__init__(parent)
        self.setWindowTitle("Nettoyer et rogner")
        self.setMinimumSize(900, 640)          # les textes à retour à la ligne ont besoin de cette hauteur
        self.work_dir = work_dir
        k = min(1.0, 700.0 / max(preview_image.width(), preview_image.height()))
        self.k = k
        self.small = preview_image.scaled(max(1, round(preview_image.width() * k)), max(1, round(preview_image.height() * k)),
                                          Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self.dpi_small = (dpi or 200) * k
        self.full_pix = QPixmap.fromImage(preview_image)     # référence pour que l'aperçu réduit soit fidèle
        self._after_cache = {}
        root = QHBoxLayout(self)
        root.setSpacing(16)
        left = QVBoxLayout()
        left.setSpacing(6)
        if single:
            txt = "<b>Page affichée</b>"
        else:
            txt = f"<b>{count} page(s) scannée(s) à nettoyer.</b>"
            if skipped:
                txt += f"<br>{skipped} page(s) numérique(s) (vrai texte) seront laissées intactes."
        lab = QLabel(txt)
        lab.setWordWrap(True)
        left.addWidget(lab)
        self.cb_sharp = QCheckBox("Netteté : papier blanc, texte net")
        photo = est_photo(preview_image)
        self.cb_sharp.setChecked(not photo)
        self.cmb_color = QCheckBox("Couleurs : choix automatique")
        self.cmb_color.setChecked(True)
        set_tooltip(self.cmb_color,
            "Cochée : le logiciel choisit tout seul. Une page qui contient un logo, un tampon ou un texte en couleur reste en couleur "
            "(papier blanc, fonds colorés gardés mais propres, texte net) ; une lettre en noir et blanc passe en niveaux de gris "
            "(fichier plus léger). Décochée : toutes les pages passent en niveaux de gris.")
        self.cmb_color.toggled.connect(self.refresh)
        self.cb_keep = QCheckBox("Garder la couleur du papier")
        set_tooltip(self.cb_keep,
            "Cochée : la netteté rend le texte net, puis le papier retrouve sa teinte d'origine (feuille verte, jaune…) au lieu de "
            "devenir blanc. Sans effet sur un papier blanc. Décochée : le papier devient blanc.")
        self.cb_keep.toggled.connect(self.refresh)
        color_box = QWidget()
        cl = QVBoxLayout(color_box)
        cl.setContentsMargins(24, 0, 0, 0)
        cl.setSpacing(2)
        cl.addWidget(self.cmb_color)
        cl.addWidget(self.cb_keep)
        self.cb_erase = QCheckBox("Effacer les bandes du scan")
        self.cb_erase.setChecked(True)
        self.cb_edges = QCheckBox("Rogner les bords du scan")
        self.cb_blank = QCheckBox("Rogner le blanc autour du contenu")
        self.cb_fixed = QCheckBox("Couper une marge fixe")

        self.bite = QSlider(Qt.Orientation.Horizontal)
        self.bite.setRange(0, 10)                  # en demi-millimètres : 0 à 5 mm
        self.bite.setValue(4)                      # 2 mm
        self.bite_lab = QLabel("2,0 mm")
        self.bite.valueChanged.connect(lambda v: (self.bite_lab.setText(f"{v / 2:.1f} mm".replace(".", ",")), self.refresh()))
        edges_box = QWidget()
        eb = QVBoxLayout(edges_box)
        eb.setContentsMargins(24, 0, 0, 0)
        eb.setSpacing(2)
        el = QHBoxLayout()
        el.addWidget(QLabel("Rogner en plus :"))
        el.addWidget(self.bite, 1)
        el.addWidget(self.bite_lab)
        eb.addLayout(el)
        # Une seule page et pas de bande : le curseur est grisé, et la raison est écrite dessous. Avec plusieurs pages, il
        # reste actif : les autres pages peuvent avoir une bande.
        self.has_band = not single or scan_edge_rect(preview_image, dpi or 200, 0.0) is not None
        if not self.has_band:
            why = QLabel("Curseur grisé : cette page n'a pas de bande de scanner à rogner. Pour couper quand même les bords, "
                         "cochez « Couper une marge fixe ».")
            why.setWordWrap(True)
            eb.addWidget(why)

        self.spins = {}
        fixed_box = QWidget()
        fl = QHBoxLayout(fixed_box)
        fl.setContentsMargins(24, 0, 0, 0)
        for key, label in (("top", "Haut"), ("bottom", "Bas"), ("left", "Gauche"), ("right", "Droite")):
            fl.addWidget(QLabel(label))
            sp = QSpinBox()
            sp.setRange(0, 80)
            sp.setValue(3)
            sp.setSuffix(" mm")
            sp.valueChanged.connect(self.refresh)
            self.spins[key] = sp
            fl.addWidget(sp)
        fl.addStretch()

        for cb, desc, extra in (
                (self.cb_sharp, "Décochée d'office : la page de l'aperçu ressemble à une photo, et la netteté est faite pour les documents (papier blanchi, texte net)."
                                if photo else
                                "Blanchit le papier (les cases à fond coloré gardent leur teinte en mode couleur) et rend le texte net. La case « Couleurs : choix automatique » "
                                "décide seule : une page à logo ou tampon en couleur garde ses couleurs, "
                                "une lettre en noir et blanc passe en gris. Décochez-la pour tout passer en gris.", color_box),
                (self.cb_erase, "Repeint en couleur du papier les bandes noires ou grises laissées par le scanner sur les bords. "
                                "La page garde exactement la même taille. En principe, le texte n'est pas touché : vérifiez "
                                "l'aperçu. Page de travers : redressez-la d'abord.", None),
                (self.cb_edges, "Enlève les bandes noires ou grises laissées par le scanner sur les bords, puis "
                                "rogne un peu plus à l'intérieur : la page devient plus petite. En principe, le texte n'est pas "
                                "coupé : vérifiez l'aperçu. Page de travers : redressez-la d'abord.", edges_box),
                (self.cb_blank, "Supprime le blanc autour du contenu (marge de 6 mm gardée).", None),
                (self.cb_fixed, "Retire le nombre de millimètres choisi sur chaque bord, quel que soit le contenu.",
                 fixed_box)):
            f = cb.font()
            f.setBold(True)
            cb.setFont(f)
            left.addWidget(cb)
            d = QLabel(desc)
            d.setWordWrap(True)
            d.setObjectName("subheader")
            d.setContentsMargins(24, 0, 0, 0)
            left.addWidget(d)
            if extra is not None:
                left.addWidget(extra)
            cb.toggled.connect(self.refresh)
        left.addWidget(QLabel("« Restaurer » (barre d'outils) ou « Annuler » (visionneuse) revient en arrière."
                              if not single else "« Annuler » de la visionneuse revient en arrière."))
        left.addStretch()
        self.info = QLabel("")
        self.info.setWordWrap(True)
        left.addWidget(self.info)
        row = QHBoxLayout()
        row.addStretch()
        cancel = QPushButton("Annuler")
        cancel.clicked.connect(self.reject)
        self.ok = QPushButton("Appliquer")
        self.ok.setObjectName("primary")
        self.ok.setDefault(True)
        self.ok.clicked.connect(self.accept)
        row.addWidget(cancel)
        row.addWidget(self.ok)
        left.addLayout(row)
        root.addLayout(left, 1)
        pv = QVBoxLayout()
        pv.addWidget(QLabel("<b>Aperçu de la page</b>" if single else "<b>Aperçu de la première page</b>"))
        both = QHBoxLayout()
        self.pre_before, self.pre_after = QLabel(), QLabel()
        for lb, cap in ((self.pre_before, "Avant"), (self.pre_after, "Après")):
            col = QVBoxLayout()
            lb.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lb.setFixedSize(220, 310)
            col.addWidget(lb)
            c = QLabel(cap)
            c.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            col.addWidget(c)
            both.addLayout(col)
        pv.addLayout(both)
        pv.addStretch()
        root.addLayout(pv)
        self.refresh()

    def options(self):
        fixed = ({key: sp.value() for key, sp in self.spins.items()} if self.cb_fixed.isChecked() else None)
        return {"sharp": self.cb_sharp.isChecked(), "color": "auto" if self.cmb_color.isChecked() else False, "edges": self.cb_edges.isChecked(),
                "erase": self.cb_erase.isChecked() and not self.cb_edges.isChecked(),
                "blank": self.cb_blank.isChecked(), "bite": self.bite.value() / 2.0, "fixed": fixed,
                "keep_paper": self.cb_sharp.isChecked() and self.cb_keep.isChecked()}

    def refresh(self, *_):
        if not hasattr(self, "pre_after"):
            return
        o = self.options()
        self.bite.setEnabled(o["edges"] and self.has_band)
        self.cb_erase.setEnabled(not self.cb_edges.isChecked())
        self.cmb_color.setEnabled(o["sharp"])
        self.cb_keep.setEnabled(o["sharp"])
        for sp in self.spins.values():
            sp.setEnabled(o["fixed"] is not None)
        self.ok.setEnabled(o["sharp"] or o["erase"] or o["edges"] or o["blank"] or o["fixed"] is not None)
        key = (o["sharp"], o["sharp"] and o["color"], o["keep_paper"], o["erase"], o["edges"], o["blank"], o["bite"], tuple(sorted((o["fixed"] or {}).items())))
        if key not in self._after_cache:
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            try:
                inf = {}
                res = clean_image(self.small, o, self.dpi_small, self.work_dir, "pv", ref=self.full_pix, info=inf)
                self._after_cache[key] = (res, inf.get("offset", (0, 0)), inf.get("erased", False))
            finally:
                QApplication.restoreOverrideCursor()
        out, (ox, oy), self._info_erased = self._after_cache[key]
        # « Après » montre la page telle qu'elle sera, à la MÊME échelle que « Avant » ; ce qui est coupé est voilé de rouge
        # sur « Avant ».
        f = min(220 / self.small.width(), 310 / self.small.height())
        fit = lambda im: QPixmap.fromImage(im).scaled(max(1, round(im.width() * f)), max(1, round(im.height() * f)),
                                                      Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self.pre_after.setPixmap(fit(out))
        before = fit(self.small)
        kept = QRect(round(ox * f), round(oy * f), round(out.width() * f), round(out.height() * f))
        cut = QRegion(before.rect()).subtracted(QRegion(kept))
        pt = QPainter(before)
        pt.setClipRegion(cut)
        pt.fillRect(before.rect(), QColor(211, 47, 47, 130))
        pt.end()
        self.pre_before.setPixmap(before)
        w0, h0 = round(self.small.width() / self.k), round(self.small.height() / self.k)
        w1, h1 = round(out.width() / self.k), round(out.height() / self.k)
        if (w1, h1) != (w0, h0):
            self.info.setText(f"Taille de la page : {w0} × {h0} px  →  {w1} × {h1} px. Sur l'aperçu « Avant », "
                              "la partie coupée est en rouge.")
        elif o["erase"] and not (o["edges"] or o["blank"] or o["fixed"] is not None):
            self.info.setText("Taille de la page inchangée : les bandes du bord ont été repeintes en couleur du papier." if self._info_erased
                              else "Aucune bande détectée sur cette page : rien à effacer.")
        elif (o["edges"] and self.has_band) or o["blank"] or o["fixed"] is not None:
            self.info.setText("Rien à rogner avec ces choix sur cette page (aucune bande détectée, pas de blanc à "
                              "retirer, ou page sombre).")
        else:
            self.info.setText("")


class GhostReviewDialog(QDialog):
    """Fenêtre « Transparence et fond des pages » : on parcourt les pages (Précédente / Suivante) avec l'original à
    gauche et le résultat à droite, on règle le curseur jusqu'à ce que le verso ne se voie plus et, au choix, on
    uniformise la couleur du fond (« Conserver », « Uniformiser » sur une page de référence, « Blanc »), puis on applique
    à toutes les pages ou on garde tel quel. `pages` : liste de (identifiant, chemin de l'image, rotation)."""

    PREVIEW = (460, 640)
    SIDE = 900                                   # côté le plus long de l'image sur laquelle l'aperçu est calculé

    def __init__(self, parent, pages, work_dir):
        super().__init__(parent)
        self.setWindowTitle("Transparence et fond des pages")
        self.pages, self.work_dir, self.i = list(pages), work_dir, 0
        self._cache, self._busy, self._again = {}, False, False
        self._ref_color = None
        root = QVBoxLayout(self)
        root.setSpacing(8)
        intro = QLabel("<b>Le verso se voit-il à travers le papier ?</b><br>Parcourez les pages avec « Précédente / Suivante », "
                       "et augmentez le curseur jusqu'à ce que le verso disparaisse sans toucher au texte. "
                       "Si les pages n'ont pas toutes la même teinte de papier (feuilles de lots différents), « Couleur du fond » les "
                       "harmonise. Le réglage s'appliquera à <b>toutes les pages</b>. À 0 et sur « Conserver », rien ne change.")
        intro.setWordWrap(True)
        root.addWidget(intro)
        heads = QHBoxLayout()
        for text in ("Original", "Résultat"):
            lb = QLabel(f"<b>{text}</b>")
            lb.setAlignment(Qt.AlignmentFlag.AlignCenter)
            heads.addWidget(lb)
        root.addLayout(heads)
        row = QHBoxLayout()
        self.before, self.after = QLabel(), QLabel()
        for lb in (self.before, self.after):
            lb.setFixedSize(*self.PREVIEW)
            lb.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lb.setStyleSheet("QLabel { background: #d8d8d8; }")
            row.addWidget(lb)
        root.addLayout(row)
        nav = QHBoxLayout()
        self.btn_prev, self.btn_next = QPushButton("◀ Précédente"), QPushButton("Suivante ▶")
        self.lb_page = QLabel()
        self.lb_page.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.btn_prev.clicked.connect(lambda: self.go(self.i - 1))
        self.btn_next.clicked.connect(lambda: self.go(self.i + 1))
        nav.addWidget(self.btn_prev)
        nav.addWidget(self.lb_page, 1)
        nav.addWidget(self.btn_next)
        root.addLayout(nav)
        srow = QHBoxLayout()
        srow.addWidget(QLabel("Transparence du papier :"))
        self.lb_val = QLabel("aucune")
        srow.addStretch()
        srow.addWidget(self.lb_val)
        root.addLayout(srow)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 100)
        set_tooltip(self.slider, "Atténue le verso qui se voit à travers la feuille. Les traits droits longs (tableaux, cadres) "
                                 "et le texte sont protégés. 0 = aucun effet.")
        self.slider.valueChanged.connect(self._moved)
        root.addWidget(self.slider)
        prow = QHBoxLayout()
        prow.addWidget(QLabel("Couleur du fond :"))
        self.cmb_paper = QComboBox()
        self.cmb_paper.addItem("Conserver", "keep")
        self.cmb_paper.addItem("Uniformiser", "match")
        self.cmb_paper.addItem("Blanc", "white")
        set_tooltip(self.cmb_paper,
                    "<b>Conserver</b> : la couleur du papier n'est pas touchée.<br>"
                    "<b>Uniformiser</b> : le papier de toutes les pages prend la couleur de la page choisie à côté "
                    "(utile quand quelques feuilles ont une autre teinte).<br>"
                    "<b>Blanc</b> : le papier devient blanc sur toutes les pages (économise l'encre à l'impression).")
        self.cmb_ref = QComboBox()
        for n in range(len(self.pages)):
            self.cmb_ref.addItem(f"Page {n + 1}", n)
        set_tooltip(self.cmb_ref, "Toutes les pages prennent la couleur de papier de la page choisie ici.")
        self.cmb_ref.setEnabled(False)
        self.cmb_paper.currentIndexChanged.connect(self._paper_changed)
        self.cmb_ref.currentIndexChanged.connect(self._paper_changed)
        prow.addWidget(self.cmb_paper)
        self.lb_ref = QLabel("couleur de la page :")
        self.lb_ref.setEnabled(False)
        prow.addWidget(self.lb_ref)
        prow.addWidget(self.cmb_ref)
        prow.addStretch()
        root.addLayout(prow)
        btns = QHBoxLayout()
        self.btn_keep = QPushButton("Garder tel quel")
        set_tooltip(self.btn_keep, "Ne change rien : les pages restent comme elles ont été numérisées.")
        self.btn_apply = QPushButton("Appliquer à toutes les pages")
        self.btn_apply.setObjectName("primary")
        set_tooltip(self.btn_apply, "Corrige toutes les pages du scan avec ce réglage (« Restaurer » permet de revenir en arrière, page par page).")
        self.btn_keep.clicked.connect(self.reject)
        self.btn_apply.clicked.connect(self.accept)
        btns.addWidget(self.btn_keep)
        btns.addStretch()
        btns.addWidget(self.btn_apply)
        root.addLayout(btns)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(250)
        self._timer.timeout.connect(self.refresh)
        self.go(0)

    def value(self):
        return self.slider.value()

    def _paper_changed(self, *_):
        mode = self.cmb_paper.currentData()
        self.cmb_ref.setEnabled(mode == "match")
        self.lb_ref.setEnabled(mode == "match")
        self._ref_color = None
        self._timer.start()

    def paper(self):
        """Réglage « Couleur du fond » : None (conserver), "white", ou le triplet (r, g, b) du papier de la page modèle."""
        mode = self.cmb_paper.currentData()
        if mode == "white":
            return "white"
        if mode == "match":
            if self._ref_color is None:
                self._ref_color = paper_color(self._source(self.cmb_ref.currentData()), 0.5)
            return self._ref_color
        return None

    def params(self):
        """Réglages à appliquer aux pages (transparence + couleur du fond)."""
        return dict(DEFAULT_PARAMS, ghost=self.slider.value(), paper=self.paper())

    def _source(self, i):
        """Image réduite de la page i (pivotée si besoin), en cache."""
        if i not in self._cache:
            _eid, path, rot = self.pages[i]
            img = QImage(path)
            if not img.isNull() and (rot or 0) % 360:
                img = img.transformed(QTransform().rotate(rot), Qt.TransformationMode.SmoothTransformation)
            if not img.isNull():
                img = img.scaled(self.SIDE, self.SIDE, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            if len(self._cache) > 6:
                self._cache.clear()
            self._cache[i] = QPixmap.fromImage(img)
        return self._cache[i]

    def go(self, i):
        self.i = max(0, min(len(self.pages) - 1, i))
        self.lb_page.setText(f"Page {self.i + 1} / {len(self.pages)}")
        self.btn_prev.setEnabled(self.i > 0)
        self.btn_next.setEnabled(self.i < len(self.pages) - 1)
        self.refresh()

    def _moved(self, v):
        self.lb_val.setText("aucune" if not v else f"{v} %")
        self._timer.start()

    def _show(self, label, pix):
        label.setPixmap(pix.scaled(*self.PREVIEW, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))

    def refresh(self):
        """Redessine l'original et le résultat de la page affichée (le calcul ne bloque pas la fenêtre)."""
        if self._busy:
            self._again = True
            return
        self._busy = True
        try:
            while True:
                self._again = False
                i, v = self.i, self.slider.value()
                src = self._source(i)
                self._show(self.before, src)
                prm = self.params()
                res = src if src.isNull() or params_are_default(prm) else render_pipeline(
                    src, prm, self.work_dir, "ghostreview", responsive=True)
                if i == self.i and v == self.slider.value():
                    self._show(self.after, res)
                if not self._again and i == self.i and v == self.slider.value():
                    break
        finally:
            self._busy = False


class StraightenDialog(QDialog):
    """Fenêtre « Redresser » : angle fin (−10° à +10°, par pas de 0,1°) avec aperçu en direct et grille, et
    détection automatique de l'inclinaison des lignes de texte. `pix` : la page telle qu'affichée, sans le
    redressement ; l'angle choisi remplace celui de la visionneuse."""

    PREVIEW = (560, 720)

    def __init__(self, parent, pix, angle=0.0):
        super().__init__(parent)
        self.setWindowTitle("Redresser la page")
        self.full_pix = pix
        self.small = pix.scaled(*self.PREVIEW, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        root = QHBoxLayout(self)
        root.setSpacing(16)
        self.preview = QLabel()
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setFixedSize(*self.PREVIEW)
        root.addWidget(self.preview)
        col = QVBoxLayout()
        col.setSpacing(8)
        intro = QLabel("<b>Redresser une page scannée de travers.</b><br>Réglez l'angle jusqu'à ce que les lignes de "
                       "texte suivent la grille, ou laissez la détection le faire. Un angle positif tourne la page "
                       "dans le sens des aiguilles d'une montre.")
        intro.setWordWrap(True)
        col.addWidget(intro)
        row = QHBoxLayout()
        row.addWidget(QLabel("Angle :"))
        row.addStretch()
        self.value = QLabel()
        row.addWidget(self.value)
        col.addLayout(row)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(-100, 100)
        self.slider.setValue(round(angle * 10))
        set_tooltip(self.slider, "De −10° à +10°, par pas de 0,1°. Les flèches du clavier avancent d'un pas.")
        self.slider.valueChanged.connect(self.refresh)
        col.addWidget(self.slider)
        fine = QHBoxLayout()
        for text, step, tip in (("−  0,1°", -1, "Tourne d'un dixième de degré dans le sens inverse des aiguilles d'une montre."),
                                ("+  0,1°", 1, "Tourne d'un dixième de degré dans le sens des aiguilles d'une montre.")):
            b = QPushButton(text)
            set_tooltip(b, tip)
            b.clicked.connect(lambda _c=False, d=step: self.slider.setValue(self.slider.value() + d))
            fine.addWidget(b)
        zero = QPushButton("Remettre à 0")
        set_tooltip(zero, "Annule le redressement : la page reprend son orientation d'origine.")
        zero.clicked.connect(lambda: self.slider.setValue(0))
        fine.addWidget(zero)
        col.addLayout(fine)
        self.grid = QCheckBox("Grille d'alignement")
        self.grid.setChecked(True)
        set_tooltip(self.grid, "Affiche une grille sur l'aperçu pour juger si les lignes sont droites. Elle n'est pas enregistrée.")
        self.grid.toggled.connect(self.refresh)
        col.addWidget(self.grid)
        self.detect_btn = QPushButton("Détecter l'inclinaison")
        set_tooltip(self.detect_btn, "Mesure l'inclinaison des lignes de texte de la page et règle l'angle en conséquence ; vous pouvez "
                                     "ensuite l'ajuster à la main. Ne marche que sur une page qui contient assez de texte "
                                     "(pas sur une photo ou un dessin) et jusqu'à environ 10° d'inclinaison.")
        self.detect_btn.clicked.connect(self.detect)
        col.addWidget(self.detect_btn)
        self.status = QLabel("")
        self.status.setWordWrap(True)
        col.addWidget(self.status)
        col.addStretch()
        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = QPushButton("Annuler")
        cancel.clicked.connect(self.reject)
        ok = QPushButton("Appliquer")
        ok.setObjectName("primary")
        ok.setDefault(True)
        ok.clicked.connect(self.accept)
        buttons.addWidget(cancel)
        buttons.addWidget(ok)
        col.addLayout(buttons)
        holder = QWidget()
        holder.setLayout(col)
        holder.setFixedWidth(340)
        root.addWidget(holder)
        self.refresh()

    def angle(self):
        """Angle choisi, en degrés."""
        return self.slider.value() / 10.0

    def refresh(self, *_):
        """Aperçu : la page tournée de l'angle choisi (fond blanc dans les coins), avec la grille si demandée."""
        a = self.angle()
        self.value.setText(f"{a:+.1f}°".replace(".", ","))
        rotated = self.small.transformed(QTransform().rotate(a), Qt.TransformationMode.SmoothTransformation)
        canvas = QPixmap(rotated.size())
        canvas.fill(QColor("white"))
        painter = QPainter(canvas)
        painter.drawPixmap(0, 0, rotated)
        if self.grid.isChecked():
            painter.setPen(QPen(QColor(42, 130, 218, 150), 1))
            step = max(16, canvas.height() // 28)
            for y in range(step, canvas.height(), step):
                painter.drawLine(0, y, canvas.width(), y)
            for x in range(step, canvas.width(), step):
                painter.drawLine(x, 0, x, canvas.height())
        painter.end()
        self.preview.setPixmap(canvas.scaled(*self.PREVIEW, Qt.AspectRatioMode.KeepAspectRatio,
                                             Qt.TransformationMode.SmoothTransformation))

    def detect(self):
        """Bouton « Détecter l'inclinaison » : mesure sur la page entière, puis règle le curseur."""
        self.detect_btn.setEnabled(False)
        self.status.setText("Mesure de l'inclinaison...")
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            found = bg_call(detect_skew, self.full_pix.toImage())
        finally:
            QApplication.restoreOverrideCursor()
            self.detect_btn.setEnabled(True)
        if found is None:
            self.status.setText("Inclinaison non détectée : la page n'a pas assez de texte, ou elle est trop penchée "
                                "(plus de 10°). Réglez l'angle à la main.")
        elif abs(found) < 0.15:
            self.slider.setValue(0)
            self.status.setText("La page est déjà droite.")
        else:
            self.slider.setValue(round(found * 10))
            self.status.setText(f"Inclinaison détectée : {found:+.1f}°".replace(".", ",")
                                + ". Vérifiez avec la grille et ajustez si besoin.")


class ImageExportDialog(QDialog):
    """« Enregistrer en image » : format (JPG ou PNG), qualité JPG réglée au curseur (boutons − / +),
    avec les dimensions et le poids réel du fichier affichés en direct (l'image est encodée pour de
    vrai en mémoire, ce n'est pas une approximation)."""
    QUALITY_DEFAULT = 92

    def __init__(self, parent, pixmap, quality=QUALITY_DEFAULT):
        super().__init__(parent)
        self.setWindowTitle("Enregistrer en image")
        self.setMinimumWidth(480)
        img = pixmap.toImage()
        # Le JPG n'a pas de transparence : la page est posée sur fond blanc (le PNG aussi, par cohérence).
        flat = QImage(img.size(), QImage.Format.Format_RGB32)
        flat.fill(QColor("white"))
        painter = QPainter(flat)
        painter.drawImage(0, 0, img)
        painter.end()
        self.image = flat
        self._sizes = {}
        lay = QVBoxLayout(self)
        lay.setSpacing(10)
        lay.addWidget(QLabel(f"Page telle qu'elle apparaît (retouches comprises) : "
                             f"<b>{flat.width()} × {flat.height()} px</b>"))
        self.rb_jpg = QRadioButton("JPG : le plus léger, idéal pour joindre une photo")
        self.rb_png = QRadioButton("PNG : sans aucune perte de qualité, mais plus lourd")
        self.rb_jpg.setChecked(True)
        lay.addWidget(self.rb_jpg)
        lay.addWidget(self.rb_png)
        row = QHBoxLayout()
        self.q_title = QLabel("Qualité")
        row.addWidget(self.q_title)
        self.btn_minus = QToolButton()
        self.btn_minus.setText("−")
        self.btn_minus.setAutoRepeat(True)
        self.btn_minus.setMinimumWidth(30)
        set_tooltip(self.btn_minus, "Baisser la qualité d'un cran : fichier plus léger, image moins nette.")
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(1, 100)
        self.slider.setValue(max(1, min(100, int(quality))))
        self.btn_plus = QToolButton()
        self.btn_plus.setText("+")
        self.btn_plus.setAutoRepeat(True)
        self.btn_plus.setMinimumWidth(30)
        set_tooltip(self.btn_plus, "Monter la qualité d'un cran : image plus nette, fichier plus lourd.")
        self.q_value = QLabel("")
        self.q_value.setMinimumWidth(34)
        self.q_value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        font = self.q_value.font()
        font.setBold(True)
        self.q_value.setFont(font)
        row.addWidget(self.btn_minus)
        row.addWidget(self.slider, 1)
        row.addWidget(self.btn_plus)
        row.addWidget(self.q_value)
        lay.addLayout(row)
        self.hint = QLabel(f"{self.QUALITY_DEFAULT} : bon compromis entre netteté et poids. "
                           "Plus bas = fichier plus léger, image moins nette.")
        self.hint.setWordWrap(True)
        self.hint.setObjectName("subheader")
        lay.addWidget(self.hint)
        self.size_label = QLabel("")
        lay.addWidget(self.size_label)
        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = QPushButton("Annuler")
        cancel.clicked.connect(self.reject)
        self.ok_btn = QPushButton("Enregistrer…")
        self.ok_btn.setObjectName("primary")
        self.ok_btn.setDefault(True)
        self.ok_btn.clicked.connect(self.accept)
        buttons.addWidget(cancel)
        buttons.addWidget(self.ok_btn)
        lay.addLayout(buttons)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(220)
        self._timer.timeout.connect(self._update_size)
        self.slider.valueChanged.connect(self._on_quality)
        self.btn_minus.clicked.connect(lambda _c=False: self.slider.setValue(self.slider.value() - 1))
        self.btn_plus.clicked.connect(lambda _c=False: self.slider.setValue(self.slider.value() + 1))
        self.rb_jpg.toggled.connect(self._on_format)
        self._on_quality()
        self._on_format()

    def fmt(self):
        """« jpg » ou « png »."""
        return "png" if self.rb_png.isChecked() else "jpg"

    def quality(self):
        """Qualité JPG choisie (1 à 100)."""
        return self.slider.value()

    def _on_quality(self, *_a):
        self.q_value.setText(str(self.slider.value()))
        self._schedule()

    def _on_format(self, *_a):
        jpg = self.fmt() == "jpg"
        for w in (self.q_title, self.btn_minus, self.slider, self.btn_plus, self.q_value, self.hint):
            w.setEnabled(jpg)
        self._schedule()

    def _schedule(self):
        """Le poids réel est recalculé juste après le dernier mouvement du curseur."""
        self.size_label.setText("Poids du fichier : calcul…")
        self._timer.start()

    def encoded_size(self, fmt=None, quality=None):
        """Poids réel en octets du fichier qui serait écrit (encodage en mémoire), ou -1 en cas d'échec."""
        fmt = fmt or self.fmt()
        q = (quality if quality is not None else self.quality()) if fmt == "jpg" else -1
        key = (fmt, q)
        if key not in self._sizes:
            buf = QBuffer()
            buf.open(QIODevice.OpenModeFlag.WriteOnly)
            ok = self.image.save(buf, "JPEG" if fmt == "jpg" else "PNG", q)
            self._sizes[key] = buf.data().size() if ok else -1
            buf.close()
        return self._sizes[key]

    def _update_size(self):
        n = self.encoded_size()
        self.size_label.setText(
            "Poids du fichier : <b>≈ " + human_size(n) + "</b>" if n >= 0
            else "Poids du fichier : impossible à calculer")

    def save_to(self, path):
        """Écrit l'image dans `path` avec le format et la qualité choisis. Renvoie True si le fichier est écrit."""
        if self.fmt() == "png":
            return self.image.save(path, "PNG")
        return self.image.save(path, "JPEG", self.quality())

# Liste UNIQUE des raccourcis : la fenêtre « Raccourcis » (À propos), son impression, son PDF et le Mode d'emploi la lisent
# tous. Chaque ligne : (touches affichées, ce que ça fait, touches Qt réellement programmées - [] pour la souris).
# Un test compare cette liste aux raccourcis du code : en ajouter un ici ET dans le code.
SHORTCUT_SECTIONS = [
    ("Fenêtre principale (grille des pages)", [
        ("Ctrl + A", "Tout sélectionner (cocher toutes les pages)", ["Ctrl+A"]),
        ("Ctrl + Maj + A", "Tout désélectionner", ["Ctrl+Shift+A"]),
        ("Ctrl + V", "Coller des fichiers copiés, ou une image copiée (capture d'écran)", ["Ctrl+V"]),
        ("Suppr", "Supprimer les pages cochées", ["Delete"]),
        ("Ctrl + S", "Enregistrer", ["Ctrl+S"]),
        ("Ctrl + P", "Imprimer", ["Ctrl+P"]),
        ("Ctrl + W", "Fermer le document sans quitter l'éditeur", ["Ctrl+W"]),
        ("F1", "Fenêtre « À propos » (version, fonctions, raccourcis, Mode d'emploi)", ["F1"]),
        ("Ctrl + molette", "Taille des pages dans la grille", []),
        ("Ctrl + clic", "Cocher ou décocher une page", []),
        ("Maj + clic", "Cocher une série de pages", []),
        ("Glisser une page", "La déplacer", []),
        ("Clic droit sur une page", "La mettre au début, à la fin ou à une position", []),
    ]),
    ("Visionneuse (double-clic sur une page)", [
        ("← →", "Page précédente / suivante", ["Left", "Right"]),
        ("R", "Pivoter la page de 90°", ["R"]),
        ("Ctrl + Z", "Annuler la dernière action", ["Ctrl+Z"]),
        ("Ctrl + Maj + Z", "Rétablir", ["Ctrl+Shift+Z"]),
        ("Ctrl + P", "Imprimer la page affichée", ["Ctrl+P"]),
        ("Ctrl + + / Ctrl + −", "Zoom avant / arrière", ["Ctrl++", "Ctrl+=", "Ctrl+-"]),
        ("Ctrl + molette", "Zoom", []),
        ("Ctrl + 0", "Ajuster la page à la fenêtre", ["Ctrl+0"]),
        ("Suppr", "Supprimer l'annotation sélectionnée", ["Delete"]),
        ("Échap", "Désélectionner l'annotation ; sinon fermer la visionneuse en gardant les retouches", ["Escape"]),
    ]),
    ("Formulaires (fenêtre « Formulaire »)", [
        ("Ctrl + Z", "Annuler la dernière action", ["Ctrl+Z"]),
        ("Ctrl + Maj + Z ou Ctrl + Y", "Rétablir", ["Ctrl+Shift+Z", "Ctrl+Y"]),
        ("Ctrl + + / Ctrl + −", "Zoom avant / arrière", []),
        ("Ctrl + 0", "Zoom à 100 %", []),
        ("Suppr ou Retour arrière", "Supprimer la croix ou l'image sélectionnée", []),
    ]),
]


def shortcuts_html(for_print=False):
    """La liste des raccourcis en HTML (fenêtre, impression, PDF)."""
    import html as _h
    from i18n import tr as _tr
    out = []
    if for_print:
        out.append("<h2>%s</h2><p><i>%s</i></p>" % (_tr("Raccourcis de l'éditeur de PDF"),
                   "%s, version %s" % (_tr(projet.NOM_PROJET), APP_VERSION)))
    for title, rows in SHORTCUT_SECTIONS:
        out.append(f"<h3>{_h.escape(_tr(title))}</h3>")
        out.append('<table border="0" cellspacing="0" cellpadding="4" width="100%">')
        for keys, what, _q in rows:
            out.append(f'<tr><td width="34%"><b>{_h.escape(_tr(keys))}</b></td><td>{_h.escape(_tr(what))}</td></tr>')
        out.append("</table>")
    return "".join(out)


class ShortcutsDialog(QDialog):
    """Fenêtre « Raccourcis » : la liste, avec impression sur une page A4 et enregistrement en PDF."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Raccourcis")
        self.setMinimumSize(620, 520)
        lay = QVBoxLayout(self)
        self.view = QTextBrowser()
        self.view.setHtml(shortcuts_html())
        lay.addWidget(self.view, 1)
        row = QHBoxLayout()
        self.btn_print = QPushButton("Imprimer")
        set_tooltip(self.btn_print, "Imprime la liste sur une page A4.")
        self.btn_print.clicked.connect(self.print_list)
        self.btn_pdf = QPushButton("Enregistrer en PDF…")
        set_tooltip(self.btn_pdf, "Enregistre la liste en PDF, par exemple pour la garder sur un téléphone.")
        self.btn_pdf.clicked.connect(self.save_pdf)
        close = QPushButton("Fermer")
        close.setObjectName("primary")
        close.clicked.connect(self.accept)
        row.addWidget(self.btn_print)
        row.addWidget(self.btn_pdf)
        row.addStretch()
        row.addWidget(close)
        lay.addLayout(row)
        self.resize(680, 600)

    @staticmethod
    def document():
        doc = QTextDocument()
        doc.setDefaultFont(QFont("Sans Serif", 10))
        doc.setHtml(shortcuts_html(for_print=True))
        return doc

    def write_pdf(self, path):
        """Écrit la liste en PDF A4 ; renvoie True si le fichier existe."""
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
        printer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
        printer.setOutputFileName(path)
        self.document().print(printer)
        return os.path.isfile(path)

    def save_pdf(self):
        path, _f = QFileDialog.getSaveFileName(
            self, "Enregistrer les raccourcis en PDF",
            os.path.join(os.path.expanduser("~"), "Raccourcis-editeur-PDF.pdf"), "PDF (*.pdf)")
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        try:
            ok = self.write_pdf(path)
        except OSError as exc:
            QMessageBox.warning(self, "Raccourcis", f"Impossible d'écrire le fichier : {exc}")
            return
        if not ok:
            QMessageBox.warning(self, "Raccourcis", "Le PDF n'a pas pu être créé.")

    def print_list(self):
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
        dlg = QPrintDialog(printer, self)
        dlg.setWindowTitle("Imprimer les raccourcis")
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        self.document().print(printer)



def telecharger_mise_a_jour(parent, version):
    """Éditeur seul (AppImage) : demande le dossier d'enregistrement, télécharge la nouvelle version, vérifie son empreinte, dit où elle est.
    Le téléchargement tourne en arrière-plan ; la fenêtre de progression permet de l'annuler. Rien ne remplace l'ancien fichier."""
    import miseajour, threading
    from PyQt6.QtCore import QTimer, QUrl
    from PyQt6.QtGui import QDesktopServices
    from PyQt6.QtWidgets import QProgressDialog
    dossier = QFileDialog.getExistingDirectory(parent, "Où enregistrer la nouvelle version ?", miseajour.dossier_propose())
    if not dossier:
        return
    miseajour.memoriser_dossier(dossier)
    etat = {"recu": 0, "total": 0, "fin": False, "chemin": "", "erreur": "", "annule": False}

    def progression(recu, total):
        etat["recu"], etat["total"] = recu, total

    def travail():
        try:
            etat["chemin"] = miseajour.telecharger(version, progression, lambda: etat["annule"], dossier)
        except miseajour.ErreurTelechargement as e:
            etat["erreur"] = str(e)
        except Exception as e:                                # noqa: BLE001
            etat["erreur"] = "Téléchargement impossible (%s)." % e
        etat["fin"] = True

    dlg = QProgressDialog("Téléchargement de la version %s…" % version, "Annuler", 0, 100, parent)
    dlg.setWindowTitle("Mise à jour")
    dlg.setMinimumDuration(0)
    dlg.setAutoClose(False)
    dlg.setAutoReset(False)
    dlg.setValue(0)

    def annuler():
        etat["annule"] = True
    dlg.canceled.connect(annuler)

    def suivre():
        if etat["fin"]:
            dlg.close()
            if etat["erreur"]:
                if not etat["annule"]:
                    QMessageBox.warning(parent, "Mise à jour", etat["erreur"])
                return
            dossier = os.path.dirname(etat["chemin"])
            box = QMessageBox(parent)
            box.setWindowTitle("Mise à jour")
            box.setIcon(QMessageBox.Icon.Information)
            box.setText("La version %s est téléchargée et vérifiée.\n\nElle se trouve ici :\n%s\n\n"
                        "Pour l'utiliser : fermez l'éditeur, remplacez l'ancien fichier par celui-ci (ou gardez les deux), "
                        "puis lancez-le. Vos réglages sont conservés." % (version, etat["chemin"]))
            ouvrir = box.addButton("Ouvrir le dossier", QMessageBox.ButtonRole.ActionRole)
            box.addButton("Fermer", QMessageBox.ButtonRole.RejectRole)
            box.exec()
            if box.clickedButton() is ouvrir:
                QDesktopServices.openUrl(QUrl.fromLocalFile(dossier))
            return
        try:
            import i18n
            virgule = i18n.langue() == "fr"
        except Exception:                                     # noqa: BLE001
            virgule = True
        mo = lambda octets: ("%.1f" % (octets / 1048576)).replace(".", "," if virgule else ".")
        if etat["total"] > 0:
            if dlg.maximum() != 100:
                dlg.setRange(0, 100)                         # la taille est connue : barre de progression réelle
            dlg.setValue(min(99, int(100 * etat["recu"] / etat["total"])))
            dlg.setLabelText("Téléchargement de la version %s : %s Mo sur %s Mo" % (version, mo(etat["recu"]), mo(etat["total"])))
        else:
            dlg.setRange(0, 0)
            if etat["recu"]:
                dlg.setLabelText("Téléchargement de la version %s : %s Mo reçus" % (version, mo(etat["recu"])))
        QTimer.singleShot(200, suivre)
    threading.Thread(target=travail, daemon=True).start()
    QTimer.singleShot(200, suivre)
    dlg.show()


def proposer_mise_a_jour(parent, version):
    """Propose la mise à jour ; si oui, l'éditeur se ferme et l'installeur permanent est relancé en mode Mise à jour.
    Éditeur seul (AppImage) : propose seulement de télécharger le nouveau fichier (vérifié), sans rien fermer ni remplacer."""
    import miseajour
    notes = miseajour.nouveautes()
    if miseajour.PAQUET:
        texte = (f"La version {version} est disponible (vous avez la {APP_VERSION}).\n\n"
                 f"L'éditeur a été installé par un paquet .{miseajour.PAQUET} : téléchargez le nouveau paquet .{miseajour.PAQUET} "
                 "sur la page de la version, puis ouvrez-le ; votre logiciel d'installation fera la mise à jour.\n\n"
                 "Ouvrir la page de la version maintenant ?")
        if notes:
            try:
                import i18n
                texte, titre_notes = i18n.tr(texte), i18n.tr("Nouveautés :")
            except Exception:                                 # noqa: BLE001
                titre_notes = "Nouveautés :"
            texte += "\n\n" + titre_notes + "\n" + notes
        if QMessageBox.question(parent, "Mise à jour disponible", texte) == QMessageBox.StandardButton.Yes:
            from PyQt6.QtCore import QUrl
            from PyQt6.QtGui import QDesktopServices
            QDesktopServices.openUrl(QUrl(miseajour.page_version()))
        return
    if miseajour.MISE_A_JOUR_APPIMAGE and not miseajour.MISE_A_JOUR_INTEGREE:
        texte = (f"La version {version} est disponible (vous avez la {APP_VERSION}).\n\n"
                 "Voulez-vous la télécharger maintenant ? Vous choisirez le dossier d'enregistrement ; le fichier est vérifié "
                 "avant d'être rangé. L'éditeur actuel n'est ni fermé ni modifié.")
        if notes:
            try:
                import i18n
                texte, titre_notes = i18n.tr(texte), i18n.tr("Nouveautés :")
            except Exception:                                 # noqa: BLE001
                titre_notes = "Nouveautés :"
            texte += "\n\n" + titre_notes + "\n" + notes
        if QMessageBox.question(parent, "Mise à jour disponible", texte) == QMessageBox.StandardButton.Yes:
            telecharger_mise_a_jour(parent, version)
        return
    texte = (f"La version {version} est disponible (vous avez la {APP_VERSION}).\n\n"
             "Voulez-vous la télécharger et l'installer maintenant ? Vos réglages sont conservés. "
             "L'éditeur va se fermer : pensez à enregistrer votre travail.")
    if notes:
        try:
            import i18n
            texte, titre_notes = i18n.tr(texte), i18n.tr("Nouveautés :")
        except Exception:                                     # noqa: BLE001
            titre_notes = "Nouveautés :"
        texte += "\n\n" + titre_notes + "\n" + notes
    rep = QMessageBox.question(parent, "Mise à jour disponible", texte)
    if rep == QMessageBox.StandardButton.Yes:
        if miseajour.lancer_mise_a_jour(version):
            # L'éditeur doit vraiment s'arrêter (la fenêtre « À propos » ouverte par-dessus retiendrait un simple quit()) :
            # sinon l'ancienne version resterait affichée à côté de la nouvelle relancée à la fin de la mise à jour.
            from PyQt6.QtCore import QTimer
            QApplication.quit()
            QTimer.singleShot(700, lambda: os._exit(0))
        else:
            QMessageBox.warning(parent, "Mise à jour", "L'installeur est introuvable (~/Logiciels/dolphin-scripts/install.sh). "
                                "Téléchargez la dernière version depuis la page du projet.")


class AboutDialog(QDialog):
    """Fenêtre « À propos » : version, fonctions, raccourcis, composants."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("À propos")
        self.setMinimumWidth(560)
        lay = QVBoxLayout(self)
        lay.setSpacing(10)
        head = QHBoxLayout()
        icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pdf-editor-icon.png")
        if os.path.isfile(icon_path):
            logo = QLabel()
            logo.setPixmap(QPixmap(icon_path).scaled(
                64, 64, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
            head.addWidget(logo)
        titles = QVBoxLayout()
        title = QLabel("Éditeur de PDF avancé")
        title.setObjectName("panelTitle")
        f = title.font()
        f.setPointSize(f.pointSize() + 5)
        f.setBold(True)
        title.setFont(f)
        titles.addWidget(title)
        if projet.APPIMAGE:
            import miseajour
            from i18n import tr as _tr
            titles.addWidget(QLabel(" · ".join(filter(None, (f"Version {APP_VERSION}", _tr(miseajour.format_installe()))))))
            sub = QLabel("Éditeur de PDF complet, pour toutes les distributions Linux.")
        else:
            titles.addWidget(QLabel(f"Boîte à outils Dolphin - version {APP_VERSION}"))
            sub = QLabel("Menus clic droit pour KDE / Dolphin et éditeur de PDF.")
        sub.setObjectName("subheader")
        titles.addWidget(sub)
        head.addLayout(titles)
        head.addStretch()
        lay.addLayout(head)
        text = QLabel(
            "<b>Ce que fait l'éditeur</b><br>"
            "Réordonner, cocher et supprimer des pages, importer des PDF, images et "
            "documents, numériser au scanner, fusionner un recto/verso, normaliser en A4 "
            "et compresser.<br><br>"
            "<b>La visionneuse</b> (double-clic sur une page)<br>"
            "Zoom et déplacement, navigation page par page, rotation, miroir, filtres "
            "(Auto « netteté », gris, noir et blanc, document) et luminosité/contraste dans la fenêtre "
            "« Filtres et luminosité », redressement (angle fin et détection), nettoyage et rognage, "
            "capture ou gommage d'une zone, annuler/rétablir/original, impression. La barre du haut "
            "sert à modifier la page ; les deux onglets de droite servent à y ajouter des choses.<br><br>"
            "<b>L'onglet Annoter</b><br>"
            "Surligneur fluo, stylo, flèche, rectangle, ovale, masquage, loupe et grille.<br><br>"
            "<b>L'onglet Texte</b><br>"
            "Texte libre, signatures (plusieurs, dessinées ou importées, enregistrées "
            "pour la suite), tampons, et « Corriger le texte » : un mot ou toute une ligne "
            "réécrits avec la police, la taille et la couleur d'origine (aperçu en direct, "
            "réglage de l'épaisseur, installation de la police si elle manque).<br><br>"
            "<b>Finitions et Sécurité</b><br>"
            "Dans la barre d'outils : numéroter les pages, ajouter un filigrane (toutes les pages "
            "ou seulement certaines), protéger par mot de passe, interdire l'impression / la copie, "
            "et effacer les informations cachées du document. Un PDF protégé demande son mot de passe à l'ouverture.<br><br>"
            "<b>Raccourcis</b><br>"
            "Le bouton « Raccourcis » ci-dessous affiche la liste complète (fenêtre principale, visionneuse, "
            "formulaires), à imprimer ou à enregistrer en PDF.<br><br>"
            "<b>Composants utilisés</b><br>"
            "PyQt6, qpdf, Ghostscript, PyMuPDF, poppler, ImageMagick, SANE, Tesseract.<br><br>"
            "Créé par Joffrey Debail, avec l'aide de Claude (Anthropic).")
        text.setWordWrap(True)
        text.setTextFormat(Qt.TextFormat.RichText)
        text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.Shape.NoFrame)
        area.setWidget(text)
        area.setMinimumHeight(330)
        lay.addWidget(area)
        bottom = QHBoxLayout()
        guide_btn = QPushButton("Mode d'emploi")
        set_tooltip(guide_btn, "Ouvre le mode d'emploi illustré (PDF) dans votre lecteur de PDF.")
        guide_btn.clicked.connect(self.open_guide)
        bottom.addWidget(guide_btn)
        keys_btn = QPushButton("Raccourcis")
        set_tooltip(keys_btn, "Liste de tous les raccourcis clavier de l'éditeur, classés par zone (fenêtre principale, "
                              "visionneuse, formulaires). Vous pouvez l'imprimer ou l'enregistrer en PDF.")
        keys_btn.clicked.connect(lambda: ShortcutsDialog(self).exec())
        bottom.addWidget(keys_btn)
        if projet is not None and projet.dons_actifs():
            don_btn = QPushButton("♥ Soutenir le projet")
            set_tooltip(don_btn, "Le logiciel est libre et gratuit, toutes les fonctions restent disponibles. "
                                 "Si vous le souhaitez, vous pouvez soutenir son auteur.")
            don_btn.clicked.connect(lambda: __import__("dons").soutenir_projet(self))
            bottom.addWidget(don_btn)
        bottom.addStretch()
        close = QPushButton("Fermer")
        close.setObjectName("primary")
        close.clicked.connect(self.accept)
        bottom.addWidget(close)
        lay.addLayout(bottom)
        second = QHBoxLayout()
        report_btn = QPushButton("Signaler un problème")
        set_tooltip(report_btn, "Prépare un rapport (versions, système, erreurs) que vous pouvez relire avant de l'envoyer. "
                                "Rien n'est envoyé sans votre accord.")
        report_btn.clicked.connect(lambda: self.signaler())
        second.addWidget(report_btn)
        try:
            import miseajour
        except ImportError:
            miseajour = None
        if miseajour is not None and miseajour.disponible() and projet.DEPOT_GITHUB:
            upd_btn = QPushButton("Rechercher une mise à jour")
            set_tooltip(upd_btn, "Vérifie sur GitHub si une version plus récente est publiée. Rien n'est téléchargé ni installé sans votre accord.")
            upd_btn.clicked.connect(self.chercher_maj)
            second.addWidget(upd_btn)
            self.cb_maj = QCheckBox("Vérifier une fois par jour")
            self.cb_maj.setChecked(miseajour.actif())
            set_tooltip(self.cb_maj, "Au plus une vérification par jour, discrète (une simple lecture de la page des versions sur GitHub). Décochez pour ne plus jamais en faire.")
            self.cb_maj.toggled.connect(miseajour.regler_actif)
            second.addWidget(self.cb_maj)
        try:
            import proposition_boite
            boite = proposition_boite.concernee()
        except Exception:                                     # noqa: BLE001
            boite = False
        if boite:
            boite_btn = QPushButton("Découvrir la Boîte à outils Dolphin")
            set_tooltip(boite_btn, "Vous êtes sous KDE Plasma : la Boîte à outils Dolphin intègre cet éditeur au clic droit "
                                   "de Dolphin, avec d'autres outils (images, vidéo, audio, assistant IA…).")
            boite_btn.clicked.connect(lambda: proposition_boite.proposer(self))
            second.addWidget(boite_btn)
        second.addStretch()
        lay.addLayout(second)

    def signaler(self):
        import signalement
        signalement.signaler(self.parent())

    def chercher_maj(self):
        import miseajour
        rep = miseajour.verifier(APP_VERSION, force=True)
        if rep is None:
            QMessageBox.information(self, "Mise à jour", "Vous avez la version la plus récente (ou la vérification est impossible : êtes-vous connecté à Internet ?).")
        else:
            proposer_mise_a_jour(self, rep[0])

    @staticmethod
    def guide_path():
        """Chemin du mode d'emploi (PDF) : à côté de l'installeur permanent, ou dans le dossier du programme."""
        here = os.path.dirname(os.path.abspath(__file__))
        dossiers = (os.path.expanduser("~/Logiciels/dolphin-scripts"), os.path.dirname(here), here,
                    os.path.join(os.path.dirname(here), "docs"))
        if os.environ.get("APPDIR_EDITEUR"):          # AppImage : c'est le mode d'emploi de l'éditeur, inclus dans le fichier, qui passe d'abord
            dossiers = (here,) + dossiers
        for d in dossiers:
            p = os.path.join(d, "Mode-d-emploi.pdf")
            if os.path.isfile(p):
                return p
        return None

    def open_guide(self):
        path = self.guide_path()
        if not path:
            QMessageBox.information(
                self, "Mode d'emploi",
                "Le mode d'emploi (Mode-d-emploi.pdf) est introuvable.\n\n"
                + ("Il est normalement fourni avec l'AppImage : téléchargez-la de nouveau pour le retrouver." if projet.APPIMAGE else
                   "Il se trouve normalement dans ~/Logiciels/dolphin-scripts/ : relancez install.sh pour le remettre en place."))
            return
        try:
            subprocess.Popen(["xdg-open", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError as exc:
            QMessageBox.warning(self, "Mode d'emploi", f"Impossible d'ouvrir le mode d'emploi : {exc}\n\nFichier : {path}")


# ─────────────────────────────────────────────────────────────────────
# Finitions (numéros, filigrane) et Sécurité (mot de passe, nettoyage) :
# les deux fenêtres des boutons du même nom. Le travail réel est dans le
# module pdf_finish.py ; ici, seulement l'interface et l'aperçu.
# ─────────────────────────────────────────────────────────────────────
class FinishDialog(QDialog):
    """Fenêtre « Finitions » : numérotation des pages et filigrane, avec un
    aperçu en direct. Résultat : self.numbering et self.watermark (None si le
    bloc est décoché)."""

    PREVIEW_W = 420

    def __init__(self, parent, numbering, watermark, pages, remove=False, anciens_numeros=False):
        """remove : retirer le filigrane déjà présent dans le document.
        anciens_numeros : le document a déjà des numéros posés par l'éditeur (une case propose de les retirer).
        pages : liste de (miniature, rotation, largeur en pt, hauteur en pt), une par
        page du PDF final, dans l'ordre (sert à l'aperçu ; image chargée à la demande)."""
        super().__init__(parent)
        self.setWindowTitle("Finitions du PDF")
        self._pages = pages
        self._total = len(pages)
        self.numbering = numbering
        self.watermark = watermark
        self.remove = remove
        num = numbering or pdf_finish.default_numbering()
        wm = watermark or pdf_finish.default_watermark()
        self._wm_color = QColor(wm["color"])

        root = QHBoxLayout(self)
        root.setSpacing(16)
        form = QVBoxLayout()
        form.setSpacing(10)
        root.addLayout(form, 1)

        # ---- numérotation ----
        self.num_group = QGroupBox("Numéroter les pages")
        self.num_group.setCheckable(True)
        self.num_group.setChecked(numbering is not None)
        grid = QGridLayout(self.num_group)
        self.num_pos = QComboBox()
        for key, label in pdf_finish.NUM_POSITIONS:
            self.num_pos.addItem(label, key)
        self.num_pos.setCurrentIndex(max(0, self.num_pos.findData(num["position"])))
        self.num_fmt = QComboBox()
        for key, example in pdf_finish.NUM_FORMATS:
            self.num_fmt.addItem(example, key)
        self.num_fmt.setCurrentIndex(max(0, self.num_fmt.findData(num["format"])))
        self.num_size = QSpinBox()
        self.num_size.setRange(6, 40)
        self.num_size.setSuffix(" pt")
        self.num_size.setValue(int(num["size"]))
        self.num_margin = QDoubleSpinBox()
        self.num_margin.setRange(0.0, 100.0)
        self.num_margin.setSingleStep(0.5)
        self.num_margin.setDecimals(1)
        self.num_margin.setSuffix(" mm")
        self.num_margin.setValue(float(num.get("margin_mm", pdf_finish.default_numbering()["margin_mm"])))
        set_tooltip(self.num_margin,
            "Distance entre le numéro et le bord de la page (en bas, ou en haut si la position est en haut).<br>"
            "Pour un numéro à gauche ou à droite, la même distance sert aussi pour le côté.")
        self.num_font = QComboBox()
        self.num_font.addItem("Police par défaut", "")
        for fam in QFontDatabase.families():
            self.num_font.addItem(fam, fam)
        self.num_font.setCurrentIndex(max(0, self.num_font.findData(num.get("font", ""))))
        self.num_font.setMaxVisibleItems(15)
        self.num_first = QSpinBox()
        self.num_first.setRange(1, max(1, self._total))
        self.num_first.setValue(min(int(num["first_page"]), max(1, self._total)))
        self.num_count = QCheckBox("Compter depuis la première page du document")
        self.num_count.setChecked(bool(num["count_from_first"]))
        set_tooltip(self.num_count,
            "Coché : la page 2 affiche « 2 » (la page de garde compte, sans numéro).<br>"
            "Décoché : la première page numérotée affiche « 1 ».")
        for row, (label, widget) in enumerate((
                ("Position", self.num_pos), ("Aspect", self.num_fmt),
                ("Police", self.num_font), ("Taille", self.num_size),
                ("Distance du bord", self.num_margin), ("À partir de la page", self.num_first))):
            grid.addWidget(QLabel(label), row, 0)
            grid.addWidget(widget, row, 1)
        grid.addWidget(self.num_count, 6, 0, 1, 2)
        form.addWidget(self.num_group)
        self.rm_numeros = QCheckBox("Retirer les numéros déjà posés sur ce document")
        self.rm_numeros.setChecked(anciens_numeros)
        self.rm_numeros.setVisible(anciens_numeros)
        set_tooltip(self.rm_numeros,
            "Ce document a déjà été numéroté avec l'éditeur. Coché : ces anciens numéros disparaissent, avec ou sans nouvelle "
            "numérotation. Décoché : les nouveaux numéros se posent par-dessus.<br>"
            "Une page retouchée après avoir été numérotée est devenue une image : son ancien numéro reste.")
        form.addWidget(self.rm_numeros)

        # ---- filigrane ----
        self.wm_group = QGroupBox("Filigrane")
        self.wm_group.setCheckable(True)
        self.wm_group.setChecked(watermark is not None)
        grid = QGridLayout(self.wm_group)
        self.wm_text = QLineEdit(wm["text"])
        self.wm_text.setPlaceholderText("Exemple : CONFIDENTIEL")
        self.wm_color_btn = QPushButton()
        self.wm_color_btn.setFixedWidth(60)
        self.wm_color_btn.clicked.connect(self._pick_color)
        self.wm_opacity = QSlider(Qt.Orientation.Horizontal)
        self.wm_opacity.setRange(5, 80)
        self.wm_opacity.setValue(int(wm["opacity"]))
        self.wm_opacity_label = QLabel()
        self.wm_angle = QComboBox()
        for key, label in pdf_finish.WM_ANGLES:
            self.wm_angle.addItem(label, key)
        self.wm_angle.setCurrentIndex(max(0, self.wm_angle.findData(wm["angle"])))
        self.wm_size = QComboBox()
        for key, label in pdf_finish.WM_SIZES:
            self.wm_size.addItem(label, key)
        self.wm_size.setCurrentIndex(max(0, self.wm_size.findData(wm["size"])))
        self.wm_all = QRadioButton("Toutes les pages")
        self.wm_some = QRadioButton("Seulement les pages :")
        self.wm_pages = QLineEdit(wm["pages"])
        self.wm_pages.setPlaceholderText("2-4, 7")
        set_tooltip(self.wm_pages,
            "Numéros tels qu'ils apparaissent dans « Ordre final ».<br>"
            "Exemple : <b>2-4, 7</b> = les pages 2, 3, 4 et 7.")
        (self.wm_some if wm["pages"].strip() else self.wm_all).setChecked(True)
        self.wm_error = QLabel()
        self.wm_error.setStyleSheet("color:#c62828;")
        self.wm_error.setWordWrap(True)
        grid.addWidget(QLabel("Texte"), 0, 0)
        grid.addWidget(self.wm_text, 0, 1, 1, 2)
        grid.addWidget(QLabel("Couleur"), 1, 0)
        grid.addWidget(self.wm_color_btn, 1, 1, alignment=Qt.AlignmentFlag.AlignLeft)
        grid.addWidget(QLabel("Visibilité"), 2, 0)
        grid.addWidget(self.wm_opacity, 2, 1)
        grid.addWidget(self.wm_opacity_label, 2, 2)
        grid.addWidget(QLabel("Sens"), 3, 0)
        grid.addWidget(self.wm_angle, 3, 1, 1, 2)
        grid.addWidget(QLabel("Taille"), 4, 0)
        grid.addWidget(self.wm_size, 4, 1, 1, 2)
        grid.addWidget(self.wm_all, 5, 0, 1, 3)
        grid.addWidget(self.wm_some, 6, 0)
        grid.addWidget(self.wm_pages, 6, 1, 1, 2)
        grid.addWidget(self.wm_error, 7, 0, 1, 3)
        form.addWidget(self.wm_group)

        # ---- retirer un filigrane déjà présent ----
        self.rm_group = QGroupBox("Retirer le filigrane déjà présent dans le document")
        self.rm_group.setCheckable(True)
        self.rm_group.setChecked(bool(remove))
        rm_lay = QVBoxLayout(self.rm_group)
        rm_note = QLabel(
            "Fonctionne quand le filigrane est resté un élément séparé du PDF (cas fréquent des "
            "« BROUILLON » ou « COPIE » ajoutés par un logiciel). S'il est incrusté dans l'image "
            "d'un scan, il ne peut pas être retiré proprement : rien n'est alors modifié, et le "
            "message de fin vous le dit. À réserver à vos propres documents.")
        rm_note.setWordWrap(True)
        rm_note.setObjectName("subheader")
        rm_lay.addWidget(rm_note)
        form.addWidget(self.rm_group)
        form.addStretch()

        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = QPushButton("Annuler")
        cancel.clicked.connect(self.reject)
        ok = QPushButton("Valider")
        ok.setObjectName("primary")
        ok.setDefault(True)
        ok.clicked.connect(self._validate)
        buttons.addWidget(cancel)
        buttons.addWidget(ok)
        form.addLayout(buttons)

        # ---- aperçu ----
        side = QVBoxLayout()
        root.addLayout(side)
        self.preview = QLabel()
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setFrameShape(QFrame.Shape.StyledPanel)
        self.preview.setStyleSheet("QLabel { background: palette(mid); }")      # fond plus foncé que la page : elle se détache
        self.preview.setMinimumSize(self.PREVIEW_W + 28, int(self.PREVIEW_W * 1.45) + 20)
        side.addWidget(self.preview)
        self.loupe_title = QLabel("Zoom sur le numéro")
        self.loupe = QLabel()
        self.loupe.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.loupe.setFrameShape(QFrame.Shape.StyledPanel)
        self.loupe.setFixedSize(self.PREVIEW_W + 28, 110)
        side.addWidget(self.loupe_title)
        side.addWidget(self.loupe)
        row = QHBoxLayout()
        row.addWidget(QLabel("Aperçu de la page"))
        self.pv_page = QSpinBox()
        self.pv_page.setRange(1, max(1, self._total))
        row.addWidget(self.pv_page)
        row.addWidget(QLabel(f"sur {self._total}"))
        row.addStretch()
        side.addLayout(row)
        side.addStretch()

        for signal in (self.num_group.toggled, self.wm_group.toggled, self.num_pos.currentIndexChanged,
                       self.num_fmt.currentIndexChanged, self.num_size.valueChanged,
                       self.num_font.currentIndexChanged, self.num_margin.valueChanged,
                       self.num_first.valueChanged, self.num_count.toggled, self.wm_text.textChanged,
                       self.wm_opacity.valueChanged, self.wm_angle.currentIndexChanged,
                       self.wm_size.currentIndexChanged, self.wm_all.toggled, self.wm_pages.textChanged,
                       self.pv_page.valueChanged):
            signal.connect(self._update_preview)
        self.wm_pages.textChanged.connect(lambda: self.wm_some.setChecked(True))
        self._paint_color_button()
        self._update_preview()

    # -- lecture des champs --
    def _read(self):
        """Réglages actuels : (numérotation ou None, filigrane ou None)."""
        numbering = None
        if self.num_group.isChecked():
            numbering = {"position": self.num_pos.currentData(), "format": self.num_fmt.currentData(),
                         "size": self.num_size.value(), "first_page": self.num_first.value(),
                         "font": self.num_font.currentData() or "", "margin_mm": self.num_margin.value(),
                         "count_from_first": self.num_count.isChecked()}
        watermark = None
        if self.wm_group.isChecked():
            watermark = {"text": self.wm_text.text(), "color": self._wm_color.name(),
                         "opacity": self.wm_opacity.value(), "angle": self.wm_angle.currentData(),
                         "size": self.wm_size.currentData(),
                         "pages": self.wm_pages.text() if self.wm_some.isChecked() else ""}
        return numbering, watermark

    def _pick_color(self):
        color = QColorDialog.getColor(self._wm_color, self, "Couleur du filigrane")
        if color.isValid():
            self._wm_color = color
            self._paint_color_button()
            self._update_preview()

    def _paint_color_button(self):
        self.wm_color_btn.setStyleSheet(f"background-color:{self._wm_color.name()};border:1px solid #888;")

    def _update_preview(self, *_):
        self.wm_opacity_label.setText(f"{self.wm_opacity.value()} %")
        if not self._pages:
            return
        numbering, watermark = self._read()
        index = self.pv_page.value() - 1
        thumb, rotation, w_pt, h_pt = self._pages[index]
        pix = QPixmap(thumb)
        if rotation:
            pix = pix.transformed(QTransform().rotate(rotation), Qt.TransformationMode.SmoothTransformation)
        scale = self.PREVIEW_W / w_pt
        shown = pix.scaled(self.PREVIEW_W, max(1, int(h_pt * scale)),
                           Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        wm_pages, err = (None, None)
        if watermark and watermark["text"].strip():
            wm_pages, err = pdf_finish.parse_page_ranges(watermark["pages"], self._total)
        self.wm_error.setText(err or "")
        painter = QPainter(shown)
        painter.scale(scale, scale)
        pdf_finish.draw_marks(painter, w_pt, h_pt, index + 1, self._total, numbering,
                              watermark if not err else None, wm_pages)
        painter.end()
        # cadre fin et ombre légère autour de la page, pour bien la distinguer du fond
        cadre = QPixmap(shown.width() + 10, shown.height() + 10)
        cadre.fill(Qt.GlobalColor.transparent)
        p2 = QPainter(cadre)
        p2.fillRect(5, 5, shown.width(), shown.height(), QColor(0, 0, 0, 70))
        p2.drawPixmap(0, 0, shown)
        p2.setPen(QPen(QColor("#555555"), 1))
        p2.drawRect(0, 0, shown.width() - 1, shown.height() - 1)
        p2.end()
        self.preview.setPixmap(cadre)
        self._update_loupe(pix, index, w_pt, h_pt, numbering)

    LOUPE_ZOOM = 2.6          # grossissement de la loupe par rapport à l'aperçu

    def _update_loupe(self, pix, index, w_pt, h_pt, numbering):
        """Petite fenêtre qui montre le numéro de page en gros (dans l'aperçu il ne fait que quelques pixels)."""
        visible = bool(numbering) and pdf_finish.number_text(numbering, index + 1, self._total) is not None
        self.loupe.setVisible(visible)
        self.loupe_title.setVisible(visible)
        if not visible:
            return
        k = self.LOUPE_ZOOM * self.PREVIEW_W / w_pt                      # pixels par point dans la loupe
        box = pdf_finish.number_box(numbering, w_pt, h_pt)
        largeur_pt = self.loupe.width() / k
        hauteur_pt = self.loupe.height() / k
        pos = numbering.get("position", "bc")
        ext = 8.0                                                        # points de fond gris visibles au-delà du bord de la page
        gauche = {"l": -ext, "c": (w_pt - largeur_pt) / 2, "r": w_pt - largeur_pt + ext}[pos[1]]
        haut = box.center().y() - hauteur_pt / 2
        # numéro proche d'un bord de la page : on cale la loupe sur ce bord pour que la distance soit visible
        if pos[0] == "b" and box.top() >= h_pt - hauteur_pt + ext:
            haut = h_pt - hauteur_pt + ext
        elif pos[0] == "t" and box.bottom() <= hauteur_pt - ext:
            haut = -ext
        haut = max(-ext, min(h_pt - hauteur_pt + ext, haut))
        img = QPixmap(self.loupe.width(), self.loupe.height())
        img.fill(self.palette().mid().color())                          # hors de la page : fond gris, comme l'aperçu
        p = QPainter(img)
        p.scale(k, k)
        p.translate(-gauche, -haut)
        p.fillRect(QRectF(0, 0, w_pt, h_pt), QColor("white"))
        p.drawPixmap(QRectF(0, 0, w_pt, h_pt), pix, QRectF(pix.rect()))
        pdf_finish.draw_marks(p, w_pt, h_pt, index + 1, self._total, numbering, None, None)
        p.end()
        self.loupe.setPixmap(img)

    def _validate(self):
        numbering, watermark = self._read()
        if watermark is not None:
            if not watermark["text"].strip():
                self.wm_error.setText("Écrivez le texte du filigrane (ou décochez le bloc).")
                return
            _pages, err = pdf_finish.parse_page_ranges(watermark["pages"], self._total)
            if err:
                self.wm_error.setText(err)
                return
        self.numbering, self.watermark = numbering, watermark
        self.remove = self.rm_group.isChecked()
        self.retirer_numeros = self.rm_numeros.isChecked()
        self.accept()


class SecurityDialog(QDialog):
    """Fenêtre « Sécurité » : mot de passe d'ouverture, interdictions, nettoyage
    des informations du document. Résultat : self.security (dictionnaire)."""

    def __init__(self, parent, security):
        super().__init__(parent)
        self.setWindowTitle("Sécurité du PDF")
        self.setMinimumWidth(460)
        self.security = security
        lay = QVBoxLayout(self)
        lay.setSpacing(10)

        # ---- mot de passe ----
        self.pw_group = QGroupBox("Protéger par un mot de passe")
        self.pw_group.setCheckable(True)
        self.pw_group.setChecked(bool(security["password"]))
        grid = QGridLayout(self.pw_group)
        self.pw1 = QLineEdit(security["password"])
        self.pw2 = QLineEdit(security["password"])
        for edit in (self.pw1, self.pw2):
            edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.pw_show = QCheckBox("Afficher le mot de passe")
        self.pw_show.toggled.connect(self._toggle_echo)
        self.lock_print = QCheckBox("Interdire l'impression")
        self.lock_copy = QCheckBox("Interdire la copie du texte")
        self.lock_edit = QCheckBox("Interdire la modification")
        self.lock_print.setChecked(bool(security["lock_print"]))
        self.lock_copy.setChecked(bool(security["lock_copy"]))
        self.lock_edit.setChecked(bool(security["lock_edit"]))
        grid.addWidget(QLabel("Mot de passe"), 0, 0)
        grid.addWidget(self.pw1, 0, 1)
        grid.addWidget(QLabel("Encore une fois"), 1, 0)
        grid.addWidget(self.pw2, 1, 1)
        grid.addWidget(self.pw_show, 2, 1)
        warn = QLabel("⚠ En cas d'oubli de ce mot de passe, le fichier ne pourra plus être rouvert, "
                      "par personne. Le mot de passe n'est enregistré nulle part : "
                      "ni dans le fichier, ni dans cet éditeur.")
        warn.setWordWrap(True)
        warn.setStyleSheet("color:#b26a00;")
        grid.addWidget(warn, 3, 0, 1, 2)
        grid.addWidget(self.lock_print, 4, 0, 1, 2)
        grid.addWidget(self.lock_copy, 5, 0, 1, 2)
        grid.addWidget(self.lock_edit, 6, 0, 1, 2)
        note = QLabel("Ces interdictions sont une protection légère : certains logiciels les ignorent. "
                      "Seul le mot de passe d'ouverture chiffre vraiment le fichier (AES 256 bits).")
        note.setWordWrap(True)
        note.setObjectName("subheader")
        grid.addWidget(note, 7, 0, 1, 2)
        lay.addWidget(self.pw_group)

        # ---- nettoyage des informations ----
        self.clean_group = QGroupBox("Nettoyer les informations du document")
        self.clean_group.setCheckable(True)
        self.clean_group.setChecked(bool(security["clean_info"]))
        inner = QVBoxLayout(self.clean_group)
        what = QLabel("Retire du fichier le titre, l'auteur, le nom du logiciel utilisé, les dates "
                      "de création et de modification, et les métadonnées étendues (XMP). "
                      "Le contenu des pages n'est pas modifié.")
        what.setWordWrap(True)
        inner.addWidget(what)
        lay.addWidget(self.clean_group)

        self.error = QLabel()
        self.error.setStyleSheet("color:#c62828;")
        self.error.setWordWrap(True)
        lay.addWidget(self.error)

        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = QPushButton("Annuler")
        cancel.clicked.connect(self.reject)
        ok = QPushButton("Valider")
        ok.setObjectName("primary")
        ok.setDefault(True)
        ok.clicked.connect(self._validate)
        buttons.addWidget(cancel)
        buttons.addWidget(ok)
        lay.addLayout(buttons)

    def _toggle_echo(self, shown):
        mode = QLineEdit.EchoMode.Normal if shown else QLineEdit.EchoMode.Password
        self.pw1.setEchoMode(mode)
        self.pw2.setEchoMode(mode)

    def _validate(self):
        password = ""
        if self.pw_group.isChecked():
            password = self.pw1.text()
            problem = pdf_finish.password_problem(password)
            if problem:
                self.error.setText(problem)
                return
            if password != self.pw2.text():
                self.error.setText("Les deux mots de passe ne sont pas identiques.")
                return
        locks = self.pw_group.isChecked()
        self.security = {
            "clean_info": self.clean_group.isChecked(), "password": password,
            "lock_print": locks and self.lock_print.isChecked(),
            "lock_copy": locks and self.lock_copy.isChecked(),
            "lock_edit": locks and self.lock_edit.isChecked()}
        self.accept()
