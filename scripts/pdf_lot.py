"""Éditeur : traitements de plusieurs pages à la fois (nettoyer, redresser, orienter, appliquer une retouche, assembler)."""
import datetime
import os
import re
import shutil
import subprocess
import time

from PyQt6.QtCore import QRect, QRectF, QTimer, Qt
from PyQt6.QtGui import QImage, QImageReader, QPixmap, QTransform
from PyQt6.QtWidgets import (
    QApplication, QButtonGroup, QCheckBox, QDialog, QHBoxLayout, QLabel, QMessageBox, QProgressDialog,
    QPushButton, QRadioButton, QVBoxLayout
)
from pdf_annot import params_are_default, redresser, render_pipeline
from pdf_dialogs import CleanTrimDialog
from pdf_fixtext import erase_blended, erase_cloned, pdf_scan_pages
from pdf_rectoverso import commande_a4
from pdf_render import pdf_page_dpi
from pdf_scanclean import (
    _BG_STOP, _BG_THREADS, clean_edge_marks, clean_fold_region, clean_image, content_crop_geometry,
    detect_page_rotation, detect_skew, scan_edge_rect, trim_edge_dashes
)
from pdf_ui import APP_VERSION, Busy, erreur_ignoree, pump_events, set_tooltip



STRAIGHT_LOG = os.path.expanduser("~/.config/dolphin-scripts/redressement.log")


def straight_log(text):
    """Journal du redressement automatique (~/.config/dolphin-scripts/redressement.log) : pour chaque page, l'angle
    mesuré, la décision et le résultat. Aucun contenu de document : seulement des numéros, des tailles et des angles.
    Utilisable depuis un fil d'arrière-plan. Le fichier est remis à zéro au-delà de 200 Ko."""
    try:
        os.makedirs(os.path.dirname(STRAIGHT_LOG), exist_ok=True)
        if os.path.exists(STRAIGHT_LOG) and os.path.getsize(STRAIGHT_LOG) > 200_000:
            os.remove(STRAIGHT_LOG)
        with open(STRAIGHT_LOG, "a", encoding="utf-8") as fh:
            fh.write(f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S} v{APP_VERSION} {text}\n")
    except OSError:
        pass


class LotMixin:
    """Méthodes de PdfPagePickerWindow déplacées ici (code inchangé)."""

    def review_paper_checked(self):
        """Bouton « Fond et transparence » : ouvre la fenêtre de réglage (transparence du papier, couleur du fond) sur les
        scans cochés. Les pages numériques (vrai texte) sont laissées intactes."""
        title = "Fond et transparence"
        targets = [e for e in self.get_visible_order() if e in self.page_entries]
        if not targets:
            QMessageBox.information(self, title, "Cochez les pages à traiter (ou « Tout sélectionner »), puis cliquez de nouveau.")
            return
        busy = Busy(self)
        busy.show("Analyse des pages...\nMerci de patienter.")
        scan_cache = getattr(self, "_scan_pages_cache", None)
        if scan_cache is None:
            scan_cache = self._scan_pages_cache = {}
        todo = []
        try:
            for eid in targets:
                entry = self.page_entries[eid]
                if not entry["is_image"]:
                    src = entry["source_path"]
                    if src not in scan_cache:
                        scan_cache[src] = busy.call(pdf_scan_pages, src)
                    pages = scan_cache[src]
                    if pages is not None and entry["source_page"] not in pages:
                        continue
                todo.append(eid)
        finally:
            busy.hide()
        if not todo:
            QMessageBox.information(
                self, title,
                f"Aucune des {len(targets)} page(s) cochée(s) n'est un scan ou une photo.\n\n"
                "Ce sont des pages numériques (texte, tableaux, graphiques) : leur fond est déjà net, et les passer en "
                "image ferait perdre le texte.")
            return
        self.review_ghost(todo)

    def auto_enhance_checked(self):
        """Bouton « Nettoyer et rogner » : netteté, bords du scan et/ou blanc, au choix, sur les scans cochés."""
        title = "Nettoyer et rogner"
        targets = [e for e in self.get_visible_order() if e in self.page_entries]
        if not targets:
            QMessageBox.information(
                self, title,
                "Cochez les pages à nettoyer (ou « Tout sélectionner »), puis cliquez de nouveau.")
            return
        busy = Busy(self)
        busy.show("Analyse des pages...\nMerci de patienter.")
        # Seuls les scans et photos sont traités : une page numérique (texte,
        # tableaux, graphiques en couleur) y perdrait son texte et deviendrait
        # plus lourde et plus laide.
        scan_cache = getattr(self, "_scan_pages_cache", None)
        if scan_cache is None:
            scan_cache = self._scan_pages_cache = {}
        todo, skipped = [], 0
        preview_img = None
        try:
            for eid in targets:
                entry = self.page_entries[eid]
                if not entry["is_image"]:
                    src = entry["source_path"]
                    if src not in scan_cache:
                        scan_cache[src] = busy.call(pdf_scan_pages, src)
                    pages = scan_cache[src]
                    if pages is not None and entry["source_page"] not in pages:
                        skipped += 1
                        continue
                todo.append(eid)
            if todo:
                e0 = self.page_entries[todo[0]]
                path0 = busy.call(self.get_highres_path_for_entry, e0)
                pm0 = QPixmap(path0) if path0 else None
                if pm0 is not None and not pm0.isNull():
                    rot0 = e0.get("rotation", 0) or 0
                    if rot0:
                        pm0 = pm0.transformed(QTransform().rotate(rot0), Qt.TransformationMode.SmoothTransformation)
                    preview_img = pm0.toImage()
        finally:
            busy.hide()
        if not todo:
            QMessageBox.information(
                self, title,
                f"Aucune des {len(targets)} page(s) cochée(s) n'est un scan ou une photo.\n\n"
                "Ce sont des pages numériques (texte, tableaux, graphiques) : elles sont "
                "déjà nettes, et les passer en image ferait perdre le texte et les couleurs.")
            return
        if preview_img is None:
            QMessageBox.warning(self, title, "La première page n'a pas pu être lue.")
            return
        dlg = CleanTrimDialog(self, preview_img, self._entry_dpi(self.page_entries[todo[0]]), len(todo),
                               self.work_dir_obj.name, skipped)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        opts = dlg.options()
        busy = Busy(self)
        busy.show("Nettoyage en cours...\nMerci de patienter.")
        done = 0
        try:
            for n, eid in enumerate(todo, 1):
                busy.stage(f"Nettoyage en cours : page {n} sur {len(todo)}...\nMerci de patienter.",
                           100.0 * (n - 1) / len(todo), 100.0 * n / len(todo))
                entry = self.page_entries[eid]
                self.original_entries.setdefault(eid, dict(entry))
                path = busy.call(self.get_highres_path_for_entry, entry)
                pix = QPixmap(path) if path else None
                if pix is None or pix.isNull():
                    continue
                rot = entry.get("rotation", 0) or 0
                if rot:
                    pix = pix.transformed(QTransform().rotate(rot), Qt.TransformationMode.SmoothTransformation)
                img = pix.toImage()
                dpi = self._entry_dpi(entry)
                out = clean_image(img, opts, dpi, self.work_dir_obj.name, str(eid), responsive=True)
                if out is img or out.isNull():
                    continue
                new_path = os.path.join(self.work_dir_obj.name, f"edited-{eid}-{self.next_entry_id}.jpg")
                self.next_entry_id += 1
                out.save(new_path, "JPEG", 92)
                if not entry["is_image"]:
                    entry["dpi"] = pdf_page_dpi(entry["source_path"], entry["source_page"])
                entry.update(source_path=new_path, thumb_path=new_path, is_image=True,
                             source_page=None, rotation=0)
                if eid in self.cards:
                    self.cards[eid].reload_thumbnail(new_path)
                    self.cards[eid].set_modified_marker(True)
                self.modified_entries.add(eid)
                done += 1
        finally:
            busy.hide()
        self.refresh_order_list()
        msg = f"{done} page(s) scannée(s) nettoyée(s)."
        if done < len(todo):
            msg += f"\n{len(todo) - done} page(s) n'avaient rien à changer avec ces choix."
        if skipped:
            msg += (f"\n\n{skipped} page(s) numérique(s) (texte, tableaux, graphiques) ont été laissées "
                    "telles quelles : elles sont déjà nettes, et les passer en image aurait fait "
                    "perdre le texte et les couleurs.")
        QMessageBox.information(self, title, msg)

    def offer_bulk_undo(self, label, before):
        """Affiche, à côté du message d'état, un bouton qui remet les pages dans l'état d'avant un traitement
        fait sur plusieurs pages d'un coup (masquage automatique de toutes les pages)."""
        self._bulk_before = dict(before)
        self.btn_bulk_undo.setText(label)
        set_tooltip(self.btn_bulk_undo, "Remet les pages concernées dans l'état d'avant ce traitement. "
                                        "Les retouches faites depuis, sur ces pages, sont perdues.")
        self.btn_bulk_undo.setVisible(bool(before))

    def undo_bulk(self):
        """Bouton d'annulation d'un traitement sur plusieurs pages (voir offer_bulk_undo)."""
        before = self._bulk_before or {}
        if not before:
            self.btn_bulk_undo.setVisible(False)
            return
        reply = QMessageBox.question(
            self, "Annuler le traitement",
            f"Remettre {len(before)} page(s) dans l'état d'avant le traitement ?\n"
            "Les retouches faites depuis sur ces pages seront perdues.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
        if reply != QMessageBox.StandardButton.Yes:
            return
        for eid, old in before.items():
            entry = self.page_entries.get(eid)
            if entry is None:
                continue
            entry.clear()
            entry.update(old)
            original = self.original_entries.get(eid)
            changed = original is not None and (
                entry.get("source_path") != original.get("source_path")
                or (entry.get("rotation", 0) or 0) != (original.get("rotation", 0) or 0))
            if eid in self.cards:
                self.cards[eid].reload_thumbnail(entry["thumb_path"])
                self.cards[eid].set_rotation(entry.get("rotation", 0) or 0)
                self.cards[eid].set_modified_marker(bool(changed))
            (self.modified_entries.add if changed else self.modified_entries.discard)(eid)
        self._bulk_before = None
        self.btn_bulk_undo.setVisible(False)
        self.refresh_order_list()
        self.status_saved.setText(f"✓ {len(before)} page(s) remise(s) dans l'état d'avant le traitement")

    def restore_original(self, eid):
        """Remet une page dans son état d'origine (avant retouches / Nettoyer et rogner)."""
        original = self.original_entries.get(eid)
        entry = self.page_entries.get(eid)
        if original is None or entry is None:
            return False
        entry.clear()
        entry.update(original)
        if eid in self.cards:
            card = self.cards[eid]
            card.reload_thumbnail(entry["thumb_path"])
            card.set_rotation(entry.get("rotation", 0) or 0)
            card.set_modified_marker(False)
        self.modified_entries.discard(eid)
        self.refresh_order_list()
        return True

    def restore_checked_originals(self):
        """Bouton « Restaurer » : pages cochées remises dans leur état d'origine."""
        targets = [e for e in self.get_visible_order()
                   if e in self.original_entries and self.page_entries.get(e) is not None
                   and (self.page_entries[e].get("source_path") != self.original_entries[e].get("source_path")
                        or (self.page_entries[e].get("rotation", 0) or 0) != (self.original_entries[e].get("rotation", 0) or 0))]
        if not targets:
            QMessageBox.information(
                self, "Restaurer",
                "Aucune page cochée n'a été retouchée : rien à restaurer.\n"
                "(Cochez les pages à remettre dans leur état d'origine.)")
            return
        reply = QMessageBox.question(
            self, "Restaurer les pages d'origine",
            f"Remettre {len(targets)} page(s) cochée(s) dans leur état d'origine "
            "(annule « Nettoyer et rogner », rotation, filtres, annotations...) ?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        if reply != QMessageBox.StandardButton.Yes:
            return
        for eid in targets:
            self.restore_original(eid)

    def combine_pages(self):
        # Ordre de la GRILLE (celui que l'utilisateur voit, y compris après
        # un déplacement) et non l'ordre de création des cartes.
        """Bouton « Recto/verso » : les 2 pages cochées deviennent une seule page
        (côte à côte ou l'une sous l'autre, blanc rogné en option)."""
        checked_ids = self.get_visible_order()
        if len(checked_ids) != 2:
            QMessageBox.warning(
                self, "Combiner recto/verso",
                "Cochez exactement 2 pages à combiner (la première dans "
                "l'ordre affiché sera le recto, la seconde le verso)."
            )
            return

        # Petite fenêtre : choix de la disposition
        layout_dialog = QDialog(self)
        layout_dialog.setWindowTitle("Combiner recto/verso")
        llayout = QVBoxLayout()
        llayout.addWidget(QLabel("Disposition :"))
        side_radio = QRadioButton("Côte à côte (gauche/droite)")
        side_radio.setChecked(True)
        stack_radio = QRadioButton("L'une au-dessus de l'autre (haut/bas)")
        group = QButtonGroup(layout_dialog)
        group.addButton(side_radio)
        group.addButton(stack_radio)
        llayout.addWidget(side_radio)
        llayout.addWidget(stack_radio)

        trim_check = QCheckBox("Rogner le blanc autour du contenu de chaque page")
        trim_check.setChecked(True)
        set_tooltip(trim_check,
            "Supprime le blanc autour du document avant de les assembler "
            "(par exemple un chèque ou une carte posés sur la vitre du "
            "scanner). Une petite marge blanche (6 mm) est conservée. "
            "Décochez pour garder les pages entières."
        )
        llayout.addWidget(trim_check)

        a4_check = QCheckBox("Sur une feuille A4, à la taille réelle")
        a4_check.setChecked(True)
        set_tooltip(a4_check,
            "Les deux morceaux sont centrés sur une seule feuille A4, sans être agrandis : une carte s'imprime à sa vraie taille. "
            "S'ils ne tiennent pas, ils sont réduits. Décochez pour une page ajustée au contenu, qui paraît plus grande."
        )
        llayout.addWidget(a4_check)

        keep_originals_check = QCheckBox("Garder les 2 pages d'origine dans la grille après la fusion")
        set_tooltip(keep_originals_check,
            "Si coché, le recto et le verso restent disponibles dans "
            "la grille à côté de la page combinée - utile pour "
            "vérifier le résultat avant de les supprimer vous-même "
            "(bouton \"Supprimer les pages cochées\"), plutôt que de "
            "devoir tout rescanner si la fusion n'est pas satisfaisante."
        )
        llayout.addWidget(keep_originals_check)

        btn_row = QHBoxLayout()
        cancel_btn = QPushButton("Annuler")
        cancel_btn.clicked.connect(layout_dialog.reject)
        confirm_btn = QPushButton("Combiner")
        confirm_btn.setObjectName("primary")
        confirm_btn.clicked.connect(layout_dialog.accept)
        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(confirm_btn)
        llayout.addLayout(btn_row)
        layout_dialog.setLayout(llayout)

        if layout_dialog.exec() != QDialog.DialogCode.Accepted:
            return

        keep_originals = keep_originals_check.isChecked()
        trim_blank = trim_check.isChecked()
        sur_a4 = a4_check.isChecked()
        append_flag = "+append" if side_radio.isChecked() else "-append"

        recto_id, verso_id = checked_ids[0], checked_ids[1]
        recto_entry = self.page_entries[recto_id]
        verso_entry = self.page_entries[verso_id]

        # Utilise la meilleure résolution disponible pour chaque page
        # (pas la petite miniature d'aperçu à 140 ppp) - sinon la
        # page combinée perd en qualité même si les scans d'origine
        # étaient en haute résolution.
        progress = QProgressDialog("Préparation des images en haute résolution...", None, 0, 0, self)
        progress.setWindowTitle("Combiner recto/verso")
        progress.setWindowModality(Qt.WindowModality.NonModal)
        progress.setCancelButton(None)
        progress.setMinimumDuration(0)
        progress.show()
        pump_events(150)

        recto_highres = self.get_highres_path_for_entry(recto_entry)
        verso_highres = self.get_highres_path_for_entry(verso_entry)

        # Rognage du blanc : détecté sur l'image haute résolution de chaque
        # page (pas sur une miniature). Si la détection ne trouve rien de
        # sûr pour une page, celle-ci reste entière.
        # Rotation faite dans la visionneuse : elle doit s'appliquer aussi à la
        # page combinée (avant, la fusion assemblait l'image NON pivotée et la
        # rotation était perdue en silence).
        recto_rot = (recto_entry.get("rotation") or 0) % 360
        verso_rot = (verso_entry.get("rotation") or 0) % 360
        recto_crop = verso_crop = None

        def _entry_dpi(e):
            if e.get("dpi"):
                return e["dpi"]
            return 150 if e["is_image"] else pdf_page_dpi(e["source_path"], e["source_page"])
        recto_dpi, verso_dpi = _entry_dpi(recto_entry), _entry_dpi(verso_entry)
        if trim_blank and recto_highres and verso_highres:
            progress.setLabelText("Détection du contenu à conserver...")
            pump_events(100)
            recto_crop = content_crop_geometry(recto_highres, recto_dpi, rotation=recto_rot)
            verso_crop = content_crop_geometry(verso_highres, verso_dpi, rotation=verso_rot)
        progress.close()

        if not recto_highres or not verso_highres:
            QMessageBox.critical(
                self, "Erreur",
                "Impossible de générer une version haute résolution "
                "d'une des deux pages à combiner."
            )
            return

        work_dir = self.work_dir_obj.name
        combined_path = os.path.join(work_dir, f"combined-{self.next_entry_id}.jpg")

        if sur_a4:
            morceaux = []
            for src_path, crop, rot, dpi in ((recto_highres, recto_crop, recto_rot, recto_dpi),
                                             (verso_highres, verso_crop, verso_rot, verso_dpi)):
                args = [src_path] + (["-rotate", str(rot), "+repage"] if rot else []) + (["-crop", crop, "+repage"] if crop else [])
                if crop:
                    larg, haut = (int(v) for v in crop.split("+")[0].split("x"))
                else:
                    taille = QImageReader(src_path).size()
                    larg, haut = (taille.height(), taille.width()) if rot % 180 else (taille.width(), taille.height())
                morceaux.append((args, larg, haut, dpi))
            convert_cmd = commande_a4(morceaux, side_radio.isChecked(), recto_dpi, combined_path)
        elif recto_crop or verso_crop or recto_rot or verso_rot:
            # Rotation + rognage + assemblage en UNE seule commande (un seul
            # réencodage JPEG, donc pas de perte de qualité en double).
            # Centré, sur fond blanc, si les deux morceaux n'ont pas la
            # même largeur (ou hauteur en côte à côte).
            convert_cmd = ["convert"]
            for src_path, crop, rot in ((recto_highres, recto_crop, recto_rot),
                                        (verso_highres, verso_crop, verso_rot)):
                if crop or rot:
                    convert_cmd += ["(", src_path]
                    if rot:
                        convert_cmd += ["-rotate", str(rot), "+repage"]
                    if crop:
                        convert_cmd += ["-crop", crop, "+repage"]
                    convert_cmd.append(")")
                else:
                    convert_cmd.append(src_path)
            convert_cmd += ["-background", "white", "-gravity", "center",
                            append_flag, combined_path]
        else:
            convert_cmd = ["convert", recto_highres, verso_highres,
                           append_flag, combined_path]
        result = subprocess.run(
            convert_cmd, capture_output=True, text=True, timeout=60
        )

        if result.returncode != 0 or not os.path.isfile(combined_path):
            QMessageBox.critical(
                self, "Erreur",
                f"Impossible de combiner les deux pages.\n\n{result.stderr[:300]}"
            )
            return

        # Génère une vraie miniature dédiée, explicitement dimensionnée
        # pour la grille - plutôt que d'utiliser l'image pleine
        # résolution directement comme thumb_path (inefficace à
        # charger, et le redimensionnement à l'affichage ne se
        # comportait pas toujours comme attendu selon la disposition
        # et les tailles d'image en entrée).
        combined_thumb_path = os.path.join(work_dir, f"combined-thumb-{self.next_entry_id}.jpg")
        thumb_result = subprocess.run(
            ["convert", combined_path, "-resize", "210x280", combined_thumb_path],
            capture_output=True, text=True, timeout=30
        )
        if thumb_result.returncode != 0 or not os.path.isfile(combined_thumb_path):
            combined_thumb_path = combined_path  # secours : la pleine résolution, comme avant

        # Si l'une des deux pages d'origine était cochée, la page
        # combinée doit l'être aussi automatiquement - la fusion ne
        # doit pas faire perdre l'intention déjà exprimée en cochant.
        was_selected = (
            (recto_id in self.cards and self.cards[recto_id].checkbox.isChecked())
            or (verso_id in self.cards and self.cards[verso_id].checkbox.isChecked())
        )

        # Retire les deux pages d'origine de l'ordre final dans tous
        # les cas (sinon le PDF final contiendrait à la fois les
        # originaux ET la version combinée) - mais ne les retire de la
        # grille elle-même que si l'utilisateur n'a pas demandé à les
        # garder comme filet de sécurité.
        for eid in (recto_id, verso_id):
            if eid in self.cards:
                self.cards[eid].checkbox.setChecked(False)
            if not keep_originals:
                del self.page_entries[eid]
                self.modified_entries.discard(eid)
                self.explicitly_moved.discard(eid)

        # Ajoute la nouvelle page combinée
        new_id = self.next_entry_id
        self.next_entry_id += 1
        self.page_entries[new_id] = {
            "thumb_path": combined_thumb_path,
            "source_path": combined_path,
            "source_page": None,
            "is_image": True,
            "rotation": 0,
            "dpi": recto_dpi,
        }

        self.rebuild_grid()
        if was_selected and new_id in self.cards:
            self.cards[new_id].checkbox.setChecked(True)
        self.refresh_order_list()
        self.update_subheader()

    def auto_clean_edges(self, entry_ids, then=None):
        """Retire les bandes noires ou grises et les traits laissés par le scanner sur les bords des pages qui
        viennent d'être numérisées. Seule la bande détectée est coupée (pas de grignotage en plus) ; une page sans
        bande, sombre ou douteuse n'est pas touchée. L'original reste récupérable avec « Restaurer ».
        Le calcul (une seconde par page en 300 ppp) se fait EN ARRIÈRE-PLAN : la fenêtre ne se fige plus pendant que
        les vignettes apparaissent. `then` est appelé (fil principal) quand toutes les pages sont traitées - c'est
        lui qui lance ensuite l'orientation et le redressement, qui doivent partir des pages déjà nettoyées."""
        import queue
        import threading
        box = getattr(self, "auto_edges_checkbox", None)
        jobs = []
        if entry_ids and box is not None and box.isChecked():
            for eid in entry_ids:
                entry = self.page_entries.get(eid)
                if entry and entry.get("is_image"):
                    new_path = os.path.join(self.work_dir_obj.name, f"edges-{eid}-{self.next_entry_id}.png")
                    self.next_entry_id += 1
                    jobs.append((eid, entry["source_path"], self._entry_dpi(entry), new_path))
        if not jobs:
            if then:
                then()
            return 0
        out_q = queue.Queue()
        state = {"done": 0}

        def worker():
            for eid, src, dpi, new_path in jobs:
                if _BG_STOP.is_set() or not os.path.isdir(os.path.dirname(new_path)):
                    break
                try:
                    img = QImage(src)
                    if img.isNull():
                        continue
                    rect = scan_edge_rect(img, dpi, bite_mm=0.0)
                    out = img
                    if rect is not None:
                        x0, y0, x1, y1 = rect
                        out = img.copy(x0, y0, x1 - x0 + 1, y1 - y0 + 1)
                    out, marks = clean_edge_marks(out, dpi)       # petites marques isolées près du bord
                    out, dashes = trim_edge_dashes(out)           # tirets sombres restés à la dernière ligne d'un bord
                    if rect is None and not marks and not any(dashes.values()):
                        continue
                    if out.isNull() or not out.save(new_path, "PNG"):
                        continue
                    out_q.put((eid, src, new_path))
                except Exception:                   # noqa: BLE001 - une page qui échoue ne gêne pas les autres
                    erreur_ignoree()
            out_q.put(None)

        timer = QTimer(self)
        timer.setInterval(150)
        self._edges_running = getattr(self, "_edges_running", 0) + 1

        def poll():
            finished = False
            changed = 0
            while True:
                try:
                    item = out_q.get_nowait()
                except queue.Empty:
                    break
                if item is None:
                    finished = True
                    break
                eid, src, new_path = item
                entry = self.page_entries.get(eid)
                if entry is None or entry.get("source_path") != src:
                    continue                        # page supprimée ou retouchée entre-temps
                self.original_entries.setdefault(eid, dict(entry))
                entry.update(source_path=new_path, thumb_path=new_path)
                if eid in self.cards:
                    self.cards[eid].reload_thumbnail(new_path)
                    self.cards[eid].set_modified_marker(True)
                self.modified_entries.add(eid)
                changed += 1
            state["done"] += changed
            if changed:
                self.refresh_order_list()
            if finished:
                timer.stop()
                timer.deleteLater()
                self._edges_running = max(0, getattr(self, "_edges_running", 1) - 1)
                if state["done"]:
                    self.status_saved.setText(f"✓ Bords nettoyés automatiquement sur {state['done']} page(s) numérisée(s) "
                                              "(« Restaurer » pour revenir en arrière)")
                if then:
                    then()

        timer.timeout.connect(poll)
        timer.start()
        th = threading.Thread(target=worker, daemon=True)
        _BG_THREADS.append(th)
        th.start()
        return len(jobs)

    def start_auto_orient(self, entry_ids):
        """Lance en arrière-plan la détection du sens des pages qui viennent d'être ajoutées (numérisation,
        import) : les pages s'affichent tout de suite, puis se redressent d'elles-mêmes si besoin.
        Ne concerne que les scans : images et pages de PDF sans texte réel. Une page sans assez de texte
        ou au sens incertain n'est jamais touchée."""
        box = getattr(self, "auto_orient_checkbox", None)
        if not entry_ids or box is None or not box.isChecked() or not shutil.which("tesseract"):
            return
        jobs = []
        for eid in entry_ids:
            e = self.page_entries.get(eid)
            if e and not (e.get("rotation", 0) or 0):
                jobs.append((eid, e["thumb_path"], e["is_image"], e["source_path"], e.get("source_page")))
        if not jobs:
            return
        import queue
        import threading
        if getattr(self, "_orient_queue", None) is None:
            self._orient_queue = queue.Queue()
            self._orient_running = 0
            self._orient_turned = 0
            self._orient_timer = QTimer(self)
            self._orient_timer.setInterval(250)
            self._orient_timer.timeout.connect(self._orient_poll)
        out_q = self._orient_queue
        work_dir = self.work_dir_obj.name

        def worker():
            for eid, thumb, is_image, src, page in jobs:
                if _BG_STOP.is_set() or not os.path.isdir(work_dir):
                    break                       # fenêtre fermée entre-temps
                try:
                    if not is_image:
                        txt = subprocess.run(["pdftotext", "-f", str(page), "-l", str(page), src, "-"],
                                             capture_output=True, text=True, timeout=60).stdout
                        if len(re.sub(r"\s", "", txt)) >= 40:
                            continue            # vrai texte : page numérique, on n'y touche pas
                    angle, _how = detect_page_rotation(thumb, work_dir, f"a{eid}")
                    if angle:
                        out_q.put((eid, angle))
                except Exception:               # noqa: BLE001 - une page qui échoue ne gêne pas les autres
                    erreur_ignoree()
            out_q.put(None)

        self._orient_running += 1
        th = threading.Thread(target=worker, daemon=True)
        _BG_THREADS.append(th)
        th.start()
        self._orient_timer.start()

    def apply_params_to_pages(self, params, exclude_id, parent=None, only=None, confirm=True):
        """Applique à toutes les autres pages les réglages de la visionneuse (filtre, luminosité, contraste, transparence).
        Renvoie le nombre de pages modifiées."""
        pool = [e for e in self.grid_order if e in set(only)] if only else list(self.grid_order)
        ids = [e for e in pool if e != exclude_id and e in self.page_entries]
        if not ids or params_are_default(params):
            return 0
        reply = QMessageBox.StandardButton.Yes if not confirm else QMessageBox.question(
            parent or self, "Appliquer à toutes les pages",
            f"Appliquer ces réglages à {len(ids)} autre(s) page(s) ?\n\n"
            "Chaque page est retraitée avec le même filtre, la même luminosité, le même contraste, la même transparence et le même réglage du grain "
            "(le redressement n'est pas touché). « Restaurer » (par page) permet de revenir en arrière.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.Yes)
        if reply != QMessageBox.StandardButton.Yes:
            return 0
        prog = QProgressDialog("Application des réglages aux autres pages…", "Arrêter", 0, len(ids), parent or self)
        prog.setWindowTitle("Toutes les pages")
        prog.setWindowModality(Qt.WindowModality.WindowModal)
        prog.setMinimumDuration(0)
        done = 0
        for n, eid in enumerate(ids):
            prog.setValue(n)
            prog.setLabelText(f"Page {n + 1} sur {len(ids)}…")
            QApplication.processEvents()
            if prog.wasCanceled():
                break
            entry = self.page_entries.get(eid)
            try:
                path = self.get_highres_path_for_entry(entry)
                img = QImage(path) if path else QImage()
                if img.isNull():
                    continue
                rot = entry.get("rotation", 0) or 0
                if rot % 360:
                    img = img.transformed(QTransform().rotate(rot), Qt.TransformationMode.SmoothTransformation)
                out_pix = render_pipeline(QPixmap.fromImage(img), params, self.work_dir_obj.name, f"all{eid}")
                out = out_pix.toImage()
                if out.isNull():
                    continue
                ext = "png" if params["filter"] == "bw" else "jpg"
                new_path = os.path.join(self.work_dir_obj.name, f"edited-{eid}-{self.next_entry_id}.{ext}")
                self.next_entry_id += 1
                if not out.save(new_path, "PNG" if ext == "png" else "JPEG", -1 if ext == "png" else 92):
                    continue
            except Exception:                   # noqa: BLE001 - une page qui échoue ne gêne pas les autres
                continue
            self.original_entries.setdefault(eid, dict(entry))
            if not entry["is_image"]:
                entry["dpi"] = pdf_page_dpi(entry["source_path"], entry["source_page"])
            entry.update(source_path=new_path, thumb_path=new_path, is_image=True, source_page=None, rotation=0)
            if eid in self.cards:
                self.cards[eid].set_rotation(0)
                self.cards[eid].reload_thumbnail(new_path)
                self.cards[eid].set_modified_marker(True)
            self.modified_entries.add(eid)
            done += 1
        prog.setValue(len(ids))
        if done:
            self.refresh_order_list()
            what = f"{done} page(s)" if exclude_id is None else f"{done} autre(s) page(s)"
            self.status_saved.setText(f"✓ Réglages appliqués à {what} (« Restaurer » pour revenir en arrière)")
        return done

    def apply_zone_to_pages(self, frac, fold, exclude_id, parent=None, blend=0, clone=None):
        """Applique à toutes les autres pages la zone (x, y, largeur, hauteur en fractions de la page) que
        l'utilisateur vient de gommer : remplissage du fond, ou effacement des seuls traits fins (pli)."""
        ids = [e for e in self.grid_order if e != exclude_id and e in self.page_entries]
        if not ids:
            return 0
        what = "les traits fins et le grain gris de la zone seront effacés (le texte est gardé)" if fold else \
            "la zone sera effacée (remplie de la couleur du fond)"
        if clone and not fold:
            what = "la zone recevra une copie de papier propre prise au même endroit relatif que sur cette page"
        if blend and not fold:
            what += f" (fondu avec le papier : {blend})"
        reply = QMessageBox.question(
            parent or self, "Appliquer à toutes les pages",
            f"Appliquer la même zone à {len(ids)} autre(s) page(s) ?\n\nSur chacune, {what}.\n"
            "« Restaurer » (par page) permet de revenir en arrière.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.Yes)
        if reply != QMessageBox.StandardButton.Yes:
            return 0
        prog = QProgressDialog("Application de la zone aux autres pages…", "Arrêter", 0, len(ids), parent or self)
        prog.setWindowTitle("Toutes les pages")
        prog.setWindowModality(Qt.WindowModality.WindowModal)
        prog.setMinimumDuration(0)
        done = 0
        for n, eid in enumerate(ids):
            prog.setValue(n)
            prog.setLabelText(f"Page {n + 1} sur {len(ids)}…")
            QApplication.processEvents()
            if prog.wasCanceled():
                break
            entry = self.page_entries.get(eid)
            try:
                path = self.get_highres_path_for_entry(entry)
                img = QImage(path) if path else QImage()
                if img.isNull():
                    continue
                rot = entry.get("rotation", 0) or 0
                if rot % 360:
                    img = img.transformed(QTransform().rotate(rot), Qt.TransformationMode.SmoothTransformation)
                W, H = img.width(), img.height()
                rect = QRect(round(frac[0] * W), round(frac[1] * H), round(frac[2] * W), round(frac[3] * H)).intersected(img.rect())
                if rect.width() < 2 or rect.height() < 2:
                    continue
                dpi = self._entry_dpi(entry)
                if fold:
                    out = clean_fold_region(img, rect, dpi)
                else:
                    out = erase_cloned(img, QRectF(rect), (clone[0] * W, clone[1] * H), blend) if clone else erase_blended(img, QRectF(rect), blend)
                new_path = os.path.join(self.work_dir_obj.name, f"edited-{eid}-{self.next_entry_id}.png")
                self.next_entry_id += 1
                if not out.save(new_path, "PNG"):
                    continue
            except Exception:                   # noqa: BLE001 - une page qui échoue ne gêne pas les autres
                continue
            self.original_entries.setdefault(eid, dict(entry))
            if not entry["is_image"]:
                entry["dpi"] = pdf_page_dpi(entry["source_path"], entry["source_page"])
            entry.update(source_path=new_path, thumb_path=new_path, is_image=True, source_page=None, rotation=0)
            if eid in self.cards:
                self.cards[eid].set_rotation(0)
                self.cards[eid].reload_thumbnail(new_path)
                self.cards[eid].set_modified_marker(True)
            self.modified_entries.add(eid)
            done += 1
        prog.setValue(len(ids))
        if done:
            self.refresh_order_list()
            self.status_saved.setText(f"✓ Zone appliquée à {done} autre(s) page(s) (« Restaurer » pour revenir en arrière)")
        return done

    def apply_crop_to_pages(self, frac, exclude_id, parent=None):
        """Applique à toutes les autres pages le cadre (x, y, largeur, hauteur en fractions de la page) que
        l'utilisateur vient de garder avec « Rogner » ; ce qui est hors du cadre est supprimé."""
        ids = [e for e in self.grid_order if e != exclude_id and e in self.page_entries]
        if not ids:
            return 0
        reply = QMessageBox.question(
            parent or self, "Appliquer à toutes les pages",
            f"Rogner {len(ids)} autre(s) page(s) avec le même cadre ?\n\nSur chacune, tout ce qui est hors du cadre "
            "est supprimé.\n« Restaurer » (par page) permet de revenir en arrière.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.Yes)
        if reply != QMessageBox.StandardButton.Yes:
            return 0
        prog = QProgressDialog("Rognage des autres pages…", "Arrêter", 0, len(ids), parent or self)
        prog.setWindowTitle("Toutes les pages")
        prog.setWindowModality(Qt.WindowModality.WindowModal)
        prog.setMinimumDuration(0)
        done = 0
        for n, eid in enumerate(ids):
            prog.setValue(n)
            prog.setLabelText(f"Page {n + 1} sur {len(ids)}…")
            QApplication.processEvents()
            if prog.wasCanceled():
                break
            entry = self.page_entries.get(eid)
            try:
                path = self.get_highres_path_for_entry(entry)
                img = QImage(path) if path else QImage()
                if img.isNull():
                    continue
                rot = entry.get("rotation", 0) or 0
                if rot % 360:
                    img = img.transformed(QTransform().rotate(rot), Qt.TransformationMode.SmoothTransformation)
                W, H = img.width(), img.height()
                rect = QRect(round(frac[0] * W), round(frac[1] * H), round(frac[2] * W), round(frac[3] * H)).intersected(img.rect())
                if rect.width() < 20 or rect.height() < 20:
                    continue
                if entry["is_image"] is False:
                    entry["dpi"] = pdf_page_dpi(entry["source_path"], entry["source_page"])
                out = img.copy(rect)
                new_path = os.path.join(self.work_dir_obj.name, f"edited-{eid}-{self.next_entry_id}.png")
                self.next_entry_id += 1
                if not out.save(new_path, "PNG"):
                    continue
            except Exception:                   # noqa: BLE001 - une page qui échoue ne gêne pas les autres
                continue
            self.original_entries.setdefault(eid, dict(entry))
            entry.update(source_path=new_path, thumb_path=new_path, is_image=True, source_page=None, rotation=0)
            if eid in self.cards:
                self.cards[eid].set_rotation(0)
                self.cards[eid].reload_thumbnail(new_path)
                self.cards[eid].set_modified_marker(True)
            self.modified_entries.add(eid)
            done += 1
        prog.setValue(len(ids))
        if done:
            self.refresh_order_list()
            self.status_saved.setText(f"✓ Cadre appliqué à {done} autre(s) page(s) (« Restaurer » pour revenir en arrière)")
        return done

    def start_auto_straighten(self, entry_ids, feeder=False):
        """Redresse en arrière-plan les pages qui viennent d'être numérisées (inclinaison de quelques degrés).
        Avec le chargeur, la case se coche toute seule la première fois ; sur la vitre, elle reste au choix.
        Si l'orientation automatique travaille encore, on attend qu'elle ait fini (page couchée → d'abord droite)."""
        box = getattr(self, "auto_straight_checkbox", None)
        if box is None:
            return
        if feeder and not getattr(self, "_last_scan_feeder", False) and not box.isChecked():
            box.setChecked(True)
            self.status_saved.setText("Redressement automatique activé : le chargeur fait souvent passer les "
                                      "feuilles de travers (case décochable à gauche).")
        self._last_scan_feeder = bool(feeder)
        straight_log(f"demande de redressement : {len(entry_ids or [])} page(s) {list(entry_ids or [])}, chargeur={bool(feeder)}, "
                     f"case cochée={box.isChecked()}, orientation en cours={getattr(self, '_orient_running', 0)}")
        if not entry_ids or not box.isChecked():
            return
        if getattr(self, "_orient_running", 0) > 0:
            straight_log("  -> mis en attente : l'orientation automatique travaille encore")
            self._straighten_wait = list(getattr(self, "_straighten_wait", [])) + list(entry_ids)
            return
        self._run_straighten(entry_ids)

    def _run_straighten(self, entry_ids):
        import queue
        import threading
        jobs = []
        for eid in entry_ids:
            e = self.page_entries.get(eid)
            if e and e.get("is_image") and os.path.isfile(e.get("source_path", "")):
                jobs.append((eid, e["source_path"], e.get("rotation", 0) or 0))
            else:
                straight_log(f"page {eid} : ignorée (page absente, pas une image, ou fichier introuvable)")
        straight_log(f"lancement de la mesure sur {len(jobs)} page(s)")
        if not jobs:
            return
        if getattr(self, "_straight_queue", None) is None:
            self._straight_queue = queue.Queue()
            self._straight_running = 0
            self._straight_done = 0
            self._straight_seq = 0
            self._straight_timer = QTimer(self)
            self._straight_timer.setInterval(300)
            self._straight_timer.timeout.connect(self._straight_poll)
        out_q = self._straight_queue
        work_dir = self.work_dir_obj.name
        self._straight_seq += 1
        seq = self._straight_seq

        def worker():
            for eid, src, rot in jobs:
                if _BG_STOP.is_set() or not os.path.isdir(work_dir):
                    break
                try:
                    t0 = time.time()
                    img = QImage(src)
                    if img.isNull():
                        straight_log(f"page {eid} : image illisible")
                        continue
                    if rot % 360:
                        img = img.transformed(QTransform().rotate(rot))
                    det = {}
                    angle = detect_skew(img, info=det)
                    head = (f"page {eid} : image {img.width()}x{img.height()}, rotation {rot}°, points sombres "
                            f"{det.get('points_sombres')}, seuil {det.get('seuil_sombre')}, angle mesuré "
                            f"{det.get('angle_trouve')}, netteté du pic {det.get('nettete_du_pic')} ({time.time() - t0:.1f} s)")
                    if angle is None:
                        straight_log(head + f" -> PAS DE REDRESSEMENT : {det.get('raison', 'angle non fiable')}")
                        continue
                    if abs(angle) < 0.3:
                        straight_log(head + f" -> PAS DE REDRESSEMENT : angle {angle}° sous le seuil de 0,3°")
                        continue                # pas assez de texte, ou déjà droite : on n'y touche pas
                    straight_log(head + f" -> redressement de {angle}°")
                    out_path = os.path.join(work_dir, f"straight-{seq}-{eid}.png")
                    chk, cut = trim_edge_dashes(redresser(img, angle))      # tirets sombres ramenés au bord par la rotation
                    if any(cut.values()):
                        straight_log(f"page {eid} : tirets sombres retirés au bord {cut}")
                    if chk.save(out_path, "PNG"):
                        after = detect_skew(chk)
                        straight_log(f"page {eid} : redressée de {angle}° -> image {chk.width()}x{chk.height()}, "
                                     f"angle restant mesuré {after} ({time.time() - t0:.1f} s en tout)")
                        out_q.put((eid, src, rot, out_path, angle))
                    else:
                        straight_log(f"page {eid} : ÉCHEC, image redressée non enregistrée")
                except Exception as exc:        # noqa: BLE001 - une page qui échoue ne gêne pas les autres
                    straight_log(f"page {eid} : ERREUR {type(exc).__name__} : {exc}")
            out_q.put(None)

        self._straight_running += 1
        th = threading.Thread(target=worker, daemon=True)
        _BG_THREADS.append(th)
        th.start()
        self._straight_timer.start()

    def _straight_poll(self):
        """Applique, dans le fil principal, les redressements calculés en arrière-plan."""
        import queue
        changed = 0
        while True:
            try:
                item = self._straight_queue.get_nowait()
            except queue.Empty:
                break
            if item is None:
                self._straight_running -= 1
                continue
            eid, src, rot, path, angle = item
            entry = self.page_entries.get(eid)
            if entry is None or entry.get("source_path") != src or (entry.get("rotation", 0) or 0) != rot:
                straight_log(f"page {eid} : résultat NON APPLIQUÉ, la page a changé entre-temps "
                             f"(supprimée={entry is None}, fichier changé={entry is not None and entry.get('source_path') != src}, "
                             f"rotation maintenant {entry.get('rotation') if entry else '-'} au lieu de {rot})")
                continue                        # page supprimée ou retouchée à la main entre-temps
            straight_log(f"page {eid} : redressement de {angle}° appliqué")
            self.original_entries.setdefault(eid, dict(entry))
            entry.update(source_path=path, thumb_path=path, rotation=0)
            if eid in self.cards:
                self.cards[eid].set_rotation(0)
                self.cards[eid].reload_thumbnail(path)
                self.cards[eid].set_modified_marker(True)
            self.modified_entries.add(eid)
            changed += 1
            self._straight_done += 1
        if changed:
            self.refresh_order_list()
        if self._straight_running <= 0 and self._straight_queue.empty():
            self._straight_timer.stop()
            if self._straight_done:
                self.status_saved.setText(
                    f"✓ Redressement automatique : {self._straight_done} page(s) remise(s) d'aplomb "
                    "(« Restaurer » pour revenir en arrière)")
            self._straight_done = 0

    def _orient_poll(self):
        """Applique, dans le fil principal, les rotations trouvées en arrière-plan."""
        import queue
        changed = 0
        while True:
            try:
                item = self._orient_queue.get_nowait()
            except queue.Empty:
                break
            if item is None:
                self._orient_running -= 1
                continue
            eid, angle = item
            entry = self.page_entries.get(eid)
            if entry is None or (entry.get("rotation", 0) or 0):
                continue                        # page supprimée, ou déjà pivotée à la main entre-temps
            self.original_entries.setdefault(eid, dict(entry))
            entry["rotation"] = angle
            self.modified_entries.add(eid)
            if eid in self.cards:
                self.cards[eid].set_rotation(angle)
                self.cards[eid].set_modified_marker(True)
            changed += 1
            self._orient_turned += 1
        if changed:
            self.refresh_order_list()
        if self._orient_running <= 0 and self._orient_queue.empty():
            self._orient_timer.stop()
            waiting, self._straighten_wait = getattr(self, "_straighten_wait", []), []
            if waiting:
                straight_log(f"orientation terminée ({self._orient_turned} page(s) pivotée(s)) : redressement des pages en attente {waiting}")
                self._run_straighten(waiting)
            if self._orient_turned:
                self.status_saved.setText(
                    f"✓ Orientation automatique : {self._orient_turned} page(s) remise(s) droite(s) "
                    "(« Pivoter » ou « Restaurer » pour revenir en arrière)")
            self._orient_turned = 0
