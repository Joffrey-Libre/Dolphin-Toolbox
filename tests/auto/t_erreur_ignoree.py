"""Erreurs volontairement passées par l'éditeur : notées dans le journal détaillé en mode « Enregistrer plus de détails »
seulement, rendues anonymes, sans jamais lever d'exception."""
import os, sys, tempfile
os.environ["HOME"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
import signalement, pdf_ui
try:
    raise ValueError("lecture de /home/%s/Documents/secret.pdf impossible" % os.environ.get("USER", "x"))
except Exception:
    pdf_ui.erreur_ignoree()
ok(not os.path.exists(signalement.JOURNAL_DETAIL), "mode normal : rien n'est écrit")
signalement.regler_mode_detaille(True)
try:
    raise ValueError("page illisible")
except Exception:
    pdf_ui.erreur_ignoree()
j = open(signalement.JOURNAL_DETAIL, encoding="utf-8").read()
ok("erreur passée : ValueError: page illisible" in j and "t_erreur_ignoree.py" in j, "mode détaillé : type, message et lieu notés")
pdf_ui.erreur_ignoree()
ok(open(signalement.JOURNAL_DETAIL, encoding="utf-8").read() == j, "hors d'un « except » : rien de plus, aucune erreur")
os.chmod(os.path.dirname(signalement.JOURNAL_DETAIL), 0o500)
try:
    raise OSError("x")
except Exception:
    pdf_ui.erreur_ignoree()
ok(True, "dossier non modifiable : aucune exception")
os.chmod(os.path.dirname(signalement.JOURNAL_DETAIL), 0o700)
