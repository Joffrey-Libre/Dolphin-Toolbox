"""Visionneuse : masquage automatique et fonctions de l'assistant IA (relecture, traduction, résumé)."""
import os
import shutil

from PyQt6.QtCore import QPointF, QRectF, QTimer
from PyQt6.QtGui import QImageReader
from PyQt6.QtWidgets import QDialog, QMessageBox
from pdf_dialogs import AutoMaskDialog
from pdf_fixtext import fix_words_image, fix_words_pdf_many, merge_sparse_words
from pdf_masque import couvrir_les_lettres
from pdf_ui import Busy, bg_call, erreur_ignoree

try:
    import pdf_ai                # masquage automatique (motifs fixes + assistant IA local facultatif)
except ImportError:
    pdf_ai = None                # sans lui, le bouton « Masquage auto » n'apparaît pas
try:
    import pdf_ai_review         # relecture de l'OCR et traduction par l'assistant IA (boutons visibles seulement si l'assistant est actif)
except ImportError:
    pdf_ai_review = None
try:
    from i18n import tr
except ImportError:
    def tr(x):
        return x


class IaMixin:
    """Méthodes de PageViewer déplacées ici (code inchangé)."""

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
                erreur_ignoree()
        words = [((r.x(), r.y(), r.width(), r.height()), t) for r, t in boxes]
        if not words:
            return [], None
        items, err = (busy.call if busy is not None else bg_call)(pdf_ai.detect_page, words, client)
        w, h = float(self.base_pix.width()), float(self.base_pix.height())
        image = self.base_pix.toImage()
        for it in items:
            it["boxes"] = [(x / w, y / h, bw / w, bh / h) for x, y, bw, bh in (couvrir_les_lettres(image, b) for b in it["boxes"])]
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
