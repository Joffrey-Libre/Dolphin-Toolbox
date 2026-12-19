"""Éditeur : envoi du PDF par courriel et conversion en document ODT."""
import datetime
import os
import projet
import re
import shutil
import subprocess
import time

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QMessageBox
from pdf_ui import Busy

try:
    import pdf_compress          # niveaux de compression (module partagé)
except ImportError:
    pdf_compress = None


class EnvoiMixin:
    """Méthodes de PdfPagePickerWindow déplacées ici (code inchangé)."""

    def send_by_mail(self, _checked=False):
        """Bouton « Courriel » : assemble les pages cochées dans un PDF (dans le dossier de travail, jamais à côté de
        l'original) et ouvre le logiciel de messagerie par défaut avec ce PDF en pièce jointe (xdg-email, comme
        « Partager > Envoyer par courriel » de Dolphin). L'envoi reste à faire par l'utilisateur."""
        order = self.get_visible_order()
        if not order:
            return
        title = "Envoyer par courriel"
        base = os.path.splitext(os.path.basename(getattr(self, "last_output", None) or self.pdf_path or ""))[0] or "document"
        base = re.sub(r'[\\/:*?"<>|]+', "_", base).strip() or "document"
        work = os.path.join(self.work_dir_obj.name, "courriel")
        shutil.rmtree(work, ignore_errors=True)
        os.makedirs(work, exist_ok=True)
        job_pdf = os.path.join(work, base + ".pdf")
        busy = Busy(self)
        busy.title = title
        try:
            ok = self._create_pdf_run_inner(job_pdf, job_pdf, order, False, busy, print_mode=True)
        finally:
            busy.hide()
        if not ok or not os.path.isfile(job_pdf):
            return
        def mo(n):
            return f"{n / 1024 / 1024:.1f} Mo".replace(".", ",")
        size = os.path.getsize(job_pdf)
        if size > self.MAIL_COMPRESS_OVER and pdf_compress is not None:
            level = self.compress_level_combo.currentData() or "moyenne"
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Icon.Question)
            box.setWindowTitle(title)
            box.setText(f"<b>Ce PDF pèse {mo(size)}.</b><br><br>Beaucoup de messageries refusent ou ralentissent au-delà de "
                        f"quelques Mo. Le compresser avant de le joindre (niveau « {pdf_compress.LEVELS[level][2].lower()} » : "
                        f"{pdf_compress.LEVEL_DESCRIPTIONS[level]}) ?")
            box.setTextFormat(Qt.TextFormat.RichText)
            yes = box.addButton("Compresser (recommandé)", QMessageBox.ButtonRole.AcceptRole)
            box.addButton("Joindre tel quel", QMessageBox.ButtonRole.DestructiveRole)
            cancel = box.addButton("Annuler", QMessageBox.ButtonRole.RejectRole)
            box.setDefaultButton(yes)
            box.exec()
            clicked = box.clickedButton()
            if clicked is cancel or clicked is None:
                return
            if clicked is yes:
                small = os.path.join(work, base + ".compresse.pdf")
                busy = Busy(self)
                busy.title = title
                busy.stage("Compression du PDF...\nMerci de patienter.", 0, 100)
                try:
                    done, before, after = busy.call(pdf_compress.compress, job_pdf, small, level,
                                                    progress=lambda f: setattr(busy, "real", f))
                finally:
                    busy.hide()
                if done and os.path.isfile(small):
                    os.replace(small, job_pdf)
                    size = after
                    QMessageBox.information(self, title, f"Compression : {mo(before)} → {mo(after)}.\n\n"
                                            "Votre messagerie va s'ouvrir avec le PDF en pièce jointe.")
                else:
                    QMessageBox.information(self, title, "La compression n'a rien gagné sur ce document : "
                                            "le PDF d'origine est joint.")
        if size > self.MAIL_MAX:
            r = QMessageBox.question(self, title,
                f"Ce PDF pèse {mo(size)} : la plupart des messageries refusent une pièce jointe aussi lourde.\n\n"
                "Préparer quand même le message ?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
            if r != QMessageBox.StandardButton.Yes:
                return
        mailer = shutil.which("xdg-email")
        try:
            if not mailer:
                raise OSError("xdg-email introuvable")
            subprocess.Popen([mailer, "--subject", base, "--attach", job_pdf],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        except OSError as exc:
            QMessageBox.warning(self, title,
                f"Impossible d'ouvrir votre messagerie ({exc}).\n\nLe PDF est prêt ici, vous pouvez le joindre à la main :\n{job_pdf}")

    def export_odt(self, _checked=False):
        """Bouton « En ODT » : convertit les pages cochées de « Ordre final » en document LibreOffice (ODT)
        modifiable. On réutilise le script du clic droit « Convertir en ODT » (convert_pdf_to_odt.sh) :
        il pose ses questions (mise en page ou texte simple, OCR pour un scan) et fait la conversion.
        Un PDF temporaire est fabriqué avec les retouches ; le PDF de l'utilisateur n'est pas touché et
        l'ODT est écrit à côté de lui, avec le même nom."""
        order = self.get_visible_order()
        if not order:
            return
        title = "Convertir en ODT"
        script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "convert_pdf_to_odt.sh")
        manque = []
        if not os.path.isfile(script):
            manque.append("le script de conversion en ODT (téléchargez de nouveau l'AppImage)" if projet.APPIMAGE else
                          "la fonction « PDF vers ODT » de l'installeur (relancez install.sh et cochez-la)")
        import office
        lo_bin = office.chemin_libreoffice() or ("flatpak:" + office.FLATPAK_ID if office.flatpak_libreoffice() else "")
        if not lo_bin:
            manque.append("LibreOffice (Writer)")
        if not projet.APPIMAGE and not shutil.which("kdialog"):     # Boîte à outils : questions posées avec kdialog
            manque.append("kdialog (les questions de la conversion s'affichent avec lui)")
        if not shutil.which("pdftotext"):
            manque.append("poppler-utils (pdftotext)")
        if manque:
            QMessageBox.warning(self, title, "La conversion en ODT ne peut pas démarrer, il manque :\n\n• "
                                + "\n• ".join(manque))
            return
        pdf_path = self.pdf_path or os.path.expanduser("~/document.pdf")
        out_dir = os.path.dirname(os.path.abspath(pdf_path))
        base = os.path.splitext(os.path.basename(pdf_path))[0] or "document"
        dest = os.path.join(out_dir, base + ".odt")
        if not os.access(out_dir, os.W_OK):
            QMessageBox.warning(self, title, f"Impossible d'écrire dans le dossier :\n{out_dir}")
            return
        if os.path.exists(dest):
            r = QMessageBox.question(self, title, f"« {base}.odt » existe déjà dans ce dossier. Le remplacer ?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                     QMessageBox.StandardButton.No)
            if r != QMessageBox.StandardButton.Yes:
                return
        work = os.path.join(self.work_dir_obj.name, "odt")
        shutil.rmtree(work, ignore_errors=True)
        os.makedirs(work, exist_ok=True)
        job_pdf = os.path.join(work, base + ".pdf")       # même nom : le script en déduit celui de l'ODT
        busy = Busy(self)
        busy.title = title
        try:
            try:
                ok = self._create_pdf_run_inner(job_pdf, job_pdf, order, False, busy, print_mode=True)
            finally:
                busy.hide()
            if not ok or not os.path.isfile(job_pdf):
                return
            # Page-image (scan) sans OCR possible : l'ODT serait vide, on le dit avant de commencer.
            try:
                txt = subprocess.run(["pdftotext", job_pdf, "-"], capture_output=True, text=True, timeout=180).stdout
                text_len = len(re.sub(r"\s", "", txt))
            except (OSError, subprocess.SubprocessError):
                text_len = 1000
            if text_len < 20 and not shutil.which("ocrmypdf"):
                r = QMessageBox.question(self, title,
                    "Ces pages sont des images (scan) : sans reconnaissance de texte, le document ODT serait vide.\n\n"
                    + ("La reconnaissance de texte (ocrmypdf) est introuvable : téléchargez de nouveau l'AppImage "
                       "pour la retrouver.\n\nConvertir quand même ?" if projet.APPIMAGE else
                       "La reconnaissance de texte (ocrmypdf) n'est pas installée. Relancez install.sh et cochez "
                       "« OCR : texte cherchable » pour l'ajouter.\n\nConvertir quand même ?"),
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No)
                if r != QMessageBox.StandardButton.Yes:
                    return
            import ocr_langues
            env = dict(os.environ, ODT_OUTPUT_DIR=out_dir, OCR_LANGUES=ocr_langues.chaine() or "fra", LIBREOFFICE_BIN=lo_bin, ODT_DEPUIS_EDITEUR="1")
            busy.title = title
            busy.show("Conversion en ODT en cours.\n\nRépondez aux questions qui s'affichent (mise en page, "
                      "reconnaissance de texte) ;\nla conversion peut durer plusieurs minutes pour un scan.")
            started = time.time()
            try:
                busy.call(subprocess.run, ["bash", script, job_pdf], env=env, capture_output=True, text=True,
                          timeout=3600)
            finally:
                busy.hide()
            if os.path.isfile(dest) and os.path.getmtime(dest) >= started - 1:
                self.status_saved.setText(
                    f"✓ ODT créé à {datetime.datetime.now().strftime('%H:%M:%S')} — {os.path.basename(dest)}")
            # En cas d'échec ou d'annulation, le script a déjà affiché son propre message.
        except subprocess.TimeoutExpired:
            QMessageBox.warning(self, title, "La conversion a pris trop de temps et a été interrompue.")
        except Exception as exc:    # noqa: BLE001 - jamais de plantage
            QMessageBox.warning(self, title, f"Conversion impossible : {exc}")
        finally:
            shutil.rmtree(work, ignore_errors=True)
