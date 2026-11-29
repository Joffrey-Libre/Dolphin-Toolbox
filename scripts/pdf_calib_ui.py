"""Étalonnage de l'imprimante, côté fenêtre (Boîte à outils Dolphin) : choix de la feuille, numérisation de la mire,
aperçu avant/après. Le calcul lui-même est dans printer_calibration.py.

Ces méthodes ont été sorties de pdf_page_picker.py sans changer leur code (version 0.13.76) ; la fenêtre principale
les reçoit en héritant de CalibrationMixin."""
import sys
import os
import subprocess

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
    from PyQt6.QtWidgets import (
        QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QMessageBox, QProgressDialog, QFileDialog,
        QInputDialog
    )
    from PyQt6.QtCore import Qt, QRectF, QMarginsF
    from PyQt6.QtGui import QPixmap, QPainter, QImage
    from PyQt6.QtGui import QPageSize
    from PyQt6.QtPrintSupport import QPrinter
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
from pdf_ui import pump_events
from pdf_scanclean import load_preferred_scan_device


class CalibrationMixin:
    """Méthodes d'étalonnage de PdfPagePickerWindow."""

    def run_calibration(self, queue, parent, sample=None):
        """Étalonne la file d'impression `queue` : imprime la mire, la fait numériser sur la vitre (réglages imposés),
        calcule la correction, montre avant/après et mémorise si l'utilisateur adopte. Renvoie True si adopté."""
        pc = printer_calibration
        title = "Étalonner l'imprimante"
        if pc is None or pdf_print is None or scan_tools is None:
            QMessageBox.warning(parent, title, "Les modules d'étalonnage sont absents : relancez install.sh.")
            return False
        if not queue:
            QMessageBox.warning(parent, title, "Choisissez d'abord une imprimante installée.")
            return False
        box = QMessageBox(parent)
        box.setWindowTitle(title)
        box.setIcon(QMessageBox.Icon.Information)
        box.setText("Étalonner cette imprimante en quatre temps")
        box.setInformativeText(
            "1. Une feuille de plages de couleur va être imprimée, sur le papier que vous utilisez le plus souvent.\n"
            "2. Vous la posez à plat sur la vitre de votre scanner (jamais dans le chargeur) et vous refermez le "
            "couvercle.\n"
            "3. Elle est numérisée avec des réglages imposés : couleur, 300 ppp, vitre. Il ne faut pas activer de "
            "correction automatique dans le scanner (« amélioration », « éclat »…).\n"
            "4. Vous voyez l'effet sur votre page, puis vous adoptez ou non la correction.\n\n"
            "Utilisez le scanner avec lequel vous numérisez vos documents : c'est lui qui sert de mesure. "
            "Cela prend environ deux minutes. La correction ne sert qu'à l'impression, le PDF n'est jamais modifié.")
        go = box.addButton("Imprimer la feuille", QMessageBox.ButtonRole.AcceptRole)
        have = box.addButton("J'ai déjà la feuille numérisée…", QMessageBox.ButtonRole.ActionRole)
        have.setToolTip("Utilise le fichier (image ou PDF) d'une mire déjà imprimée par ce logiciel puis numérisée en couleur, "
                        "300 ppp, sans amélioration automatique : rien n'est imprimé ni numérisé de nouveau.")
        box.addButton("Annuler", QMessageBox.ButtonRole.RejectRole)
        box.exec()
        preset = ""
        if box.clickedButton() is have:
            preset = self._pick_chart_file(parent)
            if not preset:
                return False
        elif box.clickedButton() is not go:
            return False
        # 1. impression de la mire (100 %, sans aucune correction) ; rien à imprimer si la feuille est déjà numérisée
        if not preset:
            busy = QProgressDialog("Envoi de la feuille à l'imprimante…", None, 0, 0, parent)
            busy.setWindowTitle(title)
            busy.setCancelButton(None)
            busy.setMinimumDuration(0)
            busy.show()
            pump_events(80)
            pdf = os.path.join(self.work_dir_obj.name, "etalonnage-mire.pdf")
            sent = False
            try:
                chart = pc.make_chart(300)
                printer = QPrinter(QPrinter.PrinterMode.HighResolution)
                printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
                printer.setOutputFileName(pdf)
                printer.setResolution(300)
                printer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
                printer.setPageMargins(QMarginsF(0, 0, 0, 0))
                painter = QPainter(printer)
                painter.drawImage(QRectF(0, 0, painter.device().width(), painter.device().height()), chart)
                painter.end()
                sent, msg = pdf_print.send_with_lp(queue, pdf, 1, "none", "normal")
            finally:
                busy.close()
            if not sent:
                QMessageBox.warning(parent, title, "La feuille n'a pas pu être envoyée à l'imprimante.\n\n" + (msg or "")[:300])
                return False
        # 2-3. scan sur la vitre, contrôle de la mire, nouvel essai si besoin
        label = ""
        reading = None
        while True:
            if preset:
                path, label, preset = preset, "fichier numérisé", ""
            else:
                ask = QMessageBox(parent)
                ask.setWindowTitle(title)
                ask.setIcon(QMessageBox.Icon.Question)
                ask.setText("Posez la feuille imprimée sur la vitre du scanner")
                ask.setInformativeText("Face imprimée contre la vitre, bien à plat, couvercle fermé. Peu importe le sens de la "
                                       "feuille, mais ses quatre coins noirs doivent tous être sur la vitre.\n\n"
                                       "Réglages imposés pour la mesure : couleur, 300 ppp, vitre.")
                scan_btn = ask.addButton("Numériser", QMessageBox.ButtonRole.AcceptRole)
                ask.addButton("Annuler", QMessageBox.ButtonRole.RejectRole)
                ask.exec()
                if ask.clickedButton() is not scan_btn:
                    return False
                path, label = self._calibration_scan(parent)
                if not path:
                    return False
            img = QImage(path)
            problems = []
            if img.isNull():
                problems = ["L'image numérisée n'a pas pu être lue."]
            else:
                wait = QProgressDialog("Lecture de la feuille…", None, 0, 0, parent)
                wait.setWindowTitle(title)
                wait.setCancelButton(None)
                wait.setMinimumDuration(0)
                wait.show()
                pump_events(80)
                try:
                    reading = pc.read_chart(img, 300)
                finally:
                    wait.close()
                problems = reading["problems"]
            if not problems:
                break
            kept = self._keep_rejected_chart(path, reading)
            bad = QMessageBox(parent)
            bad.setWindowTitle(title)
            bad.setIcon(QMessageBox.Icon.Warning)
            bad.setText("La feuille n'est pas exploitable")
            bad.setInformativeText("\n".join("• " + p for p in problems) + "\n\nRepositionnez la feuille et numérisez à nouveau. "
                                   "Rien n'a été enregistré." + (f"\n\nLa numérisation refusée est gardée dans :\n{kept.replace(os.path.expanduser('~'), '~', 1)}" if kept else ""))
            again = bad.addButton("Numériser à nouveau", QMessageBox.ButtonRole.AcceptRole)
            other = bad.addButton("Choisir un autre fichier…", QMessageBox.ButtonRole.ActionRole)
            bad.addButton("Annuler", QMessageBox.ButtonRole.RejectRole)
            bad.exec()
            if bad.clickedButton() is other:
                preset = self._pick_chart_file(parent)
                if not preset:
                    return False
            elif bad.clickedButton() is not again:
                return False
        # 4. calcul, avant/après sur une vraie page, choix
        corr = pc.compute_correction(reading)
        if not self._calibration_preview(parent, corr, sample):
            return False
        prefs = pdf_print.load_prefs()
        pc.save_for(prefs, queue, corr, label)
        prefs.setdefault("color", {})[queue] = "calibrated"
        pdf_print.save_prefs(prefs)
        pdf_print.log(f"étalonnage enregistré pour {queue} : {pc.dump(corr)}")
        return True

    def _pick_chart_file(self, parent):
        """Choix d'un fichier (image ou PDF d'une page) de mire déjà numérisée ; renvoie le chemin d'une image, ou "" si annulé."""
        path, _f = QFileDialog.getOpenFileName(parent, "Mire déjà numérisée", os.path.expanduser("~"),
                                               "Images et PDF (*.png *.jpg *.jpeg *.tif *.tiff *.bmp *.pdf)")
        if not path:
            return ""
        if path.lower().endswith(".pdf"):
            out = os.path.join(self.work_dir_obj.name, "etalonnage-fichier")
            try:
                subprocess.run(["pdftoppm", "-png", "-r", "300", "-f", "1", "-l", "1", "-singlefile", path, out],
                               capture_output=True, timeout=120, check=False)
            except (OSError, subprocess.SubprocessError):
                return ""
            path = out + ".png"
            if not os.path.isfile(path):
                QMessageBox.warning(parent, "Étalonner l'imprimante", "Ce PDF n'a pas pu être lu.")
                return ""
        return path

    def _keep_rejected_chart(self, path, reading):
        """Garde une copie de la mire refusée (pour la montrer ou la réessayer) et note les dispersions mesurées dans le journal."""
        dest = os.path.join(os.path.expanduser("~"), ".config", "dolphin-scripts", "etalonnage-derniere-mire.png")
        try:
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            QImage(path).save(dest, "PNG")
        except OSError:
            dest = ""
        if pdf_print is not None and reading:
            pdf_print.log("mire refusée : " + " ; ".join(reading.get("problems", [])) + " | dispersions par plage : "
                          + ",".join(str(v) for v in reading.get("spreads", [])))
        return dest if dest and os.path.isfile(dest) else ""

    def _calibration_scan(self, parent):
        """Numérise la mire sur la vitre, en couleur à 300 ppp. Renvoie (chemin de l'image, nom du scanner) ou ("", "")."""
        devices = self.find_scanners()
        if not devices:
            return "", ""
        groups = scan_tools.group_devices(devices)
        pick = None
        want = load_preferred_scan_device()
        for g in groups:
            if want and want in [d[0] for d in g["devices"]]:
                pick = g
        if pick is None:
            if len(groups) == 1:
                pick = groups[0]
            else:
                names = [g["label"] for g in groups]
                name, ok = QInputDialog.getItem(parent, "Étalonner l'imprimante", "Scanner à utiliser pour la mesure :", names, 0, False)
                if not ok:
                    return "", ""
                pick = groups[names.index(name)]
        ids = [d[0] for d in pick["devices"]]
        if not ids:
            return "", ""
        opts, _err = scan_tools.read_options(ids[0])
        source = None
        if opts and opts.get("sources"):
            flats = [s for s in opts["sources"] if not scan_tools.is_feeder(s)]
            if not flats:
                QMessageBox.warning(parent, "Étalonner l'imprimante",
                                    "Ce scanner n'annonce pas de vitre, seulement un chargeur : la mesure doit se faire "
                                    "sur la vitre.")
                return "", ""
            source = flats[0]
        out = self.perform_scan(ids[0], "Color", 300, pick["name"], source=source, fallbacks=tuple(ids[1:]), preview_only=True)
        return (out, pick["name"]) if out else ("", "")

    def _calibration_preview(self, parent, corr, sample):
        """Avant / après sur la page de l'utilisateur ; True s'il adopte la correction."""
        pc = printer_calibration
        pix = None
        try:
            pix = sample() if sample else None
        except Exception:                                    # noqa: BLE001
            pix = None
        if pix is None or pix.isNull():
            pix = QPixmap.fromImage(pc.make_chart(60))
        before = pix.scaled(380, 520, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        after = self._print_colored_pix(before, "calibrated", corr)
        dlg = QDialog(parent)
        dlg.setWindowTitle("Étalonner l'imprimante")
        lay = QVBoxLayout(dlg)
        lay.addWidget(QLabel("<b>Voici l'effet de l'étalonnage sur votre page</b> (à l'écran ; sur papier, c'est la "
                             "feuille imprimée qui compte)"))
        row = QHBoxLayout()
        for cap, pm in (("Sans étalonnage", before), ("Avec étalonnage", after)):
            col = QVBoxLayout()
            col.addWidget(QLabel(f"<b>{cap}</b>"), alignment=Qt.AlignmentFlag.AlignHCenter)
            img = QLabel()
            img.setPixmap(pm)
            col.addWidget(img)
            row.addLayout(col)
        lay.addLayout(row)
        info = QLabel("Ce qui est corrigé : " + pc.describe(corr) + ".\n"
                      "À l'écran la différence peut sembler faible : elle compense l'écart entre votre imprimante et "
                      "l'écran. Pour en juger vraiment, imprimez une page et comparez-la à l'original.")
        info.setWordWrap(True)
        lay.addWidget(info)
        buttons = QHBoxLayout()
        buttons.addStretch()
        no = QPushButton("Refuser")
        no.clicked.connect(dlg.reject)
        yes = QPushButton("Adopter cet étalonnage")
        yes.setObjectName("primary")
        yes.setDefault(True)
        yes.clicked.connect(dlg.accept)
        buttons.addWidget(no)
        buttons.addWidget(yes)
        lay.addLayout(buttons)
        return dlg.exec() == QDialog.DialogCode.Accepted
