import os, sys, tempfile, datetime
os.environ["HOME"] = tempfile.mkdtemp(); os.environ["DOLPHIN_LANG"] = "en"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
import signalement
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)

auj = datetime.date.today().isoformat()
trace = f"""--- {auj} 14:27:35 · version 0.13.199 ---
Traceback (most recent call last):
  File "/home/joffrey/scripts/dolphin/pdf_viewer.py", line 541, in <lambda>
    sub.addAction("Sur cette page", lambda: func(False))
                                            ~~~~^^^^^^^
  File "/home/joffrey/scripts/dolphin/pdf_viewer.py", line 2092, in ai_translate
    dlg.exec()
    ~~~~~~~~^^
  File "/home/joffrey/scripts/dolphin/pdf_canvas.py", line 426, in exec_
    return self.result()
           ~~~~~~~~~~~^^
TypeError: 'list' object is not callable
""" + "\n".join("liste « %d » = Normale ; Page entière" % i for i in range(400)) + "\n"
ancien = "--- 2026-10-21 15:04:46 · version 0.12.2 ---\nTraceback (most recent call last):\n  File \"/x/vieux.py\", line 1, in f\nValueError: vieux\n\n"
texte = ancien + trace

ok(signalement.lieu_erreur(trace) == "pdf_canvas.py, ligne 426, dans exec_ — TypeError: 'list' object is not callable",
   "lieu de l'erreur : fichier, ligne, fonction et message")
ok(signalement.lieu_erreur("rien de tel ici") == "", "sans détail d'erreur : pas de lieu")
res = signalement.dernieres_entrees(texte)
ok("TypeError: 'list' object is not callable" in res and "pdf_canvas.py" in res, "le détail de l'erreur est gardé malgré 400 lignes d'état")
ok("suite de cette entrée omise" in res and len(res.splitlines()) < 120, "l'entrée trop longue est coupée à la fin, pas au début")
ok("vieux.py" in res, "les entrées précédentes (jusqu'à 3) sont gardées entières")
signalement.JOURNAL_ERREURS = os.path.join(os.environ["HOME"], "erreurs.log")
open(signalement.JOURNAL_ERREURS, "w", encoding="utf-8").write(texte)
sec = {c: x for c, _t, x, _d in signalement.sections_diagnostic()}
ok("pdf_canvas.py, ligne 426" in sec.get("lieu", ""), "rapport : section « Lieu de la dernière erreur »")
ok("TypeError: 'list' object is not callable" in sec.get("erreurs", ""), "rapport : le détail de l'erreur figure dans la section Erreurs")
