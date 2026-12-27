"""Création du PDF final, côté fenêtre (Boîte à outils Dolphin) : Créer le PDF / Enregistrer, vérification avant création,
finitions (numéros, filigrane), sécurité (mot de passe), formulaire, réparation, protection contre l'écrasement, message de fin.

Ces méthodes ont été sorties de pdf_page_picker.py sans changer leur code (version 0.13.90) ; la fenêtre principale
les reçoit en héritant de CreateMixin."""
import sys
import os
import shutil
import subprocess
import tempfile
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
    import pdf_forms_ui          # remplir un formulaire (cerfa…) : fenêtre + moteur
except ImportError:
    pdf_forms_ui = None          # sans lui, le bouton Formulaire n'apparaît pas

try:
    from PyQt6.QtWidgets import QApplication, QCheckBox, QDialog, QFileDialog, QInputDialog, QLineEdit, QMessageBox, QProgressDialog
    from PyQt6.QtCore import QProcess, QTimer, Qt
    from PyQt6.QtGui import QImageReader, QPainter, QPixmap
except ImportError:
    print("ERREUR: python3-pyqt6 n'est pas installé.", file=sys.stderr)
    print(__import__("projet").CONSEIL_PYQT, file=sys.stderr)
    sys.exit(2)

from pdf_ui import Busy
from pdf_dialogs import FinishDialog, SecurityDialog, SignatureDialog
from pdf_annot import _sig_path, list_signatures
from pdf_render import get_pdf_page_count, pdf_small_pages, render_pages, short_path_id


class CreateMixin:
    """Méthodes de création du PDF de PdfPagePickerWindow."""

    def _detach_sources(self, target):
        """Avant d'écraser `target` : toute page qui lit encore ce fichier
        passe sur une copie de travail, pour ne pas lire un fichier réécrit."""
        copy = None
        for store in (self.page_entries, self.original_entries):
            for entry in store.values():
                if entry.get("source_path") == target and not entry.get("is_image"):
                    if copy is None:
                        copy = os.path.join(self.work_dir_obj.name,
                                            f"detached-{short_path_id(target)}.pdf")
                        shutil.copy2(target, copy)
                    entry["source_path"] = copy
        for key, value in list(self.repaired_cache.items()):
            if value == target and copy is not None:
                self.repaired_cache[key] = copy
        self.repaired_cache.pop(target, None)   # une future réimportation relit le fichier

    def save_pdf(self, _checked=False):
        """Bouton « Enregistrer » (Ctrl+S) : réécrit directement le dernier
        PDF écrit, sans question. Au premier enregistrement d'un fichier
        ouvert : propose d'écraser l'original ou de choisir un autre nom."""
        if not self.last_output and self.origin_path and os.path.isfile(self.origin_path):
            if not self.get_visible_order():
                return
            choice = self.ask_overwrite_origin()
            if choice is None:
                return
            if choice == "over":
                self.create_pdf(quick=True, target=self.origin_path)
                return
        self.create_pdf(quick=True)

    _skip_open_after_save = False        # case « Ne plus me le proposer » : valable pour la session seulement

    def _offer_open_after_save(self, output_path):
        """Après « Enregistrer » : même petite fenêtre que « Créer le PDF » (continuer / Okular / fermer)."""
        if self._skip_open_after_save:
            return
        box = QMessageBox(self)
        box.setWindowTitle("Enregistré")
        box.setIcon(QMessageBox.Icon.Information)
        box.setText(f"PDF enregistré :\n{output_path}")
        okular_btn = None
        if shutil.which("okular"):
            okular_btn = box.addButton("Ouvrir avec Okular", QMessageBox.ButtonRole.ActionRole)
        keep_btn = box.addButton("Continuer à travailler", QMessageBox.ButtonRole.RejectRole)
        close_btn = box.addButton("Fermer", QMessageBox.ButtonRole.AcceptRole)
        box.setDefaultButton(keep_btn)
        check = QCheckBox("Ne plus me le proposer pour les prochains enregistrements")
        box.setCheckBox(check)
        box.exec()
        if check.isChecked():
            self._skip_open_after_save = True
        clicked = box.clickedButton()
        if okular_btn is not None and clicked is okular_btn:
            QProcess.startDetached("okular", [output_path])
        elif clicked is close_btn:
            self.accept()

    def show_saved_message(self, output_path, count):
        """Message « ✓ Enregistré à … » dans la barre d'état."""
        stamp = datetime.datetime.now().strftime("%H:%M:%S")
        notes = self._finish_notes()
        suffix = " — " + ", ".join(notes) if notes else ""
        self.status_saved.setText(f"✓ Enregistré à {stamp} — {os.path.basename(output_path)} ({count} page(s)){suffix}")

    CONFIRM_CREATE_FILE = os.path.expanduser("~/.config/dolphin-scripts/pdf_editor_confirm_create.txt")

    def _confirm_create(self, visible_order):
        """Dernière vérification avant « Créer le PDF » : combien de pages seront incluses, lesquelles sont
        laissées de côté (numéros de la grille). Renvoie False si l'utilisateur veut vérifier d'abord.
        Quand des pages ne sont pas cochées, l'avertissement s'affiche toujours ; sinon la case
        « Ne plus me demander » peut le couper (supprimer le fichier CONFIRM_CREATE_FILE pour le remettre)."""
        total = len([e for e in self.grid_order if e in self.cards])
        left = [i + 1 for i, e in enumerate(self.grid_order) if e in self.cards and e not in visible_order]
        if not left:
            try:
                with open(self.CONFIRM_CREATE_FILE, encoding="utf-8") as f:
                    if f.read().strip() == "off":
                        return True
            except OSError:
                pass
        n = len(visible_order)
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Warning if left else QMessageBox.Icon.Question)
        box.setWindowTitle("Vérifier avant de créer le PDF")
        txt = f"<b>Le PDF contiendra {n} page(s) sur {total}.</b><br><br>"
        if left:
            shown = ", ".join(str(i) for i in left[:40]) + (" …" if len(left) > 40 else "")
            txt += (f"⚠ <b>{len(left)} page(s) ne sont pas cochées</b> et ne seront <b>pas</b> dans le PDF : {shown}.<br><br>")
        else:
            txt += "Toutes les pages sont cochées.<br><br>"
        txt += "Avez-vous vérifié les pages cochées et leur ordre (colonne « Ordre final ») ?"
        box.setTextFormat(Qt.TextFormat.RichText)
        box.setText(txt)
        create = box.addButton("Créer le PDF", QMessageBox.ButtonRole.AcceptRole)
        check = box.addButton("Vérifier d'abord", QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(check)
        box.setEscapeButton(check)
        ask_again = None
        if not left:
            ask_again = QCheckBox("Ne plus me demander quand toutes les pages sont cochées")
            box.setCheckBox(ask_again)
        box.exec()
        if box.clickedButton() is not create:
            return False
        if ask_again is not None and ask_again.isChecked():
            try:
                os.makedirs(os.path.dirname(self.CONFIRM_CREATE_FILE), exist_ok=True)
                with open(self.CONFIRM_CREATE_FILE, "w", encoding="utf-8") as f:
                    f.write("off")
            except OSError:
                pass
        return True

    def create_pdf(self, _checked=False, quick=False, target=None):
        """Crée le PDF des pages cochées. quick : sans question (Ctrl+S) ; target : fichier imposé.
        Le fichier est d'abord écrit à côté, vérifié, puis remplace l'ancien : jamais de fichier à moitié écrit."""
        visible_order = self.get_visible_order()
        if not visible_order:
            return
        if not self._confirm_create(visible_order):
            return

        last = getattr(self, "last_output", None)
        if target:
            output_path = target
            self._detach_sources(target)
        elif quick and last and os.path.isdir(os.path.dirname(last)):
            output_path = last
        else:
            base = os.path.splitext(self.pdf_path)[0]
            default_name = last or f"{base}-personnalise.pdf"
            output_path, _ = QFileDialog.getSaveFileName(
                self, "Enregistrer le PDF personnalisé", default_name, "PDF (*.pdf)"
            )
            if not output_path:
                return

        if pdf_finish is not None and not self._confirm_protected_overwrite(output_path):
            return
        final_path = output_path
        tmp_path = final_path + ".tmp-save.pdf"     # même dossier : remplacement atomique
        try:
            self._create_pdf_run(tmp_path, final_path, visible_order, quick)
        except subprocess.TimeoutExpired as exc:
            self._pdf_failure(
                "Une étape a pris trop de temps et a été interrompue "
                f"({os.path.basename(str(exc.cmd[0])) if exc.cmd else 'commande externe'}). "
                "Essayez avec moins de pages, sans compression, ou réessayez.", exc)
        except Exception as exc:    # noqa: BLE001 - jamais de plantage, jamais de perte
            self._pdf_failure(f"Erreur inattendue pendant la création du PDF : {exc}", exc)
        finally:
            for suffix in ("", ".cleaned.pdf", ".normalized.pdf", ".compressed.pdf", ".marques.pdf", ".securite.pdf", ".sanswm.pdf", ".sansactions.pdf"):
                try:
                    os.remove(tmp_path + suffix)
                except OSError:
                    pass

    # ── Finitions et sécurité (numéros, filigrane, mot de passe) ──────
    # Les réglages vivent dans self.finish_numbering / finish_watermark / security ;
    # le travail réel est fait par pdf_finish.py, appelé par _create_pdf_run_inner.
    def _refresh_finish_buttons(self):
        """Texte des deux boutons : « Finitions (2) » quand des réglages sont actifs."""
        if self.finish_btn is None:
            return
        n = pdf_finish.count_finish(self.finish_numbering, self.finish_watermark, self.finish_remove_wm)
        self.finish_btn.setText(f"Finitions ({n})" if n else "Finitions")
        m = pdf_finish.count_security(self.security)
        self.security_btn.setText(f"Sécurité ({m})" if m else "Sécurité")

    def _page_size_pt(self, entry, rotated=True):
        """Taille (largeur, hauteur en points) qu'aura la page dans le PDF final : A4 si
        « Pages A4 » est coché, sinon d'après la miniature (ou la résolution de l'image).
        rotated=False : sans tenir compte de la rotation (miniature affichée telle quelle)."""
        a4 = (595.28, 841.89)
        if entry["is_image"]:
            size = QImageReader(entry["source_path"]).size()
            scale = 72.0 / (entry.get("dpi") or 150)
        else:
            size = QImageReader(entry["thumb_path"]).size()
            scale = 72.0 / 140          # miniatures de PDF : environ 140 ppp
        w, h = (size.width() * scale, size.height() * scale) if size.isValid() else a4
        if rotated and entry.get("rotation", 0) % 360 in (90, 270):
            w, h = h, w
        if self.normalize_checkbox.isChecked():
            w, h = a4 if w <= h else (a4[1], a4[0])
        return w, h

    def _finish_preview_pages(self):
        """Pour l'aperçu des Finitions : (miniature, rotation, largeur pt, hauteur pt)
        de chaque page du PDF final, dans l'ordre."""
        pages = []
        for entry_id in self.get_visible_order():
            entry = self.page_entries[entry_id]
            w, h = self._page_size_pt(entry)
            pages.append((entry["thumb_path"], entry.get("rotation", 0) % 360, w, h))
        return pages

    def _refresh_card_marks(self, visible, show_marks, wm_pages):
        """Numéros / filigrane sur les cartes de la grille : seulement sur les pages cochées
        (les autres ne seront pas dans le PDF), avec leur numéro dans « Ordre final »."""
        ranks = {eid: i for i, eid in enumerate(visible, start=1)}
        for entry_id, card in self.cards.items():
            entry = self.page_entries.get(entry_id)
            if not show_marks or entry is None or entry_id not in ranks:
                card.marks.set_info(None)
                continue
            key = (entry["thumb_path"], entry.get("rotation", 0), self.normalize_checkbox.isChecked())
            size = self._card_sizes.get(key)
            if size is None:
                size = self._card_sizes[key] = self._page_size_pt(entry, rotated=False)
            card.marks.set_info({
                "rank": ranks[entry_id], "total": len(visible), "numbering": self.finish_numbering,
                "watermark": self.finish_watermark, "wm_pages": wm_pages, "w_pt": size[0], "h_pt": size[1]})

    def _marked_thumb(self, thumb, entry, rank, total, wm_pages):
        """Miniature de « Ordre final » avec les numéros / le filigrane dessinés dessus
        (comme dans le PDF final). Ne modifie aucun fichier."""
        w_pt, h_pt = self._page_size_pt(entry, rotated=False)
        out = QPixmap(thumb)
        painter = QPainter(out)
        painter.scale(out.width() / w_pt, out.height() / h_pt)
        pdf_finish.draw_marks(painter, w_pt, h_pt, rank, total, self.finish_numbering,
                              self.finish_watermark, wm_pages)
        painter.end()
        return out

    def open_finish_dialog(self):
        """Bouton « Finitions »."""
        pages = self._finish_preview_pages()
        if not pages:
            return
        dlg = FinishDialog(self, self.finish_numbering, self.finish_watermark, pages, self.finish_remove_wm,
                           anciens_numeros=bool(self._sources_numerotees()))
        if dlg.exec() == QDialog.DialogCode.Accepted:
            if dlg.retirer_numeros:
                self._retirer_anciens_numeros()
            self.finish_numbering, self.finish_watermark = dlg.numbering, dlg.watermark
            self.finish_remove_wm = dlg.remove
            self._refresh_finish_buttons()
            self._sync_wm_thumbs()         # grille : vignettes sans (ou avec) le filigrane existant
            self.refresh_order_list()      # les vignettes d'« Ordre final » montrent le résultat

    def _sync_wm_thumbs(self):
        """Quand « Retirer le filigrane déjà présent » est coché, les vignettes montrent déjà
        la page sans filigrane (aperçu fidèle du PDF final) ; décoché, elles reviennent
        telles qu'elles étaient. Ne touche que les pages venant d'un PDF et pas retouchées ;
        le PDF final, lui, est toujours fait à partir du fichier source."""
        if pdf_finish is None:
            return
        want = bool(self.finish_remove_wm)
        work_dir = self.work_dir_obj.name
        cache = self.__dict__.setdefault("_nowm_cache", {})     # source_path -> miniatures sans filigrane (ou None)
        changed = False
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            for entry_id, entry in self.page_entries.items():
                if entry.get("is_image") or not entry.get("source_page"):
                    continue
                if entry_id in self.modified_entries:
                    continue
                if want and "thumb_wm" not in entry:
                    src = entry["source_path"]
                    if src not in cache:
                        cache[src] = None
                        clean = os.path.join(work_dir, f"sanswm-{len(cache)}.pdf")
                        try:
                            if pdf_finish.remove_watermarks(src, clean):
                                thumbs = render_pages(clean, work_dir, name_prefix=f"nowm{len(cache)}")
                                if len(thumbs) == get_pdf_page_count(src):
                                    cache[src] = thumbs
                        except Exception:       # noqa: BLE001 - l'aperçu est un confort, jamais bloquant
                            cache[src] = None
                    thumbs = cache[src]
                    page = entry["source_page"] - 1
                    if thumbs and 0 <= page < len(thumbs):
                        entry["thumb_wm"] = entry["thumb_path"]
                        entry["thumb_path"] = thumbs[page]
                        changed = True
                        self._reload_card_thumb(entry_id, entry)
                elif not want and "thumb_wm" in entry:
                    entry["thumb_path"] = entry.pop("thumb_wm")
                    changed = True
                    self._reload_card_thumb(entry_id, entry)
        finally:
            QApplication.restoreOverrideCursor()
        if changed:
            self._card_sizes.clear()

    def _reload_card_thumb(self, entry_id, entry):
        card = self.cards.get(entry_id)
        if card is not None:
            card.reload_thumbnail(entry["thumb_path"])
            card.set_rotation(entry.get("rotation", 0) or 0)

    def open_security_dialog(self):
        """Bouton « Sécurité »."""
        dlg = SecurityDialog(self, self.security)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.security = dlg.security
            self._refresh_finish_buttons()

    def form_source_for(self, eid):
        """Fichier PDF d'où vient la page eid (pour la remplir comme formulaire), ou None pour une image."""
        entry = self.page_entries.get(eid) or {}
        src = entry.get("source_path")
        if entry.get("is_image") or not src or not os.path.isfile(src) or not src.lower().endswith(".pdf"):
            return None
        for original, repaired in self.repaired_cache.items():      # la page vient d'une copie réparée : on ouvre le vrai fichier
            if repaired == src and os.path.isfile(original):
                return original
        return src

    def open_form_dialog(self, source=None, page=None):
        """Bouton « Formulaire » : remplir un PDF (le document ouvert ou un autre fichier). Avec `source`
        (clic droit sur une vignette, bouton de la visionneuse), ce fichier est ouvert directement."""
        if pdf_forms_ui is None:
            return
        path = source if isinstance(source, str) else None
        origin = self.origin_path if self.origin_path and os.path.isfile(self.origin_path) else None
        if path is None and origin:
            box = QMessageBox(self)
            box.setWindowTitle("Formulaire")
            box.setText(f"Remplir « {os.path.basename(origin)} » (le document ouvert) ?")
            box.setInformativeText("Le formulaire est lu depuis le fichier, pas depuis la grille : "
                                   "les pages déplacées ou retouchées ici ne comptent pas.")
            this = box.addButton("Ce document", QMessageBox.ButtonRole.AcceptRole)
            other = box.addButton("Un autre fichier…", QMessageBox.ButtonRole.ActionRole)
            box.addButton("Annuler", QMessageBox.ButtonRole.RejectRole)
            box.exec()
            if box.clickedButton() is this:
                path = origin
            elif box.clickedButton() is not other:
                return
        if path is None:
            start = os.path.dirname(origin) if origin else os.path.expanduser("~")
            path, _ = QFileDialog.getOpenFileName(self, "Formulaire à remplir", start, "PDF (*.pdf)")
            if not path:
                return
        work_dir = self.work_dir_obj.name
        unlocked = self._open_protected(path, work_dir)      # mot de passe si besoin
        if unlocked is None:
            return
        try:
            dlg = pdf_forms_ui.FormDialog(
                self, unlocked, work_dir, os.path.basename(path), path,
                signatures={"list": list_signatures, "path": _sig_path, "dialog": SignatureDialog})
        except (RuntimeError, OSError) as exc:
            QMessageBox.warning(self, "Formulaire", f"Impossible d'ouvrir ce PDF : {exc}")
            return
        if isinstance(page, int) and page > 1 and hasattr(dlg, "goto_page"):
            dlg.goto_page(page)         # s'ouvre sur la page d'où l'on vient
        self.run_viewer(dlg)        # comme la visionneuse : la fenêtre principale reste fermable (barre des tâches)
        if dlg.grid_path:
            self._formulaire_dans_la_grille(dlg.grid_path, dlg.filled_pages, path, dlg.form_pages)
        elif dlg.saved_path:
            QMessageBox.information(
                self, "Formulaire",
                f"Formulaire enregistré :\n{dlg.saved_path}\n\n"
                "La grille de vignettes n'a pas changé.")

    def _formulaire_dans_la_grille(self, rempli, pages, origine, du_formulaire=()):
        """Met les pages remplies dans la grille : chacune prend la place de la page vide dont elle vient. Une page qui n'y est
        pas (supprimée, retouchée, ou formulaire venu d'un autre fichier) s'ajoute à la fin."""
        vignettes = render_pages(rempli, self.work_dir_obj.name, name_prefix=f"formulaire{self.next_entry_id}")
        venues_d_ici = {eid for eid in self.page_entries if self.form_source_for(eid) == origine}
        if not venues_d_ici:                                  # formulaire ouvert depuis un autre fichier : il arrive avec toutes ses pages
            pages = set(du_formulaire) or set(range(1, len(vignettes) + 1))
        if not pages or len(vignettes) < max(pages):
            self.status_saved.setText("Formulaire : rien n'a été rempli, la grille ne change pas")
            return
        avant, nouvelles = {}, []
        for page in sorted(pages):
            nouveau = {"source_path": rempli, "source_page": page, "thumb_path": vignettes[page - 1]}
            place = next((e for e in self.grid_order if e in venues_d_ici and self.page_entries[e].get("source_page") == page), None)
            if place is not None:
                entry = self.page_entries[place]
                avant[place] = dict(entry)
                self.original_entries.setdefault(place, dict(entry))        # « Restaurer » : la page vide
                entry.pop("thumb_wm", None)
                entry.update(nouveau)
                self._reload_card_thumb(place, entry)
                self.modified_entries.add(place)
                self.cards[place].set_modified_marker(True)
            else:
                eid = self.next_entry_id
                self.next_entry_id += 1
                self.page_entries[eid] = {**nouveau, "is_image": False, "rotation": 0}
                self.add_card_to_grid(eid, nouveau["thumb_path"])
                nouvelles.append(eid)
        self._card_sizes.clear()
        self.update_subheader()
        self.refresh_order_list()
        self.offer_bulk_undo("Annuler le formulaire", avant)
        self.status_saved.setText(f"✓ Formulaire : {len(pages)} page(s) remplie(s) dans la grille")
        QTimer.singleShot(0, lambda c=self.cards[(list(avant) + nouvelles)[0]]: self.grid_scroll.ensureWidgetVisible(c, 20, 40))

    def _finish_notes(self):
        """Phrases décrivant ce qui a été ajouté au PDF (message de fin, barre d'état)."""
        if pdf_finish is None:
            return []
        notes = []
        if self.finish_remove_wm and self._wm_removed is not None:
            notes.append(f"filigrane existant retiré ({self._wm_removed} élément(s))" if self._wm_removed
                         else "aucun filigrane retirable trouvé (sans doute incrusté dans l'image)")
        if self.finish_numbering:
            notes.append("pages numérotées")
        if self.finish_watermark and self.finish_watermark["text"].strip():
            notes.append("filigrane ajouté")
        if getattr(self, "_actions_removed", 0):
            notes.append(f"{self._actions_removed} action(s) automatique(s) retirée(s) par sécurité")
        if self.security.get("clean_info"):
            notes.append("informations du document supprimées")
        if self.security.get("password"):
            notes.append("protégé par mot de passe")
        return notes

    def _open_protected(self, src_path, work_dir):
        """PDF protégé par mot de passe : demande le mot de passe (3 essais) et renvoie
        une copie déverrouillée dans le dossier de travail. Renvoie src_path tel quel
        s'il n'est pas protégé, ou None si l'utilisateur renonce."""
        self._protected_refused = False
        if pdf_finish is None or not pdf_finish.needs_password(src_path):
            return src_path
        name = os.path.basename(src_path)
        if self.pdf_path and os.path.abspath(src_path) == os.path.abspath(self.pdf_path):
            self.origin_was_protected = True
        message = f"« {name} » est protégé par un mot de passe.\nMot de passe :"
        for attempt in range(3):
            text = message if attempt == 0 else "Mot de passe incorrect, réessayez.\n" + message
            password, ok = QInputDialog.getText(
                self, "PDF protégé", text, QLineEdit.EchoMode.Password)
            if not ok:
                self._protected_refused = True
                return None
            fd, out = tempfile.mkstemp(prefix="deverrouille-", suffix=".pdf", dir=work_dir)
            os.close(fd)
            res = pdf_finish.run_qpdf(["--decrypt", src_path, out], password)
            if res.returncode in (0, 3) and os.path.getsize(out) > 0:
                return out
            os.remove(out)
        QMessageBox.warning(self, "PDF protégé",
                            f"Impossible d'ouvrir « {name} » : mot de passe incorrect.")
        self._protected_refused = True
        return None

    def _confirm_protected_overwrite(self, output_path):
        """Avant d'écraser un fichier qui était protégé : prévenir que la nouvelle
        version ne le sera plus (sauf mot de passe choisi dans « Sécurité »)."""
        if not (self.origin_was_protected and self.origin_path
                and os.path.abspath(output_path) == self.origin_path
                and not self.security.get("password")):
            return True
        answer = QMessageBox.question(
            self, "Fichier protégé",
            "Le fichier d'origine est protégé par un mot de passe.\n"
            "La nouvelle version sera enregistrée SANS mot de passe "
            "(sauf si vous en choisissez un dans « Sécurité »).\n\nContinuer ?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        return answer == QMessageBox.StandardButton.Yes

    def _remove_watermark_step(self, path):
        """Étape « retirer le filigrane existant » : réécrit path sans les filigranes
        propres qu'il contient (voir pdf_finish.remove_watermarks). Sans effet s'il n'y en a pas."""
        out = path + ".sanswm.pdf"
        self._wm_removed = pdf_finish.remove_watermarks(path, out)
        if self._wm_removed:
            os.replace(out, path)

    def _apply_marks_step(self, path, work_dir):
        """Étape « numéros / filigrane » : réécrit path avec les marques posées dessus.
        Sur le fil principal : le dessin Qt n'est pas fait pour un autre fil."""
        out = path + ".marques.pdf"
        pdf_finish.apply_marks(path, out, self.finish_numbering, self.finish_watermark, work_dir)
        os.replace(out, path)

    def _provenance(self, order):
        """Pour chaque page finale : (PDF d'origine, numéro de page), ou None. Une page retouchée (devenue image) garde la sienne."""
        entrees = [self.page_entries[eid] for eid in order]
        entrees = [(self.original_entries.get(eid) or e) if e["is_image"] else e for eid, e in zip(order, entrees)]
        return [None if e.get("is_image") else (e["source_path"], e["source_page"]) for e in entrees]

    def _liens_step(self, busy, path, order):
        """Étape « liens » : les liens internes (page de sommaire…) mènent de nouveau à leur page. Juste après l'assemblage,
        car la compression efface les liens sans destination. Un échec ici ne bloque pas l'enregistrement."""
        if pdf_finish is None:
            return
        tmp = path + ".liens.pdf"
        try:
            if busy.call(pdf_finish.relier_liens, path, tmp, self._provenance(order)):
                os.replace(tmp, path)
        except Exception as exc:                         # noqa: BLE001
            print(f"[liens] impossible de les conserver : {exc}", file=sys.stderr)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)

    def _signets_step(self, busy, path, order, format_a4=False):
        """Étape « signets » : remet dans path les signets des PDF d'origine, vers les pages gardées. À la fin, car la mise
        au format A4 les efface. Un échec ici ne bloque pas l'enregistrement : le fichier reste valide."""
        if pdf_finish is None:
            return
        refaites = [i for i, eid in enumerate(order) if format_a4 or self.page_entries[eid]["is_image"]]
        tmp = path + ".avecsignets.pdf"
        try:
            signets = busy.call(pdf_finish.signets_du_document, self._provenance(order))
            if signets:
                busy.call(pdf_finish.ecrire_signets, path, tmp, signets, refaites)
                os.replace(tmp, path)
        except Exception as exc:                         # noqa: BLE001
            print(f"[signets] impossible de les conserver : {exc}", file=sys.stderr)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)

    def _security_step(self, busy, path):
        """Étape « sécurité » : nettoyage des informations puis chiffrement (toujours
        en dernier). Renvoie le mot de passe d'ouverture (None s'il n'y en a pas)."""
        sec = self.security
        tmp = path + ".securite.pdf"
        if sec.get("clean_info"):
            busy.call(pdf_finish.clean_info, path, tmp)
            os.replace(tmp, path)
        if sec.get("password"):
            busy.call(pdf_finish.encrypt, path, tmp, sec["password"],
                      sec.get("lock_print", False), sec.get("lock_copy", False),
                      sec.get("lock_edit", False))
            os.replace(tmp, path)
            return sec["password"]
        return None

    def _finalize_pdf(self, tmp_path, final_path, expected_pages, password=None):
        """Vérifie le PDF temporaire (lisible, bon nombre de pages) puis le
        place à la place du fichier précédent. Lève RuntimeError sinon.
        password : mot de passe d'ouverture si le fichier est chiffré."""
        if password:
            valid, pages = pdf_finish.check_pdf(tmp_path, password)
            if not valid:
                raise RuntimeError("le fichier produit est invalide (qpdf --check)")
        else:
            chk = subprocess.run(["qpdf", "--check", tmp_path], capture_output=True, text=True, timeout=120)
            if chk.returncode not in (0, 3):
                raise RuntimeError("le fichier produit est invalide (qpdf --check) :\n" + chk.stderr[-400:])
            cnt = subprocess.run(["qpdf", "--show-npages", tmp_path], capture_output=True, text=True, timeout=60)
            try:
                pages = int(cnt.stdout.strip())
            except ValueError:
                pages = -1
        if pages != expected_pages:
            raise RuntimeError(f"le fichier produit contient {pages} page(s) au lieu de {expected_pages}")
        os.replace(tmp_path, final_path)

    def _pdf_failure(self, message, exc=None):
        """Message d'échec de l'enregistrement (le PDF précédent est intact)."""
        for dlg in self.findChildren(QProgressDialog):
            dlg.close()
        QApplication.restoreOverrideCursor()
        box = QMessageBox(self)
        box.setWindowTitle("Enregistrement impossible")
        box.setIcon(QMessageBox.Icon.Critical)
        box.setText(
            message + "\n\nLe PDF précédent n'a pas été modifié et votre travail "
            "dans l'éditeur est conservé : vous pouvez réessayer.")
        if exc is not None:
            box.setDetailedText(repr(exc))
        box.exec()

    def _create_pdf_run(self, output_path, final_path, visible_order, quick):
        """Création du PDF avec sa fenêtre de progression (toujours refermée à la fin)."""
        busy = Busy(self)
        try:
            self._create_pdf_run_inner(output_path, final_path, visible_order, quick, busy)
        finally:
            busy.hide()

    def _create_pdf_run_inner(self, output_path, final_path, visible_order, quick, busy, print_mode=False):
        """Étapes de la création : assemblage (qpdf), nettoyage, normalisation A4,
        compression, vérification, puis message de fin."""
        work_dir = self.work_dir_obj.name
        # Finitions / sécurité : ordre fixe, le chiffrement venant toujours en dernier
        marks = bool(pdf_finish and pdf_finish.marks_active(self.finish_numbering, self.finish_watermark))
        secure = bool(pdf_finish and not print_mode and pdf_finish.security_active(self.security))
        unwm = bool(pdf_finish and self.finish_remove_wm)
        self._wm_removed = None
        def make_plan(norm, comp):
            w = [("assemble", 15), ("clean", 5)] + ([("unwm", 6)] if unwm else []) \
                + ([("normalize", 20)] if norm else []) \
                + ([("compress", 30)] if comp else []) + ([("marks", 8)] if marks else []) \
                + ([("secure", 8)] if secure else []) \
                + [("verify", 30)]
            tot = sum(x for _, x in w)
            acc, plan = 0, {}
            for k, x in w:
                plan[k] = (acc * 100 / tot, (acc + x) * 100 / tot)
                acc += x
            return plan
        plan = make_plan(False, False) if print_mode else \
            make_plan(self.normalize_checkbox.isChecked(), self.compress_checkbox.isChecked())
        busy.stage("Préparation des pages...\nMerci de patienter.", *plan["assemble"])
        cmd = ["qpdf", "--empty", "--pages"]
        image_pdf_cache = {}   # évite de reconvertir la même image plusieurs fois

        rotate_args = []

        for i, entry_id in enumerate(visible_order):
            entry = self.page_entries[entry_id]
            output_position = i + 1
            if entry.get("rotation", 0):
                rotate_args.append(f"--rotate=+{entry['rotation']}:{output_position}")
            if entry["is_image"]:
                src = entry["source_path"]
                if src not in image_pdf_cache:
                    temp_pdf = os.path.join(work_dir, f"imgpdf-{entry_id}.pdf")
                    # Précise explicitement la résolution (-density) :
                    # sans ça, ImageMagick traite 1 pixel = 1 point
                    # (72 par pouce) par défaut, ce qui donne une page
                    # PDF physiquement démesurée pour toute image en
                    # haute résolution (un comble sur un scan net) -
                    # le contenu apparaît alors minuscule à l'affichage.
                    image_dpi = entry.get("dpi") or 150
                    result = busy.call(subprocess.run,
                        # « -set units PixelsPerInch -set density » APRÈS la lecture de
                        # l'image : un PNG enregistre sa résolution en points par
                        # CENTIMÈTRE ; avec « -density N » seul, ImageMagick prenait N
                        # pour des ppcm et rendait la page 2,54 fois trop petite
                        # (un A4 scanné à 300 ppp donnait une page de 8 x 12 cm).
                        ["convert", src, "-set", "units", "PixelsPerInch",
                         "-set", "density", f"{image_dpi}x{image_dpi}", temp_pdf],
                        capture_output=True, timeout=60
                    )
                    if result.returncode != 0 or not os.path.isfile(temp_pdf):
                        busy.hide()
                        QMessageBox.critical(
                            self, "Erreur",
                            f"Impossible de convertir l'image en PDF :\n{os.path.basename(src)}"
                        )
                        return
                    image_pdf_cache[src] = temp_pdf
                cmd += [image_pdf_cache[src], "1"]
            else:
                source_path = busy.call(self.get_repaired_source, entry["source_path"])
                cmd += [source_path, str(entry["source_page"])]

        cmd += ["--"] + rotate_args + [output_path]

        busy.stage("Assemblage des pages...\nMerci de patienter.", *plan["assemble"])
        result = busy.call(subprocess.run, cmd, capture_output=True, text=True, timeout=120)

        if result.returncode == 0 and os.path.isfile(output_path):
            # Passage de nettoyage final sur notre propre résultat :
            # une rotation (ou d'autres opérations qpdf) peut produire
            # un fichier valide pour un vrai lecteur (Okular...) mais
            # qui dérègle parfois la génération de miniature de
            # Dolphin (basée sur poppler, plus strict). On applique la
            # même logique de réparation qu'à l'entrée, cette fois sur
            # notre propre sortie, pour livrer un fichier aussi propre
            # que possible à tous les niveaux. Échec silencieux si ça
            # ne marche pas : le fichier d'origine reste fonctionnel.
            cleaned_path = output_path + ".cleaned.pdf"
            busy.stage("Nettoyage du fichier...\nMerci de patienter.", *plan["clean"])
            clean_result = busy.call(subprocess.run,
                ["qpdf", output_path, cleaned_path],
                capture_output=True, timeout=60
            )
            if clean_result.returncode in (0, 3) and os.path.isfile(cleaned_path):
                try:
                    os.replace(cleaned_path, output_path)
                except OSError:
                    pass  # échec du remplacement : on garde l'original, déjà valide
            elif os.path.isfile(cleaned_path):
                os.remove(cleaned_path)  # nettoyage du résidu si le remplacement n'a pas eu lieu

            self._liens_step(busy, output_path, visible_order)

            if unwm:
                busy.stage("Retrait du filigrane existant...\nMerci de patienter.", *plan["unwm"])
                busy.call(self._remove_watermark_step, output_path)

            if print_mode:
                # Impression : on s'arrête là (pages assemblées, tournées, nettoyées) ;
                # ni A4, ni compression, ni vérification, ni message d'enregistrement
                # (les numéros et le filigrane, eux, sont imprimés comme à l'écran).
                if marks:
                    busy.stage("Ajout des numéros / du filigrane...\nMerci de patienter.", *plan["marks"])
                    self._apply_marks_step(output_path, work_dir)
                self._signets_step(busy, output_path, visible_order)
                return True

            want_normalize = self.normalize_checkbox.isChecked()
            if not want_normalize and not getattr(self, "_small_pages_declined", False):
                n_small, w_cm, h_cm = busy.call(pdf_small_pages, output_path)
                if n_small:
                    busy.hide()
                    box = QMessageBox(self)
                    box.setIcon(QMessageBox.Icon.Question)
                    box.setWindowTitle("Pages très petites")
                    box.setText(
                        f"{n_small} page(s) de ce PDF sont plus petites qu'un A6 "
                        f"(la première mesure environ {w_cm:.1f} × {h_cm:.1f} cm).\n\n"
                        "À l'impression, le contenu sortirait minuscule. "
                        "Mettre toutes les pages au format A4 ?")
                    yes = box.addButton("Normaliser en A4", QMessageBox.ButtonRole.AcceptRole)
                    box.addButton("Garder la taille actuelle", QMessageBox.ButtonRole.RejectRole)
                    box.setDefaultButton(yes)
                    box.exec()
                    if box.clickedButton() is yes:
                        want_normalize = True
                        self.normalize_checkbox.setChecked(True)
                    else:
                        self._small_pages_declined = True

            if want_normalize:
                normalized_path = output_path + ".normalized.pdf"

                plan = make_plan(True, self.compress_checkbox.isChecked())
                busy.stage("Normalisation des pages au format A4...\nMerci de patienter.", *plan["normalize"])

                # pdftocairo : A4 exact, orientation de chaque page conservée
                # (une page paysage donne une feuille A4 paysage). Repli sur
                # Ghostscript (qui tourne les pages paysage en portrait).
                normalize_result = None
                if shutil.which("pdftocairo"):
                    normalize_result = busy.call(subprocess.run,
                        ["pdftocairo", "-pdf", "-paper", "A4", "-expand",
                         output_path, normalized_path],
                        capture_output=True, timeout=600
                    )
                if normalize_result is None or normalize_result.returncode != 0 \
                        or not os.path.isfile(normalized_path):
                    normalize_result = busy.call(subprocess.run,
                        ["gs", "-o", normalized_path, "-sDEVICE=pdfwrite",
                         "-dFIXEDMEDIA", "-dPDFFitPage", "-sPAPERSIZE=a4",
                         "-dNOPAUSE", "-dBATCH", "-dQUIET", output_path],
                        capture_output=True, timeout=600
                    )

                if normalize_result.returncode == 0 and os.path.isfile(normalized_path):
                    os.replace(normalized_path, output_path)
                elif os.path.isfile(normalized_path):
                    os.remove(normalized_path)  # échec silencieux : on garde l'original, déjà valide

            size_before_compress = None
            size_after_compress = None
            if self.compress_checkbox.isChecked():
                size_before_compress = os.path.getsize(output_path)
                compressed_path = output_path + ".compressed.pdf"

                busy.stage("Compression du PDF...\nMerci de patienter.", *plan["compress"])

                level = self.compress_level_combo.currentData() or "moyenne"
                if pdf_compress is not None:
                    _ok, _before, size_after_compress = busy.call(
                        pdf_compress.compress, output_path, compressed_path, level,
                        progress=lambda f: setattr(busy, "real", f))
                    if _ok:
                        os.replace(compressed_path, output_path)
                else:
                    # module de compression absent : ancienne méthode « ebook »
                    busy.call(subprocess.run,
                        ["gs", "-sDEVICE=pdfwrite", "-dCompatibilityLevel=1.4",
                         "-dPDFSETTINGS=/ebook", "-dNOPAUSE", "-dBATCH", "-dQUIET",
                         f"-sOutputFile={compressed_path}", output_path],
                        capture_output=True, timeout=180)
                    size_after_compress = size_before_compress
                    if os.path.isfile(compressed_path):
                        if os.path.getsize(compressed_path) < size_before_compress:
                            size_after_compress = os.path.getsize(compressed_path)
                            os.replace(compressed_path, output_path)
                        else:
                            os.remove(compressed_path)

            # numéros / filigrane APRÈS la compression : ghostscript réécrit le contenu des pages et
            # perdrait le marquage « Watermark » qui permet de retirer le filigrane plus tard
            if marks:
                busy.stage("Ajout des numéros / du filigrane...\nMerci de patienter.", *plan["marks"])
                self._apply_marks_step(output_path, work_dir)

            # actions automatiques dangereuses (lancer un programme, script à l'ouverture…) :
            # toujours retirées ; un échec ici ne bloque pas l'enregistrement (le fichier reste valide)
            self._actions_removed = 0
            if pdf_finish is not None and not print_mode:
                sans_actions = output_path + ".sansactions.pdf"
                try:
                    self._actions_removed = busy.call(pdf_finish.neutralize_actions, output_path, sans_actions)
                    if self._actions_removed:
                        os.replace(sans_actions, output_path)
                except Exception as exc:                         # noqa: BLE001
                    print(f"[sécurité] retrait des actions automatiques impossible : {exc}", file=sys.stderr)
                finally:
                    if os.path.exists(sans_actions):
                        os.remove(sans_actions)

            self._signets_step(busy, output_path, visible_order, want_normalize)

            open_password = None
            if secure:
                busy.stage("Protection du fichier...\nMerci de patienter.", *plan["secure"])
                open_password = self._security_step(busy, output_path)

            # Tout a réussi : on vérifie le fichier temporaire, puis il
            # remplace d'un coup le fichier précédent (qui reste intact
            # tant qu'on n'en est pas là).
            busy.stage("Vérification du fichier...\nMerci de patienter.", *plan["verify"])
            busy.call(self._finalize_pdf, output_path, final_path, len(visible_order), open_password)
            busy.hide()
            output_path = final_path
            self.last_output = output_path
            if quick:
                self.mark_saved()
                self.show_saved_message(output_path, len(visible_order))
                self._offer_open_after_save(output_path)
                return

            success_box = QMessageBox(self)
            success_box.setWindowTitle("Terminé")
            success_box.setIcon(QMessageBox.Icon.Information)
            success_text = f"PDF créé avec succès ({len(visible_order)} page(s)) :\n{output_path}"
            notes = self._finish_notes()
            if notes:
                success_text += "\n\n" + "\n".join("• " + n[0].upper() + n[1:] for n in notes)
            if size_before_compress is not None:
                def fmt_size(n):
                    return f"{n/1024/1024:.1f} Mo" if n >= 1024 * 1024 else f"{n/1024:.0f} Ko"
                if size_after_compress < size_before_compress:
                    reduction = 100 * (1 - size_after_compress / size_before_compress)
                    success_text += (
                        f"\n\nCompression : {fmt_size(size_before_compress)} → "
                        f"{fmt_size(size_after_compress)} (-{reduction:.0f}%)"
                    )
                else:
                    success_text += (
                        f"\n\nCompression : aucun gain obtenu sur ce document, "
                        f"fichier original conservé ({fmt_size(size_before_compress)})"
                    )
            success_box.setText(success_text)
            okular_btn = None
            if shutil.which("okular"):
                okular_btn = success_box.addButton("Ouvrir avec Okular", QMessageBox.ButtonRole.ActionRole)
            success_box.addButton("Continuer à travailler", QMessageBox.ButtonRole.RejectRole)
            close_btn = success_box.addButton("Fermer", QMessageBox.ButtonRole.AcceptRole)
            success_box.setDefaultButton(close_btn)
            success_box.exec()
            clicked = success_box.clickedButton()
            if okular_btn is not None and clicked is okular_btn:
                QProcess.startDetached("okular", [output_path])
                # Reste ouvert, comme "Continuer" - visualiser le
                # résultat n'implique pas de vouloir fermer l'éditeur
            elif clicked is close_btn:
                self.accept()
            # sinon (Continuer) : on ne fait rien, la fenêtre reste ouverte
            self.mark_saved()
        else:
            busy.hide()
            diag_text = "\n".join(self.repair_diagnostics)
            full_error = (
                f"Échec de la création du PDF (code retour qpdf : {result.returncode}).\n\n"
                f"--- Diagnostic des réparations ---\n{diag_text}\n\n"
                f"--- Message complet de qpdf ---\n{result.stderr}"
            )
            error_dialog = QMessageBox(self)
            error_dialog.setWindowTitle("Erreur")
            error_dialog.setIcon(QMessageBox.Icon.Critical)
            error_dialog.setText("Échec de la création du PDF - détails complets ci-dessous :")
            error_dialog.setDetailedText(full_error)
            error_dialog.exec()
