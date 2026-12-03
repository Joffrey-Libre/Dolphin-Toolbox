# Boîte à outils Dolphin

**[🇬🇧 English version](README.en.md)**

> ⚠️ **Compatibilité : Fedora (testé en conditions réelles), Debian 13 et Mageia 10 (testés en machine virtuelle). Ubuntu/Kubuntu : prévu mais non testé.** Nécessite KDE Plasma 6 (Dolphin et kdialog). L'installeur détecte la distribution et adapte le gestionnaire de paquets (`dnf` ou `apt`). Voir [Prérequis](#️-prérequis).

Une collection de 18 fonctionnalités pour le gestionnaire de fichiers **Dolphin** (KDE Plasma), ajoutées directement au menu clic droit. Installation en un clic, entièrement modulaire — chaque fonctionnalité s'installe indépendamment, avec uniquement les paquets système dont elle a besoin.

Le tout est né d'un usage personnel quotidien, pensé pour rester simple d'accès tout en couvrant des besoins avancés (édition de PDF, synchronisation de dossiers, détection de doublons...).

## 📸 Aperçu — Éditeur de PDF avancé

La fonctionnalité la plus complète du lot : un vrai petit éditeur PDF intégré au clic droit.

![Vue principale de l'éditeur PDF avancé](screenshots/01-vue-principale.png)

Sélection de pages avec réordonnancement, import depuis d'autres PDF/images/documents, numérisation directe au scanner, fusion recto/verso, et une visionneuse complète (zoom et déplacement, page précédente/suivante, filtres gris / noir et blanc / document / **Auto (netteté : améliore une photo ou un scan médiocre)** / **Auto (couleurs conservées)**, redressement, rognage du blanc, gomme, miroir, annuler/rétablir/retour à l'original, impression, et deux onglets d'annotation : **Annoter** (surligneur fluo, stylo, flèche, rectangle, ovale, masquage, loupe et grille) et **Texte** (texte, signature, tampon, correction de texte)) :

![Visionneuse avec outils d'édition](screenshots/02-visionneuse.png)

## 📖 Mode d'emploi

Un guide illustré, [`Mode-d-emploi.pdf`](Mode-d-emploi.pdf), décrit toute la boîte à outils et, en détail, l'éditeur de PDF (sommaire cliquable), **en français et en anglais** dans le même fichier (liens sur la première page). L'installeur le copie dans `~/Logiciels/dolphin-scripts/`, et le bouton « Mode d'emploi » de la fenêtre « À propos » (F1) de l'éditeur l'ouvre.

## ✨ Fonctionnalités

### Éditeur de PDF avancé
Affiche toutes les pages d'un PDF en miniatures, sélection et réordonnancement (glisser-déposer ou flèches, avec repères visuels distincts pour les pages déplacées et celles modifiées), import depuis d'autres PDF/images/documents (docx/odt/txt via LibreOffice), ou fichiers déposés sur la fenêtre depuis Dolphin (glisser, ou copier puis Ctrl+V ; clic droit sur le fond de la grille : Ajouter / Coller), numérisation directe (SANE), fusion de deux pages recto/verso (avec une case « Rogner le blanc autour des documents » pour les agrandir sur la feuille), et depuis la visionneuse : zoom/déplacement, navigation page par page, rotation, miroir, filtres (Auto « netteté » : fond nettoyé et texte net même sur un papier gris ou une photo ombrée ; Auto « couleurs conservées » : le même nettoyage sans passer en gris ; niveaux de gris, noir et blanc, document à fond blanchi), outil « Corriger le texte » (corrige un mot, un nombre, une date ou toute une ligne dans une page, avec aperçu en direct, y compris dans un scan ; l'ancien texte est effacé pour de bon), bouton « Nettoyer et rogner » (barre d'outils pour les scans cochés, et visionneuse pour la page affichée) : une fenêtre à cinq cases combinables, avec aperçu avant / après — netteté (papier blanc, texte net, fonds colorés conservés propres ; case **« Couleurs : choix automatique »** (cochée par défaut) : une page à logo ou tampon en couleur reste en couleur, une lettre noir et blanc passe en gris), effacement des bandes noires du scan (la taille de la page ne change pas), rognage des bords du scan, rognage du blanc, marge fixe en millimètres (les pages traitées deviennent des images : le texte n'y est plus sélectionnable), sélection des vignettes à la souris en traçant un cadre sur le fond de la grille, luminosité/contraste, redressement (±10°), **copie du texte d'une zone** (lu dans le PDF ou par OCR, vérifiable, recollable d'un clic avec l'outil Texte), capture ou gommage d'une zone (rognage avec une case pour appliquer le même cadre à toutes les pages ; rectangle, ou **pinceau** de taille réglable qui reprend la couleur du fond), annuler/rétablir et retour à l'original, impression, enregistrement de la page en image JPG ou PNG (bouton « En image » : curseur de qualité et poids du fichier affiché en direct). Le bouton **Courriel** ouvre la messagerie par défaut avec les pages cochées en pièce jointe (PDF) ; au-delà de 5 Mo, il propose de compresser d'abord. Le bouton **En ODT** de la barre d'outils convertit les pages cochées en document LibreOffice modifiable (OCR d'abord pour un scan). Les pages numérisées ou importées en image qui sont à l'envers ou couchées sont **redressées automatiquement** (case à décocher dans les options). Un **redressement automatique** de l'inclinaison (case des options, cochée toute seule avec le chargeur), le blanchiment des petites marques noires isolées près du bord, un outil **Trait** à épaisseur réglable (onglet Annoter), **Dupliquer la page** (clic droit sur une vignette : garder la page avant ET après retouche dans le même PDF), un curseur **Opacité** sur toutes les annotations (texte, tampon, coche, signature, surligneur, formes ; sauf le masquage, toujours opaque), l'outil actif conservé d'une page à l'autre, les textes posés qui restent modifiables au retour sur une page, un curseur **Transparence du papier** (verso qui se voit à travers, traits de tableau protégés) avec bouton « Appliquer à toutes les pages », un outil **Tableau** pour redessiner un tableau pâle (colonnes, lignes, traits tirés à la souris, épaisseur et opacité réglables), et pour Gommer les cases « pli ou traits seulement (garder le texte) » et « sur toutes les pages (même zone) » complètent le tout. Les fonctions IA sont réunies sous un seul bouton **IA** de la visionneuse (menu : masquer les données personnelles, relire, traduire, résumer). Le masquage propose de masquer les IBAN, téléphones, e-mails, plaques, numéros de sécurité sociale et cartes bancaires de la page (ou de toutes les pages), après validation ; avec l'**assistant IA local** (case de l'installeur qui installe tout seul Ollama et le modèle, après confirmation ; rien ne part sur Internet) il trouve aussi les noms et adresses. Avec lui aussi, la fonction **Relire le texte** fait relire l'OCR d'un scan dans une fenêtre à deux volets (texte lu à gauche, texte corrigé à droite, changements en couleur, clic droit pour garder l'original, reprendre la proposition ou corriger à la main, scan visible à l'endroit voulu ; les chiffres ne sont jamais changés sans votre accord) et la fonction **Traduire** traduit la page ou tout le document dans une langue au choix (document étranger reconnu : traduction en français proposée), en qualité Rapide (par défaut, quelques secondes) ou Soignée (plus lente), avec enregistrement en ODT, PDF ou texte ; le PDF d'origine n'est jamais modifié. La fonction **Résumer le document…** (type de document deviné puis confirmé : contrat, courrier, facture, médical, mode d'emploi, personnalisé avec vos propres rubriques, ou rapport de comptes dont les totaux sont recalculés par le programme ; longueur au choix) ouvre une fenêtre dédiée : l'essentiel, les points importants, les petites lignes à surveiller avec leurs pages cliquables, une recherche de mots à risque sans IA, export en PDF ; le résumé est automatique et à vérifier ; sur un long document, le texte d'un PDF numérique est lu très rapidement, les points sont répartis sur tout le document, et les rubriques sont pensées pour les contrats (pas encore de type « manuel »). Dans la visionneuse, le bouton **Redresser** (à côté de « Pivoter ») ouvre une fenêtre d'angle fin (−10° à +10°) avec aperçu en direct, grille d'alignement et bouton « Détecter l'inclinaison » qui mesure l'angle des lignes de texte ; chaque page garde son propre historique d'annulation tant que la visionneuse est ouverte (Ctrl+Z marche encore en revenant sur une page quittée ; le nombre de pages gardées s'adapte à la mémoire disponible), le bouton **Terminer** ferme en gardant toutes les retouches, et un outil d'annotation reste actif tant que vous n'en choisissez pas un autre (le curseur devient un I pour le texte, une croix pour les autres) ; Sélection sert à déplacer ou modifier ce qui est posé. La barre du haut sert à modifier la page (pivoter, redresser, retourner, bouton « Filtres et luminosité » : fenêtre avec filtre, luminosité et contraste en aperçu direct) ; les deux onglets de droite servent à y ajouter des choses : « Annoter » (annotations déplaçables et modifiables : surligneur fluo qui laisse le texte lisible, stylo, flèche, rectangle, ovale, masquage d'une information, loupe et grille d'alignement) et « Texte » (texte libre, **coche** — croix, coche ✓ ou rond plein posés au clic, pour cocher une case d'un formulaire scanné —, tampons REÇU / PAYÉ / date du jour, **signature** dessinée à la souris ou importée depuis une image - plusieurs signatures possibles, nommées et enregistrées dans ~/.config/dolphin-scripts/signatures/ - et « Corriger le texte » avec la police d'origine, un réglage d'épaisseur et, sur Fedora, l'installation de la police si elle manque ; sur un scan, la police la plus ressemblante est trouvée automatiquement, avec un bouton « Chercher plus loin » qui propose, après une fenêtre de confirmation détaillée (paquets, tailles, place libre), d'installer d'autres polices à comparer — retirables ensuite par la ligne « Polices ajoutées par l'éditeur de PDF » de la désinstallation). Boutons **Finitions** (numérotation des pages, filigrane sur toutes les pages ou seulement certaines, avec aperçu en direct, retrait d'un filigrane existant quand il est resté un élément séparé du PDF) et **Sécurité** (mot de passe d'ouverture en AES 256 bits, interdiction d'imprimer / copier / modifier, nettoyage des informations cachées du document) ; un PDF protégé par mot de passe se rouvre en le demandant. Bouton **Formulaire** (barre principale, bouton de la visionneuse, ou clic droit sur une vignette : « Remplir comme formulaire », qui ouvre directement le fichier d'où vient la page) : remplit un cerfa ou tout autre formulaire PDF — champs prévus (texte, cases à cocher, cases rondes, listes, cases une lettre par case) remplis directement sur la page, ou, quand il n'y a pas de champs, texte et croix posés où l'on veut ; un profil (nom, adresse…) enregistré sur l'ordinateur s'insère d'un clic droit, plusieurs personnes (vous, votre famille) avec un mémo libre, import de contacts (.vcf) et bouton « Préremplir » ; bouton **Signature** pour poser l'une de vos signatures enregistrées ; le résultat est un nouveau fichier, figé (ou laissé modifiable au choix). Options de compression et de normalisation au format A4 du PDF final (utile quand une page importée se retrouve avec une taille physique très différente des autres). Répare automatiquement les PDF à la structure abîmée (5 méthodes de secours en cascade) et refuse d'ouvrir plutôt que de risquer un nombre de pages incorrect si aucune n'aboutit. Bouton **À propos** (F1) : version, fonctions, bouton **Raccourcis** (liste complète, imprimable ou enregistrable en PDF). **Impression** : un volet propose imprimante (noms lisibles), recto-verso (si la file l'annonce), niveau de correction « Couleurs plus proches de l'original » avec page d'essai, **étalonnage de l'imprimante (expérimental)** (mire imprimée puis numérisée sur la vitre, correction sur mesure par imprimante, avant/après sur votre page), copies et pages, **aperçu de la feuille à droite avec défilement des pages** (zone rognée grisée, bandes blanches visibles), choix « Page entière » ou « Plein papier sans bordure » (papier photo, une face, lent, quand l'imprimante le propose) ; il détecte une imprimante réseau dont l'adresse a changé et propose de la mettre à jour (droits demandés par le système). **Numérisation « Personnalisé… »** : la fenêtre de réglages n'est demandée qu'une fois, les réglages sont gardés tant que ce choix reste sélectionné (un clic sur Scanner numérise ensuite tout de suite) ; un nom par scanner, source vitre ou chargeur, ajout d'un scanner par son adresse, essai rapide, réglages nommés ; recto-verso et format n'apparaissent que si le scanner les annonce. Pour un chargeur qui ne fait qu'une face, case **« Recto-verso semi-automatique (2 passes) »** : rectos, pile retournée d'un bloc, versos remis dans l'ordre et intercalés, versos blancs signalés (jamais retirés sans accord). Interface soignée : barre d'outils à icônes, **thème qui suit automatiquement celui de KDE** (clair/sombre, avec option pour le forcer), vignettes numérotées, « Ordre final » en vignettes ou en liste, barre d'état, raccourcis Ctrl+A / Ctrl+Maj+A. Peut aussi se lancer sans PDF de départ via un raccourci Bureau optionnel (qui propose d'ouvrir un fichier existant ou de partir d'un nouveau document), ou avec **plusieurs fichiers d'un coup** (clic droit sur 2 fichiers ou plus, PDF et/ou images → « PDF : Assembler dans l'éditeur avancé… ») : ils arrivent dans l'ordre, prêts à être réordonnés, pivotés, rognés ou normalisés en A4.

### Conversion Dolphin (natif)
- **Convertir en PDF/PNG/JPG/GIF/WEBP/ICO** — clic droit sur une image ou un document
- **Fusionner en PDF** — clic droit sur 2 PDF sélectionnés ou plus ; si ce sont 2 PDF d'une seule page (ex. 2 pages de passeport), option *Recto/verso* : les deux pages sur UNE seule feuille A4, haut/bas ou côte à côte, avec rognage du blanc ; autres cases facultatives : *Normaliser toutes les pages en A4* (A4 exact, portrait/paysage conservé) et *Compresser le PDF final* (décochées par défaut) ; la compression propose 4 niveaux : Légère (300 ppp), Moyenne (200 ppp), Forte (150 ppp), Maximale (100 ppp) - la taille avant/après est affichée. Le même choix existe dans l'éditeur de PDF
- **Combiner plusieurs images en 1 seul PDF** — une image par page, dans l'ordre de sélection ; les photos de téléphone sont redressées (orientation EXIF) et la case *Mettre toutes les pages au format A4* (cochée par défaut) centre chaque image sur une page A4 blanche, sans l'agrandir ni la déformer. Avec **exactement 2 images**, une option *Recto/verso* les met sur **une seule page A4** (l'une au-dessus de l'autre ou côte à côte, avec rognage du blanc) : idéal pour une pièce d'identité ou un chèque, sans ouvrir l'éditeur
- **Assembler dans l'éditeur avancé** — clic droit sur 2 fichiers ou plus (PDF et/ou images) : tout est importé dans l'éditeur pour choisir l'ordre, pivoter, rogner, normaliser en A4 avant de créer le PDF

### Impression virtuelle en PDF
Ajoute une véritable imprimante système (`CUPS-PDF`) nommée « Imprimer_en_PDF_(Boite_a_outils_Dolphin) ». Contrairement à l'option native « Imprimer dans un fichier (PDF) » de Qt/KDE (qui ne fonctionne que dans les logiciels basés sur Qt), celle-ci apparaît comme une vraie imprimante et reste **disponible dans absolument toutes les applications**, y compris celles qui n'utilisent pas Qt. À chaque impression, une fenêtre propose le nom et le dossier du PDF, et **prévient avant de remplacer un fichier existant**.

### OCR — reconnaissance de texte PDF
Rend un PDF scanné consultable et cherchable (recherche de texte, copier-coller), via `ocrmypdf`.

### Conversion PDF → ODT
Convertit un PDF en document LibreOffice modifiable. Propose à chaque fois le choix entre garder la mise en page d'origine (tableaux, mise en forme - texte modifiable bloc par bloc) ou extraire le texte brut (sans mise en forme, mais entièrement modifiable en continu). Si le PDF est un scan sans texte exploitable, propose de lancer l'OCR d'abord (si installé) plutôt que de produire un document vide ou avec juste une image collée dedans. Détecte aussi les PDF dont le texte caché est illisible (cas fréquent d'un PDF *imprimé* depuis un autre logiciel) et propose alors l'OCR. Une fenêtre « Merci de patienter » reste affichée pendant les traitements longs.

### Redimensionnement d'images en masse
Plusieurs tailles prédéfinies, jamais d'agrandissement flou (n'agrandit pas au-delà de la taille d'origine).

### Traitement vidéo
Convertir en MP4/WEBM/MKV (H.265), extraire l'audio, compresser. Ajoute automatiquement le dépôt RPM Fusion et `ffmpeg` si besoin.

### Traitement audio
Convertir en MP3/OGG/WAV/FLAC, normaliser le volume, fusionner plusieurs fichiers.

### Empreintes de fichiers (checksum)
Génère ou vérifie une empreinte MD5/SHA — utile pour contrôler l'intégrité d'un téléchargement.

### Comparaison de dossiers
Compare deux dossiers (même sur un disque différent), rapport visuel des différences avec miniatures, export PDF.

### Formatage rapide
Formate une clé USB, un disque externe ou une carte SD, même non reconnu(e)/corrompu(e) — FAT32/exFAT/ext4/NTFS. En ext4, la clé est directement utilisable par votre compte (pas réservée à root).

### Nettoyer les noms de fichiers et dossiers
Supprime les accents, remplace les espaces par des tirets, retire les caractères spéciaux problématiques.

### Détection de doublons
Analyse un dossier (via `fdupes`), suggestion automatique du fichier à garder, miniatures (y compris RAW via `exiftool`), suppression vers la corbeille.

### Renommage avancé
Empile plusieurs opérations (supprimer, insérer, remplacer, casse, date EXIF, numérotation), aperçu en direct, sécurité anti-conflit, modèles prêts à l'emploi.

### Planche contact photos
Génère une grille de miniatures (image ou PDF) à partir d'un dossier ou d'une sélection, RAW pris en charge, découpage automatique en plusieurs planches si trop nombreuses.

### Ouvrir dans KRename
Lance KRename directement avec les fichiers sélectionnés (si installé).

### Synchronisation de dossiers
Mode Miroir ou Bidirectionnel, filtre d'exclusion par extension, aperçu visuel avant toute validation, suppression toujours vers la corbeille.

### Droits d'accès d'un fichier (administrateur)
Clic droit sur un fichier ou un dossier → « Droits d'accès (administrateur)... » : propriétaire, groupe et droits de **cet élément seulement**, avec des préréglages (« Privé (moi seul) », « Lisible par tous », « Modifiable par mon groupe », « Rendre exécutable ») et un bouton « Devenir le propriétaire ». Pour un élément situé dans un dossier du système (`/etc`, `/usr`…), une confirmation renforcée est demandée. Si le résultat vous empêcherait de modifier l'élément (propriétaire autre que vous, sans droit d'écriture pour vous), une question vous propose d'en devenir le propriétaire, de laisser l'actuel ou d'annuler. Le mot de passe d'administrateur n'est demandé qu'à la validation, après une confirmation qui résume le changement. Le contenu d'un dossier n'est touché que si vous cochez la case prévue. Les dossiers du système, la racine et les dossiers personnels entiers sont refusés.

### Extraire un CD audio
Pour sauvegarder simplement ses anciens CD audio. Fenêtre dédiée, lancée à l'insertion d'un CD audio (action Plasma) ou depuis le menu des applications (« Extraire un CD audio »). Copie le CD en FLAC (par défaut, sans perte), WAV, ALAC, Opus, MP3 ou Ogg, avec choix de la qualité. Artiste, album, année, titres et pochette sont cherchés automatiquement (MusicBrainz et Cover Art Archive : seul le sommaire du disque est envoyé) ; sans résultat, les titres se saisissent à la main, et une pochette absente peut être choisie à la main. Rangement `Artiste/Album (année)/NN - Titre` dans le dossier choisi (réglable, ou demandé à chaque fois), étiquettes et pochette intégrées, `cover.jpg` dans le dossier, aucun fichier écrasé. Les paroles sont cherchées sur LRCLIB (intégrées aux fichiers, plus un `.lrc` synchronisé). Options : paroles, éjecter à la fin, vérification renforcée. Le bouton « Nouveau CD » éjecte le disque terminé et lit tout seul le suivant ; la case « Faire une copie » grave un CD à la fin.

### Graver un CD audio
Fenêtre « Graver un CD audio » (menu des applications, ou case « Faire une copie » de l'extraction). On ajoute des fichiers ou un dossier d'album, on vérifie l'ordre et les titres (recherche possible des infos de l'album sur MusicBrainz), puis on grave un CD audio avec `cdrdao`, titres compris (CD-Text). Jamais sur un disque déjà utilisé ; durée comparée aux 80 minutes ; table des pistes relue après gravure. Pochette A4 en PDF à imprimer (face avant et dos de boîtier cristal avec la liste des pistes). Sans lecteur de CD/DVD détecté, l'installeur grise l'option, avec une case « Installer quand même ».

### Chiffrement GnuPG
Clic droit → « Chiffrer avec GnuPG... » sur un fichier ou un dossier (un dossier devient une archive `.tar.gpg`), avec une de vos clés (lues dans GnuPG, donc celles de Kleopatra ou KGpg) ou un mot de passe seul ; « Déchiffrer avec GnuPG... » sur un `.gpg`. Un bouton « Tester cette clé » dit si le mot de passe saisi est le bon, et « Gérer mes clés (Kleopatra) » ouvre Kleopatra pour en créer une. Au premier chiffrement, une fenêtre explique le fonctionnement et les précautions (données définitivement illisibles sans la clé ou le mot de passe, mot de passe à enregistrer avant de créer la clé, essai sur une copie). L'installation ajoute Kleopatra si elle manque. L'original n'est jamais supprimé sans votre demande (corbeille, après vérification) et aucun fichier existant n'est écrasé.

## 🚀 Installation

**Le plus simple : double-cliquez sur `install.sh`** dans Dolphin (si Dolphin demande quoi faire du fichier, choisissez de l'exécuter). Ce double-clic a fonctionné sur toutes les distributions testées. Si le lancement pose problème (le fichier s'ouvre dans un éditeur, ou rien ne se passe) : clic droit sur `install.sh` → Propriétés → Droits d'accès → cochez « Autoriser l'exécution du fichier en tant que programme », puis double-cliquez de nouveau. En tout dernier recours, en ligne de commande :

```bash
git clone https://github.com/<votre-compte>/Dolphin-Toolbox.git
cd Dolphin-Toolbox
chmod +x install.sh
./install.sh
```

Une fenêtre graphique vous guide ensuite : choix des fonctionnalités à installer (case par case), mot de passe administrateur demandé une seule fois pour les paquets système.

Chaque fonctionnalité n'installe que les paquets qui lui sont nécessaires. L'installeur se copie automatiquement dans `~/Logiciels/dolphin-scripts` pour un accès permanent (désinstallation ou ajout de fonctionnalités plus tard).

## 📍 Où s'installe quoi

La fenêtre de fin d'installation indique directement où tout a été installé, et un **journal est enregistré automatiquement** dans un dossier visible, `~/Logiciels/dolphin-scripts/journaux/` (un fichier daté par installation et par désinstallation, dont le chemin exact est affiché à la fin). Il contient la liste complète des fichiers installés et le journal technique, qui sinon disparaît dans `/tmp` au redémarrage. Par défaut :

| Quoi | Où |
|---|---|
| Scripts actifs (ceux que Dolphin lance au clic droit) | `~/scripts/dolphin/` |
| Entrées du menu clic droit (un `.desktop` par entrée) | `~/.local/share/kio/servicemenus/` |
| Copie permanente de l'installeur et de tous ses scripts | `~/Logiciels/dolphin-scripts/` |
| Icône et raccourci Bureau de l'éditeur PDF (optionnel) | `~/.local/share/icons/` et votre dossier Bureau |
| Dossier de sortie de l'imprimante virtuelle PDF | `~/PDF/` |
| Réglages système de l'imprimante virtuelle (mot de passe administrateur) | `/etc/cups/cups-pdf.conf` (avec sauvegarde `.bak`), `/usr/local/bin/cups-pdf-notify.sh` |
| Scanner mémorisé par l'éditeur PDF | `~/.config/dolphin-scripts/scan_device.txt` |
| **Journaux conservés** (installation et désinstallation) | `~/Logiciels/dolphin-scripts/journaux/` |
| Journal technique brut (temporaire, effacé au redémarrage) | `/tmp/install-dolphin-cups.log` |

Remplacer à la main un script dans `~/scripts/dolphin/` prend effet immédiatement. La copie permanente est mise à jour à chaque lancement de l'installeur depuis un autre dossier ; le sous-dossier `journaux/` n'est jamais touché, ni par une mise à jour ni par une désinstallation.

## 🗑️ Désinstallation

Relancez simplement l'installeur (`~/Logiciels/dolphin-scripts/install.sh`) et choisissez « Désinstaller des fonctionnalités » dans le menu — sélection au cas par cas, rien n'est jamais retiré sans confirmation explicite.

## 🖥️ Prérequis

- **Fedora** (testé) ou dérivé direct (ex: Nobara), **Debian 13** et **Mageia 10** (testés en machine virtuelle), avec KDE Plasma (testé sur Plasma 6)
- Dolphin comme gestionnaire de fichiers
- Une connexion internet pour l'installation des paquets

**Debian 13 :** le composant `pkexec` n'est pas installé par défaut. Avant l'installation, tapez `sudo apt install pkexec` : l'assistant utilisera alors la fenêtre d'autorisation du système. Sans lui, l'assistant vous le signale et peut continuer avec la saisie du mot de passe.

⚠️ **Fedora** est la distribution de référence (testée en conditions réelles). **Debian 13** (via `apt`) et **Mageia 10** (via `dnf` ; OCR indisponible, le paquet manque) ont été installés et essayés en machine virtuelle ; **Ubuntu, Kubuntu et dérivés** sont prévus mais non testés. Prise en charge **expérimentale** depuis la 0.10.0 : l'installeur détecte la distribution, adapte les noms de paquets et affiche un avertissement sous Plasma 5. Il faut KDE (Dolphin et kdialog) ; sans KDE, l'installation est refusée. Les autres distributions (openSUSE, Arch…) ne sont pas prises en charge.

## 🐧 Installation manuelle (autres distributions KDE)

L'installeur automatique (`install.sh`) est spécifique à Fedora, mais le projet lui-même ne l'est pas vraiment : les scripts et les menus contextuels reposent sur des standards KDE communs à toutes les distributions. Sur une autre distribution avec KDE Plasma (Mageia, openSUSE, Arch, etc.), une installation manuelle est tout à fait envisageable.

**Fedora lui-même a été testé en conditions réelles tout au long du développement, sur deux machines différentes équipées de Fedora 44 KDE.** Seule cette procédure d'installation *manuelle*, pour les *autres* distributions KDE, n'a pas été testée personnellement — fournie de bonne foi, à vérifier de votre côté.

### 1. Installer les outils nécessaires

Cherche ces noms dans le gestionnaire de paquets de votre distribution (les noms exacts des paquets varient d'une distribution à l'autre) :

| Fonctionnalité | Outils/bibliothèques nécessaires |
|---|---|
| Éditeur de PDF avancé | `qpdf`, `ghostscript`, `poppler-utils` (fournit `pdftoppm`/`pdfinfo`/`pdfimages`), PyQt6 pour Python 3, `python3-pymupdf` (PyMuPDF), `sane-backends` (SANE), ImageMagick, LibreOffice |
| Conversion Dolphin (image/PDF) | ImageMagick, `ghostscript`, `poppler-utils` |
| Impression virtuelle en PDF | `cups`, `cups-pdf`, `system-config-printer` |
| OCR (reconnaissance de texte PDF) | `ocrmypdf`, Tesseract OCR (+ paquet de langue française) |
| Conversion PDF → ODT | `poppler-utils` (détection de texte via `pdftotext`), LibreOffice ; `ocrmypdf` optionnel (PDF scannés) |
| Redimensionnement d'images | ImageMagick |
| Traitement vidéo/audio | `ffmpeg` |
| Empreintes de fichiers (checksum) | Aucun - outils système standards (`md5sum`/`sha256sum`) |
| Comparaison de dossiers | ImageMagick, PyQt6 pour Python 3, PyQtWebEngine |
| Formatage rapide | `parted`, `dosfstools`, `exfatprogs`, `e2fsprogs`, `ntfs-3g`, PyQt6 pour Python 3 |
| Nettoyer les noms de fichiers | Aucun - script bash natif |
| Détection de doublons | `fdupes`, `perl-Image-ExifTool` (exiftool), PyQt6 pour Python 3 |
| Renommage avancé | `perl-Image-ExifTool`, PyQt6 pour Python 3 |
| Planche contact photos | ImageMagick, `perl-Image-ExifTool`, PyQt6 pour Python 3 |
| Ouvrir dans KRename | `krename` |
| Synchronisation de dossiers | PyQt6 pour Python 3 |
| Droits d'accès d'un fichier (administrateur) | PyQt6 pour Python 3, `polkit` (pkexec ; paquet `pkexec` sous Debian/Ubuntu) |
| Extraire et graver un CD audio | PyQt6 pour Python 3, `cdparanoia`, `ffmpeg`, `eject`, `cdrdao` |
| Chiffrement GnuPG | PyQt6 pour Python 3, `gnupg2` (`gnupg` sous Debian), `pinentry-qt` (`pinentry-qt5` ou `-qt6` sous Mageia), `tar`, `kleopatra` (facultatif : ignoré si la distribution ne le propose pas) |

### 2. Copier les scripts

```bash
mkdir -p ~/scripts/dolphin
cp scripts/*.py scripts/*.sh ~/scripts/dolphin/
chmod +x ~/scripts/dolphin/*
```

### 3. Créer les entrées de menu

Ce mécanisme est un standard KDE (pas propre à Fedora), identique sur toutes les distributions. Chaque fonctionnalité a besoin d'un fichier `.desktop` dans `~/.local/share/kio/servicemenus/`. Exemple pour l'Éditeur de PDF avancé (`pdf-page-picker.desktop`) :

```ini
[Desktop Entry]
Type=Service
ServiceTypes=KonqPopupMenu/Plugin
MimeType=application/pdf;
X-KDE-Priority=TopLevel
X-KDE-MinNumberOfUrls=1
X-KDE-MaxNumberOfUrls=1
Actions=pdfPagePicker

[Desktop Action pdfPagePicker]
Name=PDF : Éditeur avancé...
Icon=application-pdf
Exec=/home/<votre-nom-utilisateur>/scripts/dolphin/pdf_page_picker.py %f
```

Adapte `MimeType=` selon le type de fichier ciblé par la fonctionnalité, `Exec=` selon le vrai script correspondant, et le chemin de votre dossier utilisateur.

### 4. Recharger le cache KDE

```bash
kbuildsycoca6 --noincremental   # KDE Plasma 6
# ou
kbuildsycoca5 --noincremental   # KDE Plasma 5
killall dolphin
```

## 🙌 Crédits

Projet conçu, dirigé et testé en conditions réelles par **Joffrey** — l'idée, les fonctionnalités, les choix, et l'ensemble des tests (sur ses propres machines Fedora) sont son travail. Le code a été écrit avec l'assistance de **Claude** (Anthropic).

## 📄 Licence

Copyright © 2026 Joffrey.

Ce programme est un logiciel libre : vous pouvez le redistribuer et/ou le modifier selon les termes de la **licence publique générale GNU, version 3** (GPL-3.0), publiée par la Free Software Foundation. Il est distribué dans l'espoir qu'il soit utile, mais **sans aucune garantie**. Voir le fichier [`LICENSE`](LICENSE).
