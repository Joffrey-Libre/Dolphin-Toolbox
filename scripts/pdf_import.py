"""Import des fichiers (Boîte à outils Dolphin) : Ajouter, import de PDF / images / documents, réparation des PDF abîmés,
rendu robuste des pages (qpdf, ghostscript, PyMuPDF, pdfimages).

Ces méthodes ont été sorties de pdf_page_picker.py sans changer leur code ; la fenêtre principale
les reçoit en héritant de ImportMixin."""
import sys
import os
import subprocess
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from PyQt6.QtWidgets import QApplication, QFileDialog, QMenu, QMessageBox, QProgressDialog
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QImage, QPainter
except ImportError:
    print("ERREUR: python3-pyqt6 n'est pas installé.", file=sys.stderr)
    print(__import__("projet").CONSEIL_PYQT, file=sys.stderr)
    sys.exit(2)

import projet
from pdf_ui import pump_events
from pdf_render import (
    render_pages, render_pages_via_ghostscript, detect_image_dpi, short_path_id, get_pdf_page_count,
    render_pages_via_pdfimages, render_pages_via_pymupdf
)


def image_on_white(path, work_dir):
    """Image à fond transparent (PNG, WebP, GIF) : posée une fois pour toutes sur du blanc, comme une feuille. Sans cela, les
    outils de nettoyage prennent le vide pour du noir et faussent les couleurs. Renvoie le chemin à utiliser : celui de
    la copie, ou `path` quand l'image est opaque ou illisible. Le fichier d'origine n'est jamais modifié."""
    if os.path.splitext(path)[1].lower() not in (".png", ".webp", ".gif"):
        return path
    img = QImage(path)
    if img.isNull() or not img.hasAlphaChannel():
        return path
    flat = QImage(img.size(), QImage.Format.Format_RGB32)
    flat.setDotsPerMeterX(img.dotsPerMeterX())
    flat.setDotsPerMeterY(img.dotsPerMeterY())
    flat.fill(Qt.GlobalColor.white)
    painter = QPainter(flat)
    painter.drawImage(flat.rect(), img)
    painter.end()
    fd, out = tempfile.mkstemp(prefix="fond-blanc-", suffix=".png", dir=work_dir)
    os.close(fd)
    return out if flat.save(out, "PNG") else path


class ImportMixin:
    def force_gs_repair(self, src_path):
        """Force une réparation via ghostscript, même si qpdf a déjà
        annoncé un succès - utile quand qpdf réussit sa propre passe
        sans avoir réellement corrigé des données d'image corrompues
        à l'intérieur du PDF (ghostscript redessine tout le contenu,
        qpdf se contente de réorganiser la structure)."""
        work_dir = self.work_dir_obj.name
        gs_repaired_path = os.path.join(
            work_dir, f"repaired-gs-force-{short_path_id(src_path)}.pdf"
        )
        gs_result = subprocess.run(
            ["gs", "-sDEVICE=pdfwrite", "-dNOPAUSE", "-dBATCH", "-dQUIET",
             f"-o{gs_repaired_path}", src_path],
            capture_output=True, text=True, timeout=120
        )
        if gs_result.returncode == 0 and os.path.isfile(gs_repaired_path):
            self.repair_diagnostics.append(
                f"Réparation forcée de {os.path.basename(src_path)} (ghostscript, "
                f"après détection de miniatures suspectes malgré un succès qpdf) : réussie"
            )
            return gs_repaired_path
        self.repair_diagnostics.append(
            f"Réparation forcée de {os.path.basename(src_path)} (ghostscript) : ÉCHOUÉE"
        )
        return src_path

    def render_pages_robust(self, src_path, work_dir, name_prefix="page", tick=None):
        """Rend les pages avec vérification du résultat, en essayant
        jusqu'à 5 approches différentes et en gardant la meilleure :
        1) réparation qpdf puis rendu pdftoppm (rapide, cas courant)
        2) réparation ghostscript (nouveau PDF) puis rendu pdftoppm
        3) rendu direct par ghostscript, sans passer par pdftoppm/
           poppler du tout - un chemin de traitement totalement
           différent, utile quand les deux premières approches
           échouent sur des données d'image corrompues ;
        4) rendu direct par PyMuPDF (encore un autre moteur), s'il est installé ;
        5) extraction brute de l'image de chaque page (pdfimages), pour les
           scans dont la taille de page déclarée est corrompue.
        Pour les étapes 3 à 5, le PDF est reconstruit à partir de ces images,
        pour que le PDF final corresponde exactement à l'aperçu.
        On ne passe à l'étape suivante que si la précédente laisse des
        miniatures suspectes : soit un fichier anormalement petit
        (signe d'une page blanche malgré un éventuel code de retour
        'réussi'), soit carrément moins de pages produites que prévu
        (une page silencieusement absente du résultat, pas juste
        floue - plus rare, mais plus grave)."""
        SUSPICIOUS_SIZE = 3000  # octets - en dessous, on suspecte une page vide
        original = src_path
        src_path = self._open_protected(src_path, work_dir)    # PDF à mot de passe : copie déverrouillée
        if src_path is None:       # mot de passe refusé ou abandon : aucune page
            return original, [], None
        expected_pages = get_pdf_page_count(src_path)

        def count_suspicious(thumbs):
            if not thumbs:
                return 9999  # rien produit du tout : le pire des cas, quoi qu'il arrive
            size_issues = sum(1 for t in thumbs if os.path.getsize(t) < SUSPICIOUS_SIZE)
            if expected_pages is not None and len(thumbs) != expected_pages:
                # Des pages manquent carrément au résultat : plus
                # grave qu'une simple page floue, on pénalise fort
                # pour que l'escalade privilégie toujours une approche
                # qui produit le bon nombre de pages.
                missing = abs(expected_pages - len(thumbs))
                self.repair_diagnostics.append(
                    f"Attention : {len(thumbs)} page(s) obtenue(s) au lieu "
                    f"des {expected_pages} attendues pour {os.path.basename(src_path)}"
                )
                return size_issues + missing * 1000
            return size_issues

        # Étape 1 : qpdf + pdftoppm
        best_source = self.get_repaired_source(src_path)
        best_thumbs = render_pages(best_source, work_dir, name_prefix=name_prefix,
                                   tick=None if tick is None else (lambda done: tick(done, expected_pages)), pages=expected_pages)
        best_suspicious = count_suspicious(best_thumbs)

        # Étape 2 : ghostscript (nouveau PDF) + pdftoppm
        if best_thumbs and best_suspicious > 0:
            gs_source = self.force_gs_repair(src_path)
            if gs_source not in (best_source, src_path):
                gs_thumbs = render_pages(gs_source, work_dir, name_prefix=f"{name_prefix}gs", pages=expected_pages)
                gs_suspicious = count_suspicious(gs_thumbs)
                if gs_suspicious < best_suspicious:
                    best_source, best_thumbs, best_suspicious = gs_source, gs_thumbs, gs_suspicious
                    self.repaired_cache[src_path] = gs_source

        # Étape 3 : rendu direct par ghostscript (sans pdftoppm)
        if best_suspicious > 0:
            direct_thumbs = render_pages_via_ghostscript(src_path, work_dir, name_prefix=f"{name_prefix}direct")
            direct_suspicious = count_suspicious(direct_thumbs) if direct_thumbs else 999
            if direct_thumbs and direct_suspicious < best_suspicious:
                # Le rendu direct corrige l'affichage, mais pour que le
                # PDF final soit cohérent avec ce qu'on voit à l'écran,
                # il faut aussi reconstruire un PDF à partir de CES
                # MÊMES images (sinon la création finale utiliserait
                # encore les données d'origine potentiellement
                # corrompues, même si l'aperçu semble correct).
                rasterized_pdf = os.path.join(work_dir, f"{name_prefix}-rasterized.pdf")
                convert_result = subprocess.run(
                    ["convert", "-density", "140"] + direct_thumbs + [rasterized_pdf],
                    capture_output=True, timeout=120
                )
                if convert_result.returncode == 0 and os.path.isfile(rasterized_pdf):
                    self.repair_diagnostics.append(
                        f"Rendu direct par ghostscript pour {os.path.basename(src_path)} : "
                        f"utilisé en dernier recours (aperçu ET PDF final reconstruits "
                        f"à partir de ce rendu)"
                    )
                    best_source = rasterized_pdf
                    best_thumbs = direct_thumbs
                    best_suspicious = direct_suspicious
                    self.repaired_cache[src_path] = rasterized_pdf

        # Étape 4 : rendu direct par PyMuPDF (encore un moteur différent)
        if best_suspicious > 0:
            mupdf_thumbs = render_pages_via_pymupdf(src_path, work_dir, name_prefix=f"{name_prefix}mupdf")
            mupdf_suspicious = count_suspicious(mupdf_thumbs) if mupdf_thumbs else 999
            if mupdf_thumbs and mupdf_suspicious < best_suspicious:
                rasterized_pdf = os.path.join(work_dir, f"{name_prefix}-rasterized-mupdf.pdf")
                convert_result = subprocess.run(
                    ["convert", "-density", "140"] + mupdf_thumbs + [rasterized_pdf],
                    capture_output=True, timeout=120
                )
                if convert_result.returncode == 0 and os.path.isfile(rasterized_pdf):
                    self.repair_diagnostics.append(
                        f"Rendu direct par PyMuPDF pour {os.path.basename(src_path)} : "
                        f"utilisé en dernier recours (aperçu ET PDF final reconstruits "
                        f"à partir de ce rendu)"
                    )
                    best_source = rasterized_pdf
                    best_thumbs = mupdf_thumbs
                    best_suspicious = mupdf_suspicious
                    self.repaired_cache[src_path] = rasterized_pdf

        # Étape 5 : extraction directe des images intégrées (sans
        # jamais passer par un rendu de page) - contourne les PDF
        # dont la taille de PAGE déclarée est corrompue/démesurée
        # (cause probable du "Bogus memory allocation size"), utile
        # quand l'image elle-même est intacte mais la géométrie de
        # page qui l'entoure ne l'est pas.
        if best_suspicious > 0:
            extracted_thumbs = render_pages_via_pdfimages(src_path, work_dir, name_prefix=f"{name_prefix}extract")
            extracted_suspicious = count_suspicious(extracted_thumbs) if extracted_thumbs else 999
            if extracted_thumbs and extracted_suspicious < best_suspicious:
                rasterized_pdf = os.path.join(work_dir, f"{name_prefix}-rasterized-extract.pdf")
                convert_result = subprocess.run(
                    ["convert", "-density", "150"] + extracted_thumbs + [rasterized_pdf],
                    capture_output=True, timeout=120
                )
                if convert_result.returncode == 0 and os.path.isfile(rasterized_pdf):
                    self.repair_diagnostics.append(
                        f"Extraction directe des images pour {os.path.basename(src_path)} : "
                        f"utilisée en dernier recours (aperçu ET PDF final reconstruits "
                        f"à partir de ces images extraites)"
                    )
                    best_source = rasterized_pdf
                    best_thumbs = extracted_thumbs
                    self.repaired_cache[src_path] = rasterized_pdf

        # Si, malgré les 5 méthodes essayées, le résultat final n'a
        # toujours pas le bon nombre de pages, on le signale
        # explicitement à l'appelant plutôt que de laisser utiliser
        # silencieusement ce "moins pire" résultat - un nombre de
        # pages erroné dans le PDF final est trop grave pour passer
        # inaperçu (pages manquantes ou mal associées).
        mismatch = None
        if expected_pages is not None and len(best_thumbs) != expected_pages:
            mismatch = (expected_pages, len(best_thumbs))

        return best_source, best_thumbs, mismatch

    def get_repaired_source(self, src_path):
        """Relit et réécrit proprement un PDF source avant de
        l'utiliser - corrige souvent les structures internes un peu
        abîmées (avertissements 'xref stream', 'object stream
        impossibly large', 'Bogus memory allocation size'...) que
        pdftoppm/qpdf refusent parfois de lire correctement telles
        quelles. Si qpdf échoue (corruption trop sévère, 'unable to
        find page tree'...), on tente un second moteur de lecture PDF
        différent (ghostscript), parfois plus tolérant sur des
        fichiers très abîmés. Le résultat est mis en cache (sur toute
        la durée de vie de la fenêtre) pour ne réparer qu'une seule
        fois chaque fichier, que ce soit pour les miniatures ou pour
        la création finale."""
        if src_path in self.repaired_cache:
            return self.repaired_cache[src_path]

        work_dir = self.work_dir_obj.name
        repaired_path = os.path.join(
            work_dir, f"repaired-{short_path_id(src_path)}.pdf"
        )
        result = subprocess.run(
            ["qpdf", src_path, repaired_path],
            capture_output=True, text=True, timeout=60
        )
        success = result.returncode in (0, 3) and os.path.isfile(repaired_path)
        self.repair_diagnostics.append(
            f"Réparation de {os.path.basename(src_path)} (qpdf) : "
            f"code retour {result.returncode}, "
            f"{'réussie' if success else 'échouée'}"
        )
        if success:
            self.repaired_cache[src_path] = repaired_path
            return repaired_path

        # Filet de secours : ghostscript, moteur différent
        gs_repaired_path = os.path.join(
            work_dir, f"repaired-gs-{short_path_id(src_path)}.pdf"
        )
        gs_result = subprocess.run(
            ["gs", "-sDEVICE=pdfwrite", "-dNOPAUSE", "-dBATCH", "-dQUIET",
             f"-o{gs_repaired_path}", src_path],
            capture_output=True, text=True, timeout=120
        )
        gs_success = gs_result.returncode == 0 and os.path.isfile(gs_repaired_path)
        self.repair_diagnostics.append(
            f"Réparation de {os.path.basename(src_path)} (ghostscript, "
            f"filet de secours) : code retour {gs_result.returncode}, "
            f"{'réussie' if gs_success else 'ÉCHOUÉE - original utilisé tel quel'}"
        )
        if gs_success:
            self.repaired_cache[src_path] = gs_repaired_path
            return gs_repaired_path
        self.repaired_cache[src_path] = src_path  # échec : on retente avec l'original
        return src_path

    def import_files(self):
        """Bouton « Ajouter » : choisir des fichiers à importer."""
        files, _ = QFileDialog.getOpenFileNames(
            self, "Importer des pages (PDF, images ou documents)", "",
            "Fichiers pris en charge (*.pdf *.jpg *.jpeg *.png *.gif *.webp *.bmp *.docx *.odt *.txt);;"
            "Tous les fichiers (*)"
        )
        if not files:
            return
        self.import_paths(files)

    # --- Glisser-déposer de fichiers depuis le gestionnaire de fichiers ---
    DROP_EXTS = (".pdf", ".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".docx", ".odt", ".txt")

    def _dropped_files(self, mime):
        """Fichiers locaux d'un glisser-déposer (dans l'ordre reçu), séparés en (acceptés, ignorés)."""
        good, skipped = [], []
        for url in (mime.urls() if mime.hasUrls() else []):
            path = url.toLocalFile()
            if not path:
                continue
            if os.path.isfile(path) and path.lower().endswith(self.DROP_EXTS):
                good.append(path)
            else:
                skipped.append(os.path.basename(path.rstrip("/")) or path)
        return good, skipped

    def dragEnterEvent(self, event):
        if self._dropped_files(event.mimeData())[0] and not getattr(self, "_drop_busy", False):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        event.acceptProposedAction()

    def dropEvent(self, event):
        """Fichiers déposés sur la fenêtre : même import que le bouton « Ajouter »."""
        good, _skipped = self._dropped_files(event.mimeData())
        if not good or getattr(self, "_drop_busy", False):
            event.ignore()
            return
        event.acceptProposedAction()
        self._import_from_mime(event.mimeData())

    def _clipboard_kind(self):
        """Ce que contient le presse-papiers d'utilisable : « files » (fichiers copiés dans Dolphin), « image »
        (capture d'écran, image copiée depuis un navigateur…) ou None. Des fichiers passent avant une image."""
        mime = QApplication.clipboard().mimeData()
        if mime is None:
            return None
        if self._dropped_files(mime)[0]:
            return "files"
        if mime.hasImage():
            return "image"
        return None

    def paste_files(self):
        """Ctrl+V : importe les fichiers copiés dans le gestionnaire de fichiers (Dolphin : clic droit > Copier)
        ou l'image copiée (capture Spectacle…), qui devient une page."""
        if getattr(self, "_drop_busy", False):
            return
        kind = self._clipboard_kind()
        if kind is None:
            QMessageBox.information(
                self, "Rien à coller",
                "Rien à coller.\n\nCopiez d'abord des fichiers dans votre gestionnaire de fichiers, ou une image (par exemple "
                "une capture d'écran), puis revenez ici faire Ctrl + V." if projet.APPIMAGE else
                "Rien à coller.\n\nCopiez d'abord des fichiers dans Dolphin (clic droit sur un ou plusieurs "
                "fichiers, « Copier »), ou une image (par exemple une capture avec Spectacle : « Copier »), "
                "puis revenez ici faire Ctrl + V.")
            return
        if kind == "image":
            self._paste_image()
            return
        self._import_from_mime(QApplication.clipboard().mimeData())

    def _paste_image(self):
        """Enregistre l'image du presse-papiers en PNG dans le dossier de travail et l'importe comme une page."""
        image = QApplication.clipboard().image()
        if image.isNull():
            QMessageBox.information(self, "Rien à coller", "L'image copiée n'a pas pu être lue.")
            return
        self._paste_count = getattr(self, "_paste_count", 0) + 1
        path = os.path.join(self.work_dir_obj.name, f"image-collee-{self._paste_count}.png")
        if not image.save(path, "PNG"):
            QMessageBox.warning(self, "Coller une image", "L'image copiée n'a pas pu être enregistrée.")
            return
        self._drop_busy = True
        try:
            self.import_paths([path])
        finally:
            self._drop_busy = False

    def grid_menu(self, pos):
        """Clic droit sur le fond de la grille (pas sur une page) : ajouter ou coller des fichiers."""
        container = self.grid_scroll.widget()
        if container.childAt(pos) is not None and container.childAt(pos) is not self.grid_hint:
            return
        menu = QMenu(self)
        a_add = menu.addAction("Ajouter des fichiers…")
        kind = self._clipboard_kind()
        a_paste = menu.addAction(("Coller l'image copiée" if kind == "image" else "Coller les fichiers copiés") + "\tCtrl+V")
        a_paste.setEnabled(kind is not None and not getattr(self, "_drop_busy", False))
        chosen = menu.exec(container.mapToGlobal(pos))
        if chosen is a_add:
            self.import_files()
        elif chosen is a_paste:
            self.paste_files()

    def update_grid_hint(self):
        """Grille vide : une ligne discrète dit comment y mettre des pages (sinon on ne le devine pas)."""
        hint = getattr(self, "grid_hint", None)
        if hint is None or self.grid_scroll is None:
            return
        container = self.grid_scroll.widget()
        hint.setVisible(not self.cards)
        if not self.cards:
            hint.setGeometry(container.rect().adjusted(24, 24, -24, -24))
            hint.raise_()

    def _import_from_mime(self, mime):
        """Importe les fichiers acceptés d'un dépôt ou du presse-papiers ; signale ceux qui sont ignorés."""
        good, skipped = self._dropped_files(mime)
        self._drop_busy = True
        try:
            self.import_paths(good)
        finally:
            self._drop_busy = False
        if skipped:
            QMessageBox.information(
                self, "Fichiers ignorés",
                "Ces éléments n'ont pas été importés (dossier ou type non pris en charge) :\n\n" + "\n".join(skipped[:12]))

    def import_paths(self, files):
        """Importe une liste de fichiers (PDF, images, documents) dans la
        grille, dans l'ordre donné. Utilisé par le bouton d'import ET par
        le lancement avec plusieurs fichiers (clic droit > assembler)."""
        if not files:
            return

        DOCUMENT_EXTS = {".docx", ".odt", ".txt"}
        was_empty = not self.page_entries

        STEP = 1000                    # une barre qui avance aussi à l'intérieur d'un long document
        progress = QProgressDialog("Import en cours...", None, 0, len(files) * STEP, self)
        progress.setWindowTitle("Import de pages")
        progress.setWindowModality(Qt.WindowModality.WindowModal)     # pas de clic ailleurs pendant l'import
        progress.setCancelButton(None)
        progress.setMinimumDuration(0)
        progress.show()
        pump_events(200)

        work_dir = self.work_dir_obj.name
        added_count = 0
        errors = []
        new_ids = []            # pages ajoutées ici : leur orientation sera vérifiée en arrière-plan

        for i, filepath in enumerate(files):
            ext = os.path.splitext(filepath)[1].lower()
            delay_note = "\n(peut prendre quelques secondes pour un PDF difficile)" if ext == ".pdf" else ""
            progress.setLabelText(f"Import en cours...\n{os.path.basename(filepath)}{delay_note}")
            progress.setValue(i * STEP)
            pump_events(80)

            actual_pdf_path = None

            if ext == ".pdf":
                actual_pdf_path = filepath
            elif ext in DOCUMENT_EXTS:
                # Convertit d'abord en PDF temporaire via LibreOffice
                # (même mécanisme que "Convertir en PDF"), puis traite
                # le résultat comme un import de PDF classique.
                # Un sous-dossier PAR fichier : deux documents de même nom
                # (a/rapport.txt et b/rapport.txt, ou rapport.docx et
                # rapport.odt) donnaient le même work_dir/rapport.pdf, et le
                # second import réutilisait silencieusement le contenu du
                # premier (cache de réparation indexé sur le chemin).
                conv_dir = tempfile.mkdtemp(prefix="convert-", dir=work_dir)
                # Profil LibreOffice isolé : sans lui, la conversion échoue
                # en silence si une fenêtre LibreOffice est déjà ouverte.
                lo_profile = os.path.join(work_dir, "lo-profile")
                import office
                lo_args = ["--headless", f"-env:UserInstallation=file://{lo_profile}",
                           "--convert-to", "pdf", filepath, "--outdir", conv_dir]
                result = subprocess.run(
                    office.commande_libreoffice(lo_args) or (["libreoffice"] + lo_args),
                    capture_output=True, timeout=180
                )
                converted_name = os.path.splitext(os.path.basename(filepath))[0] + ".pdf"
                converted_path = os.path.join(conv_dir, converted_name)
                if result.returncode == 0 and os.path.isfile(converted_path):
                    actual_pdf_path = converted_path
                else:
                    errors.append(os.path.basename(filepath))
                    continue
            else:
                # Image : elle occupe une page entière à elle seule.
                # On tente de lire la vraie résolution enregistrée
                # dans l'image (la plupart des vrais scanners
                # l'indiquent correctement) ; à défaut d'info fiable,
                # on retombe sur une valeur par défaut prudente.
                entry_id = self.next_entry_id
                self.next_entry_id += 1
                page_path = image_on_white(filepath, work_dir)
                self.page_entries[entry_id] = {
                    "thumb_path": page_path,
                    "source_path": page_path,
                    "source_page": None,
                    "is_image": True,
                    "rotation": 0,
                    "dpi": detect_image_dpi(filepath),
                }
                self.add_card_to_grid(entry_id, page_path)
                new_ids.append(entry_id)
                added_count += 1
                continue

            # Répare le PDF avant de générer ses miniatures, avec
            # vérification du résultat - même logique que pour le PDF
            # principal (voir load_and_show), mais on rejette juste ce
            # fichier plutôt que tout l'import en cours.
            prefix = f"import{self.next_entry_id}"
            def page_tick(done, total, i=i, filepath=filepath):
                """Avance la barre page par page pendant le rendu et laisse la fenêtre répondre."""
                if total:
                    progress.setLabelText(f"Import en cours...\n{os.path.basename(filepath)}\n\nPage {min(done, total)} sur {total}")
                    progress.setValue(i * STEP + int(STEP * min(done, total) / total))
                pump_events(1)
            repaired_pdf_path, thumbs, mismatch = self.render_pages_robust(
                actual_pdf_path, work_dir, name_prefix=prefix, tick=page_tick
            )
            if not thumbs and not mismatch:
                errors.append(f"{os.path.basename(filepath)} (aucune page obtenue : mot de passe non fourni ou fichier illisible)")
                continue
            if mismatch:
                expected, got = mismatch
                errors.append(
                    f"{os.path.basename(filepath)} (nombre de pages "
                    f"incohérent : {got} obtenue(s) au lieu de {expected} "
                    f"attendues - fichier ignoré)"
                )
                continue
            for page_i, thumb_path in enumerate(thumbs):
                entry_id = self.next_entry_id
                self.next_entry_id += 1
                self.page_entries[entry_id] = {
                    "thumb_path": thumb_path,
                    "source_path": repaired_pdf_path,
                    "source_page": page_i + 1,
                    "is_image": False,
                    "rotation": 0,
                }
                self.add_card_to_grid(entry_id, thumb_path, placer=False)
                new_ids.append(entry_id)
                added_count += 1
            self.relayout_grid()

        progress.setValue(len(files) * STEP)
        self.update_subheader()
        if self.finish_remove_wm:
            self._sync_wm_thumbs()      # les pages importées montrent aussi la version sans filigrane

        if errors:
            QMessageBox.warning(
                self, "Import terminé avec des erreurs",
                f"{added_count} page(s) ajoutée(s).\n\n"
                f"Fichiers non importés :\n" + "\n".join(errors[:10])
            )

        if added_count == 0:
            QMessageBox.warning(self, "Import", "Aucune page n'a pu être importée.")
        else:
            if was_empty and self._auto_name:
                self._adopt_name_of(files[0])
            self.start_auto_orient(new_ids)

    def _adopt_name_of(self, first_file):
        """Nouveau document resté sous le nom par défaut : il prend le nom (et le dossier) du premier
        fichier ajouté. Le fichier d'origine n'est jamais écrasé : l'enregistrement propose « nom-personnalise.pdf »."""
        self._auto_name = False
        base = os.path.splitext(os.path.basename(first_file))[0]
        self.pdf_path = os.path.join(os.path.dirname(os.path.abspath(first_file)), base + ".pdf")
        self._title_base = f"{base}.pdf (nouveau)"
        self.refresh_title()
