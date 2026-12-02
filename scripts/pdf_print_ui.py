"""Impression côté fenêtre de l'éditeur de PDF avancé (Boîte à outils Dolphin) : volet d'impression, aperçu, page d'essai,
envoi à la file d'impression. La logique (options lp, aperçu, étalonnage) est dans pdf_print.py.

Ces méthodes ont été sorties de pdf_page_picker.py sans changer leur code (version 0.13.77) ; la fenêtre principale
les reçoit en héritant de PrintMixin."""
import sys
import os
import re
import subprocess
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
    import pymupdf
    HAS_PYMUPDF = True
except ImportError:
    try:
        import fitz as pymupdf      # anciennes versions de PyMuPDF (ex. Ubuntu 24.04 : python3-fitz)
        HAS_PYMUPDF = True
    except ImportError:
        HAS_PYMUPDF = False

try:
    from PyQt6.QtWidgets import QApplication, QDialog, QMessageBox, QProgressDialog
    from PyQt6.QtCore import Qt, QRectF, QMarginsF
    from PyQt6.QtGui import QPixmap, QPainter, QPageLayout, QColor
    from PyQt6.QtGui import QFont
    from PyQt6.QtPrintSupport import QPrinter, QPrintDialog
except ImportError:
    print("ERREUR: python3-pyqt6 n'est pas installé.", file=sys.stderr)
    print("Relancez install.sh (il installe ce qui manque), ou installez le paquet python3-pyqt6.", file=sys.stderr)
    sys.exit(2)

try:
    from PyQt6.QtSvg import QSvgRenderer
    HAS_SVG = True
except ImportError:      # icônes alors prises dans le thème d'icônes du système
    HAS_SVG = False
# --- parties de l'éditeur déplacées dans des modules (code inchangé) ---
from pdf_ui import pump_events, Busy
try:
    from i18n import tr as _tr
except ImportError:
    def _tr(x):
        return x


class PrintMixin:
    """Méthodes d'impression de PdfPagePickerWindow."""

    def print_image(self, pix, parent_dialog):
        """Ouvre la fenêtre d'impression standard du système pour
        imprimer l'image fournie (déjà tournée/recadrée selon l'état
        actuel de la visionneuse)."""
        if pix is None or pix.isNull():
            QMessageBox.warning(parent_dialog, "Impression", "Impossible de charger l'image à imprimer.")
            return

        landscape = pix.width() > pix.height()
        # Oriente l'impression selon la forme réelle du contenu (une page combinée recto/verso côte à côte est plus
        # large que haute) plutôt que de toujours utiliser le portrait par défaut.
        setup = self._print_setup(parent_dialog, 1, False, "Imprimer la page", landscape, sample=lambda: pix,
                                  preview=lambda n: pix)
        if setup is None:
            return
        printer, cfg = setup
        if cfg.get("test"):
            self._print_test_page(printer, cfg, pix=pix)
            return
        pix = self._print_colored_pix(pix, cfg.get("level", "none"), cfg.get("calibration"))
        self._fill_margins(printer, cfg)
        painter = QPainter(printer)
        self._paint_fitted(painter, printer, pix, fill=cfg.get("fit") == "fill")
        painter.end()
        self._send_job(cfg)

    def _print_setup(self, parent, total, with_range, title, landscape=False, sample=None, preview=None):
        """Volet d'impression (imprimante, recto-verso, couleurs, copies, pages) puis, au besoin, la fenêtre du système.
        Renvoie (QPrinter prêt, réglages) ou None si on annule. Sans le module pdf_print : fenêtre du système seule.
        Voie normale : un PDF est écrit puis envoyé à la file avec « lp » ; l'imprimante native de Qt (lente à
        interroger) n'est touchée que pour « Plus d'options… » ou sans le module pdf_print."""
        orient = QPageLayout.Orientation.Landscape if landscape else QPageLayout.Orientation.Portrait
        cfg = {"printer": "", "duplex": "none", "level": "none", "copies": 1, "first": 1, "last": total,
               "more": True, "test": False}
        if pdf_print is not None:
            wait = QProgressDialog(_tr("Préparation de l'impression…\nRecherche des imprimantes, merci de patienter."), None, 0, 0, parent)
            wait.setWindowTitle(title)
            wait.setCancelButton(None)
            wait.setMinimumDuration(0)
            wait.setWindowModality(Qt.WindowModality.NonModal)
            wait.show()
            pump_events(80)
            try:
                panel = pdf_print.PrintPanel(parent, total, with_range, title, preview)
            finally:
                wait.close()
            while True:
                panel.exec()
                if not panel.was_accepted:
                    pdf_print.log("volet d'impression fermé sans imprimer")
                    return None
                cfg = panel.settings()
                if not cfg.get("calibrate"):
                    break
                # « Étalonner cette imprimante… » : on étalonne puis on revient au volet (qui propose « Étalonnée »).
                self.run_calibration(cfg["printer"], parent, sample)
                panel = pdf_print.PrintPanel(parent, total, with_range, title, preview)
            pdf_print.log("volet validé : " + ", ".join(f"{k}={v}" for k, v in cfg.items() if k != "test_path"))
            if cfg["printer"] and not cfg["more"]:
                job = os.path.join(self.work_dir_obj.name, "impression-envoi.pdf")
                printer = QPrinter(QPrinter.PrinterMode.HighResolution)
                printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
                printer.setOutputFileName(job)
                printer.setResolution(300)
                printer.setPageOrientation(orient)
                cfg["lp_file"] = job
                return printer, cfg
        wait2 = QProgressDialog(_tr("Ouverture de la fenêtre d'impression du système…\nElle interroge l'imprimante : "
                                "cela peut prendre quelques secondes."), None, 0, 0, parent)
        wait2.setWindowTitle(title)
        wait2.setCancelButton(None)
        wait2.setMinimumDuration(0)
        wait2.setWindowModality(Qt.WindowModality.NonModal)
        wait2.show()
        pump_events(80)
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setPageOrientation(orient)
        if cfg["printer"]:
            printer.setPrinterName(cfg["printer"])
            if printer.printerName() != cfg["printer"] or not printer.isValid():
                wait2.close()
                QMessageBox.warning(parent, title,
                    "Le système refuse cette imprimante telle quelle (« " + cfg["printer"] + " »).\n\n"
                    "Choisissez plutôt une imprimante installée de la liste, ou ajoutez-la dans les réglages "
                    "d'impression de KDE. Rien n'a été envoyé.")
                return None
        printer.setDuplex({"long": QPrinter.DuplexMode.DuplexLongSide, "short": QPrinter.DuplexMode.DuplexShortSide}
                          .get(cfg["duplex"], QPrinter.DuplexMode.DuplexNone))
        printer.setCopyCount(cfg["copies"])
        if with_range and (cfg["first"], cfg["last"]) != (1, total):
            printer.setPrintRange(QPrinter.PrintRange.PageRange)
            printer.setFromTo(cfg["first"], cfg["last"])
        if cfg["more"] and not cfg.get("test"):
            dialog = QPrintDialog(printer, parent)
            dialog.setWindowTitle(title)
            if with_range:
                dialog.setMinMax(1, total)
                dialog.setOption(QPrintDialog.PrintDialogOption.PrintPageRange, True)
            wait2.close()
            accepted = dialog.exec() == QDialog.DialogCode.Accepted
            if pdf_print is not None:
                pdf_print.log(f"fenêtre du système : {'validée' if accepted else 'fermée sans imprimer'} "
                              f"(imprimante « {printer.printerName()} », valide : {printer.isValid()})")
            if not accepted:
                return None
        wait2.close()
        return printer, cfg

    def _send_job(self, cfg):
        """Envoie à la file le PDF préparé par la voie directe. Sans effet si la fenêtre du système a servi."""
        job = cfg.get("lp_file")
        if not job:
            pdf_print.log("envoi par la fenêtre du système (pas de lp)")
            return True
        ok, msg = pdf_print.send_with_lp(cfg["printer"], job, cfg.get("copies", 1), cfg.get("duplex", "none"),
                                         cfg.get("quality", "normal"), cfg.get("fit", "fit"))
        try:
            os.remove(job)
        except OSError:
            pass
        if not ok:
            QMessageBox.warning(self, "Impression",
                                "L'impression n'a pas pu être envoyée à l'imprimante.\n\n" + (msg or "Aucun détail.")[:400]
                                + "\n\nLe détail est dans ~/.config/dolphin-scripts/impression.log")
        return ok

    # ───────────── étalonnage de l'imprimante ─────────────

    def _print_colored_pix(self, pix, level, calibration=None):
        """Image de la page avec la correction « couleurs plus proches de l'original » ; l'image d'origine si le
        niveau est « Aucune » ou si la correction n'est pas possible."""
        if pdf_print is None or level in (None, "none"):
            return pix
        tmp = os.path.join(self.work_dir_obj.name, "impression-couleur-src.png")
        dst = os.path.join(self.work_dir_obj.name, "impression-couleur-dst.png")
        try:
            pix.save(tmp, "PNG")
            if pdf_print.apply_color(tmp, dst, level, calibration):
                out = QPixmap(dst)
                if not out.isNull():
                    return out
        except OSError:
            pass
        return pix

    def _print_test_page(self, printer, cfg, pix=None, order=None):
        """Page d'essai : le document lui-même (sa première page) aux quatre niveaux, deux par deux, à comparer à
        l'original. Sans page disponible, les plages de couleur de pdf_print."""
        sample = pix
        if (sample is None or sample.isNull()) and order:
            sample = self._first_page_pix(order)
        if sample is not None and not sample.isNull():
            pix = self._compose_test_sheet(sample)
        else:
            pix = QPixmap(cfg.get("test_path", ""))
        if pix.isNull():
            QMessageBox.warning(self, "Page d'essai", "La page d'essai n'a pas pu être préparée.")
            return
        printer.setPageOrientation(QPageLayout.Orientation.Portrait)
        painter = QPainter(printer)
        self._paint_fitted(painter, printer, pix)
        painter.end()
        self._send_job(cfg)

    def _first_page_pix(self, order):
        """Première page cochée, en image (pour la page d'essai)."""
        work = self.work_dir_obj.name
        job = os.path.join(work, "essai-source.pdf")
        prefix = os.path.join(work, "essai-source")
        busy = Busy(self)
        busy.title = "Page d'essai"
        try:
            busy.show("Préparation de la page d'essai...\nMerci de patienter.")
            ok = self._create_pdf_run_inner(job, job, order[:1], False, busy, print_mode=True)
            if not ok or not os.path.isfile(job):
                return None
            subprocess.run(["pdftoppm", "-png", "-r", "150", "-f", "1", "-l", "1", "-singlefile", job, prefix],
                           capture_output=True, timeout=120)
        except (OSError, subprocess.SubprocessError):
            return None
        finally:
            busy.hide()
        out = QPixmap(prefix + ".png")
        for path in (job, prefix + ".png"):
            try:
                os.remove(path)
            except OSError:
                pass
        return out

    def _compose_test_sheet(self, sample):
        """Une feuille A4 : la page en quatre exemplaires réduits, légendés Aucune / Légère / Moyenne / Forte."""
        W, H = 1240, 1754
        sheet = QPixmap(W, H)
        sheet.fill(QColor(255, 255, 255))
        p = QPainter(sheet)
        names = [("none", "Aucune"), ("light", "Légère"), ("medium", "Moyenne"), ("strong", "Forte")]
        stacked = sample.width() > sample.height()          # page large : quatre bandes l'une sous l'autre
        cw, ch = (W, H // 4) if stacked else (W // 2, H // 2)
        font = QFont("Sans Serif")
        font.setPointSize(13)
        font.setBold(True)
        p.setFont(font)
        for i, (key, name) in enumerate(names):
            x0, y0 = (0, i * ch) if stacked else ((i % 2) * cw, (i // 2) * ch)
            colored = self._print_colored_pix(sample, key)
            area_w, area_h = cw - 60, ch - 100
            sc = colored.scaled(area_w, area_h, Qt.AspectRatioMode.KeepAspectRatio,
                                Qt.TransformationMode.SmoothTransformation)
            p.setPen(QColor(0, 0, 0))
            p.drawText(x0 + 30, y0 + 40, name)
            p.drawPixmap(x0 + 30 + (area_w - sc.width()) // 2, y0 + 60, sc)
            p.setPen(QColor(200, 200, 200))
            p.drawRect(x0 + 30 + (area_w - sc.width()) // 2, y0 + 60, sc.width(), sc.height())
        p.end()
        return sheet

    @staticmethod
    def _fill_margins(printer, cfg):
        """« Remplir la page » : plus aucune marge ajoutée par nous (à régler avant d'ouvrir le QPainter)."""
        if cfg.get("fit") == "fill":
            try:
                printer.setPageMargins(QMarginsF(0, 0, 0, 0), QPageLayout.Unit.Millimeter)
            except Exception:                           # noqa: BLE001 - une imprimante qui refuse garde ses marges
                pass

    def _paint_fitted(self, painter, printer, pix, fill=False):
        """Dessine l'image sur la page courante de l'imprimante, centrée et
        mise à l'échelle sans déformation (tourne de 90° si la page est
        restée en portrait pour un contenu large)."""
        painter.save()
        page_rect = printer.pageRect(QPrinter.Unit.DevicePixel)

        content_is_landscape = pix.width() > pix.height()
        page_is_portrait = page_rect.height() > page_rect.width()

        if content_is_landscape and page_is_portrait:
            # Certaines imprimantes virtuelles (notamment avec un PPD
            # générique) ignorent purement et simplement la demande
            # d'orientation paysage - la page reste "portrait" côté
            # imprimante quoi qu'on lui demande. Dans ce cas, on
            # compense en tournant nous-mêmes le dessin de 90° plutôt
            # que de laisser un contenu large minuscule au milieu
            # d'une page bien trop haute pour lui.
            painter.translate(page_rect.width(), 0)
            painter.rotate(90)
            effective_width, effective_height = page_rect.height(), page_rect.width()
        else:
            effective_width, effective_height = page_rect.width(), page_rect.height()

        # L'image garde sa résolution d'origine : on la place dans un rectangle, au lieu de la agrandir à la taille
        # d'un papier en 1200 ppp (une image géante rendait le travail très lourd et l'impression saccadée).
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        if fill:
            # « Remplir la page » : la page couvre toute la zone, centrée ; ce qui dépasse (quelques millimètres) est rogné.
            ratio = max(effective_width / pix.width(), effective_height / pix.height())
            src_w, src_h = effective_width / ratio, effective_height / ratio
            src = QRectF((pix.width() - src_w) / 2, (pix.height() - src_h) / 2, src_w, src_h)
            painter.drawPixmap(QRectF(0, 0, effective_width, effective_height), pix, src)
            painter.restore()
            return
        ratio = min(effective_width / pix.width(), effective_height / pix.height())
        w_t, h_t = pix.width() * ratio, pix.height() * ratio
        x = (effective_width - w_t) / 2
        y = (effective_height - h_t) / 2
        painter.drawPixmap(QRectF(x, y, w_t, h_t), pix, QRectF(pix.rect()))
        painter.restore()

    def _preview_pngs(self, order, job_pdf):
        """Prépare le PDF des pages à imprimer (réutilisé ensuite pour l'impression) et en tire une image par page pour l'aperçu
        du volet d'impression. Renvoie la liste des chemins, ou [] si l'aperçu n'a pas pu être préparé (le volet s'ouvre alors
        sans aperçu)."""
        busy = Busy(self)
        busy.title = "Imprimer"
        prefix = os.path.join(self.work_dir_obj.name, "apercu-page")
        try:
            try:
                busy.show("Préparation de l'aperçu d'impression...\nMerci de patienter.")
                if not self._create_pdf_run_inner(job_pdf, job_pdf, order, False, busy, print_mode=True) \
                        or not os.path.isfile(job_pdf):
                    return []
                done = busy.call(subprocess.run, ["pdftoppm", "-png", "-r", "100", job_pdf, prefix],
                                 capture_output=True, timeout=600)
            finally:
                busy.hide()
        except (OSError, subprocess.SubprocessError):
            return []
        import glob as _glob
        paths = sorted(_glob.glob(prefix + "-*.png"),
                       key=lambda f: int(re.sub(r"\D", "", os.path.basename(f)[len("apercu-page"):]) or 0))
        if done.returncode != 0 or len(paths) != len(order):
            for path in paths:
                try:
                    os.remove(path)
                except OSError:
                    pass
            return []
        return paths

    def print_final(self, _checked=False):
        """Bouton « Imprimer » de la fenêtre principale : imprime les pages
        cochées de « Ordre final », dans l'ordre affiché, avec leurs
        rotations. Aucun fichier n'est créé pour l'utilisateur et le
        dernier PDF enregistré n'est pas touché."""
        order = self.get_visible_order()
        if not order:
            return
        total = len(order)
        work_dir = self.work_dir_obj.name
        job_pdf = os.path.join(work_dir, "impression.pdf")
        previews = self._preview_pngs(order, job_pdf)
        pages_fn = (lambda n: QPixmap(previews[n - 1]) if 1 <= n <= len(previews) else None) if previews else None
        setup = self._print_setup(self, total, True, "Imprimer les pages de « Ordre final »",
                                  sample=lambda: self._first_page_pix(order), preview=pages_fn)
        for path in previews:
            try:
                os.remove(path)
            except OSError:
                pass
        if setup is None:
            try:
                os.remove(job_pdf)
            except OSError:
                pass
            return
        printer, cfg = setup
        if pdf_print is not None:
            pdf_print.log("impression demandée : " + ", ".join(f"{k}={v}" for k, v in cfg.items() if k != "test_path"))
        if cfg.get("test"):
            try:
                os.remove(job_pdf)
            except OSError:
                pass
            self._print_test_page(printer, cfg, order=order)
            return
        level = cfg.get("level", "none")
        first, last = 1, total
        if cfg.get("lp_file"):
            first, last = max(1, cfg.get("first", 1)), min(total, cfg.get("last", total))
        elif printer.printRange() == QPrinter.PrintRange.PageRange and printer.fromPage():
            first = max(1, printer.fromPage())
            last = min(total, printer.toPage() or total)
        if first > last:
            return

        prefix = os.path.join(work_dir, "impression-page")
        busy = Busy(self)
        busy.title = "Imprimer"
        pages = []
        try:
            try:
                ok = os.path.isfile(job_pdf) or self._create_pdf_run_inner(job_pdf, job_pdf, order, False, busy, print_mode=True)
                if not ok or not os.path.isfile(job_pdf):
                    return
                busy.stage("Préparation de l'impression...\nMerci de patienter.", 60, 99)
                done = busy.call(subprocess.run,
                    ["pdftoppm", "-png", "-r", "200", "-f", str(first), "-l", str(last), job_pdf, prefix],
                    capture_output=True, timeout=600)
                import glob as _glob
                pages = sorted(_glob.glob(prefix + "-*.png"),
                               key=lambda f: int(re.sub(r"\D", "", os.path.basename(f)[len("impression-page"):]) or 0))
                if done.returncode != 0 or len(pages) != last - first + 1:
                    busy.hide()
                    QMessageBox.warning(self, "Impression",
                        "Impossible de préparer les pages à imprimer.\nRien n'a été envoyé à l'imprimante.")
                    return
            finally:
                busy.hide()
            copies = 1 if (cfg.get("lp_file") or printer.supportsMultipleCopies()) else max(1, printer.copyCount())
            self._fill_margins(printer, cfg)
            painter = None
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            try:
                for _copy in range(copies):
                    for path in pages:
                        pix = QPixmap(path)
                        if level != "none" and pdf_print is not None:
                            cpath = path + ".c.png"
                            if pdf_print.apply_color(path, cpath, level, cfg.get("calibration")):
                                pix = QPixmap(cpath)
                        if pix.isNull():
                            continue
                        # chaque page est orientée selon sa propre forme
                        printer.setPageOrientation(
                            QPageLayout.Orientation.Landscape if pix.width() > pix.height()
                            else QPageLayout.Orientation.Portrait)
                        if painter is None:
                            painter = QPainter(printer)
                        else:
                            printer.newPage()
                        self._paint_fitted(painter, printer, pix, fill=cfg.get("fit") == "fill")
                if pdf_print is not None:
                    pdf_print.log(f"pages préparées : {len(pages)} ; dessinées : {'oui' if painter is not None else 'AUCUNE'}")
                if painter is None:
                    QMessageBox.warning(self, "Impression",
                        "Aucune page n'a pu être préparée pour l'impression (image illisible).\nRien n'a été envoyé "
                        "à l'imprimante. Essayez avec « Couleurs plus proches de l'original » sur « Aucune ».")
                    return
                painter.end()
                if not self._send_job(cfg):
                    return
            finally:
                QApplication.restoreOverrideCursor()
            self.status_saved.setText(
                f"✓ Envoyé à l'imprimante à {datetime.datetime.now().strftime('%H:%M:%S')} "
                f"— {last - first + 1} page(s)")
        except subprocess.TimeoutExpired:
            QMessageBox.warning(self, "Impression", "La préparation a pris trop de temps et a été interrompue.")
        except Exception as exc:    # noqa: BLE001 - jamais de plantage
            QMessageBox.warning(self, "Impression", f"Impression impossible : {exc}")
        finally:
            for path in pages + [p + ".c.png" for p in pages] + [job_pdf, job_pdf + ".cleaned.pdf"]:
                try:
                    os.remove(path)
                except OSError:
                    pass
