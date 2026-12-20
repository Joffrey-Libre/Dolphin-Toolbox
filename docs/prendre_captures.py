#!/usr/bin/env python3
"""Prend les captures d'écran du mode d'emploi, hors écran, avec des documents FICTIFS (documents_demo.py) et un faux
assistant IA local (réponses préparées). Usage : python3 prendre_captures.py [dossier de sortie]
Aucune donnée réelle, aucun accès au réseau, rien n'est installé : l'éditeur est simplement piloté par le code."""
import difflib, json, os, re, sys, tempfile, threading
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["DOLPHIN_AI"] = "1"; os.environ["DOLPHIN_AI_MODEL"] = "gemma4:12b"
ICI = os.path.dirname(os.path.abspath(__file__))
SORTIE = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(ICI, "captures")
os.makedirs(SORTIE, exist_ok=True)
HOME = tempfile.mkdtemp(); os.environ["HOME"] = HOME
sys.path.insert(0, ICI); sys.path.insert(0, os.path.join(os.path.dirname(ICI), "scripts"))
from http.server import BaseHTTPRequestHandler, HTTPServer
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QImage
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QDialog, QMessageBox
import documents_demo
app = QApplication([])
import pdf_page_picker as m, pdf_ai

# ---------- faux assistant IA (réponses préparées, calquées sur ce que ferait le vrai modèle) ----------
CORRECTIONS = [("chentèle", "clientèle"), ("soUscri en MATE 2024", "souscrit en mars 2024"), ("soUscri", "souscrit"), ("jouée", "journée"),
               ("Courrier électronique", "courrier électronique"), ("exemple fr", "exemple.fr"), ("Madame Monsieur.", "Madame, Monsieur,")]
TRADUCTIONS = {
    "Objet : demande de rendez-vous pour la révision de mon contrat": "Subject: request for an appointment to review my contract",
    "Madame, Monsieur,": "Dear Sir or Madam,",
    "Je vous écris au sujet de mon contrat de maintenance, souscrit en mars 2024 sous la référence HZ-2024-0587. Il arrive à échéance le 31 décembre 2026 et je souhaiterais en discuter les conditions de renouvellement avant cette date.":
        "I am writing to you about my maintenance contract, signed in March 2024 under reference HZ-2024-0587. It expires on 31 December 2026 and I would like to discuss the renewal terms before that date.",
    "Pourriez-vous me proposer un rendez-vous, de préférence en fin de journée, à partir de 17 h 30 ? Je reste joignable par téléphone ou par courrier électronique à l'adresse camille.durand@exemple.fr.":
        "Could you offer me an appointment, preferably at the end of the day, from 5:30 p.m.? I can be reached by phone or by e-mail at camille.durand@exemple.fr.",
    "Dans l'attente de votre réponse, je vous prie d'agréer, Madame, Monsieur, l'expression de mes salutations distinguées.":
        "I look forward to your reply and remain,\nYours faithfully,",
    "Camille Durand": "Camille Durand",
}
EN = os.environ.get("DOLPHIN_LANG") == "en"          # interface anglaise : l'IA répond en anglais (comme le vrai modèle)


class FauxIA(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _s(self, o):
        b = json.dumps(o).encode(); self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self): self._s({"version": "0.40.0"} if self.path == "/api/version" else {"models": [{"name": "gemma4:12b"}]})
    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); sysm, user = d["messages"][0]["content"], d["messages"][1]["content"]
        if EN and "Reformule" in sysm:
            self._s({"message": {"content": json.dumps({"question": "On what date does the contract expire?", "cherche": "date", "mots_cles": ["expiry", "échéance", "contrat"]})}})
        elif EN and "donnes ton AVIS" in sysm:
            self._s({"message": {"content": json.dumps({"favorable": [{"page": 1, "texte": "The contract is clearly identified (reference HZ-2024-0587)."}],
                "vigilance": [{"page": 1, "texte": "The expiry date is close: 31 December 2026 (fictional example)."}],
                "questions": ["What are the renewal conditions?"]})}})
        elif EN and "réponds en anglais à une question" in sysm:
            self._s({"message": {"content": json.dumps({"trouve": True, "reponse": "The contract expires on 31 December 2026.",
                "citations": [{"page": 1, "extrait": "Il arrive à échéance le 31 décembre 2026"}]})}})
        elif EN and "synthèse d'un document" in sysm:
            self._s({"message": {"content": json.dumps({"essentiel": "Letter from Camille Durand about a maintenance contract (reference HZ-2024-0587) that expires on 31 December 2026, followed by an invoice and a form to fill in (fictional example)."})}})
        elif EN and "tu résumes un extrait" in sysm.lower():
            pg = [int(x) for x in re.findall(r"\[Page (\d+)\]", user)] or [1]
            self._s({"message": {"content": json.dumps({"essentiel": "Extract from the file.",
                "points": [{"page": pg[0], "texte": "Maintenance contract HZ-2024-0587, expiring on 31 December 2026."},
                           {"page": pg[-1], "texte": "An appointment is requested before the expiry date."}],
                "petites_lignes": [{"page": pg[-1], "texte": "The renewal is to be discussed before the expiry date (fictional example)."}]})}})
        elif "Reformule" in sysm:
            self._s({"message": {"content": json.dumps({"question": "À quelle date le contrat arrive-t-il à échéance ?", "cherche": "date", "mots_cles": ["échéance", "contrat"]})}})
        elif "réponds en français à une question" in sysm:
            self._s({"message": {"content": json.dumps({"trouve": True, "reponse": "Le contrat arrive à échéance le 31 décembre 2026.",
                "citations": [{"page": 1, "extrait": "Il arrive à échéance le 31 décembre 2026"}]})}})
        elif "donnes ton AVIS" in sysm:
            self._s({"message": {"content": json.dumps({"favorable": [{"page": 1, "texte": "Le contrat est clairement identifié (référence HZ-2024-0587)."}],
                "vigilance": [{"page": 1, "texte": "L'échéance est proche : le 31 décembre 2026 (exemple fictif)."}],
                "questions": ["Quelles sont les conditions de renouvellement ?"]})}})
        elif "relis" in sysm or "proofread" in sysm:
            self._s({"message": {"content": json.dumps({"corrections": [{"avant": a, "apres": b} for a, b in CORRECTIONS if a in user]})}})
        elif "langue principale" in sysm:
            self._s({"message": {"content": json.dumps({"code": "fr"})}})
        elif "classes un document" in sysm:
            self._s({"message": {"content": json.dumps({"type": "contrat"})}})
        elif "synthèse d'un document" in sysm:
            self._s({"message": {"content": json.dumps({"essentiel": "Courrier de Camille Durand au sujet de son contrat de maintenance (référence HZ-2024-0587), qui arrive à échéance le 31 décembre 2026, suivi d'une facture et d'un formulaire à compléter."})}})
        elif "tu résumes un extrait" in sysm.lower():
            pg = [int(x) for x in re.findall(r"\[Page (\d+)\]", user)] or [1]
            self._s({"message": {"content": json.dumps({"essentiel": "Extrait du dossier.",
                "points": [{"page": pg[0], "texte": "Contrat de maintenance HZ-2024-0587, échéance le 31 décembre 2026."},
                           {"page": pg[-1], "texte": "Une demande de rendez-vous est formulée avant l'échéance."}],
                "petites_lignes": [{"page": pg[-1], "texte": "Le renouvellement est à discuter avant la date d'échéance (exemple fictif)."}]})}})
        elif "données personnelles" in sysm or "personal data" in sysm:
            noms = [t for t in ("Camille Durand",) if t in user]
            adr = [t for t in ("8 rue des Lilas", "12 avenue de la République") if t in user]
            items = [{"text": t, "kind": "nom"} for t in noms] + [{"text": t, "kind": "adresse"} for t in adr]
            self._s({"message": {"content": json.dumps({"items": items})}})
        else:
            paras = json.loads(user)["paragraphes"]; out = []
            for p in paras:
                best = max(TRADUCTIONS, key=lambda k: difflib.SequenceMatcher(None, k, p).ratio())
                out.append(TRADUCTIONS[best])
            self._s({"message": {"content": json.dumps({"paragraphes": out})}})
srv = HTTPServer(("127.0.0.1", 0), FauxIA); threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{srv.server_port}"
_orig = pdf_ai.OllamaClient.__init__
pdf_ai.OllamaClient.__init__ = lambda self, url=URL, model=pdf_ai.MODEL_DEFAULT: _orig(self, url, model)

# ---------- aides ----------
def attendre(ms=400): QTest.qWait(ms); app.processEvents()
def photo(widget, nom):
    attendre(250); widget.grab().save(os.path.join(SORTIE, nom + ".png")); print("  capture :", nom, flush=True)
DOCS = documents_demo.tout(tempfile.mkdtemp())
PRISES = {}                      # nom de classe de fenêtre -> (nom de capture, action avant la photo)
def exec_espion(self):
    cle = type(self).__name__
    if cle in PRISES:
        nom, avant = PRISES[cle]
        if avant: avant(self)
        photo(self, nom)
    return QDialog.DialogCode.Rejected
QDialog.exec = exec_espion
msgs = []
QMessageBox.information = staticmethod(lambda p, t, txt, *a, **k: msgs.append(("info", txt[:200])))
QMessageBox.warning = staticmethod(lambda p, t, txt, *a, **k: msgs.append(("warn", txt[:200])))
m.ask_text = m.pdf_viewer.ask_text = m.pdf_scan_ui.ask_text = lambda *a, **k: ("Payé le 12/10", True)

# ---------- fenêtre principale ----------
w = m.PdfPagePickerWindow(None, []); w.pdf_path = os.path.join(HOME, "Dossier-exemple.pdf"); w.work_dir_obj = tempfile.TemporaryDirectory()
w.build_ui(); w.resize(1280, 820); w.show(); attendre(300)
w.import_paths([DOCS["Courrier.pdf"], DOCS["Facture.pdf"], DOCS["Scan-courrier.jpg"], DOCS["Formulaire.pdf"]]); attendre(5000)
ids = list(w.grid_order); print("pages importées :", len(ids), flush=True)
w.header_label.setText("📄 Dossier-exemple.pdf"); w._title_base = "Dossier-exemple.pdf"
# une page décochée et une page déplacée, pour illustrer les repères
try:
    w.select_all_pages(); attendre(200)
    w.cards[ids[-1]].checkbox.setChecked(False) if hasattr(w.cards[ids[-1]], "checkbox") else None
except Exception as e: print("  (cases :", e, ")")
attendre(500)
photo(w, "01-fenetre-principale")

# ---------- visionneuse ----------
v = m.PageViewer(w, ids[0]); v.resize(1280, 860); v.show(); attendre(900)
photo(v, "02-visionneuse")
W, H = v.base_pix.width(), v.base_pix.height()
def P(fx, fy):
    k = v._scale(); return QPointF(W * fx * k, H * fy * k)     # coordonnées à l'écran, comme une vraie souris
NO = Qt.KeyboardModifier.NoModifier
def glisser(outil, a, b, pas=6):
    v.set_annot_tool(outil); v.on_annot("press", a, NO)
    for i in range(1, pas + 1):
        v.on_annot("move", QPointF(a.x() + (b.x() - a.x()) * i / pas, a.y() + (b.y() - a.y()) * i / pas), NO)
    v.on_annot("release", b, NO)
v.tab_annot.click(); attendre(200)
glisser("highlight", P(0.14, 0.275), P(0.62, 0.275))
glisser("arrow", P(0.78, 0.42), P(0.62, 0.34))
glisser("rect", P(0.12, 0.395), P(0.9, 0.43))
glisser("ellipse", P(0.50, 0.16), P(0.88, 0.205))
glisser("redact", P(0.12, 0.085), P(0.40, 0.108))
v.set_annot_tool("pen"); v.on_annot("press", P(0.14, 0.60), NO)
for i in range(1, 9): v.on_annot("move", P(0.14 + 0.07 * i, 0.60 + (0.012 if i % 2 else -0.012)), NO)
v.on_annot("release", P(0.70, 0.60), NO)
v.set_annot_tool("line"); v.sl_annot_alpha.setValue(60); attendre(300)      # Trait choisi : le curseur « Opacité » est visible
photo(v, "03-annoter")
v.undo() if False else None
v.tab_text.click(); attendre(300)
v.set_annot_tool("text"); m.ask_text = m.pdf_viewer.ask_text = m.pdf_scan_ui.ask_text = lambda *a, **k: ("À rappeler avant vendredi", True); v.on_annot("press", P(0.15, 0.70), NO)
v.set_annot_tool("mark"); v.mark_combo.setCurrentIndex(1)
for fx in (0.20, 0.34): v.on_annot("press", P(fx, 0.77), NO)
v.set_annot_tool("stamp"); v.on_annot("press", P(0.72, 0.70), NO)
v.set_annot_tool("text"); v.sl_annot_alpha.setValue(70); attendre(300)       # Texte choisi : même curseur « Opacité »
photo(v, "04-texte")
# gommer : options affichées
v.btn_erase.click(); attendre(300); photo(v, "05-gommer"); v.btn_erase.click(); attendre(200)
# fenêtre Filtres et luminosité
v.toggle_adjust_window(); attendre(300)
v.adjust_win.grab().save(os.path.join(SORTIE, "06-filtres.png")); print("  capture : 06-filtres", flush=True)
v.toggle_adjust_window()

# ---------- fenêtres ouvertes depuis la visionneuse (scan penché) ----------
v.accept() if False else None
v.close(); attendre(200)
vs = m.PageViewer(w, ids[3]); vs.resize(1280, 860); vs.show(); attendre(900)
PRISES["StraightenDialog"] = ("07-redresser", lambda d: (d.detect() if hasattr(d, "detect") else None, attendre(800)))
vs.straighten(); attendre(300)
PRISES["CleanTrimDialog"] = ("08-nettoyer-rogner", lambda d: attendre(1200))
vs.clean_trim(); attendre(300)
vs.set_annot_tool("fix") if hasattr(vs, "set_annot_tool") else None
vs.tab_text.click(); attendre(300); vs.set_annot_tool("fix"); attendre(1500); photo(vs, "09-corriger-le-texte")
vs.set_annot_tool("select")
# IA : masquage, relecture, traduction
PRISES["AutoMaskDialog"] = ("10-masquage-auto", lambda d: attendre(500))
vs.auto_mask(); attendre(300)
PRISES["ReviewDialog"] = ("11-relecture-ia", lambda d: (d.go(1) if d.changes else None, attendre(500)))
vs.ai_proofread(); attendre(300); print("  messages après relecture :", msgs[-3:], flush=True)
def avant_trad(d):
    idx = d.combo.findText("Anglais"); d.combo.setCurrentIndex(max(0, idx)); d.start(); attendre(800); d.resize(1100, 680); attendre(300)
PRISES["TranslateDialog"] = ("12-traduction-ia", avant_trad)
vs.ai_translate(); attendre(300)
PRISES["SignatureDialog"] = ("13-signature", lambda d: attendre(300))
vs.edit_signature(); attendre(300)
vs.close(); attendre(200)

# ---------- fenêtres de la fenêtre principale ----------
PRISES["FinishDialog"] = ("14-finitions", lambda d: (d.num_group.setChecked(True), d.num_margin.setValue(15.0), attendre(700)))
w.open_finish_dialog(); attendre(300)
PRISES["SecurityDialog"] = ("15-securite", lambda d: attendre(300))
w.open_security_dialog(); attendre(300)
PRISES["AboutDialog"] = ("16-a-propos", lambda d: attendre(300))
w.show_about(); attendre(300)
def run_viewer_espion(self, dlg):
    dlg.resize(1200, 820); dlg.show(); attendre(1800); photo(dlg, "17-formulaire"); dlg.close(); attendre(200)
m.PdfPagePickerWindow.run_viewer = run_viewer_espion
print("  ouverture du formulaire...", flush=True)
w.open_form_dialog(DOCS["Formulaire.pdf"], 0); attendre(500)

# ---------- version 0.13 : menu IA, résumé, raccourcis, impression, scanner ----------
vi = m.PageViewer(w, ids[0]); vi.resize(1280, 860); vi.show(); attendre(900)
menu = vi.btn_ai.menu(); menu.popup(vi.btn_ai.mapToGlobal(vi.btn_ai.rect().bottomLeft())); attendre(400)
photo(menu, "19-menu-ia"); menu.hide(); attendre(200)
PRISES["SummaryOptionsDialog"] = ("20-resume-options", lambda d: attendre(300))
_old_exec = QDialog.exec
def _resume_exec(self):
    if type(self).__name__ == "SummaryOptionsDialog":
        photo(self, "20-resume-options"); return QDialog.DialogCode.Accepted
    return exec_espion(self)
QDialog.exec = _resume_exec
vi.ai_summarize(); attendre(300)
for _ in range(80):
    attendre(250)
    d = getattr(vi, "_summary_dlg", None)
    if d is not None and d.result is not None and not d._busy: break
if getattr(vi, "_summary_dlg", None) is not None:
    dd = vi._summary_dlg; dd.resize(900, 820); attendre(400)
    dd.ask_edit.setText("When does the contract expire?" if EN else "Quand le contrat arrive-t-il à échéance ?"); dd.ask(); attendre(500)
    dd.give_opinion(); attendre(500)
    photo(dd, "21-resume-ia"); dd.close()
QDialog.exec = exec_espion
vi.close(); attendre(200)
PRISES["ShortcutsDialog"] = ("22-raccourcis", lambda d: attendre(300))
m.ShortcutsDialog(w).exec(); attendre(300)
# volet d'impression, avec de fausses imprimantes
import pdf_print as _pp
_pp._run = lambda cmd, timeout=6: (0, "device for Smart_Tank_7300-HP: hp:/net/Smart_Tank_7300_series?ip=192.168.1.49\ndevice for Smart_Tank_7300-USB: hp:/usb/Smart_Tank_7300_series?serial=X\n") if cmd[:2] == ["lpstat", "-v"] else (0, "Duplex/Double-Sided Printing: DuplexNoTumble DuplexTumble *None\n") if cmd[:1] == ["lpoptions"] else (1, "")
from PyQt6.QtPrintSupport import QPrinterInfo as _QPI
_QPI.availablePrinterNames = staticmethod(lambda: ["Smart_Tank_7300-HP", "Smart_Tank_7300-USB"])
_QPI.defaultPrinterName = staticmethod(lambda: "Smart_Tank_7300-HP")
# la capture du volet d'impression (23) est faite par prendre_captures_impression.py (avec l'aperçu)
w._print_setup(w, 4, True, "Imprimer les pages de « Ordre final »"); attendre(300)
# scanner : faux scanimage
fb = tempfile.mkdtemp(); fs = os.path.join(fb, "scanimage")
open(fs, "w").write("""#!/bin/bash
if [ "$1" = "-L" ]; then
echo "device \\`hpaio:/net/Smart_Tank_7300_series?ip=192.168.1.49' is a Hewlett-Packard Smart_Tank_7300_series all-in-one"
echo "device \\`airscan:e0:HP Smart Tank 7300 series [0195F6]' is a eSCL HP Smart Tank 7300 series [0195F6] ip=192.168.1.49 eSCL network scanner"
exit 0; fi
printf '    --mode Lineart|Gray|Color [Color]\\n    --source Flatbed|ADF [Flatbed]\\n    --resolution 75|100|150|200|300|600|1200dpi [75]\\n'
""")
os.chmod(fs, 0o755); os.environ["PATH"] = fb + os.pathsep + os.environ["PATH"]
PRISES["QDialog"] = ("24-scanner-personnalise", lambda d: attendre(1200))
m.QProgressDialog.show = lambda s: None
w.scan_and_add(); attendre(300)
del PRISES["QDialog"]
# copier le texte d'une zone : fenêtre de vérification
from PyQt6.QtCore import QRect as _QR
vc = m.PageViewer(w, ids[0]); vc.resize(1280, 860); vc.show(); attendre(900)
vc._ensure_fix_boxes(); attendre(300)
_ws = vc._fix_boxes[:4]
_r = _ws[0][0]
for _rr, _t in _ws: _r = _r.united(_rr)
_kx = vc.canvas.width() / vc.base_pix.width(); _ky = vc.canvas.height() / vc.base_pix.height()
PRISES["QDialog"] = ("25-copier-texte", lambda d: attendre(400))
vc.btn_copytext.setChecked(True)
vc.on_zone_selected(_QR(int(_r.x() * _kx) - 2, int(_r.y() * _ky) - 2, int(_r.width() * _kx) + 4, int(_r.height() * _ky) + 4)); attendre(300)
del PRISES["QDialog"]
vc.close(); attendre(200)
# étalonnage : avant / après (scan simulé d'une imprimante qui jaunit et durcit les tons)
import printer_calibration as _pc, subprocess as _sp
from PyQt6.QtGui import QColor as _QC
_page = vc.base_pix.copy() if vc.base_pix is not None else None
_tmp = tempfile.mkdtemp()
_pc.make_chart(300).save(os.path.join(_tmp, "mire.png"))
_lut = QImage(256, 1, QImage.Format.Format_RGB32)
for _v in range(256):
    _lut.setPixelColor(_v, 0, _QC(*[int(round(_K + (_W - _K) * ((_v / 255.0) ** _G))) for _K, _W, _G in ((25, 235, 1.25), (25, 232, 1.1), (36, 214, 0.9))]))
_lut.save(os.path.join(_tmp, "lut.png"))
_sp.run(["convert", os.path.join(_tmp, "mire.png"), os.path.join(_tmp, "lut.png"), "-clut", "-background", "#fafafa", "-rotate", "1.5",
         "-gravity", "center", "-extent", "2700x3700", os.path.join(_tmp, "scan.png")], check=True)
_reading = _pc.read_chart(QImage(os.path.join(_tmp, "scan.png")), 300)
if _reading["ok"]:
    _corr = _pc.compute_correction(_reading)
    PRISES["QDialog"] = ("26-etalonnage-avant-apres", lambda d: attendre(500))
    w._calibration_preview(w, _corr, lambda: _page); attendre(300)
    del PRISES["QDialog"]
else:
    print("  étalonnage simulé non lisible :", _reading["problems"], flush=True)
# démarrage via le raccourci Bureau
def _question_espion(self):            # la question du démarrage attend un clic dans sa propre boucle (pas d'exec)
    self.show(); photo(self, "18-demarrage"); self.done(0)
m._QuestionRelais.attendre = _question_espion
w2 = m.PdfPagePickerWindow(None, []); w2._ask_start_choice(); attendre(200)
print("messages :", msgs, flush=True)
print("TERMINÉ :", sorted(os.listdir(SORTIE)), flush=True)
import i18n as _i
getattr(_i, "_ecrire_manques", lambda: None)()          # liste des textes non traduits (mise au point)
os._exit(0)
