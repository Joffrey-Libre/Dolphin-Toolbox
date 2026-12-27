# Historique des versions / Changelog

Numérotation : MAJEUR.MINEUR.CORRECTIF (0.x = version de test avant la 1.0).

## 0.1.53

- Visionneuse : toutes les pages en une rangée, à ouvrir ou à cocher d'un clic.
- Ouvrir une page ne la décoche plus (Ctrl + clic pour cocher).
- « Corriger le texte » : police mieux reconnue, plusieurs corrections sur une ligne.
- Pièces d'identité : couleurs gardées, recto/verso sur une feuille A4.
- Formulaire : peut être enregistré seul.
- Masquage plus sûr, tampons plus nets.
- Désinstallation plus claire, et message si l'ordinateur est trop ancien.
- Viewer: all the pages in one row, to open or tick with a click.
- Opening a page no longer unticks it (Ctrl + click to tick).
- “Fix the text”: better font matching, several corrections on one line.
- Identity cards: colours kept, front/back on an A4 sheet.
- Form: can be saved on its own.
- Safer hiding, sharper stamps.
- Clearer uninstallation, and a message if the computer is too old.

## 0.1.49

- Sécurité : ImageMagick mis à jour.
- « Nettoyer et rogner » : les dessins et mots collés au bord ne sont plus effacés, aperçu plus clair.
- Photos : la netteté des documents n'est plus cochée d'office.
- « Ordre final » à gauche ou à droite, au choix.
- Visionneuse : redressement plus rapide.
- Fenêtres adaptées aux petits écrans, avec réduire et agrandir partout.
- « À propos » indique le format utilisé (AppImage, .deb ou .rpm).
- Bouton ♥ pour soutenir le projet.
- Security: ImageMagick updated.
- “Clean and trim”: drawings and words touching the edge are no longer erased, clearer preview.
- Photos: document sharpness is no longer ticked by default.
- “Final order” on the left or on the right, as you prefer.
- Viewer: faster straightening.
- Windows adapt to small screens, with minimise and maximise everywhere.
- “About” shows the format in use (AppImage, .deb or .rpm).
- ♥ button to support the project.

## 0.1.46

- Enregistrement : les signets et les liens internes du PDF sont conservés.
- Très longs documents : ouverture bien plus rapide (testée avec 10 000 pages).
- Gomme rectangle : plus de voile gris, et couleurs mieux effacées.
- Netteté : bandeaux gris des tableaux et petits logos en couleur conservés, plus de halo autour des titres.
- Bandes du scan : les cadres à plus de 1 cm du bord sont conservés.
- Saving: the PDF's bookmarks and internal links are kept.
- Very long documents: much faster opening (tested with 10,000 pages).
- Rectangle eraser: no more grey haze, and colours erased more cleanly.
- Sharpness: grey table header rows and small colour logos are kept, no more halo around titles.
- Scan bands: frames more than 1 cm from the edge are kept.

## 0.1.44

- Composants : bouton « Copier la commande » pour les installer soi-même.
- Fedora atomique (Silverblue, Kinoite) et openSUSE MicroOS : commande adaptée à copier.
- Mageia : composants installés avec urpmi, l'outil de la distribution.
- Nouvelle case « Ne plus me proposer ces composants au démarrage ».
- Components: "Copy the command" button to install them yourself.
- Atomic Fedora (Silverblue, Kinoite) and openSUSE MicroOS: suitable command to copy.
- Mageia: components installed with urpmi, the distribution's own tool.
- New box "Don't offer these components at startup again".

## 0.1.40

- Boutons plus clairs : « Fermer le document » remplace « Nouveau », « Ajouter des pages », « Quitter ».
- Après une mise à jour, une petite fenêtre présente ce qui change.
- Désinstaller : nouvelle case pour effacer aussi ses réglages, signatures et journaux.
- Conversion en ODT : corrigée sous KDE, où elle pouvait s'arrêter sans message.
- Assistant du premier lancement et désinstallation traduits en anglais.
- Clearer buttons: "Close document" replaces "New", "Add pages", "Quit".
- After an update, a small window presents what's new.
- Uninstall: new box to also erase your settings, signatures and logs.
- ODT conversion: fixed on KDE, where it could stop without a message.
- First-launch assistant and uninstallation translated into English.

## 0.1.32

- Reconnaissance de texte (OCR) : corrigée sur les distributions qui n'ont pas la même version de Ghostscript (Fedora…).
- Text recognition (OCR): fixed on distributions with a different Ghostscript version (Fedora…).

## 0.1.31

- Fenêtres : boutons Réduire et Agrandir sur tous les bureaux (Cinnamon, GNOME…).
- Conversion en ODT : corrige un plantage de LibreOffice sur certains systèmes.
- Corrige une erreur au démarrage quand une mise à jour est disponible.
- Windows: Minimise and Maximise buttons on every desktop (Cinnamon, GNOME…).
- ODT conversion: fixes a LibreOffice crash on some systems.
- Fixes an error at startup when an update is available.

## 0.1.30

- Paquets : l'éditeur apparaît dans Discover dès l'installation.
- Packages: the editor shows up in Discover right after installation.

## 0.1.29

- Paquets : fiche complète dans Discover.
- Packages: complete listing in Discover.

## 0.1.28

- Paquets .deb et .rpm : fiche avec captures dans la logithèque.
- Scan : le choix 200 ppp a sa description.
- .deb and .rpm packages: listing with screenshots in software centres.
- Scanning: the 200 dpi choice has its description.

## 0.1.27

- Conversion en ODT : fonctionne avec LibreOffice installé en Flatpak, et une seule fenêtre de progression.
- Messages : le vouvoiement est utilisé partout.
- ODT conversion: works with LibreOffice installed as a Flatpak, and a single progress window.
- Messages: consistent polite wording everywhere.

## 0.1.26

- « Fermer le document » vide la grille sans fermer la fenêtre.
- "Close document" clears the grid without closing the window.

## 0.1.25

- Nouveau bouton « Fermer le document » (Ctrl+W) : ferme le document sans quitter l'éditeur.
- LibreOffice est maintenant reconnu quelle que soit la façon dont il est installé (site officiel, logithèque…).
- Paquets .deb et .rpm : mise à jour et désinstallation adaptées quand l'éditeur est installé par paquet.
- New "Close document" button (Ctrl+W): closes the document without quitting the editor.
- LibreOffice is now detected however it was installed (official website, software store…).
- .deb and .rpm packages: update and uninstall adapted when the editor is installed from a package.

## 0.1.21

- **BUG** : dans l'AppImage, la liste des imprimantes restait vide (la Boîte à outils n'est pas concernée). Corrigé : les imprimantes installées apparaissent de nouveau.
- Visionneuse : le raccourci Ctrl+P imprime la page affichée.
- **BUG**: in the AppImage, the printer list stayed empty (the Dolphin Toolbox is not affected). Fixed: installed printers show up again.
- Viewer: the Ctrl+P shortcut prints the page shown.

## 0.1.19

- Code nettoyé et réorganisé : un seul code pour la Boîte à outils et l'AppImage.
- Le curseur de lancement de KDE s'arrête dès que la fenêtre s'ouvre.
- Fenêtre « À propos » corrigée ; téléchargement des mises à jour avec la progression en Mo.
- Présentation de la Boîte à outils : uniquement de vraies captures.
- Formulaires : derniers textes traduits en anglais ; README et mode d'emploi : exemple d'un formulaire Cerfa rempli.
- Code cleaned up and reorganised: one single code base for the Dolphin Toolbox and the AppImage.
- KDE's launch cursor now stops as soon as the window opens.
- "About" window fixed; update downloads now show their progress in MB.
- Dolphin Toolbox presentation: real screenshots only.
- Forms: last texts translated into English; README and user guide: example of a filled-in French Cerfa form.

## 0.1.15

- Formulaires repensés : champs en bleu clair, obligatoires signalés, compteur et « Champ vide suivant ».
- Fill-in forms redesigned: light-blue fields, required fields flagged, counter and "Next empty field".
- Sécurité renforcée : l'éditeur n'exécute jamais le JavaScript d'un PDF ; à l'enregistrement, il retire en plus les actions automatiques dangereuses (lancer un programme, script ou adresse qui s'ouvre tout seul). Les calculs des formulaires et les liens cliquables sont conservés.
- Stronger security: the editor never runs a PDF's JavaScript; when saving, it also removes dangerous automatic actions (starting a program, a script or address that opens by itself). Form calculations and clickable links are kept.
- Boîte à outils Dolphin présentée sous KDE Plasma (une fois, et dans « À propos »).
- Dolphin Toolbox presented under KDE Plasma (once, and in "About").
- Mode d'emploi mis à jour (distributions testées).
- User guide updated (tested distributions).

## 0.1.14

- Annonce des nouvelles versions : un bandeau propose de les télécharger, avec vérification de l'empreinte (désactivable dans « À propos »).
- New-version notice: a banner offers to download it, with a checksum check (can be turned off in "About").

## 0.1.13

- Première publication : l'Éditeur de PDF avancé en un seul fichier (AppImage), pour toutes les distributions récentes.
- First release: the Advanced PDF Editor as a single file (AppImage), for all recent distributions.
- Au premier lancement, un assistant propose d'ajouter les composants manquants ; tout se désinstalle ensuite, avec un journal lisible.
- On first launch, an assistant offers to add missing components; everything can then be uninstalled, with a readable log.
- Mode d'emploi, licences et sources inclus.
- User guide, licenses and sources included.
