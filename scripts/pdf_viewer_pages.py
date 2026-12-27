#!/usr/bin/env python3
"""Visionneuse : rangée de toutes les pages sous la barre d'outils. Un clic sur un numéro ouvre la page, un clic sur sa case
la met dans le PDF ou l'en retire, sans revenir à la grille."""
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QPainter, QPen, QPolygonF
from PyQt6.QtWidgets import QFrame, QScrollArea, QWidget

from pdf_ui import _CURRENT, set_tooltip, theme_colors

HAUTEUR = 30
CASE = 16                # côté de la case à cocher
PARTIE_CASE = 32         # largeur réservée à la case : un clic ici coche, plus à droite il ouvre la page
ECART = 6                # entre deux pages


class _Pages(QWidget):
    """Dessine les pages en une seule fois : reste rapide même avec des milliers de pages."""

    def __init__(self, visionneuse):
        super().__init__()
        self.visionneuse = visionneuse
        self.win = visionneuse.win
        self.pas = 0             # largeur d'une page, écart compris
        self.setFixedHeight(HAUTEUR)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        set_tooltip(self, "Toutes les pages du document. <b>Cliquez sur un numéro</b> pour ouvrir cette page (vos retouches sont gardées).<br><b>Cliquez sur sa case</b> pour la mettre dans le PDF ou l'en retirer.<br>Un point orange signale une page retouchée.")

    def ajuster(self):
        """Largeur selon le nombre de pages."""
        n = len(self.win.grid_order)
        self.pas = PARTIE_CASE + 16 + self.fontMetrics().horizontalAdvance("0" * max(2, len(str(n)))) + ECART
        self.setFixedWidth(max(1, n * self.pas))

    def rang_affiche(self):
        """Rang (à partir de 0) de la page ouverte, ou -1."""
        ordre, eid = self.win.grid_order, self.visionneuse.entry_id
        return ordre.index(eid) if eid in ordre else -1

    def paintEvent(self, event):
        """Chaque page visible : fond, case, numéro, et point orange si elle est retouchée."""
        c = _CURRENT["colors"] or theme_colors(self.palette())
        fond, trait, texte, accent, sur_accent = (QColor(c[k]) for k in ("card", "line", "fg", "accent", "accent_fg"))
        ordre, cartes, affichee = self.win.grid_order, self.win.cards, self.rang_affiche()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        zone = event.rect()
        for i in range(max(0, zone.left() // self.pas), min(len(ordre), zone.right() // self.pas + 1)):
            eid, ici = ordre[i], i == affichee
            cadre = QRectF(i * self.pas + 1, 1, self.pas - ECART - 2, HAUTEUR - 2)
            p.setPen(QPen(accent if ici else trait, 1))
            p.setBrush(accent if ici else fond)
            p.drawRoundedRect(cadre, 7, 7)
            cochee = eid in cartes and cartes[eid].checkbox.isChecked()
            case = QRectF(cadre.left() + 7, (HAUTEUR - CASE) / 2, CASE, CASE)
            p.setPen(QPen(sur_accent if ici else (accent if cochee else texte), 1.4))
            p.setBrush(accent if cochee else fond)
            p.drawRoundedRect(case, 4, 4)
            if cochee:
                p.setPen(QPen(sur_accent, 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                p.drawPolyline(QPolygonF([QPointF(case.left() + x, case.top() + y) for x, y in ((4, 8.5), (7, 11.5), (12, 5))]))
            limite = i * self.pas + PARTIE_CASE
            p.setPen(QPen(sur_accent if ici else trait, 1))
            p.drawLine(QPointF(limite, 6), QPointF(limite, HAUTEUR - 6))
            p.setPen(sur_accent if ici else texte)
            p.drawText(QRectF(limite + 1, 0, cadre.right() - limite - 2, HAUTEUR), Qt.AlignmentFlag.AlignCenter, str(i + 1))
            if eid in self.win.modified_entries or (ici and self.visionneuse.has_changes()):
                p.setPen(QPen(fond, 1))
                p.setBrush(QColor("#e08a00"))
                p.drawEllipse(QPointF(cadre.right() - 5, 6.5), 3.5, 3.5)
        p.end()

    def mouseReleaseEvent(self, event):
        """Clic sur la case (ou Ctrl + clic) : coche ou décoche ; ailleurs sur la page : l'ouvre."""
        x, ordre = int(event.position().x()), self.win.grid_order
        i = x // self.pas
        if event.button() != Qt.MouseButton.LeftButton or not self.rect().contains(event.position().toPoint()) or i >= len(ordre):
            return
        eid, dans = ordre[i], x - i * self.pas
        if dans >= self.pas - ECART:
            return                                   # entre deux pages
        if dans < PARTIE_CASE or event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            case = self.win.cards[eid].checkbox
            case.setChecked(not case.isChecked())
            self.update()
        elif eid != self.visionneuse.entry_id:
            self.visionneuse._goto(eid)


class RangeePages(QScrollArea):
    """Rangée de pages, qui défile en largeur (molette comprise) quand le document est long."""

    def __init__(self, visionneuse):
        super().__init__()
        self.setObjectName("toolbarScroll")
        self.setStyleSheet("QScrollArea#toolbarScroll { background: transparent; border: none; }")
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.pages = _Pages(visionneuse)
        self.setWidget(self.pages)
        self.pages.setAutoFillBackground(False)
        self.viewport().setAutoFillBackground(False)

    def montrer_page(self):
        """Page changée : la rangée se met à jour et défile jusqu'à elle. Rien à montrer pour une seule page."""
        self.pages.ajuster()
        self.setVisible(len(self.pages.win.grid_order) > 1)
        self._hauteur()
        self.ensureVisible(self.pages.rang_affiche() * self.pages.pas + self.pages.pas // 2, 0, 3 * self.pages.pas, 0)
        self.pages.update()

    def _hauteur(self):
        """La barre de défilement ne prend de la place que si elle sert."""
        barre = self.horizontalScrollBar().sizeHint().height() + 2 if self.pages.width() > self.width() else 0
        self.setFixedHeight(HAUTEUR + barre)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._hauteur()

    def wheelEvent(self, event):
        """Molette : défile en largeur."""
        d = event.angleDelta()
        barre = self.horizontalScrollBar()
        barre.setValue(barre.value() - (d.y() or d.x()))
        event.accept()
