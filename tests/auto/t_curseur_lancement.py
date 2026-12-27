"""Curseur « en cours de lancement » de KDE (Wayland) : les fenêtres du démarrage (question de départ, préparation
du PDF) restent ouvertes jusqu'à l'affichage de l'éditeur, pour qu'aucune fenêtre ne s'ouvre sans fenêtre active
(Plasma relancerait le curseur animé). Aucune demande d'activation supplémentaire."""
import ast, os
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts", "pdf_page_picker.py"), encoding="utf-8").read()
fns = {n.name: ast.get_source_segment(src, n) for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef)}
corps = fns["_preparer_et_afficher"]
ok("self.exec()" not in corps and corps.count("self._afficher_editeur()") == 4, "l'éditeur s'affiche toujours via _afficher_editeur")
ok("QTimer.singleShot(0, self._fermer_relais)" in fns["_afficher_editeur"], "relais fermés juste après l'affichage")
ok("self._relayer(progress)" in corps and corps.count("progress.close()") == 3, "préparation en relais, fermée avant les erreurs")
ok("finally:" in fns["load_and_show"] and "_fermer_relais" in fns["load_and_show"], "relais toujours fermés à la fin")
ok("_QuestionRelais(self)" in fns["_ask_start_choice"] and "self._relayer(box)" in fns["_ask_start_choice"], "question de départ en relais")
ok("ask_text(self._relais[-1] if self._relais else self" in corps, "« Nouveau document » ouvert depuis la question")
ok("activateWindow" not in src.replace(fns["run_viewer"], ""), "aucune demande d'activation au démarrage (seulement à l'ouverture de la visionneuse)")
