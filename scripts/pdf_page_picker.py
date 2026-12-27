#!/usr/bin/env python3
"""
Éditeur de PDF avancé (Boîte à outils Dolphin).

Fenêtre principale : toutes les pages en miniatures ; on coche celles à garder,
on les réordonne (glisser, clic droit, ▲/▼), on importe d'autres PDF, images ou
documents, on numérise au scanner, puis « Créer le PDF » assemble le résultat
(qpdf), avec en option la normalisation A4 et la compression (ghostscript).

Visionneuse (double-clic sur une page) : barre d'outils du haut et deux onglets à droite :
  - Barre d'outils : pivoter, redresser (angle fin et détection de l'inclinaison), miroir, filtres et
    luminosité/contraste (fenêtre qui reste ouverte), nettoyer et rogner, capture ou gommage d'une zone ;
  - Annoter  : surligneur, stylo, trait, flèche, rectangle, ovale, masquage (opacité réglable, sauf masquage) ;
  - Texte    : texte libre, coches, signatures (plusieurs, enregistrées), tampons (opacité réglable), et
    « Corriger le texte » (remplace un mot ou une ligne avec la police, la
    taille et la couleur d'origine).
Tout s'annule pas à pas (Ctrl+Z / Ctrl+Maj+Z) ; « Original » revient à la page de départ.

Utilisation :
  pdf_page_picker.py                      fenêtre vide (raccourci du Bureau)
  pdf_page_picker.py fichier.pdf          ouvre ce PDF
  pdf_page_picker.py f1 f2 ...            assemble plusieurs fichiers (clic droit)
  pdf_page_picker.py --recto-verso SORTIE.jpg stack|side trim|notrim IMG1 IMG2
                                          mode sans fenêtre (voir cli_recto_verso)

Outils externes : qpdf, poppler-utils (pdftoppm, pdfinfo, pdftotext, pdftohtml,
pdfimages), ghostscript, ImageMagick, et en option PyMuPDF, SANE (scanimage),
tesseract (OCR pour « Corriger le texte » sur un scan), LibreOffice (import de
documents), dnf/pkexec (installation d'une police manquante, Fedora seulement).

Plan (le code est réparti en modules du même dossier ; ce fichier en réimporte les noms) :
  pdf_ui.py        info-bulles, attente, appel en arrière-plan, boîtes de saisie, thème clair/sombre, styles, icônes
  pdf_fixtext.py   « Corriger le texte » : mots, polices et couleurs lus dans le PDF ou par OCR, choix et
                   installation de polices, fenêtre de correction
  pdf_render.py    rendu des pages (pdftoppm, ghostscript, PyMuPDF, pdfimages), résolution
  pdf_photo.py     reconnaître une photo (la netteté des documents n'y est pas cochée d'office)
  pdf_scanclean.py scanner, nettoyage des scans (plis, bords), détection du contenu, du sens et de l'inclinaison
  pdf_grid.py      cartes de la grille (PageCard) et liste « Ordre final » (OrderListWidget)
  pdf_annot.py     filtres d'image (ImageMagick), annotations (dessin), signatures enregistrées
  pdf_dialogs.py   fenêtres : signatures, masquage automatique, nettoyer et rogner, redresser, export, finitions…
  pdf_canvas.py    zone d'image de la visionneuse (ImageCanvas), protection des fenêtres
  pdf_viewer.py    la visionneuse (PageViewer)
  pdf_scan_ui.py   numérisation côté fenêtre (ScanMixin) et journal des scans (scan_log)
  pdf_calib_ui.py  étalonnage de l'imprimante côté fenêtre (CalibrationMixin)
  pdf_print_ui.py  impression côté fenêtre : volet, aperçu, page d'essai, envoi (PrintMixin)
Dans ce fichier :
  - À propos (AboutDialog)
  - Fenêtre principale (PdfPagePickerWindow) : grille, import, scanner, recto/verso, création du PDF
  - Mode sans fenêtre (cli_recto_verso) et point d'entrée (main)
"""
import sys
import os
import subprocess
import tempfile
import shutil
import math
import time
import datetime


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
        QApplication, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QWidget, QCheckBox, QListWidget, QFrame, QMessageBox, QProgressDialog, QFileDialog, QButtonGroup, QComboBox, QAbstractItemView, QToolButton, QSizePolicy, QSlider, QSplitter
    )
    from PyQt6.QtCore import Qt, QEventLoop, QTimer, QSize, QRectF
    from PyQt6.QtGui import QIcon, QImageReader, QPalette
    from PyQt6.QtGui import QFont, QFontMetricsF, QCursor
except ImportError:
    print("ERREUR: python3-pyqt6 n'est pas installé.", file=sys.stderr)
    print(__import__("projet").CONSEIL_PYQT, file=sys.stderr)
    sys.exit(2)
import dons
import nouveautes
import projet                # Boîte à outils ou éditeur seul (AppImage) : textes propres à chacun

# --- parties de l'éditeur déplacées dans des modules (code inchangé) ---
from pdf_ui import (
    tt, set_tooltip, pump_events, add_info_badge, ask_text, ask_int, Busy, THEME_MODES, load_theme_mode,
    save_theme_mode, apply_theme_mode, theme_colors, _CURRENT, refresh_current_style, current_style,
    tool_icon, APP_VERSION, erreur_ignoree
)
from pdf_render import _ARRET as _ARRET_RENDU
from pdf_render import detect_image_dpi, pdf_page_dpi, render_single_page_highres, lancer_preparation
from pdf_fixtext import erase_fill_color
from pdf_scanclean import (
    content_crop_geometry, load_orient_pref, load_edges_pref, save_edges_pref, load_straight_pref,
    save_straight_pref, save_orient_pref
)
from pdf_grid import (
    LONG_DOCUMENT, GrilleCartes,
    THUMB_W_MIN, THUMB_W_MAX, THUMB_W_DEFAULT, CARD_PAD, GRID_SPACING, ORDER_W_MIN, ORDER_W_MAX, load_order_side, load_order_width,
    save_order_side, save_order_width, load_thumb_width, save_thumb_width, GridRubberBand, PageCard, OrderListWidget
)
from pdf_canvas import _BlockInput, install_dialog_guard
from pdf_viewer import PageViewer
from pdf_scan_ui import ScanMixin
from pdf_calib_ui import CalibrationMixin
from pdf_print_ui import PrintMixin
from pdf_create import CreateMixin
from pdf_import import ImportMixin
from pdf_dialogs import AboutDialog, proposer_mise_a_jour






# Noms que les tests (et d'anciens scripts) prennent dans ce module : gardés ici même si ce fichier ne s'en sert plus
# depuis le découpage (ne pas les retirer sans adapter les tests).
import pdf_viewer, pdf_scan_ui, pdf_print_ui                  # noqa: F401,E401
from pdf_scanclean import SCAN_CANCEL_GRACE_MS
from pdf_annot import (
    FILTER_CHOICES, MARK_SHAPES, annot_font, annot_bounds, paint_annots, _orig_path, signature_thickness,
    load_signature, _save_signature_from_file, delete_signature, rename_signature
)
from pdf_scan_ui import scan_log
from pdf_dialogs import (
    CropPreview, AutoMaskDialog, StraightenDialog, GhostReviewDialog, SHORTCUT_SECTIONS, ShortcutsDialog,
    SignatureDialog
)
from PyQt6.QtPrintSupport import QPrintDialog
_NOMS_POUR_LES_TESTS = (pdf_viewer, pdf_scan_ui, pdf_print_ui, SCAN_CANCEL_GRACE_MS, FILTER_CHOICES, MARK_SHAPES, annot_font,
                        annot_bounds, paint_annots, _orig_path, signature_thickness, load_signature, _save_signature_from_file,
                        delete_signature, rename_signature, scan_log, CropPreview, AutoMaskDialog, StraightenDialog,
                        GhostReviewDialog, SHORTCUT_SECTIONS, ShortcutsDialog, SignatureDialog, QPrintDialog, erase_fill_color, QRectF)



try:                                                       # nom proposé pour un nouveau document, dans la langue choisie
    import i18n as _i18n
    NOM_DEFAUT = _i18n.tr("nouveau-document")
except ImportError:
    NOM_DEFAUT = "nouveau-document"

from pdf_numeros import NumerosMixin           # Éditeur : numéros de page déjà posés, numéros montrés dans la visionneuse
from pdf_lot import LotMixin                # Éditeur : traitements de plusieurs pages à la fois (nettoyer


from pdf_envoi import EnvoiMixin                # Éditeur : envoi du PDF par courriel et conversion en documen


from pdf_ordre import OrdreMixin                # Éditeur : liste « Ordre final » (sélection, déplacement des 


class _QuestionRelais(QMessageBox):
    """Question du démarrage qui ne se ferme pas d'elle-même quand on clique sur un bouton :
    elle reste affichée derrière la fenêtre suivante (voir PdfPagePickerWindow._relayer)."""
    def attendre(self):
        """Affiche la question et attend un clic (ou Échap, ou la croix de la fenêtre)."""
        self._boucle = QEventLoop()
        self.setEnabled(True)
        self.show()
        self._boucle.exec()
        self.setEnabled(False)          # inactive pendant les fenêtres suivantes

    def done(self, r):
        """Un bouton a été choisi : on rend la main sans fermer la fenêtre."""
        boucle = getattr(self, "_boucle", None)
        if boucle is not None and boucle.isRunning():
            boucle.exit()
        else:
            super().done(r)


class PdfPagePickerWindow(OrdreMixin, NumerosMixin, EnvoiMixin, LotMixin, ScanMixin, CalibrationMixin, PrintMixin, CreateMixin, ImportMixin, QDialog):
    """Fenêtre principale de l'éditeur.

    Données principales :
      - page_entries : {identifiant: page}, chaque page étant un dictionnaire
        {thumb_path, source_path, source_page (None pour une image), is_image,
        rotation, dpi éventuel} ; l'ordre de création = l'ordre d'origine ;
      - grid_order : ordre d'affichage de la grille, SEULE source d'ordre
        (« Ordre final » = les pages cochées de grid_order) ;
      - cards : {identifiant: PageCard} ; original_entries : état d'origine des
        pages retouchées (bouton « Original » / « Restaurer »)."""

    def __init__(self, pdf_path, initial_files=None):
        """pdf_path : PDF à ouvrir (None = document vide) ; initial_files : fichiers à assembler."""
        super().__init__()
        # Vraie fenêtre et non « boîte de dialogue » : Cinnamon et GNOME n'y mettent sinon que la croix (ni réduire, ni agrandir)
        self.setWindowFlags(Qt.WindowType.Window)
        self.setAcceptDrops(True)      # on peut déposer des fichiers (Dolphin…) dans la fenêtre : ils sont importés
        self.pdf_path = pdf_path
        self._relais = []              # fenêtres du démarrage gardées ouvertes (voir _relayer)
        # Fichiers à importer dès l'ouverture (lancement avec plusieurs
        # fichiers) : la fenêtre démarre alors à vide, puis les importe
        # tous dans l'ordre reçu.
        self.initial_files = list(initial_files or [])
        self.cards = {}
        # Pages dont le contenu a été modifié (rotation, recadrage/
        # capture de zone, luminosité-contraste) depuis la visionneuse
        # - jamais retiré automatiquement, contrairement au marquage
        # "déplacée" qui se recalcule à la volée depuis grid_order.
        self.modified_entries = set()
        # Vrai pendant un cochage/décochage en masse : on_page_toggled ne
        # rafraîchit alors rien, un seul rafraîchissement a lieu à la fin
        # (sinon N cases = N rafraîchissements x N miniatures rechargées).
        self._bulk_update = False
        self._scan_opts_cache = {}   # noms d'un scanner -> options lues (vitre, chargeur…), pour cette session
        self._icon_cache = {}   # thumb_path -> QIcon (petite icône d'"Ordre final")
        self._card_sizes = {}    # (miniature, rotation, A4) -> taille de page en points
        self._marked_icons = {}  # idem avec numéros / filigrane dessinés (clé : page, rang, réglages)
        # Pages ayant été la CIBLE directe d'un déplacement (glisser-
        # déposé, ou sélectionnée puis ▲/▼) - contrairement aux pages
        # simplement décalées d'un cran en conséquence (pour laisser
        # la place), qui elles ne doivent jamais être marquées comme
        # "déplacées".
        self.explicitly_moved = set()
        self.origin_path = None     # fichier PDF ouvert au départ (None : nouveau document, assemblage)
        self._auto_name = False     # nom « nouveau-document » laissé tel quel : le premier fichier ajouté le remplace
        self.last_output = None     # dernier PDF écrit par l'éditeur
        self._title_base = ""
        self.thumb_w = load_thumb_width()       # taille des miniatures de la grille
        self._drag = None                       # déplacement à la souris en cours
        # Ordre physique d'affichage dans la grille - persistant, ne
        # change JAMAIS au gré des cases cochées/décochées. Il n'est
        # modifié que par une action explicite de déplacement (▲/▼
        # dans "Ordre final"), et uniquement pour les deux cartes
        # concernées par cet échange - toutes les autres restent
        # strictement à leur place.
        self.grid_order = []
        # Chaque page (qu'elle vienne du PDF d'origine, d'un PDF importé,
        # ou d'une image) a un identifiant unique et son propre
        # dictionnaire d'infos : {thumb_path, source_path, source_page,
        # is_image}. source_page est None pour une image (elle occupe
        # toute la page à elle seule).
        self.page_entries = {}
        self.next_entry_id = 1
        self.grid = None
        self.repaired_cache = {}    # évite de réparer le même PDF source plusieurs fois
        self.repair_diagnostics = []  # pour pouvoir dire précisément ce qui s'est passé
        self.setWindowTitle(f"Éditeur de PDF avancé · version {APP_VERSION}")
        # jamais plus grande que la place libre à l'écran (petit écran, machine virtuelle, affichage agrandi)
        zone = self.screen().availableGeometry()
        libre = zone.size() - QSize(16, 48)              # bords et barre de titre
        self.setMinimumSize(QSize(1180, 760).boundedTo(libre))
        self.resize(QSize(1500, 880).boundedTo(libre))
        self.grid_scroll = None
        self._avance_grille = None   # très long document : fait avancer la barre pendant la pose des vignettes
        self.original_entries = {}   # état d'origine de chaque page retouchée (pour « Original »)
        self.order_view_mode = "thumbs"
        self._tool_buttons = []   # (bouton, nom d'icône, rôle de couleur)
        # Finitions / Sécurité (réglages du PDF final ; le mot de passe reste en mémoire seulement)
        self.finish_numbering = None
        self.finish_watermark = None
        self.finish_remove_wm = False       # retirer le filigrane déjà présent dans le document
        self._wm_removed = None             # résultat du dernier retrait (None : pas demandé)
        self.security = pdf_finish.default_security() if pdf_finish else {}
        self.finish_btn = None
        self.security_btn = None
        self.origin_was_protected = False   # le fichier ouvert demandait un mot de passe
        self.setStyleSheet(current_style())

    # Curseur « en cours de lancement » de KDE (Wayland) : seule la première fenêtre affichée reçoit le jeton de
    # lancement de Plasma. Une fenêtre qui s'ouvre ensuite alors qu'aucune fenêtre de l'éditeur n'est active
    # relance le curseur animé jusqu'à la fin de son délai. Les fenêtres du démarrage (question de départ,
    # préparation du PDF) servent donc de relais : elles restent ouvertes jusqu'à l'affichage de l'éditeur.
    def _relayer(self, fenetre):
        """Garde `fenetre` ouverte jusqu'à l'affichage de l'éditeur (ou la fin du démarrage)."""
        self._relais.append(fenetre)

    def _fermer_relais(self):
        """Ferme les fenêtres du démarrage gardées ouvertes."""
        while self._relais:
            fenetre = self._relais.pop()
            fenetre.hide()
            fenetre.deleteLater()

    def _afficher_editeur(self):
        """Affiche l'éditeur ; les fenêtres du démarrage se ferment juste après."""
        QTimer.singleShot(0, self._fermer_relais)
        self.exec()

    def _ask_start_choice(self):
        """Démarrage sans fichier : 'new', une liste de fichiers choisis, ou None (annulé).
        La question reste affichée derrière les fenêtres suivantes (relais, voir plus haut)."""
        box = _QuestionRelais(self)
        box.setWindowTitle("Éditeur de PDF avancé")
        box.setText("Que voulez-vous faire ?")
        b_open = box.addButton("Ouvrir un fichier existant…", QMessageBox.ButtonRole.AcceptRole)
        b_new = box.addButton("Nouveau document", QMessageBox.ButtonRole.ActionRole)
        b_cancel = box.addButton("Annuler", QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(b_open)
        box.setEscapeButton(b_cancel)
        self._relayer(box)
        while True:
            box.attendre()
            clicked = box.clickedButton()
            if clicked is b_new:
                return "new"
            if clicked is not b_open:
                return None
            files, _ = QFileDialog.getOpenFileNames(
                box, "Ouvrir un ou plusieurs fichiers", os.path.expanduser("~"),
                "PDF et images (*.pdf *.PDF *.png *.jpg *.jpeg *.tif *.tiff *.bmp *.webp);;Tous les fichiers (*)")
            if files:
                return files            # annulé dans l'explorateur : retour à la question

    def load_and_show(self):
        """Prépare les pages (réparation et miniatures), construit la fenêtre et l'affiche.
        Gère aussi les deux autres départs : assemblage de plusieurs fichiers, et document vide."""
        try:
            self._preparer_et_afficher()
        finally:
            self._fermer_relais()

    def _preparer_et_afficher(self):
        """Corps de load_and_show."""
        self.work_dir_obj = tempfile.TemporaryDirectory()
        work_dir = self.work_dir_obj.name
        install_dialog_guard(self)

        if self.initial_files:
            # Assemblage de plusieurs fichiers : grille vide + import de
            # tous les fichiers dans l'ordre reçu. Le PDF final est
            # proposé à côté du premier fichier, sous le nom "assemblage".
            first_dir = os.path.dirname(os.path.abspath(self.initial_files[0]))
            self.pdf_path = os.path.join(first_dir, "assemblage.pdf")
            self.build_ui()
            self._title_base = f"Assemblage de {len(self.initial_files)} fichiers"
            self.refresh_title()
            files = self.initial_files
            def _import_then_select():
                self.import_paths(files)
                self.select_all_pages()   # tout est coché : prêt à créer le PDF
                self.mark_saved()
            QTimer.singleShot(0, _import_then_select)
            self._afficher_editeur()
            return

        if self.pdf_path is None:
            # Lancé sans fichier de départ (ex: raccourci bureau) : on propose d'ouvrir un fichier
            # existant ou de partir d'une grille vide (comme le bouton « Nouveau »).
            choice = self._ask_start_choice()
            if choice is None:
                return          # « Annuler » au démarrage : on ne crée rien, l'éditeur se ferme
            if choice == "new":
                name, ok = ask_text(self._relais[-1] if self._relais else self, "Nouveau document", "Nom du document :", text=NOM_DEFAUT)
                if not ok:
                    return
                name = name.strip().removesuffix(".pdf").replace("/", "-") or NOM_DEFAUT
                self.pdf_path = os.path.expanduser(f"~/{name}.pdf")
                self._auto_name = (name == NOM_DEFAUT)
                self.build_ui()
                self.mark_saved()
                self._afficher_editeur()
                return
            files = choice
            if len(files) == 1 and files[0].lower().endswith(".pdf"):
                self.pdf_path = files[0]        # un seul PDF : exactement comme « Ouvrir avec » (vrai nom, écrasement proposé)
            else:
                self.initial_files = files      # plusieurs fichiers ou images : assemblage
                first_dir = os.path.dirname(os.path.abspath(files[0]))
                self.pdf_path = os.path.join(first_dir, "assemblage.pdf")
                self.build_ui()
                self._title_base = f"Assemblage de {len(files)} fichiers"
                self.refresh_title()
                def _import_then_select():
                    self.import_paths(files)
                    self.select_all_pages()
                    self.mark_saved()
                QTimer.singleShot(0, _import_then_select)
                self._afficher_editeur()
                return

        progress = QProgressDialog("Vérification et préparation du PDF...", None, 0, 0, self)
        progress.setWindowTitle("Éditeur de PDF avancé")
        progress.setWindowModality(Qt.WindowModality.NonModal)
        progress.setCancelButton(None)
        progress.setMinimumDuration(0)
        progress.show()
        self._relayer(progress)
        # Force plusieurs passages de la boucle d'événements pour que
        # la fenêtre soit vraiment dessinée à l'écran avant de lancer
        # le traitement potentiellement long qui suit (jusqu'à 5
        # tentatives différentes sur des PDF difficiles) - sans ça,
        # la fenêtre peut ne jamais s'afficher si le traitement
        # bloquant démarre trop vite après le show().
        pump_events(200)

        # Répare le PDF avant même de générer les miniatures, et
        # vérifie que le résultat est effectivement exploitable
        # (pas juste qu'un outil de réparation a annoncé un succès) :
        # certains PDF (notamment issus de scans) ont une structure ou
        # des données internes un peu abîmées qui font échouer
        # silencieusement le rendu de certaines pages (miniatures
        # blanches) sans ça. Sur un fichier difficile, plusieurs
        # tentatives successives sont faites, ce qui peut prendre
        # quelques secondes.
        progress.setLabelText(
            "Génération des aperçus de pages...\n"
            "(peut prendre quelques secondes sur un PDF difficile)"
        )
        pump_events(100)

        def page_tick(faites, total):
            """Avance la barre page par page pendant le rendu et laisse la fenêtre répondre."""
            if total:
                progress.setMaximum(total)
                progress.setLabelText(f"Génération des aperçus de pages...\n\nPage {min(faites, total)} sur {total}")
                progress.setValue(min(faites, total - 1))      # jamais le maximum : la fenêtre se fermerait d'elle-même
            pump_events(1)
        repaired_source, images, mismatch = self.render_pages_robust(self.pdf_path, work_dir, tick=page_tick)
        if len(images) > LONG_DOCUMENT:
            progress.setLabelText(f"Affichage des {len(images)} pages...\nMerci de patienter.")
            progress.setValue(0)
            pump_events(50)
            self._avance_grille = lambda n: (progress.setValue(min(n, len(images) - 1)), pump_events(1))
        # La fenêtre de préparation reste ouverte jusqu'à l'affichage de l'éditeur (relais, voir _relayer) ;
        # en cas d'erreur, elle est fermée avant le message.

        if not images and getattr(self, "_protected_refused", False):
            progress.close()
            self.reject()          # mot de passe refusé : message déjà donné, on referme sans bruit
            return
        if not images:
            progress.close()
            QMessageBox.critical(
                self, "Erreur",
                "Impossible de générer les aperçus de pages.\n"
                "Vérifiez que poppler-utils est bien installé."
            )
            self.reject()
            return

        if mismatch:
            progress.close()
            expected, got = mismatch
            QMessageBox.critical(
                self, "Nombre de pages incohérent",
                f"Malgré plusieurs tentatives de réparation, {got} page(s) "
                f"ont été obtenues au lieu des {expected} attendues pour "
                f"ce PDF.\n\nPour éviter d'ouvrir un document avec des "
                f"pages manquantes ou mal associées, l'ouverture est "
                f"annulée.\n\nDétail des tentatives :\n"
                + "\n".join(self.repair_diagnostics)
            )
            self.reject()
            return

        for i, thumb_path in enumerate(images):
            entry_id = self.next_entry_id
            self.next_entry_id += 1
            self.page_entries[entry_id] = {
                "thumb_path": thumb_path,
                "source_path": repaired_source,
                "source_page": i + 1,
                "is_image": False,
                "rotation": 0,
            }

        self.origin_path = os.path.abspath(self.pdf_path)
        self.build_ui()
        self.mark_saved()
        self._afficher_editeur()

    def _tool_button(self, text, icon_name, slot, tooltip, role="tool", width=84):
        """Bouton de barre d'outils : icône au-dessus, texte dessous."""
        btn = QToolButton()
        btn.setObjectName({"tool": "tool", "danger": "toolDanger", "primary": "toolPrimary"}[role])
        btn.setText(text)
        btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        btn.setIconSize(QSize(28, 28))
        # largeur ajustée au texte (la barre doit tenir sur un écran de 1440 px)
        lines = text.split("\n")
        text_w = max(QFontMetricsF(btn.font()).horizontalAdvance(t) for t in lines)
        btn.setMinimumSize(min(width, max(48, int(text_w) + 14)), 64 + 14 * (len(lines) - 1))
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        set_tooltip(btn, tooltip)
        btn.clicked.connect(slot)
        self._tool_buttons.append((btn, icon_name, role))
        return btn

    @staticmethod
    def _separator():
        """Petit trait vertical entre deux groupes de boutons."""
        sep = QFrame()
        sep.setObjectName("toolSep")
        sep.setFixedWidth(1)
        sep.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        return sep

    def refresh_tool_icons(self):
        """(Re)dessine les icônes aux couleurs du thème courant."""
        colors = _CURRENT["colors"] or theme_colors(self.palette())
        for btn, icon_name, role in self._tool_buttons:
            color = {"tool": colors["fg"], "danger": colors["danger"],
                     "primary": colors["accent_fg"]}[role]
            btn.setIcon(tool_icon(icon_name, color))

    @staticmethod
    def _scrollable_toolbar(toolbar):
        """Enveloppe la barre d'outils : si la fenêtre est plus étroite que la
        barre, une petite barre de défilement apparaît au lieu d'écraser
        les boutons les uns sur les autres."""
        area = QScrollArea()
        area.setObjectName("toolbarScroll")
        area.setWidget(toolbar)
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.Shape.NoFrame)
        area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        area.setStyleSheet("QScrollArea#toolbarScroll { background: transparent; border: none; }"
                           "QScrollArea#toolbarScroll > QWidget { background: transparent; }")
        def adjust(*_):
            bar = area.horizontalScrollBar()
            area.setFixedHeight(toolbar.sizeHint().height() + (bar.sizeHint().height() + 2 if bar.maximum() > 0 else 0))
        area.horizontalScrollBar().rangeChanged.connect(adjust)
        adjust()
        QTimer.singleShot(0, adjust)          # une fois le style appliqué : les cases et boutons sont alors un peu plus hauts
        return area

    def build_ui(self):
        """Construit la fenêtre : barre d'outils, grille des pages, « Ordre final », barre d'état, raccourcis."""
        layout = QVBoxLayout()
        layout.setContentsMargins(14, 12, 14, 10)
        layout.setSpacing(10)

        main_row = self._construire_barre_outils(layout)

        self._construire_grille()

        self._construire_ordre_final(layout, main_row)

        self._construire_barre_etat(layout)

        self._construire_raccourcis()
        self._title_timer = QTimer(self)
        self._title_timer.setInterval(500)
        self._title_timer.timeout.connect(self.refresh_title)
        self._title_timer.start()

        self._main_layout = layout
        self.setLayout(layout)
        self.refresh_tool_icons()
        self.update_status()
        QTimer.singleShot(0, self.update_grid_columns)

    def _construire_barre_outils(self, layout):
        """Barre d'outils : icône au-dessus du texte, par familles."""
        # ---- Barre d'outils : icône au-dessus du texte, par familles ----
        toolbar = QFrame()
        toolbar.setObjectName("toolbar")
        # Deux lignes : outils de page en haut ; options, finitions et actions finales en bas
        # (la ligne du bas laisse de la place pour de futurs boutons).
        tb_outer = QVBoxLayout(toolbar)
        tb_outer.setContentsMargins(4, 4, 4, 4)
        tb_outer.setSpacing(2)
        tb = QHBoxLayout()
        tb.setSpacing(2)
        tb2 = QHBoxLayout()
        tb2.setSpacing(2)
        tb_outer.addLayout(tb)
        tb_outer.addLayout(tb2)

        tb.addWidget(self._tool_button(
            "Fermer le\ndocument", "close", self.close_document,
            "Ferme ce document sans quitter l'éditeur (Ctrl+W) : la grille se vide, prête pour un nouveau document. "
            "Demande confirmation seulement si le travail n'a pas été enregistré."))
        tb.addWidget(self._tool_button(
            "Ajouter\ndes pages", "add", self.import_files,
            "Ajoute les pages d'un autre fichier (PDF, image, document docx, odt, txt…) à la suite du document "
            "ouvert.<br>Pour travailler sur un autre document seul, fermez d'abord celui-ci."))
        tb.addSpacing(2)
        tb.addWidget(self._separator())
        tb.addSpacing(2)
        tb.addWidget(self._tool_button(
            "Scanner", "scan", self.quick_scan,
            "Numérise immédiatement avec le profil sélectionné juste à "
            "côté et le dernier scanner utilisé - aucune fenêtre, "
            "idéal pour numériser plusieurs pages à la suite.<br>"
            "Choisissez \"Personnalisé...\" dans le menu pour changer de "
            "scanner ou ajuster manuellement le mode/la résolution."))

        self.scan_profile_combo = QComboBox()
        set_tooltip(self.scan_profile_combo,
            "Profil utilisé par le bouton Scanner - le changer ne lance "
            "rien, ça définit juste les réglages du prochain scan."
        )
        self.scan_profile_combo.addItem("Texte rapide (150 ppp, N&B)", ("Gray", 150))
        self.scan_profile_combo.addItem("Texte net (300 ppp, N&B)", ("Gray", 300))
        self.scan_profile_combo.addItem("Couleur (300 ppp)", ("Color", 300))
        self.scan_profile_combo.addItem("Photo (600 ppp)", ("Color", 600))
        self.scan_profile_combo.addItem("Personnalisé...", None)
        self.reload_scan_profiles()
        self.scan_profile_combo.setCurrentIndex(2)  # Couleur 300 ppp par défaut
        self.scan_profile_combo.setMinimumWidth(148)
        self._scan_prev_index = self.scan_profile_combo.currentIndex()
        self._scan_custom = None          # réglages « Personnalisé... » gardés tant que ce choix reste sélectionné
        self.scan_profile_combo.activated.connect(self._on_scan_profile_chosen)
        tb.addWidget(self.scan_profile_combo, alignment=Qt.AlignmentFlag.AlignVCenter)

        tb.addSpacing(2)
        tb.addWidget(self._separator())
        tb.addSpacing(2)

        tb.addWidget(self._tool_button(
            "Visionneuse", "view", self.open_viewer_from_toolbar,
            "Ouvre la visionneuse sur la page choisie d'un clic dans la grille "
            "ou dans « Ordre final » (à défaut, la première page cochée) : voir en grand, "
            "pivoter, rogner à la main, luminosité/contraste, imprimer. "
            "On peut aussi double-cliquer directement sur une vignette.",
            width=92))
        sharp_tip = (
            "<b>Nettoyer et rogner</b> : améliore d'un coup les pages <b>scannées</b> cochées. Une fenêtre vous laisse "
            "combiner : la <b>netteté</b> (papier blanc, texte plus net, en niveaux de gris ou en couleur), l'<b>effacement des bandes "
            "du scan</b> (repeintes, taille inchangée), le <b>rognage des bords du scan</b>, le <b>rognage du blanc</b> autour du contenu et une "
            "<b>marge fixe</b> en millimètres, avec un aperçu avant / après.<br>"
            "Les pages numériques (vrai texte, tableaux, couleurs) sont "
            "<b>laissées intactes</b> : leur texte reste sélectionnable.<br>"
            "<b>Couleurs</b> : la case « choix automatique » de la fenêtre décide seule (une page à logo ou tampon en couleur reste en "
            "couleur, une lettre en noir et blanc passe en gris) ; décochée, tout passe en gris.<br>"
            "Retour possible avec « Restaurer » (ou « Original » dans la visionneuse).")
        sharp_btn = self._tool_button(
            "Nettoyer\net rogner", "magic", self.auto_enhance_checked, sharp_tip, width=104)
        add_info_badge(sharp_btn, sharp_tip)
        tb.addWidget(sharp_btn)
        paper_tip = (
            "<b>Fond et transparence</b> : sur les pages <b>scannées</b> cochées, atténue le verso qui se voit à travers la "
            "feuille et harmonise la <b>couleur du papier</b> (par exemple quand quelques feuilles ont une autre teinte que "
            "les autres, ou pour passer le fond en blanc). Un aperçu avant / après permet de parcourir les pages ; rien n'est "
            "changé sans votre accord.<br>Retour possible avec « Restaurer ».")
        tb.addWidget(self._tool_button("Fond et\ntransparence", "paper", self.review_paper_checked, paper_tip, width=104))
        tb.addWidget(self._tool_button(
            "Restaurer", "revert", self.restore_checked_originals,
            "Remet les pages cochées dans leur état d'origine : annule "
            "« Nettoyer et rogner », les filtres, la rotation et les annotations "
            "faites avec la visionneuse.", width=84))
        tb.addWidget(self._tool_button(
            "Recto/verso", "merge", self.combine_pages,
            "Fusionne 2 pages scannées séparément (recto et verso) en "
            "une seule page.<br>Cochez exactement 2 pages avant de "
            "cliquer : la 1ère dans l'ordre affiché devient le recto, "
            "la 2ème le verso. Les 2 originaux disparaissent, remplacés par la "
            "page combinée.", width=96))
        tb.addWidget(self._tool_button(
            "Tout sélectionner", "all", self.select_all_pages,
            "Coche toutes les pages de la grille d'un coup. (Ctrl+A)", width=118))
        tb.addWidget(self._tool_button(
            "Tout désélectionner", "none", self.deselect_all_pages,
            "Décochez toutes les pages de la grille d'un coup. (Ctrl+Maj+A)", width=132))
        tb.addWidget(self._tool_button(
            "Supprimer", "del", self.delete_selected_pages,
            "Retire définitivement les pages actuellement cochées de " 
            "la grille (pas juste de l'ordre final) - utile pour "
            "faire le tri après l'import d'un document avec beaucoup "
            "de pages. (Touche Suppr)", role="danger", width=84))
        tb.addStretch()

        tb = tb2        # ligne du bas : tout ce qui suit

        options = QVBoxLayout()
        options.setSpacing(6)
        self.normalize_checkbox = QCheckBox("Normaliser en A4")
        set_tooltip(self.normalize_checkbox,
            "Met TOUTES les pages au format A4 exact (595 x 842 pt) : "
            "une page portrait donne une feuille A4 portrait, une page "
            "paysage une feuille A4 paysage (l'orientation est conservée). "
            "Le contenu est mis à l'échelle sans déformation et centré. "
            "Pratique quand une page importée (souvent une photo sans "
            "information de résolution fiable) a une taille très "
            "différente des autres. Décochez si vous voulez garder "
            "volontairement des pages dans un format différent (reçu, "
            "ticket, grand format...)."
        )
        self.compress_checkbox = QCheckBox("Compresser")
        set_tooltip(self.compress_checkbox,
            "Réduit la taille du fichier final (images rééchantillonnées via "
            "ghostscript) ; choisissez le niveau dans la liste à côté.<br>"
            "Surtout utile pour des scans ou un lot de pages en haute résolution.<br>"
            "Le PDF obtenu reste un fichier standard, qui s'ouvre "
            "normalement au double-clic - juste plus léger."
        )
        self.compress_level_combo = QComboBox()
        self.compress_level_combo.setMinimumWidth(96)
        levels = pdf_compress.LEVEL_ORDER if pdf_compress else ["moyenne"]
        for key in levels:
            label = pdf_compress.LEVELS[key][2] if pdf_compress else "Moyenne"
            self.compress_level_combo.addItem(label, key)
            if pdf_compress:
                self.compress_level_combo.setItemData(
                    self.compress_level_combo.count() - 1,
                    tt(f"<b>{label}</b> : {pdf_compress.LEVEL_DESCRIPTIONS[key]}"),
                    Qt.ItemDataRole.ToolTipRole)
        self.compress_level_combo.setCurrentIndex(max(0, levels.index("moyenne")))
        self.compress_level_combo.setEnabled(False)
        set_tooltip(self.compress_level_combo,
            "Niveau de compression des images (le texte n'est pas touché) :<br>"
            "<b>Légère</b> : 300 ppp, perte invisible, gain modeste.<br>"
            "<b>Moyenne</b> : 200 ppp, texte et écriture restent nets.<br>"
            "<b>Forte</b> : 150 ppp, lisible, moins fin en zoom.<br>"
            "<b>Maximale</b> : 100 ppp, très léger, flou en zoom (envoi par mail).<br>"
            "Le gain réel dépend du document ; la taille avant/après est "
            "affichée à la fin, et le PDF n'est remplacé que s'il est plus petit.")
        self.compress_checkbox.toggled.connect(self.compress_level_combo.setEnabled)
        compress_row = QHBoxLayout()
        compress_row.setSpacing(6)
        compress_row.addWidget(self.compress_checkbox)
        compress_row.addWidget(self.compress_level_combo)
        self.auto_orient_checkbox = QCheckBox("Orientation automatique des scans")
        self.auto_orient_checkbox.setChecked(load_orient_pref())
        set_tooltip(self.auto_orient_checkbox,
            "Quand vous numérisez une page ou que vous ajoutez une image ou un PDF scanné, l'éditeur lit le "
            "texte et remet droite la page qui est à l'envers ou couchée (feuille passée dans le mauvais "
            "sens). La détection se fait en arrière-plan, sans perte de qualité.<br>"
            "Une page sans assez de texte, ou dont le sens reste incertain, n'est <b>jamais touchée</b>. "
            "Les PDF qui contiennent déjà du vrai texte ne sont pas concernés.<br>"
            "Si une page est mal redressée : « Pivoter » dans la visionneuse, ou « Restaurer ».")
        self.auto_orient_checkbox.toggled.connect(save_orient_pref)
        self.auto_edges_checkbox = QCheckBox("Nettoyage automatique des bords des scans")
        self.auto_edges_checkbox.setChecked(load_edges_pref())
        set_tooltip(self.auto_edges_checkbox,
            "Quand vous numérisez une page, l'éditeur cherche les bandes noires ou grises et les traits que le "
            "scanner laisse sur les bords, et les retire.<br>"
            "Une page propre n'est <b>pas touchée</b>, et rien n'est rogné en plus de la bande détectée. "
            "Une page sombre ou une photo n'est jamais touchée. À décocher si vous numérisez surtout des photos.<br>"
            "Pour revenir en arrière : « Restaurer ».")
        self.auto_edges_checkbox.toggled.connect(save_edges_pref)
        self.auto_straight_checkbox = QCheckBox("Redressement automatique des scans")
        self.auto_straight_checkbox.setChecked(load_straight_pref())
        set_tooltip(self.auto_straight_checkbox,
            "Quand vous numérisez, l'éditeur mesure l'inclinaison des lignes de texte de chaque page et la "
            "redresse (de quelques degrés au plus). Utile avec le <b>chargeur</b>, où les feuilles passent "
            "souvent de travers : la case se coche toute seule à la première numérisation avec le chargeur.<br>"
            "Sur la vitre, elle reste décochée tant que vous ne la cochez pas.<br>"
            "Une page sans assez de texte (photo, page presque vide) ou déjà droite n'est <b>pas touchée</b>. "
            "Pour revenir en arrière : « Restaurer ».")
        self.auto_straight_checkbox.toggled.connect(save_straight_pref)
        options.addWidget(self.normalize_checkbox)
        options.addLayout(compress_row)
        options.addWidget(self.auto_orient_checkbox)
        options.addWidget(self.auto_edges_checkbox)
        options.addWidget(self.auto_straight_checkbox)
        tb.addLayout(options)

        if pdf_finish is not None:
            tb.addSpacing(2)
            tb.addWidget(self._separator())
            tb.addSpacing(2)
            # créés avec le texte le plus long pour réserver la largeur, puis remis au texte court
            self.finish_btn = self._tool_button(
                "Finitions (2)", "finish", self.open_finish_dialog,
                "<b>Finitions</b> : numéroter les pages et/ou ajouter un filigrane "
                "(par exemple « CONFIDENTIEL »), avec un aperçu en direct.<br>"
                "S'applique au PDF créé, enregistré ou imprimé. Rien n'est modifié "
                "dans vos pages ici : vous pouvez changer d'avis jusqu'à la création.",
                width=96)
            self.finish_btn.setEnabled(False)
            self.security_btn = self._tool_button(
                "Sécurité (2)", "lock", self.open_security_dialog,
                "<b>Sécurité</b> : mot de passe pour ouvrir le PDF, interdire "
                "l'impression / la copie / la modification, et nettoyer les "
                "informations cachées du document (auteur, logiciel, dates).<br>"
                "S'applique au PDF créé ou enregistré (pas à l'impression).",
                width=96)
            tb.addWidget(self.finish_btn)
            tb.addWidget(self.security_btn)
            self._refresh_finish_buttons()
        if pdf_forms_ui is not None:
            self.form_btn = self._tool_button(
                "Formulaire", "form", self.open_form_dialog,
                "<b>Formulaire</b> : remplir un cerfa ou tout autre formulaire PDF.<br>"
                "Avec champs prévus (cases, texte…) : vous cliquez et vous écrivez dedans.<br>"
                "Sans champs : vous ajoutez du texte et des croix où vous voulez.<br>"
                "Le résultat est enregistré dans un nouveau fichier (l'original n'est pas touché).",
                width=96)
            tb.addWidget(self.form_btn)

        tb.addStretch()

        self.create_btn = self._tool_button(
            "Créer le PDF", "pdf", self.create_pdf,
            "Génère le PDF final avec uniquement les pages de la liste "
            "\"Ordre final\", dans l'ordre affiché.<br>Demande où "
            "enregistrer le fichier.", role="primary", width=124)
        self.create_btn.setEnabled(False)
        self.save_btn = self._tool_button(
            "Enregistrer", "save", self.save_pdf,
            "Enregistre tout de suite dans le dernier PDF créé "
            "(Ctrl+S), sans rien demander.<br>Avant le premier "
            "enregistrement, demande où enregistrer.", role="tool", width=96)
        self.save_btn.setEnabled(False)
        self.print_btn = self._tool_button(
            "Imprimer", "print", self.print_final,
            "Imprime les pages de la liste \"Ordre final\", dans l'ordre "
            "affiché (Ctrl+P).<br>Ne crée aucun fichier.", role="tool", width=84)
        self.print_btn.setEnabled(False)
        self.odt_btn = self._tool_button(
            "En ODT", "odt", self.export_odt,
            "<b>En ODT</b> : convertit les pages cochées de la liste \"Ordre final\" en document "
            "LibreOffice modifiable.<br>Pour un scan, la reconnaissance de texte (OCR) se fait d'abord. "
            "Le fichier .odt est créé à côté du PDF, avec le même nom.<br>Le PDF n'est pas modifié.",
            role="tool", width=84)
        self.odt_btn.setEnabled(False)
        self.mail_btn = self._tool_button(
            "Courriel", "mail", self.send_by_mail,
            "<b>Courriel</b> : prépare un message dans votre logiciel de messagerie par défaut, avec les pages cochées de "
            "\"Ordre final\" en pièce jointe (un PDF, dans l'ordre affiché).<br>Au-delà de 5 Mo, propose de compresser d'abord.<br>Il ne reste qu'à choisir le destinataire "
            "et à envoyer. Rien n'est envoyé tout seul ; aucun fichier n'est créé à côté de l'original.", role="tool", width=84)
        self.mail_btn.setEnabled(False)
        tb.addWidget(self.print_btn)
        tb.addWidget(self.mail_btn)
        tb.addWidget(self.odt_btn)
        tb.addWidget(self.save_btn)
        tb.addWidget(self.create_btn)
        layout.addWidget(self._scrollable_toolbar(toolbar))

        main_row = QHBoxLayout()
        main_row.setSpacing(14)
        return main_row

    def _construire_grille(self):
        """Grille des pages (colonne de gauche)."""
        # ---- Grille des pages (colonne gauche) ----
        left_col = QVBoxLayout()
        left_col.setSpacing(4)

        self._title_base = os.path.basename(self.pdf_path)
        self.header_label = QLabel(f"📄 {self._title_base}")
        self.header_label.setObjectName("header")
        left_col.addWidget(self.header_label)

        self.subheader = QLabel(
            f"{len(self.page_entries)} page(s) — cochez les pages à garder. "
            f"Pour changer l'ordre : glissez une page à sa nouvelle place "
            f"(clic droit : début / fin / position). "
            f"Maj + clic : cochez une série de pages. Suppr : supprime les pages cochées."
        )
        self.subheader.setObjectName("subheader")
        self.subheader.setWordWrap(True)
        left_col.addWidget(self.subheader)

        size_row = QHBoxLayout()
        size_row.setSpacing(8)
        size_label = QLabel("Taille des pages :")
        size_label.setObjectName("subheader")
        size_row.addWidget(size_label)
        self.size_slider = QSlider(Qt.Orientation.Horizontal)
        self.size_slider.setRange(THUMB_W_MIN, THUMB_W_MAX)
        self.size_slider.setSingleStep(10)
        self.size_slider.setPageStep(30)
        self.size_slider.setValue(self.thumb_w)
        self.size_slider.setFixedWidth(220)
        set_tooltip(self.size_slider,
            "Agrandit ou réduit les pages de la grille (Ctrl + molette "
            "dans la grille fait la même chose). Le réglage est mémorisé."
        )
        self.size_slider.valueChanged.connect(self.on_size_slider)
        size_row.addWidget(self.size_slider)
        self.size_pct = QLabel()
        self.size_pct.setMinimumWidth(46)
        self.size_pct.setObjectName("subheader")
        size_row.addWidget(self.size_pct)
        self.show_size_pct(self.thumb_w)
        size_row.addSpacing(16)
        self.btn_reset_order = QPushButton("↺ Ordre d'origine")
        self.btn_reset_order.setObjectName("utilityButton")
        self.btn_reset_order.setCursor(Qt.CursorShape.PointingHandCursor)
        set_tooltip(self.btn_reset_order,
            "Remet toutes les pages dans l'ordre où elles étaient au départ "
            "(annule tous les déplacements). Les cases cochées et les "
            "retouches ne changent pas."
        )
        self.btn_reset_order.clicked.connect(self.reset_order)
        self.btn_reset_order.setEnabled(False)
        size_row.addWidget(self.btn_reset_order)
        self.size_timer = QTimer(self)
        self.size_timer.setSingleShot(True)
        self.size_timer.setInterval(180)
        self.size_timer.timeout.connect(self.apply_thumb_size)
        size_row.addStretch()
        left_col.addLayout(size_row)

        scroll = QScrollArea()
        scroll.setObjectName("gridScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        grid_container = self.grid = GrilleCartes()
        grid_container.setObjectName("gridContainer")
        self.grid_columns = 4
        self.grid_scroll = scroll

        for rang, (entry_id, entry) in enumerate(self.page_entries.items()):
            self.add_card_to_grid(entry_id, entry["thumb_path"], placer=False)
            if rang == 0:
                self.grid.mesurer(self.cards[entry_id], len(self.page_entries), self.grid_columns)
            self.grid.placer(self.cards[entry_id], rang, self.grid_columns)
            if self._avance_grille is not None and rang % 50 == 0:
                self._avance_grille(rang)
        self.renumber_cards()

        scroll.setWidget(grid_container)
        self._rubber = GridRubberBand(self, scroll, grid_container)
        grid_container.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        grid_container.customContextMenuRequested.connect(self.grid_menu)
        self.grid_hint = QLabel(
            "Aucune page pour l'instant.\n\nGlissez des fichiers ici depuis votre gestionnaire de fichiers,\n"
            "ou copiez-les (ou une capture d'écran) puis Ctrl + V,\n"
            "ou utilisez « Ajouter des pages » / « Scanner » en haut.\n\n(Clic droit ici : ajouter ou coller des fichiers)"
            if projet.APPIMAGE else
            "Aucune page pour l'instant.\n\nGlissez des fichiers ici depuis Dolphin,\n"
            "ou copiez-les dans Dolphin (ou une capture d'écran) puis Ctrl + V,\n"
            "ou utilisez « Ajouter des pages » / « Scanner » en haut.\n\n(Clic droit ici : ajouter ou coller des fichiers)", grid_container)
        self.grid_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.grid_hint.setWordWrap(True)
        self.grid_hint.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.grid_hint.setStyleSheet("QLabel { background: transparent; color: palette(placeholder-text); font-size: 15px; }")
        self.update_grid_hint()
        left_col.addWidget(scroll, stretch=1)

        left_widget = QWidget()
        left_widget.setLayout(left_col)
        self.main_split = QSplitter(Qt.Orientation.Horizontal)
        self.main_split.setChildrenCollapsible(False)
        self.main_split.setHandleWidth(10)
        self.main_split.addWidget(left_widget)

    def _construire_ordre_final(self, layout, main_row):
        """Ordre final (à droite ou à gauche de la grille, au choix) : vignettes ou liste."""
        right_col = QVBoxLayout()
        right_col.setSpacing(6)
        title_row = QHBoxLayout()
        order_label = QLabel("Ordre final")
        set_tooltip(order_label, "Vous pouvez élargir ou réduire ce cadre en tirant sur sa bordure.")
        order_label.setObjectName("panelTitle")
        title_row.addWidget(order_label, 1)
        self.order_side_btn = QPushButton()
        self.order_side_btn.setObjectName("tab")
        self.order_side_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        set_tooltip(self.order_side_btn, "Place ce cadre de l'autre côté de la grille, selon votre façon de travailler. Votre choix est mémorisé.")
        self.order_side_btn.clicked.connect(self.switch_order_side)
        title_row.addWidget(self.order_side_btn)
        right_col.addLayout(title_row)
        self.order_count_label = QLabel("")
        self.order_count_label.setObjectName("subheader")
        right_col.addWidget(self.order_count_label)

        tabs = QHBoxLayout()
        tabs.setSpacing(6)
        self.tab_thumbs = QPushButton("Vignettes")
        self.tab_list = QPushButton("Liste")
        tab_group = QButtonGroup(self)
        tab_group.setExclusive(True)
        for tab_btn, mode in ((self.tab_thumbs, "thumbs"), (self.tab_list, "list")):
            tab_btn.setObjectName("tab")
            tab_btn.setCheckable(True)
            _f = QFont(tab_btn.font())
            _f.setWeight(QFont.Weight.DemiBold)
            tab_btn.setMinimumWidth(math.ceil(QFontMetricsF(_f).horizontalAdvance(tab_btn.text())) + 44)
            tab_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            tab_group.addButton(tab_btn)
            tab_btn.clicked.connect(lambda _checked=False, m=mode: self.set_order_view(m))
            tabs.addWidget(tab_btn)
        tabs.addStretch()
        self.tab_thumbs.setChecked(True)
        right_col.addLayout(tabs)

        self.order_list = OrderListWidget()
        self.order_list.verticalScrollBar().valueChanged.connect(self._icones_visibles)
        self.order_list.on_drop = self.handle_order_drop
        set_tooltip(self.order_list,
            "Ordre dans lequel les pages cochées seront assemblées "
            "dans le PDF final.<br>Glissez-déposez un élément pour le "
            "déplacer directement, ou sélectionnez-le puis utilisez "
            "▲/▼ (un cran) ou \"Supprimer\" pour l'ajuster."
        )
        self.order_list.currentItemChanged.connect(self.on_order_selection_changed)
        right_col.addWidget(self.order_list, stretch=1)
        self.apply_order_view_mode()

        move_row = QHBoxLayout()
        up_btn = QPushButton("▲")
        up_btn.setObjectName("arrowButton")
        set_tooltip(up_btn, "Remonte la page sélectionnée d'une position dans l'ordre final.")
        up_btn.clicked.connect(self.move_up)
        down_btn = QPushButton("▼")
        down_btn.setObjectName("arrowButton")
        set_tooltip(down_btn, "Descend la page sélectionnée d'une position dans l'ordre final.")
        down_btn.clicked.connect(self.move_down)
        remove_btn = QPushButton("Retirer")
        remove_btn.setObjectName("dangerButton")
        set_tooltip(remove_btn,
            "Retire la page sélectionnée de l'ordre final (décoche "
            "aussi sa case dans la grille). La page reste disponible "
            "dans la grille, juste plus incluse dans le PDF."
        )
        remove_btn.clicked.connect(self.remove_selected_from_order)
        move_row.addWidget(up_btn)
        move_row.addWidget(down_btn)
        move_row.addWidget(remove_btn, stretch=1)
        right_col.addLayout(move_row)

        self.order_panel = QWidget()
        self.order_panel.setLayout(right_col)
        self.order_panel.setMinimumWidth(ORDER_W_MIN)
        self.place_order_panel(load_order_side())
        self.main_split.splitterMoved.connect(self.on_split_moved)
        main_row.addWidget(self.main_split)

        layout.addLayout(main_row, stretch=1)

    def _construire_barre_etat(self, layout):
        """Barre d'état."""
        # ---- Barre d'état ----
        status = QFrame()
        status.setObjectName("statusBar")
        st = QHBoxLayout(status)
        st.setContentsMargins(2, 6, 2, 0)
        st.setSpacing(18)
        self.status_pages = QLabel("")
        self.status_checked = QLabel("")
        self.status_format = QLabel("")
        self.status_saved = QLabel("")
        self.status_saved.setObjectName("statusText")
        for lab in (self.status_pages, self.status_checked, self.status_format):
            lab.setObjectName("statusText")
            st.addWidget(lab)
        st.addWidget(self.status_saved)
        self.btn_bulk_undo = QPushButton("Annuler")
        self.btn_bulk_undo.setVisible(False)
        self.btn_bulk_undo.clicked.connect(self.undo_bulk)
        self._bulk_before = None
        st.addWidget(self.btn_bulk_undo)
        st.addStretch()
        theme_label = QLabel("Thème :")
        theme_label.setObjectName("statusText")
        st.addWidget(theme_label)
        self.theme_combo = QComboBox()
        set_tooltip(self.theme_combo,
            "Choisissez l'apparence de l'éditeur : clair ou sombre. "
            "Au premier lancement, il prend celle de votre système ; votre choix est ensuite mémorisé." if projet.APPIMAGE else
            "Automatique : l'éditeur suit le thème (clair/sombre et couleur "
            "d'accent) de votre bureau KDE. Vous pouvez aussi le forcer en clair "
            "ou en sombre ; le choix est mémorisé."
        )
        for key, label in THEME_MODES:
            self.theme_combo.addItem(label, key)
        self.theme_combo.setCurrentIndex(
            [k for k, _ in THEME_MODES].index(load_theme_mode()))
        self.theme_combo.currentIndexChanged.connect(self.on_theme_changed)
        st.addWidget(self.theme_combo)
        try:
            import i18n
            lang_label = QLabel("Langue :")
            lang_label.setObjectName("statusText")
            st.addWidget(lang_label)
            self.lang_combo = i18n.selecteur_langue()
            st.addWidget(self.lang_combo)
        except ImportError:
            pass
        try:
            if projet.dons_actifs():
                heart = QPushButton("♥")
                heart.setObjectName("utilityButton")
                heart.setFlat(True)
                heart.setCursor(Qt.CursorShape.PointingHandCursor)
                heart.setAccessibleName("Soutenir le projet")
                set_tooltip(heart, "Soutenir le projet. Le logiciel reste libre et complet : rien n'est réservé aux donateurs.")
                heart.clicked.connect(self.show_support)
                st.addWidget(heart)
        except ImportError:
            pass
        if os.environ.get("APPDIR_EDITEUR"):          # AppImage : désinstaller les composants ajoutés et/ou l'éditeur
            langues_btn = QPushButton("Langues OCR…")
            langues_btn.setObjectName("utilityButton")
            langues_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            set_tooltip(langues_btn, "Choisit les langues de la reconnaissance de texte (plusieurs possibles) et installe celles qui manquent.")
            langues_btn.clicked.connect(lambda: __import__("assistant").reglage(self))
            st.addWidget(langues_btn)
            desinst_btn = QPushButton("Désinstaller…")
            desinst_btn.setObjectName("utilityButton")
            desinst_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            set_tooltip(desinst_btn, "Retire les composants ajoutés par l'éditeur et/ou l'éditeur lui-même.")
            desinst_btn.clicked.connect(lambda: __import__("desinstallation").desinstaller(self))
            st.addWidget(desinst_btn)
        about_btn = QPushButton("À propos")
        about_btn.setObjectName("utilityButton")
        about_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        set_tooltip(about_btn, "Version, fonctions et raccourcis de l'éditeur (F1).")
        about_btn.clicked.connect(self.show_about)
        st.addWidget(about_btn)
        about_btn.setProperty("role", "about")
        quit_btn = QPushButton("Quitter")
        set_tooltip(quit_btn, "Quitte l'éditeur (propose d'abord d'enregistrer si besoin).")
        quit_btn.clicked.connect(self.reject)
        st.addWidget(quit_btn)
        layout.addWidget(status)

        self.normalize_checkbox.stateChanged.connect(lambda _s: self.update_status())
        self.compress_checkbox.stateChanged.connect(lambda _s: self.update_status())
        self.compress_level_combo.currentIndexChanged.connect(lambda _i: self.update_status())

    def _construire_raccourcis(self):
        """Raccourcis clavier."""
        # Raccourcis clavier : Ctrl+A / Ctrl+Maj+A
        from PyQt6.QtGui import QShortcut, QKeySequence
        QShortcut(QKeySequence("Ctrl+A"), self, activated=self.select_all_pages)
        QShortcut(QKeySequence("F1"), self, activated=self.show_about)
        QShortcut(QKeySequence("Ctrl+V"), self, activated=self.paste_files)      # fichiers copiés dans Dolphin
        QShortcut(QKeySequence("Ctrl+Shift+A"), self, activated=self.deselect_all_pages)
        QShortcut(QKeySequence("Delete"), self, activated=self.delete_selected_pages)
        QShortcut(QKeySequence("Ctrl+S"), self, activated=self.save_pdf)
        QShortcut(QKeySequence("Ctrl+P"), self, activated=self.print_final)
        QShortcut(QKeySequence("Ctrl+W"), self, activated=self.close_document)
        if pdf_forms_ui is not None:       # zoom clavier sur les vignettes (mêmes touches que dans la visionneuse)
            def _thumb_zoom(delta):
                self.size_slider.setValue(max(THUMB_W_MIN, min(THUMB_W_MAX, self.size_slider.value() + delta)))
            pdf_forms_ui.install_zoom_shortcuts(self, lambda: _thumb_zoom(20), lambda: _thumb_zoom(-20),
                                                lambda: self.size_slider.setValue(THUMB_W_DEFAULT))

    def _entry_dpi(self, entry):
        """Résolution d'une page (pour convertir des millimètres en pixels)."""
        if entry.get("dpi"):
            return entry["dpi"]
        if entry.get("is_image"):
            return 150
        return pdf_page_dpi(entry["source_path"], entry["source_page"])

    def start_update_check(self):
        """Une vérification par semaine au plus, en arrière-plan ; un petit bouton discret apparaît si une version plus récente existe."""
        try:
            import miseajour, threading
        except ImportError:
            return
        if not miseajour.actif():
            return
        result = []

        def work():
            result.append(miseajour.verifier(APP_VERSION))

        def poll():
            # Réponse pas encore arrivée, ou fenêtre pas encore construite (question de départ « Que voulez-vous faire ? »
            # encore ouverte) : on attend, le bandeau s'affichera une fois l'éditeur à l'écran.
            if not result or getattr(self, "_main_layout", None) is None:
                QTimer.singleShot(1500, poll)
                return
            if result[0]:
                version = result[0][0]
                btn = QPushButton(f"Mise à jour {version} disponible")
                btn.setObjectName("utilityButton")
                btn.setFlat(True)
                btn.setCursor(Qt.CursorShape.PointingHandCursor)
                set_tooltip(btn, "Une version plus récente est publiée. Cliquez pour la voir ; rien n'est téléchargé ni installé sans votre accord.")
                btn.clicked.connect(self.offer_update)
                self.pending_version = version
                self.show_update_banner(version)
                about = next((b for b in self.findChildren(QPushButton) if b.property("role") == "about"), None)
                row = about.parentWidget().layout() if about is not None else None
                if row is not None:
                    row.insertWidget(row.indexOf(about), btn)
                else:
                    btn.deleteLater()
        threading.Thread(target=work, daemon=True).start()
        QTimer.singleShot(1500, poll)

    def show_update_banner(self, version):
        """Bandeau fin en haut de la fenêtre : annonce la mise à jour sans rien forcer. « Plus tard » le ferme ; il revient
        après 7 jours (ou si une version plus récente sort), et la mise à jour reste accessible dans « À propos »."""
        import miseajour
        if getattr(self, "update_banner", None) is not None or not miseajour.bandeau_a_afficher(version):
            return
        bar = QFrame()
        bar.setObjectName("updateBanner")
        # Jaune des info-bulles du logiciel, texte noir : lisible quel que soit le thème Plasma (clair ou sombre)
        bar.setStyleSheet("QFrame#updateBanner { background: #fff9c4; border: 1px solid #d4c430; border-radius: 4px; } "
                          "QFrame#updateBanner QLabel { color: #000000; background: transparent; }")
        row = QHBoxLayout(bar)
        row.setContentsMargins(10, 4, 8, 4)
        row.setSpacing(8)
        label = QLabel(f"Nouvelle version {version} disponible. Si vous choisissez « Plus tard », "
                       "elle reste accessible dans « À propos » (F1), bouton « Rechercher une mise à jour ».")
        direct = miseajour.MISE_A_JOUR_APPIMAGE and not miseajour.MISE_A_JOUR_INTEGREE
        label.setWordWrap(True)
        set_tooltip(label, "Rien n'est téléchargé ni installé sans votre accord. Ce message reviendra dans une semaine si la mise à jour n'est pas faite.")
        row.addWidget(label, 1)
        go = QPushButton("Télécharger" if direct else "Mettre à jour")
        set_tooltip(go, "Affiche les nouveautés puis, si vous acceptez, ouvre la page de la version pour télécharger le nouveau paquet."
                        if miseajour.PAQUET else
                        "Affiche les nouveautés puis, si vous acceptez, télécharge la nouvelle version dans le dossier que vous choisissez "
                        "après avoir vérifié son empreinte. L'éditeur actuel n'est pas modifié." if direct else
                        "Affiche les nouveautés puis, si vous acceptez, installe la nouvelle version. Vos réglages sont conservés.")
        go.clicked.connect(self.offer_update)
        later = QPushButton("Plus tard")
        set_tooltip(later, "Ferme ce message. Vous pourrez toujours mettre à jour depuis « À propos » (F1).")

        def close_banner():
            miseajour.reporter_bandeau(version)
            bar.hide()
            bar.deleteLater()
            self.update_banner = None
        later.clicked.connect(close_banner)
        row.addWidget(go)
        row.addWidget(later)
        self.update_banner = bar
        self._main_layout.insertWidget(0, bar)

    def offer_update(self):
        proposer_mise_a_jour(self, getattr(self, 'pending_version', ''))

    def show_support(self):
        dons.soutenir_projet(self)

    def show_about(self):
        """Fenêtre « À propos » (F1)."""
        AboutDialog(self).exec()

    def open_viewer_from_toolbar(self):
        """Bouton « Visionneuse » : page choisie (clic dans la grille ou dans « Ordre final »), sinon la première
        page cochée, sinon la première page."""
        if self.page_choisie in self.page_entries:
            self.show_preview(self.page_choisie)
            return
        pages = self.get_visible_order() or self.grid_order
        if pages:
            self.show_preview(pages[0])
        else:
            QMessageBox.information(self, "Visionneuse", "La grille est vide : ajoutez d'abord un document.")

    def on_theme_changed(self):
        """Thème choisi dans la barre d'état : appliqué et mémorisé."""
        mode = self.theme_combo.currentData()
        save_theme_mode(mode)
        apply_theme_mode(QApplication.instance(), mode)
        self.setStyleSheet(refresh_current_style())
        self.refresh_tool_icons()

    def update_status(self):
        """Met à jour la barre d'état (pages, pages cochées, format)."""
        if not hasattr(self, "status_pages"):
            return
        total = len(self.page_entries)
        checked = len(self.get_visible_order()) if self.cards else 0
        self.status_pages.setText(f"{total} page(s)")
        self.status_checked.setText(f"{checked} cochée(s)")
        fmt = "Format : A4 (toutes les pages)" if self.normalize_checkbox.isChecked() else "Format : d'origine"
        if self.compress_checkbox.isChecked():
            level = self.compress_level_combo.currentData()
            if pdf_compress and level in pdf_compress.LEVELS:
                fmt += f" · compression {pdf_compress.LEVELS[level][2].lower()} ({pdf_compress.LEVELS[level][0]} ppp)"
            else:
                fmt += " · compressé"
        self.status_format.setText(fmt)
        if hasattr(self, "order_count_label"):
            self.order_count_label.setText(f"{checked} page(s) dans le PDF")

    def update_grid_columns(self):
        """Adapte le nombre de colonnes de la grille à la largeur
        disponible (plus de colonnes sur un grand écran)."""
        if self.grid_scroll is None or self.grid is None:
            return
        avail = self.grid_scroll.viewport().width() - 28 - 12   # marges + ascenseur
        cols = max(1, (avail + GRID_SPACING) // (self.thumb_w + CARD_PAD + GRID_SPACING))
        if cols != self.grid_columns:
            self.grid_columns = cols
            self.relayout_grid()

    def resizeEvent(self, event):
        """Fenêtre redimensionnée : nombre de colonnes de la grille recalculé."""
        super().resizeEvent(event)
        QTimer.singleShot(0, self.update_grid_columns)

    def showEvent(self, event):
        """Première apparition : nombre de colonnes de la grille calculé."""
        super().showEvent(event)
        QTimer.singleShot(0, self.update_grid_columns)

    def set_order_view(self, mode):
        """« Ordre final » en vignettes ou en liste."""
        self.order_view_mode = mode
        self.apply_order_view_mode()
        self.refresh_order_list()

    def apply_order_view_mode(self):
        """Règle l'affichage de « Ordre final » selon le mode vignettes/liste."""
        lv = self.order_list
        if self.order_view_mode == "thumbs":
            lv.setViewMode(QListWidget.ViewMode.IconMode)
            lv.setMovement(QListWidget.Movement.Static)
            lv.setResizeMode(QListWidget.ResizeMode.Adjust)
            lv.setFlow(QListWidget.Flow.LeftToRight)
            lv.setWrapping(True)
            lv.setUniformItemSizes(True)
            lv.setIconSize(QSize(72, 96))
            lv.setGridSize(QSize(96, 138))
            lv.setSpacing(2)
        else:
            lv.setViewMode(QListWidget.ViewMode.ListMode)
            lv.setMovement(QListWidget.Movement.Static)
            lv.setFlow(QListWidget.Flow.TopToBottom)
            lv.setWrapping(False)
            lv.setGridSize(QSize())
            lv.setIconSize(QSize(40, 56))
            lv.setSpacing(0)
        # réordonnancement géré à la main par OrderListWidget (pas de QDrag)
        lv.setDragEnabled(False)
        lv.setAcceptDrops(False)
        lv.setDragDropMode(QAbstractItemView.DragDropMode.NoDragDrop)


    MAIL_COMPRESS_OVER = 5 * 1024 * 1024     # au-delà : on propose de compresser avant de joindre
    MAIL_MAX = 20 * 1024 * 1024              # au-delà (même compressé) : avertissement

    def get_highres_path_for_entry(self, entry):
        """Renvoie le chemin vers la meilleure résolution disponible
        pour une entrée : le fichier source directement pour une
        image (déjà la meilleure qualité qu'on ait), ou un rendu
        haute résolution à la demande pour une page issue d'un PDF -
        jamais la petite miniature d'aperçu (thumb_path, seulement
        140 ppp, faite pour l'affichage dans la grille, pas pour un
        usage final comme l'impression ou la fusion recto/verso)."""
        if entry["is_image"]:
            return entry["source_path"]
        return render_single_page_highres(
            entry["source_path"], entry["source_page"], self.work_dir_obj.name
        )

    def show_preview(self, entry_id):
        """Ouvre la visionneuse sur cette page (double-clic sur une vignette
        ou bouton « Visionneuse »)."""
        if entry_id not in self.page_entries:
            return
        dossier = os.path.join(os.path.expanduser("~"), ".cache", "boite-a-outils")
        drapeau = os.path.join(dossier, "PROFIL")
        t0 = time.time()
        if os.path.exists(drapeau):
            # Mesure à la demande (touch ~/.cache/boite-a-outils/PROFIL) : où passe le temps à l'ouverture de la visionneuse
            import cProfile, pstats, io
            pr = cProfile.Profile()
            pr.enable()
            viewer = PageViewer(self, entry_id)
            pr.disable()
            buf = io.StringIO()
            pstats.Stats(pr, stream=buf).sort_stats("cumulative").print_stats(35)
            try:
                with open(os.path.join(dossier, "profil.txt"), "a", encoding="utf-8") as f:
                    f.write("=== ouverture visionneuse : %.2f s ===\n%s\n" % (time.time() - t0, buf.getvalue()))
            except OSError:
                pass
        else:
            viewer = PageViewer(self, entry_id)
        self.run_viewer(viewer)

    def run_viewer(self, viewer):
        """Affiche la visionneuse « comme modale » (la fenêtre principale ne réagit plus
        à la souris ni au clavier) SANS vraie modalité Qt : une fenêtre bloquée par une
        modale ignore en silence toute demande de fermeture, ce qui empêchait de fermer
        le programme depuis la barre des tâches tant que la visionneuse était ouverte."""
        blocker = _BlockInput(self)
        loop = QEventLoop()
        viewer.finished.connect(loop.quit)
        self._open_viewer = viewer
        QApplication.instance().installEventFilter(blocker)
        viewer.setWindowModality(Qt.WindowModality.NonModal)
        viewer.show()
        viewer.raise_()                 # un formulaire long à lire s'ouvrait derrière la fenêtre principale
        viewer.activateWindow()
        try:
            loop.exec()
        finally:
            QApplication.instance().removeEventFilter(blocker)
            self._open_viewer = None
            blocker.deleteLater()

    def prefetch_highres(self, entry_id):
        """Prépare en douce (arrière-plan, priorité basse) le rendu haute résolution des pages PDF ajoutées : quand on
        clique sur une vignette, la visionneuse s'ouvre tout de suite au lieu d'attendre le calcul de la page."""
        e = self.page_entries.get(entry_id)
        if not e or e.get("is_image") or not e.get("source_path"):
            return
        if not hasattr(self, "_prefetch_list"):
            self._prefetch_list = []
            self._prefetch_busy = False
            self._prefetch_timer = QTimer(self)
            self._prefetch_timer.setSingleShot(True)
            self._prefetch_timer.setInterval(300)            # court délai : la première page est prête avant qu'on ait cliqué
            self._prefetch_timer.timeout.connect(self._prefetch_start)
        if len(self._prefetch_list) < 40:
            self._prefetch_list.append((e["source_path"], e["source_page"]))
        self._prefetch_timer.start()

    def _prefetch_start(self):
        if self._prefetch_busy or not self._prefetch_list:
            return
        self._prefetch_busy = True
        todo, self._prefetch_list = self._prefetch_list, []
        work = self.work_dir_obj.name

        def run():
            try:
                for src, page in todo:
                    if not os.path.isdir(work) or _ARRET_RENDU.is_set():
                        break
                    try:
                        render_single_page_highres(src, page, work, nice=True)
                    except Exception:           # noqa: BLE001 - simple préparation : la visionneuse refera le rendu au besoin
                        erreur_ignoree()
            finally:
                self._prefetch_busy = False
        lancer_preparation(run)
        if self._prefetch_list:
            self._prefetch_timer.start()

    def add_card_to_grid(self, entry_id, thumb_path, placer=True):
        """Crée la carte d'une page et l'ajoute à la grille. placer=False : l'appelant ajoute plusieurs cartes et
        appelle relayout_grid() une seule fois à la fin (sinon toutes les cartes sont replacées à chaque ajout)."""
        self.prefetch_highres(entry_id)
        card = PageCard(entry_id, thumb_path, self.on_page_toggled, self.show_preview,
                        thumb_w=self.thumb_w, on_drag=self.card_drag, on_menu=self.card_menu, on_click=self.on_page_clicked,
                        a_la_demande=len(self.page_entries) > LONG_DOCUMENT)
        self.cards[entry_id] = card
        if entry_id not in self.grid_order:
            self.grid_order.append(entry_id)
        if placer:
            self.relayout_grid()

    # ---------- taille des miniatures ----------
    def show_size_pct(self, value):
        """Affiche la taille des pages en % (100 % = taille par défaut)."""
        self.size_pct.setText(f"{round(int(value) * 100 / THUMB_W_DEFAULT)} %")

    def on_size_slider(self, value):
        """Curseur « Taille des pages » : appliqué à la fin du geste."""
        self.thumb_w = int(value)
        self.show_size_pct(value)
        self.size_timer.start()      # on attend la fin du geste avant de redessiner

    def apply_thumb_size(self):
        """Applique la nouvelle taille à toutes les miniatures, et la mémorise."""
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            for card in self.cards.values():
                card.set_size(self.thumb_w)
            self.update_grid_columns()
            self.relayout_grid()
        finally:
            QApplication.restoreOverrideCursor()
        save_thumb_width(self.thumb_w)

    def wheelEvent(self, event):
        # Ctrl + molette : taille des pages (la molette seule fait défiler)
        """Ctrl + molette sur la grille : taille des pages."""
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier and self.grid_scroll is not None:
            pt = self.grid_scroll.viewport().mapFromGlobal(event.globalPosition().toPoint())
            if self.grid_scroll.viewport().rect().contains(pt):
                step = 20 if event.angleDelta().y() > 0 else -20
                self.size_slider.setValue(max(THUMB_W_MIN, min(THUMB_W_MAX, self.size_slider.value() + step)))
                event.accept()
                return
        super().wheelEvent(event)

    # ---------- déplacement des pages dans la grille ----------
    def insert_entry(self, entry_id, new_index):
        """Place la page à la position new_index (0 = tout au début) dans
        l'ordre complet de la grille ; les autres pages se décalent. Même
        source d'ordre (grid_order) que « Ordre final » : les deux vues
        restent forcément d'accord."""
        if entry_id not in self.grid_order:
            return False
        order = [e for e in self.grid_order if e != entry_id]
        new_index = max(0, min(new_index, len(order)))
        order.insert(new_index, entry_id)
        if order == self.grid_order:
            return False
        self.grid_order[:] = order
        self.explicitly_moved.add(entry_id)
        self.relayout_grid()
        self.refresh_order_list()
        card = self.cards.get(entry_id)
        if card is not None:
            QTimer.singleShot(0, lambda c=card: self.grid_scroll.ensureWidgetVisible(c, 20, 40))
        return True

    def _drop_gap(self, gpos, dragged_id):
        """(index d'insertion parmi les autres pages, carte repère, côté)
        pour une position d'écran ; None s'il n'y a rien d'autre."""
        container = self.grid_scroll.widget()
        pt = container.mapFromGlobal(gpos)
        others = [e for e in self.grid_order if e != dragged_id and e in self.cards]
        best = None
        for i, eid in enumerate(others):
            r = self.cards[eid].geometry()
            dx = max(r.left() - pt.x(), 0, pt.x() - r.right())
            dy = max(r.top() - pt.y(), 0, pt.y() - r.bottom())
            dist = dx * dx + dy * dy * 4        # la même ligne compte plus qu'une autre
            if best is None or dist < best[0]:
                best = (dist, i, eid, r)
        if best is None:
            return None
        _, i, eid, r = best
        after = pt.x() > r.center().x()
        return (i + 1 if after else i), eid, after

    def card_drag(self, phase, card, gpos):
        """Glisser d'une carte de la grille : phase « start », « move » ou « end »."""
        if phase == "start":
            self._drag_begin(card)
        elif phase == "move" and self._drag is not None:
            self._drag_update(gpos)
        elif phase == "end":
            self._drag_finish(gpos)

    def _drag_begin(self, card):
        """Début du glisser : image fantôme qui suit la souris, carte d'origine pâlie."""
        container = self.grid_scroll.widget()
        pix = card.grab().scaled(
            max(90, card.width() // 2), max(120, card.height() // 2),
            Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        ghost = QLabel(container)
        ghost.setPixmap(pix)
        ghost.resize(pix.size())
        ghost.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        from PyQt6.QtWidgets import QGraphicsOpacityEffect
        eff = QGraphicsOpacityEffect(ghost)
        eff.setOpacity(0.75)
        ghost.setGraphicsEffect(eff)
        bar = QFrame(container)
        bar.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        accent = self.palette().color(QPalette.ColorRole.Highlight).name()
        bar.setStyleSheet(f"background-color: {accent}; border-radius: 3px;")
        bar.hide()
        ghost.show()
        ghost.raise_()
        src_fx = QGraphicsOpacityEffect(card)
        src_fx.setOpacity(0.35)
        card.setGraphicsEffect(src_fx)
        timer = QTimer(self)
        timer.setInterval(40)
        timer.timeout.connect(self._drag_tick)
        timer.start()
        self._drag = {"id": card.page_num, "card": card, "ghost": ghost, "bar": bar,
                      "timer": timer, "gap": None}
        QApplication.setOverrideCursor(Qt.CursorShape.ClosedHandCursor)
        self._drag_update(QCursor.pos())

    def _drag_tick(self):
        """Défilement automatique près des bords + mise à jour du repère."""
        d = self._drag
        if d is None:
            return
        gpos = QCursor.pos()
        vp = self.grid_scroll.viewport()
        pt = vp.mapFromGlobal(gpos)
        zone = 50
        bar = self.grid_scroll.verticalScrollBar()
        if pt.y() < zone:
            bar.setValue(bar.value() - max(6, (zone - pt.y()) // 2))
        elif pt.y() > vp.height() - zone:
            bar.setValue(bar.value() + max(6, (pt.y() - (vp.height() - zone)) // 2))
        self._drag_update(gpos)

    def _drag_update(self, gpos):
        """Pendant le glisser : déplace le fantôme et le trait qui montre où la page ira."""
        d = self._drag
        if d is None:
            return
        container = self.grid_scroll.widget()
        pt = container.mapFromGlobal(gpos)
        ghost = d["ghost"]
        ghost.move(pt.x() - ghost.width() // 2, pt.y() - ghost.height() // 2)
        ghost.raise_()
        res = self._drop_gap(gpos, d["id"])
        bar = d["bar"]
        d["gap"] = None
        if res is None:
            bar.hide()
            return
        gap, ref_id, after = res
        src_index = self.grid_order.index(d["id"])
        if gap == src_index:            # retomberait à la même place
            bar.hide()
            return
        r = self.cards[ref_id].geometry()
        x = r.right() + GRID_SPACING // 2 if after else r.left() - GRID_SPACING // 2
        bar.setGeometry(x - 3, r.top(), 6, r.height())
        bar.show()
        bar.raise_()
        ghost.raise_()
        d["gap"] = gap

    def _drag_end_cleanup(self):
        """Retire le fantôme et le trait ; renvoie l'état du glisser terminé."""
        d = self._drag
        self._drag = None
        if d is None:
            return None
        d["timer"].stop()
        d["timer"].deleteLater()
        d["ghost"].deleteLater()
        d["bar"].deleteLater()
        d["card"].setGraphicsEffect(None)
        QApplication.restoreOverrideCursor()
        return d

    def _drag_finish(self, gpos):
        """Fin du glisser : la page est déplacée à l'endroit montré par le trait."""
        d = self._drag
        if d is None:
            return
        self._drag_update(gpos)
        gap = d["gap"]
        entry_id = d["id"]
        self._drag_end_cleanup()
        if gap is not None:
            self.insert_entry(entry_id, gap)

    def cancel_drag(self):
        """Annule un glisser en cours (Échap). Renvoie True s'il y en avait un."""
        if self._drag is None:
            return False
        card = self._drag["card"]
        self._drag_end_cleanup()
        card._dragging = False
        card._press_pos = None
        return True

    def keyPressEvent(self, event):
        """Échap annule un glisser en cours au lieu de fermer la fenêtre."""
        if event.key() == Qt.Key.Key_Escape and self._drag is not None:
            self.cancel_drag()          # Échap annule le déplacement, ne ferme pas la fenêtre
            event.accept()
            return
        super().keyPressEvent(event)

    def card_menu(self, card, gpos):
        """Clic droit sur une carte : déplacer au début / à la fin / à une position, ou visionneuse."""
        from PyQt6.QtWidgets import QMenu
        eid = card.page_num
        if eid not in self.grid_order:
            return
        pos = self.grid_order.index(eid) + 1
        n = len(self.grid_order)
        menu = QMenu(self)
        a_first = menu.addAction("⇤  Déplacer au début")
        a_first.setEnabled(pos > 1)
        a_last = menu.addAction("⇥  Déplacer à la fin")
        a_last.setEnabled(pos < n)
        a_pos = menu.addAction("Déplacer à la position…")
        a_pos.setEnabled(n > 1)
        menu.addSeparator()
        a_view = menu.addAction("Ouvrir dans la visionneuse")
        a_dup = menu.addAction("Dupliquer la page")
        a_form = None
        if pdf_forms_ui is not None:
            a_form = menu.addAction("Remplir comme formulaire…")
            a_form.setEnabled(self.form_source_for(eid) is not None)
        chosen = menu.exec(gpos)
        if chosen is a_first:
            self.insert_entry(eid, 0)
        elif chosen is a_last:
            self.insert_entry(eid, n - 1)
        elif chosen is a_pos:
            self.ask_move_to_position(eid)
        elif chosen is a_view:
            self.show_preview(eid)
        elif chosen is a_dup:
            self.duplicate_entry(eid)
        elif a_form is not None and chosen is a_form:
            self.open_form_dialog(self.form_source_for(eid), (self.page_entries.get(eid) or {}).get("source_page"))

    def duplicate_entry(self, eid):
        """Clic droit « Dupliquer la page » : une copie de la page (avec ses retouches du moment) se place juste
        après elle, cochée comme elle. Utile pour garder dans le même PDF la page d'origine ET sa version
        retouchée : on duplique d'abord, puis on retouche l'une des deux. Renvoie l'identifiant de la copie."""
        entry = self.page_entries.get(eid)
        if entry is None or eid not in self.grid_order:
            return None
        new_id = self.next_entry_id
        self.next_entry_id += 1
        self.page_entries[new_id] = dict(entry)          # mêmes fichiers : chaque retouche en écrit un nouveau
        if eid in self.original_entries:
            self.original_entries[new_id] = dict(self.original_entries[eid])    # « Original » revient à la page d'origine
        if eid in self.modified_entries:
            self.modified_entries.add(new_id)
        self.add_card_to_grid(new_id, entry["thumb_path"])
        card, source = self.cards.get(new_id), self.cards.get(eid)
        if card is not None:
            card.set_rotation(entry.get("rotation", 0) or 0)
            if eid in self.modified_entries:
                card.set_modified_marker(True)
            if source is not None:
                card.checkbox.setChecked(source.checkbox.isChecked())
        self.insert_entry(new_id, self.grid_order.index(eid) + 1)
        self.explicitly_moved.discard(new_id)              # pas de repère « déplacée » : c'est une copie
        self.renumber_cards()
        self.refresh_order_list()
        self.update_subheader()
        return new_id

    def ask_move_to_position(self, eid, parent=None):
        """Demande la nouvelle position (1 à N) d'une page et l'y déplace."""
        n = len(self.grid_order)
        pos = self.grid_order.index(eid) + 1
        value, ok = ask_int(parent or self, "Déplacer la page", f"Nouvelle position (1 à {n}) :", pos, 1, n)
        if ok and value != pos:
            return self.insert_entry(eid, value - 1)
        return False

    def reset_order(self):
        """Remet la grille (donc aussi « Ordre final ») dans l'ordre d'origine."""
        presentes = set(self.grid_order)
        natural = [e for e in self.page_entries if e in presentes]
        extra = [e for e in self.grid_order if e not in self.page_entries]
        if natural + extra == self.grid_order:
            return
        reply = QMessageBox.question(
            self, "Ordre d'origine",
            "Remettre toutes les pages dans leur ordre d'origine ?\n"
            "(Les cases cochées et les retouches sont conservées.)",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes)
        if reply != QMessageBox.StandardButton.Yes:
            return
        self.grid_order[:] = natural + extra
        self.explicitly_moved = set()
        self.relayout_grid()
        self.refresh_order_list()
        self.grid_scroll.verticalScrollBar().setValue(0)

    def relayout_grid(self):
        """Replace les cartes dans la grille selon self.grid_order.
        N'est appelée qu'à l'ajout/suppression de pages ou après un
        déplacement explicite (▲/▼) - jamais depuis le simple fait de
        cocher/décocher une case, pour que les positions restent
        stables pendant qu'on travaille."""
        self.grid.disposer([self.cards[eid] for eid in self.grid_order if eid in self.cards], self.grid_columns)
        self.renumber_cards()
        self.update_grid_hint()

    def renumber_cards(self):
        """Numérote les cartes selon self.grid_order (position physique
        actuelle), et signale (repère rouge) toute page qui a été la
        CIBLE directe d'un déplacement (voir move_entry) et qui ne se
        trouve plus à sa position naturelle d'origine - le repère
        disparaît automatiquement si elle y revient exactement. Les
        pages simplement décalées d'un cran pour laisser la place à
        une autre ne sont jamais marquées."""
        place = {eid: n for n, eid in enumerate(self.page_entries, start=1)}      # position naturelle de chaque page
        if hasattr(self, "btn_reset_order"):
            self.btn_reset_order.setEnabled([e for e in self.grid_order if e in place] != list(place))
        for i, entry_id in enumerate(self.grid_order, start=1):
            card = self.cards.get(entry_id)
            if card is None:
                continue
            card.set_display_number(i)
            original_pos = place.get(entry_id)
            moved = (
                entry_id in self.explicitly_moved
                and original_pos is not None
                and original_pos != i
            )
            tooltip = (
                f"Page déplacée — occupait la position {original_pos} "
                f"dans la grille, se trouve maintenant en position {i}."
                if moved else None
            )
            card.set_moved_marker(moved, tooltip)

    def rebuild_grid(self):
        """Vide et reconstruit entièrement la grille à partir de
        self.page_entries - utilisé après une suppression d'entrées
        (comme la combinaison recto/verso) pour éviter les trous.
        Les cartes sont recréées de zéro (nouvelles cases à cocher,
        vierges) : on mémorise donc ce qui était coché AVANT pour le
        restaurer APRÈS, sinon toute suppression ou fusion décocherait
        silencieusement toutes les autres pages déjà cochées."""
        checked_before = {
            eid for eid, card in self.cards.items() if card.checkbox.isChecked()
        }
        for card in self.cards.values():
            card.setParent(None)
        self.cards = {}
        self.grid_order = [eid for eid in self.grid_order if eid in self.page_entries]
        # Ajoute en fin de liste toute entrée qui n'y figurerait pas
        # encore (cas de la fusion recto/verso, qui crée une nouvelle
        # entrée) - les autres gardent leur position déjà établie.
        for eid in self.page_entries:
            if eid not in self.grid_order:
                self.grid_order.append(eid)
        for entry_id, entry in self.page_entries.items():
            self.add_card_to_grid(entry_id, entry["thumb_path"], placer=False)
        self.relayout_grid()
        # Les cartes sont neuves : on réapplique ce qui n'est pas dans
        # grid_order (repère ✎, rotation affichée) - la rotation, elle,
        # restait appliquée au PDF final alors que la miniature l'oubliait.
        for eid, card in self.cards.items():
            entry = self.page_entries.get(eid)
            if entry and entry.get("rotation"):
                card.set_rotation(entry["rotation"])
            if eid in self.modified_entries:
                card.set_modified_marker(True)
        self._bulk_update = True
        try:
            for eid in checked_before:
                if eid in self.cards:
                    self.cards[eid].checkbox.setChecked(True)
        finally:
            self._bulk_update = False
        self.refresh_order_list()

    def select_all_pages(self):
        # Avec grid_order comme unique source d'ordre (jamais modifiée
        # par une simple case à cocher), cocher toutes les cases suffit
        # : chaque page prend naturellement sa place, quel que soit
        # l'état de départ - plus besoin de reconstruire quoi que ce
        # soit à la main.
        """Coche toutes les pages (Ctrl+A)."""
        busy = Busy(self)
        if len(self.cards) >= 40:
            busy.show("Sélection des pages en cours...\nMerci de patienter.")
        try:
            self._bulk_update = True
            try:
                for card in self.cards.values():
                    card.checkbox.setChecked(True)
            finally:
                self._bulk_update = False
            self.refresh_order_list()
        finally:
            busy.hide()

    def deselect_all_pages(self):
        """Décochez toutes les pages (Ctrl+Maj+A)."""
        self._bulk_update = True
        try:
            for card in self.cards.values():
                card.checkbox.setChecked(False)
        finally:
            self._bulk_update = False
        self.refresh_order_list()

    # ---------- travail non enregistré ----------
    def _work_signature(self):
        """Résumé de l'état du travail (pages, ordre, cases cochées, retouches)."""
        return (
            tuple(self.page_entries.keys()),
            tuple(self.grid_order),
            tuple(e for e in self.grid_order if e in self.cards and self.cards[e].checkbox.isChecked()),
            tuple((e, self.page_entries[e].get("source_path"), self.page_entries[e].get("rotation", 0) or 0)
                  for e in sorted(self.modified_entries) if e in self.page_entries),
        )

    def mark_saved(self):
        """Mémorise l'état actuel comme « rien à perdre » (ouverture, PDF créé)."""
        self._saved_signature = self._work_signature()

    def has_unsaved_work(self):
        """Le travail a-t-il changé depuis la dernière création/enregistrement du PDF ?"""
        sig = getattr(self, "_saved_signature", None)
        return sig is not None and sig != self._work_signature()

    def close_document(self):
        """« Fermer le document » (Ctrl+W) : la grille se vide sur place, sans quitter ni rouvrir l'éditeur. S'il y a du travail
        non enregistré, on demande d'abord. Le nom est demandé à l'enregistrement, comme pour un nouveau document."""
        viewer = getattr(self, "_open_viewer", None)
        if viewer is not None:
            return                                   # visionneuse ouverte : on la ferme d'abord (elle a ses propres questions)
        if self.has_unsaved_work():
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Icon.Warning)
            box.setWindowTitle("Fermer sans enregistrer ?")
            box.setText("Le PDF n'a pas été créé : les pages cochées, l'ordre et les retouches seront perdus.\n\n"
                        "Fermer le document quand même ?")
            yes = box.addButton("Oui, fermer", QMessageBox.ButtonRole.DestructiveRole)
            no = box.addButton("Non, continuer", QMessageBox.ButtonRole.RejectRole)
            box.setDefaultButton(no)
            box.setEscapeButton(no)
            box.exec()
            if box.clickedButton() is not yes:
                return
        dossier = os.path.dirname(os.path.abspath(self.pdf_path)) if self.pdf_path else os.path.expanduser("~")
        self._vider_grille(NOM_DEFAUT, dossier)

    def reject(self):
        """Annuler, Échap ou la croix de la fenêtre : demande confirmation
        s'il y a du travail qui n'a pas été enregistré dans un PDF."""
        if self._drag is not None:
            self.cancel_drag()
            return
        if getattr(self, "_closing_confirmed", False):
            super().reject()
            return
        viewer = getattr(self, "_open_viewer", None)
        guard = getattr(self, "_guard", None)
        others = [w for w in (guard.visible() if guard else []) if w is not viewer]
        if others:
            # Une fenêtre (Sécurité, message, progression…) est ouverte : on prévient avant
            # de tout fermer, quelle que soit la fenêtre.
            if getattr(self, "_close_asking", False):
                return
            self._close_asking = True
            try:
                box = QMessageBox(others[-1])
                box.setIcon(QMessageBox.Icon.Warning)
                box.setWindowTitle("Fermer l'éditeur ?")
                box.setText(
                    "Des fenêtres sont encore ouvertes. Si l'éditeur se ferme maintenant, "
                    "toute la progression non enregistrée sera perdue.\n\nFermer quand même ?")
                yes = box.addButton("Oui, fermer", QMessageBox.ButtonRole.DestructiveRole)
                no = box.addButton("Non, continuer", QMessageBox.ButtonRole.RejectRole)
                box.setDefaultButton(no)
                box.setEscapeButton(no)
                box.exec()
                confirmed = box.clickedButton() is yes
            finally:
                self._close_asking = False
            if confirmed:
                self._closing_confirmed = True
                for w in reversed(guard.visible()):
                    w.done(0)
                QTimer.singleShot(150, self.reject)
                QTimer.singleShot(2500, self._force_exit)
            return
        if viewer is not None and hasattr(viewer, "close_for_main"):
            # formulaire ouvert : il propose d'enregistrer ; s'il se ferme, on poursuit la fermeture
            if viewer.close_for_main():
                QTimer.singleShot(100, self.reject)
            return
        if viewer is not None:
            # Fermeture demandée (barre des tâches, croix) pendant que la visionneuse est
            # ouverte : on la ferme en gardant ses retouches, puis on poursuit la fermeture.
            viewer.accept()
            QTimer.singleShot(100, self.reject)
            return
        if self.has_unsaved_work():
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Icon.Warning)
            box.setWindowTitle("Fermer sans enregistrer ?")
            box.setText(
                "Le PDF n'a pas été créé : les pages cochées, l'ordre et les "
                "retouches seront perdus.\n\nFermer quand même ?")
            yes = box.addButton("Oui, fermer", QMessageBox.ButtonRole.DestructiveRole)
            no = box.addButton("Non, continuer", QMessageBox.ButtonRole.RejectRole)
            box.setDefaultButton(no)
            box.setEscapeButton(no)
            box.exec()
            if box.clickedButton() is not yes:
                return
        super().reject()

    def _force_exit(self):
        """Dernier recours après « Oui, fermer » : si un traitement en cours retient encore le
        programme, on nettoie le dossier temporaire et on quitte."""
        try:
            self.work_dir_obj.cleanup()
        except Exception:
            erreur_ignoree()
        os._exit(0)

    def place_order_panel(self, cote):
        """Pose « Ordre final » à gauche ou à droite de la grille, à sa largeur mémorisée."""
        self.order_side = cote
        a_gauche = cote == "gauche"
        self.main_split.insertWidget(0 if a_gauche else self.main_split.count(), self.order_panel)
        i = self.main_split.indexOf(self.order_panel)
        self.main_split.setStretchFactor(i, 0)
        self.main_split.setStretchFactor(1 - i, 1)
        self.main_split.setSizes([load_order_width(), 1400] if a_gauche else [1400, load_order_width()])
        self.order_side_btn.setText("À droite ▶" if a_gauche else "◀ À gauche")

    def switch_order_side(self):
        """Bouton du titre : « Ordre final » passe de l'autre côté de la grille."""
        self.place_order_panel("droite" if self.order_side == "gauche" else "gauche")
        save_order_side(self.order_side)
        QTimer.singleShot(0, self.update_grid_columns)

    def on_split_moved(self, _pos, _index):
        """Bordure de « Ordre final » déplacée : largeur mémorisée."""
        largeur = self.order_panel.width()
        if largeur > 0:
            save_order_width(min(ORDER_W_MAX, max(ORDER_W_MIN, largeur)))
        QTimer.singleShot(0, self.update_grid_columns)

    def update_subheader(self):
        """Texte d'aide sous le nom du document (avec le nombre de pages)."""
        self.subheader.setText(
            f"{len(self.page_entries)} page(s) — cochez les pages à garder. "
            f"Pour changer l'ordre : glissez une page à sa nouvelle place "
            f"(clic droit : début / fin / position). "
            f"Maj + clic : cochez une série de pages. Suppr : supprime les pages cochées."
        )

    def delete_selected_pages(self):
        """Retire de la grille les pages cochées (après confirmation ; fichiers d'origine intacts)."""
        checked_ids = [eid for eid, card in self.cards.items() if card.checkbox.isChecked()]
        if not checked_ids:
            QMessageBox.information(
                self, "Supprimer les pages cochées",
                "Cochez d'abord les pages à supprimer de la grille."
            )
            return

        confirm = QMessageBox.question(
            self, "Supprimer les pages cochées",
            f"Retirer définitivement {len(checked_ids)} page(s) de la "
            f"grille ?\nCette action ne peut pas être annulée (mais "
            f"les fichiers d'origine ne sont pas affectés).",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return

        for eid in checked_ids:
            del self.page_entries[eid]
            self.modified_entries.discard(eid)
            self.explicitly_moved.discard(eid)

        self.rebuild_grid()
        self.refresh_order_list()
        self.update_subheader()

    def _vider_grille(self, name, dossier):
        """Grille vide pour un nouveau document nommé `name` (dans `dossier`), après « Fermer le document »."""
        self.page_entries = {}
        self.grid_order = []              # les vignettes (self.cards) sont retirées de l'écran par rebuild_grid
        self.modified_entries = set()
        self.explicitly_moved = set()
        # Les numéros de pages ne repartent PAS de 1 : les fichiers de travail (scan-1.png...) portent ce numéro, et
        # les miniatures déjà dessinées sont retenues par nom de fichier. Repartir de 1 faisait réapparaître
        # l'ancienne miniature à la place du nouveau scan dans « Ordre final ».
        self.original_entries = {}
        self._icon_cache.clear()
        self._card_sizes.clear()
        self._marked_icons.clear()
        # Remplace la référence au PDF d'origine par le nom choisi -
        # on repart d'une page blanche, plus rien à voir avec le
        # fichier ouvert au départ. Ça garde le titre et le nom de
        # fichier proposé à la création cohérents avec la grille vide,
        # sans avoir à gérer un cas "aucun fichier" un peu partout.
        self.pdf_path = os.path.join(dossier, f"{name}.pdf")
        self._auto_name = (name == NOM_DEFAUT)
        self.origin_path = None
        self.last_output = None
        self.origin_was_protected = False
        if pdf_finish is not None:      # nouveau document : plus de numéros, de filigrane ni de mot de passe
            self.finish_numbering = self.finish_watermark = None
            self.finish_remove_wm = False
            self.security = pdf_finish.default_security()
            self._refresh_finish_buttons()
        self._title_base = f"{os.path.basename(self.pdf_path)} (nouveau)"
        self.refresh_title()
        self.rebuild_grid()
        self.refresh_order_list()
        self.update_subheader()
        self.mark_saved()

    def refresh_title(self):
        """Nom affiché en haut : celui du fichier réellement enregistré, avec
        un repère « • modifié » tant que le travail n'est pas enregistré."""
        if not hasattr(self, "header_label"):
            return
        base = os.path.basename(self.last_output) if self.last_output else self._title_base
        dirty = self.has_unsaved_work()
        text = f"📄 {base}" + ("  • modifié" if dirty else "")
        if self.header_label.text() != text:
            self.header_label.setText(text)
            self.setWindowTitle(f"{base}{' •' if dirty else ''} — Éditeur de PDF avancé · version {APP_VERSION}")

    def ask_overwrite_origin(self):
        """Premier enregistrement d'un fichier ouvert : écraser l'original ou
        choisir un autre nom. Renvoie "over", "other" ou None (annulé)."""
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Question)
        box.setWindowTitle("Enregistrer")
        box.setText(f"Enregistrer par-dessus « {os.path.basename(self.origin_path)} » ?")
        box.setInformativeText(
            "Le fichier d'origine sera remplacé par la version préparée dans l'éditeur.")
        b_over = box.addButton("Écraser", QMessageBox.ButtonRole.DestructiveRole)
        b_other = box.addButton("Autre nom…", QMessageBox.ButtonRole.ActionRole)
        b_cancel = box.addButton("Annuler", QMessageBox.ButtonRole.RejectRole)
        set_tooltip(b_over,
            "Remplace le fichier d'origine par votre travail (pages choisies, "
            "ordre, retouches). L'ancienne version n'est pas conservée. "
            "L'écriture est sûre : le nouveau fichier est vérifié avant de "
            "remplacer l'ancien.")
        set_tooltip(b_other,
            "Ouvre la fenêtre pour choisir le nom et le dossier (proposition : "
            "« …-personnalise.pdf »). Le fichier d'origine reste intact.")
        set_tooltip(b_cancel, "Ne rien enregistrer pour l'instant et revenir à l'éditeur.")
        box.setDefaultButton(b_other)
        box.setEscapeButton(b_cancel)
        box.exec()
        clicked = box.clickedButton()
        if clicked is b_over:
            return "over"
        if clicked is b_other:
            return "other"
        return None

def cli_recto_verso(argv):
    """Mode sans fenêtre, appelé par le clic droit « Combiner en 1 seul PDF » :
    pose deux images sur une seule image (recto/verso), avec le MÊME rognage
    du blanc que le bouton « Combiner » de l'éditeur.
    Usage : pdf_page_picker.py --recto-verso SORTIE.jpg stack|side trim|notrim IMG1 IMG2
    Code de sortie 0 = SORTIE.jpg écrit."""
    if len(argv) != 5:
        print("usage: --recto-verso SORTIE.jpg stack|side trim|notrim IMG1 IMG2", file=sys.stderr)
        return 1
    out_path, layout, trim_mode, img1, img2 = argv
    append_flag = "+append" if layout == "side" else "-append"
    work = tempfile.mkdtemp(prefix="recto-verso-")
    try:
        sources, crops = [], []
        for i, src in enumerate((img1, img2)):
            # Redressement EXIF d'abord : le rognage travaille sur l'image telle qu'on la voit
            oriented = os.path.join(work, f"p{i}.png")
            r = subprocess.run(["convert", f"{src}[0]", "-auto-orient", "-background", "white",
                                "-alpha", "remove", "-alpha", "off", oriented],
                               capture_output=True, text=True, timeout=120)
            if r.returncode != 0 or not os.path.isfile(oriented):
                print(f"Image illisible : {src}\n{r.stderr[:300]}", file=sys.stderr)
                return 1
            crop = None
            if trim_mode == "trim":
                crop = content_crop_geometry(oriented, detect_image_dpi(src))
            sources.append(oriented)
            crops.append(crop)
        cmd = ["convert"]
        for path, crop in zip(sources, crops, strict=False):
            if crop:
                cmd += ["(", path, "-crop", crop, "+repage", ")"]
            else:
                cmd.append(path)
        cmd += ["-background", "white", "-gravity", "center", append_flag,
                "-quality", "92", out_path]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        if r.returncode != 0 or not os.path.isfile(out_path):
            print(r.stderr[:300], file=sys.stderr)
            return 1
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


ERROR_LOG = os.path.expanduser("~/.cache/dolphin-scripts/editeur-pdf-erreurs.log")
def log_error(exc_type, exc, tb):
    """Ajoute une erreur inattendue au fichier d'erreurs (et l'affiche dans le terminal)."""
    import traceback
    text = "".join(traceback.format_exception(exc_type, exc, tb))
    sys.stderr.write(text)
    try:
        import signalement
        text += signalement.contexte_erreur()          # mode « Enregistrer plus de détails » : dernières actions et état de l'éditeur
    except Exception:
        pass
    try:
        os.makedirs(os.path.dirname(ERROR_LOG), exist_ok=True)
        if os.path.exists(ERROR_LOG) and os.path.getsize(ERROR_LOG) > 200_000:
            os.remove(ERROR_LOG)                     # le fichier ne grossit pas indéfiniment
        with open(ERROR_LOG, "a", encoding="utf-8") as fh:
            fh.write(f"--- {datetime.datetime.now():%Y-%m-%d %H:%M:%S} · version {APP_VERSION} ---\n{text}\n")
    except OSError:
        pass


def install_error_log():
    """Une erreur dans une fenêtre ou un bouton n'arrête plus tout le programme (Qt le faisait) :
    elle est enregistrée dans ~/.cache/dolphin-scripts/editeur-pdf-erreurs.log et on continue."""
    def hook(exc_type, exc, tb):
        if issubclass(exc_type, KeyboardInterrupt):
            return
        log_error(exc_type, exc, tb)
        try:
            import traceback, signalement
            texte = "".join(traceback.format_exception_only(exc_type, exc))
            QTimer.singleShot(0, lambda: signalement.proposer_apres_erreur(QApplication.activeWindow(), texte))
        except Exception:
            pass
    sys.excepthook = hook


def main():
    """Point d'entrée : mode --recto-verso, ou ouverture de la fenêtre principale."""
    if len(sys.argv) > 1 and sys.argv[1] == "--recto-verso":
        sys.exit(cli_recto_verso(sys.argv[2:]))

    initial_files = []
    if len(sys.argv) < 2:
        pdf_path = None  # démarrage à vide (raccourci bureau, sans fichier de départ)
    else:
        pdf_path = sys.argv[1]
        if not os.path.isfile(pdf_path):
            print(f"Fichier introuvable : {pdf_path}", file=sys.stderr)
            sys.exit(1)
        # Plusieurs fichiers (clic droit > assembler) : ils sont tous
        # importés dans l'ordre reçu, à partir d'une grille vide.
        if len(sys.argv) > 2:
            initial_files = [p for p in sys.argv[1:] if os.path.isfile(p)]
            if len(initial_files) < len(sys.argv) - 1:
                print("Certains fichiers sont introuvables et seront ignorés.",
                      file=sys.stderr)
            if len(initial_files) > 1:
                pdf_path = None

    if shutil.which("qpdf") is None:
        print("ERREUR: qpdf n'est pas installé.", file=sys.stderr)
        print(__import__("projet").CONSEIL_PYQT, file=sys.stderr)
        sys.exit(2)

    utilise_avant = nouveautes.deja_utilise()       # à demander avant que ce lancement crée ses propres fichiers
    app = QApplication(sys.argv)
    apply_theme_mode(app, load_theme_mode())

    # AppImage : vérifie ce que le système a déjà (LibreOffice, scanner, impression, langues d'OCR) et propose d'ajouter
    # ce qui manque. Rien ne s'affiche si tout est présent, ni hors AppImage.
    if projet.APPIMAGE:
        try:
            import composants
            composants.verifier_au_demarrage()
        except Exception:
            log_error(*sys.exc_info())

    try:                    # après une mise à jour : « Ce qui change », une seule fois (rien pour une première utilisation)
        if not nouveautes.au_demarrage(utilise_avant):
            dons.au_demarrage(utilise_avant)          # une seule fenêtre par ouverture
    except Exception:
        log_error(*sys.exc_info())

    # Filet de sécurité : Qt6 refuse par défaut de décoder une image
    # dont la mémoire nécessaire dépasse ~256 Mo (protection anti
    # "bombe de décompression"), et le fait SILENCIEUSEMENT - le
    # QPixmap obtenu est juste vide (isNull()), sans exception ni
    # message dans l'appli. Un PDF avec une taille de page physique
    # aberrante peut suffire à déclencher ça (vu en pratique : une
    # page de 7234x10232 px après rendu à 140 ppp, ~280 Mo une fois
    # décodée). On désactive cette limite plutôt que de laisser des
    # miniatures se retrouver muettes sans explication.
    # N'existe que depuis Qt 6.8 : sans ce garde-fou, démarrage impossible
    # (AttributeError) sur une version plus ancienne.
    if hasattr(QImageReader, "setAllocationLimit"):
        QImageReader.setAllocationLimit(0)

    # Icône de la fenêtre/barre des tâches, si elle a été installée
    # (via l'option "Raccourci sur le Bureau") - sinon, tant pis,
    # KDE affichera son icône générique par défaut sans que ça casse
    # quoi que ce soit.
    # Identité de l'application pour KDE : sans elle, la barre des tâches range l'éditeur avec toute autre fenêtre
    # Python (regroupement sous « python3 », icône du premier ouvert).
    app.setDesktopFileName("editeur-pdf-avance")
    icon_path = os.path.expanduser("~/.local/share/icons/pdf-editor-icon.png")
    if not os.path.isfile(icon_path):
        icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pdf-editor-icon.png")
    if os.path.isfile(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    install_error_log()
    arret_brutal = False
    try:
        import signalement
        arret_brutal = signalement.demarrer_surveillance()
    except Exception:
        pass
    window = PdfPagePickerWindow(pdf_path, initial_files)
    QTimer.singleShot(4000, window.start_update_check)
    try:                    # AppImage sous KDE Plasma : présentation de la Boîte à outils Dolphin, une fois (2e lancement)
        if not projet.APPIMAGE:
            raise ImportError
        import proposition_boite
        QTimer.singleShot(7000, lambda: proposition_boite.au_demarrage(window))
    except ImportError:
        pass
    if arret_brutal:
        QTimer.singleShot(2500, lambda: signalement.proposer_apres_plantage(window))
    code = 0
    try:
        window.load_and_show()
    except BaseException:
        log_error(*sys.exc_info())
        code = 1
    # Sortie directe : l'arrêt normal de Python détruit la fenêtre et Qt dans un ordre qui fait
    # parfois planter (SEGV) à la fermeture ; le dossier temporaire est nettoyé à la main.
    try:
        window.work_dir_obj.cleanup()
    except Exception:
        erreur_ignoree()
    # Assistant IA : libère la mémoire du modèle tout de suite (Ollama le garderait sinon quelques minutes).
    if pdf_ai is not None and hasattr(pdf_ai, "unload_used_models"):
        try:
            pdf_ai.unload_used_models()
        except Exception:
            erreur_ignoree()
    try:
        sys.stdout.flush()
        sys.stderr.flush()
    except Exception:
        pass
    os._exit(code)


if __name__ == "__main__":
    main()
