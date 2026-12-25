"""Numérisation de l'éditeur de PDF avancé (Boîte à outils Dolphin) : recherche des scanners, profils, numérisation à plat
ou au chargeur, recto-verso (automatique ou semi-automatique), relecture des pages, journal des scans.

Ces méthodes ont été sorties de pdf_page_picker.py sans changer leur code (version 0.13.76) ; la fenêtre principale
les reçoit en héritant de ScanMixin."""
import sys
import os
import subprocess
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
        QApplication, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QCheckBox, QMessageBox,
        QProgressDialog, QRadioButton, QButtonGroup, QComboBox
    )
    from PyQt6.QtCore import Qt, QProcess, QEventLoop, QTimer
    from PyQt6.QtGui import QPixmap, QImage
except ImportError:
    print("ERREUR: python3-pyqt6 n'est pas installé.", file=sys.stderr)
    print(__import__("projet").CONSEIL_PYQT, file=sys.stderr)
    sys.exit(2)
import projet                # Boîte à outils ou éditeur seul (AppImage) : textes propres à chacun

# --- parties de l'éditeur déplacées dans des modules (code inchangé) ---
from pdf_ui import set_tooltip, pump_events, ask_text, bg_call
from pdf_scanclean import (
    SCANIMAGE, SCAN_CANCEL_GRACE_MS, quit_loop_if_start_fails, load_preferred_scan_device, save_preferred_scan_device,
    parse_scanner_devices, page_is_blank
)
from pdf_annot import params_are_default
from pdf_dialogs import GhostReviewDialog


try:
    from i18n import tr as _tr
except ImportError:
    def _tr(x):
        return x


def scan_log(text):
    """Journal des numérisations (~/.config/dolphin-scripts/scan.log) : une ligne par appel de scanimage, pour comprendre un
    échec. Sans conséquence si le fichier est illisible ; réduit au-delà de 300 Ko."""
    try:
        path = os.path.join(os.path.expanduser("~"), ".config", "dolphin-scripts", "scan.log")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if os.path.isfile(path) and os.path.getsize(path) > 300_000:
            with open(path, encoding="utf-8", errors="replace") as f:
                keep = f.read()[-100_000:]
            with open(path, "w", encoding="utf-8") as f:
                f.write(keep)
        with open(path, "a", encoding="utf-8") as f:
            f.write(f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S}  {text}\n")
    except OSError:
        pass


class ScanMixin:
    """Méthodes de numérisation de PdfPagePickerWindow."""

    def _scan_run(self, device_id, args_extra, out_pattern_check, label, busy_text, accept_nonzero=False):
        """Lance scanimage pour un appareil. Renvoie (statut, messages) ; statut : "ok", "annule", "absent" ou "echec"."""
        progress = QProgressDialog(busy_text, _tr("Annuler"), 0, 0, self)
        progress.setWindowTitle(f"Numériser - {label}" if label else "Numériser")
        progress.setWindowModality(Qt.WindowModality.NonModal)
        progress.setMinimumDuration(0)
        process = QProcess(self)
        process.setProgram(SCANIMAGE[0])
        process.setArguments(SCANIMAGE[1:] + args_extra)
        # Le signal 'canceled' de QProgressDialog n'est pas toujours fiable : on le branche directement
        # et on interroge wasCanceled() une fois la boucle terminée.
        # On demande d'abord poliment à scanimage de s'arrêter (SIGTERM) : il dit alors au scanner d'annuler le
        # lot. Un kill brutal laisserait le scanner finir seul toutes les feuilles du chargeur. Si scanimage ne
        # répond pas dans le délai, on le tue.
        def stop_scanner():
            progress.setLabelText("Arrêt du scanner en cours…")
            for b in progress.findChildren(QPushButton):
                b.setEnabled(False)          # (pas de setCancelButton(None) : on est dans le clic de ce bouton)
            progress.show()                  # cancel() l'a cachée : on la remontre le temps que le scanner s'arrête
            process.write(b"stop\n")         # lu par le programme de Windows, où terminate() n'arrête rien sans fenêtre
            process.terminate()
            QTimer.singleShot(SCAN_CANCEL_GRACE_MS, lambda: process.kill()
                              if process.state() != QProcess.ProcessState.NotRunning else None)
        progress.canceled.connect(stop_scanner)
        loop = QEventLoop()
        process.finished.connect(loop.quit)
        quit_loop_if_start_fails(process, loop)
        started = time.monotonic()
        process.start()
        progress.show()
        loop.exec()
        was_cancelled = progress.wasCanceled()
        progress.close()
        if not was_cancelled and process.error() == QProcess.ProcessError.FailedToStart:
            scan_log(f"scanimage introuvable ({device_id})")
            return "absent", ""
        if was_cancelled:
            scan_log(f"annulé après {time.monotonic() - started:.1f} s : {device_id}")
            return "annule", ""
        err = bytes(process.readAllStandardError()).decode(errors="replace")
        # Avec un chargeur, scanimage se termine en erreur quand il n'y a plus de feuille : les pages déjà faites comptent.
        good = bool(out_pattern_check()) and (accept_nonzero or process.exitCode() == 0)
        scan_log(f"scanimage {' '.join(args_extra)} -> code {process.exitCode()}, {time.monotonic() - started:.1f} s, "
                 f"{'accepté' if good else 'échec'} ; {' | '.join(err.strip().splitlines()[-4:])[:500]}")
        if good:
            return "ok", err
        return "echec", err

    def perform_scan(self, device_id, mode, resolution, device_label="", source=None, size=None, size_option="",
                     fallbacks=(), preview_only=False, extra=()):
        """Lance réellement la numérisation avec les paramètres déjà connus et ajoute le résultat à la grille.
        Utilisée par le scan personnalisé et par les profils à un clic.
        - source : « Flatbed », « ADF »… (seulement si le scanner l'a annoncée) ; avec un chargeur, toutes les
          feuilles chargées sont numérisées et ajoutées, une page chacune ;
        - fallbacks : autres noms du même scanner, essayés si le premier ne s'ouvre pas ;
        - preview_only : essai rapide, rien n'est ajouté ; renvoie le chemin de l'image ou False."""
        import glob as _glob
        self._last_scan_ids = []
        work_dir = self.work_dir_obj.name
        feeder = bool(source) and scan_tools is not None and scan_tools.is_feeder(source) and not preview_only
        base = f"scan-{self.next_entry_id}"
        output_path = os.path.join(work_dir, base + ".png")
        prefix = os.path.join(work_dir, base + "-lot")
        errors = []
        used = None
        candidates = [device_id] + [d for d in fallbacks if d != device_id]
        tried = []
        extended = False
        busy_tries = 0
        while True:
            pending = [c for c in candidates if c not in tried]
            if not pending:
                # Les noms d'un scanner changent d'un jour à l'autre (airscan:e0 / e1, USB ou réseau) : on relit la liste
                # actuelle et on essaie les autres noms du même appareil avant de renoncer.
                if extended or scan_tools is None:
                    break
                extended = True
                candidates += [d for d in self._related_scanner_ids(device_id) if d not in candidates]
                continue
            cand = pending[0]
            tried.append(cand)
            for old in _glob.glob(prefix + "-*.png") + [output_path]:
                try:
                    os.remove(old)
                except OSError:
                    pass
            if scan_tools is not None:
                args = scan_tools.scan_args(cand, mode, resolution, None if feeder else output_path, source, size,
                                            size_option, prefix if feeder else None, extra)
            else:
                args = ["-d", cand, "--format=png", f"--mode={mode}", f"--resolution={resolution}", "-o", output_path]
            if feeder:
                check = lambda: bool(_glob.glob(prefix + "-*.png"))      # noqa: E731
                text = "Numérisation des feuilles du chargeur en cours...\nLa page suivante s'ajoutera d'elle-même."
            else:
                check = lambda: os.path.isfile(output_path)               # noqa: E731
                text = "Acquisition de la page en cours..."
            text = self._scan_mode_line(feeder) + "\n\n" + text
            status, err = self._scan_run(cand, args, check, device_label, text, accept_nonzero=feeder)
            if status == "absent":
                QMessageBox.critical(
                    self, "Scanner indisponible",
                    "Impossible de lancer « scanimage ».\n\n" + (
                    "La numérisation demande le paquet SANE de votre distribution (« sane-backends », ou « sane-utils » sous Debian/Ubuntu)."
                    if projet.APPIMAGE else "Installez le paquet SANE (sane-backends), par exemple en relançant install.sh."))
                return False
            if status == "annule":
                # Une feuille déjà numérisée dans le chargeur n'est pas perdue.
                if not (feeder and check()):
                    return False
                used = cand
                break
            if status == "ok":
                used = cand
                break
            errors.append((cand, err.strip()))
            # « Document feeder out of documents » : le scanner est joignable mais voit le chargeur vide (pile mal
            # poussée, ou posée pendant qu'il finissait la passe). Essayer un autre nom (USB…) ne servirait à rien et
            # noierait le vrai message : on demande à l'utilisateur de recaler la pile, puis on réessaie le même nom.
            if feeder and self._is_no_documents(err):
                if self._ask_reload_feeder():
                    tried.remove(cand)
                    errors.pop()
                    continue
                return False
            # « Device busy » : le scanner n'a pas fini la passe précédente (ou rend la feuille). Le même nom marche
            # dans quelques secondes : on réessaie ici, sans chercher d'autres noms ni bloquer la fenêtre.
            if "busy" in err.lower() and busy_tries < 10:
                busy_tries += 1
                tried.remove(cand)
                errors.pop()
                if not self._wait_scanner_ready(busy_tries, 10):
                    return False
        if used is None:
            detail = "\n\n".join(f"{c}\n{e[:300]}" for c, e in errors[-2:])
            hint = ""
            if source and feeder:
                hint = ("\n\nVérifiez que des feuilles sont bien chargées dans le chargeur, "
                        "bien calées, sans agrafe ni trombone.")
            QMessageBox.critical(self, "Échec de la numérisation",
                                 f"La numérisation a échoué.{hint}\n\n{detail[:600]}")
            return False

        if preview_only:
            return output_path
        save_preferred_scan_device(used)

        files = sorted(_glob.glob(prefix + "-*.png")) if feeder else [output_path]
        new_ids = []
        for path in files:
            entry_id = self.next_entry_id
            self.next_entry_id += 1
            self.page_entries[entry_id] = {
                "thumb_path": path, "source_path": path, "source_page": None,
                "is_image": True, "rotation": 0, "dpi": resolution,
            }
            self.add_card_to_grid(entry_id, path)
            new_ids.append(entry_id)
        self.update_subheader()
        self._last_scan_ids = list(new_ids)
        if feeder:
            self.status_saved.setText(f"✓ {len(new_ids)} feuille(s) numérisée(s) depuis le chargeur")

        def after_edges():
            self.start_auto_orient(new_ids)
            self.start_auto_straighten(new_ids, feeder)
        self.auto_clean_edges(new_ids, then=after_edges)      # en arrière-plan : les vignettes restent fluides
        return True

    def _run_scan_choice(self, c):
        """Lance la numérisation décrite par `c` (réglages de la fenêtre « Personnalisé », ou réglage nommé) :
        une passe normale, ou les deux passes du recto-verso semi-automatique."""
        args = (c["device"], c["mode"], c["resolution"], c.get("label", ""))
        kw = dict(source=c.get("source") or None, size=c.get("size") or None, size_option=c.get("size_option", ""),
                  fallbacks=tuple(c.get("fallbacks", ())), extra=tuple(c.get("extra", ())))
        before = set(self.grid_order)
        if c.get("semi_duplex") and scan_tools is not None and scan_tools.is_feeder(c.get("source")):
            result = self.scan_semi_duplex(*args, **kw)
        else:
            result = self.perform_scan(*args, **kw)
        if c.get("ghost_check") and result:
            fresh = [e for e in self.grid_order if e not in before and e in self.page_entries]
            if fresh:
                self._review_ghost_when_ready(fresh)
        return result

    def _scan_post_busy(self):
        """Vrai tant que les traitements automatiques en arrière-plan d'un scan (bords, orientation, redressement) travaillent."""
        q = getattr(self, "_straight_queue", None)
        return bool(getattr(self, "_edges_running", 0) > 0 or getattr(self, "_orient_running", 0) > 0
                    or getattr(self, "_straight_running", 0) > 0 or getattr(self, "_straighten_wait", None)
                    or (q is not None and not q.empty()))

    def _review_ghost_when_ready(self, ids, tries=0):
        """Ouvre la fenêtre « Vérifier la transparence » une fois les traitements automatiques du scan terminés (sinon la
        page corrigée serait ensuite remplacée par leur résultat)."""
        if self._scan_post_busy() and tries < 400:
            self.status_saved.setText("Finition des pages numérisées (bords, sens, redressement)… la vérification de la "
                                      "transparence suivra.")
            if getattr(self, "_ghost_wait", None) is None:
                self._ghost_wait = self._small_wait("Finition des pages numérisées…\n(bords, sens, redressement)\n"
                                                    "La vérification de la transparence suivra.")
            QTimer.singleShot(500, lambda: self._review_ghost_when_ready(ids, tries + 1))
            return
        self._close_ghost_wait()
        self.review_ghost(ids)

    def _small_wait(self, text, title="Numérisation terminée"):
        """Petite fenêtre d'attente sans bouton (sert entre la fin d'un scan et l'ouverture de la fenêtre suivante)."""
        dlg = QProgressDialog(text, None, 0, 0, self)
        dlg.setWindowTitle(title)
        dlg.setCancelButton(None)
        dlg.setWindowModality(Qt.WindowModality.NonModal)
        dlg.setMinimumDuration(0)
        dlg.show()
        pump_events(80)
        return dlg

    def _close_ghost_wait(self):
        dlg = getattr(self, "_ghost_wait", None)
        self._ghost_wait = None
        if dlg is not None:
            dlg.close()

    def review_ghost(self, ids):
        """Fenêtre « Transparence et fond des pages » sur les pages `ids` ; « Appliquer » corrige toutes ces pages."""
        ids = [e for e in ids if e in self.page_entries]
        pages = []
        for eid in ids:
            path = self.get_highres_path_for_entry(self.page_entries[eid])
            if path:
                pages.append((eid, path, self.page_entries[eid].get("rotation", 0) or 0))
        if not pages:
            return 0
        wait = self._small_wait("Préparation de la vérification de la transparence…\nLes pages s'affichent dans un instant.")
        try:
            dlg = GhostReviewDialog(self, pages, self.work_dir_obj.name)
            dlg.resize(1040, 900)
        finally:
            wait.close()
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return 0
        prm = dlg.params()
        if params_are_default(prm):
            return 0
        return self.apply_params_to_pages(prm, None, parent=self, only=ids, confirm=False)

    def _scan_mode_line(self, feeder):
        """Ligne indicative de la fenêtre de progression : source et, en recto-verso semi-automatique, la passe."""
        passe = getattr(self, "_scan_pass", None)
        if passe == 1:
            return "Chargeur · recto-verso semi-automatique\nPasse 1 sur 2 : les rectos"
        if passe == 2:
            return "Chargeur · recto-verso semi-automatique\nPasse 2 sur 2 : les versos"
        return "Source : chargeur automatique" if feeder else "Source : vitre"

    def scan_semi_duplex(self, *args, **kw):
        """Recto-verso semi-automatique : une passe pour les rectos, la pile est retournée d'un bloc, une passe pour
        les versos (qui sortent dans l'ordre inverse), puis les pages sont intercalées : recto 1, verso 1, recto 2…
        Les versos entièrement blancs sont signalés à la fin ; rien n'est retiré sans l'accord de l'utilisateur."""
        self._scan_pass = 1
        try:
            first = self.perform_scan(*args, **kw)
        finally:
            self._scan_pass = None
        if not first or not self._last_scan_ids:
            return False
        rectos = list(self._last_scan_ids)
        box = QMessageBox(self)
        box.setWindowTitle("Recto-verso semi-automatique")
        box.setIcon(QMessageBox.Icon.Information)
        box.setText(f"{len(rectos)} feuille(s) numérisée(s) : ce sont les rectos.\n\n"
                    "Retournez maintenant toute la pile d'un bloc, sans changer l'ordre des feuilles, remettez-la dans "
                    "le chargeur, puis cliquez sur « Numériser les versos ».\n\nVérifiez aussi que la vitre est restée vide.")
        go = box.addButton("Numériser les versos", QMessageBox.ButtonRole.AcceptRole)
        box.addButton("Annuler", QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(go)
        box.exec()
        if box.clickedButton() is not go:
            self.status_saved.setText(f"{len(rectos)} recto(s) gardé(s) tels quels (recto-verso annulé)")
            return True
        self._scan_pass = 2
        try:
            second = self.perform_scan(*args, **kw)
        finally:
            self._scan_pass = None
        if not second or not self._last_scan_ids:
            QMessageBox.information(self, "Recto-verso semi-automatique",
                                    "Les versos n'ont pas été numérisés : les rectos restent dans la grille.")
            return True
        versos = list(self._last_scan_ids)[::-1]          # pile retournée d'un bloc : la dernière feuille sort la première
        if len(versos) == len(rectos) - 1:
            # Un verso de moins : le plus souvent la dernière feuille n'avait rien au verso et n'a pas été remise dans le
            # chargeur. Les versos sortent à l'envers, donc ceux qui restent suivent bien les premiers rectos.
            QMessageBox.information(
                self, "Recto-verso semi-automatique",
                f"{len(rectos)} recto(s) mais {len(versos)} verso(s) : il manque un verso.\n\n"
                "Si ce n'est pas la dernière feuille, vérifiez les pages dans la grille après l'intercalage.")
        elif len(versos) != len(rectos):
            ask = QMessageBox.question(
                self, "Recto-verso semi-automatique",
                f"{len(rectos)} recto(s) mais {len(versos)} verso(s) : une feuille a peut-être été mal prise ou prise "
                "deux fois.\n\nIntercaler quand même ? (les pages en trop sont placées à la fin ; vous pourrez "
                "tout vérifier et réordonner ensuite)",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.Yes)
            if ask != QMessageBox.StandardButton.Yes:
                return True
        self._interleave_pages(rectos, versos)
        self._offer_remove_blank(versos)
        return True

    def _interleave_pages(self, rectos, versos):
        """Remplace, dans la grille, les rectos suivis des versos par recto 1, verso 1, recto 2, verso 2…"""
        seq = []
        for i in range(max(len(rectos), len(versos))):
            if i < len(rectos):
                seq.append(rectos[i])
            if i < len(versos):
                seq.append(versos[i])
        moved = set(seq)
        starts = [self.grid_order.index(e) for e in rectos if e in self.grid_order]
        pos = min(starts) if starts else len(self.grid_order)
        before = [e for e in self.grid_order[:pos] if e not in moved]
        after = [e for e in self.grid_order[pos:] if e not in moved]
        self.grid_order = before + seq + after
        self.relayout_grid()
        self.refresh_order_list()
        self.update_subheader()
        self.status_saved.setText(f"✓ Recto-verso : {len(seq)} pages intercalées (recto 1, verso 1, recto 2…)")

    def _offer_remove_blank(self, versos):
        """Signale les versos entièrement blancs (jamais les rectos) et propose de les retirer ; par défaut, tout est gardé."""
        blank = []
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            for eid in versos:
                entry = self.page_entries.get(eid)
                if not entry:
                    continue
                img = QImage(entry["source_path"])
                if not img.isNull() and page_is_blank(img):
                    blank.append(eid)
        finally:
            QApplication.restoreOverrideCursor()
        if not blank:
            return 0
        nums = ", ".join(str(self.grid_order.index(e) + 1) for e in blank if e in self.grid_order)
        box = QMessageBox(self)
        box.setWindowTitle("Versos blancs")
        box.setIcon(QMessageBox.Icon.Question)
        box.setText(f"{len(blank)} verso(s) semblent entièrement vides (page(s) {nums} de la grille).\n\n"
                    "Un verso qui porte seulement un numéro de page n'est pas compté comme vide. Rien n'est retiré "
                    "sans votre accord.")
        keep = box.addButton("Tout garder", QMessageBox.ButtonRole.RejectRole)
        drop = box.addButton("Retirer ces pages", QMessageBox.ButtonRole.AcceptRole)
        box.setDefaultButton(keep)
        box.exec()
        if box.clickedButton() is not drop:
            return 0
        for eid in blank:
            self.page_entries.pop(eid, None)
            self.modified_entries.discard(eid)
            self.explicitly_moved.discard(eid)
        self.rebuild_grid()
        self.refresh_order_list()
        self.update_subheader()
        self.status_saved.setText(f"✓ {len(blank)} verso(s) blanc(s) retiré(s)")
        return len(blank)

    def _on_scan_profile_chosen(self, index):
        """Choisir « Personnalisé... » dans la liste ouvre tout de suite la fenêtre de réglages (sans attendre un clic
        sur le bouton de numérisation) ; si on l'annule, la liste revient au réglage précédent."""
        combo = self.scan_profile_combo
        self._scan_custom = None                      # tout changement de choix fait oublier les réglages perso
        self._update_scan_tooltip()
        if combo.itemData(index) is not None:
            self._scan_prev_index = index
            return
        self._scan_started = False
        self.scan_and_add()
        if not self._scan_started:
            combo.setCurrentIndex(min(self._scan_prev_index, combo.count() - 1))
            self._update_scan_tooltip()

    def _update_scan_tooltip(self):
        """Info-bulle de la liste : résumé des réglages « Personnalisé » gardés (ex. « Personnalisé : chargeur · Color · 300 ppp »)."""
        c = self._scan_custom
        combo = self.scan_profile_combo
        if not hasattr(self, "_scan_combo_tip"):
            self._scan_combo_tip = combo.toolTip()
        if c:
            parts = [c.get("source") or c.get("label") or "scanner", c.get("mode", ""), f"{c.get('resolution', '')} ppp"]
            combo.setToolTip("Personnalisé : " + " · ".join(str(x) for x in parts if x) + "\n(choisir un autre réglage puis revenir ici pour les modifier)")
        else:
            combo.setToolTip(self._scan_combo_tip)

    def reload_scan_profiles(self, select=None):
        """Remet dans la liste les réglages nommés enregistrés par l'utilisateur, juste avant « Personnalisé... »."""
        combo = self.scan_profile_combo
        for i in range(combo.count() - 1, -1, -1):
            if isinstance(combo.itemData(i), dict):
                combo.removeItem(i)
        if scan_tools is None:
            return
        pos = combo.count() - 1                       # « Personnalisé... » reste en dernier
        for prof in scan_tools.load_profiles():
            combo.insertItem(pos, "★ " + prof["name"], prof)
            pos += 1
        if select:
            for i in range(combo.count()):
                d = combo.itemData(i)
                if isinstance(d, dict) and d.get("name") == select:
                    combo.setCurrentIndex(i)
                    break

    @staticmethod
    def _is_no_documents(err):
        low = err.lower()
        return "out of documents" in low or "no_docs" in low or "no documents" in low

    def _ask_reload_feeder(self):
        """Le chargeur est vu vide : propose de recaler la pile puis de réessayer (True) ou d'abandonner (False)."""
        box = QMessageBox(self)
        box.setWindowTitle("Chargeur vide ?")
        box.setIcon(QMessageBox.Icon.Warning)
        box.setText("Le scanner répond, mais il voit le chargeur vide.\n\n"
                    "Attendez qu'il soit complètement arrêté, sortez la pile, retapez-la sur la table et remettez-la en la "
                    "poussant jusqu'au fond, guides serrés. Puis cliquez sur « Réessayer ».")
        retry = box.addButton("Réessayer", QMessageBox.ButtonRole.AcceptRole)
        box.addButton("Annuler", QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(retry)
        box.exec()
        return box.clickedButton() is retry

    def _wait_scanner_ready(self, n, total, seconds=3):
        """Pause avant un nouvel essai quand le scanner répond « occupé » : fenêtre d'attente (la fenêtre principale reste
        réactive). Renvoie False si l'utilisateur annule."""
        dlg = QProgressDialog(f"Le scanner n'est pas encore prêt (il termine la passe précédente).\n"
                              f"Nouvel essai dans {seconds} s… ({n}/{total})", "Annuler", 0, 0, self)
        dlg.setWindowTitle("Scanner occupé")
        dlg.setWindowModality(Qt.WindowModality.NonModal)
        dlg.setMinimumDuration(0)
        dlg.show()
        for _ in range(seconds * 4):
            pump_events(250)
            if dlg.wasCanceled():
                dlg.close()
                return False
        dlg.close()
        return True

    def _related_scanner_ids(self, device_id):
        """Autres noms, dans la liste actuelle de SANE, du scanner dont un nom vient d'échouer (meilleurs d'abord)."""
        try:
            done = bg_call(subprocess.run, ["scanimage", "-L"], capture_output=True, text=True, timeout=30)
        except (OSError, subprocess.SubprocessError):
            return []
        devices = parse_scanner_devices(done.stdout)
        if scan_tools is None or not devices:
            return []
        groups = scan_tools.group_devices(devices)
        for g in groups:
            if any(d[0] == device_id for d in g["devices"]):
                return [d[0] for d in g["devices"]]
        if len(groups) == 1:                     # un seul scanner détecté : c'est forcément lui
            return [d[0] for d in groups[0]["devices"]]
        return []

    def quick_scan(self):
        """Numérise immédiatement avec le profil actuellement sélectionné et le scanner déjà mémorisé, sans
        aucune fenêtre de configuration - pour numériser plusieurs pages rapidement, un clic chacune."""
        profile = self.scan_profile_combo.currentData()
        if profile is None:
            c = self._scan_custom
            if c and c.get("device"):                 # réglages perso déjà donnés : on numérise tout de suite
                self._run_scan_choice(c)
                return
            # "Personnalisé..." est sélectionné sans réglages encore donnés - fenêtre complète.
            self.scan_and_add()
            return

        if isinstance(profile, dict):                 # réglage nommé enregistré : il connaît son scanner
            self._run_scan_choice(profile)
            return

        preferred_device = load_preferred_scan_device()
        if not preferred_device:
            # Aucun scanner mémorisé pour l'instant : il faut d'abord passer par la fenêtre complète.
            self.scan_and_add()
            return

        mode, resolution = profile
        self.perform_scan(preferred_device, mode, resolution)

    def _scanimage_list(self):
        """Lance « scanimage -L ». Renvoie (démarré, sortie, erreurs) ; démarré = False si SANE est absent."""
        shared = getattr(self, "_scan_wait", None)
        progress = shared if shared is not None else QProgressDialog("Recherche des scanners...", None, 0, 0, self)
        progress.setWindowTitle("Numériser")
        progress.setWindowModality(Qt.WindowModality.NonModal)
        progress.setCancelButton(None)
        progress.setMinimumDuration(0)
        progress.show()
        QApplication.processEvents()
        process = QProcess(self)
        process.setProgram(SCANIMAGE[0])
        process.setArguments(SCANIMAGE[1:] + ["-L"])
        loop = QEventLoop()
        process.finished.connect(loop.quit)
        quit_loop_if_start_fails(process, loop)
        process.start()
        loop.exec()
        if shared is None:
            progress.close()
        if process.error() == QProcess.ProcessError.FailedToStart:
            return False, "", ""
        out = bytes(process.readAllStandardOutput()).decode(errors="replace")
        err = bytes(process.readAllStandardError()).decode(errors="replace")
        return True, out, err

    def find_scanners(self, use_cache=False):
        """Liste des scanners (identifiant, description), ou None si on abandonne. Quand rien n'est trouvé,
        la recherche est refaite une fois toute seule (un scanner en veille met parfois quelques secondes à
        répondre) ; ensuite seulement un message d'aide s'affiche, avec « Réessayer »."""
        cache = getattr(self, "_scan_list_cache", None)
        if use_cache and cache and time.time() - cache[0] < 600:
            return list(cache[1])        # liste vue il y a moins de 10 minutes : « Actualiser » la relit
        first = True
        while True:
            started, out, err = self._scanimage_list()
            if not started:
                QMessageBox.critical(
                    self, "Scanner indisponible",
                    "Le programme de numérisation (SANE) n'est pas installé.\n\n" + (
                    "Installez le paquet SANE de votre distribution :\n"
                    "« sane-backends », ou « sane-utils » sous Debian/Ubuntu." if projet.APPIMAGE else
                    "Relancez install.sh : il l'installe avec l'éditeur PDF.\n"
                    "(Paquet « sane-backends », ou « sane-utils » sous Debian/Ubuntu.)"))
                return None
            devices = parse_scanner_devices(out)
            if devices:
                self._scan_list_cache = (time.time(), list(devices))
                return devices
            if first:
                first = False
                loop = QEventLoop()
                QTimer.singleShot(2500, loop.quit)
                loop.exec()
                continue
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Icon.Warning)
            box.setWindowTitle("Aucun scanner détecté")
            box.setText("Aucun scanner n'a été trouvé.")
            box.setInformativeText(
                "Vérifiez dans cet ordre :\n"
                "• le scanner est allumé et prêt (pas en veille profonde) ;\n"
                "• USB : essayez un autre câble ou un autre port, ou débranchez puis rebranchez ;\n"
                "• réseau : il est sur le même réseau que cet ordinateur ; s'il est récent, installez aussi "
                "le pilote « sane-airscan » ;\n"
                "• puis cliquez sur « Réessayer ».\n\n"
                "Le bouton « Afficher les détails » donne le résultat brut de la recherche, "
                "utile pour demander de l'aide.")
            box.setDetailedText("Commande : scanimage -L\n\n" + (out.strip() or "(aucun appareil listé)")
                                + (("\n\nMessages :\n" + err.strip()) if err.strip() else ""))
            retry = box.addButton("Réessayer", QMessageBox.ButtonRole.AcceptRole)
            box.addButton("Annuler", QMessageBox.ButtonRole.RejectRole)
            box.exec()
            if box.clickedButton() is not retry:
                return None

    def scan_and_add(self):
        """Numérisation « Personnalisé... » : scanner (un seul nom par appareil), source (vitre ou chargeur),
        mode et résolution. Les options viennent du scanner lui-même : une option qu'il n'annonce pas n'est
        jamais proposée."""
        # Fenêtre d'attente pendant toute la préparation (recherche du scanner, lecture de ses possibilités) : sans
        # elle, rien ne s'affichait pendant ces quelques secondes.
        wait = QProgressDialog("Préparation de la numérisation…\nRecherche du scanner, merci de patienter.", None, 0, 0, self)
        wait.setWindowTitle("Numériser")
        wait.setCancelButton(None)
        wait.setMinimumDuration(0)
        wait.setWindowModality(Qt.WindowModality.NonModal)
        wait.show()
        pump_events(80)
        self._scan_wait = wait
        try:
            devices = self.find_scanners(use_cache=True)
        except Exception:
            wait.close()
            self._scan_wait = None
            raise
        if devices is None:
            wait.close()
            self._scan_wait = None
            return                          # SANE absent (message déjà affiché) ou recherche abandonnée
        if scan_tools is not None:
            known = {d for d, _n in devices}
            devices = list(devices) + [(d, n) for d, n in scan_tools.load_manual() if d not in known]

        dlg = QDialog(self)
        dlg.setWindowTitle("Numériser")
        dlg.setMinimumWidth(460)
        lay = QVBoxLayout(dlg)

        row = QHBoxLayout()
        row.addWidget(QLabel("Scanner :"))
        row.addStretch(1)
        refresh_btn = QPushButton("Actualiser")
        set_tooltip(refresh_btn, "Relance la recherche des scanners (utile si vous venez d'allumer le scanner "
                                 "ou de brancher le câble).")
        add_btn = QPushButton("Ajouter un scanner réseau…")
        set_tooltip(add_btn, "Pour un scanner que la recherche ne trouve pas : saisissez son adresse "
                             "(indiquée sur l'écran du scanner ou sur la page d'état de la box).")
        row.addWidget(refresh_btn)
        row.addWidget(add_btn)
        lay.addLayout(row)
        device_combo = QComboBox()
        lay.addWidget(device_combo)
        info = QLabel("")
        info.setWordWrap(True)
        info.setStyleSheet("color: #6b7280;")
        lay.addWidget(info)

        source_label = QLabel("Source :")
        source_combo = QComboBox()
        set_tooltip(source_combo, "Vitre : une feuille posée à plat, face vers le bas. Chargeur : une pile de "
                                  "feuilles, face vers le haut, dans le bac du dessus ; toutes sont numérisées "
                                  "à la suite et chacune devient une page.")
        lay.addWidget(source_label)
        lay.addWidget(source_combo)
        size_label = QLabel("Format du papier :")
        size_combo = QComboBox()
        lay.addWidget(size_label)
        lay.addWidget(size_combo)
        duplex_box = QCheckBox("Recto-verso automatique")
        lay.addWidget(duplex_box)
        semi_box = QCheckBox("Recto-verso semi-automatique (2 passes)")
        set_tooltip(semi_box,
            "Pour un chargeur qui ne numérise qu'une seule face (le scanner n'annonce pas de recto-verso automatique).<br>"
            "<b>Comment ça marche :</b><br>"
            "1. le chargeur numérise la pile des <b>rectos</b> ;<br>"
            "2. le logiciel vous demande de <b>retourner toute la pile d'un bloc</b> (sans changer l'ordre des feuilles) "
            "et de la remettre dans le chargeur ;<br>"
            "3. il numérise les <b>versos</b>, qui sortent à l'envers (dernière feuille d'abord) : il les remet dans "
            "l'ordre et les <b>intercale</b> tout seul : recto 1, verso 1, recto 2, verso 2…<br>"
            "<b>Versos blancs :</b> ils sont signalés à la fin, jamais retirés sans votre accord. Un verso qui porte "
            "seulement un numéro de page n'est pas considéré comme vide.<br>"
            "Mêmes réglages (couleur, résolution, format) pour les deux passes.")
        lay.addWidget(semi_box)
        feeder_note = QLabel("Avant de lancer : <b>vitre vide</b>, capot fermé, pile calée contre le fond, sans agrafe ni "
                             "trombone. Une feuille oubliée sur la vitre peut faire passer des pages en trop.")
        feeder_note.setWordWrap(True)
        feeder_note.setStyleSheet("color: palette(windowText);")
        feeder_note.hide()
        lay.addWidget(feeder_note)
        ghost_box = QCheckBox("Vérifier la transparence après le scan")
        set_tooltip(ghost_box,
            "Pour une feuille fine dont le <b>verso se voit à travers</b> le papier.<br>"
            "Une fois le scan terminé (et les deux passes du recto-verso intercalées), une fenêtre montre l'original et le "
            "résultat côte à côte : parcourez les pages avec « Précédente / Suivante », réglez le curseur, puis appliquez à "
            "toutes les pages ou gardez tel quel. Rien n'est changé sans votre accord.<br>"
            "<b>Conseil :</b> faites d'abord un essai sur <b>une seule feuille</b> pour trouver le bon réglage avant un gros lot.")
        lay.addWidget(ghost_box)
        for w_ in (source_label, source_combo, size_label, size_combo, duplex_box, semi_box, feeder_note):
            w_.setVisible(False)

        def fit():
            """La fenêtre ne grandissait pas quand une ligne apparaissait (texte coupé) : on lui laisse la hauteur voulue."""
            lay.invalidate()
            lay.activate()
            need = lay.totalHeightForWidth(dlg.width()) if lay.hasHeightForWidth() else dlg.sizeHint().height()
            need = max(need, dlg.sizeHint().height())
            if need > dlg.height():
                dlg.resize(dlg.width(), need)

        def update_semi():
            """La case n'a de sens qu'avec un chargeur qui ne fait pas le recto-verso tout seul."""
            feeder = (not source_combo.isHidden() and scan_tools is not None
                      and scan_tools.is_feeder(source_combo.currentData()))
            show = bool(feeder and duplex_box.isHidden())
            feeder_note.setVisible(bool(feeder))
            semi_box.setVisible(show)
            if not show:
                semi_box.setChecked(False)
            QTimer.singleShot(0, fit)

        lay.addWidget(QLabel("Mode de numérisation :"))
        color_radio = QRadioButton("Couleur")
        color_radio.setChecked(True)
        gray_radio = QRadioButton("Noir et blanc (niveaux de gris)")
        group = QButtonGroup(dlg)
        group.addButton(color_radio)
        group.addButton(gray_radio)
        lay.addWidget(color_radio)
        lay.addWidget(gray_radio)

        lay.addWidget(QLabel("Qualité (résolution) :"))
        resolution_combo = QComboBox()
        for dpi, label in [(100, "100 ppp - rapide, basse qualité"),
                            (150, "150 ppp - correct pour du texte"),
                            (200, "200 ppp - texte et écriture restent nets, bon compromis"),
                            (300, "300 ppp - bonne qualité (recommandé)"),
                            (600, "600 ppp - haute qualité, plus lent")]:
            resolution_combo.addItem(label, dpi)
        resolution_combo.setCurrentIndex(3)  # 300 ppp par défaut
        lay.addWidget(resolution_combo)

        btn_row = QHBoxLayout()
        test_btn = QPushButton("Tester")
        set_tooltip(test_btn, "Fait une numérisation rapide en basse définition pour vérifier que le scanner "
                              "répond. Rien n'est ajouté à vos pages.")
        save_btn = QPushButton("Enregistrer ce réglage…")
        set_tooltip(save_btn, "Garde ce scanner et ces réglages sous un nom ; ils apparaîtront dans la liste "
                              "à côté du bouton « Numériser », avec une étoile.")
        cancel_btn = QPushButton("Annuler")
        cancel_btn.clicked.connect(dlg.reject)
        go_btn = QPushButton("Numériser")
        go_btn.setObjectName("primary")
        go_btn.clicked.connect(dlg.accept)
        btn_row.addWidget(test_btn)
        btn_row.addWidget(save_btn)
        btn_row.addStretch(1)
        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(go_btn)
        lay.addLayout(btn_row)

        state = {"opts": None, "dev": ""}

        def fill_devices(devs, keep=None):
            device_combo.blockSignals(True)
            device_combo.clear()
            if scan_tools is not None:
                groups = scan_tools.group_devices(devs)
            else:
                groups = [{"label": desc, "devices": [(i, desc)], "name": desc} for i, desc in devs]
            for g in groups:
                device_combo.addItem(g["label"], g)
            want = keep or load_preferred_scan_device()
            for i in range(device_combo.count()):
                if want and any(d[0] == want for d in device_combo.itemData(i)["devices"]):
                    device_combo.setCurrentIndex(i)
                    break
            device_combo.blockSignals(False)

        def current_group():
            return device_combo.currentData() or {"devices": [], "label": ""}

        def read_options():
            """Interroge le scanner choisi (les autres noms du même appareil servent de secours)."""
            g = current_group()
            state["opts"], state["dev"] = None, ""
            for w_ in (source_label, source_combo, size_label, size_combo, duplex_box, semi_box, feeder_note):
                w_.setVisible(False)
            source_combo.clear()
            size_combo.clear()
            if not g["devices"] or scan_tools is None:
                return
            info.setText("Lecture des possibilités du scanner…")
            key = tuple(d[0] for d in g["devices"])
            cached = self._scan_opts_cache.get(key)
            if cached is not None:                       # déjà lu dans cette session : pas besoin de réinterroger
                state["opts"], state["dev"] = cached
            last_err = ""
            if getattr(self, "_scan_wait", None) is not None:
                self._scan_wait.setLabelText("Préparation de la numérisation…\nLecture des possibilités du scanner "
                                             "(vitre, chargeur…), merci de patienter.")
            for _attempt in range(2 if cached is None else 0):   # un scanner en veille répond souvent au second essai
                for dev, _desc in g["devices"]:
                    opts, err = bg_call(scan_tools.read_options, dev)
                    if opts is not None:
                        state["opts"], state["dev"] = opts, dev
                        self._scan_opts_cache[key] = (opts, dev)
                        break
                    last_err = f"{dev} : {err}"
                if state["opts"] is not None:
                    break
                pump_events(1500)
            o = state["opts"]
            if o is None:
                state["dev"] = g["devices"][0][0]
                info.setText("Le scanner n'a pas donné la liste de ses possibilités (vitre / chargeur…), il est peut-être "
                             "en veille ou occupé : « Actualiser » permet de réessayer. Les réglages standard restent "
                             "utilisables. Détail : " + last_err[:160])
                return
            info.setText("")
            if len(o["sources"]) >= 2:
                for src in o["sources"]:
                    source_combo.addItem(scan_tools.source_label(src), src)
                idx = source_combo.findData(o["source_default"])
                if idx >= 0:
                    source_combo.setCurrentIndex(idx)
                source_label.setVisible(True)
                source_combo.setVisible(True)
            if o["sizes"]:
                for sz in o["sizes"]:
                    size_combo.addItem(sz, sz)
                size_label.setVisible(True)
                size_combo.setVisible(True)
            duplex_box.setVisible(bool(o["duplex_option"]))
            update_semi()
            if o["sources"] and not o["has_duplex"]:
                info.setText("Ce scanner n'annonce pas de numérisation recto-verso automatique : "
                             "pour un recto-verso, numérisez le recto puis le verso.")
            QTimer.singleShot(0, fit)

        def chosen():
            g = current_group()
            devs = [d[0] for d in g["devices"]]
            primary = state["dev"] or (devs[0] if devs else "")
            src = source_combo.currentData() if not source_combo.isHidden() else None
            size = size_combo.currentData() if not size_combo.isHidden() else None
            o = state["opts"] or {}
            return {
                "device": primary, "fallbacks": [d for d in devs if d != primary], "label": g.get("label", ""),
                "mode": "Color" if color_radio.isChecked() else "Gray",
                "resolution": resolution_combo.currentData(),
                "source": src or "", "size": size or "", "size_option": o.get("size_option", "") if size else "",
                "extra": ["--duplex=yes"] if not duplex_box.isHidden() and duplex_box.isChecked() else [],
                "semi_duplex": bool(not semi_box.isHidden() and semi_box.isChecked()),
                "ghost_check": bool(ghost_box.isChecked()),
            }

        def do_refresh():
            self._scan_opts_cache.clear()
            found = self.find_scanners()
            if found is None:
                return
            if scan_tools is not None:
                known = {d for d, _n in found}
                found = list(found) + [(d, n) for d, n in scan_tools.load_manual() if d not in known]
            fill_devices(found, (current_group()["devices"] or [("", "")])[0][0])
            read_options()

        def do_add():
            host, ok = ask_text(self, "Ajouter un scanner réseau",
                                "Adresse du scanner (par exemple 192.168.1.49) :")
            host = (host or "").strip()
            if not ok or not host:
                return
            if scan_tools is None or not scan_tools.valid_host(host):
                QMessageBox.warning(dlg, "Adresse", "Cette adresse ne semble pas valide.")
                return
            dev, _opts = bg_call(scan_tools.test_manual, host)
            if not dev:
                QMessageBox.warning(
                    dlg, "Scanner introuvable",
                    f"Aucun scanner n'a répondu à l'adresse {host}.\n\n"
                    "Vérifiez qu'il est allumé, sur le même réseau, et que l'adresse est la bonne. "
                    "Certains modèles anciens ne se laissent pas trouver par adresse : installez alors "
                    "« sane-airscan » ou le pilote du fabricant.")
                return
            name, ok = ask_text(self, "Nom du scanner", "Nom à afficher :", f"Scanner réseau {host}")
            scan_tools.save_manual(dev, (name or "").strip() or f"Scanner réseau {host}")
            do_refresh_with(dev)

        def do_refresh_with(dev):
            self._scan_opts_cache.clear()
            found = self.find_scanners()
            if found is None:
                found = []
            known = {d for d, _n in found}
            found = list(found) + [(d, n) for d, n in scan_tools.load_manual() if d not in known]
            fill_devices(found, dev)
            read_options()

        def do_test():
            c = chosen()
            if not c["device"]:
                return
            src = c["source"] if c["source"] and not scan_tools.is_feeder(c["source"]) else (c["source"] or None)
            res = self.perform_scan(c["device"], "Gray", 75, c["label"], source=src, fallbacks=tuple(c["fallbacks"]),
                                    preview_only=True)
            if not res:
                return
            pix = QPixmap(res)
            box = QDialog(dlg)
            box.setWindowTitle("Essai réussi")
            bl = QVBoxLayout(box)
            bl.addWidget(QLabel("Le scanner répond. Voici l'essai (basse définition, non conservé) :"))
            pic = QLabel()
            pic.setPixmap(pix.scaled(300, 400, Qt.AspectRatioMode.KeepAspectRatio,
                                     Qt.TransformationMode.SmoothTransformation))
            pic.setAlignment(Qt.AlignmentFlag.AlignCenter)
            bl.addWidget(pic)
            okb = QPushButton("Fermer")
            okb.clicked.connect(box.accept)
            bl.addWidget(okb)
            box.exec()

        def do_save():
            c = chosen()
            if not c["device"] or scan_tools is None:
                return
            name, ok = ask_text(self, "Enregistrer ce réglage", "Nom du réglage (par exemple « Factures chargeur ») :")
            name = (name or "").strip()
            if not ok or not name:
                return
            c["name"] = name
            if scan_tools.save_profile(c):
                self.reload_scan_profiles(select=name)
                QMessageBox.information(dlg, "Réglage enregistré",
                                        f"« {name} » est maintenant dans la liste, à côté du bouton « Numériser ».")
            else:
                QMessageBox.warning(dlg, "Réglage", "Impossible d'enregistrer ce réglage.")

        fill_devices(devices)
        refresh_btn.clicked.connect(do_refresh)
        add_btn.clicked.connect(do_add)
        test_btn.clicked.connect(do_test)
        save_btn.clicked.connect(do_save)
        device_combo.currentIndexChanged.connect(lambda _i: read_options())
        source_combo.currentIndexChanged.connect(lambda _i: update_semi())
        read_options()
        wait.close()
        self._scan_wait = None
        QTimer.singleShot(0, fit)

        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        c = chosen()
        if not c["device"]:
            return
        self._scan_started = True
        if self.scan_profile_combo.currentData() is None:
            self._scan_custom = dict(c)
            self._update_scan_tooltip()
        self._run_scan_choice(c)
