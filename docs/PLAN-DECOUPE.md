# Plan de découpe de `pdf_page_picker.py` (9 151 lignes)

État (0.13.71) : deux classes pèsent presque tout le fichier.

| Bloc | Lignes | Méthodes |
|---|---|---|
| `PageViewer` (visionneuse) | ~3 200 | 127 |
| `PdfPagePickerWindow` (fenêtre principale) | ~5 570 | 154 |
| reste (À propos, `cli_recto_verso`, `main`, imports) | ~380 | |

Plus grosses méthodes : `build_ui` (504), `scan_and_add` (344), `_create_pdf_run_inner` (270), `combine_pages` (207).

## Méthode (risque faible)
On déplace des **groupes de méthodes** dans des « mixins » (classes sans état propre) que la fenêtre hérite :
`class PdfPagePickerWindow(ScanMixin, PrintMixin, ...)`. Le code des méthodes ne change pas : `self.…` reste valable.
Une étape = un déplacement + toute la suite de tests + une version.

## Ordre proposé
1. ✅ **`pdf_viewer.py`** (fait en 0.13.72) : `PageViewer` en entier (classe autonome, ~3 200 lignes).
2. ✅ **`pdf_scan_ui.py`** (fait en 0.13.76) : scan (`perform_scan`, `scan_and_add`, chargeur, recto-verso semi-automatique, fantômes, journal) ~1 050 lignes.
3. ✅ **`pdf_calib_ui.py`** (fait en 0.13.76) : `run_calibration` et ses aides (~400 lignes), à côté de `printer_calibration.py`.
4. ✅ **`pdf_print_ui.py`** (fait en 0.13.77) : `print_image`, `_print_setup`, `print_final`, aperçus (~290 lignes).
5. ✅ **`pdf_create.py`** (fait en 0.13.90) : `create_pdf`, `save_pdf`, `_create_pdf_run_inner`, finitions, sécurité, formulaire, protection contre l'écrasement (27 méthodes, ~770 lignes). Restent dans la fenêtre : `combine_pages`, `export_odt`, `send_by_mail` (à voir avec l'étape 6).
6. ✅ **`pdf_import.py`** (fait en 0.13.91) : import (`import_files`, `import_paths`), réparation des PDF abîmés, rendu robuste (6 méthodes, ~400 lignes). Restent dans la fenêtre : `combine_pages`, `export_odt`, `send_by_mail`.
7. Découper `build_ui` (504 lignes) en `_build_toolbar`, `_build_grid`, `_build_order_panel`…

Résultat visé : `pdf_page_picker.py` autour de 1 500 lignes (fenêtre, `main`, grille et ordre).

**Situation (mise à jour en 0.13.150)** : le fichier compte encore environ 3 300 lignes ; l'étape 7 (`build_ui`, `combine_pages`) n'est pas faite. Décision : stabiliser d'abord ce qui existe (extraction et gravure de CD notamment) avant de poursuivre le découpage.

**Situation (mise à jour en 0.13.216)** : deuxième découpage fait, sans changer le comportement (mêmes tests, mêmes résultats).
- ✅ Étape 7 : `build_ui` découpée en `_construire_barre_outils`, `_construire_grille`, `_construire_ordre_final`,
  `_construire_barre_etat`, `_construire_raccourcis`. Dans la visionneuse, `_build` découpée de la même façon.
- ✅ `pdf_page_picker.py` (environ 2 200 lignes) : traitements par lots → `pdf_lot.py` (`LotMixin`, avec `combine_pages`),
  envoi par courriel et conversion ODT → `pdf_envoi.py` (`EnvoiMixin`), ordre final → `pdf_ordre.py` (`OrdreMixin`).
- ✅ `pdf_viewer.py` (environ 2 460 lignes) : IA et masquage automatique → `pdf_viewer_ia.py` (`IaMixin`),
  « Corriger le texte » → `pdf_viewer_texte.py` (`TexteMixin`), gomme et outils de zone → `pdf_viewer_gomme.py` (`GommeMixin`).
- ✅ Un seul code pour la Boîte à outils et l'AppImage : les différences passent par `projet.APPIMAGE`, ce qui est propre à
  l'AppImage est dans `appimage/` (voir `appimage/LISEZMOI.md`).
- Reste, à faire au fil des versions : les autres fonctions de plus de 150 lignes (`scan_and_add`, `ask_fix_text`,
  `_create_pdf_run_inner`, `main` de `cd_rip.py` et `cd_burn.py`…) et les lignes de plus de 120 caractères.

## Pièges connus
- **Les tests lisent des noms dans `pdf_page_picker`** (`m.SignatureDialog`, `m.CropPreview`…) : après un déplacement, un nom devenu inutile y est retiré par le nettoyage des imports. Le bloc « noms pour les tests » du fichier les garde ; en ajouter un si `t_*.py` échoue sur `has no attribute`.
- **Constantes et modules remplacés par les tests** (`SCAN_CANCEL_GRACE_MS`, `pdf_print`…) : même règle, viser chaque module qui en a sa propre copie.
- **Les tests qui remplacent `ask_text`** (saisie de texte) doivent viser chaque module qui l'importe : `m.ask_text = m.pdf_viewer.ask_text = m.pdf_scan_ui.ask_text = …`.
- **L'installeur copie chaque module à la main** (3 endroits dans `install.sh` : installation, mise à jour, désinstallation). Chaque nouveau fichier doit y être ajouté ; `t_installeur_modules.py` le vérifie.
- Les tests remplacent des fonctions du module (`m.xxx = …`). Une fonction déplacée cherche ses noms dans **son** module : ces remplacements doivent viser le nouveau module. Les remplacements sur des classes Qt (`QMessageBox.exec`) ne sont pas touchés.
- `scan_log` et les constantes partagées vont dans un module commun importé par les deux côtés.
- Ne jamais déplacer et modifier dans la même version : un déplacement pur se vérifie par « mêmes tests, mêmes résultats ».
