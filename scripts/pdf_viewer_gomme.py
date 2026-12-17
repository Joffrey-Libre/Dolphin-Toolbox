"""Visionneuse : outils de zone (gommer, cloner, rogner, plier) et réglage du rognage."""
import math

from PyQt6.QtCore import QPointF, QRect, QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import (
    QCheckBox, QDialog, QDoubleSpinBox, QGridLayout, QHBoxLayout, QLabel, QPushButton, QToolButton, QVBoxLayout
)
from pdf_dialogs import CropPreview
from pdf_fixtext import erase_blended, erase_cloned, paint_erase
from pdf_scanclean import clean_fold_region
from pdf_ui import set_tooltip


class GommeMixin:
    """Méthodes de PageViewer déplacées ici (code inchangé)."""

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
