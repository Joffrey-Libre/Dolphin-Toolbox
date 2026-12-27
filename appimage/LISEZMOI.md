# Éditeur de PDF avancé (AppImage) : ce qui lui est propre

L'éditeur de PDF n'a qu'un seul code : celui de la Boîte à outils Dolphin (dossier `scripts/`).
L'AppImage « Éditeur de PDF avancé » est construite à partir de lui. Ce dossier ne contient que ce qui lui est propre :

- `scripts/projet.py` : nom, dépôt GitHub et numéro de version de l'AppImage (`APPIMAGE = True`) ;
- `scripts/assistant.py`, `composants.py`, `qtdialog.py` : assistant du premier lancement, composants ajoutés et retirés, fenêtres sans KDE ;
- `scripts/proposition_boite.py` et `scripts/boite_outils/` : présentation de la Boîte à outils aux personnes sous KDE Plasma ;
- `docs/` : son mode d'emploi (`generer_guide_editeur.py`, `contenu_editeur.py`) et ses captures propres ;
- `tests/auto/` : ses tests propres ;
- `depot/` : les fichiers de son dépôt GitHub (README, CHANGELOG, SECURITY, licences des composants) ;
- `construire_appimage.py`, `AppRun.modele` : la construction du fichier AppImage.
- `verifier_systeme.sh` : contrôle au lancement (processeur, version du système), avec un message clair.

Partout ailleurs, les différences entre les deux éditions passent par `projet.APPIMAGE` : un seul endroit à corriger.

## Construire

```
python3 appimage/assembler.py /chemin/vers/Editeur-PDF-avance
```

Le dossier obtenu est le contenu complet du dépôt Editeur-PDF-avance (sources GPL comprises). On y lance ensuite les tests
(`bash tests/auto/run_all.sh`), le mode d'emploi (`python3 docs/generer_guide_editeur.py VERSION`) et la construction
(`python3 construire_appimage.py VERSION`).
