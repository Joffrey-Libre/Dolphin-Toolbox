# Éditeur de PDF avancé

**[🇬🇧 English version](README.en.md)**

Un éditeur de PDF complet **en un seul fichier** (AppImage), pour toutes les distributions Linux récentes et tous les bureaux (GNOME, Cinnamon, Xfce, KDE…). Rien à installer pour l'éditeur lui-même : vous le téléchargez, vous le lancez. Il existe aussi en **paquets .deb et .rpm**, pour l'installer comme un logiciel ordinaire.

Sous KDE Plasma, la **[Boîte à outils Dolphin](https://github.com/Joffrey-Libre/Dolphin-Toolbox)** intègre le même éditeur au clic droit de Dolphin et ajoute d'autres outils.

## Ce qu'il sait faire

Organiser, nettoyer, annoter, remplir et protéger vos PDF dans une seule fenêtre : miniatures et réordonnancement des pages, import de PDF, d'images et de documents, numérisation au scanner, fusion recto/verso, filtres et redressement des scans, rognage, gomme, surlignage, stylo, texte, signature, tampon, correction de texte, masquage, numérotation des pages, compression, protection par mot de passe, impression, conversion en ODT, reconnaissance de texte (OCR) en français, en anglais et en une quarantaine d'autres langues.

![Un formulaire Cerfa rempli dans l'éditeur (valeurs fictives)](screenshots/formulaire-cerfa.png)

Le détail, illustré, est dans le **mode d'emploi** (PDF, français et anglais), inclus dans l'AppImage et disponible avec chaque version.

## Télécharger et lancer

1. Téléchargez le fichier `Editeur-PDF-avance-X.Y.Z-x86_64.AppImage` depuis la [page des versions](../../releases), avec son fichier `.sha256`.
2. Vérifiez-le (facultatif, recommandé), dans le dossier du téléchargement :
   ```
   sha256sum -c Editeur-PDF-avance-X.Y.Z-x86_64.AppImage.sha256
   ```
3. Rendez-le exécutable : clic droit → Propriétés → Permissions → « Autoriser l'exécution » (sous Linux Mint : « Autoriser l'exécution du fichier comme un programme »), ou :
   ```
   chmod +x Editeur-PDF-avance-X.Y.Z-x86_64.AppImage
   ```
4. Double-cliquez dessus, ou lancez-le dans un terminal.

Mise à jour : une fois par jour au plus, l'éditeur regarde sur GitHub si une version plus récente existe et l'annonce par un bandeau ; le bouton **Télécharger** récupère le nouveau fichier dans le dossier de votre choix en vérifiant son empreinte, et vous remplacez ensuite l'ancien fichier vous-même. Rien n'est téléchargé sans votre clic, et la vérification se désactive dans « À propos » (F1). Ce système n'existe qu'à partir de la 0.1.14 : avant, téléchargez la nouvelle version à la main.

## Paquets .deb et .rpm

Le même éditeur, au même contenu, existe en paquet : il s'installe dans le menu des applications et apparaît dans la logithèque. Téléchargez le paquet de votre distribution sur la [page des versions](../../releases), avec son fichier `.sha256`, puis double-cliquez dessus.

- **`.deb`** : Debian, Ubuntu, Linux Mint, Zorin OS… En ligne de commande :
  ```
  sudo apt install ./editeur-pdf-avance_X.Y.Z-1_amd64.deb
  ```
- **`.rpm`** : Fedora, Mageia, openSUSE… Sous Fedora, en ligne de commande :
  ```
  sudo dnf install ./editeur-pdf-avance-X.Y.Z-1.x86_64.rpm
  ```
  Sous Mageia, avec urpmi, l'outil de la distribution (mot de passe root demandé) :
  ```
  su -c "urpmi ./editeur-pdf-avance-X.Y.Z-1.x86_64.rpm"
  ```
  Sous openSUSE :
  ```
  sudo zypper install --allow-unsigned-rpm ./editeur-pdf-avance-X.Y.Z-1.x86_64.rpm
  ```

Mise à jour : l'éditeur annonce les nouvelles versions et ouvre leur page ; installez le nouveau paquet par-dessus l'ancien. Désinstallation : avec la logithèque, ou `sudo apt remove editeur-pdf-avance` / `sudo dnf remove editeur-pdf-avance` (sous Mageia : `su -c "urpme editeur-pdf-avance"`). Les paquets ne sont pas signés (il n'y a pas de dépôt) : vérifiez leur empreinte comme pour l'AppImage.

Testés par l'auteur : `.deb` sur Debian 13, Kubuntu 26.04 et Linux Mint 22.3 ; `.rpm` sur Fedora 45, Mageia 10 et openSUSE Leap 16.1.

Ces paquets reprennent tel quel le contenu de l'AppImage testée : l'éditeur et ses propres composants (Python, Qt, Tesseract, Ghostscript…) sont installés ensemble dans `/opt/editeur-pdf-avance`. C'est ce qui permet un seul paquet pour toutes les distributions, mais ces composants ne profitent pas des mises à jour de votre distribution : ils sont mis à jour à chaque nouvelle version de l'éditeur. Ce ne sont donc pas des paquets construits selon les règles des dépôts officiels.

## Premier lancement

Un assistant détecte ce que votre ordinateur possède déjà (LibreOffice, scanner SANE, impression CUPS, langues de reconnaissance de texte) et ne propose d'ajouter que ce qui manque, depuis les dépôts officiels de votre distribution. C'est **facultatif** et cela demande **votre mot de passe administrateur**, demandé par le système lui-même (polkit). Le bouton **Désinstaller…** retire ensuite les composants ajoutés et/ou l'éditeur, avec un journal lisible. Vos documents ne sont jamais touchés.

## Configuration minimale et distributions

Il faut un ordinateur de 2011 environ ou plus récent : processeur 64 bits (Intel ou AMD) avec les instructions SSE4.2. Certains processeurs AMD de 2011 et 2012 ne les ont pas. Si l'ordinateur ou la distribution est trop ancien, un message l'explique au lancement.

L'éditeur (AppImage, .deb et .rpm) demande une distribution récente (bibliothèque système glibc 2.38 ou plus) : Ubuntu 24.04 et dérivées (Linux Mint 22, Zorin OS, Kubuntu…), Debian 13, Fedora 39 ou plus, openSUSE Leap 16, Mageia 10, Arch Linux et Manjaro. Il ne démarre pas sur les systèmes plus anciens (Debian 12, Ubuntu 22.04, Linux Mint 21…).

AppImage testée par l'auteur sur Fedora 44, Debian 13, Kubuntu 26.04, Mageia 10, Manjaro, openSUSE Leap 16.1, Linux Mint 22.3 et Zorin OS 18 ; par des utilisateurs sur Linux Mint 23, LMDE 7 et openSUSE Tumbleweed. L'installation automatique des composants fonctionne sur les familles Fedora, Debian/Ubuntu, Mageia, openSUSE et Arch, avec un bouton pour copier la commande si vous préférez l'installer vous-même. Sur les systèmes en lecture seule (Fedora Silverblue ou Kinoite, openSUSE MicroOS), l'assistant affiche la commande adaptée à copier ; ailleurs, la liste à installer vous-même.

## Et Windows ?

Une version Windows officielle de l'éditeur est prévue. J'ai d'abord voulu une version Linux stable et complète, comme prévu depuis le début. Le travail sur Windows a maintenant commencé, en parallèle des versions Linux. Il demandera du temps, et aucune date n'est fixée : elle ne sortira que lorsque toutes les fonctions marcheront aussi bien que sous Linux.

## Ce qui n'est pas inclus

- L'**assistant IA** (réservé à la Boîte à outils complète).
- Le **menu clic droit de Dolphin** : c'est le rôle de la Boîte à outils Dolphin.

## Sécurité

L'éditeur n'exécute jamais les scripts contenus dans un PDF et retire à l'enregistrement les actions automatiques dangereuses (lancer un programme, script à l'ouverture…). Voir [`SECURITY.md`](SECURITY.md). Pour signaler un problème de sécurité, utilisez l'onglet **Security** du dépôt.

## Construire l'AppImage soi-même

Voir [`construire_appimage.md`](construire_appimage.md) et le script `construire_appimage.py`. Les tests automatiques sont dans `tests/auto` (`bash tests/auto/run_all.sh`).

## Versions officielles

Les versions officielles de l'Éditeur de PDF avancé sont publiées uniquement sur cette page. Le logiciel est libre : vous pouvez le modifier et le partager selon la licence GPL 3. Si vous diffusez une version modifiée, merci d'indiquer clairement qu'elle n'est pas officielle et de citer le projet d'origine.

## Licence

Copyright © 2026 Joffrey Debail.

Ce programme est un logiciel libre : vous pouvez le redistribuer et/ou le modifier selon les termes de la **licence publique générale GNU, version 3** (GPL-3.0), publiée par la Free Software Foundation. Il est distribué dans l'espoir qu'il soit utile, mais **sans aucune garantie**. Voir [`LICENSE`](LICENSE).

Les composants libres d'autres auteurs embarqués dans l'AppImage, leurs licences et l'endroit où trouver leurs sources sont listés dans [`LICENCES-ET-SOURCES.md`](LICENCES-ET-SOURCES.md).
