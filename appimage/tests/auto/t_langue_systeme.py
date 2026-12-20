"""Éditeur seul : la langue est prise du système (français ou anglais), sans question ; le sélecteur du bas a des drapeaux."""
import os
import sys
import tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["HOME"] = tempfile.mkdtemp()
ICI = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(ICI, "..", "..", "scripts"); sys.path.insert(0, S)
from PyQt6.QtWidgets import QApplication
app = QApplication([]); import i18n
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
i18n.LANG_FILE = os.path.join(os.environ["HOME"], "langue.txt")
def avec(lang_env, fichier=None):
    for v in ("DOLPHIN_LANG", "LC_ALL", "LC_MESSAGES"): os.environ.pop(v, None)
    os.environ["LANG"] = lang_env; i18n._lang = None
    if os.path.exists(i18n.LANG_FILE): os.remove(i18n.LANG_FILE)
    if fichier: open(i18n.LANG_FILE, "w").write(fichier)
    return i18n.langue()
ok(avec("fr_FR.UTF-8") == "fr", "système en français : français")
ok(avec("en_GB.UTF-8") == "en", "système en anglais : anglais")
ok(avec("de_DE.UTF-8") == "en", "système dans une autre langue : anglais")
ok(avec("fr_FR.UTF-8", "en") == "en", "choix mémorisé dans le sélecteur : prioritaire sur le système")
ok(not hasattr(i18n, "langue_deja_choisie") and not os.path.exists(os.path.join(S, "choix_langue.py")), "aucune fenêtre de choix au lancement")
fr, en = i18n.drapeau("fr"), i18n.drapeau("en")
ok(fr.toImage() != en.toImage() and fr.toImage().pixelColor(2, 10).name() == "#0055a4", "drapeaux dessinés, différents")
sel = i18n.selecteur_langue()
ok(sel.count() == 2 and not sel.itemIcon(0).isNull() and not sel.itemIcon(1).isNull(), "sélecteur de la barre du bas : deux entrées avec drapeaux")
print("fin")
