# Tests

- `auto/` : tests automatiques de l'éditeur PDF, sans écran (Qt « offscreen »), sans vrai scanner ni vraie imprimante (faux `scanimage` et faux `lp` dans `auto/data/`).
  Lancer toute la série (environ 10 à 15 minutes, un test à la fois — ne pas en lancer deux en même temps) :

      bash tests/auto/run_all.sh

  Un seul test, ou un groupe : `bash tests/auto/run_all.sh crop` (tous les `t_*crop*.py`).
  Un test échoue s'il affiche « ÉCHEC », plante ou dépasse 4 minutes.
- `t_occultation.py` : vérifie qu'un mot gommé disparaît vraiment du PDF final (texte et image).
- `test-vm.sh`, `fiche-test-vm.md` : essai de l'installeur sur machine virtuelle.
- Non couvert par ces tests : le vrai matériel (scanner, imprimante, étalonnage sur papier) et la souris réelle.
