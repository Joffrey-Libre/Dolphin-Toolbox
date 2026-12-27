"""Éditeur : liste « Ordre final » (sélection, déplacement des pages, glisser-déposer)."""

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QColor, QIcon, QPixmap, QTransform
from PyQt6.QtWidgets import QApplication, QListWidgetItem
from pdf_grid import LONG_DOCUMENT, lire_reduit
from pdf_ui import Busy, tt, with_page_border

try:
    import pdf_finish            # numéros, filigrane, mot de passe (module de l'éditeur)
except ImportError:
    pdf_finish = None            # sans lui, les boutons Finitions / Sécurité n'apparaissent pas


ICONE_EN_ATTENTE = Qt.ItemDataRole.UserRole + 1      # rang de la page dont l'icône reste à préparer


class OrdreMixin:
    """Mélangé à PdfPagePickerWindow : pages cochées, page choisie et « Ordre final »."""

    page_choisie = None          # dernière page choisie d'un clic (grille ou « Ordre final »), cochée ou non

    def on_page_clicked(self, page_num, touches):
        """Clic sur une vignette : la page est choisie, sa case ne change pas. Ctrl + clic : coche ou décoche la page. Maj + clic : coche toute la série
        depuis la dernière page cliquée."""
        ancre = getattr(self, "_range_anchor", None)
        if touches & Qt.KeyboardModifier.ShiftModifier and ancre and ancre[0] in self.grid_order:
            self._select_range(ancre[0], page_num, ancre[1])
            return
        self.page_choisie = page_num
        if touches & Qt.KeyboardModifier.ControlModifier:
            self.cards[page_num].checkbox.toggle()
            return
        self._range_anchor = (page_num, True)
        self._montrer_page_choisie()

    def _montrer_page_choisie(self):
        """Cadre rouge sur la page choisie, et même page sélectionnée dans « Ordre final » si elle est cochée."""
        self.order_list.blockSignals(True)
        visible = self.get_visible_order()
        self.order_list.setCurrentRow(visible.index(self.page_choisie) if self.page_choisie in visible else -1)
        self.order_list.blockSignals(False)
        for eid, card in self.cards.items():
            card.set_highlighted(eid == self.page_choisie)

    def on_page_toggled(self, page_num, checked):
        """Case d'une page cochée/décochée (Maj + clic : toute une série)."""
        if self._bulk_update:
            return
        # Maj+clic : coche (ou décoche) toute la série entre la dernière page
        # cliquée et celle-ci, comme dans un gestionnaire de fichiers.
        anchor = getattr(self, "_range_anchor", None)
        if (QApplication.keyboardModifiers() & Qt.KeyboardModifier.ShiftModifier
                and anchor and anchor[0] != page_num
                and anchor[0] in self.grid_order and page_num in self.grid_order):
            self._select_range(anchor[0], page_num, anchor[1])
            return
        self._range_anchor = (page_num, checked)
        # grid_order est la seule source d'ordre et n'est JAMAIS
        # modifiée par une simple case à cocher : une page décochée
        # puis recochée retrouve donc automatiquement sa place exacte,
        # sans code spécial pour ça - elle n'a simplement jamais bougé.
        self.refresh_order_list()

    def _select_range(self, first_id, last_id, state):
        """Coche ou décoche (selon `state`) toutes les pages de la grille entre
        deux pages, dans l'ordre d'affichage de la grille, bornes comprises."""
        i, j = sorted((self.grid_order.index(first_id), self.grid_order.index(last_id)))
        ids = [e for e in self.grid_order[i:j + 1] if e in self.cards]
        busy = Busy(self)
        if len(ids) >= 40:
            busy.show("Sélection des pages en cours...\nMerci de patienter.")
        try:
            self._bulk_update = True
            try:
                for eid in ids:
                    self.cards[eid].checkbox.setChecked(state)
            finally:
                self._bulk_update = False
            self.refresh_order_list()
        finally:
            busy.hide()

    def get_visible_order(self):
        """Sous-liste de self.grid_order limitée aux pages actuellement
        cochées, dans l'ordre où elles apparaissent dans "Ordre final"
        - c'est la vraie liste à afficher/exporter."""
        return [
            eid for eid in self.grid_order
            if eid in self.cards and self.cards[eid].checkbox.isChecked()
        ]

    def move_entry(self, entry_id, target_visible_index):
        """Échange la position de entry_id avec celle qui occupe
        actuellement target_visible_index parmi les pages COCHÉES - un
        échange strict entre les deux, quelle que soit la distance :
        rien d'autre dans la liste ne bouge. Utilisé aussi bien par
        ▲/▼ (échange avec la voisine directe) que par le glisser-
        déposer (échange avec la page déposée dessus, même sur un
        grand écart) : dans les deux cas, grid_order - la grille ET
        "Ordre final" - est la seule chose modifiée, donc les deux
        vues ne peuvent jamais diverger."""
        if entry_id not in self.grid_order:
            return
        visible = [
            eid for eid in self.grid_order
            if eid in self.cards and self.cards[eid].checkbox.isChecked()
        ]
        if entry_id not in visible or not visible:
            return
        target_visible_index = max(0, min(target_visible_index, len(visible) - 1))
        target_entry = visible[target_visible_index]
        if target_entry == entry_id:
            return  # déposée sur elle-même : rien à faire
        ia = self.grid_order.index(entry_id)
        ib = self.grid_order.index(target_entry)
        self.grid_order[ia], self.grid_order[ib] = self.grid_order[ib], self.grid_order[ia]
        # Seule la page activement déplacée reçoit le repère - pas sa
        # partenaire d'échange, pour ne pas doubler le nombre de
        # marquages à chaque action et garder l'affichage lisible.
        self.explicitly_moved.add(entry_id)
        self.relayout_grid()

    def refresh_order_list(self):
        """Reconstruit « Ordre final » d'après les pages cochées, dans l'ordre de la grille."""
        self.order_list.blockSignals(True)          # la liste qui se vide ne doit pas changer la page choisie
        self.order_list.clear()
        self.order_list.blockSignals(False)
        thumbs_mode = self.order_view_mode == "thumbs"
        # Numéro de grille de chaque page (le même chiffre que celui
        # écrit sous sa vignette à gauche) - grid_order étant la seule
        # source d'ordre désormais, ce numéro est garanti exact à tout
        # moment, y compris juste après un déplacement.
        grid_positions = {eid: i for i, eid in enumerate(self.grid_order, start=1)}
        place = {eid: n for n, eid in enumerate(self.page_entries, start=1)}      # position naturelle de chaque page
        visible = self.get_visible_order()
        # numéros / filigrane : dessinés aussi sur les vignettes d'« Ordre final »
        show_marks = bool(pdf_finish and pdf_finish.marks_active(self.finish_numbering, self.finish_watermark))
        wm_pages, marks_key = None, None
        if show_marks:
            wm = self.finish_watermark
            if wm and wm.get("text", "").strip():
                wm_pages, err = pdf_finish.parse_page_ranges(wm.get("pages", ""), len(visible))
                if err:
                    wm_pages = set()      # plage invalide (pages retirées) : pas de filigrane affiché
            marks_key = repr((self.finish_numbering, self.finish_watermark, self.normalize_checkbox.isChecked()))
        self._reglages_icones = (show_marks, len(visible), marks_key, wm_pages)
        # très long document : chaque icône n'est préparée que lorsqu'elle apparaît à l'écran (_icones_visibles)
        long_document = len(visible) > LONG_DOCUMENT
        if long_document:
            vide = QPixmap(144, 192)
            vide.fill(Qt.GlobalColor.transparent)
            vide = QIcon(vide)
        for rank, entry_id in enumerate(visible, start=1):
            src_pos = grid_positions.get(entry_id, "?")
            original_pos = place.get(entry_id)
            moved = (
                entry_id in self.explicitly_moved
                and original_pos is not None
                and original_pos != src_pos
            )
            if thumbs_mode:
                text = f"{rank} · p.{src_pos}"
            else:
                text = f"Page {src_pos}"
            if moved:
                text += " ⇅"
            item = QListWidgetItem(text)
            if thumbs_mode:
                item.setTextAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
            if moved:
                item.setForeground(QColor("#e05555"))
                item.setToolTip(tt(
                    f"Page déplacée — occupait la position {original_pos} "
                    f"dans la grille, se trouve maintenant en position {src_pos}."
                ))
            if long_document:
                item.setIcon(vide)
                item.setData(ICONE_EN_ATTENTE, rank)
            else:
                item.setIcon(self._icone_ordre(entry_id, rank))
            item.setData(Qt.ItemDataRole.UserRole, entry_id)
            self.order_list.addItem(item)
        self._montrer_page_choisie()
        if long_document:
            QTimer.singleShot(0, self._icones_visibles)
        self._refresh_card_marks(visible, show_marks, wm_pages)
        self.update_grid_hint()
        self.create_btn.setEnabled(len(visible) > 0)
        self.save_btn.setEnabled(len(visible) > 0)
        self.print_btn.setEnabled(len(visible) > 0)
        self.odt_btn.setEnabled(len(visible) > 0)
        self.mail_btn.setEnabled(len(visible) > 0)
        if self.finish_btn is not None:
            self.finish_btn.setEnabled(len(visible) > 0)
        self.update_status()

    def _icone_ordre(self, entry_id, rank):
        """Petite image d'une page pour « Ordre final » : tournée comme la page, avec les numéros / le filigrane s'il y en a."""
        show_marks, total, marks_key, wm_pages = self._reglages_icones
        entry = self.page_entries.get(entry_id) or {}
        thumb_path = entry.get("thumb_path", "")
        rot = (entry.get("rotation", 0) or 0) % 360      # « Pivoter » / orientation auto : la vignette suit
        cache = self._marked_icons if show_marks else self._icon_cache
        key = (thumb_path, rot, rank, total, marks_key) if show_marks else (thumb_path, rot)
        icon = cache.get(key)
        if icon is None:
            thumb = lire_reduit(thumb_path, 288, 384)
            if thumb.isNull():
                return QIcon()
            if rot:
                thumb = thumb.transformed(QTransform().rotate(rot), Qt.TransformationMode.SmoothTransformation)
            thumb = thumb.scaled(144, 192, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            if show_marks:
                thumb = self._marked_thumb(thumb, entry, rank, total, wm_pages)
                if len(cache) > 600:
                    cache.clear()
            icon = cache[key] = QIcon(with_page_border(thumb))
        return icon

    def _icones_visibles(self):
        """Prépare les icônes en attente des pages visibles dans « Ordre final » (très long document)."""
        zone = self.order_list.viewport().rect()
        for row in range(self.order_list.count()):
            item = self.order_list.item(row)
            place = self.order_list.visualItemRect(item)
            if place.top() > zone.bottom():
                break
            rank = item.data(ICONE_EN_ATTENTE)
            if rank and place.bottom() >= zone.top():
                item.setData(ICONE_EN_ATTENTE, None)
                item.setIcon(self._icone_ordre(item.data(Qt.ItemDataRole.UserRole), rank))

    def on_order_selection_changed(self, current, previous):
        """Surligne dans la grille la vignette correspondant à l'élément
        sélectionné dans \"Ordre final\", et fait défiler la grille
        jusqu'à elle - sinon rien n'indique visuellement quelle page on
        est en train de déplacer avec ▲/▼ ou le glisser-déposer."""
        for card in self.cards.values():
            card.set_highlighted(False)
        if current is not None:
            entry_id = current.data(Qt.ItemDataRole.UserRole)
            if entry_id in self.cards:
                self.page_choisie = entry_id
                card = self.cards[entry_id]
                card.set_highlighted(True)
                self.grid_scroll.ensureWidgetVisible(card)

    def move_up(self):
        """▲ : remonte la page sélectionnée d'une position dans « Ordre final »."""
        row = self.order_list.currentRow()
        visible = self.get_visible_order()
        if row <= 0 or row >= len(visible):
            return
        entry_id = visible[row]
        self.move_entry(entry_id, row - 1)
        self.refresh_order_list()
        self.order_list.setCurrentRow(row - 1)

    def move_down(self):
        """▼ : descend la page sélectionnée d'une position dans « Ordre final »."""
        row = self.order_list.currentRow()
        visible = self.get_visible_order()
        if row < 0 or row >= len(visible) - 1:
            return
        entry_id = visible[row]
        self.move_entry(entry_id, row + 1)
        self.refresh_order_list()
        self.order_list.setCurrentRow(row + 1)

    def handle_order_drop(self, entry_id, target_row):
        """Point d'entrée du glisser-déposé dans \"Ordre final\" (voir
        OrderListWidget plus bas) - même moteur que ▲/▼ (move_entry),
        capable en plus d'un déplacement direct sur un grand écart en
        une seule fois."""
        visible = self.get_visible_order()
        if entry_id not in visible:
            return
        self.move_entry(entry_id, target_row)
        self.refresh_order_list()
        new_visible = self.get_visible_order()
        if entry_id in new_visible:
            self.order_list.setCurrentRow(new_visible.index(entry_id))

    def remove_selected_from_order(self):
        """« Retirer » : décoche la page sélectionnée dans « Ordre final »."""
        row = self.order_list.currentRow()
        visible = self.get_visible_order()
        if row < 0 or row >= len(visible):
            return
        page_num = visible[row]
        # Décochez simplement la case correspondante - on_page_toggled
        # se charge de rafraîchir "Ordre final" (grid_order n'est pas
        # touché, la page reprendra sa place exacte si on la recoche).
        if page_num in self.cards:
            self.cards[page_num].checkbox.setChecked(False)
