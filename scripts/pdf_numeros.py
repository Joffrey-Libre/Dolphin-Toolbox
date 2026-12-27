#!/usr/bin/env python3
"""Éditeur de PDF : numéros de page déjà posés par l'éditeur, et numéros / filigrane montrés dans la visionneuse.

Un PDF numéroté puis rouvert garde ses numéros. En numérotant une deuxième fois, on obtenait deux numéros l'un sur l'autre :
« Finitions » repère ceux que l'éditeur a posés et les retire des pages de la grille avant d'en mettre de nouveaux. Une page
retouchée après avoir été numérotée est devenue une image : son ancien numéro en fait partie et ne peut plus être retiré."""
import os

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication

import pdf_finish
from pdf_render import get_pdf_page_count, render_pages
from pdf_ui import erreur_ignoree

PAGES_MAXI = 1000       # au-delà, la recherche des anciens numéros serait trop longue à l'ouverture de « Finitions »


class NumerosMixin:
    """Partie de la fenêtre principale (PdfPagePickerWindow) qui s'occupe des numéros de page."""

    def _sources_numerotees(self):
        """{fichier PDF de la grille: sa copie sans les numéros posés par l'éditeur}, pour ceux qui en ont."""
        connus = self.__dict__.setdefault("_sans_numeros", {})       # fichier -> copie, ou None s'il n'a pas de numéros
        sources = {e["source_path"] for e in self.page_entries.values() if not e.get("is_image") and e.get("source_page")}
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            for src in sources - set(connus):
                connus[src] = None
                copie = os.path.join(self.work_dir_obj.name, f"sans-numeros-{len(connus)}.pdf")
                try:
                    if (get_pdf_page_count(src) or 0) <= PAGES_MAXI and pdf_finish.remove_page_numbers(src, copie):
                        connus[src] = copie
                except (OSError, RuntimeError, ValueError, KeyError):
                    erreur_ignoree()                    # PDF inhabituel : ses numéros restent, rien d'autre ne change
        finally:
            QApplication.restoreOverrideCursor()
        return {s: connus[s] for s in sources if connus[s]}

    def _retirer_anciens_numeros(self):
        """Remplace, dans la grille, les fichiers numérotés par leur copie sans numéros (les fichiers d'origine ne changent pas)."""
        avant = {}
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            for k, (src, copie) in enumerate(self._sources_numerotees().items()):
                vignettes = render_pages(copie, self.work_dir_obj.name, name_prefix=f"sansnum{len(self._sans_numeros)}-{k}")
                if len(vignettes) != get_pdf_page_count(src):
                    continue
                for eid, entry in self.page_entries.items():
                    if entry.get("is_image") or entry.get("source_path") != src:
                        continue
                    avant[eid] = dict(entry)
                    entry.pop("thumb_wm", None)
                    entry.update(source_path=copie, thumb_path=vignettes[entry["source_page"] - 1])
                    self._reload_card_thumb(eid, entry)
        finally:
            QApplication.restoreOverrideCursor()
        if avant:
            self._card_sizes.clear()
            self.offer_bulk_undo("Remettre les anciens numéros", avant)

    def dessiner_marques(self, painter, entry_id, largeur, hauteur):
        """Numéro et filigrane choisis dans « Finitions », par-dessus la page affichée dans la visionneuse (largeur × hauteur
        points d'écran), comme dans le PDF final. Rien si la page n'est pas cochée : elle ne sera pas dans le PDF."""
        if not pdf_finish.marks_active(self.finish_numbering, self.finish_watermark):
            return
        ordre = self.get_visible_order()
        if entry_id not in ordre or largeur < 1 or hauteur < 1:
            return
        pages = None
        if self.finish_watermark:
            pages, erreur = pdf_finish.parse_page_ranges(self.finish_watermark.get("pages", ""), len(ordre))
            if erreur:
                pages = None
        l_pt, h_pt = self._page_size_pt(self.page_entries[entry_id])
        if (l_pt <= h_pt) != (largeur <= hauteur):       # quart de tour en cours dans la visionneuse
            l_pt, h_pt = h_pt, l_pt
        painter.save()
        painter.scale(largeur / l_pt, hauteur / h_pt)
        pdf_finish.draw_marks(painter, l_pt, h_pt, ordre.index(entry_id) + 1, len(ordre), self.finish_numbering,
                              self.finish_watermark, pages)
        painter.restore()
