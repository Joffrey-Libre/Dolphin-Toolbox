"""Visionneuse : « Corriger le texte », copie du texte d'une zone et texte reconnu (OCR)."""
import math
import os
import projet
import re
import shutil
import subprocess

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFontMetricsF, QImage, QPainter, QPixmap
from PyQt6.QtWidgets import (
    QApplication, QCheckBox, QDialog, QDialogButtonBox, QFrame, QHBoxLayout, QLabel, QMessageBox, QPlainTextEdit, QPushButton,
    QVBoxLayout
)
from pdf_annot import annot_baseline_offset, annot_bounds, annot_font, paint_annots
from pdf_fixtext import (
    _same_text_line, ask_fix_text, fix_font_runs, fix_sample_colors, fix_words_and_fonts, fix_words_image,
    guess_font_family, join_words_in_lines, resolve_pdf_font
)
from pdf_ui import Busy, ask_edit_text, bg_call, set_tooltip


class TexteMixin:
    """Mélangé à PageViewer : textes posés et « Corriger le texte »."""

    def _bandeau_correction(self):
        """Bandeau affiché au-dessus de la page tant que « Corriger le texte » est actif, avec un bouton pour l'arrêter."""
        self.bandeau_fix = QFrame()
        self.bandeau_fix.setObjectName("bandeauCorrection")
        self.bandeau_fix.setStyleSheet("QFrame#bandeauCorrection { background: #fff9c4; border: 1px solid #d4c430; border-radius: 6px; } "
                                       "QFrame#bandeauCorrection QLabel { color: #333333; }")
        ligne = QHBoxLayout(self.bandeau_fix)
        ligne.setContentsMargins(12, 4, 6, 4)
        ligne.addWidget(QLabel("Correction du texte active : cliquez sur un mot encadré en bleu."))
        ligne.addStretch()
        arreter = QPushButton("Arrêter")
        set_tooltip(arreter, "Arrête la correction du texte et retire les cadres bleus. Vos corrections sont gardées.")
        arreter.clicked.connect(self.arreter_correction)
        ligne.addWidget(arreter)
        self.bandeau_fix.setVisible(False)
        return self.bandeau_fix

    def arreter_correction(self):
        """« Corriger le texte » s'éteint : bouton du bandeau, autre page ou autre fonction."""
        if self.annot_tool == "fix":
            self.set_annot_tool("select")

    def _fix_a_jour(self):
        """Les mots repérés sont-ils bien ceux de l'image affichée ?"""
        return self.base_pix is not None and not self.rotation % 360 and self._fix_key == (self.entry_id, self.base_pix.cacheKey())

    def _ensure_fix_boxes(self, quiet=False):
        """Repère les mots de la page (texte du PDF, sinon OCR) pour l'outil « Corriger ».
        quiet : pas de petite fenêtre « Détection du texte » (une fenêtre de progression est déjà ouverte)."""
        if self.base_pix is None:
            return
        key = (self.entry_id, self.base_pix.cacheKey())
        if key == self._fix_key:
            return
        self._fix_key = key
        self._fix_boxes = []
        self._fix_runs = []
        self._fix_source = "pdf"
        entry = self.win.page_entries.get(self.entry_id) or {}
        busy = None if quiet else Busy(self)
        if busy is not None:
            busy.show("Détection du texte de la page...\nMerci de patienter.")
        try:
            words = []
            if entry and not entry.get("is_image") and not self.pixel_dirty:
                words, self._fix_runs = bg_call(fix_words_and_fonts, entry["source_path"], entry["source_page"],
                                                self.base_pix.width(), self.base_pix.height())
            if not words:
                self._fix_source = "ocr"
                tmp = os.path.join(self.win.work_dir_obj.name, "fix-ocr.png")
                self.base_pix.save(tmp, "PNG")
                words = bg_call(fix_words_image, tmp)
                if entry and not entry.get("is_image") and entry.get("source_path") and not (self.rotation % 360):
                    # Page déjà retouchée (ou sans texte exploitable) : les mots viennent de l'OCR,
                    # mais les polices peuvent encore être lues dans le PDF d'origine (même taille de page).
                    self._fix_runs = bg_call(fix_font_runs, entry["source_path"], entry["source_page"],
                                             self.base_pix.width(), self.base_pix.height())
            self._fix_boxes = words
            if not words:
                self._fix_runs = []
        finally:
            if busy is not None:
                busy.hide()
        if not self._fix_boxes and shutil.which("tesseract") is None and not getattr(self.win, "_warned_no_ocr", False):
            self.win._warned_no_ocr = True           # une seule fois par session
            QMessageBox.information(
                self, "Corriger le texte",
                "Aucun texte lisible directement sur cette page : c'est une image (scan, ou page imprimée en image).\n\n"
                "Pour corriger du texte dans une image, il faut l'OCR (reconnaissance de texte) : "
                + ("installez le paquet « tesseract » et sa langue française (téléchargez de nouveau l'AppImage), "
                   if projet.APPIMAGE else
                   "installez le paquet « tesseract » et sa langue française (relancez install.sh, il s'en charge), ") +
                "puis rouvrez l'outil.\n\n"
                "En attendant, glissez un rectangle sur la zone pour écrire par-dessus.")

    def _fix_finish(self):
        """« Corriger le texte » : fin du clic ou du glissé. Trouve le ou les mots visés,
        la police d'origine, ouvre la fenêtre de correction et applique le résultat."""
        r = self._fix_rect if self._fix_rect is not None else QRectF()
        self._fix_start, self._fix_rect = None, None
        self.canvas.update()
        sc = self._scale() or 1.0
        words = self._fix_boxes or []
        if r.width() * sc < 6 and r.height() * sc < 6:          # simple clic : le mot touché
            hit = [w for w in words if w[0].adjusted(-3, -3, 3, 3).contains(r.center())]
            if not hit:
                return
            # Les rectangles de lignes serrées se chevauchent : on prend le mot dont le centre est le plus proche du clic.
            box, old = min(hit, key=lambda w: (w[0].center().y() - r.center().y()) ** 2 + (w[0].center().x() - r.center().x()) ** 2 * 0.05)
        else:                                                    # glissé : tous les mots entourés
            sel = []
            for rr, t in words:
                inter = rr.intersected(r)
                if inter.width() * inter.height() >= 0.5 * rr.width() * rr.height():
                    sel.append((rr, t))
            if sel:
                sel.sort(key=lambda w: (round(w[0].center().y() / max(w[0].height() * 0.6, 1)), w[0].x()))
                box = sel[0][0]
                for rr, _t in sel[1:]:
                    box = box.united(rr)
                old = " ".join(t for _r, t in sel)
            else:
                box, old = r, ""
        # Un texte déjà corrigé est visé : on repart de la page d'origine (image de travail sans l'ancienne correction)
        # avec le texte déjà écrit pré-rempli, au lieu de lire du texte qui n'existe plus.
        prev, prev_text, replaced = None, None, []
        c0 = r.center()
        for a0 in reversed(self.annots):
            if a0.get("fix") and a0.get("type") == "text" and a0.get("grp") and annot_bounds(a0).adjusted(-3, -3, 3, 3).contains(c0):
                prev = a0
                break
        if prev is not None:
            group = [b for b in self.annots if b.get("grp") == prev["grp"]]
            zone = annot_bounds(prev)
            for b in group:
                zone = zone.united(annot_bounds(b))
            ws = self._fix_words_in(zone)
            if ws:
                ws.sort(key=lambda w: (round(w[0].center().y() / max(w[0].height() * 0.6, 1)), w[0].x()))
                box = ws[0][0]
                for rr, _t in ws[1:]:
                    box = box.united(rr)
                old = " ".join(t for _r, t in ws)
                prev_text = prev["text"]
                replaced = group
            else:
                prev = None
        modes = [("Ce texte", box, old)]
        line = self._fix_line_of(box) if prev is None else None
        if line is not None and line[1].strip() != old.strip():
            modes.append(("Toute la ligne", line[0], line[1]))
        if self.base_pix is not None:
            # Image de travail = la page telle qu'elle apparaît (avec les corrections déjà faites) :
            # les couleurs et l'encre des lignes voisines en tiennent compte. La correction visée n'y est pas ;
            # l'aperçu « Avant », lui, montre ce que l'on voit sur la page.
            self._fix_img = self._fix_work_image(replaced)
            self._fix_before = self._fix_work_image() if replaced else self._fix_img
        det = self._fix_font_at(box)
        default_font, init_bold, det_name = False, False, None
        self._fix_italic = False
        self._fix_light = False
        self._fix_color = None
        self._fix_cc = {}
        self._fix_ink = {}
        self._fix_weight = 0
        font_raw = None
        font_note = "Police d'origine non détectée (scan, ou texte illisible dans cette page) : choisissez-la dans la liste si besoin."
        if det is not None:
            family, serif_guess, init_bold, self._fix_italic, self._fix_color, self._fix_light, raw_name = det
            default_font = family if family else serif_guess      # famille installée, sinon Times/Arial
            det_name = family
            font_raw = None if family else raw_name
            font_note = None if family else (
                f"La police d'origine ({re.sub('^[A-Z]{6}[+]', '', raw_name)}) n'est pas installée sur cet ordinateur : "
                "la plus proche est utilisée. L'installer donnerait un résultat identique.")
        if prev is not None:                 # on garde la police, le gras et l'italique choisis la première fois
            det_name, default_font = None, (prev.get("family") or bool(prev.get("serif")))
            init_bold = bool(prev.get("bold"))
            self._fix_italic = bool(prev.get("italic"))
            self._fix_light = bool(prev.get("light"))
            self._fix_color = None
            font_note, font_raw = None, None
        estimated = False
        g_others = []
        if (det is None or det[0] is None) and self._fix_img is not None and prev is None:
            # Police inconnue (scan) ou non installée : on cherche, parmi TOUTES les polices de l'ordinateur,
            # celle dont le dessin ressemble le plus au texte de la page.
            busy = Busy(self)
            busy.title = "Recherche de la police"
            busy.show("Recherche de la police la plus ressemblante...\nMerci de patienter.")
            gbox, gold = box, old
            if not old.strip():
                ref_near = self._fix_ref_words(box)      # mot non détecté : on imite la police du mot voisin
                if ref_near:
                    gbox, gold = ref_near[0]
            try:
                guess = self._fix_guess_font(gbox, gold)
            finally:
                busy.hide()
            if guess:
                g_fam, g_bold, g_italic, g_others = guess
                det_name, default_font, estimated = g_fam, g_fam, True
                init_bold = init_bold or g_bold
                self._fix_italic = self._fix_italic or g_italic
                what = f"« {g_fam} »" + (" en gras" if g_bold else "") + (" italique" if g_italic else "")
                near = f" Autres proches : {', '.join(g_others)}." if g_others else ""
                if det is None:
                    font_note = ("Police d'origine non détectée (scan, ou texte illisible dans cette page) : "
                                 f"{what} est la plus ressemblante parmi toutes les polices de votre ordinateur.{near} "
                                 "Changez-la dans la liste si besoin.")
                else:
                    font_note = (font_note or "") + (f" En attendant : {what} est la plus ressemblante parmi les polices installées.{near}")
        try:
            answer = ask_fix_text(self, modes, self._fix_preview, det_name, default_font, init_bold, self._fix_light,
                                  font_note, font_raw, estimated, self._fix_guess_font if self._fix_img is not None else None,
                                  g_others if estimated else None, prev_text)
        finally:
            work, self._fix_img, self._fix_before = self._fix_img, None, None
            self._fix_cc = None
            self._fix_ink = None
        if answer is None:
            self._fix_weight = 0
            return
        new, bold, serif, mode = answer
        _label, box, old = modes[mode]
        if new == (old if prev is None else prev_text) and bold == init_bold and serif == default_font and not self._fix_weight:
            self._fix_italic = False
            self._fix_weight = 0
            return
        if not old and not new.strip():
            return
        self._fix_apply(box, new, bold, serif, old, work, replaced)
        self._fix_italic = False
        self._fix_weight = 0

    def _fix_neighbour_ink(self, cover, box, bg, img):
        """Encre des lignes voisines que la zone effacée (cover) recouvrirait à tort.

        Le rectangle d'un mot (donné par le PDF) est souvent plus haut que l'interligne : sur un
        texte serré, il déborde sur la ligne du dessus ou du dessous (points des i, hampes des
        l, queues des p…). On repère ces morceaux d'encre pour les remettre par-dessus l'effacement.
        En bas : tout ce qui, sous la ligne de base, n'est pas relié aux lettres de la ligne
        (queues de p, g, y…) appartient à la ligne du dessous. En haut : ce qui vient d'en haut
        sans toucher nos lettres appartient à la ligne du dessus.
        Renvoie (QImage transparente avec l'encre à restituer, coin haut-gauche) ou None."""
        words = getattr(self, "_fix_boxes", None) or []
        has_up = has_down = False
        for rr, _t in words:
            if rr.right() < box.left() or rr.left() > box.right():
                continue
            if rr.center().y() < box.center().y() - 0.25 * box.height() and rr.bottom() > box.top():
                has_up = True
            elif rr.center().y() > box.center().y() + 0.25 * box.height() and rr.top() < box.bottom():
                has_down = True
        if not (has_up or has_down):
            return None
        W, H = img.width(), img.height()
        X0, X1 = max(0, int(cover.left())), min(W - 1, int(math.ceil(cover.right())))
        Y0, Y1 = max(0, int(cover.top())), min(H - 1, int(math.ceil(cover.bottom())) - 1)
        if X1 <= X0 or Y1 <= Y0:
            return None
        bgl = bg.lightness()

        def lum(px):
            """Luminosité 0..255 d'un pixel (même définition que QColor.lightness), sans objet QColor."""
            r, g, b = (px >> 16) & 255, (px >> 8) & 255, px & 255
            return (max(r, g, b) + min(r, g, b)) // 2

        # Profil d'encre par rangée (échantillonné) pour situer le corps des lettres.
        step = max(1, (X1 - X0) // 400)
        cols = range(X0, X1 + 1, step)
        ink = {y: sum(1 for x in cols if abs(lum(img.pixel(x, y)) - bgl) > 70)
               for y in range(Y0, Y1 + 1)}
        peak = max(ink.values())
        if peak <= 0:
            return None
        # Centre de NOTRE ligne : la rangée la plus chargée près du milieu du rectangle.
        c0 = int(box.center().y())
        near = [y for y in range(max(Y0, c0 - int(box.height() * 0.25)), min(Y1, c0 + int(box.height() * 0.25)) + 1)]
        mid = max(near, key=lambda y: ink[y]) if near else min(max(c0, Y0), Y1)

        def body_end(rows):
            """Rangée où finit le corps de nos lettres, en s'éloignant du centre (rows). Entre deux
            lignes il y a un creux d'encre (queues de lettres, espace) ; on y repère la sortie du corps."""
            vals = [ink[y] for y in rows]
            low = min(vals[0], peak)
            entered = False
            for n in vals:
                if n < 0.3 * peak:
                    entered = True
                if entered and n > 0.6 * peak:
                    break                       # on entre dans le corps de la ligne voisine
                low = min(low, n)
            if not entered:
                return None                     # le corps des lettres couvre toute la zone
            for y, n in zip(rows, vals, strict=False):
                if n <= low + 0.12 * (peak - low) and n < 0.3 * peak:
                    return y
            return None

        base = body_end(list(range(mid, Y1 + 1)))
        xtop = body_end(list(range(mid, Y0 - 1, -1)))

        def components(ya, yb):
            """Composantes d'encre (8 voisins) dans les rangées ya..yb : liste de (pixels, touche_haut, touche_bas)."""
            dark = set()
            for y in range(ya, yb + 1):
                for x in range(X0, X1 + 1):
                    if abs(lum(img.pixel(x, y)) - bgl) > 40:
                        dark.add((x, y))
            comps = []
            while dark:
                seed = dark.pop()
                stack, pix = [seed], [seed]
                while stack:
                    cx, cy = stack.pop()
                    for dx in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            q = (cx + dx, cy + dy)
                            if q in dark:
                                dark.discard(q)
                                stack.append(q)
                                pix.append(q)
                comps.append((pix, any(y == ya for _x, y in pix), any(y == yb for _x, y in pix)))
            return comps

        theirs = []
        if has_down and base is not None and base < Y1:
            for pix, top, _bot in components(base, Y1):
                if not top:                 # pas relié au corps de notre ligne : c'est la ligne du dessous
                    theirs += pix
        if has_up and xtop is not None and xtop > Y0:
            for pix, top, bot in components(Y0, xtop):
                if top and not bot:         # arrive d'en haut sans toucher nos lettres : ligne du dessus
                    theirs += pix
        if not theirs:
            return None
        out = QImage(X1 - X0 + 1, Y1 - Y0 + 1, QImage.Format.Format_ARGB32)
        out.fill(0)
        for (px, py) in theirs:             # l'encre + 1 pixel autour (bords adoucis)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    x, y = px + dx, py + dy
                    if X0 <= x <= X1 and Y0 <= y <= Y1:
                        out.setPixel(x - X0, y - Y0, img.pixel(x, y) | 0xFF000000)
        return out, QPointF(X0, Y0)

    def _fix_room_right(self, box):
        """Largeur disponible à partir du bord gauche de box, sur sa ligne : jusqu'au mot
        suivant (moins un espace) ou, s'il n'y en a pas, jusqu'à la marge de droite."""
        words = self._fix_boxes or []
        gap = max(3.0, box.height() * 0.25)
        limit = None
        for rr, t in words:
            if not re.search(r"\w", t) or rr.width() < 0.35 * rr.height():
                continue            # tache ou point isolé reconnu comme un « mot » sur un scan : ce n'est pas un obstacle
            same_line = _same_text_line(rr, box)
            if same_line and rr.left() >= box.right() - 1 and (limit is None or rr.left() < limit):
                limit = rr.left()
        if limit is not None:
            return max(box.width(), limit - gap - box.x())
        page_w = self.base_pix.width() if self.base_pix is not None else box.right()
        # Rien à droite sur la ligne : on peut écrire jusqu'au bord de la page (petite marge), pas seulement
        # jusqu'à la fin de la ligne la plus longue. Le texte garde ainsi la taille du reste du document.
        right = page_w - max(6.0, page_w * 0.02)
        return max(box.width(), right - box.x())

    def edit_text_annot(self, a):
        """Modifie un texte ou un tampon déjà posé : texte, gras, police à petits traits,
        avec effet immédiat sur la page ; Annuler remet tout comme avant."""
        orig = {k: a.get(k) for k in ("text", "bold", "serif", "family", "size")}
        before = self.snapshot()

        def live(text, bold, serif):
            a["text"] = text if text.strip() else orig["text"]
            if a["type"] != "stamp":
                a["bold"] = bold
            a["serif"] = serif if isinstance(serif, bool) else False
            if isinstance(serif, str):
                a["family"] = serif
            else:
                a.pop("family", None)
            self.canvas.update()

        def live_size(n):
            a["size"] = n
            self.canvas.update()

        res = ask_edit_text(self, a, live, live_size)
        if res is None or not res[0].strip():
            for k, v in orig.items():
                if v is None:
                    a.pop(k, None)
                else:
                    a[k] = v
            self.canvas.update()
            return
        if all((a.get(k) or None) == (orig[k] or None) for k in orig):
            return          # rien n'a changé : pas d'entrée d'historique
        after = {k: a.get(k) for k in orig}
        for k, v in orig.items():          # l'historique garde l'état d'avant
            if v is None:
                a.pop(k, None)
            else:
                a[k] = v
        self.history.append(before)
        self._trim_history()
        self.redo_stack.clear()
        for k, v in after.items():
            if v is not None:
                a[k] = v
        self.update_buttons()
        self.canvas.update()

    def _fix_guess_font(self, box, old):
        """Police installée la plus ressemblante au texte de la zone (voir guess_font_family), d'après ses mots
        les plus larges. Sert pour un scan (police inconnue) comme pour un PDF dont la police n'est pas installée.
        Un montant ou une date ne suffit pas : les chiffres se ressemblent trop d'une police à l'autre. On regarde alors
        les mots de la même ligne."""
        img = self._fix_img
        words = self._fix_words_in(box)

        def lettres(mots):
            return sorted(((rr, t) for rr, t in mots if len(t) >= 3 and t.isalpha()), key=lambda w: -w[0].width())
        cand, chiffres = lettres(words), None
        if not cand and len(words) == 1 and len(old.strip()) >= 3:
            chiffres = words[0]
            cand = lettres((rr, t) for rr, t in self._fix_ref_words(box) if 0.6 < rr.height() / box.height() < 1.7)
            if len(cand) < 3:
                cand.append(chiffres)            # peu de mots sur la ligne : les chiffres comptent aussi
            if len(cand) == 1:
                chiffres = None
        if not cand:
            return None
        try:
            bg, _fg = fix_sample_colors(img, cand[0][0])
            items = []
            for rr, t in cand[:3]:
                base = self._fix_baseline_of(rr, bg, img)
                if base is not None:
                    items.append((rr, t, base))
            base = self._fix_baseline_of(chiffres[0], bg, img) if chiffres else None
            return guess_font_family(img, items, bg, (*chiffres, base) if base is not None else None) if items else None
        except Exception:
            return None

    def _fix_work_image(self, without=()):
        """Page telle qu'elle apparaît (corrections déjà faites comprises, sauf celles de « without »), en RGB32."""
        img = self.base_pix.toImage().convertToFormat(QImage.Format.Format_RGB32)
        annots = [a for a in self.annots if not any(a is b for b in without)]
        if annots:
            pt = QPainter(img)
            paint_annots(pt, annots, 1.0)
            pt.end()
        return img

    def _fix_baseline_of(self, rect, bg, img):
        """Rangée de la ligne de base du texte dans rect (dernière rangée bien chargée en encre), ou None."""
        W, H = img.width(), img.height()
        xa, xb = max(0, int(rect.left())), min(W - 1, int(math.ceil(rect.right())))
        ya, yb = max(0, int(rect.top()) - 2), min(H - 1, int(math.ceil(rect.bottom())) + 2)
        if xb <= xa or yb <= ya:
            return None
        bgl = bg.lightness()
        counts = []
        for y in range(ya, yb + 1):
            counts.append(sum(1 for x in range(xa, xb + 1) if abs(QColor(img.pixel(x, y)).lightness() - bgl) > 70))
        top = max(counts)
        if top <= 0:
            return None
        last = max(i for i, n in enumerate(counts) if n >= 0.4 * top)
        return ya + last + 1.0

    def _fix_words_in(self, box):
        """Mots (rectangle, texte) de la page dont le centre est dans box."""
        zone = box.adjusted(-2, -2, 2, 2)
        words = [(rr, t) for rr, t in (self._fix_boxes or []) if zone.contains(rr.center())]
        if len(words) >= 3:
            # Sur un rectangle haut (icônes), le bord d'une ligne voisine peut entrer dans la zone :
            # on ne garde que les mots alignés sur la ligne majoritaire.
            tops = sorted(rr.top() for rr, _t in words)
            hs = sorted(rr.height() for rr, _t in words)
            mt, mh = tops[len(tops) // 2], hs[len(hs) // 2]
            words = [(rr, t) for rr, t in words if abs(rr.top() - mt) <= 0.45 * mh]
        return words

    def _fix_ref_words(self, box):
        """Mots de référence quand le rectangle tracé à la main ne contient AUCUN mot détecté (chiffre manqué
        par l'OCR…) : les mots voisins de la même ligne, les plus proches d'abord. Ils donnent la taille du
        texte, la ligne de base et la police à imiter."""
        words = [(rr, t) for rr, t in (self._fix_boxes or [])
                 if len(t.strip()) >= 2 and not rr.intersects(box) and _same_text_line(rr, box)]
        words.sort(key=lambda w: abs(w[0].center().x() - box.center().x()))
        return words[:6]

    def _fix_typical_box(self, box, words=None):
        """Rectangle du TEXTE de la zone, sans les pastilles d'icônes. Quand une ligne contient de
        petites images (touches « shift », « EXE »…) leur rectangle est plus haut que les lettres :
        l'union de tous les mots dépasse sur les lignes voisines. Ici on prend la hauteur et la
        position habituelles (médianes) des mots, pour régler la taille et la place du nouveau texte."""
        words = self._fix_words_in(box) if words is None else words
        if len(words) < 3:
            return QRectF(box)
        tops = sorted(rr.top() for rr, _t in words)
        heights = sorted(rr.height() for rr, _t in words)
        top, height = tops[len(tops) // 2], heights[len(heights) // 2]
        if height <= 0 or height >= box.height():
            return QRectF(box)
        # Rectangles de texte numérique : presque tous de la même hauteur. Sur un scan (OCR), chaque
        # mot est cerné au plus près de ses lettres et les hauteurs varient : on garde alors la zone entière.
        same = sum(1 for h in heights if abs(h - height) <= 0.06 * height)
        if same < 0.6 * len(heights):
            return QRectF(box)
        return QRectF(box.x(), top, box.width(), height)

    def _fix_build(self, box, new, bold=False, serif=False, old="", grp=0, img=None, italic=False):
        """Prépare les deux annotations d'une correction (zone effacée + nouveau texte)
        sans rien modifier à la page : sert à l'appliquer et à l'aperçu en direct."""
        if img is None:
            img = self._fix_work_image()
        italic = italic or getattr(self, "_fix_italic", False)
        cache = getattr(self, "_fix_cc", None)
        ckey = (round(box.x()), round(box.y()), round(box.width()), round(box.height()))
        if cache is not None and ckey in cache:
            bg, fg = cache[ckey]            # couleurs déjà mesurées pour cette zone : pas besoin de relire les pixels
        else:
            bg, fg = fix_sample_colors(img, box)
            if cache is not None:
                cache[ckey] = (bg, fg)
        exact = getattr(self, "_fix_color", None)      # couleur exacte lue dans le PDF numérique
        if exact:
            fg = QColor(exact)
        cover = QRectF(box).adjusted(-1.5, -1, 1.5, 1)
        line_words = self._fix_words_in(box)
        tb = self._fix_typical_box(box, line_words)          # hauteur du texte, sans les rectangles trop hauts des icônes
        ref_words = self._fix_ref_words(box) if (not old.strip() and not line_words) else []
        tbt = tb                                             # rectangle du NOUVEAU texte (le blanc effacé reste tb)
        if ref_words:
            # Mot non détecté, rectangle tracé à la main : le texte prend la hauteur des mots voisins de la ligne
            # (et non celle du rectangle, souvent plus haut que les chiffres).
            hs = sorted(rr.height() for rr, _t in ref_words)
            tps = sorted(rr.top() for rr, _t in ref_words)
            tbt = QRectF(box.x(), tps[len(tps) // 2], box.width(), hs[len(hs) // 2])
        if tb.height() < box.height():
            pad_v = max(1.0, tb.height() * 0.12)
            cover.setTop(max(cover.top(), tb.top() - pad_v))
            cover.setBottom(min(cover.bottom(), tb.bottom() + pad_v))
        u = self._u()
        self._fix_last_shrink = 1.0              # lu par la fenêtre : avertit quand le texte doit être réduit
        self._fix_last_overflow = False
        made = [{"type": "redact", "pts": [cover.topLeft(), cover.bottomRight()],
                 "color": bg.name(), "size": 4, "u": u, "grp": grp}]
        if new.strip():
            a = {"type": "text", "pos": QPointF(box.x(), tbt.y()), "text": new, "color": fg.name(),
                 "size": max(6.0, tbt.height() * 0.9) / u, "u": u, "grp": grp,
                 "bold": bold, "serif": serif if isinstance(serif, bool) else False, "fix": True}
            if isinstance(serif, str):
                a["family"] = serif
            if italic:
                a["italic"] = True
            if getattr(self, "_fix_light", False):
                a["light"] = True
            old_w = box.width()
            if ref_words:
                # Pas d'ancien texte à mesurer : on règle la taille d'après les mots voisins, comme pour une ligne détectée.
                fm0 = QFontMetricsF(annot_font(a))
                ratios = sorted(rr.width() / fm0.horizontalAdvance(t) for rr, t in ref_words
                                if len(t) >= 3 and fm0.horizontalAdvance(t) > 0)
                if len(ratios) >= 2:
                    a["size"] *= min(1.6, max(0.75, ratios[len(ratios) // 2]))
            elif old.strip() and old_w > 0:
                # Calibrage : on règle la taille pour que l'ANCIEN texte, écrit dans la police
                # choisie, ait la largeur qu'il avait. Le nouveau texte prend alors la même taille
                # réelle que le reste de la ligne (au plus ±25 % de l'estimation).
                fm0 = QFontMetricsF(annot_font(a))
                ratios = sorted(rr.width() / fm0.horizontalAdvance(t) for rr, t in line_words
                                if len(t) >= 3 and fm0.horizontalAdvance(t) > 0)
                if len(line_words) >= 3 and len(ratios) >= 2:
                    k = ratios[len(ratios) // 2]      # plusieurs mots : médiane, car les icônes faussent la largeur totale
                else:
                    w_old = fm0.horizontalAdvance(old.strip())
                    k = old_w / w_old if w_old > 0 else 1.0
                # Sur un scan, le rectangle d'un mot est collé aux lettres (sans la place des hampes) : l'estimation
                # de départ est trop petite, d'où une marge de correction plus large qu'avant (0,8 – 1,25).
                a["size"] *= min(1.6, max(0.75, k))
            # Épaisseur : mesurée UNE fois à la taille calibrée (avant tout rétrécissement dû à un texte plus long),
            # pour que la frappe reste fluide (la mesure coûte ~0,5 s sur une ligne entière).
            if old.strip():
                ibox, iold = box, old                  # mesure sur le mot le plus large (pas sur les icônes ni les flèches)
                cand = [(rr, t) for rr, t in line_words if len(t) >= 4 and t.isalpha()]
                if len(line_words) >= 3 and cand:
                    ibox, iold = max(cand, key=lambda w: w[0].width())
                ratio = self._fix_ink_ratio(ibox, iold, a, bg, QColor(a["color"]), img)
                if ratio > 1.1 and a.get("light"):
                    # Notre texte « Light » est plus pâle que l'original : on passe en graisse normale.
                    a.pop("light", None)
                    ratio = self._fix_ink_ratio(ibox, iold, a, bg, QColor(a["color"]), img)
                if ratio < 0.85:      # notre police trace des traits nettement plus épais : on allège un peu l'encre
                    k = max(0.8, ratio)
                    c0 = QColor(a["color"])
                    a["color"] = QColor(round(bg.red() + (c0.red() - bg.red()) * k),
                                        round(bg.green() + (c0.green() - bg.green()) * k),
                                        round(bg.blue() + (c0.blue() - bg.blue()) * k)).name()
            width = QFontMetricsF(annot_font(a)).horizontalAdvance(new)
            if old_w and width > old_w * 1.02:
                # Texte plus long que l'ancien : on agrandit la zone effacée vers la droite,
                # jusqu'au mot suivant de la ligne (ou à la marge de droite de la page).
                avail = self._fix_room_right(box)
                if width <= avail:
                    cover.setRight(box.x() + width + 1.5)
                else:                         # vraiment pas la place : on réduit (au plus de moitié)
                    self._fix_last_shrink = max(0.5, avail / width)
                    self._fix_last_overflow = avail / width < 0.5
                    a["size"] *= max(0.5, avail / width)
                    width = QFontMetricsF(annot_font(a)).horizontalAdvance(new)
                    cover.setRight(box.x() + min(width, avail) + 1.5)
                made[0]["pts"] = [cover.topLeft(), cover.bottomRight()]
            fm = QFontMetricsF(annot_font(a))
            a["pos"] = QPointF(box.x(), tbt.y() + (tbt.height() - fm.height()) / 2)
            ibox = ibox if old.strip() else (ref_words[0][0] if ref_words else box)    # mot dont on copie la ligne de base
            if old.strip() or ref_words:
                # Même ligne de base que l'ancien texte (mesurée sur l'image), au lieu d'un simple centrage :
                # sinon un texte un peu plus haut ou plus bas que l'original chevauche la ligne voisine.
                bkey = ("base", ckey)
                if cache is not None and bkey in cache:
                    base = cache[bkey]
                else:
                    base = self._fix_baseline_of(ibox, bg, img)
                    if cache is not None:
                        cache[bkey] = base
                if base is not None:
                    a["pos"] = QPointF(box.x(), base - annot_baseline_offset(a))
            wt = getattr(self, "_fix_weight", 0)       # curseur « Épaisseur » de la fenêtre (-5 … +5)
            if wt > 0:
                a["embolden"] = wt * 0.004 * max(4, round(a["size"] * a["u"]))
            elif wt < 0:
                c0 = QColor(a["color"])
                k = 1 + wt * 0.1
                a["color"] = QColor(round(bg.red() + (c0.red() - bg.red()) * k),
                                    round(bg.green() + (c0.green() - bg.green()) * k),
                                    round(bg.blue() + (c0.blue() - bg.blue()) * k)).name()
            made.append(a)
        # Sur un texte serré, ne pas effacer l'encre des lignes voisines (voir _fix_neighbour_ink).
        fin = QRectF(made[0]["pts"][0], made[0]["pts"][1]).normalized()
        fin.setRight(max(fin.right(), box.x() + self._fix_room_right(box) + 1.5))   # étendue maximale : calcul fait une seule fois
        kkey = ("keep", ckey)
        if cache is not None and kkey in cache:
            keep = cache[kkey]
        else:
            keep = self._fix_neighbour_ink(fin, tb, bg, img)
            if cache is not None:
                cache[kkey] = keep
        if keep:
            made[0]["keep"], made[0]["keep_pos"] = keep
        return made

    def _fix_ink_ratio(self, box, old, a, bg, fg, img):
        """Quantité d'encre de l'ancien mot (dans l'image) / quantité d'encre du même mot
        écrit avec notre police. < 1 : notre texte serait plus gras que l'original."""
        cache = getattr(self, "_fix_ink", None)
        key = (round(box.x()), round(box.y()), round(box.width()), round(box.height()),
               a.get("family"), bool(a.get("bold")), bool(a.get("light")), bool(a.get("italic")),
               round(a["size"], 2), old)
        if cache is not None and key in cache:
            return cache[key]
        ratio = 1.0
        try:
            bw = max(1, int(math.ceil(box.width())) + 2)
            bh = max(1, int(math.ceil(box.height())) + 2)
            def ink(im, ref):
                tot = 0
                step = max(1, int(math.sqrt(bw * bh / 40000.0)))
                for y in range(0, im.height(), step):
                    for x in range(0, im.width(), step):
                        c = QColor(im.pixel(x, y))
                        tot += max(0, ref.lightness() - c.lightness())
                return tot
            x0, y0 = int(box.x()) - 1, int(box.y()) - 1
            orig = img.copy(x0, y0, bw, bh)
            ref = QImage(bw, bh, QImage.Format.Format_RGB32)
            ref.fill(bg)
            b = dict(a)
            b["text"] = old.strip()
            b["pos"] = QPointF(1, 1 + (box.height() - QFontMetricsF(annot_font(a)).height()) / 2)
            pt = QPainter(ref)
            paint_annots(pt, [b], 1.0)
            pt.end()
            i_old, i_new = ink(orig, bg), ink(ref, bg)
            if i_new > 0 and i_old > 0:
                ratio = i_old / i_new
        except Exception:
            ratio = 1.0
        if cache is not None:
            cache[key] = ratio
        return ratio

    def _fix_font_at(self, box):
        """Police d'origine du texte sous box, ou None si inconnue. Sinon un tuple :
        (famille installée ou None, petits traits ?, gras, italique, couleur exacte
        ou None, fine (Light), nom de la police dans le PDF)."""
        c = box.center()
        for rect, fam, is_bold, is_italic, color in getattr(self, "_fix_runs", []) or []:
            if rect.adjusted(-2, -2, 2, 2).contains(c):
                family, serif = resolve_pdf_font(fam)
                low = fam.lower()
                is_bold = is_bold or any(k in low for k in ("bold", "black", "heavy", "semibold"))
                light = any(k in low for k in ("light", "thin", "extralight", "ultralight")) and not is_bold
                return family, serif, is_bold, is_italic or ("italic" in low or "oblique" in low), color, light, fam
        return None

    def _fix_line_of(self, box):
        """Toute la ligne qui contient la zone box : (rectangle, texte), ou None.
        On s'arrête aux grands vides (autre colonne)."""
        words = [(rr, t) for rr, t in (self._fix_boxes or [])
                 if _same_text_line(rr, box)]
        if not words:
            return None
        words.sort(key=lambda w: w[0].left())
        maxgap = 2.5 * max(box.height(), 1.0)
        idx = [i for i, (rr, _t) in enumerate(words) if rr.intersects(box)]
        if not idx:
            return None
        lo = hi = idx[0]
        for i in idx:
            lo, hi = min(lo, i), max(hi, i)
        while lo > 0 and words[lo][0].left() - words[lo - 1][0].right() <= maxgap:
            lo -= 1
        while hi < len(words) - 1 and words[hi + 1][0].left() - words[hi][0].right() <= maxgap:
            hi += 1
        part = words[lo:hi + 1]
        rect = part[0][0]
        for rr, _t in part[1:]:
            rect = rect.united(rr)
        return rect, " ".join(t for _r, t in part)

    def _fix_preview(self, box, new, bold, serif, old):
        """Images « avant » et « après » du passage corrigé, pour l'aperçu en direct."""
        if self.base_pix is None:
            return None, None
        tb = self._fix_typical_box(box)                  # seulement la ligne, sans déborder sur les voisines
        pad = max(3.0, tb.height() * 0.12)
        made = self._fix_build(box, new, bold, serif, old, 0, getattr(self, "_fix_img", None))
        right = box.right()
        for a in made:
            right = max(right, annot_bounds(a).right())
        # En bas : juste de quoi montrer les queues des lettres (j, p, g, virgule…) du nouveau texte, sans
        # aller jusqu'à la ligne du dessous (qui est toute proche).
        low = tb.bottom()
        for a in made:
            if a["type"] == "text":
                low = max(low, annot_bounds(a).bottom() - 0.1 * tb.height())
        extra = min(max(2.0, low - tb.bottom() + 2), max(4.0, 0.3 * tb.height()))
        crop = QRectF(box.left() - pad, tb.top() - pad, right - box.left() + 2 * pad,
                      tb.height() + pad + extra).intersected(QRectF(self.base_pix.rect()))
        cr = crop.toAlignedRect()
        before, after = QPixmap.fromImage(self._fix_before.copy(cr)), QPixmap.fromImage(self._fix_img.copy(cr))
        painter = QPainter(after)
        painter.translate(-cr.x(), -cr.y())
        paint_annots(painter, made, 1.0)
        painter.end()
        return before, after

    def _fix_apply(self, box, new, bold, serif, old, img, replaced):
        """Efface la zone (couleur du fond) et écrit le nouveau texte par-dessus, à la même taille et à la même
        couleur. Deux annotations liées : une seule annulation. replaced : l'ancienne correction, s'il y en a une."""
        self._grp += 1
        made = self._fix_build(box, new, bold, serif, old, self._grp, img)
        self.push_history()
        self.annots[:] = [a for a in self.annots if not any(a is b for b in replaced)] + made
        self.sel = made[-1]
        self.sync_annot_panel()             # l'outil reste actif : c'est l'utilisateur qui en change
        self.update_buttons()
        self.canvas.update()

    def copy_text_in(self, rect):
        """« Copier le texte » : lit le texte (PDF, sinon OCR) sous le rectangle tracé, le montre pour vérification,
        puis le place dans le presse-papiers et le garde pour l'outil Texte."""
        if self.base_pix is None or self.canvas.width() < 1 or self.canvas.height() < 1:
            return
        kx, ky = self.base_pix.width() / self.canvas.width(), self.base_pix.height() / self.canvas.height()
        zone = QRectF(rect.x() * kx, rect.y() * ky, rect.width() * kx, rect.height() * ky)
        if zone.width() < 4 or zone.height() < 4:
            return
        self._ensure_fix_boxes()
        source = self._fix_source
        text = join_words_in_lines([(rr, t) for rr, t in (self._fix_boxes or [])
                                    if zone.adjusted(-2, -2, 2, 2).contains(rr.center())])
        if not text.strip():
            source = "ocr"
            text = self._ocr_zone_text(zone)
        if not text.strip():
            QMessageBox.information(self, "Copier le texte",
                                    "Aucun texte n'a été lu dans ce cadre.\nTracez-le un peu plus large, autour du texte.")
            return
        dlg = QDialog(self)
        dlg.setWindowTitle("Copier le texte")
        dlg.setMinimumWidth(520)
        lay = QVBoxLayout(dlg)
        head = QLabel("<b>Lu par l'OCR : vérifiez chaque chiffre</b> (1 et 7, 0 et O se confondent parfois). "
                      "Corrigez ci-dessous si besoin :" if source == "ocr" else
                      "Texte lu dans le PDF (exact). Vous pouvez le modifier avant de le copier :")
        head.setWordWrap(True)
        lay.addWidget(head)
        edit = QPlainTextEdit()
        edit.setPlainText(text)
        edit.setMinimumHeight(110)
        edit.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        lay.addWidget(edit)
        nospace = QCheckBox("Retirer les espaces (numéro collé d'un seul bloc)")
        lay.addWidget(nospace)
        orig = text
        nospace.toggled.connect(lambda on: edit.setPlainText(re.sub(r"\s+", "", orig) if on else orig))
        box = QDialogButtonBox()
        ok_btn = box.addButton("Copier", QDialogButtonBox.ButtonRole.AcceptRole)
        ok_btn.setObjectName("primary")
        box.addButton("Annuler", QDialogButtonBox.ButtonRole.RejectRole)
        box.accepted.connect(dlg.accept)
        box.rejected.connect(dlg.reject)
        lay.addWidget(box)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        final = edit.toPlainText().strip()
        if not final:
            return
        QApplication.clipboard().setText(final)
        self.win._copied_text_once = final
        self.hint_label.setText("")
        self.btn_copytext.setChecked(False)
        self.win.status_saved.setText("✓ Texte copié : outil « Texte » pour le poser sur la page (ou Ctrl+V dans une boîte)")

    def _ocr_zone_text(self, zone):
        """Lecture OCR directe d'un cadre (agrandi) quand les mots de la page n'y suffisent pas."""
        if shutil.which("tesseract") is None or self.base_pix is None:
            return ""
        crop = self.base_pix.copy(zone.toRect().adjusted(-4, -4, 4, 4).intersected(self.base_pix.rect()))
        if crop.isNull():
            return ""
        k = max(1.0, 90.0 / max(1, crop.height()))
        if k > 1.0:
            crop = crop.scaled(int(crop.width() * k), int(crop.height() * k), Qt.AspectRatioMode.KeepAspectRatio,
                               Qt.TransformationMode.SmoothTransformation)
        tmp = os.path.join(self.win.work_dir_obj.name, "copie-zone.png")
        crop.save(tmp, "PNG")
        try:
            import ocr_langues
            choix = ocr_langues.chaine()
            lang = ["-l", choix] if choix else []
            out = subprocess.run(["tesseract", tmp, "stdout"] + lang + ["--psm", "6"], capture_output=True, text=True,
                                 timeout=60).stdout
        except (OSError, subprocess.SubprocessError):
            return ""
        return "\n".join(line.strip() for line in out.splitlines() if line.strip())
