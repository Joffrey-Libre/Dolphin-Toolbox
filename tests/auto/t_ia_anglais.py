import os, sys, tempfile
os.environ["HOME"] = tempfile.mkdtemp(); os.environ["DOLPHIN_LANG"] = "en"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import pdf_ai
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)


class Faux:
    """Faux client : garde les consignes reçues et répond avec des listes vides."""
    def __init__(self): self.vu = []
    def generate_json(self, system, user, **kw):
        self.vu.append(system)
        return {"essentiel": "x", "points": [], "petites_lignes": [], "corrections": [], "items": [], "trouve": False,
                "reponse": "", "citations": [], "favorable": [], "vigilance": [], "questions": []}


chunk = {"text": "[Page 1]\nThe premium is 50 euros.", "pages": [1]}
c = Faux(); pdf_ai.ai_summarize_chunk(chunk, c)
ok("ENGLISH" in c.vu[0] and "en français" not in c.vu[0], "anglais : le résumé demande une réponse en anglais")
c = Faux(); pdf_ai.ask_document("When does it end?", [(1, "The contract ends on 1 May. When does it end? the contract ends.")], c)
ok(any("ENGLISH" in s for s in c.vu), "anglais : la réponse à une question est demandée en anglais")
c = Faux(); pdf_ai.ai_opinion([(1, "The premium is 50 euros and may change each year.")], c)
ok(c.vu and all("ENGLISH" in s for s in c.vu), "anglais : l'avis est demandé en anglais")
c = Faux(); pdf_ai.ai_ocr_corrections("Tbe 0ffice is open.", c)
ok(c.vu and "proofread" in c.vu[0] and "français" not in c.vu[0], "anglais : correction du scan avec la consigne anglaise")
c = Faux(); pdf_ai.ai_find_personal("Mr John Smith, 5 High Street", c)
ok(c.vu and "personal data" in c.vu[0], "anglais : repérage des noms avec la consigne anglaise")
ok(pdf_ai.guess_doc_type("Dear Sir, the invoice total due and subtotal VAT amount due")[0] == "facture", "anglais : type de document reconnu par mots-clés")
txt = pdf_ai.summary_to_text({"essentiel": "x", "points": [{"page": 1, "texte": "The cancellation notice is 3 months."}], "petites_lignes": []},
                             "Summary: t", "contrat", 3, [])
ok("THE ESSENTIALS" in txt and "KEY FIGURES" not in txt and "ESSENTIEL" not in txt and "Contract or insurance" in txt, "anglais : résumé en texte sans titre français")
lay = pdf_ai.summary_layout({"points": [{"page": 1, "texte": "Cancellation notice: three months."}], "petites_lignes": []}, [], "contrat")
ok(lay["groupes"] and lay["groupes"][0][0] == "Révisions, conditions et résiliation", "anglais : thèmes reconnus avec des mots anglais")
os.environ["DOLPHIN_LANG"] = "fr"
import i18n; i18n._cache.clear()
import importlib; importlib.reload(i18n)
c = Faux(); pdf_ai.ai_summarize_chunk(chunk, c)
ok("ENGLISH" not in c.vu[0] and "en français" in c.vu[0], "français : consigne inchangée")

# La garde des fenêtres (exec non modal) : la fenêtre de traduction (attribut « result ») se ferme sans erreur,
# et les boîtes de message statiques sont traduites en anglais.
os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PyQt6.QtWidgets import QApplication, QWidget, QMessageBox
from PyQt6.QtCore import QTimer
app = QApplication.instance() or QApplication([])
os.environ["DOLPHIN_LANG"] = "en"
import importlib
import i18n; importlib.reload(i18n); i18n.installer()
import pdf_canvas, pdf_ai_review
main = QWidget(); pdf_canvas.install_dialog_guard(main)


class C0: pass


d = pdf_ai_review.TranslateDialog(None, ["Hello world."], ("en", "Anglais"), C0(), lambda f, *a, **k: f(*a, **k), "fr", "doc", tempfile.mkdtemp())
QTimer.singleShot(200, d.accept)
try:
    r = d.exec()
    ok(True, "fenêtre de traduction : exec() puis fermeture sans erreur")
except TypeError as e:
    ok(False, "fenêtre de traduction : fermeture (%s)" % e)
vu = []
def regarder():
    for w in app.topLevelWidgets():
        if isinstance(w, QMessageBox):
            vu.append((w.windowTitle(), w.text())); w.accept()
QTimer.singleShot(300, regarder)
QMessageBox.question(main, "Quitter sans enregistrer", "Abandonner les retouches de cette page et fermer la visionneuse ?")
ok(vu and vu[0] == ("Quit without saving", "Abandon the edits of this page and close the viewer?"), "boîte de message statique traduite en anglais : %s" % (vu,))
