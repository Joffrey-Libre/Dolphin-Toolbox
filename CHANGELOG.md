# Historique des versions

Numérotation : MAJEUR.MINEUR.CORRECTIF (0.x = version de test avant la 1.0).

## 0.13.244

- Visionneuse : toutes les pages en une rangée, à ouvrir ou à cocher d'un clic.
- Ouvrir une page ne la décoche plus (Ctrl + clic pour cocher).
- « Corriger le texte » : police mieux reconnue, plusieurs corrections sur une ligne.
- Pièces d'identité : couleurs gardées, recto/verso sur une feuille A4.
- Formulaire : peut être enregistré seul.
- Masquage plus sûr, tampons plus nets.
- Numéros de page : les anciens peuvent être retirés.
- Viewer: all the pages in one row, to open or tick with a click.
- Opening a page no longer unticks it (Ctrl + click to tick).
- “Fix the text”: better font matching, several corrections on one line.
- Identity cards: colours kept, front/back on an A4 sheet.
- Form: can be saved on its own.
- Safer hiding, sharper stamps.
- Page numbers: the old ones can be removed.

## 0.13.241

- Sécurité : mises à jour mieux contrôlées.
- « Nettoyer et rogner » : les dessins et mots collés au bord ne sont plus effacés, aperçu plus clair.
- Photos : la netteté des documents n'est plus cochée d'office.
- « Ordre final » à gauche ou à droite, au choix.
- Visionneuse : redressement plus rapide.
- Fenêtres adaptées aux petits écrans, avec réduire et agrandir partout.
- Bouton ♥ pour soutenir le projet.
- Security: updates are checked more closely.
- “Clean and trim”: drawings and words touching the edge are no longer erased, clearer preview.
- Photos: document sharpness is no longer ticked by default.
- “Final order” on the left or on the right, as you prefer.
- Viewer: faster straightening.
- Windows adapt to small screens, with minimise and maximise everywhere.
- ♥ button to support the project.

## 0.13.237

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

## 0.13.234

- Mises à jour : recherche une fois par jour, et barre de progression pendant le téléchargement.
- Mageia : les paquets s'installent avec urpmi, l'outil de la distribution.
- Updates: checked once a day, and a progress bar during the download.
- Mageia: packages are installed with urpmi, the distribution's own tool.

## 0.13.232

- Éditeur : boutons plus clairs (« Fermer le document » remplace « Nouveau », « Ajouter des pages », « Quitter »).
- Éditeur : après une mise à jour, une petite fenêtre présente ce qui change.
- Editor: clearer buttons ("Close document" replaces "New", "Add pages", "Quit").
- Editor: after an update, a small window presents what's new.

## 0.13.231

- Fenêtres : boutons Réduire et Agrandir sur tous les bureaux (Cinnamon, GNOME…).
- Conversion en ODT : corrige un plantage de LibreOffice sur certains systèmes.
- Corrige une erreur au démarrage quand une mise à jour est disponible.
- Windows: Minimise and Maximise buttons on every desktop (Cinnamon, GNOME…).
- ODT conversion: fixes a LibreOffice crash on some systems.
- Fixes an error at startup when an update is available.

## 0.13.230

- Paquets : l'éditeur apparaît dans Discover dès l'installation.
- Packages: the editor shows up in Discover right after installation.

## 0.13.229

- Paquets : fiche complète dans Discover.
- Packages: complete listing in Discover.

## 0.13.228

- Scan : le choix 200 ppp a sa description.
- Scanning: the 200 dpi choice has its description.

## 0.13.227

- Conversion en ODT : fonctionne avec LibreOffice installé en Flatpak, et une seule fenêtre de progression.
- Messages : le vouvoiement est utilisé partout.
- ODT conversion: works with LibreOffice installed as a Flatpak, and a single progress window.
- Messages: consistent polite wording everywhere.

## 0.13.226

- Éditeur : « Fermer le document » vide la grille sans fermer la fenêtre.
- Editor: "Close document" clears the grid without closing the window.

## 0.13.225

- Éditeur : bouton « Fermer le document » (Ctrl+W), pour fermer le document sans quitter l'éditeur.
- LibreOffice est maintenant reconnu quelle que soit la façon dont il est installé (site officiel, logithèque…).
- Visionneuse : Ctrl+P imprime la page affichée.
- Impression : les imprimantes installées sont toujours proposées.
- Mode d'emploi : la liste des raccourcis est de retour.
- Editor: "Close document" button (Ctrl+W), to close the document without quitting the editor.
- LibreOffice is now detected however it was installed (official website, software store…).
- Viewer: Ctrl+P prints the page shown.
- Printing: installed printers are always listed.
- User guide: the list of shortcuts is back.

## 0.13.219

- Éditeur : le curseur de lancement de KDE s'arrête dès que la fenêtre s'ouvre.
- Editor: KDE's launch cursor now stops as soon as the window opens.

## 0.13.218

- Code nettoyé et réorganisé : un seul code pour la Boîte à outils et l'AppImage.
- Formulaires : derniers textes traduits en anglais.
- Mode d'emploi et README : exemple d'un formulaire Cerfa rempli.
- Code cleaned up and reorganised: one single code base for the Dolphin Toolbox and the AppImage.
- Forms: last texts translated into English.
- User guide and README: example of a filled-in French Cerfa form.

## 0.13.215

- Formulaires repensés : champs en bleu clair, obligatoires signalés, compteur et « Champ vide suivant ».
- Fill-in forms redesigned: light-blue fields, required fields flagged, counter and "Next empty field".
- Sécurité renforcée : l'éditeur n'exécute jamais le JavaScript d'un PDF et retire les actions automatiques dangereuses ; calculs des formulaires et liens conservés.
- Stronger security: the editor never runs a PDF's JavaScript and removes dangerous automatic actions; form calculations and links are kept.
- Installeur expliqué dans le README (pourquoi pas un paquet, ce qu'il fait) ; message « paquets introuvables » traduit en anglais.
- Installer explained in the README (why not a package, what it does); "packages not found" message translated into English.
- Captures et mode d'emploi mis à jour.
- Screenshots and user guide updated.

## 0.13.214

- Finitions : la distance du numéro de page au bord et sa police se règlent, avec aperçu agrandi et loupe.
- Finishing: the page number's distance from the edge and its font can be adjusted, with a larger preview and a magnifier.
- Installation : un paquet introuvable dans les sources de logiciels n'arrête plus tout ; le résumé indique ce qui manque.
- Installation: a package missing from your software sources no longer stops everything; the summary lists what is missing.
- Mode d'emploi, README et CHANGELOG mis à jour.
- User guide, README and CHANGELOG updated.

## 0.13.211

- Mode d'emploi mis à jour ; message plus clair au numérisage recto-verso quand il manque un seul verso.
- User guide updated; clearer message when scanning double-sided pages with one back side missing.
- Installation : le terminal indique qu'une fenêtre attend une réponse.
- Installation: the terminal tells you when a window is waiting for an answer.
- Mise à jour : l'empreinte de contrôle est désormais obligatoire.
- Update: the checksum is now mandatory.
- Les fichiers devenus inutiles d'une ancienne version sont retirés.
- Files no longer needed from an older version are removed.

## 0.13.210

- Autorisation du système : Annuler fonctionne pendant l'attente ; boutons « Réessayer » et « Saisir le mot de passe ici » si la fenêtre n'apparaît pas.
- System authorisation: Cancel works while waiting; "Try again" and "Enter the password here" buttons if the window does not appear.

## 0.13.209

- Désinstallation : l'écran de fin s'affiche enfin à coup sûr ; boutons « Tout sélectionner / Tout désélectionner » pour les paquets.
- Uninstall: the final screen now always appears; "Select all / Deselect all" buttons for packages.

## 0.13.208

- Page GitHub : chapitre de l'éditeur de PDF réorganisé par thèmes, plus lisible.
- GitHub page: PDF editor chapter reorganised by theme, easier to read.

## 0.13.207

- Menu clic droit : « Droits d'accès (administrateur) » traduit en anglais.
- Right-click menu: "Permissions (administrator)" translated into English.

## 0.13.206

- Debian : page d'information si « pkexec » manque, avec la commande à copier. L'installation peut continuer avec le mot de passe saisi.
- Debian: information page when "pkexec" is missing, with the command to copy. The installation can continue with the typed password.
- Documentation Debian 13 ajoutée.
- Debian 13 documentation added.

## 0.13.205

- Mise à jour vérifiée par une empreinte de contrôle (SHA-256).
- Update checked against a checksum (SHA-256).
- Journaux temporaires créés de façon plus sûre.
- Temporary logs created more safely.
- Fenêtre d'autorisation du système : textes traduits en anglais.
- System authorization window: texts translated into English.
- Fichier SECURITY.md : ce que fait le logiciel avec les droits administrateur et sur le réseau.
- SECURITY.md file: what the software does with administrator rights and on the network.

## 0.13.204

- Mise à jour vérifiée par une empreinte de contrôle (SHA-256).
- Update checked against a checksum (SHA-256).
- Journaux temporaires créés de façon plus sûre.
- Temporary logs created more safely.
- Fenêtre d'autorisation du système : textes traduits en anglais.
- System authorization window: texts translated into English.

## 0.13.203

- Droits d'administrateur demandés par la fenêtre d'authentification du système : le logiciel ne manipule plus votre mot de passe.
- Administrator rights are requested through your system's authentication window: the software no longer handles your password.
- Signatures et images : rotation libre avec une poignée ronde.
- Signatures and images: free rotation with a round handle.

## 0.13.202

- Mise à jour : la langue déjà choisie est reprise automatiquement, sans question.
- Update: the language you already chose is kept automatically, no question asked.

## 0.13.201

- Bandeau de mise à jour en jaune, lisible avec tous les thèmes.
- Update banner in yellow, readable with every theme.
- Rapport de problème toujours complet (plus de cases à cocher), avec le contenu visible avant l'envoi et les noms de vos fichiers masqués.
- Problem report always complete (no more tick boxes), with its contents visible before sending and your file names hidden.

## 0.13.200

- Rapport de problème : le lieu de l'erreur est indiqué en tête, avec les trois dernières erreurs.
- Problem report: the location of the error comes first, with the last three errors.

## 0.13.199

- Assistant IA : résumés, réponses et avis rédigés en anglais quand le logiciel est en anglais.
- AI assistant: summaries, answers and opinions are written in English when the software is in English.
- Anglais : messages de confirmation et d'erreur traduits ; la fenêtre de traduction IA se ferme sans erreur.
- English: confirmation and error messages translated; the AI translation window closes without error.

## 0.13.198

- Mode d'emploi : nouvelle version anglaise, dans le même PDF (liens Français / English sur la première page).

## 0.13.197

- Mises à jour : un bandeau en haut de l'éditeur annonce la nouvelle version (« Mettre à jour » ou « Plus tard »). Il revient après une semaine si la mise à jour n'est pas faite.

## 0.13.196

- Barre des tâches : l'éditeur a de nouveau sa propre icône (il n'est plus regroupé avec d'autres fenêtres Python).

## 0.13.195

- « Nettoyer et rogner » : nouvelle case « Effacer les bandes du scan » (la taille de la page ne change pas), séparée de « Rogner les bords du scan ».

## 0.13.192

- « Enregistrer plus de détails » : correction d'une erreur inutile, et le rapport indique maintenant les dernières actions et l'état de la fenêtre ; les noms de dossiers personnels sont masqués dans les rapports.

## 0.13.191

- Mode d'emploi mis à jour (captures d'écran refaites).

## 0.13.190

- Mise à jour : l'éditeur ouvert au moment de la mise à jour se ferme maintenant réellement (il restait affiché, et « Relancer l'éditeur » en ouvrait un second à côté).
- Mise à jour simple : le mot de passe administrateur n'est plus demandé à tort quand un paquet est déjà fourni sous un autre nom ; le paquet réellement manquant est noté dans le journal.
- Les nouveautés affichées avant la mise à jour suivent la langue de l'interface (la page de publication contient le texte français, puis l'anglais).
- Signalement : seules les erreurs des 14 derniers jours sont jointes (les vieilles erreurs d'anciennes versions n'encombrent plus le rapport), et le texte du message n'est plus coupé au milieu d'une ligne.
- Journal d'installation : l'en-tête indique maintenant la version de l'installeur (au lieu d'un titre) et n'affiche plus un « Système : · ? » vide.

## 0.13.189

- Mise à jour simplifiée : après votre accord, une petite fenêtre « Mise à jour en cours » remplace uniquement les fonctions déjà installées, sans assistant ni choix à refaire. Le mot de passe administrateur n'est demandé que si la nouvelle version a besoin d'un composant absent. L'imprimante virtuelle et l'assistant IA ne sont pas touchés. À la fin : « Relancer l'éditeur » ou « Plus tard ».
- La mise à jour télécharge maintenant la version annoncée (et non plus la branche de développement), et la fenêtre de proposition affiche les nouveautés de cette version.
- Nouveau test automatique de la mise à jour (`t_maj_simple.py`).

## 0.13.188

- Signalement de problème : le rapport est beaucoup plus complet pour comprendre un souci à distance. Il ajoute le matériel détecté (mémoire, carte graphique, lecteur de disques), la liste des fonctions de clic droit installées, davantage de versions de composants (SANE, xorriso, GnuPG, KRename) et, dans le corps du message, la fin des journaux (erreurs de l'éditeur, arrêt brutal, dernière installation).
- Le corps du message peut maintenant contenir jusqu'à 6 000 caractères (au lieu de 1 500) ; le rapport complet reste dans le fichier zip. Les chemins personnels et le nom d'utilisateur restent masqués.
- Images du dépôt (dossier screenshots) et du mode d'emploi rafraîchies : la fenêtre « À propos » affichait encore une très ancienne version.

## 0.13.187

- Préparation de la publication : adresse du dépôt GitHub renseignée (recherche de mise à jour et signalements), nom « Dolphin Toolbox » pour le dépôt.
- Dons volontairement désactivés pour la première publication : la liste de liens est vide, donc le cœur ♥, la page « Soutenir » de l'installeur et le chapitre correspondant du mode d'emploi n'apparaissent pas. Ils reviendront dans une version ultérieure.
- README : titres « Boîte à outils Dolphin » (français) et « Dolphin Toolbox » (anglais), plus de mention limitée à Fedora ; adresse de clonage mise à jour.
- Le test de recherche de mise à jour n'interroge plus jamais GitHub.

## 0.13.186

- Anglais : le titre et les boutons des boîtes de message (« Fermer sans enregistrer ? », « Oui, fermer », « Non, continuer »), ainsi que le texte et le titre de la fenêtre d'attente pendant la recherche de la police, étaient restés en français ; ils sont traduits.

## 0.13.185

- Test du signalement mis à jour pour le nouveau message d'aide (aucun changement de comportement).

## 0.13.184

- « Corriger le texte » : le filtre des polices estimées écarte maintenant aussi les polices d'écritures éthiopienne, nüshu, ouïghoure, etc., y compris dans la liste des polices proches (constaté sous Debian 13). Les mentions « Autres proches », « Proche » et « Avant : » sont traduites.
- Rapport de signalement : le journal d'installation n'affiche plus les échanges internes de l'assistant, les lignes de mise à jour de la liste de paquets, ni la liste des paquets déjà à jour (remplacée par un nombre) ; les titres des informations jointes sont traduits à l'écran ; le message indique le minimum de 10 caractères pour la description.
- Sous Debian, l'entrée « Ouvrir dans KRename » n'est plus créée quand le paquet KRename ajoute déjà « Renommer avec KRename » au clic droit.
- Raccourci Bureau : Plasma le relit après la traduction, il apparaît donc tout de suite dans la bonne langue.

## 0.13.183

- Polices estimées (« Corriger le texte ») : seules les polices à écriture latine sont comparées ; les polices faites pour l'hébreu, l'arabe, le tamoul, etc. et leurs variantes (« ExtLt », « SemCond », « Alts ») sont écartées, et les familles courantes (Noto Sans, Liberation, DejaVu, Carlito…) sont préférées à qualité égale. Constaté sous Mageia 10.
- Rapport de signalement : le journal d'installation joint est nettoyé (barres de progression répétées de dnf et d'apt, lignes de scriptlets) ; il garde les erreurs et la conclusion. Valable pour toutes les distributions.
- Planche contact : le menu n'apparaît plus que sur les dossiers et les images (il s'affichait sur un PDF).
- Le journal d'installation et le fichier README portent le nom « Boîte à outils Dolphin » au lieu de l'ancien nom.
- Installeur en anglais : les raisons d'indisponibilité détectées (mémoire insuffisante pour l'assistant IA, carte graphique, place disque, absence de lecteur de CD) sont traduites.
- Avertissement Mageia et mode d'emploi : précisent ce qui manque (ocrmypdf, PyMuPDF, ffmpeg via Tainted) et ce qui fonctionne quand même (OCR de l'éditeur avec Tesseract).

## 0.13.182

- Nettoyage avant publication : une mention d'un ancien outil retirée du journal des modifications, un vrai scan utilisé comme image de test remplacé par une page fictive créée dans le test lui-même, et un fichier d'image créé par erreur supprimé.
- Le nom « Boîte à outils Dolphin » remplace une ancienne appellation dans la fenêtre « À propos » et l'aide des raccourcis.
- Mode d'emploi : toutes les captures refaites avec l'interface actuelle (pages fictives), nouveau chapitre « Langue, mises à jour et assistance » (choix de la langue, recherche de mise à jour, signalement d'un problème, soutien facultatif), une durée chiffrée retirée.
- Nouveau script docs/prendre_captures_divers.py pour ces captures.

## 0.13.181

- Import devenu inutile retiré dans la visionneuse (signalé par le test de propreté après le changement des tampons).

## 0.13.180

- **Tampons en anglais** : la liste des tampons suit la langue de l'éditeur, et le texte posé dans le PDF aussi (RECEIVED, PAID, PAID on…, SCANNED, SCANNED AND SENT on…, CERTIFIED TRUE COPY, TO BE RETURNED, today's date). Les dates sont écrites « 26 Nov 2026 » en anglais, pour éviter toute confusion jour/mois, et « 26/11/2026 » en français. Les tampons déjà posés dans un document ne changent pas. Test t_tampons_langue.

## 0.13.179

- Relecture des traductions : trois titres/messages anglais affichaient encore le nom français « Boîte à outils Dolphin » (éditeur de PDF avancé, message cdparanoia, titres CD) : ils disent maintenant « Dolphin Toolbox ».
- Catalogue anglais nettoyé : 21 entrées en double entre blocs retirées (le résultat est identique : 2222 textes, aucune traduction perdue).
- Code : imports inutilisés retirés dans les petits outils et signalement.py, variable inutile retirée du nettoyage de scans, import en double retiré dans l'impression.

## 0.13.178

- Éditeur : le bouton « Mise à jour disponible » n'est plus créé qu'au moment où une version plus récente existe, et le ♥ appelle une méthode de la fenêtre (rien de superflu à la fermeture).
- Test d'impression (t_lp2) : sortie directe en fin de test, comme le fait l'éditeur lui-même (l'arrêt normal de Python faisait parfois planter Qt à la fermeture).
- Audit du masquage : nouveau test (t_masquage_reel) qui masque des informations sur un PDF fictif, crée le PDF final et vérifie que le texte caché n'existe plus (texte extrait, octets du fichier, pdftotext), que les zones sont bien noires et que les pages non modifiées gardent leur texte. Résultat : le masquage est réel, rien à corriger.

## 0.13.177

- Adresse de signalement (dolphintoolbox@netc.fr) et lien de soutien (Liberapay) renseignés dans scripts/projet.py : le bouton « Envoyer par mail », le ♥ discret, le bouton dans « À propos » et la page de l'installeur apparaissent maintenant.
- Texte de soutien : une phrase sur le temps passé, sans insister.
- Reste à renseigner dans scripts/projet.py : DEPOT_GITHUB (recherche de mise à jour et page des signalements).

## 0.13.177

- Adresse de signalement (dolphintoolbox@netc.fr) et lien de soutien (Liberapay) renseignés dans scripts/projet.py : le bouton « Envoyer par mail », le ♥ discret, le bouton dans « À propos » et la page de l'installeur apparaissent maintenant.
- Texte de soutien : une phrase sur le temps passé, sans insister.
- Reste à renseigner dans scripts/projet.py : DEPOT_GITHUB (recherche de mise à jour et page des signalements).

## 0.13.176

- **Signaler un problème** (À propos) : rapport de diagnostic préparé avec l'accord de la personne. Aperçu de ce qui est joint, une case par élément, description obligatoire (boutons grisés avec une explication tant qu'elle manque), captures facultatives, mode « Enregistrer plus de détails ». Le rapport est enregistré en zip, puis la messagerie par défaut s'ouvre avec le message prêt et le fichier joint ; à défaut, le dossier s'ouvre. Rien n'est envoyé automatiquement, ni documents, ni mot de passe, ni nom d'utilisateur ; aucun serveur.
- Proposition de signalement après une erreur inattendue ou un arrêt brutal (une fois par session, désactivable).
- **Soutien facultatif** : petit ♥ discret dans la barre du bas de l'éditeur, bouton dans À propos, page dédiée avant le résumé de l'installation (jamais à la désinstallation). Affichés seulement si des liens sont configurés (scripts/projet.py). Aucune fonction n'en dépend.
- **Recherche de mise à jour** : au plus une fois par semaine (API publique de GitHub), bouton discret si une version plus récente existe, bouton manuel, désactivable. Oui = l'éditeur se ferme et l'installeur télécharge et installe la dernière version (réglages conservés).
- Textes anglais correspondants, tests (t_signalement), .github/FUNDING.yml.
- À renseigner dans scripts/projet.py : adresse de signalement, dépôt GitHub, liens de don.

## 0.13.175
- **Anglais : valeurs par défaut et boutons standard.** (1) Le nom proposé pour un nouveau document (« nouveau-document » → « new-document »), le nom de base du renommage avancé, le titre de la planche contact, et les valeurs par défaut des CD (« Unknown artist », « Audio CD », « Track 01 », « Various artists ») suivent la langue choisie. (2) Les boutons standard des boîtes Qt/KDE (« Annuler », « Oui », « Non »…) s'affichent en anglais même si le système est en français. (3) Régression corrigée : les longues info-bulles pouvaient repasser à moitié en français avec la 0.13.174 ; le test vérifie maintenant 30 info-bulles réelles.
- Reste en français par choix : les tampons (REÇU, PAYÉ…), qui s'impriment sur les documents.

## 0.13.174
- **Anglais : fin de l'installeur.** Noms des fonctions dans la liste de progression (« Virtual PDF printing » apparaissait à moitié traduit), messages restants (CUPS-PDF, SELinux, cache KDE, suppressions), **résumé final** complet (« Où la trouver » / « Où c'est installé », tableaux, journal, avertissements), et **entrées du menu clic droit de Dolphin, lanceurs et raccourci Bureau** écrits dans la langue choisie à l'installation (« Convert to PNG », « Find duplicates… »). Sous-titre de progression : la hauteur suit les textes plus longs (plus de chevauchement avec « Step 22 of 22 »).
- Traduction des textes HTML : les phrases à parties variables sont maintenant reconnues avant les morceaux isolés.

## 0.13.173
- **La croix de l'assistant fonctionne pendant l'installation / la désinstallation.** Fermer (croix, Échap, clic droit « Fermer » de l'icône) demande « Arrêter l'installation ? » ; si oui, l'installeur et la commande en cours sont arrêtés proprement, ce qui est déjà fait reste en place, et une boîte indique où est le journal. Plus de fenêtre impossible à fermer en cas de blocage.
- Les boîtes d'erreur de l'installeur (« Échec de l'étape », « Opération interrompue ») ferment d'abord l'assistant avant de s'afficher : elles ne peuvent plus rester cachées derrière lui. Tests : `t_installeur_arret`, `t_installeur_question`.

## 0.13.172
- **Correctif : installation figée sur « Starting… ».** La question « Assistant IA local » (Ollama déjà installé…) s'ouvrait dans une fenêtre kdialog séparée qui pouvait rester cachée derrière l'assistant ; l'installeur attendait sa réponse sans rien afficher (la croix de l'assistant, désactivée pendant l'installation, ne réagissait pas). La question s'affiche maintenant dans l'assistant lui-même, en fenêtre modale au premier plan (message `ASK` / `ANSWER`) ; kdialog reste utilisé seulement sans assistant. Texte traduit comme les autres. Test : `t_installeur_question`.

## 0.13.171
- **Anglais : fenêtres restantes de l'installeur.** (1) Les boîtes de l'imprimante virtuelle PDF (« Enregistrer le PDF », « Ce fichier existe déjà » avec ses trois boutons, « PDF enregistré », « Impression annulée ») suivent maintenant la langue choisie. (2) Les premières fenêtres de l'installeur (composants Qt, emplacement permanent), affichées avant le choix de la langue, suivent la langue mémorisée ou, à défaut, celle du système ; la traduction des boîtes kdialog est active dès le début et relit la langue à chaque fenêtre. Test : `t_traduction_en`.

## 0.13.170
- **Anglais : boîtes de dialogue de l'installeur** (confirmation « Assistant IA local », mots de passe administrateur, annulations, désinstallation, paquets système, erreurs, avertissements de plateforme, assistant indisponible) : elles passent par kdialog et restaient en français. Elles sont maintenant traduites d'après le catalogue (`scripts/i18n.py --kd`), y compris les parties variables (nom du modèle, étape en cours), et les boutons Oui/Non/Annuler de kdialog passent en anglais. Sans effet en français. Test : `t_traduction_en`.

## 0.13.169
- **Anglais : relecture des petits outils** (renommage, planche photos, doublons, droits, CD, chiffrement, synchronisation, formatage). Corrigés : « Ordre : » (planche photos), titres des fenêtres CD (« — Boîte à outils Dolphin »), phrases d'aide et ligne « Actuellement : propriétaire… » de la fenêtre des droits d'accès. Vérification automatique de tous les textes du code contre le catalogue : plus aucun texte français sans traduction (hors installeur kdialog, tampons, prompts IA).

## 0.13.168
- **Anglais : correctif de la 0.13.167.** Les longues info-bulles (Nettoyer et rogner, Fond et transparence, Finitions, Sécurité, Formulaire, E-mail, compression…) s'affichaient à moitié en français depuis la 0.13.167 : la nouvelle traduction des textes HTML passait avant celle des morceaux longs. Ordre rétabli (morceaux longs d'abord, puis texte entre balises). Relecture complète de l'éditeur et de la visionneuse : fenêtres, boutons, menus, onglets, info-bulles, 0 texte français restant. Test : `t_traduction_en`.

## 0.13.167
- **Anglais : assistant d'installation complet.** Étapes de la colonne de gauche (Welcome / Choice / Password…), boutons (Continue ›, Install ›, Next ›, Please wait…, Finish), titres et descriptions de toutes les fonctions, groupes, pastilles (« Qt ~25 MB », « Downloads ~10 GB »), messages de progression, résumé « What was installed / removed », titre de fenêtre : plus aucun texte français en mode anglais. Le filtre sait maintenant traduire un texte HTML précédé d'un symbole ou de `&nbsp;`.
- **Choix de la langue à chaque lancement de l'installeur** (temporaire, pour faciliter les essais ; à retirer une fois la traduction validée).
- Catalogue : 1 927 textes.

## 0.13.166
- **Anglais : boutons des boîtes de question** (« Nouveau document / Ouvrir un fichier existant… / Annuler » au lancement de l'éditeur) et titre « Éditeur de PDF avancé » restaient en français : ajoutés au filtre de traduction (boutons ajoutés à une boîte de message, libellés des boîtes de saisie et de fichiers). Test : `t_traduction_en`.

## 0.13.165
- **Version anglaise (première étape).** Toute l'interface de l'éditeur de PDF, de la visionneuse et des petits outils (renommage, doublons, droits, chiffrement, CD, planche contact, synchronisation, formatage…) existe maintenant en anglais : environ 1 800 textes (boutons, menus, info-bulles, messages, aides). Principe : le code reste en français et un filtre (`scripts/i18n.py`) remplace les textes affichés d'après le catalogue `scripts/i18n_en.py` ; un texte sans traduction reste en français, rien ne peut casser. Les listes déroulantes rendent toujours le texte d'origine au code (comparaisons intactes).
- **Choix de la langue** : fenêtre à drapeaux (Français / English) au premier lancement de l'installeur, mémorisée dans `~/.config/dolphin-scripts/langue.txt` ; liste « Langue » dans la barre d'état de l'éditeur (effet au prochain lancement). Variable `DOLPHIN_LANG=en` pour forcer.
- Pas encore en anglais : les textes produits par l'assistant IA (résumés, prompts), les tampons (REÇU, PAYÉ…), la liste des raccourcis clavier (PDF), le texte de l'installeur en mode kdialog, le Mode d'emploi. Ils restent en français, sans erreur.
- Outils : `tools/extraire_textes.py` (liste les textes à traduire), `tools/construire_catalogue.py` (assemble et vérifie le catalogue). Tests : `t_traduction_en`.
- Installeur : `i18n.py` et `i18n_en.py` sont copiés avec l'éditeur et les petits outils, et retirés à la désinstallation quand plus rien ne s'en sert.

## 0.13.164
- **Désinstallation vérifiée et complétée.** Audit de tout ce que le logiciel écrit sur le disque, comparé à ce que la désinstallation retire. Oublis corrigés : (1) les copies compilées Python (`__pycache__`) de l'éditeur de PDF restaient dans `~/scripts/dolphin` ; (2) le cache `~/.cache/dolphin-scripts` (dernière réponse de l'IA, journal d'erreurs de l'éditeur) n'était jamais effacé ; (3) les dossiers `~/scripts/dolphin` puis `~/scripts` restaient vides ; (4) tes réglages et données personnelles (`~/.config/dolphin-scripts` : signatures, profils d'impression et de scanner, thème, préférences, journaux) n'avaient aucune option de suppression.
- **Nouvelle ligne à la désinstallation : « Mes réglages et données personnelles »**, jamais cochée d'office : par défaut, signatures et profils sont conservés pour une réinstallation ; cochez-la seulement pour tout effacer.
- Volontairement conservés : la copie permanente de l'installeur (`~/Logiciels/dolphin-scripts`, indispensable pour réinstaller) et son journal ; la liste de suivi des paquets (`~/.local/share/dolphin-scripts`), qui permet de ne proposer que les paquets ajoutés par l'installeur. Test : `t_desinstallation_complete`.

## 0.13.163
- **Visionneuse : nouveau bouton « Fond et transparence »** (à côté de « Filtres et luminosité »). Sa fenêtre, qui reste à côté de la page, réunit le curseur **Transparence du papier** (déplacé depuis « Filtres et luminosité ») et la **Couleur du fond** : Conserver, Uniformiser (avec la liste « Couleur de la page » pour choisir la page modèle) ou Blanc, avec aperçu en direct, « Appliquer à toutes les pages » et « Réinitialiser ». Plus besoin de sortir de la visionneuse pour changer le fond. Test : `t_fond_visionneuse`.
- « Appliquer ces réglages à toutes les pages » (fenêtre Filtres et luminosité) transmet aussi la couleur du fond. Guide : nouvelle section « Fond et transparence » ; la capture « 31-filtres-transparence » n'est plus utilisée dans le texte (elle montre l'ancien emplacement du curseur) et est à refaire avec le Mode d'emploi.
- Tests : `t_couleur` mis à jour (clé et contenu du cache de l'aperçu, changés en 0.13.159 et 0.13.161) ; import inutilisé retiré de `pdf_scan_ui`. Suite complète : 139 réussis (dont `t_mask2`, plantage connu à la fermeture, repassé seul avec succès).

## 0.13.162
- **« Couleur du fond » : Blanc et Uniformiser aplatissent maintenant le fond point par point.** Jusqu'ici, ces choix ne corrigeaient que la teinte *moyenne* du papier : sur un scan au papier marbré (taches plus sombres ou teintées, bas de page), le fond « blanc » restait taché. Le papier est maintenant estimé en chaque point (sans les lettres ni le liseré clair du scanner, comme pour la transparence), puis la page est divisée par cette estimation : sur la page de test, l'écart de papier passe de 242-255 à 253-255. Un grand encadré de couleur n'est pas pris pour du papier (l'estimation ne descend pas sous 92 % du papier moyen). « Garder la couleur du papier » (Nettoyer et rogner) profite de la même correction. Test : `t_fond_papier` (papier marbré ; échoue sur la 0.13.161).
- Pas de case « Fond blanc » ajoutée à « Nettoyer et rogner » : « Netteté » blanchit déjà le papier (et « Garder la couleur du papier » le laisse coloré) ; pour blanchir **sans toucher au texte**, « Fond et transparence » > « Couleur du fond » > « Blanc » reste le bon outil.

## 0.13.161
- **« Nettoyer et rogner » : nouvelle case « Garder la couleur du papier »** (sous « Couleurs : choix automatique », décochée par défaut, grisée quand « Netteté » est décochée). La netteté blanchit le papier ; avec cette case, le texte devient net puis le papier retrouve sa teinte d'origine (feuille verte, jaune…). Sans elle, il fallait choisir entre un fond blanc net et un fond coloré sans netteté. Sans effet sur un papier blanc. Aperçu et traitement final donnent le même résultat. Test : `t_garder_couleur_papier`.

## 0.13.160
- **« Nettoyer les bords du scan » : le pied de page n'est plus coupé non plus sur l'aperçu réduit.** La 0.13.159 protégeait un numéro de page gris clair entre le gros trait du bas et le bord, mais sur l'aperçu de « Nettoyer et rogner » (page réduite à 700 px) un « Page 2 » minuscule ne couvre que 0,5 % de la largeur d'une ligne et passait encore sous le seuil : 52 lignes du bas (le trait et le numéro) étaient coupées, ce que montrait la bande grise de l'aperçu. Le numéro est maintenant reconnu dès qu'il s'étend sur au moins deux lignes (une poussière isolée ne compte pas). Test : `t_bords_numero_gris` (avec une vraie page réduite en fixture, `t_bords_numero_gris_page.png` ; échoue sur la 0.13.159).
- Les « bavures » autour d'un tableau, signalées en netteté sans couleur, n'ont pas pu être reproduites : ni sur le scan d'origine, ni après transparence ou uniformisation, ni sur une page déjà nettoyée. Rien n'a été modifié de ce côté ; à reprendre si le défaut revient (garder alors la page avant le traitement).

## 0.13.159
- **« Nettoyer les bords du scan » ne coupe plus un pied de page.** Sur un contrat dont le bas porte un gros trait noir et un numéro de page gris clair (« Page 7 »), la détection prenait le trait pour une bande du scanner et coupait le tout, numéro compris. Le numéro de page, plus clair que l'encre franche, n'était pas reconnu comme du contenu entre le trait et le bord. Il l'est maintenant (une ombre de bord, qui assombrit toute la largeur, ne compte toujours pas), et une vraie bande noire collée au bord est toujours retirée. Test : `t_bords_numero_gris` (échoue sur la 0.13.158).
- **Aperçu de « Nettoyer et rogner » plus fidèle** : « Après » est dessiné à la même échelle que « Avant » et à sa place dans la page ; ce qui est coupé apparaît en **bandes grises** sur les bords, de sorte qu'on voit tout de suite combien est rogné et de quel côté quand on change une marge. Avant, la page rognée était réagrandie pour remplir le cadre.
- **Couleur du fond** : le choix « Uniformiser sur une page » devient **« Uniformiser »**, avec la liste « couleur de la page : » à côté (grisée tant que « Uniformiser » n'est pas choisi).

## 0.13.158
- **Nouvelle option « Couleur du fond »** (fenêtre « Transparence et fond des pages ») : quand quelques feuilles d'un même scan n'ont pas la même teinte de papier (autre lot de feuilles, par exemple), trois choix : **Conserver** (couleur du papier non touchée, comme avant), **Uniformiser sur une page** (le papier de toutes les pages prend la couleur de la page « modèle » choisie dans la liste) et **Blanc** (fond blanc sur toutes les pages). La correction multiplie la couleur du papier, canal par canal : le texte, les logos et les encadrés colorés suivent et gardent leurs proportions. Mesuré sur le contrat vert dont les pages 7-8 étaient plus jaunes : papier (84, 91, 74) % ramené à celui de la page 1 à 1 niveau près ; en blanc, un très léger marbrage pâle peut subsister.
- **Nouveau bouton « Fond et transparence »** dans la barre d'outils de la grille : il ouvre cette fenêtre sur les **scans cochés** d'un PDF déjà ouvert (jusqu'ici, elle n'apparaissait qu'après un scan, avec la case « Vérifier la transparence après le scan »). Les pages numériques (vrai texte) sont laissées intactes ; « Restaurer » permet de revenir en arrière.
- La fenêtre s'appelle maintenant « Transparence et fond des pages ». Test : `t_fond_papier`.

## 0.13.157
- **Transparence du papier, halo sur papier coloré : réglage affiné.** La 0.13.156 corrigeait le halo mais assombrissait de 3 niveaux le papier sous un paragraphe dense sur papier blanc (le test `t_transparence_nuage` l'a signalé). Les rayons des deux ouvertures sont réajustés (3 avant la dilatation, 8 à l'échelle réduite) : papier blanc sous un paragraphe à 1 niveau du reste de la page (le test tolère 2), et sur papier vert, écart autour du texte réduit à 12 niveaux au pire (31 avant). Aucun autre changement.

## 0.13.156
- **Transparence du papier : fin du halo clair autour du texte sur papier coloré.** Sur un scan à papier vert (convention de stage), « Appliquer à toutes les pages » laissait autour de chaque ligne de texte, des cadres pointillés et des logos un fond presque blanc en dégradé, alors que l'aperçu semblait correct. Cause : le « liseré clair » que le scanner (ou le JPEG) laisse autour des lettres sombres était pris pour la couleur du papier, et le fond effacé reprenait ce blanc. L'estimation du papier retire maintenant ces liserés étroits (ouverture avant la dilatation, puis à l'échelle réduite) sans toucher aux larges plages de papier. Mesuré sur un scan simulé de papier vert : autour du texte, le fond passe de (253, 255, 245) à (205, 247, 196) pour un vert d'origine de (198, 245, 190) ; sur papier blanc, aucun nuage. Un léger éclaircissement peut subsister juste le long d'un trait fin très marqué (bord d'un cadre pointillé). Test : `t_transparence_halo_couleur` (échoue sur la 0.13.155, réussit ici).
- **Prêt pour GitHub** : fichier `LICENSE` (GPL-3.0) et mention dans les deux README, `.gitignore`, détails personnels retirés des tests et des textes d'exemple (nom d'utilisateur, ville).
- Non modifié volontairement (sans effet sur l'usage, à reprendre avec soin) : cinq fonctions de thème dupliquées entre `pdf_ui.py` et `outils_commun.py`, et des imports inutilisés dans plusieurs modules.

## 0.13.155
- **Couleurs fluo plus vives** : le jaune du surligneur devient un vrai jaune fluo (jaune pur, par défaut) ; vert, turquoise, bleu ciel, rose, orange et violet sont avivés dans le même esprit. Le texte reste lisible dessous. Les surlignages déjà posés gardent leur couleur.

## 0.13.154
- **Un seul Surligneur, deux formes, plus de couleurs fluo** : le « Surligneur rectangle » de la 0.13.153 est regroupé avec le Surligneur : une liste « Forme » dans le panneau propose **Rectangle** (par défaut : cliquez-glissez, un rectangle bien droit) ou **Trait à main levée** (Maj = trait droit). Avec l'outil Sélection, un surlignage change de forme par la même liste. Sept **couleurs fluo** (jaune, vert, turquoise, bleu ciel, rose, orange, violet) remplacent les couleurs habituelles pour cet outil ; le « + » reste pour une couleur libre. Test : `t_surligneur_rect`.

## 0.13.153
- **Surligneur rectangle** : nouvel outil dans l'onglet Annoter, à côté du Surligneur à main levée. Un clic-glissé pose un rectangle de couleur fluo bien droit (le texte dessous reste lisible) ; déplaçable et recolorable avec l'outil Sélection, annulable. Test : `t_surligneur_rect`.
- La suite complète lancée sur la 0.13.152 a été interrompue en cours de route (la machine de test s'est arrêtée) : la 0.13.153 la contient et sera vérifiée en entier.

## 0.13.152
- **Signature importée : petits points parasites retirés** (poussière du scan ou de la capture, points isolés autour d'une lettre). À l'import (ou au dessin) d'une signature, tout élément séparé plus petit que 1,2 % de l'encre totale est supprimé ; les traits de la signature, même un point sur un « i », restent. Pour une signature déjà enregistrée : la réimporter (Gérer les signatures > Importer une image). Test : `t_signature_taches`.

## 0.13.151
- **Copier une zone et la coller sur une autre page** : deux nouveaux boutons dans la barre de la visionneuse. « **Copier la zone** » : on trace un rectangle sur la page (un trait, un cadre, un tampon, une signature...) ; « **Coller** » (ou Ctrl+V) pose cette zone, comme une image, sur la page affichée, y compris dans un autre document ouvert, à la même taille que sur la page d'origine, déplaçable et redimensionnable par les poignées. La zone est aussi mise dans le presse-papiers du système.
- **Netteté : ombre grise autour des cases à cocher, du texte gras et des écritures** : la teinte des fonds, estimée sans les lettres, gardait l'ombre floue des gros traits (cases, gras, signatures) et la ramenait en gris clair derrière eux. Les gros traits sont maintenant tous retirés de cette estimation. Mesuré sur un scan réel : la zone des cases est plus blanche, l'encre est inchangée. Le test automatique ajouté (`t_nettete_halo`) ne reproduit pas ce halo (il réussit aussi sur la 0.13.150) : il garde seulement le papier blanc et le texte noir.
- Nouveaux tests : `t_copier_zone`, `t_nettete_halo`.

## 0.13.150
- **Impression virtuelle en PDF** : le fichier n'apparaît plus dans le dossier PDF avant la boîte « Enregistrer le PDF ». L'imprimante l'écrivait directement dans le dossier PDF puis la boîte proposait ce même fichier : on le voyait « déjà enregistré », et choisir ce nom déclenchait l'alerte « Ce fichier existe déjà » sur lui-même. Le PDF est maintenant mis de côté (caché) le temps de choisir où l'enregistrer ; si on annule, rien ne reste. Il faut **réinstaller** (install.sh) pour mettre à jour le script de l'imprimante.

## 0.13.149
- Nettoyage du code (import devenu inutile après la 0.13.147), signalé par le test `t_imports_propres`. Aucun changement pour l'utilisateur.

## 0.13.148
- Rectification du texte de la 0.13.147 : l'arrêt propre du fil de préparation des pages ne corrige PAS le plantage aléatoire à la fermeture vu dans le test `t_mask` (une fois sur dix environ, après la fin du test, dans le code de Qt, sans lien trouvé avec nos fonctions). Ce plantage de fin de test existait déjà avant (t_lp3) ; le vrai programme s'arrête par un chemin à part. L'arrêt propre du fil reste, par prudence.

## 0.13.147
- Arrêt du programme : le fil qui prépare les pages en arrière-plan est arrêté puis attendu avant la fermeture.

## 0.13.146
- **Annuler après un texte posé puis un autre outil** (Gommer, Rogner, Copier le texte, Pivoter...) : passer à cet outil fige le texte dans la page, et le premier Ctrl+Z ne faisait que défaire cette fusion — rien ne bougeait à l'écran, ce qui donnait l'impression qu'Annuler ne marchait plus. Cette étape invisible est maintenant sautée : un seul Ctrl+Z retire le texte.

## 0.13.145
- **Annuler (Ctrl+Z) après avoir fermé puis rouvert la visionneuse** : ce qui avait été posé sur la page (texte, image, gomme...) était figé dans la page sans retour possible, et Annuler restait grisé. L'historique est désormais gardé par la fenêtre principale : en rouvrant la page, les textes et images posés juste avant sont de nouveau modifiables et Annuler marche (dans la limite de mémoire habituelle). « Quitter sans enregistrer » ne garde rien.

## 0.13.144
- Image insérée : **8 poignées** (4 coins + milieu des 4 côtés) quand elle est sélectionnée (outil Sélection). Les coins agrandissent en gardant les proportions, les côtés étirent dans un seul sens ; le côté opposé reste en place ; Ctrl+Z défait chaque geste.
- Bouton Insérer : l'image se pose vraiment au centre de la page visible (elle partait sur le côté) et à une taille de départ plus lisible (environ 40 % de la largeur de la page).

## 0.13.143
- Préparation des pages en arrière-plan : arrêtée proprement à la fermeture du programme (plus de fichier qui s'écrit dans le dossier temporaire pendant son nettoyage).

## 0.13.142
- Bouton **Insérer** dans la barre du haut de la visionneuse : choisit une image, la pose au milieu de la page visible, déjà sélectionnée (déplacement à la souris, taille avec le curseur Taille). Son info-bulle donne les formats acceptés (PNG, JPG, BMP, WebP, GIF, TIFF selon l'installation).

## 0.13.141
- Préparation des pages en arrière-plan : démarre plus vite (0,3 s après l'affichage de la grille) et, si on clique sur une vignette pendant que sa page se prépare, la visionneuse attend ce rendu au lieu de le refaire.

## 0.13.140
- Gomme plus rapide (rendu identique pixel pour pixel) : lecture des couleurs autour de la zone d'un seul bloc au lieu de pixel par pixel, et fondu des bords calculé seulement là où il agit. Gommage d'une zone sur une page A4 scannée : de ~0,5 s à ~0,12 s ; fondu : environ 30 % plus rapide.

## 0.13.139
- Première ouverture d'une page dans la visionneuse : le rendu haute résolution des pages PDF est préparé en arrière-plan (priorité basse) dès qu'elles sont affichées dans la grille ; au clic sur la vignette la visionneuse s'ouvre tout de suite.

## 0.13.138
- Test automatique du fondu de la gomme corrigé (il mesurait mal le bord ondulé depuis la 0.13.132). Aucun changement pour l'utilisateur.

## 0.13.137
- Réouverture d'une page dans la visionneuse : le rendu haute résolution déjà fait est réutilisé au lieu d'être recalculé (~3 s gagnées sur un scan à chaque ouverture).

## 0.13.136
- Mesure de lenteur à la demande : si le fichier `~/.cache/boite-a-outils/PROFIL` existe, chaque ouverture de la visionneuse enregistre dans `profil.txt` (même dossier) où passe le temps. Sert à trouver la cause d'une ouverture lente.

## 0.13.135
- Mémoire : l'historique d'annulation est limité par une réserve de mémoire (au plus ~1,2 Go, moins si le PC en manque), pas seulement par le nombre de pas. Une page scannée en haute résolution pèse très lourd : douze copies pouvaient saturer la mémoire et ralentir la visionneuse et la gomme.

## 0.13.134
- **Taille de la police** réglable après coup : double-clic sur un texte posé → case « Taille de la police » avec aperçu immédiat sur la page.
- Gommer une zone qui recouvre des textes posés : Ctrl+Z revient maintenant **d'un seul pas** à l'état d'avant (textes modifiables à nouveau), au lieu de deux pas dont le premier semblait ne rien faire.

## 0.13.133
- Nouvel outil **Image** (onglet Texte) : insère un croquis ou une photo (PNG, JPG) dans la page, ex. le schéma d'un constat. On choisit le fichier, on clique où le poser ; il se déplace avec Sélection et se redimensionne avec le curseur Taille (proportions conservées). Case « Fond blanc transparent » pour un dessin sans cadre blanc.
- Clic droit dans les zones de saisie de texte (Texte à écrire, Modifier le texte) : **Corriger avec Antidote** (copie le texte, ouvre Antidote local s'il est trouvé, sinon Antidote Web).

## 0.13.132
- **Gomme : fond et grain plus sûrs près d'une ligne de pointillés, d'un filet ou de texte.** Les rangées de pixels qui forment un trait le long de la zone (pointillés « Lieu : ….. », filet) ne servent plus à calculer le fond ; le grain du papier n'est recopié que depuis un morceau sans la moindre trace d'encre et ses écarts sont plafonnés (jamais un trait ni une tache). Test ajouté dans `t_gomme_cadre.py`.

## 0.13.131
- **Gomme : plus de bavures près des cadres et des lignes.** Une zone collée à un trait de cadre (formulaire, constat, cases) pouvait être remplie de gris ou d'encre au lieu de la couleur du papier : le côté touchant le trait faussait le calcul du fond. Les côtés sombres sont maintenant écartés ; le fond reprend la couleur du papier (nouveau test `t_gomme_cadre.py`).
- **Gomme : plus rapide.** Calcul du fond de la zone et du fondu allégés (lecture directe des pixels, échantillonnage d'une colonne sur 2 à 4 sur les zones larges) : un rectangle large se gomme environ 2 fois plus vite, sans changement de rendu (écart de couleur ≤ 1 sur 255 sur le fondu).

## 0.13.130
- **Gomme : enchaîner les zones est fluide.** Chaque rectangle s'efface tout de suite (gommage simple) et le rectangle de sélection reste toujours visible ; le fondu avec le papier, plus long à calculer, est appliqué à toutes les zones posées quand on s'arrête (environ 0,8 s). Chaque zone reste annulable séparément, le résultat est identique à l'ancien comportement.

## 0.13.129

- **Gomme : plus d'attente avec le rectangle affiché.** Sur une page scannée, le rectangle restait à l'écran pendant tout le calcul du fondu avec le papier (réglé à 40 par défaut), puis la zone disparaissait d'un coup. Maintenant le rectangle disparaît dès que tu relâches la souris, la zone est gommée aussitôt (gommage simple, instantané), puis le fondu avec le papier est appliqué juste après, comme quand on bouge le curseur de fondu. Une seule action annulable, résultat final identique.
- **Calcul du fondu et de la couleur du fond accélérés** (lecture des pixels sans objets couleur, couleurs de la même zone calculées une seule fois) : le gommage de zone est nettement plus rapide, avec ou sans fondu, et aussi « Sur toutes les pages ».
- **Fenêtres de message sans accroc.** Le style commun ne touche plus aux boîtes de message ni aux sélecteurs de fichiers à leur ouverture (une erreur à cet endroit pouvait fermer un outil sans avertissement) ; le même durcissement est appliqué aux autres outils.
- Test ajouté : gommage instantané puis fondu.

## 0.13.128

**Une seule apparence pour toute la Boîte à outils, reprise de l'éditeur de PDF, qui respecte le thème de Plasma.**

- **Style commun.** Boutons arrondis, cases et boutons ronds bleus, listes déroulantes et champs arrondis, encadrés de sections, tableaux sans quadrillage à lignes alternées, barre de progression arrondie. Le bouton de l'action principale est bleu plein (« Renommer », « Générer », « Formater », « Analyser », « Appliquer », « Chiffrer », « Extraire le CD », « Graver le CD »…), celui d'une action sensible (suppression des doublons) est rouge. Toutes les couleurs sont déduites de la palette de Plasma (clair, sombre, couleur d'accent) : rien n'est fixé en dur.
- **Un seul fichier, déjà installé avec les outils** (`outils_commun.py`) : l'appel `logo_boite(app)`, déjà présent au démarrage de chaque outil, pose maintenant aussi le thème et le style. Aucun outil n'a de réglage en plus.
- **Thème Automatique / Clair / Sombre commun à tous les outils.** C'est le même réglage que celui de la barre d'état de l'éditeur de PDF (même fichier mémorisé) : choisi une fois, tout suit au prochain lancement d'un outil, planche contact et comparaison de dossiers comprises. En Automatique, le style suit Plasma même si le thème change pendant que la fenêtre est ouverte.
- **Lisible en sombre.** Les encarts colorés (doublons, avertissement de formatage…) et les textes colorés (gris discret, vert « réussi », rouge « erreur », bleu « information ») étaient des couleurs claires écrites en dur ; ils sont maintenant calculés d'après le thème (`encart()`, `couleur()`).
- **Fenêtres revues :** extraction et gravure de CD (bouton principal, tableau des pistes à lignes alternées), renommage avancé, planche contact, doublons, synchronisation, formatage, droits d'accès, chiffrement, rapport HTML. Fenêtre des droits un peu plus large pour que les quatre boutons de réglage restent lisibles.
- **Non modifiés, volontairement :** l'éditeur de PDF (il a déjà ce style et son propre sélecteur de thème, testé) et l'installeur (il suit déjà le thème de KDE avec ses couleurs propres).
- Test ajouté : thème (Automatique, Clair, Sombre), lisibilité des couleurs dans les deux thèmes, bouton par défaut = bouton principal, changement de thème fenêtre ouverte, absence de couleur claire en dur dans les outils.

## 0.13.127

Corrections après une nouvelle relecture technique externe, chaque point vérifié dans le code.

- **Test d'annulation de l'encodage : il ne testait pas ce qu'il prétendait.** Constat confirmé : mon faux `ffmpeg` ne répondait pas à `-encoders` ; la détection des encodeurs attendait donc 60 secondes, puis l'encodage échouait pour « format indisponible », ce qui faisait quand même passer le test sans que l'annulation de l'encodage ait été essayée (le test durait 69 s). Le faux `ffmpeg` annonce maintenant FLAC, et le test vérifie une annulation réelle en environ une seconde avec le message « annulée » (le test entier passe de 69 s à 12 s).
- **Arrêt du groupe de processus.** Les programmes externes (`cdparanoia`, `cdrdao`, `ffmpeg`) sont lancés dans leur propre groupe ; l'arrêt (d'abord ordinaire, puis de force) vise le programme et ses éventuels enfants, et un contrôle final retire d'éventuels enfants restés après la fin du programme principal. Test ajouté avec un programme qui lance un enfant.
- **Fin du programme entre le contrôle et l'arrêt** : plus aucune erreur possible (programme déjà terminé, arrêt demandé deux fois). Testé.
- **Détection des encodeurs** : délai de sécurité si `ffmpeg` ne répond pas, sans rien retenir de la réponse manquante. Testé.
- **`docs/prendre_captures.py`** : séquence d'échappement invalide corrigée (même résultat, plus d'avertissement). **PLAN-DECOUPE.md** : date de mise à jour corrigée.
- Non repris : aucun point ; les risques restants (comportement de `cdparanoia` sur un vrai disque qui bloque, validation sur matériel réel) sont ceux déjà signalés.

## 0.13.126

- **Extraction de CD : une piste bloquée ne bloque plus tout.** Constat de l'utilisateur : sur un CD-R gravé, la dernière piste est restée bloquée à 98 % et il a fallu annuler. Désormais, si la lecture d'une piste n'avance plus du tout pendant un délai (`DELAI_BLOCAGE` dans `cd_rip.py`), la piste est abandonnée et l'extraction continue avec les suivantes. Seule l'absence de progrès compte : une piste lente qui avance n'est jamais interrompue, et la durée totale d'une piste n'est pas limitée.
- **Piste lue presque en entier = gardée.** Si la lecture se bloque après 97 % de la piste, ce qui a été lu est conservé et la piste est signalée « incomplète » dans le bilan (il ne manque que les dernières secondes). En dessous, la piste est signalée en échec, et les autres sont gardées. Une copie avec une piste incomplète ou en échec ne propose pas la gravure automatique.
- **Arrêt : les pistes terminées sont gardées, et la fenêtre le dit.** Elles l'étaient déjà (seule la piste en cours est perdue), mais rien ne l'indiquait : un arrêt ou un échec affiche maintenant « N piste(s) déjà terminée(s) sont gardée(s) dans : dossier ».
- Tests : `t_cd_blocage.py` (blocage détecté, lecture lente non interrompue, extraction complète avec une piste abandonnée et une piste gardée incomplète, arrêt avec pistes gardées, message de la fenêtre). Non vérifié : le comportement exact de `cdparanoia` sur un vrai disque qui bloque (faux programme seulement) ; la valeur du délai (120 s) est un choix prudent, ajustable.

## 0.13.125

Corrections après une relecture technique externe, vérifiées une à une dans le code.

- **Annulation fiable pendant l'extraction et la gravure.** Constat confirmé : la lecture de la sortie de `cdparanoia` (octet par octet) et de `cdrdao` pouvait bloquer tant que le programme ne disait rien, et le bouton « Annuler » restait alors sans effet (un disque rayé qui insiste en silence, par exemple). La lecture ne bloque plus : l'annulation est vérifiée plusieurs fois par seconde, même sans aucune sortie. Aucune limite de durée n'est imposée : une extraction longue peut aller à son terme.
- **Arrêt propre des programmes lancés.** Nouvelle fonction commune : arrêt avec ménagement, puis de force si le programme ne répond pas, fermeture des flux, et cela dans tous les cas (annulation, erreur ou fermeture). Plus de lecteur ni de graveur laissé en route.
- **Encodage (ffmpeg) et conversion en WAV annulables** : l'annulation arrête aussi ces conversions, et le fichier partiel est supprimé.
- **README** : le nombre de pages du mode d'emploi (périmé) est retiré. **PLAN-DECOUPE.md** : situation réelle ajoutée (le fichier principal compte encore environ 3 300 lignes ; stabilisation d'abord).
- Test ajouté : `t_cd_annulation.py` (faux programmes silencieux, qui ignorent l'arrêt ordinaire, ou lents : l'annulation aboutit vite et rien ne reste en route).
- **Non repris** : la remarque sur le téléchargement du script officiel d'Ollama est connue (il n'est téléchargé qu'après une confirmation détaillée de l'utilisateur) ; un contrôle d'intégrité par somme de contrôle n'est pas possible, le script officiel changeant à chaque version.

## 0.13.124

- **Mode d'emploi : installation sans lecteur de CD/DVD.** Nouvelle explication avec capture (48) de la ligne grisée de l'installeur : pourquoi l'option est grisée, et dans quels cas il est utile de cocher « Installer quand même » (lecteur externe branché plus tard, lecteur pas encore reconnu). Guide régénéré ; aucun changement de code de l'outil.

## 0.13.123

- **Pochette PDF : lisible aussi sur une pochette claire.** Le dos de la pochette mesure la luminosité de l'image : si elle est claire, le fond est éclairci et le texte devient noir ; sinon, comme avant, fond assombri et texte blanc. Test ajouté (pochette blanche, noire, intermédiaire).
- **Mode d'emploi, README et installeur** : l'outil est présenté pour ce qu'il est, un outil rarement utilisé, là pour sauvegarder simplement ses anciens CD audio (« Sauvegarder vos vieux CD, simplement »). Mode d'emploi régénéré.

## 0.13.122

- **Nouveau : graver un CD audio.** Fenêtre « Graver un CD audio » (menu des applications) : on ajoute des fichiers ou un dossier d'album (FLAC, MP3, WAV, Ogg, Opus, M4A…), on vérifie l'ordre et les titres, puis on grave. Les pistes sont converties au format du CD (WAV 44,1 kHz 16 bits) et gravées avec `cdrdao`, titres compris (CD-Text). Un disque qui contient déjà des données n'est jamais gravé ; la durée est comparée aux 80 minutes ; à la fin, la table des pistes du CD est relue et comparée. Option de vitesse lente pour les vieux autoradios.
- **Chercher les infos de l'album** (fichiers déjà sur l'ordinateur) : recherche MusicBrainz par artiste, album et nombre de pistes, choix de l'album, titres et pochette appliqués pour qu'ils s'affichent sur le lecteur de CD.
- **Pochette à imprimer (PDF A4)** : face avant 12 × 12 cm et dos de boîtier cristal avec la liste des pistes, tranches comprises ; le fond du dos est la pochette agrandie, floutée et assombrie. Bouton « Pochette PDF seule… » pour la créer sans graver.
- **Extraction de CD : case « Faire une copie (graver un CD à la fin) »** : après l'extraction, le CD d'origine est éjecté, la pochette PDF est créée dans le dossier de l'album, puis une fenêtre demande d'insérer un CD vierge. Case grisée, avec la raison en info-bulle, s'il n'y a pas de graveur ou pas de `cdrdao`.
- **Extraction de CD : bouton « Nouveau CD »** (remplace « Relire le CD ») : éjecte le disque terminé, remet l'écran à zéro (format et dossier gardés) et lit tout seul le CD suivant dès son insertion ; la fenêtre interroge aussi régulièrement le lecteur quand il est vide.
- **Installeur** : si aucun lecteur de CD/DVD n'est détecté, « Extraire et graver un CD audio » est grisé avec l'explication, et une case « Installer quand même » permet de l'installer malgré tout (lecteur externe branché plus tard). `cdrdao` est ajouté aux paquets de l'outil.
- **Non vérifié ici** : la gravure sur un vrai graveur (aucun graveur dans mon environnement : essai avec un faux `cdrdao`), l'affichage du CD-Text sur un vrai lecteur, la recherche d'album sur le vrai service. Le contrôle après gravure lit la table des pistes, pas chaque son.
- Tests : `t_gravure_cd.py`, `t_cd_nouveau_copie.py`, `t_installeur_lecteur.py` ; `t_installation_outils.py`, `t_paquets_distribs.py` et `t_imports_propres.py` étendus. Mode d'emploi : sections « Graver un CD audio : pas à pas » et nouvelles captures (46, 47).

## 0.13.121

- **Extraction de CD : la recherche des titres et de la pochette résiste aux pannes passagères.** Constat : sur le même CD, une recherche avait abouti, puis une autre n'a rien trouvé et la fenêtre annonçait un « CD inconnu ». Je n'ai pas pu reproduire la panne (le service réel n'est pas joignable depuis mon environnement), mais deux faiblesses sont corrigées : une panne passagère du service (surcharge, coupure brève) donnait immédiatement « inconnu » ; la nouvelle version réessaie jusqu'à trois fois, puis tente une forme de requête plus simple si la première est refusée. Pour la pochette, un nouvel essai est fait en cas de panne passagère.
- **Cache local** : la réponse trouvée pour un CD est gardée (dans `~/.cache/dolphin-scripts/cd_rip/`), donc « Relire le CD » ou une nouvelle extraction du même disque ne redemande rien au service et marche même sans Internet.
- **Message plus juste** : quand le service ne répond pas, la fenêtre le dit (« le service de recherche des titres n'a pas répondu (erreur 503…) ») et invite à cliquer sur « Relire le CD », au lieu de laisser croire que le CD est inconnu.
- Tests ajoutés dans `t_cd_extraction.py` (503 puis succès, requête refusée puis forme simple, disque inconnu sans fausse alerte, panne durable signalée, cache hors ligne, pochette après un 503).

## 0.13.120

- **Installeur : « Extraire un CD audio » est maintenant rangé avec Vidéo et Audio.** Il apparaissait au milieu de « Fichiers et dossiers », ce qui affichait deux fois le titre « Vidéo et audio ». Le catalogue est corrigé, et l'assistant regroupe désormais lui-même les catégories : un titre de catégorie ne peut plus apparaître deux fois, même si une ligne du catalogue est mal placée. La liste de désinstallation (version simple) range aussi l'extraction de CD à côté de l'audio.
- Mode d'emploi : le tableau des catégories et la section « Vidéo et audio » mentionnent l'extraction de CD et ses paquets. Note Mageia : l'extraction de CD dépend aussi de ffmpeg (dépôt Tainted).
- Nouveau test `t_catalogue_groupes.py` : chaque catégorie n'apparaît qu'une fois dans le catalogue et dans l'assistant, tous les outils sont présents partout (catalogue, menus, installation, désinstallation, paquets).

## 0.13.119

- **Extraction de CD : recherche des paroles.** Nouvelle case « Chercher les paroles (dans les fichiers et en .lrc) », cochée par défaut. Les paroles viennent de LRCLIB, une base communautaire ouverte (seuls l'artiste, le titre, l'album et la durée sont envoyés). Le texte est intégré aux étiquettes de chaque fichier (FLAC, MP3, ALAC, Opus, Ogg) et, quand une version synchronisée existe, un fichier `.lrc` du même nom est posé à côté (les lecteurs qui font défiler les paroles s'en servent). Les morceaux instrumentaux ou inconnus sont simplement ignorés, et une panne du service n'empêche jamais l'extraction ; le bilan indique pour combien de pistes des paroles ont été trouvées. Pas de paroles pour un CD inconnu.
- Tests ajoutés dans `t_cd_extraction.py` (texte et version synchronisée, repli sur la recherche, instrumental, hors ligne, étiquette et `.lrc` réellement écrits, panne sans conséquence). Le service réel n'est pas joignable depuis mon environnement de test : à confirmer sur ta machine.

## 0.13.118

- **Extraction de CD : la pochette est mieux retrouvée.** Quand l'édition choisie n'avait pas d'image, aucune n'était affichée. Le programme essaie maintenant l'image de l'album en général, puis celle des autres éditions du même album. Nouveau bouton **« Choisir une pochette… »** pour indiquer soi-même une image JPG ou PNG si rien n'est trouvé ; elle est ensuite intégrée aux fichiers comme les autres. Le message de la fenêtre l'explique quand la pochette manque.
- Tests ajoutés dans `t_cd_extraction.py` (repli, réponse non image, autre édition, jamais un autre album). Comme avant, les services réels (MusicBrainz, Cover Art Archive) ne sont pas joignables depuis mon environnement de test : à confirmer sur ta machine.

## 0.13.117

- **Nouvel outil : « Extraire un CD audio »**, avec sa propre fenêtre. Il copie un CD audio en **FLAC** (réglage par défaut, sans aucune perte), WAV, ALAC (.m4a), Opus, MP3 ou Ogg Vorbis, avec un choix de qualité pour les formats qui en ont (maximale, haute, compacte). Les formats dont l'encodeur manque dans ffmpeg sont grisés avec la mention « encodeur absent » (par exemple MP3 avec le ffmpeg « libre » de Fedora, avant l'ajout de RPM Fusion).
- **Titres et pochette trouvés automatiquement** (base MusicBrainz et Cover Art Archive) : artiste, album, année, titres, pochette. S'il y a plusieurs albums possibles, un menu permet de choisir ; si le CD est inconnu ou sans Internet, les pistes s'appellent « Piste 01… » et les titres se saisissent à la main (bouton « Corriger les titres… »). Seul le disque (son sommaire) est envoyé, aucune donnée personnelle.
- Étiquettes (titre, artiste, album, année, numéro de piste) et pochette intégrées dans les fichiers quand le format le permet, plus un `cover.jpg` dans le dossier de l'album.
- **Dossier de destination** réglable, avec une case « Me demander le dossier à chaque fois » ; rangement `Artiste/Album (année)/NN - Titre`, aperçu du chemin dans la fenêtre. Aucun fichier existant n'est jamais écrasé (un numéro est ajouté) ; un « / » dans un titre ne crée jamais de sous-dossier.
- Cases : pochette, éjecter à la fin, vérification renforcée. Une piste illisible est signalée sans arrêter les autres ; un bilan final propose d'ouvrir le dossier. Les réglages sont mémorisés.
- **Deux façons de le lancer** : l'action proposée par Plasma à l'insertion d'un CD audio, et l'entrée « Extraire un CD audio » du menu des applications.
- Installation : nouvelle case dans la catégorie « Vidéo et audio » (paquets `cdparanoia`, `ffmpeg`, `eject` ; RPM Fusion ajouté sous Fedora comme pour l'audio) ; désinstallation propre, la musique extraite n'est jamais touchée.
- Tests : nouveau `t_cd_extraction.py` (faux lecteur de CD et vrai ffmpeg : les six formats, étiquettes, pochette, noms, erreurs, annulation, fenêtre) ; `t_installation_outils.py` et `t_paquets_distribs.py` étendus. **Non vérifié ici** : la lecture d'un vrai CD et les réponses réelles de MusicBrainz / Cover Art Archive (pas de lecteur ni d'accès à ces services dans l'environnement de test).

## 0.13.116

- **Assistant d'installation : le logo en haut des pages n'est plus coupé.** Sur la page « Installation en cours » (et les autres pages à grande icône), l'étiquette de l'icône pouvait être écrasée par la mise en page et rogner le bas du dessin. L'icône a maintenant une taille fixe, l'en-tête garde la hauteur de ses trois éléments (icône, titre, sous-titre) et un petit espace sépare l'icône du titre.
- Nouveau test `t_assistant_en_tete.py` : l'icône de chaque page garde toute sa taille et rien ne se chevauche, même avec un sous-titre sur plusieurs lignes.

## 0.13.115

- **Déchiffrement plus sûr** : l'archive d'un dossier est extraite d'abord dans un dossier temporaire ; si l'extraction ou le déplacement échoue en cours de route, tout ce qui venait d'être posé est retiré. Plus de dossier à moitié restauré. Un échec de `tar` donne un message clair.
- **Droits d'accès : confirmation renforcée dans les dossiers du système** (`/etc`, `/usr`, `/var`, `/boot`…). Pour un élément qui s'y trouve (par exemple `/etc/passwd`), un avertissement explique le risque ; « Annuler » est le choix par défaut. Les dossiers eux-mêmes restent refusés.
- **Debian, Ubuntu et Mageia : noms de paquets des deux outils adaptés.** Droits : `pkexec` (Debian 12+, Ubuntu 22.04+) ou l'ancien `policykit-1`. Chiffrement : `gnupg` sous Debian, `pinentry-qt6` ou `pinentry-qt5` sous Mageia. Kleopatra et `pinentry-qt` sont facultatifs : s'ils manquent dans les dépôts, ils sont ignorés au lieu d'arrêter toute l'installation. La commande d'installation de Kleopatra affichée dans l'outil dépend de la distribution (`dnf` ou `apt`).
- **Désinstallation complète** : les fichiers de cache Python des deux outils sont retirés avec eux, et `outils_commun.py` est retiré quand plus aucun outil installé ne s'en sert. Vos clés GnuPG et vos fichiers chiffrés ne sont jamais touchés.
- **Mode d'emploi** : deux nouvelles parties pas à pas (droits d'accès, chiffrement GnuPG) avec captures de fenêtres (éléments, comptes et clé fictifs) ; la section sur les distributions mentionne les noms de paquets. Nouveau script `docs/prendre_captures_outils.py`.
- **Tests** : `t_installation_outils.py` (installation et désinstallation dans un faux dossier personnel : fichiers, menus Dolphin, éléments communs, rien d'oublié), `t_paquets_distribs.py` (noms de paquets Fedora, Debian récent et ancien, Mageia, avec ou sans Kleopatra), restauration partielle et zone système dans les tests existants.

## 0.13.114

- **Correction d'un bug de la 0.13.111/112 : plantage à la fin d'un changement de droits.** Dans la fenêtre des droits, une variable nommée `lire` masquait la fonction du même nom ; au moment de relire les droits après le changement, le programme s'arrêtait (`'bool' object is not callable`). Le changement était bien fait, mais le bilan n'apparaissait pas et le cadenas de Dolphin n'était pas rafraîchi. La variable est renommée.
- Nouveau test `t_droits_fichier.py` : la fenêtre applique réellement un changement de bout en bout (clic sur « Appliquer », confirmation, bilan), ce que les tests précédents ne faisaient pas.

## 0.13.113

- **Droits d'accès : plus de fermeture brutale sur une erreur, et un bilan clair après chaque changement.** Une erreur imprévue au clic sur « Appliquer » (par exemple `pkexec` introuvable) faisait quitter le programme sans aucun message. Elle s'affiche maintenant dans une fenêtre avec le détail, et l'absence de `pkexec` donne un message clair.
- Après un changement, une fenêtre dit s'il a bien été appliqué ou non, avec les droits avant et maintenant.

## 0.13.112

- **Correction de l'avertissement des droits** : le message disait « vous pourrez le lire » même quand ce n'était pas vrai (propriétaire root et aucun droit de lecture pour les autres : Okular affiche « Impossible d'ouvrir »). Le calcul regarde maintenant la série de droits qui s'applique réellement à vous (propriétaire, groupe ou autres) et la phrase devient « ni l'ouvrir ni le modifier » quand la lecture est aussi perdue.

## 0.13.111

- **Droits d'accès : avertissement quand on ne pourrait plus modifier l'élément.** Si, au moment d'appliquer, le propriétaire n'est pas vous et que ni votre groupe ni « les autres » n'ont le droit d'écrire, une question s'affiche (le cadenas de Dolphin vient de là) : « Oui, devenir le propriétaire », « Non, laisser <propriétaire> » ou « Annuler ».
- Intitulés plus clairs : « Privé (moi seul) », « Lisible par tous », « Modifiable par mon groupe », « Rendre exécutable », ligne « Autres (tout le monde) », info-bulles détaillées.
- README, guide et test `t_droits_fichier.py` mis à jour.

## 0.13.110

- **Info-bulles des petits outils au même style que l'éditeur de PDF** : fond jaune, texte sombre, rectangle compact. Les info-bulles ajoutées en 0.13.109 utilisaient le style par défaut du système. Elles passent maintenant par une fonction commune (`info_bulle`, dans le nouveau `scripts/outils_commun.py`, avec le logo), qui pose le style sur le widget lui-même. Le style est aussi conservé sur les boutons déjà stylés (gras, marges).
- Installation : `outils_commun.py` est copié à côté des outils avec le logo.
- Le test `t_logo_info_bulles.py` vérifie maintenant le style jaune sur chaque élément des fenêtres des nouveaux outils et l'absence d'info-bulle brute dans les huit outils.

## 0.13.109

- **Logo « Boîte à outils Dolphin » sur les fenêtres des petits outils** : renommage avancé, planche contact, détection de doublons, formatage, synchronisation, rapport de comparaison, et les deux nouveaux (droits d'accès, chiffrement). Seul l'éditeur de PDF avait son logo ; les autres affichaient l'icône générique. L'installation pose l'icône et son fichier `.desktop` (étape `install_logo`, avant les fonctionnalités) ; sans elle, les outils fonctionnent comme avant.
- **Info-bulles** sur chaque bouton, case, liste et champ des outils qui n'en avaient pas ou peu : droits d'accès, chiffrement (explication comprise), renommage avancé (étapes et leurs réglages), planche contact, doublons, formatage (chaque système de fichiers expliqué), synchronisation.
- **Droits d'accès** : le bouton « Me donner la propriété » devient « Devenir le propriétaire », avec une info-bulle qui explique à quoi il sert ; chaque case de la grille et chaque préréglage s'explique au survol.
- Nouveau test `t_logo_info_bulles.py` (logo dans les huit outils, installation du logo, info-bulle sur chaque élément des deux nouvelles fenêtres).

## 0.13.108

- **Chiffrement : explication au premier lancement.** Avant le premier chiffrement, une fenêtre explique le fonctionnement (clés de Kleopatra, chiffrement par `gpg`) et les précautions : données définitivement illisibles sans la clé privée ou le mot de passe, mot de passe à enregistrer dans un gestionnaire avant de créer la clé, sauvegarde de la clé privée et d'un certificat de révocation, essai sur une copie, original jamais supprimé sans demande. Case « Ne plus afficher ce message » ; annuler la fenêtre n'écrit rien (elle reviendra).
- **Kleopatra** : ajoutée aux paquets installés avec la fonction de chiffrement (sans effet si elle est déjà là). Dans la fenêtre « Chiffrer », bouton « Gérer mes clés (Kleopatra)… » : ouvre Kleopatra, puis relit les clés au retour. Sans clé, le message le dit et indique comment en créer une ; sans Kleopatra, il donne la commande d'installation (le mot de passe seul reste possible).
- Tests ajoutés à `t_chiffrement.py` (texte d'explication, affichage une seule fois, marqueur, trousseau vide).

## 0.13.107

- **Droits d'accès et chiffrement : plus de plantage quand une application Qt existe déjà.** Les deux fenêtres créaient toujours leur propre application Qt ; en créer une seconde dans le même processus (ce que font les tests) fait planter à la fermeture. Elles réutilisent maintenant l'application existante. Aucun changement à l'usage normal (clic droit dans Dolphin). Les deux tests nouveaux de la 0.13.106 plantaient pour cette raison dans la suite complète.

## 0.13.106

Deux nouveaux outils, indépendants de l'éditeur de PDF, installables et désinstallables séparément dans l'assistant.

- **Droits d'accès (administrateur)** (`scripts/file_rights.py`) : clic droit sur un fichier ou un dossier. Propriétaire, groupe et droits de cet élément seulement, préréglages, « Me donner la propriété », confirmation avant d'appliquer, mot de passe d'administrateur (pkexec) demandé à la validation seulement. Récursif en case à part (dossiers → droits choisis, fichiers → sans exécution). Refus de `/`, des dossiers système, des dossiers personnels entiers et des liens symboliques. Les valeurs passent en arguments à `chown`/`chmod`, jamais par un shell.
- **Chiffrement GnuPG** (`scripts/file_crypt.py`) : « Chiffrer avec GnuPG... » (clé ou mot de passe seul ; dossier → `.tar.gpg`) et « Déchiffrer avec GnuPG... » sur les fichiers `.gpg`/`.pgp`/`.asc`. Appelle directement `gpg` (donc les clés de Kleopatra ou KGpg) ; mot de passe demandé par la fenêtre de gpg. Bouton « Tester cette clé », avertissement pour une clé publique seule, original jamais supprimé sans demande (corbeille, après vérification du fichier chiffré), aucun écrasement (« (2) »), archive tar contenant des chemins dangereux jamais extraite.
- Installation : deux nouvelles fonctionnalités (`file_rights`, `file_crypt`) dans l'assistant, la désinstallation et le résumé ; paquets `polkit` / `gnupg2`, `pinentry-qt`.
- Nouveaux tests : `t_droits_fichier.py`, `t_chiffrement.py`.

## 0.13.105

- **`t_imports_propres.py` ne donne plus de faux « OK ».** Il vérifie d'abord que Pyflakes est installé (sinon : échec explicite avec la commande d'installation) et contrôle pour chaque fichier que l'analyse s'est bien exécutée (code de retour, aucune erreur sur la sortie d'erreur).
- **L'archive ne contient plus de dossiers `__pycache__`** (caches Python compilés, inutiles dans les sources).

## 0.13.104

- **Gommer : tampon de clonage.** Nouvelle case « Cloner un morceau de papier » (mode rectangle). Après avoir tracé la zone, un clic sur un endroit de papier propre la remplit d'une copie de ce papier : même taille que la zone, centrée sur le clic, teintes ajustées à celles du papier qui borde la zone (côtés longs pour une bande, côtés hauts et bas pour une zone large), toute écriture présente dans le morceau copié est écartée, bords estompés selon le curseur de fondu. Un autre clic change la source, le curseur refait la zone en direct, « Valider la zone » la fige. « Sur toutes les pages » reprend la même source (même endroit relatif). Exclusif avec « Pli ou traits seulement ». Sans clic, la zone reste gommée comme avant.
- Nouveau test `t_gomme_clone.py` (copie du papier, aucune encre recopiée, encre voisine intacte, clics successifs, curseur, autre page, exclusion avec le mode pli).

## 0.13.103

- **Gommer : le curseur de fondu est grisé quand « Pli ou traits seulement » est coché.** Dans ce mode, le fondu n'est pas utilisé ; le curseur bougeait pour rien, ce qui laissait croire à un défaut. Il est maintenant inactif tant que la case est cochée.
- **Gommer : le fondu vaut 40 au départ** (0 = remplissage simple, comme avant).
- Tests ajoutés à `t_gomme_fondu.py` (curseur grisé / réactivé, valeur de départ).

## 0.13.102

- **Gommer : bords du fondu irréguliers et coins arrondis.** Un bord parfaitement droit se voit, même estompé. La limite du fondu ondule maintenant le long de chaque côté (jusqu'à ±55 % de sa largeur, trois fréquences) et les coins sont arrondis (distance en ligne droite et non en carré). La largeur maximale du fondu passe à environ 3,3 % de la plus grande dimension de la page (plafond 90 px). L'ondulation est la même à chaque rendu d'une même zone, donc le curseur ne fait pas « trembler » le bord. Une lettre voisine n'est toujours jamais recouverte. Le calcul est plus long sur une zone très étendue à fort fondu (de l'ordre de quelques secondes pour une bande de la largeur d'une page à 100 sur une fiche de test).
- Tests ajoutés à `t_gomme_fondu.py` (irrégularité du bord, coins arrondis).
- Connu : `t_lp3.py` (impression) plante par intermittence (code 139) sur plusieurs versions, y compris la 0.13.95, sans rapport avec le gommage ; à étudier à part.

## 0.13.101

- **Gommer : plus de bande trop blanche le long d'un pli.** Le papier qui sert de modèle au remplissage était lu à quelques pixels du bord de la zone, là où l'arête du pli est plus claire que le papier alentour : la zone ressortait en blanc. Il est maintenant lu de 3 à 17 pixels au-delà de la zone, avec la médiane des pixels (l'encre, nettement plus sombre, est écartée pixel par pixel). Sur la fiche de test, la bande n'est plus plus claire que son entourage.
- **Fondu avec le papier : effet nettement plus visible.** La largeur de l'estompage des bords est environ 4 fois plus grande (jusqu'à environ 2,5 % de la plus grande dimension de la page à 100, plafonnée à 70 px), avec une rampe douce. Le curseur élargit aussi la lecture du fond d'une colonne à l'autre (3 colonnes à 0, jusqu'à 13 à 100) : moins de fines rayures verticales, des bords de bandes un peu plus doux quand le fondu est fort.
- Tests `t_gomme_fond`, `t_gomme_fondu`, `t_gomme_zone_posee` passés.

## 0.13.100

- **Gommer (rectangle) : la zone posée reste ajustable.** Le rectangle est gommé tout de suite, puis chaque mouvement du curseur « Fondu avec le papier » refait le rendu en direct sur la page (court délai après le dernier mouvement). Un bloc « Zone posée » propose « Valider la zone » et « Annuler la zone » ; tracer une autre zone, changer d'outil, changer de page ou quitter valide la zone posée. Le curseur n'ajoute qu'une seule action à l'historique, et un « Annuler » classique abandonne proprement la zone posée. Avec « Sur toutes les pages », l'application aux autres pages se fait à la validation (avant : dès le tracé).
- Nouveau test `t_gomme_zone_posee.py` ; `t_pli_toutes_pages.py` et `t_gomme_fondu.py` adaptés à la validation.

## 0.13.99

- **Gommer : un seul curseur « Fondu avec le papier » (0 à 100)** à la place des cases « Atténuer le grain / la transparence dans la zone » de la 0.13.98, qui lissaient ou éclaircissaient sans casser l'effet rectangle. À 0, comportement inchangé. En montant : (1) les bords de la zone s'estompent vers l'extérieur (largeur proportionnelle à la page), sans jamais recouvrir l'encre voisine ; (2) le grain du papier est recréé dans la zone avec un morceau de papier voisin sans encre ni pli (teintes lentes retirées, seul le grain est gardé). Sans effet avec « Pli ou traits seulement ». Appliqué aussi avec « Sur toutes les pages ». Fonction `erase_blended` (pdf_fixtext.py) ; `zone_filter` retirée.
- **Visionneuse : séparation déplaçable entre la page et le panneau de droite**, qui laissait des textes coupés (« garder le te… »). Largeur minimale 272 px, maximale 640 px, largeur par défaut 330 px, largeur choisie mémorisée.
- Nouveau test `t_gomme_fondu.py` (remplace `t_gomme_zone_filtre.py`).

## 0.13.98

- **Gommer : grain et transparence limités à la zone.** Deux nouvelles cases dans le panneau de Gommer (mode rectangle) : « Atténuer le grain dans la zone » et « Atténuer la transparence dans la zone ». Le filtre du même nom n'est appliqué qu'au rectangle tracé, avec un bord progressif (une quinzaine de pixels sur une page A4 à 300 ppp) pour éviter un cadre visible ; les lettres de la zone restent nettes. Réglage fixe, indépendant des curseurs de la page ; les réglages suivent la taille de la page entière, comme sur une page complète. Fonctionne avec « Pli ou traits seulement » et avec « Sur toutes les pages » (la confirmation l'annonce). Nouvelle fonction `zone_filter` (pdf_annot.py), nouveau test `t_gomme_zone_filtre.py`.

## 0.13.97

- **Gommer : bords de bandes nets.** Dans la 0.13.96, le calcul du fond autour de la zone s'étalait sur 7 colonnes et favorisait la valeur claire : à la frontière entre deux bandes de teintes, la bande claire débordait de quelques pixels sur sa voisine (écart de 16 niveaux de gris dans le test `t_gomme_fond.py`, seul échec de la suite). Il lit maintenant 3 colonnes, avec une valeur légèrement au-dessus de la médiane : frontières nettes, et une lettre voisine ne teinte toujours pas le remplissage.

## 0.13.96

- **Gommer (rectangle) : le remplissage suit le fond.** Sur un fond dont la teinte change (bandes d'une fiche de paie, ombre d'un pli, dégradé de scanner), l'ancien aplat unique se voyait. Maintenant chaque colonne (ou chaque ligne, pour une zone plus haute que large) reprend le dégradé entre les pixels juste avant et juste après la zone ; l'encre d'une lettre voisine n'est jamais reprise. Fond uniforme, case de couleur différente de son entourage, fond sombre, zone énorme : aplat comme avant. Le grain du papier n'est pas reproduit. Appliqué aussi à « Appliquer à toutes les pages ». Le pinceau, qui adapte déjà sa couleur à chaque coup, est inchangé.
- **Rapport de comptes : liste des lignes lues.** Le résumé ajoute un tableau « Lignes lues par le programme » (page, libellé, montants), dans l'écran et dans la version texte, pour comparer avec le document.
- Nouveau test `t_gomme_fond.py` ; `t_types_resume.py` complété.

## 0.13.95

- **Résumé : trois nouveaux types.** *Mode d'emploi / notice* : essentiel court, points rangés en sécurité, utilisation et réglages, entretien, pannes, caractéristiques, avertissements à ne pas manquer dans un tableau à part, sans recherche de mots de contrat. *Personnalisé* : la personne écrit ses rubriques (une par ligne) et l'IA y range les points, dans cet ordre. *Rapport de comptes* (KMyMoney, tableur) : c'est le **programme** (`scripts/pdf_accounts.py`) qui lit les lignes de chiffres et recompte chaque « Total » ; tout écart est signalé avec la page, le montant affiché, la somme recalculée et la différence. L'IA ne rédige qu'un commentaire, écarté s'il cite un chiffre absent des données. Un tableau de comptes est reconnu sans l'IA.
- **Conversion en PDF : le HTML sans extension est reconnu.** Le type d'un fichier est maintenant déterminé d'après son contenu : un export HTML de KMyMoney sans extension n'est plus refusé. Le message final n'annonce plus « Conversion terminée » quand rien n'a été créé : il dit ce qui a été créé et nomme les fichiers refusés.
- **Coller une image copiée** (capture d'écran Spectacle, etc.) : Ctrl + V ou clic droit sur la grille ajoute l'image comme une page.
- **Import d'un gros document** : fenêtre de progression page par page, l'éditeur ne se fige plus.
- **Outil de correction** : la taille et la police du texte saisi sur un mot que l'OCR n'avait pas vu s'ajustent d'après les mots voisins de la même ligne.
- Nouveaux tests : types de résumé, conversion, collage d'image, progression de l'import, correction. `pdf_accounts` ajouté à `install.sh` (copie et suppression) et au contrôle des imports.

## 0.13.94

- **Ajouter ou coller des fichiers se découvre mieux.** Sur une grille vide, un message explique comment mettre des pages (glisser des fichiers depuis Dolphin, copier puis Ctrl + V, « Ajouter » / « Scanner ») ; il disparaît dès qu'il y a des pages. Un clic droit sur le fond de la grille (pas sur une page) ouvre un petit menu : « Ajouter des fichiers… » et « Coller les fichiers copiés » (grisé s'il n'y a rien à coller). Nouveau test `t_menu_grille.py`. Mode d'emploi mis à jour.

## 0.13.93

- **Nouveau : coller des fichiers copiés dans Dolphin.** Dans Dolphin, clic droit sur un ou plusieurs fichiers (PDF, images, docx, odt, txt) puis « Copier » ; dans l'éditeur, **Ctrl + V** les ajoute à la grille, comme « Ajouter » ou le glisser-déposer de la 0.13.92. Si le presse-papiers ne contient pas de fichier, un message explique quoi faire. Le raccourci est ajouté à la liste « Raccourcis ». Dans une case de texte, Ctrl + V colle toujours du texte comme avant. Le test `t_depose_fichiers.py` couvre aussi le collage.

## 0.13.92

- **Nouveau : déposer des fichiers directement sur la fenêtre.** On peut glisser un ou plusieurs fichiers (PDF, images, docx, odt, txt) depuis Dolphin et les lâcher sur la fenêtre de l'éditeur : ils sont ajoutés à la grille, dans l'ordre reçu, exactement comme avec « Ajouter ». Un dossier ou un type de fichier non pris en charge est ignoré, avec un message qui le nomme. Pendant un import, un nouveau dépôt est refusé. Nouveau test `t_depose_fichiers.py` (ce test appelle les gestionnaires de dépôt directement : le vrai glisser-déposer à la souris est à vérifier à la main). Mode d'emploi mis à jour.

## 0.13.91

- **Découpe du code, étape 6 : l'import sort de la fenêtre principale.** Les 6 méthodes d'ajout de fichiers (« Ajouter », import de PDF, images et documents), de réparation des PDF abîmés (qpdf puis ghostscript) et de rendu robuste des pages passent dans un nouveau fichier `scripts/pdf_import.py`. Code déplacé tel quel, sans changement de comportement. `install.sh` copie et supprime le nouveau fichier (installation, mise à jour, désinstallation) ; `t_imports_propres.py` le surveille aussi.

## 0.13.90

- **Découpe du code, étape 5 : la création du PDF sort de la fenêtre principale.** Les 27 méthodes de « Créer le PDF », « Enregistrer », de la vérification avant création, des finitions (numéros, filigrane), de la sécurité (mot de passe), du formulaire et de la protection contre l'écrasement passent dans un nouveau fichier `scripts/pdf_create.py` (comme la numérisation, l'étalonnage et l'impression avant elles). Code déplacé tel quel, sans changement de comportement ; `pdf_page_picker.py` passe de 4 430 à environ 3 670 lignes. `install.sh` copie et supprime le nouveau fichier (installation, mise à jour, désinstallation) ; `t_imports_propres.py` le surveille aussi.

## 0.13.89

- **Nettoyage du code : environ 1 160 noms d'imports inutiles retirés.** Quand l'éditeur a été découpé en plusieurs fichiers (versions 0.13.72 à 0.13.77), la même longue liste d'imports a été recopiée en tête de chaque fichier. Les briques non utilisées dans un fichier sont retirées de `pdf_page_picker.py`, `pdf_viewer.py`, `pdf_scan_ui.py`, `pdf_print_ui.py`, `pdf_calib_ui.py` (environ 270 lignes en moins, les listes étant plus courtes). Les vérifications de ce qui est installé (PyMuPDF, QtSvg, QtPrintSupport) sont gardées. Aucun changement de comportement. Nouveau test `t_imports_propres.py` (aucun import inutilisé, aucun nom indéfini dans ces fichiers).
- Petit nettoyage dans la fenêtre de numérisation : la liste des scanners n'est plus calculée deux fois de suite.

## 0.13.88

- **Mode d'emploi et README : plus aucune durée annoncée pour le résumé et la lecture du texte.** Les temps dépendent trop de l'ordinateur : le texte parle de lecture « très rapide » du texte d'un PDF numérique, et précise seulement qu'un très long résumé prend du temps selon l'ordinateur, sans empêcher de travailler dans une autre fenêtre. Deux autres durées de la partie « assistant IA » (chargement du modèle, qualité Rapide) sont aussi retirées. Aucun changement de code.

## 0.13.87

- **Mode d'emploi et README remis d'accord avec le logiciel.** « Résumer le document » : paragraphe sur les longs documents (lecture rapide d'un PDF numérique, OCR page par page pour un scan, durée du résumé sur un manuel de 696 pages, points répartis sur tout le document, résultat partiel si on arrête) et rappel que les rubriques sont pensées pour les contrats. « Traduire » : lecture rapide du texte pour tout le document. Nouvelle recette « Envoyer un PDF par courriel ». Aucun changement de code.

## 0.13.86

- **Résumé d'un long document : il couvre maintenant tout le document, pas seulement le début.** Sur un manuel de 696 pages (137 parties lues par l'IA), le résumé terminé ne contenait que des passages des pages 1 à 294 : les points étaient triés par page puis les premiers seuls étaient gardés, tout ce qui venait après disparaissait. Même défaut pour les « petites lignes à surveiller ». Les points et les petites lignes sont maintenant répartis sur toute la longueur du document, du début à la fin (un long document en garde un peu plus). Sur une simulation de 137 parties : dernière page citée 236 → 681 sur 681.
- **« L'essentiel » d'un long document n'est plus trois paragraphes collés.** Avec 137 résumés partiels, une seule question à l'IA était trop grosse et échouait ; le repli recollait les trois premiers essentiels (d'où les répétitions). La synthèse se fait maintenant par paquets de 8 parties, puis une dernière synthèse ; sans IA, le repli prend un essentiel du début, du milieu et de la fin. Nouveau test `t_resume_long.py` (échoue sur la 0.13.85).
- Reste à faire (non traité ici) : le résumé n'a pas de type « manuel / notice » : il range un manuel dans des rubriques pensées pour les contrats.

## 0.13.85

- **Résumer / Traduire un long document : plus de clignotement ni de ralentissement avant le début.** Sur un manuel de 696 pages, la lecture du texte affichait chaque page dans la visionneuse et ouvrait puis refermait une petite fenêtre « Détection du texte… » à chaque page : la fenêtre clignotait, le système ralentissait un peu et la saisie dans une autre fenêtre était bloquée jusqu'à la fin. Maintenant, le texte d'un PDF numérique est lu directement dans le PDF, en une seule lecture du fichier (les 696 pages en environ 2 secondes) : aucune page n'est affichée, la seule fenêtre est « Lecture du texte : page N sur M ». Les scans et les pages retouchées se lisent comme avant (OCR page par page), mais sans la petite fenêtre qui clignotait ; même chose pour la relecture de l'OCR. Nouveau test `t_resume_sans_clignotement.py` (échoue sur la 0.13.84). La lenteur du résumé lui-même vient de l'IA locale (137 parties à lire pour ce manuel), pas de cette étape.

## 0.13.84

- **Mode d'emploi et README à jour pour le bouton « Courriel ».** La capture de la fenêtre principale (pages fictives) montre maintenant le bouton « Courriel » dans la barre d'outils ; le README précise que le bouton propose de compresser au-delà de 5 Mo. Aucun changement de code.

## 0.13.83

- **Courriel : compression proposée au-delà de 5 Mo.** Quand le PDF à joindre dépasse 5 Mo, une question propose « Compresser (recommandé) », « Joindre tel quel » ou « Annuler ». La compression utilise le niveau choisi dans les options (« moyenne » par défaut), puis un message donne le gain (ex. « 12,0 Mo → 3,1 Mo ») avant l'ouverture de la messagerie. Si la compression ne gagne rien, l'original est joint et un message le dit. L'avertissement au-delà de 20 Mo reste, après compression éventuelle. `t_courriel.py` complété (compresser, joindre tel quel, annuler, petit PDF sans question).

## 0.13.82

- **Nouveau bouton « Courriel » dans l'éditeur de PDF** (à côté de « Imprimer ») : prépare un message dans votre logiciel de messagerie par défaut (comme « Partager > Envoyer par courriel » de Dolphin), avec les pages cochées de « Ordre final » en pièce jointe, dans un PDF qui porte le nom du document. Rien ne part tout seul, aucun fichier n'est créé à côté de l'original. Au-delà de 20 Mo, une question prévient que la messagerie risque de refuser la pièce jointe ; si `xdg-email` manque, un message donne l'emplacement du PDF à joindre à la main. Nouveau test `t_courriel.py`. Les finitions (numéros, filigrane) sont incluses ; la compression, la mise en A4 et la sécurité ne le sont pas (utiliser « Créer le PDF » puis joindre le fichier).

## 0.13.81

- **Transparence du papier : plus de « nuage » rectangulaire autour d'un paragraphe.** Avec le curseur, le fond sous un bloc de texte dense restait un peu plus gris que le reste de la page, ce qui dessinait un rectangle visible. Cause : le papier était estimé sur une image réduite, où l'encre se mélange au papier sous le texte ; les zones effacées reprenaient ce gris. Les lettres sont maintenant retirées avant cette estimation (le verso, plage plus large, reste détecté). Mesure sur une page d'essai à 31 % : fond sous le paragraphe 242 → 246, comme le reste de la page ; verso effacé comme avant ; texte inchangé. Nouveau test `t_transparence_nuage.py` (échoue sur la 0.13.80).

## 0.13.80

- **Fenêtre « Numériser » : le texte n'est plus coupé.** Quand on choisissait le chargeur automatique, la ligne « Avant de lancer : vitre vide… » (et la remarque sur le recto-verso) apparaissait sans que la fenêtre grandisse : le texte était coupé et il fallait agrandir la fenêtre à la main. La fenêtre prend maintenant la hauteur nécessaire dès qu'une ligne apparaît. Nouveau test `t_scan_fenetre.py` (il échoue sur la 0.13.79 et la 0.13.78).

## 0.13.79

- **Transparence du papier : les aplats de couleur ne sont plus effacés.** Sur une page d'essai (encadré à fond bleu pâle), le curseur éclaircissait le bas du fond bleu (jusqu'à +8 niveaux de rouge) parce qu'il le prenait pour un verso. Le verso qui transparaît est un gris neutre ; un fond coloré est nettement plus saturé que le papier de la page : les zones nettement plus colorées que le papier sont maintenant protégées (nouvelle mesure `paper_saturation`, qui évite de tout protéger sur un papier crème ou jauni). Mesure sur la page de l'essai : écart sur le bas de l'encadré 8 → 0 ; l'effacement du verso est inchangé (variation 0,23 → 0,06 à 63 %). Nouveau test `t_transparence_aplat.py` (aplat conservé, verso effacé, texte inchangé, aperçu réduit, papier crème ; il échoue sur l'ancien code).
- **L'aperçu de la transparence ressemble un peu plus à la page enregistrée.** L'aperçu travaille sur une image réduite, avec des tailles de filtre fixes en pixels : les lettres fines n'étaient plus épargnées et le fond estimé s'étalait trop. Les tailles suivent maintenant celle de l'image. Écart moyen avec la page enregistrée : 3,0 → 2,8 à 700 px de large, 1,6 → 1,4 à 1 200 px. L'amélioration est modeste : l'aperçu reste un peu plus marqué que le résultat final, surtout très dézoomé.
- Info-bulle et mode d'emploi : les aplats sont cités comme protégés, et on conseille de monter peu le curseur (quelques pour cent suffisent souvent).

## 0.13.78

- **Rappel « vitre vide » du scan au chargeur plus lisible** : il était écrit dans la couleur des traits de bordure (gris très pâle, difficile à lire) ; il prend maintenant la couleur normale du texte (le gras sur « vitre vide » reste). Même correction pour la note sous « Taille sur la feuille » du volet d'impression (bandes blanches, sans bordure).
- **Essais réels notés** (sur la 0.13.77, après la découpe en fichiers) : scan à plat et au chargeur (recto-verso semi-automatique) corrects ; impression recto-verso d'un document de 2 pages sur imprimante réseau correcte ; ouverture d'un PDF fictif de 150 pages (3,3 Mo) : environ 4 à 5 s de chargement avec fenêtre d'attente, aucun gel ni affichage abîmé. Le fichier est léger : des scans de 300 ppp à 150 pages seront plus lents, avec la même fenêtre d'attente.

## 0.13.77

- **Découpe du code, étape 3 : l'impression a son fichier.** Les 11 méthodes d'impression de la fenêtre (volet d'impression, aperçu, page d'essai, envoi à la file, impression finale) passent dans `pdf_print_ui.py` (560 lignes), par héritage (`PrintMixin`) ; le code est inchangé. `pdf_page_picker.py` passe de 4 790 à 4 380 lignes (9 270 avant la découpe). Aucun changement visible. L'installeur copie, met à jour et retire le nouveau fichier.
- **Tests corrigés** (suite de la 0.13.76 : 89 réussis, 1 échec) : `t_scan_annuler.py` réglait le délai d'annulation dans le picker alors que le scan utilise sa propre copie (le logiciel, lui, se comportait comme avant) ; `t_print_e2e.py` de même pour `pdf_print`. Les deux visent maintenant le bon module.

## 0.13.76

- **Découpe du code, étape 2 : le scan et l'étalonnage ont leurs fichiers.** Les 23 méthodes de numérisation (recherche des scanners, profils, plat ou chargeur, recto-verso, relecture, journal `scan.log`) passent dans `pdf_scan_ui.py` (1 060 lignes) et les 5 méthodes d'étalonnage dans `pdf_calib_ui.py` (390 lignes). Le code est inchangé : la fenêtre principale les reçoit par héritage (`ScanMixin`, `CalibrationMixin`). `pdf_page_picker.py` passe de 5 950 à 4 790 lignes. Aucun changement visible. L'installeur copie, met à jour et retire les deux nouveaux fichiers (contrôlé par `t_installeur_modules.py`). Retour possible à la 0.13.75 (visionneuse seule découpée) si besoin.
- Les tests qui remplacent la saisie de texte visent aussi le module du scan.

## 0.13.75

- **Correction de test uniquement** : `t_straight.py` (redressement) plantait parfois (SEGV, code 139) **après** avoir réussi toutes ses vérifications, à la fermeture de Python (vu sur les suites des 0.13.69 et 0.13.74 ; reproduit 1 fois sur 2 en le rejouant). Ce n'est pas un défaut du logiciel : `main()` quitte déjà par `os._exit` pour cette raison. Le test termine maintenant de la même façon. Aucun changement dans le logiciel.

## 0.13.74

- **Nouveau tampon « NUMÉRISÉ ET ENVOYÉ le (date du jour) »** dans la liste des tampons de la visionneuse (onglet Texte) : il pose « NUMÉRISÉ ET ENVOYÉ le 02/11/2026 » avec la date du jour, sans rien à saisir. Même principe que « NUMÉRISÉ le ». Le test des tampons le vérifie.

## 0.13.73

- **Correction de test uniquement** : après la découpe de la 0.13.72, `t_shortcuts.py` (qui vérifie que chaque raccourci listé existe dans le code) ne lisait que `pdf_page_picker.py` et ne trouvait plus les touches de la visionneuse, passées dans `pdf_viewer.py`. Il lit maintenant les deux fichiers. Aucun changement dans le logiciel : suite de la 0.13.72 = 89 réussis, ce seul échec.

## 0.13.72

- **Découpe du code, étape 1 : la visionneuse a son propre fichier.** `PageViewer` (3 200 lignes) quitte `pdf_page_picker.py` pour `pdf_viewer.py` ; le code de la classe est inchangé, seul son emplacement change. `pdf_page_picker.py` passe de 9 151 à environ 5 950 lignes. Aucun changement visible dans le logiciel. L'installeur copie, met à jour et retire le nouveau fichier. Si cette version posait problème, la 0.13.71 reste la version de référence avant découpe.
- **Nouveau test `t_installeur_modules.py`** : chaque module utilisé par l'éditeur doit être copié (installation et mise à jour) et retiré (désinstallation) par `install.sh`. Il détecte l'oubli d'un fichier qui empêcherait l'éditeur de démarrer après installation (vérifié en retirant volontairement `pdf_viewer.py`).
- Les tests qui remplacent la saisie de texte (`ask_text`) visent aussi le nouveau module ; le test des raccourcis lit aussi `pdf_viewer.py` (les touches de la visionneuse y sont maintenant).

## 0.13.71

- **Mode d'emploi : capture du volet d'impression refaite** (elle montrait l'ancien volet, sans aperçu) : réglages à gauche, aperçu et défilement à droite. La capture « page entière » en double est supprimée. Le script `docs/prendre_captures.py` ne l'écrase plus : elle est faite par `docs/prendre_captures_impression.py`.
- **Nettoyage du code** : `pdf_page_picker.py` contenait en double son en-tête et ses imports (122 lignes inutiles, sans effet) : supprimés. Le README annonçait un guide de 41 pages (il en a 48). Plan de découpe du fichier (9 151 lignes) rédigé dans `docs/PLAN-DECOUPE.md` ; rien n'est encore déplacé.
- **Étalonnage de l'imprimante : désormais indiqué « expérimental ».** Il a été essayé sur la vraie imprimante (HP Smart Tank 7300) : le résultat reste moyen (teinte plus verte qu'avec « Forte », qui se rapproche davantage de l'original). Le mode d'emploi et le README le disent ; l'ancienne note « reste à juger sur papier » de la 0.13.12 est donc tranchée.

## 0.13.70

- **« PDF vers ODT » : annuler annule vraiment.** Si on fermait ou annulait la première question (mise en page conservée ou texte simple), le script prenait la réponse vide pour « mise en page » et convertissait quand même. Maintenant, annuler = rien n'est lancé ni créé (bouton « En ODT » de l'éditeur et clic droit « Convertir en ODT »). Nouveau test `t_odt_annuler.py`, vérifié en échec sur l'ancien script.

## 0.13.69

- **Installation sans terminal, même en cas de souci** : si le double-clic sur `install.sh` ne lance rien, le mode d'emploi indique d'abord le clic droit → Propriétés → Droits d'accès → « Autoriser l'exécution… » (nouvelle capture 40, case entourée en rouge). La ligne de commande devient le « dernier recours seulement ». README mis à jour.

## 0.13.68

- **Installation : le double-clic d'abord.** Le mode d'emploi et les README présentent maintenant le double-clic sur `install.sh` dans Dolphin comme méthode normale (il a fonctionné sur toutes les distributions testées : Fedora, Debian 13, Mageia 10). La ligne de commande (`chmod +x install.sh`, `./install.sh`) n'est plus proposée que « si le double-clic ne lance rien ».

## 0.13.67

- **L'aperçu d'impression suit la plage choisie** : avec « Pages de 2 à 2 », il n'affiche que la page 2 (et « Page n de N » devient « pages 2 à 2 sur 3 ») ; la page affichée reste toujours dans la plage. Le cadre de l'aperçu est un peu plus grand que la feuille pour montrer ce qui dépasse (et sera rogné) sans le couper.
- **Mode d'emploi complété** : nouvelles captures (pages fictives) du volet d'impression avec aperçu (sans bordure, puis page entière), de l'étalonnage (« J'ai déjà la feuille numérisée… », feuille refusée), du chargeur vu vide et de la fenêtre d'attente de fin de scan ; captures de la fenêtre de scan et du retournement de pile refaites (rappel « vitre vide ») ; texte sur la qualité Haute (mode photo du pilote), l'aperçu, le sans-bordure. Script `docs/prendre_captures_impression.py`.
- Dans la fenêtre « La feuille n'est pas exploitable », le chemin de la mire gardée s'affiche avec `~`.

## 0.13.66

- **Aperçu d'impression à droite du volet**, inspiré d'un lecteur PDF courant : la feuille A4 telle qu'elle sortira, en grand et nette, avec « Page n de N » et un curseur pour faire défiler toutes les pages. Il se met à jour dès qu'on change « Taille sur la feuille » ou le recto-verso. En plein papier, la partie rognée est grisée (et, hors sans-bordure, une bande estimée à 3 mm montre la marge physique) ; en page entière, on voit les bandes blanches. Il montre la découpe, pas les couleurs corrigées. Remplace la petite miniature de la 0.13.60. Les pages sont préparées une seule fois : le PDF de l'aperçu sert ensuite à l'impression.
- **Intitulés clarifiés** : « Page entière (marges blanches de l'imprimante) » et « Plein papier sans bordure (papier photo, une face, lent) » ; sans sans-bordure possible, « Remplir la page (rogne un peu les bords) ». Info-bulle réécrite : papier brillant imposé par le pilote, une face, lent, plus d'encre.
- Test `t_impression_sans_bordure` étendu (défilement des pages, synchro curseur / case, intitulés, notes).

## 0.13.65

- **Étalonnage : la trame de l'imprimante n'est plus prise pour des rayures.** Le contrôle de la mire lisait des pixels isolés : les points d'encre d'une imprimante à jet d'encre (trame) dépassaient le seuil et faisaient refuser la feuille (« 9 / 13 plages de couleur irrégulières »). Chaque point est maintenant la moyenne d'un petit carré d'environ 1 mm ; de vraies bandes, rayures ou taches sont toujours refusées. Cause établie sur des mires simulées avec de la trame, pas sur ton scan réel : à confirmer.
- **Bouton « J'ai déjà la feuille numérisée… »** dans la première fenêtre de l'étalonnage : lit un fichier (image ou PDF) d'une mire déjà imprimée par le logiciel puis numérisée, sans rien réimprimer. « Choisir un autre fichier… » est aussi proposé dans la fenêtre « La feuille n'est pas exploitable ».
- **Mire refusée gardée** : la numérisation refusée est copiée dans `~/.config/dolphin-scripts/etalonnage-derniere-mire.png`, et le journal d'impression note la dispersion mesurée de chaque plage.
- Nouveau test `t_calib_fichier`.

## 0.13.64

- **Rappel avant un scan au chargeur** : dans la fenêtre « Numériser », une ligne discrète apparaît quand la source est le chargeur (« vitre vide, capot fermé, pile calée contre le fond, sans agrafe ni trombone. Une feuille oubliée sur la vitre peut faire passer des pages en trop ») ; la consigne de retournement du recto-verso semi-automatique ajoute « Vérifiez aussi que la vitre est restée vide ». Cause constatée sur un scan réel : une feuille restée sur la vitre avait fait numériser des pages en trop, blanches ou striées.
- Le test `t_scan` vérifie que la ligne est visible avec le chargeur et cachée avec la vitre.

## 0.13.63

- **Petites fenêtres d'attente en fin de scan** : après « Vérifier la transparence après le scan », une fenêtre « Finition des pages numérisées (bords, sens, redressement) » reste affichée tant que les traitements automatiques travaillent, puis une autre « Préparation de la vérification de la transparence » pendant que la fenêtre se construit. Plus de trou sans rien à l'écran entre la fin du scan et la fenêtre de transparence.
- Nouveau test `t_attente_scan`.

## 0.13.62

- **Chargeur vu vide** (« Document feeder out of documents ») : le logiciel ne tente plus l'autre connexion du scanner (l'USB répondait alors « Error during device I/O » et cachait le vrai message). Une fenêtre demande de recaler la pile (attendre l'arrêt, la retaper, la pousser au fond) puis « Réessayer » sur la même connexion ; « Annuler » arrête.
- **Journal des scans** `~/.config/dolphin-scripts/scan.log` : une ligne par appel de `scanimage` (arguments, durée, code de retour, dernières lignes de message). Réduit au-delà de 300 Ko.
- Nouveau test `t_scan_chargeur_vide`.

## 0.13.61

- **« Remplir la page » verrouille le recto-verso** quand le pilote propose le sans-bordure : la liste passe sur « Non (une face) », devient grisée, et son info-bulle explique pourquoi (le sans-bordure n'existe qu'en une face ; pour le recto-verso, choisir « Page entière »). Elle se déverrouille en repassant en « Page entière ». Seul ce réglage est verrouillé : la qualité et les copies restent libres, le pilote ne les impose pas.
- Texte du volet corrigé : le papier brillant demandé n'est pas le « mode photo » de la qualité ; c'est un type de papier imposé par le pilote (plus lent, plus d'encre).

## 0.13.60

- **Sans bordure qui marche réellement** (constaté sur une HP Smart Tank 7300) : avec « Remplir la page » en une face, le logiciel envoie `PageSize=A4.FB` **et** `MediaType=Glossy`. Le pilote HP ne supprime les bords que sous un type de papier photo ; avec `A4.FB` seul les bords restaient blancs. Impression plus lente (mode photo) et plus d'encre : le volet l'indique.
- **Recto-verso décoché automatiquement** quand on choisit « Remplir la page » et que le pilote propose le sans-bordure (le recto-verso l'interdit) ; la note du volet le dit et on peut le recocher.
- **Aperçu avant impression** : bouton « Aperçu de la première page » dans le volet. En « Page entière », bandes blanches visibles ; en « Remplir la page », la zone rognée est grisée et, hors sans-bordure, une fine bande (≈ 3 mm, estimation) montre la marge physique. Il se met à jour quand on change de réglage. Il montre la découpe, pas le rendu des encres.
- Test `t_impression_sans_bordure` étendu (papier brillant, recto-verso automatique, aperçu).

## 0.13.59

- **Impression sans bordure.** « Remplir la page » demande maintenant au pilote le format sans bordure (`A4.FB` sur les pilotes HP, `A4.Borderless` sur les files sans pilote) quand la file le propose et que l'impression est sur une seule face : plus de liseré blanc. En recto-verso le pilote l'interdit : le volet l'indique sous le choix « Taille sur la feuille » (une feuille par face pour une page pleine).
- **Qualité « Haute » = vrai mode photo.** Le logiciel lit les réglages du pilote et utilise son `OutputMode` (`Photo`, sinon `Best`) ; « Brouillon » utilise `Draft`/`Fast` s'il existe. Sans réglage propre, il garde `print-quality` comme avant.
- Nouveau test `t_impression_sans_bordure`.

## 0.13.58

- **Curseur « Atténuer le grain »** (fenêtre « Filtres et luminosité ») : lisse le grain du papier et du scan (marbrures, petits points, carrés de compression JPEG) là où la page est plate ; là où un bord net apparaît (lettres, traits), l'original est gardé. Les couleurs ne changent pas. Annulable, remis à zéro par « Réinitialiser », et inclus dans « Appliquer ces réglages à toutes les pages ». Mesuré sur un scan réel de 2424 x 3471 : environ 5 secondes par page.
- Nouveau test `t_grain`.

## 0.13.57

- **Impression : choix « Taille sur la feuille ».** *Page entière* (comme avant) ou **Remplir la page** : la page est agrandie jusqu'à couvrir toute la feuille et le logiciel n'ajoute plus aucune marge (les contours blancs d'une page scannée à fond coloré disparaissent) ; quelques millimètres sont rognés sur les bords. L'imprimante garde sa marge physique de quelques millimètres, sauf impression sans bordure. Le choix est mémorisé. Vaut pour « Imprimer » de la fenêtre principale et de la visionneuse.
- Nouveau test `t_impression_remplir` (PDF réels : coins et bords verts en « Remplir », marges blanches en « Page entière »).

## 0.13.56

- Aucun changement de fonctionnement : le test `t_scan` est adapté à la case « Vérifier la transparence après le scan », qui est désormais toujours proposée dans la fenêtre « Personnalisé… » (le test exigeait qu'aucune case ne soit visible quand le scanner n'annonce ni recto-verso ni format).

## 0.13.55

- **« Vérifier la transparence après le scan »** : nouvelle case (décochée par défaut, mémorisée avec les réglages personnalisés) dans la fenêtre « Personnalisé… ». Une fois le scan fini (et, en recto-verso semi-automatique, les pages intercalées et les versos blancs traités), une fenêtre montre l'**original à gauche et le résultat à droite**. « Précédente / Suivante » parcourt les pages du scan, le curseur règle la transparence en direct (calcul sur une version réduite, la fenêtre reste fluide), puis « Appliquer à toutes les pages » corrige tout le scan (barre de progression, « Restaurer » par page) ou « Garder tel quel » ne change rien. L'info-bulle conseille un essai sur une seule feuille.
- La fenêtre attend la fin des traitements automatiques du scan (nettoyage des bords, orientation, redressement) avant de s'ouvrir, pour ne pas voir son travail remplacé ensuite.
- Mode d'emploi : nouvelle capture et description. Nouveau test `t_transparence_scan`.

## 0.13.54

- **Recto-verso semi-automatique : plus d'échec entre les deux passes.** Le scanner répondait « Device busy » au lancement des versos (il n'avait pas fini la passe précédente) ; le logiciel cherchait alors les autres noms du scanner, ce qui figeait la fenêtre jusqu'à 30 secondes, puis affichait « La numérisation a échoué ». Maintenant, sur « occupé », il réessaie le même nom toutes les 3 secondes (10 essais, fenêtre « Scanner occupé » avec bouton Annuler) avant d'abandonner, et la recherche des autres noms ne bloque plus la fenêtre.
- Nouveau test `t_scan_occupe`.

## 0.13.53

- **Transparence du papier** (fenêtre « Filtres et luminosité ») : un curseur atténue le verso qui se voit à travers une feuille fine. Ce qui est à peine plus foncé que le papier de son voisinage reprend la couleur du papier ; le texte, les écritures plus foncées et les **traits droits longs (tableaux, cadres) sont protégés**. Aperçu en direct, annulable, remis à zéro par « Réinitialiser ».
- **Bouton « Appliquer ces réglages à toutes les pages »** : filtre, luminosité, contraste et transparence trouvés sur une page sont donnés à toutes les autres, après confirmation (« Restaurer » par page pour revenir en arrière ; le redressement n'est pas touché).
- **Tableaux mieux rendus en automatique** : les filtres Auto assombrissent les traits droits fins et pâles (continus sur au moins 3 % de la page) pour que les lignes de tableau ressortent ; les lettres ne changent pas.
- **Nouvel outil « Tableau »** (onglet Annoter) pour redessiner un tableau dont les traits ont disparu : nombre de colonnes et de lignes, tracé du cadre, puis chaque trait (séparation ou côté du cadre) se tire à la souris avec Sélection pour reproduire exactement les écarts. Épaisseur jusqu'à très fin, opacité réglable, couleur au choix ; « Répartir à égale distance » ; un trait ne dépasse pas ses voisins ; opacité uniforme même aux croisements.
- Mode d'emploi : nouvelles captures (pages fictives) et section « Redessiner un tableau » ; script `docs/prendre_captures_tableau.py`. Nouveaux tests `t_transparence` et `t_tableau`.

## 0.13.52

- **La fenêtre de progression du scan indique le mode** : « Source : chargeur automatique » ou « Source : vitre » et, en recto-verso semi-automatique, « Passe 1 sur 2 : les rectos » puis « Passe 2 sur 2 : les versos ». Purement informatif.
- Mode d'emploi : captures du recto-verso semi-automatique avec des pages fictives (fenêtre « Personnalisé… » avec la case, message « retournez la pile », progression, grille intercalée) ; nouveau script `docs/prendre_captures_scan.py`.
- Le test `t_recto_verso_semi` vérifie la ligne de mode.

## 0.13.51

- **Recto-verso semi-automatique (2 passes)** pour un chargeur qui ne numérise qu'une face. Dans la fenêtre « Personnalisé… », une case apparaît quand une source « chargeur » est choisie et que le scanner n'annonce pas de recto-verso automatique ; son info-bulle explique pourquoi et comment. Principe : passe 1 = les rectos ; le logiciel demande de retourner la pile d'un bloc (sans changer l'ordre) et de la remettre ; passe 2 = les versos, qui sortent à l'envers : ils sont remis dans l'ordre et intercalés (recto 1, verso 1, recto 2, verso 2…) à la place des rectos. Si le nombre de rectos et de versos diffère, les deux nombres sont affichés et vous choisissez d'intercaler quand même (pages en trop à la fin) ou d'arrêter. Le réglage est mémorisé avec les réglages personnalisés.
- **Versos blancs signalés, jamais retirés d'office.** Après l'intercalage, seuls les versos sont examinés ; s'il y en a de vraiment vides (poussière et ombre de bord ignorées), une question liste leurs positions : « Tout garder » (par défaut) ou « Retirer ces pages ». Un verso qui porte seulement un numéro de page ou un tampon n'est pas compté comme vide.
- Nouveaux tests `t_page_blanche` et `t_recto_verso_semi`.

## 0.13.50

- **Petit trait sombre en bas de page retiré.** Sur le contrat de stage, un tiret noir restait à la toute dernière ligne du bas, à gauche, sur presque toutes les pages (reste du trait du scanner, ramené au bord par le redressement). Un dernier passage de propreté, après le nettoyage des bords et après le redressement, retire les tirets sombres qui touchent le bord de la page (dans le 1,2 % extérieur, quelques pixels en général). Un bandeau ou un cadre sombre collé au bord, une page sombre ou une photo ne sont pas touchés ; le journal du redressement note ce qui a été retiré.
- Nouveau test `t_tirets_bord`.

## 0.13.49

- **Journal du redressement automatique** pour comprendre pourquoi une page reste de travers : `~/.config/dolphin-scripts/redressement.log`. Pour chaque page : taille de l'image, nombre de points sombres, angle mesuré, netteté du pic, décision (redressée de X° ou la raison précise du refus : pas assez de texte, pic peu net, angle sous 0,3°), puis angle restant mesuré sur le résultat, et si le résultat a été appliqué ou écarté (page retouchée entre-temps). Le journal note aussi les demandes mises en attente derrière l'orientation automatique. Aucun contenu de document : seulement des numéros, des tailles et des angles. Remis à zéro au-delà de 200 Ko.
- Nouveau test `t_journal_redressement`.

## 0.13.48

- **Fenêtre d'installation : le numéro de version n'est plus coupé.** Dans la bande de gauche, « Boîte à outils Dolphin 0.13.xx » était trop long et la fin disparaissait. Le nom reste sur une ligne, « Version 0.13.xx » passe sur la suivante, et le titre peut revenir à la ligne au lieu d'être coupé.
- **Numéro de version dans la barre de titre** de l'éditeur (« … — Éditeur de PDF avancé · version 0.13.48 ») et de la visionneuse, pour voir d'un coup d'œil quelle version est ouverte (utile quand on garde l'application ouverte entre deux versions).
- Nouveau test `t_titre_version`.

## 0.13.47

- **Plus de gel de la fenêtre après un scan.** Le nettoyage automatique des bords (environ une seconde par page en 300 ppp : détection, marques, enregistrement) se faisait dans le fil principal : pendant que les vignettes apparaissaient, la fenêtre se figeait plusieurs secondes sur une pile de pages. Il est maintenant fait en arrière-plan ; les vignettes se mettent à jour au fur et à mesure, puis l'orientation et le redressement automatiques partent (dans le même ordre qu'avant, sur les pages nettoyées).
- Nouveau test `t_bords_fond` (6 pages en 300 ppp : l'appel rend la main tout de suite, la fenêtre reste réactive, les bords sont bien nettoyés).

## 0.13.46

Toujours le contrat de stage (chargeur, papier vert) : un trait noir restait tout en bas de chaque page, et certains défauts reviennent au même endroit sur toutes les feuilles.
- **Trait du bas en morceaux retiré.** Une feuille un peu penchée dans le chargeur laisse un trait sombre fin, interrompu, à quelques pixels du bord (il ne couvrait que 14 % de la largeur, donc passait sous le seuil). Tout au bord (3 pixels, ou 0,3 % de la page), un trait couvrant seulement 10 % de la ligne est maintenant retiré. Le texte et le pied de page (trait épais + « Page N ») ne sont pas touchés.
- **Rogner : case « Appliquer le même cadre à toutes les pages ».** Dans la fenêtre « Rogner la page », cette case reprend le cadre validé, à la même place, sur toutes les autres pages (confirmation d'abord, « Restaurer » par page pour revenir en arrière). Pour les défauts difficiles à corriger en automatique ; « Gommer » avait déjà « Sur toutes les pages (même zone) » pour une trace d'agrafe, par exemple.
- Vocabulaire corrigé : les bandes blanches viennent du fond du chargeur, pas de la vitre.
- Nouveaux tests `t_trait_bas` et `t_rogner_toutes`.

## 0.13.45

Suite du contrat de stage sur papier vert : il restait de fines bandes presque blanches (fond blanc du chargeur) de chaque côté, avec des bords un peu penchés.
- **Bandes blanches retirées sur papier coloré.** Le nettoyage automatique des bords repère maintenant les bandes presque blanches collées à une feuille colorée et les coupe, à la largeur de la plus large (une feuille un peu penchée laisse une bande en biseau). Rien ne change sur papier blanc ou gris ; une bande de plus de 6 % de la page n'est pas touchée.
- Nouveau test `t_bandes_blanches`.

## 0.13.44

D'après le même contrat de stage (papier vert) : des bandes blanches en biseau apparaissaient de chaque côté des pages redressées.
- **Redressement sur papier coloré.** Le redressement (automatique ou bouton « Redresser ») agrandissait la page avec des coins blancs, visibles sur une feuille verte. Sur un papier coloré, la page est maintenant recadrée au plus grand rectangle droit contenu dans la feuille tournée (environ 1 % de moins sur chaque côté pour 0,5° de redressement). Sur papier blanc, rien ne change.
- Nouveau test `t_redresse_couleur`.

## 0.13.43

D'après un contrat de stage (8 pages recto-verso sur fond vert, chargeur) dont le bas des pages était coupé au nettoyage automatique des bords :
- **Pied de page protégé.** Un gros trait de pied de page suivi de « Page N » était pris pour un trait de scanner : le trait et le numéro disparaissaient. Un trait n'est maintenant retiré que s'il n'y a que du papier entre lui et le bord ; s'il y a de l'encre entre les deux, c'est du contenu.
- Nouveau test `t_pied_page` (fond vert et fond blanc ; un vrai trait de scanner fin est toujours retiré).

## 0.13.42

- **Nom « Boîte à outils Dolphin »** repris partout : archive `Boite-a-outils-Dolphin-X.Y.Z.zip` (même nom de dossier), titres des README, en-tête de `install.sh`. Les dossiers internes et `~/.config/dolphin-scripts` ne changent pas (une installation existante continue de marcher).
- **Scan « Personnalisé… » demandé une seule fois** : les réglages (source, mode, résolution, format, recto-verso…) sont gardés tant que ce choix reste sélectionné ; chaque clic sur Scanner numérise alors tout de suite. Changer de choix les oublie, y revenir les redemande. Une info-bulle les résume. Valable pour la session.
- **Après « Enregistrer » / Ctrl+S** : même petite fenêtre que « Créer le PDF » (Continuer à travailler par défaut, Ouvrir avec Okular si installé, Fermer), avec une case « Ne plus me le proposer » valable pour la session. « Créer le PDF » inchangé.
- Nouveau test `t_scan_okular`.

## 0.13.41

D'après la même facture de contrôle technique, où le nettoyage donnait un résultat moins bon que l'original :
- **Scan déjà propre = traitement léger.** Quand la page est déjà propre (papier presque blanc, pas de voile ni de bandes teintées) et que les couleurs sont gardées, le logiciel se contente de ramener le blanc du papier à 100 % et de renforcer un peu le trait. Les **titres grisés, le logo du filigrane et les demi-teintes restent tels que scannés** (le nettoyage complet les assombrissait de façon tachetée et estompait le filigrane). Les scans sales (voile, ombres, fonds teintés, papier jauni) gardent le nettoyage complet.
- **Trait de scanner collé au bord** : le trait interrompu n'est retiré que tout au bord de la page (moins de 2,5 %) ; plus loin, il doit être presque continu. Ce réglage de la 0.13.40 avait fait échouer `t_streak2`, corrigé ici.
- Nouveaux contrôles dans `t_couleur` : scan propre reconnu, titre grisé et filigrane gardés.

## 0.13.40

D'après une facture de contrôle technique (marge de droite mangée, logo central qui disparaît) :
- **« Nettoyer les bords » ne coupe plus le bord droit des cadres.** Le trait noir de droite des tableaux et cadres (collés à 1,5 cm du bord) était pris pour un trait de scanner : 17 mm de contenu disparaissaient. Sur les côtés, un trait noir doit maintenant être presque continu (70 % de la hauteur) pour être retiré ; en haut et en bas, une ligne de texte, même coupée par le bord de la page, n'est plus prise pour un trait (le bas de page n'est plus rogné inutilement).
- **Logos et filigranes très pâles reconnus.** Le réglage automatique des couleurs repère aussi un logo ou un filigrane presque incolore (vert très clair, gris-vert) par son écart de teinte avec le papier : la page reste alors en couleur et le logo est gardé au lieu d'être blanchi. Un papier jauni uniforme n'y change rien (une lettre noir et blanc reste en gris).
- `t_couleur` : cadres près du bord, filigrane pâle.

## 0.13.39

D'après la comparaison original / retouché d'une facture scannée :
- **« Nettoyer les bords » ne mord plus sur un bord propre.** Le « Rogner en plus » (2 mm) ne s'applique plus que s'il y a une bande ou un trait de scanner à retirer sur ce bord ; un bord sans défaut n'est pas rogné. Le contenu pâle (logo orangé, bandeau) est aussi protégé : le bas de la page (logo « ad », cadre) n'est plus coupé.
- **Texte net en couleur** : trait fin de l'original, sans le flou, la graisse et le halo clair autour des lettres sur les zones bleues. Le texte noir n'est plus mélangé avec le calque couleur.
- **Fonds colorés refaits d'un seul tenant** : la teinte est reconstruite sans le texte (fermeture morphologique), les bandes bleues sont continues de haut en bas avec des bords nets.
- **Tampon** : couleur pleine, sans mouchetures grises, bords nets.
- `t_couleur` : bord propre non rogné.

## 0.13.38

Rendu couleur rapproché de l'original (« l'original en mieux »), réglé sur un scan 300 dpi de facture :
- **Bords nets pour les bandes de couleur** (elles étaient floues et délavées) : la teinte des fonds est lissée avec un filtre médian, qui garde les bords et efface le texte, les points et le texte vu par transparence au verso.
- **Texte au trait fin de l'original** (il était épaissi et un peu flou) sur les scans propres en couleur.
- Papier blanc, tampon et logos inchangés.

## 0.13.37

- **« Couleurs » devient une simple case à cocher** dans « Nettoyer et rogner » : « Couleurs : choix automatique », cochée par défaut (couleur si la page en a, gris sinon). Décochée, toutes les pages passent en niveaux de gris. Remplace le menu déroulant de la 0.13.34. Aide, mode d'emploi, README, captures et `t_couleur` mis à jour.
- **Rendu couleur affiné** (réglé sur un scan 300 dpi de facture) : les fonds colorés sont repris plus fidèlement, avec une teinte un peu plus nette que l'original (bandes bleues, bandeau orangé de l'en-tête) ; le **tampon** coloré, même pâle ou en demi-teintes, est conservé plein au lieu de rester tacheté de gris ; logos intacts.

## 0.13.36

- **Fonds colorés conservés, y compris les très grands.** Sur une vraie facture scannée, les larges bandes bleutées (plusieurs centimètres) étaient encore prises pour du papier et disparaissaient : seul un peu de bleu restait en bas. Le papier est maintenant estimé sur la page entière, et la teinte des fonds est reprise presque telle quelle (un peu plus propre et uniforme). Vérifié sur un scan 300 dpi de facture.

## 0.13.35

- **Nettoyage couleur : les fonds colorés sont gardés, au lieu d'être blanchis.** Sur une facture, le bandeau bleu reste bleu, mais uniforme (sans taches ni voile), avec le texte noir par-dessus, bien lisible ; le papier redevient blanc ; logos et tampons gardent leur couleur. En « Niveaux de gris », le fond reste blanchi. (Correction de la 0.13.34, qui blanchissait ces fonds.) Textes d'aide, mode d'emploi, README, captures mis à jour ; `t_couleur` vérifie le bandeau, le papier blanc et l'uniformité.

## 0.13.34

D'après une facture à logos et fonds colorés :

- **« Nettoyer les bords » ne rogne plus les logos.** Un logo ou un bandeau collé au haut de la page (celui de la facture) était pris pour un trait de scanner et coupé. Un vrai trait de scanner est fin (1,5 mm au plus) : une suite plus épaisse de lignes sombres est maintenant du contenu, on n'y touche pas.
- **Nettoyage couleur refait, et automatique.** Le texte et le fond viennent du nettoyage en gris (texte noir bien net, fond blanc, **bandeaux de couleur pâle blanchis**) ; la couleur n'est reprise que là où elle est franche : logos, aplats, **tampons même pâles**. Le réglage **« Couleurs »** de « Nettoyer et rogner » (qui remplace la case « Garder les couleurs ») est **automatique** par défaut : une page qui contient un logo ou un tampon en couleur reste en couleur, une lettre en noir et blanc passe en gris (fichier léger) ; on peut forcer « Garder les couleurs » ou « Niveaux de gris ». Le filtre « Auto (couleurs conservées) » de la visionneuse utilise le même nettoyage.
- **Clic droit sur une vignette : « Dupliquer la page ».** La copie (avec les retouches du moment) se place juste après l'original, cochée comme lui : on peut garder dans le même PDF la page avant ET après retouche.
- **Barre d'outils de la visionneuse : plus de chevauchement.** Chaque bouton est au moins aussi large que son texte avec la police réelle ; quand la fenêtre est plus étroite que la barre, une barre de défilement apparaît au lieu de laisser les boutons se marcher dessus. La fenêtre s'ouvre assez large pour que la barre tienne en entier (dans la limite de l'écran).
- Nouveaux tests : `t_dupliquer`, `t_barre` ; `t_couleur` étendu (détection automatique, fonds colorés, aperçu). Mode d'emploi, README, info-bulles et captures à jour.

## 0.13.33

Mise à jour de la documentation et des textes d'aide, aucune fonction modifiée.

- **README (français et anglais)** : décrivent maintenant le filtre « Auto (couleurs conservées) », la case « Garder les couleurs » et le curseur « Opacité » sur toutes les annotations.
- **Info-bulles du logiciel** : celles de « Filtres et luminosité » et de « Nettoyer et rogner » (barre d'outils et visionneuse) ne disaient plus la vérité (« les pages passent en niveaux de gris ») ; elles parlent maintenant de « Garder les couleurs ». L'en-tête d'aide du programme cite l'opacité et les coches.
- **Mode d'emploi** et captures : la fenêtre « À propos » affiche la bonne version.

## 0.13.32

- **Nettoyer en gardant les couleurs.** Dans « Nettoyer et rogner », une case **« Garder les couleurs »** (sous « Netteté ») blanchit le fond et renforce le contraste **sans passer la page en niveaux de gris** : logos, tampons et textes colorés gardent leur teinte (le papier jauni devient blanc). Cochée ou non, l'aperçu « Avant / Après » le montre. Par défaut, rien ne change : la netteté reste en gris.
- **Nouveau filtre « Auto (couleurs conservées) »** dans « Filtres et luminosité » : le même nettoyage, en couleur. Les très grands aplats de couleur (plus de 3 cm environ) peuvent être éclaircis ; pour une photo, garder « Original ».
- **Correction d'un défaut ancien d'aperçu** : quand deux réglages se suivaient en moins d'une seconde (par exemple deux cases cochées l'une après l'autre dans « Nettoyer et rogner », ou un changement de filtre rapide), l'image pouvait rester sur le réglage précédent. Corrigé.
- **Mode d'emploi et captures** : la capture « Annoter » montre l'outil Trait avec son curseur « Opacité » (celle de « Texte » aussi) ; les deux nouveautés ci-dessus sont décrites ; captures et dossier `screenshots/` refaits.
- Nouveau test `t_couleur` (couleurs conservées, papier blanchi, aperçu, filtre, réglage changé aussitôt).

## 0.13.31

Mise à jour de la documentation, aucune fonction modifiée.

- **Mode d'emploi** : toutes les captures d'écran sont refaites avec la version actuelle (celles de « Annoter », « Texte », « Gommer », « Finitions », « À propos », etc. dataient d'avant l'opacité). Le texte précise ce qui reste modifiable d'une page à l'autre (texte, tampon, coche, signature, forme : modifiables quand on revient avec ← / →, « fondus » dans l'image quand on quitte l'onglet Annoter, change de retouche ou ferme la visionneuse) et le réglage d'opacité.
- **Dossier `screenshots/`** (images du README) : remis à jour avec les nouvelles captures.

## 0.13.30

- **Opacité réglable sur toutes les annotations** : le curseur « Opacité » existait pour les traits, flèches, rectangles et ellipses ; il sert maintenant aussi pour le **texte**, les **tampons**, les **coches/croix**, les **signatures** et le **surligneur**. À 100 %, rien ne change. Utile pour qu'un texte ajouté (date, nom) s'accorde avec l'encre grise d'un courrier. Le **masquage** reste toujours opaque (un masque transparent laisserait lire ce qu'il doit cacher).
- La **flèche** est dessinée d'un seul tenant : la pointe et le trait ne se superposent plus (l'opacité était plus foncée à la jonction).
- Le **texte épaissi** (après « Corriger le texte ») garde lui aussi une opacité uniforme.
- **Ménage du code** : imports inutilisés retirés des huit modules extraits (aucun changement d'usage).
- **Tests** : cinq tests ne dépendaient plus que de fichiers de la machine de développement ; ils utilisent maintenant des fichiers fournis dans `tests/auto/data/` (`t_bad`, `t_sigthick`, `t_skew`, `t_review`, `t_calib_e2e`). `t_summary` accepte les ligatures de certaines polices (« ﬁ »). Le test `t_crop_shot` (qui lisait un document personnel) est supprimé. Nouveau test `t_opacite`.

## 0.13.29

Version de ménage : aucune nouvelle fonction, le code est **déplacé sans être modifié**.

- `pdf_page_picker.py` passe de 14 022 à environ 8 300 lignes : huit blocs indépendants sont sortis dans leurs propres fichiers, dans le même dossier `scripts/` :
  `pdf_ui.py` (thème, styles, icônes, info-bulles, fenêtre d'attente, boîtes de saisie), `pdf_render.py` (rendu des pages),
  `pdf_fixtext.py` (« Corriger le texte » : polices et mots), `pdf_scanclean.py` (nettoyage des scans, plis, bords, sens, inclinaison),
  `pdf_annot.py` (filtres, annotations, signatures), `pdf_grid.py` (cartes de pages, liste « Ordre final »),
  `pdf_canvas.py` (zone d'image de la visionneuse, protection des fenêtres), `pdf_dialogs.py` (fenêtres : signatures, masquage, nettoyer et rogner, redresser, export, raccourcis, finitions, sécurité).
- L'installeur copie (et la désinstallation retire) les huit nouveaux fichiers avec les autres modules de l'éditeur.
- Les noms restent accessibles par `pdf_page_picker`, comme avant : rien ne change à l'usage.
- La visionneuse et la fenêtre principale (les deux gros blocs) restent entières ; leur découpe est possible plus tard.

## 0.13.28

- **Fenêtre du résumé : la discussion est plus grande et réglable.** Le résumé et la zone questions/réponses/avis sont séparés par une **poignée à glisser** à la souris. À la première réponse, la zone de discussion prend la moitié de la fenêtre (qui s'ouvre aussi plus haute : 900 × 820). Le bandeau d'avertissement n'est plus répété à l'écran (il reste dans le PDF).
- **Citations mieux vérifiées** : un extrait avec des « … » entre deux morceaux, ou dont le libellé et le chiffre sont séparés par les cellules d'un tableau (« Coût total… 236,28 €* »), n'est plus refusé à tort. Un extrait **recomposé** avec des mots pris à des endroits éloignés de la page reste refusé.
- **« Réponse peu sûre »** : si au moins un extrait cité n'existe pas tel quel, un bandeau rouge le dit en tête de la réponse (cas vu : « durée de 8 ans » attribuée à une personne).
- **Consignes de l'IA** : ne rattacher une information à une personne que si le texte le fait explicitement ; pour une demande de différence, donner les deux valeurs puis l'écart ; citer des phrases entières, sans « ... ».
- **Mode d'emploi** : la capture de la fenêtre du résumé est refaite (tableaux colorés, discussion, avis ; exemple fictif).
- Limite connue : si « 8 ans » figure ailleurs dans le texte (par exemple « 8 ans » pour autre chose), le contrôle des chiffres ne le voit pas ; c'est l'extrait douteux qui alerte alors.

## 0.13.27

Corrections d'après tes essais de la 0.13.26.

- **Avis : plus d'affichage brut `{'page': 2, 'texte': …}`** dans les questions à poser (le modèle renvoyait des objets, le texte est maintenant extrait). Les formulations voisines d'une même vigilance (« cotisation variable et révisable » / « révisable et variable… ») sont fusionnées avec leurs pages. L'assistant reçoit en plus les **chiffres clés et anomalies déjà relevés** (taux 0,24 % / 0,20 %, numéros proches…) et la consigne de comparer les personnes ou contrats et de signaler les protections courantes **non mentionnées** (perte d'emploi).
- **Plusieurs questions collées d'un coup** (ce qui arrive quand on colle une liste dans le champ, les retours à la ligne disparaissent) : elles sont **séparées sur les points d'interrogation** et traitées **une par une** (« question 2 sur 5 »), chacune avec sa réponse. C'est plus fiable que de les mélanger : l'assistant avait fait une réponse commune et manqué le rapprochement « arrêt maladie » et « incapacité temporaire ».
- **Citations : comparaison tolérante** : les signes parasites d'un scan (« 0,20 %** », « 236,28 €* », tirets, apostrophes) ne déclenchent plus à tort « extrait non retrouvé ».
- **Chiffre inventé détecté** : si la réponse contient un nombre avec unité (« 8 ans », « 283,56 € »…) qui n'existe nulle part dans le texte, un encadré rouge le signale (cas vu : « durée de 8 ans » alors que le texte dit 156 mois).
- La reformulation (« J'ai compris : … ») doit garder tes mots : elle avait ajouté « taux d'intérêt » à une question sur le taux d'assurance (TAEA). Elle connaît aussi les équivalences (arrêt maladie ≈ incapacité temporaire, perte d'emploi ≈ chômage, partir ≈ résilier).

## 0.13.26

- **Bouton « 💬 Avis » dans la fenêtre du résumé** : l'assistant donne son avis sur le document, d'après son seul contenu : ce qui est **plutôt favorable**, les **points de vigilance** (coût variable, écarts entre personnes ou contrats, garanties absentes, chiffres incohérents) et les **questions à poser** à l'assureur ou à la banque, avec la page de chaque point. Un encadré rappelle que c'est un avis, pas un fait : il ne connaît pas les prix du marché et ne donne pas de conseil juridique ou financier.
- **Questions : « non mentionné » au lieu de « je ne trouve pas »**. Quand le texte ne dit pas ce qu'on demande (remboursement anticipé, perte d'emploi dans un certificat d'assurance), l'assistant l'indique clairement puis donne ce que le document dit de plus proche (par exemple les garanties qui existent). Il ne conclut jamais que la chose n'existe pas dans le contrat entier.
- **Résumé : plusieurs personnes**. L'IA reçoit la consigne de nommer chaque personne ou contrat dans l'essentiel et de rattacher chaque montant, âge ou date à la bonne personne (à vérifier sur tes documents, je ne peux pas tester l'IA ici).
- **Doublons** : « La cotisation est prélevée… » et « Les cotisations sont prélevées… » ne font plus qu'un point (singulier/pluriel et accords reconnus) ; deux phrases qui diffèrent par un chiffre restent séparées.

## 0.13.25

- **Résumé : une question libre sur le document.** Sous le résumé, un champ « Une question sur ce document ? » (Entrée ou « Demander »). L'assistant **reformule d'abord ta question** (affichée : « J'ai compris : … ») pour bien en saisir le sens, puis répond **d'après le texte du document**, pas d'après le résumé, avec des **extraits cités mot pour mot** et la page cliquable. Si le texte ne permet pas de répondre, il le dit au lieu d'inventer. Chaque extrait est revérifié dans la page : un extrait qui n'y figure pas est signalé « ⚠️ à vérifier ». Sur un long document, seuls les passages qui parlent du sujet (avec le paragraphe avant et après) sont envoyés à l'IA.
- Sans mémoire : chaque question est indépendante (les réponses s'empilent à l'écran, la plus récente en haut). Le champ est grisé sans l'assistant IA. À tester sur tes vrais documents : la qualité des réponses dépend du modèle, que je n'ai pas pu essayer ici (interface, choix des passages et vérification des citations testés).

## 0.13.24

- **Résumé du document : présentation en couleurs.** Chaque thème a son **tableau** à bandeau coloré (parties 📋 bleu, montants 💶 vert, dates 📅 ambre, garanties 🛡️ violet, révisions 🔄 orange, petites lignes 🔎 rouge), lignes alternées, numéro de page dans sa colonne. Les **chiffres clés** sont des tuiles de couleur (montants, taux, dates, références). Les pictogrammes s'affichent à l'écran ; le PDF exporté garde les couleurs mais pas les émojis (l'impression de Qt ne les rend pas), avec « (!) » à la place de ⚠️.
- **« À contrôler »** : deux numéros presque identiques (par exemple de police) sont signalés avec leurs pages, car l'un peut être mal lu par l'OCR ; les points concernés sont marqués ⚠️.
- Rien d'autre ne change par rapport à la 0.13.23.

## 0.13.23

- **Trait : opacité réglable** (curseur « Opacité », 5 à 100 %) pour s'accorder avec les lignes grises d'un scan ; aussi disponible pour le stylo, la flèche, le rectangle et l'ovale. L'épaisseur et l'opacité se règlent **juste après le tracé** (sans passer par « Sélection ») et sur un trait sélectionné.
- **Trait plus fin** : le curseur d'épaisseur du Trait avance par quarts d'unité, jusqu'à un quart de l'ancien minimum.
- **Masquage automatique de toutes les pages : bouton « Annuler le masquage »** dans la barre d'état de la fenêtre principale (visible une fois la visionneuse fermée). Il remet toutes les pages touchées, et leurs vignettes, dans l'état d'avant le masquage, sans défaire le nettoyage fait avant. Auparavant, « Annuler » et « Revenir à l'original » ne concernaient que la page affichée, et les autres pages restaient masquées.
- **Annuler le scan au chargeur arrête vraiment le scanner** : « Annuler » prévient scanimage proprement (SIGTERM), qui dit au scanner d'abandonner le lot ; il n'est tué qu'après 8 secondes sans réponse. Avant, il était tué d'un coup et le scanner continuait seul à avaler les feuilles. Pendant l'arrêt, la fenêtre affiche « Arrêt du scanner en cours… ».
- **Pliures sur des scans réels à 300 ppp** (réglées sur tes pages brutes du chargeur) : les traits gris plus larges et plus pâles, et les tirets de pli qui traversent une ligne de texte, sont maintenant effacés ; le texte reste intact (vérifié). Le voisinage protégé autour des lettres est plus serré.
- **Marques dans l'angle et au bord** : la barre noire en haut à droite de chaque page du chargeur (collée au bord de la feuille) et les ombres du bord bas sont maintenant blanchies ; la zone surveillée passe de 5 à 8 mm. Une barre pleine, fine, parallèle au bord est blanchie même si elle touche le bord ; le texte coupé par le bord reste protégé.
- **Masquage automatique : plus de « macaron énorme »**. Le mot « signature » au milieu d'une phrase (« …jour de la signature de votre offre… ») créait une zone noire de 668 × 336 px sur du texte ; de même un champ « Adresse » dont la zone recouvrait l'adresse de l'assureur. Une zone proposée (signature, champ illisible) qui recouvre du texte déjà lu est maintenant abandonnée.
- **Résumé du document plus lisible** : « chiffres clés » (montants, taux, dates, références, avec leurs pages), points importants **rangés par thème**, clauses répétées **fusionnées** (« p. 2, 6 »), petites lignes déjà dites retirées, passages mal lus par l'OCR écartés, mise en page en encadrés et colonnes. Deux phrases qui ne diffèrent que par un chiffre ne sont jamais fusionnées.
- Vignettes encore masquées après « Annuler » : je n'ai pas pu reproduire ce défaut (nouveaux tests : annuler le masquage, Restaurer, Revenir à l'original dans la visionneuse puis changement de page : toutes les vignettes redeviennent nettes). Si cela se reproduit, note ce que tu as cliqué.
- Guide : « Gommer » explique les cases « Pli ou traits seulement » et « Sur toutes les pages » ; « Résumer » décrit la nouvelle présentation.

## 0.13.22

- **Annoter : nouvel outil « Trait »** (trait droit) avec un curseur **Épaisseur**. Un trait presque horizontal ou vertical se redresse tout seul ; Maj enfoncé ajoute les angles de 45°. Idéal pour refaire une ligne de tableau qui a bavé. Il se déplace et s'épaissit ensuite avec « Sélection ».
- **L'outil reste actif d'une page à l'autre** dans la visionneuse (Gommer, Rogner, Copier le texte, Texte…) : plus besoin de le re-sélectionner à chaque changement de page.
- **Un texte (ou tout élément posé) reste modifiable** quand on quitte une page puis qu'on y revient avec ← / →, au lieu d'être figé dans l'image.
- **Redressement automatique des scans** (nouvelle case dans les options) : après chaque numérisation, l'inclinaison du texte est mesurée en arrière-plan et la page est redressée (quelques degrés au plus). La case se coche toute seule à la première numérisation avec le **chargeur** ; sur la vitre elle reste décochée tant qu'on ne la coche pas. Une page droite, ou sans assez de texte, n'est pas touchée. « Restaurer » revient en arrière.
- **Nettoyage automatique des bords : les petites marques isolées** (barre courte, traits fins à moins de 5 mm du bord, comme celle vue sur le scan de test) sont maintenant blanchies. Le texte, le contenu et le texte coupé par le bord de la page ne sont jamais touchés.
- **Gommer, deux nouvelles cases** (mode Rectangle) : **« Pli ou traits seulement : garder le texte »** efface les traits fins et longs et le grain gris de la zone sans toucher au texte, et **« Sur toutes les pages (même zone) »** applique la même zone à toutes les autres pages, après confirmation (« Restaurer » par page pour revenir en arrière).
- Limites : testé hors écran avec des pages simulées et ta page de test ; pour un pli qui traverse une ligne de texte, les parties du pli qui touchent une lettre restent (impossible à séparer du trait de la lettre). À essayer sur tes vrais scans.

## 0.13.21

Version de ménage : aucune nouvelle fonction.

- **Tests automatiques rangés dans le projet** (`tests/auto/`, lancés par `bash tests/auto/run_all.sh`) : 48 tests, sans écran ni matériel réel. Les chemins sont relatifs, les faux scanner/imprimante sont fournis. Ce n'est pas utile pour l'usage courant, seulement pour vérifier le logiciel après une modification.
- **Occultation vérifiée** (`t_occultation.py`) : après avoir gommé un mot sur une page texte, le PDF final ne contient plus ce mot, ni dans le texte ni dans le fichier ; seule la ligne gommée est vide, les autres restent lisibles. À savoir : une page retouchée devient une image, donc son texte n'est plus sélectionnable (sauf si on relance la reconnaissance de texte).

## 0.13.20

- **Installeur : la vérification du mot de passe ne peut plus rester figée sur « Vérification… ».** Chaque essai (sudo, puis su) a maintenant un délai maximum ; si le système ne répond pas, le mot de passe est déclaré incorrect et vous pouvez réessayer.
- Limite : je n'ai pas pu reproduire le blocage exact ; la cause réelle reste à confirmer sur votre machine.

## 0.13.19

- **Rogner : le cadre se règle à la souris.** Dans la fenêtre « Rogner la page », on tire un bord ou un coin du cadre pour le déplacer (le curseur change de forme), ou on glisse l'intérieur pour déplacer tout le cadre ; les poignées sont visibles. Les cases Haut, Bas, Gauche, Droite (en mm) se mettent à jour pendant le geste et restent utilisables pour un réglage précis.
- Limite : testé hors écran avec des gestes simulés (bord haut, bord gauche) ; à essayer à la main.

## 0.13.18

- **Nouveaux tampons** (onglet Texte, outil Tampon) : **NUMÉRISÉ**, **NUMÉRISÉ le (date du jour)** (la date est ajoutée automatiquement) et **PAYÉ le… (date à saisir)** (une petite fenêtre demande la date, préremplie avec aujourd'hui). Le tampon **PAYÉ** tout court reste en place, comme REÇU, COPIE CONFORME, À RETOURNER, Date du jour et Texte au choix.

## 0.13.17

- **« Capturer » devient « Rogner », avec réglage fin du cadre.** On trace toujours un rectangle, mais au lâcher de la souris une fenêtre « Rogner la page » montre la page avec le cadre (partie supprimée assombrie) et quatre réglages **Haut, Bas, Gauche, Droite** en millimètres, avec aperçu en direct. « Rogner » valide, « Annuler » laisse la page intacte. Utile après un redressement, pour ôter le blanc laissé par le pivot.
- **Numérisation « Personnalisé… » plus réactive** : une fenêtre « Préparation de la numérisation… » s'affiche dès le clic (avant, rien n'apparaissait pendant la recherche du scanner et la lecture de ses options). La liste des scanners (10 minutes) et leurs options sont retenues pendant la session : les ouvertures suivantes sont presque immédiates. « Actualiser » relit tout.
- **Correction : « Ordre final » ne suivait pas la rotation d'une page** (« Pivoter », orientation automatique) : la vignette restait dans l'ancien sens. Elle suit maintenant.
- Limites : l'attente de la première ouverture vient du scanner lui-même (recherche réseau) ; seule son affichage et les ouvertures suivantes sont améliorés. Testé hors écran, à confirmer sur le matériel.

## 0.13.16

- **Correction : après « Nouveau », « Ordre final » montrait l'ancienne page au lieu du nouveau scan.** Les numéros de pages repartaient de 1, donc le nouveau scan portait le même nom de fichier de travail (`scan-1.png`) que l'ancien, et la miniature déjà mémorisée était réaffichée. Les numéros ne repartent plus de 1 et les miniatures mémorisées (ainsi que l'état « Original » des pages) sont vidées à chaque « Nouveau ».
- Limite : reproduit et corrigé en test (scan, « Nouveau », nouveau scan) ; à confirmer dans votre cas.

## 0.13.15

- **Bords du scan : les traits fins ou interrompus collés au bord sont maintenant détectés.** Le trait noir que la 0.13.14 laissait (1 à 3 pixels de large, parfois pâle ou en pointillé, tout contre le bord) disparaissait dans l'analyse réduite de la page. L'éditeur lit maintenant les 2,5 % extérieurs de la page à pleine définition, ligne par ligne, et coupe jusqu'au dernier trait. Valable pour le bouton « Nettoyer et rogner » comme pour le nettoyage automatique à la numérisation. Même une coupe de quelques pixels est faite (avant, elle était jugée trop petite).
- Limite : vérifié sur des traits fabriqués (gris, pâle, 50 % interrompu, à 150 et 300 ppp) et sans toucher à une page propre ni à du texte à 14 px du bord ; à confirmer sur vos scans.

## 0.13.14

- **Nettoyage automatique des bords des pages numérisées** : nouvelle case « Nettoyage automatique des bords des scans » (cochée par défaut, à côté de l'orientation automatique). Dès qu'une page arrive du scanner (vitre ou chargeur), l'éditeur cherche les bandes noires ou grises et les traits fins laissés sur les bords et les retire. Une page propre n'est pas touchée ; seule la bande détectée est coupée, sans le grignotage supplémentaire du bouton manuel ; une page sombre ou une photo n'est jamais touchée. « Restaurer » rend la page d'origine. Ne concerne que la numérisation, pas l'import de fichiers.
- Limite : vérifié sur des scans fabriqués et un faux scanner ; la détection sur vos vrais scans reste à constater. Si une photo est rognée, décochez la case.

## 0.13.13

- **Nettoyer les bords du scan : le trait noir en retrait est maintenant retiré.** Jusqu'ici seules les bandes collées au bord de la feuille étaient détectées ; un trait fin laissé par le scanner quelques millimètres à l'intérieur (poussière sur la vitre, bord de la feuille) restait. L'éditeur repère maintenant une ligne presque continue sur la hauteur ou la largeur, dans les 7 % extérieurs de la page, et coupe jusqu'à elle. Le texte n'est jamais touché (il ne remplit pas une colonne entière), et le réglage « Rogner en plus » reste disponible.
- Limite : vérifié sur des scans fabriqués (trait noir, gris, pointillé) ; un trait qui ne couvre qu'une petite partie de la hauteur ou qui est très près du texte peut rester. Dans ce cas, « Couper une marge fixe » (mm) règle le problème.

## 0.13.12

- **Copier le texte d'une zone** : nouvel outil « Copier le texte » dans la barre de la visionneuse. On trace un rectangle autour d'un texte ou d'un numéro ; le texte du PDF est lu tel quel, ou lu par OCR sur un scan. Une fenêtre le montre pour vérification (modifiable, avec une case « Retirer les espaces »), puis il est copié dans le presse-papiers et gardé pour l'outil Texte : la boîte « Texte à écrire » s'ouvre déjà remplie au prochain clic, une seule fois (Ctrl + V pour recoller ensuite).
- **Étalonnage de l'imprimante** : bouton « Étalonner cette imprimante… » dans le volet d'impression. L'éditeur imprime une mire de plages de couleur, la fait numériser sur la vitre (couleur, 300 ppp, vitre imposés, avertissement avant le scan), retrouve la feuille grâce aux repères des coins (quel que soit son sens), lit les plages et calcule une courbe par canal rouge/vert/bleu et une saturation. Il montre l'avant/après sur la page de l'utilisateur ; s'il est adopté, le choix « Étalonnée » apparaît pour cette imprimante, à côté des niveaux manuels (inchangés). Un scan coupé, de travers, déformé, trop peu défini ou irrégulier est refusé avec une explication et un nouvel essai.
- Limites : testé avec des scans simulés (la correction ramène l'écart simulé de 7,5 à 0,3 niveau) ; la précision réelle dépend de votre scanner et de votre imprimante et reste à juger sur papier. La mesure passe par le scanner : étalonner avec celui qui sert à numériser les documents. Un seul étalonnage par imprimante (un seul type de papier).

## 0.13.11

- **Scanner : « Échec de la numérisation – open of device airscan:e0… failed: Invalid argument »** : les noms d'un scanner changent d'une session à l'autre (airscan:e0 / e1, réseau ou USB), et le nom mémorisé devenait périmé. Quand un nom ne s'ouvre pas, l'éditeur relit la liste actuelle (`scanimage -L`), retrouve les autres noms du même scanner (pilote HP réseau en premier) et les essaie avant d'afficher une erreur. Le nom qui a marché est mémorisé pour la fois suivante.
- Limite : testé avec un faux `scanimage` ; si aucun nom du scanner ne s'ouvre (éteint, en veille profonde), l'erreur s'affiche toujours.

## 0.13.10

- **Scanner : « Personnalisé… » ouvre tout de suite sa fenêtre de réglages** dès qu'on le choisit dans la liste, sans attendre un clic sur le bouton de numérisation. Si on annule, la liste revient au réglage précédent.

## 0.13.9

- **Signature : curseur « Épaisseur du trait »** dans « Mes signatures ». Il épaissit et fonce le tracé d'une signature numérisée au trait léger (fond transparent conservé), avec aperçu en direct. Le réglage est enregistré avec la signature ; « 0 » redonne l'original, toujours conservé à part (dossier `originaux`). Il suit la signature quand on la renomme et disparaît quand on la supprime.
- Limites : testé sur une signature fabriquée ; sur un scan en basse résolution l'effet est moins net, et un niveau trop haut remplit les boucles.

## 0.13.8

- **Page d'essai des couleurs** : elle imprime maintenant **votre propre page** (la première page cochée, ou la page de la visionneuse) aux quatre niveaux, légendés Aucune, Légère, Moyenne, Forte, au lieu de bandes de couleur : on compare à son document réel.
- **Niveaux de couleur : inchangés.** Essai sur papier : « Forte » donne le meilleur rendu sur un cerfa scanné ; ses réglages sont donc conservés tels quels (un léger bleuté des gris neutres est possible, visible surtout sur une page sans couleur).
- Limite : la page d'essai à partir de votre propre page n'a été vérifiée qu'à l'écran.

## 0.13.7

- **« Plus d'options… »** : une petite fenêtre « Ouverture de la fenêtre d'impression du système… » s'affiche pendant que le système interroge l'imprimante, au lieu de ne rien montrer.
- Limite : l'attente elle-même vient de ton système (CUPS) ; seul l'affichage d'un message est ajouté.

## 0.13.6

- **Impression plus rapide et sans saccades** : chaque page était agrandie à la taille d'un papier en 1200 ppp avant d'être envoyée (14 Mo pour 2 pages, dont des images de 9 600 × 13 500 pixels). Elle garde maintenant sa résolution d'origine : le même travail pèse environ 1 Mo, et l'imprimante n'a plus à recevoir et traiter une image géante.

## 0.13.5

- **Impression : le volet validé était pris pour une annulation** (la fonction qui rend les réglages portait le même nom que celle de Qt qui donne le résultat de la fenêtre). Rien ne partait, sans aucun message. Corrigé : les réglages se lisent par un autre nom et la validation est notée par la fenêtre elle-même.

## 0.13.4

- **Impression** : l'imprimante native de Qt, lente à interroger, n'est plus touchée quand l'envoi se fait par `lp` ; le journal note en plus « volet validé » dès la validation du volet.

## 0.13.3

- **Impression : journal détaillé** dans `~/.config/dolphin-scripts/impression.log` (réglages choisis, pages préparées, commande `lp` envoyée et réponse), et message clair si aucune page n'a pu être préparée au lieu de ne rien faire en silence.

## 0.13.2

- **Volet d'impression** : une petite fenêtre « Préparation de l'impression… » s'affiche pendant la recherche des imprimantes, et la lecture des options de chaque file (recto-verso) n'est faite qu'une fois et plus rapidement abandonnée si la file ne répond pas.
- Limite : la lenteur dépend de ton système (CUPS, réseau) ; je n'ai pu la mesurer que sur un système de test.

## 0.13.1

- **Impression par le volet : envoi direct avec `lp`.** Le volet prépare un PDF et l'envoie à la file choisie avec la commande `lp` (celle qui marchait en ligne de commande), avec copies, recto-verso et qualité. Plus de dépendance à la fenêtre du système, qui ne laissait rien sortir sur certaines files. Si l'envoi échoue, le message d'erreur est affiché et écrit dans `~/.config/dolphin-scripts/impression.log` (une ligne par impression, avec la commande utilisée).
- **Qualité d'impression** : Normale, Brouillon ou Haute (réglage IPP `print-quality`), mémorisée par imprimante ; le pilote peut l'ignorer.
- **« Plus d'options… »** : le journal note si la fenêtre du système a été validée ou fermée sans imprimer, et une imprimante refusée par le système est signalée au lieu de fermer la fenêtre en silence.
- **Info-bulles** : largeur fixe d'environ 300 pixels, avec retours à la ligne (elles s'étiraient sur tout l'écran).
- **Scanner « Personnalisé… »** : la lecture des possibilités du scanner (source vitre/chargeur) est refaite une fois si le scanner n'a pas répondu, et le message gris indique la cause.
- Limites : testé hors écran avec un faux `lp` ; non vérifié sur ta vraie file.

## 0.13.0

- **Un seul bouton « IA »** dans la visionneuse : un clic ouvre un menu (Masquer les données personnelles pour cette page ou toutes, Relire le texte, Traduire, Résumer le document…). Les anciens boutons séparés disparaissent.
- **Résumer le document (IA)** : l'assistant lit toutes les pages, devine le type du document (contrat, courrier, facture, document médical, autre) que vous confirmez ou corrigez, puis vous choisissez la longueur (Court, Normal, Détaillé). Une fenêtre dédiée affiche l'essentiel, les points importants et les « petites lignes à surveiller », avec des numéros de page cliquables, plus une recherche de mots à surveiller faite sans IA. Export en PDF, « Enregistrer à côté du document » (nom-resume.pdf, sans écraser), copie du texte, arrêt possible. Le résumé est signalé comme automatique et à vérifier.
- **Fenêtre « Raccourcis »** (bouton dans « À propos », F1) : liste unique, imprimable sur une page A4 ou enregistrable en PDF ; le Mode d'emploi lit la même liste.
- **Volet d'impression** avant la fenêtre du système : imprimante à nom lisible (doublons de découverte réseau masqués), recto-verso (seulement si la file l'annonce), niveau « Couleurs plus proches de l'original » (Aucune, Légère, Moyenne, Forte) avec page d'essai et mémorisation par imprimante, copies, plage de pages, « Plus d'options… ». La correction ne touche que l'impression, jamais le PDF.
- **Imprimante réseau dont l'adresse a changé** : détection par le modèle, proposition de mise à jour avec explication, droits demandés par le système (l'éditeur ne voit pas le mot de passe), ancienne adresse gardée avec « Annuler la modification ». Un fichier .ppd dont le groupe n'est pas « lp » est aussi repéré et réparable.
- **Scanner « Personnalisé… »** : un nom lisible par scanner, essai automatique des autres pilotes du même scanner si le premier ne s'ouvre pas, Actualiser, ajout d'un scanner réseau par son adresse, Tester (essai en basse définition), réglages nommés enregistrés dans la liste, et **source vitre ou chargeur** (toutes les feuilles du chargeur deviennent des pages). Recto-verso et format du papier : proposés seulement si le scanner les annonce.
- **Mode d'emploi** mis à jour (IA, résumé, raccourcis, impression, scanner) avec deux nouvelles pages de dépannage : « Imprimante réseau : ça ne sort plus ? » et « Scanner : vitre ou chargeur ? ».
- Limites : testé hors écran (faux scanner, fausse imprimante, faux assistant). Non vérifié sur du matériel réel : impression et recto-verso, mise à jour de l'adresse (pkexec), numérisation par le chargeur, qualité du résumé. Les niveaux de couleur sont des valeurs de départ tirées d'un seul essai : choisissez avec la page d'essai. Le résumé porte sur tout le document, pas sur les seules pages cochées.

## 0.12.16

- **Double-clic sur un texte posé : la boîte « Texte à écrire » ne s'ouvre plus à vide.** Cause : un clic à quelques pixels à côté des lettres (le cadre du texte est serré) n'était pas reconnu comme un clic sur le texte ; l'outil Texte posait alors un nouveau texte et ouvrait la boîte de saisie, vide. Un clic ou double-clic à moins de 7 pixels autour d'un texte ou d'un tampon le sélectionne maintenant, et le double-clic ouvre la fenêtre « Modifier le texte » avec le texte déjà écrit.
- Limite : poser un nouveau texte à moins de 7 pixels d'un texte existant n'est plus possible avec l'outil Texte (écartez-vous un peu). Testé hors écran avec de vrais clics.

## 0.12.15

- **Gomme et Capture : cadre de sélection bien visible.** Le petit cadre du thème, presque invisible, est remplacé par un voile rouge clair avec un trait rouge pointillé sur liseré blanc, lisible sur fond clair, sombre ou coloré.
- **Croix, tampon, texte, signature : on pose, puis on ajuste.** Après la pose, le curseur « Taille » agit sur le dernier élément posé (la couleur et la forme, elles, ne touchent que la sélection), sans cadre de sélection, jusqu'au clic suivant ; un seul Annuler remet la taille d'avant. Un clic ailleurs pose le suivant avec la dernière taille choisie.
- **Masquage sur un formulaire dont l'OCR ne lit pas tout** (noms écrits dans un ovale, signature manuscrite) : quand une étiquette « Nom », « Prénom », « Adresse » ou « Date de naissance » est lue mais pas sa valeur, une **zone à droite de l'étiquette** est proposée (« texte non lu : à vérifier »). La zone à droite d'une étiquette « Signature » est proposée aussi. Elles s'affichent en rouge dans l'aperçu avant de masquer : décochez celles qui tombent mal.
- Limites : les zones sont des estimations (largeur jusqu'au mot suivant de la ligne, ou une trentaine de hauteurs de ligne) ; une étiquette que l'OCR ne lit pas du tout n'en produit aucune. Testé hors écran, sur des images fabriquées et sur votre capture, pas sur un vrai scan complet.

## 0.12.14

- **Gomme (rectangle)** : une case blanche cernée de vert (formulaire coloré) se gomme maintenant en **blanc** et non en vert. La couleur reprise est la couleur claire dominante de l'intérieur de la zone, ou celle du fond autour quand la zone n'a pas de couleur nettement dominante ou que le fond est sombre.
- **Masquage (IA) sur un formulaire à cases** : la lecture du texte d'un scan complète maintenant la lecture normale par une seconde lecture « texte épars » (seuls les mots manquants sont ajoutés) : sur une feuille de soins, l'adresse écrite dans son cadre était sautée, donc jamais proposée. En plus, les valeurs écrites à droite des étiquettes **Nom-Prénom, Prénom, Adresse, Date de naissance, N° d'immatriculation** sont proposées au masquage, même sans l'assistant IA (liste de validation, comme d'habitude).
- **Texte posé dans la visionneuse** : il se pose avec le **milieu de sa première ligne** sur le clic (bord gauche au clic), comme le curseur « I » le laisse croire, au lieu d'avoir son coin haut-gauche sous le curseur.
- **Fenêtre Formulaire** : un **curseur de taille** s'ajoute à côté de la case « Taille » (les deux restent liés). Agrandir ou réduire une croix, une signature ou un texte posés les garde **centrés au même endroit** : la croix ne glisse plus vers le bas et la droite.
- Limites : testé hors écran et sur des images fabriquées ou sur votre capture agrandie, pas sur un vrai scan complet ; la seconde lecture ajoute quelques secondes au masquage d'un scan.

## 0.12.13

- **Vérification avant « Créer le PDF » / « Enregistrer »** (Ctrl+S compris, y compris pour écraser l'original) : une fenêtre annonce « Le PDF contiendra N page(s) sur M » et, le cas échéant, les numéros des pages **non cochées** qui n'y seront pas. Boutons « Vérifier d'abord » (par défaut : on revient à la grille, rien n'est écrit) et « Créer le PDF ». Quand toutes les pages sont cochées, une case « Ne plus me demander » coupe la question (fichier `~/.config/dolphin-scripts/pdf_editor_confirm_create.txt` à supprimer pour la remettre) ; l'avertissement des pages non cochées, lui, s'affiche toujours.
- **Cadre bleu pointillé qui restait** autour d'un texte après l'avoir cliqué ou déplacé avec l'outil Texte (ou Tampon, Signature, Coche) actif : il disparaît maintenant dès que vous relâchez la souris. Avec l'outil Sélection, le cadre reste, comme avant.
- Limites : testé hors écran seulement (boîte de dialogue et clics simulés).

## 0.12.12

- **Visionneuse : texte, tampon, signature et coche à nouveau déplaçables.** Depuis la 0.12.7 les outils restent actifs après chaque pose, et un clic sur un élément déjà posé en posait un second par-dessus : impossible de le déplacer ou de le modifier sans repasser par « Sélection ». Maintenant, avec l'un de ces outils actif, un clic **sur** un élément posé le sélectionne et le glisse (Annuler remet en place), un double-clic ouvre sa modification (texte et tampon), et un clic **ailleurs** en pose un nouveau.
- Limites : testé hors écran seulement (clics simulés, pas de vraie souris).

## 0.12.11

- **Mode d'emploi illustré (PDF, 33 pages)** : `Mode-d-emploi.pdf`, dans le zip et copié par l'installeur dans `~/Logiciels/dolphin-scripts/`. Il décrit toute la boîte à outils, avec l'éditeur de PDF en détail (prise en main, visionneuse, annotations, scans, masquage, signature, finitions, sécurité, formulaires, assistant IA, raccourcis, dépannage). Sommaire cliquable, signets, liens « ↑ Sommaire ». Les 18 captures montrent des documents fictifs.
- **Bouton « Mode d'emploi »** dans la fenêtre « À propos » (F1) de l'éditeur : ouvre le PDF dans votre lecteur ; un message explique quoi faire s'il est introuvable.
- **Vouvoiement** : tous les textes de l'interface, de l'installeur, des scripts de menus, du README et des fiches de test passent du tutoiement au vouvoiement. Les consignes données au modèle d'IA ne changent pas. L'historique des versions plus bas garde sa rédaction d'origine.
- `docs/` : script de génération du guide (`generer_guide.py`), texte (`contenu_guide.py`) et script de prise des captures (`prendre_captures.py`, avec faux serveur Ollama et documents fictifs). Le guide se régénère à chaque version.
- Limites : testé hors écran seulement (captures et boutons pilotés par programme, pas de vraie souris) ; le guide n'a pas été relu à l'usage réel ; la conversion au vouvoiement a été contrôlée ligne par ligne mais une tournure peut avoir échappé.

## 0.12.10

- **Consignes de l'IA affinées** d'après les tests sur une lettre technique de 19 fautes (le vrai modèle, sur ta tour) :
  - **Relecture** : consigne insistant sur les accents manquants (« controleur », « distinguees »). Test : 19 fautes sur 19 retrouvées en 11 s, aucune fausse alerte (avant : 17 à 18 sur 19).
  - **Noms et adresses** : consigne précisant qu'une adresse s'écrit souvent sur plusieurs lignes, y compris celle de l'expéditeur en haut du courrier. Test : 4/4 et 5/5 trouvés (avant : 3/4 et 3/5), en 3 s.
  - **Traduction** : consigne demandant l'équivalent usuel des formules d'appel et de politesse (pas de mot à mot) et de garder le vocabulaire technique du domaine (non mesurée encore).
- **Traduction vers l'espagnol réparée** : quand le modèle rendait un bloc de plusieurs lignes (en-tête, adresse) ligne par ligne, la traduction s'arrêtait sur « Réponse de l'IA illisible ». Le bloc est maintenant recollé, et un paragraphe vraiment irrécupérable reste dans sa langue d'origine (signalé en fin de traduction) au lieu d'arrêter tout le travail.
- Limites : testé hors écran et avec un faux serveur Ollama ; les consignes ont été mesurées sur un seul texte et deux courriers (le modèle varie un peu d'un lancement à l'autre : ±1 faute).

## 0.12.9

- **Assistant IA nettement plus rapide** (mesuré sur ta tour avec gemma4:12b) : le « mode réflexion » du modèle est coupé par défaut. Traduction d'un paragraphe : 25 s → moins de 2 s ; relecture : 40 s → 3 s.
- **Relecture OCR réparée** : avec la réflexion, le modèle atteignait la limite de longueur de sa réponse avant de répondre, et ne proposait donc aucune correction. Sans elle, les 7 erreurs d'un texte d'essai sont retrouvées. Limite de réponse portée à 4096 jetons.
- **Traduire (IA)** : nouveau choix « Qualité » : **Rapide** (par défaut) ou **Soignée (plus lente)**, qui remet la réflexion du modèle, un peu plus naturelle mais environ dix fois plus lente. En mode rapide, une traduction qui paraît ratée (vide, recopiée telle quelle, longueur aberrante, réponse illisible) est refaite automatiquement en mode soigné.
- Le modèle reste en mémoire 10 minutes après la dernière demande (au lieu d'1) : plus de rechargement de 30 s entre deux actions. Il est toujours libéré à la fermeture de l'éditeur.
- Si un modèle ne connaît pas le réglage de réflexion, l'éditeur réessaie sans.
- Limites : testé avec un faux serveur Ollama ; la qualité réelle (traduction, masquage IA des noms et adresses sans réflexion) reste à vérifier sur ta tour. Un nom propre inconnu peut être « deviné » à tort en relecture : relis les propositions.

## 0.12.8

- **Raccourci Bureau** : au lancement, l'éditeur demande maintenant « Ouvrir un fichier existant… » ou « Nouveau document ». Un seul PDF choisi s'ouvre exactement comme par clic droit « Ouvrir avec » (vrai nom, proposition d'enregistrer par-dessus) ; plusieurs fichiers ou des images sont assemblés. Si l'explorateur est fermé sans choix, la question revient.
- **Nom d'un nouveau document** : quand le nom « nouveau-document » est laissé tel quel, le premier fichier ajouté lui donne son nom (et son dossier pour l'enregistrement : « nom-personnalise.pdf », le fichier d'origine n'est jamais écrasé). Un nom tapé par toi est conservé. Vaut aussi pour le bouton « Nouveau ».
- Limites : testé hors écran seulement ; les boîtes de dialogue ont été simulées.

## 0.12.7

- Visionneuse : l'onglet « Réglages » disparaît. Les filtres, la luminosité et le contraste passent dans un bouton **« Filtres et luminosité »** de la barre du haut (fenêtre légère, aperçu en direct, « Réinitialiser » qui ne touche pas au redressement). Principe : la barre du haut modifie la page, les deux onglets de droite (**Annoter** et **Texte**) servent à y ajouter des choses. L'onglet Annoter est ouvert par défaut.
- « Capturer » et « Gommer » gardent leurs options dans le panneau de droite (sans onglet actif) et la visionneuse revient à l'onglet précédent quand on quitte l'outil.
- Boutons « Redresser » et « Filtres et luminosité » élargis pour que les libellés ne soient plus coupés.
- Limites : testé hors écran seulement (pas de vraie souris) ; la fenêtre Filtres n'a pas été essayée en vrai.

## 0.12.6

- **Une seule édition** désormais : l'assistant IA est une case facultative de l'installeur. Sans lui (case décochée), l'éditeur fonctionne comme avant : « Masquage auto » sur les formats connus, pas de boutons Relire ni Traduire. Fin des archives « avec IA » / « sans IA ».
- Visionneuse : le curseur « Redresser » de l'onglet Réglages est retiré (doublon du bouton **Redresser** de la barre du haut, qui a en plus l'aperçu, la grille et la détection). « Réinitialiser les réglages » ne touche plus au redressement ; pour l'annuler : Redresser, « Remettre à 0 ».
- Ménage et relecture du code : imports inutiles retirés, variables de boucle inutilisées, `raise ... from`, références Qt conservées sous un nom explicite (`_app`), comparaisons `zip(..., strict=False)` rendues explicites ; contrôles statiques (ruff erreurs/bogues, shellcheck) sans remarque. Aucun changement de comportement attendu.
- **Sécurité** : l'installeur écrivait le script de notification CUPS-PDF dans un fichier au nom prévisible de /tmp avant de le copier dans /usr/local/bin avec les droits administrateur : sur une machine à plusieurs utilisateurs, un autre utilisateur aurait pu y glisser son propre script. Le fichier a maintenant un nom imprévisible (`mktemp`). Les journaux d'erreur à nom fixe des menus Dolphin (OCR, conversion en ODT, formatage, comparaison de dossiers, visionneuse HTML) et le profil LibreOffice temporaire vont dans le dossier privé de l'utilisateur (`$XDG_RUNTIME_DIR`) au lieu de /tmp.
- Limites : testé hors écran seulement (pas de vraie souris) ; les changements des scripts de menus (journaux déplacés) n'ont pas été exécutés pour de vrai (contrôle de syntaxe et shellcheck seulement) ; tout ce qui touche l'IA avec le vrai modèle reste à valider sur ta tour.

## 0.12.5 (édition avec IA)

- Visionneuse : nouveau bouton **« Redresser »**, à côté de « Pivoter » (qui reste un clic = quart de tour). Il ouvre une fenêtre avec le curseur d'angle fin (−10° à +10°, pas de 0,1°) et des boutons − / + 0,1°, un aperçu en direct, la grille d'alignement et « Appliquer / Annuler ». Le réglage passe par le curseur « Redresser » de l'onglet Réglages et compte pour un seul pas d'annulation.
- **Détecter l'inclinaison** (dans cette fenêtre) : mesure l'angle des lignes de texte de la page et règle le curseur ; tu vérifies avec la grille et tu ajustes avant d'appliquer. Précision de l'ordre de 0,1° sur des pages de test inclinées de 0,5° à 9° ; « inclinaison non détectée » sur une page vide, une photo, du bruit ou au-delà de 10°. Pas de correction automatique à l'ouverture : c'est toujours toi qui valides.
- Limites : testé hors écran et sur des pages de texte fabriquées (angle connu) ; à confirmer sur tes vrais scans (tampons, tableaux, bandes noires du scanner peuvent fausser la mesure : tu vois le résultat avant d'appliquer).

## 0.12.4 (édition avec IA)

- Visionneuse : **chaque page garde son propre historique d'annulation** tant que la visionneuse est ouverte. Tu modifies la page 3, tu passes à la 4, tu reviens sur la 3 : Ctrl+Z (et Rétablir) défait encore ce que tu y avais fait. Le nombre de pages gardées s'adapte à la mémoire vive disponible au moment de l'ouverture (de 3 pages sous 4 Go à 15 au-delà de 16 Go, avec aussi un plafond de mémoire : les pages quittées il y a le plus longtemps sont oubliées en premier). Si la page a changé entre-temps, l'historique n'est pas rendu.
- Visionneuse : le bouton « Appliquer » s'appelle maintenant **« Terminer »** : il ferme la visionneuse en gardant toutes les retouches (celles des pages quittées aussi). L'infobulle le dit ; la croix de la fenêtre et Échap font pareil (vérifié). « Quitter sans enregistrer » ne change pas.
- **Formulaire** depuis la visionneuse ou le clic droit d'une vignette : la fenêtre s'ouvre maintenant sur la page d'où tu viens (au lieu de la première).
- Relire (IA) : la fenêtre d'attente précise que l'OCR lit d'abord la page, puis que l'assistant IA relit le texte.
- Limites : testé hors écran seulement ; si tu annules jusqu'à l'état de départ d'une page déjà retouchée, elle est réenregistrée comme image (et non remise en page PDF d'origine : pour ça, utilise « Original »).

## 0.12.3 (édition avec IA)

- Visionneuse : **les outils restent actifs** jusqu'à ce que tu en choisisses un autre (texte, tampon, signature, correction de texte, comme le stylo ou les formes). Avant, l'éditeur repassait tout seul sur « Sélection » après chaque texte posé. Un texte, un tampon ou une signature qui vient d'être posé n'est plus sélectionné : les réglages (couleur, taille, forme) valent pour les suivants ; Sélection sert à retoucher ce qui est déjà posé.
- Visionneuse : avec l'outil Texte, le curseur est un **curseur de saisie (I)** ; les autres outils gardent la croix, Sélection la flèche.
- Visionneuse : nouvel outil **Coche** (onglet Texte) : pose une croix, une coche ✓ ou un rond plein centré sur le clic, pour cocher une case d'un formulaire scanné. Couleur et taille réglables, tracé net à toutes les tailles ; reste actif pour cocher plusieurs cases d'affilée.
- **Formulaire** : nouveau bouton dans la visionneuse et entrée « Remplir comme formulaire… » dans le clic droit d'une vignette. Le formulaire s'ouvre directement sur le fichier d'où vient la page, sans demander lequel (grisé pour une page qui vient d'une image). Comme avant, le formulaire est lu depuis le fichier d'origine : les retouches faites dans l'éditeur n'y apparaissent pas.
- Limites : testé hors écran seulement (pas de vraie souris) ; le formulaire s'ouvre sur la première page, pas sur celle d'où tu viens.

## 0.12.2 (édition avec IA)

- Relire (IA) : correction du message « Réponse de l'IA illisible ». La réponse du modèle est maintenant lue même si elle est entourée de texte, dans un bloc ```json, ou coupée en route (on garde les corrections complètes) ; si elle reste inutilisable, la relecture est refaite en deux morceaux. Si l'IA ne répond vraiment rien de lisible, le message le dit au lieu d'afficher « aucune correction », et la réponse reçue est gardée dans ~/.cache/dolphin-scripts/ia-derniere-reponse.txt pour comprendre ce qui s'est passé.
- La longueur des réponses de l'IA est limitée (le modèle ne peut plus « tourner en rond »).
- Limite connue : cause exacte du message observé avec le vrai modèle non confirmée (testé seulement avec un faux Ollama).
- Rappel : la relecture lance elle-même l'OCR sur une page sans texte (PDF issu d'un scan ou image) ; une page qui a déjà un vrai texte est sautée.

## 0.12.1 (édition avec IA)

- Le bouton du masquage s'appelle **« Masquage (IA) »** quand l'assistant IA est installé et actif (comme « Relire (IA) » et « Traduire (IA) »), et **« Masquage auto »** sinon (formats connus seulement). Son infobulle le dit.
- Les boutons « Relire (IA) » et « Traduire (IA) » n'apparaissent que si l'assistant IA est installé et actif (ils apparaissaient aussi, sans fonctionner, quand l'option n'avait pas été cochée).
- Le reste est inchangé par rapport à la 0.12.0. Édition « sans IA » : 0.10.126 (aucun changement de fonction).

## 0.12.0 (édition avec IA)

Deux nouvelles fonctions de l'**assistant IA local** (tout reste sur l'ordinateur, rien ne part sur Internet). Boutons **« Relire (IA) »** et **« Traduire (IA) »** en bas de la visionneuse, à côté de « Masquage auto », chacun avec « Sur cette page » / « Sur toutes les pages ». Ils n'existent que si l'assistant IA est installé. Une fenêtre d'attente dit ce qui se passe (page en cours, chargement du modèle au premier passage).

- **Relire (IA) : relecture de l'OCR d'un scan, en vue scindée.** À gauche le texte lu par l'OCR (brut), à droite le texte corrigé par l'IA. L'IA ne réécrit pas le texte : elle propose seulement des **corrections ponctuelles** (lettres confondues, mots coupés, accents manquants). Chaque proposition est **vérifiée** : le passage d'origine doit exister tel quel dans le texte, et une proposition qui reformule trop est écartée d'office. Les changements sont en couleur : rouge (d'origine, changé), vert (proposition acceptée), **orange (chiffre, date ou montant : à vérifier, l'original est gardé tant que tu n'acceptes pas)**, gris (refusée), bleu (modifié à la main). Clic droit sur un passage de la colonne de droite : « Garder l'original », « Reprendre la proposition de l'IA », « Modifier à la main… », « Voir le scan à cet endroit ». Boutons ◀ Précédente / Suivante ▶ avec compteur, « Voir le scan » (volet replié au départ), « Tout accepter » (y compris les chiffres), « Copier le texte », « Annuler » et « Valider et enregistrer… » (texte .txt, document .odt ou .pdf, à côté du PDF ou ailleurs). Les pages qui ont du vrai texte (pas des scans) sont ignorées : leur texte est exact.
- **Traduire (IA).** L'IA reconnaît d'abord la langue du document. **Si ce n'est pas du français**, une fenêtre propose de le traduire en français (ou de choisir une autre langue). Sinon, tu choisis la langue dans un menu (anglais, allemand, espagnol, italien, portugais, néerlandais, polonais, roumain, turc, russe, arabe, chinois, japonais). Texte d'origine à gauche, traduction à droite (**modifiable à la main**), paragraphe par paragraphe, avec une barre de progression et un bouton « Arrêter ». « Enregistrer… » crée un ODT, un PDF ou un texte ; « Copier la traduction ». Le PDF d'origine n'est jamais modifié ; seul le texte est traduit (pas la mise en page).
- Nouveau fichier `scripts/pdf_ai_review.py` (les fenêtres) ; la logique de l'IA est dans `scripts/pdf_ai.py`. L'installeur copie les deux.
- Limites : testé ici avec un faux Ollama (le vrai modèle reste à essayer sur ta tour). La traduction d'un scan dépend de la lecture du texte par l'OCR (relis d'abord avec « Relire »). Aucune mise en page n'est reproduite : c'est du texte.
- L'édition « sans IA » reçoit le même code d'éditeur mais n'a ni ces boutons ni l'assistant (0.10.125).

## 0.11.6

- **Netteté : réglage affiné d'après tes essais.** La 0.11.5 avait trop relevé le point blanc : le texte était moins gras mais le fond gardait des taches grises (bruit de la compression JPEG des scans) autour des lettres. Nouveau réglage, mesuré sur ta lettre : le texte garde **exactement le poids de l'original** (0,0 % d'écart, contre +4,4 % en 0.11.4) et les taches grises autour des lettres sont **réduites de moitié par rapport à la 0.11.4** (et d'environ 8 fois par rapport au scan d'origine). Ce réglage vaut aussi pour le filtre « Auto (netteté) » de la visionneuse.
- Le reste est inchangé par rapport à la 0.11.5. Édition « sans IA » : même réglage (0.10.124).

## 0.11.5

- **Un seul bouton « Nettoyer et rogner »**, dans la barre d'outils (sur les scans cochés) et dans la visionneuse (sur la page affichée, à la place du bouton « Rogner », qui disparaît). Une seule fenêtre, quatre cases combinables, avec aperçu avant / après : **Netteté**, **Nettoyer les bords du scan** (avec le curseur « Rogner en plus »), **Rogner le blanc** autour du contenu, **Couper une marge fixe** (millimètres par côté). L'ordre appliqué : bords, netteté, blanc, marge fixe. « Annuler » de la visionneuse ou « Restaurer » de la barre d'outils revient en arrière.
- **Texte trop gras corrigé.** Sur ton PDF, l'aperçu exagérait l'épaississement (+16 % de pixels sombres, contre +4 % pour le vrai traitement) : l'aperçu règle maintenant le filtre d'après la page entière et montre le vrai résultat. Le filtre « Auto (netteté) » est aussi adouci (demi-teintes moins assombries, blanc un peu plus haut) : sur ce PDF le texte garde le poids de l'original (+1 %). Ce réglage touche aussi le filtre « Auto (netteté) » de l'onglet Réglages de la visionneuse. Sur une photo ombrée et bruitée, le fond reste blanc et le texte ressort un peu moins noir qu'avant.
- Pour l'édition « sans IA » : mêmes changements (0.10.123).

## 0.11.4

- **Masquage automatique : fenêtre « Merci de patienter ».** Pendant la recherche, une fenêtre dit ce qui se passe : « page 3 sur 12 », avec une vraie barre de progression, et, quand l'assistant IA est actif, qu'il lit le texte et que **son premier chargement en mémoire peut prendre quelques secondes**. Avant, la fenêtre ne montrait rien pendant l'analyse. Elle se ferme avant toute boîte de dialogue.
- **Orientation automatique : confirmation affinée.** La vérification de la 0.11.3 refusait à tort de redresser une page couchée (90° / 270°), car tesseract lit presque aussi bien le texte couché que droit. Maintenant : une page jugée « à l'envers » (180°) est confirmée par la lecture du texte ; une page couchée est confirmée en comparant le sens proposé au sens opposé, puis par un second avis de la détection sur l'image en plus grande taille. Sans confirmation, la page n'est pas touchée. Vérifié sur des pages droites, à l'envers et couchées des deux côtés.
- Le reste est inchangé par rapport à la 0.11.3 (bouton « Netteté / et bords », libération de la mémoire de l'IA, fenêtre de confirmation de l'installeur adaptée).
- L'édition « sans IA » reçoit la même fenêtre d'attente (0.10.122), sans la mention de l'IA.

## 0.11.3

- Barre d'outils : le bouton s'appelle maintenant **« Netteté » / « et bords »** (deux lignes), plus clair que « Nettoyer » : il dit qu'il traite la netteté et les bords du scan (le rognage du blanc reste une case facultative de la fenêtre). Même place, même icône ; infobulle, messages, README et fenêtre mis en accord.
- **Assistant IA : la mémoire est libérée.** À la fermeture de l'éditeur, le modèle est déchargé tout de suite de la RAM et de la carte graphique (Ollama reste lancé, il ne le décharge pas de lui-même avant plusieurs minutes). De plus, chaque demande dit à Ollama de décharger le modèle après 1 minute d'inactivité, même si l'éditeur est fermé de force. Si l'IA n'a pas servi, rien n'est touché.
- **Installeur : la fenêtre de confirmation de l'assistant IA décrit ce qui sera vraiment fait.** Ollama et le modèle déjà présents ne sont ni réinstallés ni retéléchargés, et le message le dit (« rien à télécharger » / « Ollama est déjà installé » / installation complète / Ollama installé mais muet).
- Le reste est inchangé par rapport à la 0.11.2. L'édition « sans IA » reçoit le changement de bouton (0.10.121) ; elle n'a ni IA ni fenêtre de confirmation.

## 0.11.2

- **Sélection à la souris** : on trace un cadre sur le fond de la grille de vignettes, toutes les vignettes touchées sont cochées comme si on avait cliqué dessus. Sans Ctrl la sélection est remplacée, avec Ctrl elle s'ajoute. Un glissement qui démarre sur une vignette reste le glisser-déposer pour réordonner ; un simple clic sur le fond ne change rien. La grille défile toute seule près des bords. Le Ctrl+clic existant est inchangé.
- **Visionneuse, bouton « Rogner »** : ouvre une fenêtre à trois choix, avec aperçu en direct : « Rogner le blanc » (comportement d'avant, marge de 6 mm gardée), « Nettoyer les bords du scan » (retire les bandes noires ou grises laissées par le scanner, plus un grignotage réglable de 0 à 5 mm, 2 mm par défaut, qui s'arrête avant le texte), « Couper une marge fixe » (millimètres par côté). Page sombre, photo ou bande démesurée : rien n'est coupé.
- **Barre d'outils : « Netteté » devient « Nettoyer »** (même place, même icône). La fenêtre propose trois cases : Netteté (cochée), Nettoyer les bords (cochée, avec curseur), Rogner le blanc (décochée), avec aperçu avant / après de la première page. Seuls les scans cochés sont traités (pages numériques intactes) ; « Restaurer » annule.
- **Orientation automatique corrigée** : l'osd de tesseract jugeait parfois à tort une page droite à l'envers sur l'image réduite. Toute rotation qu'il propose est maintenant confirmée par la lecture du texte dans les deux sens ; sans confirmation, la page n'est pas touchée.
- Testé en simulation (pages synthétiques, sans souris ni scanner réels) : le recadrage des bords et le défilement automatique du cadre sont à essayer sur de vrais scans. Les bandes en biais (scan de travers) ne sont retirées qu'en partie.
- L'édition « sans IA » reçoit les mêmes nouveautés (0.10.120).

## 0.11.1

- **Assistant IA : l'installeur fait tout tout seul.** Quand la case « Assistant IA local » est cochée, une fenêtre explique d'abord ce qui va être téléchargé (Ollama de 1 à 4 Go selon la carte graphique, modèle d'environ 8 Go, durée de 10 à 40 minutes) et demande de confirmer. Refus : l'assistant est simplement retiré de la sélection, le reste s'installe. Accepté, l'installeur : installe Ollama s'il manque (script officiel d'ollama.com, avec le mot de passe administrateur), le démarre, télécharge le modèle `gemma4:12b`, **met Ollama à jour une fois** s'il est trop ancien pour ce modèle, **essaie le modèle pour de vrai** (chargement et réponse, donc carte graphique comprise), puis active l'assistant. Chaque échec (pas de connexion, Ollama muet, essai raté) donne un message clair dans la fenêtre finale et laisse l'assistant désactivé, sans rien casser.
- Paquets ajoutés pour cette option seulement : curl, zstd, pciutils (utilisés par le script officiel d'Ollama).
- Le masquage automatique de la 0.11.0 est inchangé. Il existe aussi une édition « sans IA » (0.10.119) qui n'a que les formats connus.

## 0.11.0

Première version de l'**assistant IA local** (tout reste sur l'ordinateur, rien ne part sur Internet) : socle + masquage automatique.

- Éditeur PDF, visionneuse : nouveau bouton **« Masquage auto »** (en bas, à côté d'« En image ») avec un menu « Sur cette page » / « Sur toutes les pages ». Il cherche les informations personnelles et affiche la liste : une case par élément, et un clic sur une ligne montre la zone en rouge sur la page. Rien n'est masqué avant le bouton « Masquer ». Les zones cochées sont recouvertes de rectangles noirs, comme l'outil « Masquer » : une fois la page enregistrée, ce qui est dessous n'existe plus dans le PDF. « Annuler » de la visionneuse revient en arrière.
- **Sans IA** (disponible pour tout le monde) : IBAN (contrôlé par sa clé), téléphone, e-mail, plaque d'immatriculation, numéro de sécurité sociale (clé contrôlée), carte bancaire (contrôle de Luhn) et code postal (non coché d'office, trop courant). Les contrôles évitent de masquer un simple nombre.
- **Avec l'assistant IA** : en plus, les noms et adresses, repérés par un modèle Ollama local (modèle fixe `gemma4:12b`, réglable dans `~/.config/dolphin-scripts/assistant_ia_modele.txt`). Chaque passage proposé par l'IA est vérifié mot à mot dans le texte de la page : un passage inventé est écarté d'office. Si l'IA est absente ou en erreur, le masquage continue avec les formats connus et la fenêtre le dit.
- **Installeur** : nouvelle case « Assistant IA local (éditeur de PDF) ». Elle est **grisée, avec la raison écrite**, si l'ordinateur ne convient pas : moins de 8 Go de mémoire vive, moins de 10 Go de mémoire vidéo (ou pas de carte graphique), ou pas assez de place disque (il faut garder au moins 20 Go libres après le modèle d'environ 8 Go). Cochée, elle ne télécharge pas Ollama elle-même : si Ollama est installé et répond, elle récupère le modèle (`ollama pull`) et active l'assistant ; sinon elle explique quoi faire, sans rien casser. La désinstallation désactive seulement l'assistant : Ollama et le modèle restent (la commande pour libérer la place est indiquée). Si l'IA n'est pas disponible, tous les autres outils restent pleinement utilisables.
- Nouveau fichier `scripts/pdf_ai.py` (copié par l'installeur avec l'éditeur) et script d'essai `tests/essai-modeles-ia.py` pour comparer des modèles sur un vrai document (à lancer sur l'ordinateur qui a Ollama).
- Limites : le masquage sur un scan dépend de la lecture du texte par tesseract (un mot mal lu peut être manqué) : toujours relire la page masquée. Testé ici avec un faux Ollama ; le vrai modèle reste à essayer sur ta tour.

## 0.10.118

- Éditeur PDF, **orientation automatique des scans** (sans bouton) : quand tu numérises une page, ou que tu ajoutes des images ou un PDF scanné, l'éditeur lit le texte avec tesseract, en arrière-plan, et remet droite la page passée à l'envers ou couchée (90°, 180°, 270°). Les pages s'affichent tout de suite, puis se redressent d'elles-mêmes ; la rotation est sans perte, marquée comme modification (repère bleu) et défaisable par « Pivoter » ou « Restaurer ».
- Sécurités : une page sans assez de texte (photo, page blanche) ou dont le sens reste incertain n'est jamais touchée ; une page de PDF contenant déjà du vrai texte n'est pas concernée ; une page déjà pivotée à la main n'est pas modifiée.
- Nouvelle case « Orientation automatique des scans » dans les options (cochée par défaut, choix mémorisé dans ~/.config/dolphin-scripts/pdf_editor_orientation.txt).
- Limite : l'ouverture initiale d'un PDF (clic droit) n'est pas redressée automatiquement, seuls la numérisation et les ajouts le sont. La détection fonctionne mieux avec le paquet tesseract « osd » ; sans lui, une méthode de repli par lecture du texte est utilisée.
- Installeur : la note Mageia mentionne le dépôt Tainted pour ffmpeg.

## 0.10.117

- Éditeur PDF, nouveau bouton « En ODT » (barre d'outils, à côté d'« Imprimer ») : convertit les pages cochées de « Ordre final », avec leurs retouches, en document LibreOffice (ODT) modifiable. Il réutilise le menu clic droit « Convertir en ODT » : mêmes questions (texte simple ou mise en page conservée, reconnaissance de texte pour un scan), et le fichier .odt est créé à côté du PDF avec le même nom (il demande avant de remplacer un .odt existant). Le PDF n'est pas modifié. Si un élément manque (LibreOffice, kdialog, fonction « PDF vers ODT » de l'installeur), un message le dit ; pour un scan sans ocrmypdf, il prévient que l'ODT serait vide. Pour un courrier à retoucher, « Texte simple » donne le meilleur résultat ; « Mise en page conservée » met le texte dans des cadres.
- Le script « Convertir en ODT » accepte une variable ODT_OUTPUT_DIR (dossier de l'ODT) ; sans elle, rien ne change pour le clic droit.
- Visionneuse : le niveau de zoom est conservé quand on passe d'une page à l'autre (et le mode « Ajuster » reste « Ajuster »). Une visionneuse qu'on ouvre commence toujours par « Ajuster ».

## 0.10.116

- Visionneuse : nouveau bouton « En image » (en bas, à côté d'« Imprimer »). Il enregistre la page telle qu'elle apparaît, retouches comprises (masquages, textes, filtres, rotation), en fichier JPG ou PNG, sans passer par un autre outil. Une petite fenêtre propose le format et la qualité JPG (curseur de 1 à 100 avec boutons − et +, placé sur 92 au départ) et affiche en direct les dimensions et le poids réel du fichier, calculé en encodant vraiment l'image. Puis on choisit le nom et le dossier. Le PDF en cours n'est pas modifié.

## 0.10.115

- Éditeur PDF : correction d'un blocage de la fermeture. Après certaines séquences (numérisation, création du PDF, messages), la liste interne des fenêtres ouvertes gardait une fenêtre déjà détruite ; l'éditeur continuait de fonctionner, mais Annuler, la croix de la fenêtre et « Fermer » dans la barre des tâches ne faisaient plus rien, et il fallait tuer le programme. La liste ignore maintenant les fenêtres détruites. Constaté en usage réel sous Fedora (erreur « wrapped C/C++ object of type QDialog has been deleted » dans le journal d'erreurs).
- Installeur, page d'accueil : le message jaune pour Mageia signale aussi que ffmpeg (fonctions Vidéo et Audio) vient du dépôt Tainted, désactivé par défaut sur une Mageia neuve.

## 0.10.114

- « Corriger le texte » sur une page-image (scan, page de navigateur imprimée en image) : il faut l'OCR (tesseract). L'installeur installe maintenant tesseract et sa langue française avec l'éditeur PDF, sur toutes les distributions (jusqu'ici seule la fonction « OCR » les apportait, et pas sur Mageia). Quand une page n'a aucun texte lisible et que tesseract est absent, un message le dit une fois, avec la marche à suivre, au lieu de ne rien entourer sans explication. Constaté en test sous Mageia 10.
- Installeur, page d'accueil : le message jaune pour Mageia est précisé (ce qui manque dans les dépôts : ocrmypdf et PyMuPDF, et ce que cela change).

## 0.10.113

- Scanner : quand aucun appareil n'est trouvé, l'éditeur refait d'abord la recherche une fois tout seul (2,5 s plus tard), puis affiche un message d'aide (allumé ? câble USB ? même réseau ? pilote « sane-airscan » pour un scanner réseau récent ?) avec « Réessayer » et, en détails, le résultat brut de « scanimage -L ». Si SANE n'est pas installé, le message dit quoi installer. Rien ne change quand un scanner est trouvé.
- Test VM : le rapport indique maintenant si « scanimage » est présent et ce qu'il trouve.

## 0.10.112

- Profil : le format attendu de la date de naissance est rappelé de trois façons — texte grisé quand le champ est vide, infobulle au survol (même quand il est rempli) et « (jj/mm/aaaa) » dans le libellé. Même principe, en plus discret, pour le code postal, le téléphone, l'immatriculation, l'IBAN et le n° de sécurité sociale. (Dans la 0.10.111, le texte grisé disparaissait dès que le champ était rempli.)

## 0.10.111

- Installeur, Debian/Ubuntu : l'imprimante « Imprimer en PDF » reçoit maintenant son modèle CUPS-PDF. La commande `lpinfo` est rangée dans /usr/sbin, absent du PATH d'un utilisateur ordinaire sous Debian : le modèle n'était pas trouvé et la file était créée sans modèle (risque de pages blanches). Constaté en test sur Debian 13.
- Profil : la date de naissance est comprise sous plusieurs écritures (12/03/1977, 12-03-1977, 12.03.1977, 12 03 1977, 1977-03-12, « 12 mars 1977 »), et le champ affiche l'exemple « jj/mm/aaaa ». Avant, seule la forme 12/03/1977 était lue et les cases jour/mois/année restaient vides sans explication.

## 0.10.110

- Préremplir (cerfa 13753 « Déclaration de perte / vol », vérifié sur le vrai PDF) : le code postal (champ « numCP »), « Fait à » et « le » (champs « txtFaitA » / « datFaitLe »), le nom complet du déclarant (« txtNoms ») sont maintenant reconnus.
- Une « Commune » située sur la ligne « Né(e) à … » reçoit le lieu de naissance du profil, pas la ville de l'adresse (avant, les deux communes recevaient la ville).
- La case « Personne physique » est cochée automatiquement quand le formulaire la propose et qu'aucun choix n'est fait.

## 0.10.109

- Formulaires non éditables (menu du profil au clic) : « Fait à » propose maintenant la ville du profil, et « Fait à … le » / « Fait le » la date du jour. Avant, ces libellés n'étaient pas reconnus.

## 0.10.108

- Formulaire : nouveau bouton « Enregistrer et ajouter à la grille ». Le formulaire rempli est enregistré (comme avec « Enregistrer sous… »), puis ajouté en fin de grille de vignettes : tu peux continuer à composer ton document avec d'autres formulaires, pages ou scans. Le même choix est proposé quand on ferme le formulaire non enregistré.

## 0.10.107

- Zoom au clavier aussi sur la grille de vignettes (fenêtre principale) : mêmes touches que dans la visionneuse (Ctrl + / −, pavé numérique, touches multimédia Zoom) ; Ctrl+0 revient à la taille par défaut.

## 0.10.106

- Zoom au clavier : Ctrl + / Ctrl − sur le clavier principal **et** le pavé numérique, Ctrl + = (AZERTY), et les touches multimédia « Zoom + / − » (XF86ZoomIn / XF86ZoomOut). Actif dans la visionneuse de page (Ctrl+0 = ajuster) et maintenant aussi dans le formulaire (pas de 10 %, Ctrl+0 = 100 %).
- Nouveau dossier `tests/` : `test-vm.sh` (contrôle sans rien modifier : système, outils, modules Python, polices, syntaxe, chargement sans écran, rapport `rapport-vm.txt`) et `fiche-test-vm.md` (fiche de test manuel pour les machines virtuelles).

## 0.10.105

- Menu du profil au clic : « ✎ Écrire moi-même » passe tout en haut (plus besoin de descendre le chercher quand le profil n'a pas l'information). La suggestion ★ reste l'entrée active : Entrée la valide, Échap ferme le menu pour écrire directement.

## 0.10.104

- **Formulaire non modifiable : le profil au clic (semi-automatique).** En mode « Ajouter du texte », un clic sur la page ouvre un menu avec les informations du profil ; le mot imprimé à gauche du clic (ou juste au-dessus) sert à deviner la bonne : « Nom : », « Code postal », « Date de naissance »… la suggestion est en premier (★) et se valide avec Entrée. Le menu propose aussi les autres lignes du profil et du mémo, une autre personne, la date du jour, ou « ✎ Écrire moi-même ». Case « Menu profil au clic » pour le désactiver. Pour un PDF dont les pages sont tournées, la devinette est désactivée (le menu reste).

## 0.10.103

- **Démarrage sans fichier, fenêtre « Nouveau document » : « Annuler » ouvrait quand même l'éditeur** avec un document « nouveau-document ». Maintenant « Annuler » ferme l'éditeur sans rien créer.

## 0.10.102

- **Profils protégés : le mot de passe n'est plus demandé à l'ouverture d'un formulaire**, seulement quand on en a besoin : clic sur « Profils… », sur « Préremplir », ou sur « 🔒 Déverrouiller les profils… » dans le clic droit d'un champ. D'ici là, la liste « Personne » affiche « 🔒 Profils protégés ». Dans la fenêtre du mot de passe, « Continuer sans profils » remplace « Annuler ».

## 0.10.101

- **Formulaire, cases à une lettre par case (dates, codes postaux…)** : à l'écran, les lettres dérivaient vers la gauche au fil de la saisie (jusqu'à 6 pixels sur 11 cases) et la dernière touchait la bordure. Elles sont maintenant centrées dans chaque case, bien alignées de la première à la dernière. Le PDF enregistré était déjà centré.

## 0.10.100

- **Plantage (SEGV) à la fermeture forcée** (clic droit > Fermer dans la barre des tâches), signalé avec un rapport système : une erreur interne (`NameError`) remontait jusqu'à la sortie, et l'arrêt normal de Python détruisait Qt dans le mauvais ordre. Deux garde-fous : (1) l'éditeur quitte maintenant directement après avoir nettoyé son dossier temporaire ; (2) toute erreur inattendue est enregistrée dans `~/.cache/dolphin-scripts/editeur-pdf-erreurs.log` (avec date et version) au lieu d'arrêter le programme. La cause exacte de l'erreur n'est pas encore identifiée : si elle revient, ce fichier la donnera.

## 0.10.99

- **Mot de passe des profils, vraie fenêtre** : à la création, une seule fenêtre avec le mot de passe et sa confirmation, une case « Afficher le mot de passe », et un message en direct (trop court, saisies différentes, ✓ identiques). Le bouton ne s'active que si tout est correct : impossible de se tromper à la création.
- **Nouveau bouton « 🔑 Changer le mot de passe… »** (dans « Profils… », quand les profils sont protégés) : demande l'ancien (vérifié), puis le nouveau deux fois.
- L'ouverture d'un formulaire avec des profils protégés utilise la même fenêtre (3 essais).

## 0.10.98

- **Formulaire > liste « Personne »** : élargie, les prénoms ne sont plus coupés (« SAN…INE »).
- **Profils** : trois lignes en plus — n° de carte d'identité, de passeport, de permis de conduire (reconnues par « Préremplir »). Le mémo (+ Ligne) reste là pour tout le reste.
- **Profils protégés par mot de passe** (facultatif) : bouton « 🔒 Protéger par mot de passe… » dans « Profils… ». Le fichier est alors chiffré (AES-256, openssl, dérivation PBKDF2 à 600 000 tours) ; le mot de passe n'est enregistré nulle part et n'est demandé qu'une fois par session de l'éditeur. L'ancien fichier en clair est réécrit à zéro puis effacé. « 🔓 Retirer la protection… » remet les profils en clair. Si le mot de passe est refusé ou annulé, les profils restent verrouillés (rien n'est écrasé) et « Préremplir » ou « Profils… » le redemandent.
- `openssl` ajouté aux paquets de l'éditeur PDF.

## 0.10.97

- **Installeur** : le numéro de version s'affiche dans la fenêtre, à côté de « Boîte à outils Dolphin » (titre et colonne de gauche).
- **Zooms** : le zoom du formulaire a des repères (50, 100, 150, 200 %) et affiche sa valeur ; « Taille des pages » de la fenêtre principale affiche aussi son pourcentage (100 % = taille par défaut).
- **Formulaire > Profils** : nouvelles lignes — marque et modèle du véhicule, immatriculation, IBAN, BIC, n° de sécurité sociale, profession, employeur.
- **Préremplir utilise maintenant le mémo** : une ligne du mémo dont le libellé ressemble au nom du champ (« immat » → « Immatriculation », « marque », « contrat »…) est reprise. Les champs d'immatriculation, avant ignorés, sont remplis.
- **Texte prérempli trop long** : la police du champ se réduit pour que tout le texte tienne dans la case (le PDF enregistré le faisait déjà).
- **Mode « Ajouter du texte »** : le curseur est une barre de la hauteur du texte (elle suit la taille choisie et le zoom) ; le texte commence à la barre et se centre sur elle. Pour ajuster : Alt + flèches (1 point, avec Maj 5 points) ; pour une croix ou une signature sélectionnée, les flèches seules.

## 0.10.96

- **Sélecteur de fichiers (Formulaire, Importer, Enregistrer…) : plus rien ne pouvait être choisi ni sélectionné.** Le sélecteur de fichiers de KDE est représenté par une fenêtre « fantôme » invisible ; ma garde de fenêtres (0.10.93) la prenait pour la fenêtre du dessus et bloquait la vraie. Les fenêtres fantômes sont maintenant ignorées.

## 0.10.95

- **Fermeture depuis la barre des tâches avec un sélecteur de fichiers ouvert** (Formulaire, Importer, Enregistrer, police, signature, contacts) : le message « Fermer l'éditeur ? » s'affiche maintenant aussi dans ce cas. Avant, le sélecteur restait bloquant pour le système : le message se retrouvait coincé derrière lui et tout semblait planté. Même correction pour la fenêtre d'impression.
- Si tu réponds « Non », tu gardes la main : tu peux choisir un fichier ou annuler normalement.

## 0.10.94

- Annulation de la 0.10.91 : le pavé numérique de l'assistant d'installation retrouve le fonctionnement normal (Verr Num allumé : chiffres ; éteint : touches de déplacement), comme partout ailleurs sur le clavier.

## 0.10.93

- **Fermeture depuis la barre des tâches (clic droit > Fermer) avec n'importe quelle fenêtre ouverte** (Sécurité, Finitions, messages, progression, saisie de texte ou de couleur…) : l'éditeur demande « Fermer l'éditeur ? La progression non enregistrée sera perdue » (Oui / Non). Avant, la fenêtre ouverte bloquait la demande en silence. Les fenêtres restent « bloquantes » pour l'utilisateur (la fenêtre principale ne réagit plus tant qu'elles sont ouvertes), mais ne bloquent plus la fermeture.
- Les sélecteurs de fichiers du système (ouvrir / enregistrer) ne sont pas concernés.

## 0.10.92

- Sécurité : le message d'avertissement sous le mot de passe est reformulé de façon neutre (il parlait à la première personne, « pas même moi », ce qui n'avait pas de sens pour un autre utilisateur).

## 0.10.91

- Assistant d'installation / de désinstallation, page du mot de passe : le **pavé numérique écrit les chiffres même quand Verr Num est éteint** (il envoyait alors Fin, flèches, Début… qui ne faisaient rien dans le champ). Verr Num allumé : comportement normal, inchangé. Avec Maj, Ctrl ou Alt, les touches gardent leur rôle habituel.

## 0.10.90

- Formulaire : **Annuler / Rétablir** (boutons en haut à gauche, Ctrl+Z / Ctrl+Maj+Z / Ctrl+Y), comme dans la visionneuse. Ils défont pas à pas tout ce qui a été fait : texte saisi dans un champ, case cochée, liste, texte / croix / signature ajoutés, déplacés, redimensionnés ou supprimés. Le Ctrl+Z du champ en cours de saisie est remplacé par celui de la fenêtre (une phrase tapée = une étape).
- Formulaire : **fermeture depuis la barre des tâches** (clic droit sur l'icône → Fermer), par la croix ou Échap : s'il y a du travail non enregistré, le programme propose « Enregistrer sous… », « Fermer sans enregistrer » ou « Continuer ». Avant, la demande de fermeture était ignorée tant que le formulaire était ouvert (il utilise maintenant le même mécanisme que la visionneuse).

## 0.10.89

- Formulaire : **bouton Signature**. Choisis l'une de tes signatures enregistrées (les mêmes que dans la visionneuse), clique sur la page pour la poser ; glisse-la pour la déplacer, « Taille » règle sa largeur. « Gérer… » permet de dessiner une signature, d'en importer une depuis une photo ou un scan (fond blanc rendu transparent), de la renommer ou de la supprimer.
- Formulaire : **profils pour plusieurs personnes** (toi, conjoint, enfants…). Chacune a ses champs habituels (nom, prénom, nom de naissance, date et lieu de naissance, adresse, code postal, ville, pays, téléphone, e-mail) et un **mémo libre** (plaque, n° de contrat…). Liste « Personne » dans la fenêtre ; clic droit dans un champ : insérer depuis la personne choisie ou depuis une autre.
- Formulaire : **import de contacts** (.vcf, exporté de KDE Contacts, Thunderbird ou d'un téléphone) dans « Profils… ».
- Formulaire : bouton **Préremplir** : remplit les champs vides dont le sens est clair (identité, n° / type / nom de la voie, code postal, commune, pays, lieu et date de la déclaration…). Jamais sur un champ déjà rempli, ni pour le mandataire / un tiers ; à vérifier ensuite.
- L'ancien profil unique (`profil.json`) est repris automatiquement dans le nouveau fichier `profils.json`.
- La fenêtre s'ouvre avec la page entière en largeur (plus de défilement horizontal au départ).

## 0.10.88

- Formulaire : l'info-bulle d'un champ montrait son nom technique (« txt_IdentitéMandant »). Elle affiche maintenant un libellé lisible (« Identité Mandant »), et rien quand le nom n'a aucun sens.

## 0.10.87

- **Nouveau bouton « Formulaire »** (barre du bas) : remplir un cerfa ou tout autre formulaire PDF.
  - Formulaires avec champs prévus : texte, cases à cocher, cases rondes, listes et champs « une lettre par case » apparaissent sur la page ; clic ou saisie directe, Tab passe au champ suivant, un champ répété sur plusieurs pages reste synchronisé. Testé sur de vrais cerfa (n° 13757, formulaire hybride XFA, et n° 13750 sans champs).
  - Formulaires sans champs : « Ajouter du texte » et « Ajouter une croix » (clic sur la page, glisser pour déplacer, taille réglable).
  - « Mon profil » : nom, adresse, etc. enregistrés sur l'ordinateur (~/.config/dolphin-scripts/profil.json), insérés par clic droit dans un champ ; la date du jour aussi.
  - Le résultat est un nouveau fichier `…-rempli.pdf` (l'original n'est pas touché). Par défaut le formulaire est figé (les valeurs sont dessinées, les champs et la partie XFA retirés : même affichage partout) ; case « Garder le formulaire modifiable » pour garder les champs remplissables.
  - Un formulaire dynamique XFA sans champs lisibles est signalé ; on peut alors poser texte et croix à la main.
  - Nouveaux fichiers : `scripts/pdf_forms_engine.py` (moteur) et `scripts/pdf_forms_ui.py` (fenêtre), installés et désinstallés avec l'éditeur.

## 0.10.86

- Retrait du filigrane : reconnaît aussi les objets déclarés « Watermark » dans les informations de la page (norme PDF).

## 0.10.85

- **Barre d'outils sur deux lignes** : en haut les outils de page (Nouveau … Supprimer), en bas les options (A4, compression), Finitions, Sécurité et les actions finales (Imprimer, Enregistrer, Créer le PDF). Tout reste visible dès ~1100 px de large, et la ligne du bas a de la place pour de futurs boutons.
- Finitions, « Retirer le filigrane déjà présent » : les **vignettes de la grille** montrent maintenant la page sans le filigrane dès que l'option est validée (et le retrouvent si on la décoche). Les pages retouchées dans la visionneuse ne changent pas.

## 0.10.84

- Visionneuse, rectangle de « Gommer » : le curseur est une **petite gomme** dont le point de clic est une fine croix (noire bordée de blanc) placée tout en bas à gauche de l'icône ; c'est cette croix qui fixe le coin du rectangle, pour viser avec précision. « Capturer » garde la croix simple.

## 0.10.83

- Visionneuse, pinceau de « Gommer » : le cercle qui suit la souris restait presque invisible au réglage minimum. Il a maintenant un anneau noir bordé de blanc (visible sur tous les fonds) et un **petit point au centre** pour viser, même avec un pinceau minuscule. Le curseur de taille descend plus bas (diamètre de 2 pixels au lieu de 6).

## 0.10.82

- Éditeur PDF, Finitions : le filigrane que l'éditeur ajoute est désormais **marqué comme filigrane** dans le PDF (bloc « Artifact / Watermark » de la norme PDF), et les numéros comme pagination. Conséquence : la case « Retirer le filigrane déjà présent » retire bien un filigrane posé par l'éditeur lui-même (testé : ajout, enregistrement, réouverture, retrait ; avec et sans A4 / compression). Les numéros, eux, ne sont pas retirés. **Les PDF créés avec les versions 0.10.76 à 0.10.81 ne portent pas ce marquage** : leur filigrane ne peut pas être retiré par cette case.
- Le retrait comprend maintenant les PDF déjà retravaillés (calques superposés, contenu rangé dans des formulaires imbriqués).
- Les numéros et le filigrane sont posés **après** la compression (ghostscript réécrivait le contenu des pages et effaçait le marquage).

## 0.10.81

- Éditeur PDF, bouton **Finitions** : nouvelle case « **Retirer le filigrane déjà présent dans le document** ». Elle retire les filigranes « propres », restés des éléments séparés du PDF : bloc de contenu marqué « Watermark » (norme PDF, Acrobat…), calque nommé « Filigrane » / « Watermark »…, annotation de type Watermark. Appliqué à la création, à l'enregistrement et à l'impression, avant l'ajout éventuel de numéros ou d'un nouveau filigrane (on peut donc remplacer un filigrane par un autre). Un filigrane incrusté dans l'image d'un scan, ou simple texte posé comme le reste de la page, ne peut pas être retiré de façon fiable : rien n'est alors modifié, et le message de fin l'indique (« aucun filigrane retirable trouvé »). Le filigrane ajouté par l'éditeur lui-même n'est pas marqué de cette façon et n'est donc pas retiré par cette case.

## 0.10.80

- Éditeur PDF : les **numéros de page et le filigrane** (bouton Finitions) sont maintenant dessinés aussi sur les **vignettes de la grille** (à gauche), pas seulement dans « Ordre final ». Seules les pages cochées en portent (les autres ne seront pas dans le PDF) ; le numéro affiché est celui de la page dans « Ordre final » et change quand on coche, décoche ou réordonne. Simple aperçu : aucun fichier n'est modifié avant la création du PDF.

## 0.10.79

- Éditeur PDF, visionneuse : le **pinceau** devient une option de « Gommer » (plus de bouton séparé dans la barre d'outils). Quand « Gommer » est actif, le panneau de droite propose « Gommer avec : Rectangle / Pinceau » (rectangle par défaut, comme avant) ; le choix « Pinceau » fait apparaître le curseur de taille, avec un cercle qui suit la souris. Le pinceau prend la couleur du fond là où il passe (blanc sur du blanc, rose sur du rose). Un trait = une action annulable.
- Éditeur PDF : les **numéros et le filigrane** (bouton Finitions) sont aussi dessinés sur les vignettes d'« Ordre final », et se mettent à jour quand on réordonne ou retire des pages.

## 0.10.77

- Éditeur PDF, visionneuse : l'outil **Gommer** remplit maintenant la zone avec la **couleur du fond autour** (médiane des pixels juste autour du rectangle) au lieu de toujours du blanc. Sur un budget à fond rose, effacer un montant laisse du rose ; sur une page blanche, le résultat est inchangé.

## 0.10.76

- Éditeur PDF : deux nouveaux boutons dans la barre d'outils.
  - **Finitions** : numéroter les pages (position, aspect « 3 », « 3 / 12 », « Page 3 »…, taille, première page numérotée) et ajouter un **filigrane** (texte, couleur, visibilité, diagonale ou horizontal, taille) sur toutes les pages ou seulement certaines (« 2-4, 7 », numéros de « Ordre final »). Aperçu en direct, page par page. Pris en compte à la création, à l'enregistrement et à l'impression, y compris sur les pages pivotées.
  - **Sécurité** : mot de passe pour ouvrir le PDF (chiffrement AES 256 bits, saisi deux fois, jamais enregistré, avertissement en cas d'oubli), interdictions d'imprimer / copier / modifier (protection légère, signalée comme telle), et **nettoyage des informations du document** (titre, auteur, logiciel, dates, métadonnées XMP).
  - Les boutons affichent le nombre de réglages actifs : « Finitions (2) », « Sécurité (1) ». Le mot de passe n'est jamais passé en argument de commande (invisible dans `ps`).
- Un PDF protégé par mot de passe se rouvre : l'éditeur demande le mot de passe (3 essais) au lieu d'échouer. Avant d'écraser un fichier qui était protégé, il prévient que la nouvelle version ne le sera plus.
- Nouveau fichier installé : `pdf_finish.py` (retiré à la désinstallation de l'éditeur).

## 0.10.75

- Désinstallation des polices ajoutées par l'éditeur de PDF : la fenêtre de progression ne reste plus immobile. Elle indique le nombre de paquets retirés, le temps écoulé (« en cours depuis 1 min 20 s ») et précise que cela peut durer plusieurs minutes ; la barre avance doucement. Si un paquet bloque et que le retrait se fait un par un, la fenêtre affiche « Retrait des polices une par une (3 sur 91) ». Le résultat de la désinstallation est inchangé (comparé à la 0.10.74 par le test automatique avec faux dnf/rpm).

## 0.10.74

- Éditeur PDF : la barre d'outils de la fenêtre principale ne se chevauche plus quand la fenêtre est étroite (le bouton « Imprimer » ajouté en 0.10.73 la rendait trop large). Les espacements ont été resserrés pour que tout tienne à 1440 px de large ; si la fenêtre est encore plus étroite, une fine barre de défilement horizontale apparaît sous la barre d'outils au lieu d'écraser les boutons.

## 0.10.73

- Éditeur PDF : nouveau bouton « Imprimer » (et Ctrl+P) dans la fenêtre principale, à côté de « Enregistrer ». Il imprime les pages cochées de « Ordre final », dans l'ordre affiché et avec leurs rotations, sans créer de fichier et sans toucher au dernier PDF enregistré. La fenêtre d'impression habituelle permet de choisir l'imprimante, une plage de pages (ex. 2-3) et le nombre de copies ; chaque page est orientée selon sa propre forme (portrait / paysage). Le bouton est grisé s'il n'y a aucune page cochée.
- Interne : le dessin d'une page sur l'imprimante est partagé avec le bouton « Imprimer » de la visionneuse (inchangé pour l'utilisateur).

## 0.10.72

- « Corriger le texte » : l'aperçu ne coupe plus le bas des lettres (j, p, g, virgule…) du nouveau texte.

## 0.10.71

Nettoyage, sans changement de fonctionnement (même résultat que la 0.10.70, vérifié par un test automatique d'installation et de désinstallation complètes, avec de faux dnf/rpm/kdialog) :

- install.sh : la barre de progression et le calcul des étapes, qui existaient en double (installation / désinstallation), sont écrits une seule fois. Les listes de fonctionnalités (indicateurs DO_*) sont créées à partir d'une seule liste.
- install.sh : chaque fonctionnalité est maintenant une fonction (`install_<id>` et `uninstall_<id>`) au lieu d'un long bloc ; demande du mot de passe, vérification de kdialog et recherche de qdbus mutualisées. Le fichier passe de 2909 à environ 2790 lignes, et surtout se lit par morceaux.
- Une seule différence voulue : à la fin d'une installation, Dolphin est relancé pour toute fonctionnalité qui ajoute un menu (avant, cinq d'entre elles — KRename, synchronisation, planche contact, éditeur de PDF, conversion PDF→ODT — l'oubliaient, alors que la désinstallation le faisait déjà).
- pdf_page_picker.py : suppression de trois morceaux de code jamais utilisés.
- README : description de la recherche de police et du retrait des polices ajoutées.

## 0.10.70

- « Corriger le texte » sur un scan : le nouveau texte n'est plus trop petit. Sur un scan, le rectangle de chaque mot est collé aux lettres, donc la taille estimée au départ était trop faible et le réglage automatique de la largeur était plafonné trop bas (+25 %). Il peut maintenant corriger jusqu'à +60 %.

## 0.10.69

- « Corriger le texte » : le nouveau texte garde la taille du reste du document tant qu'il y a de la place sur la ligne : il peut aller jusqu'au bord de la page (petite marge) au lieu de s'arrêter à la fin de la ligne la plus longue.
- Sur un scan, une tache ou un point isolé reconnu comme « mot » après la ligne ne limite plus la place disponible.
- Quand le texte est vraiment trop long, il est réduit jusqu'à la moitié de sa taille (avant : 30 %) et un avertissement orange apparaît dans la fenêtre (« écrit à N % de la taille normale », et « dépasse » si c'est encore trop long).

## 0.10.67

- « Corriger le texte » sur une ligne déjà corrigée : l'outil repart de la page d'origine (« Avant » montre le texte d'origine, plus de caractères bizarres), avec le texte déjà écrit pré-rempli et la police, le gras et l'italique choisis la première fois. La nouvelle correction remplace l'ancienne (un seul Ctrl+Z pour revenir) ; Annuler laisse la première correction intacte.

## 0.10.66

- Police estimée : les polices proches trouvées (jusqu'à 5) sont maintenant placées en tête de la liste, juste sous la police estimée (« ≈ Proche : … »), pour les essayer sans les chercher.
- La recherche compare davantage de polices (24 au lieu de 10 avant la comparaison fine) et écarte aussi les variantes étroites / condensées et les graisses abrégées (« Medm », « SmBld »…), qui passaient devant des polices plus justes.

## 0.10.65

- Estimation de la police : on ne propose plus les variantes déjà grasses, condensées ou « titre » d'une police (ex. « Merriweather Regular Headling »), qui donnaient un texte épais alors que « Gras » n'était pas coché. Le gras reste choisi par la case « Gras ».

## 0.10.65

- Police estimée : les familles dont le nom contient déjà une graisse (« Merriweather Regular Headling », « Lato Medium », « Black », « Light »…) ne sont plus proposées. Elles s'affichaient en gras alors que la case « Gras » n'était pas cochée et faussaient l'estimation.

## 0.10.64

- « Chercher plus loin » (Corriger le texte) : avant d'installer les polices, une fenêtre montre la liste des paquets avec leur description et leur taille sur le disque, le total et la place libre. On peut décocher des paquets.
- Après la recherche, l'éditeur dit de quel paquet vient la police retenue.
- Désinstallation : nouvelle ligne « Polices ajoutées par l'éditeur de PDF », visible seulement si des polices ont été installées avec notre outil ; elle retire ces paquets pour revenir à l'état d'origine (un paquet utilisé par un autre logiciel est conservé).
- Testé seulement avec des faux dnf/rpm (pas sur un vrai Fedora).

## 0.10.63

- **« Chercher plus loin : installer des polices pour comparer… »** (Fedora uniquement). Quand la police d'origine n'est pas reconnue (scan) ou pas installée, un bouton apparaît dans la fenêtre « Corriger le texte ». Il liste dans les dépôts Fedora les polices de **texte** courantes (Liberation, DejaVu, Noto de base, Source, IBM Plex, Roboto, Lato, Open Sans, Garamond, Libertinus, Gentium, TeX Gyre, URW/Nimbus… ; sont écartées les polices asiatiques, de symboles, d'emoji, à chasse fixe et des langues rares), indique le nombre de paquets, les installe d'un coup avec dnf (mot de passe demandé), puis refait la comparaison avec toutes les polices. La liste des paquets installés est notée dans `~/.local/share/dolphin-scripts/polices-installees.txt` pour pouvoir les retirer ensuite (`sudo dnf remove $(cat …)`).
- Testé ici avec de faux `dnf` / `pkexec` / `rpm` (le sac à sable n'est pas un Fedora) : filtrage des paquets, commande d'installation, enregistrement des polices, nouvelle comparaison (la vraie police du manuel est alors retrouvée). **Pas encore essayé avec le vrai dnf.**

## 0.10.62

- **Recherche de police poussée au maximum.** Le programme compare maintenant le dessin du texte de la page avec **toutes** les polices installées (environ 170 capables d'écrire du français), sur **les trois mots les plus larges** de la zone (plus fiable qu'un seul mot), avec leurs variantes **grasse**, **italique** et grasse italique : les cases Gras et Italique sont réglées d'office. La fenêtre indique aussi **trois autres polices proches**, à choisir dans la liste si la première ne convient pas.
- **Aussi pour les PDF numériques dont la police n'est pas installée** (jusqu'ici : un simple « serif ou sans »). Exemple testé : Source Serif Pro absente, la plus proche trouvée est Utopia, avec Pagella parmi les alternatives. Les boutons « Installer cette police… » restent là pour avoir l'exacte.
- Une petite fenêtre « Recherche de la police… » s'affiche pendant le calcul (1 à 3 secondes).

## 0.10.61

- **Police d'un scan : toutes les polices installées sont essayées** (jusqu'ici une trentaine de polices courantes). Un premier tri rapide classe l'ensemble (environ 170 polices capables d'écrire du français, hors symboles, emoji et chasse fixe), puis les dix meilleures sont comparées plus finement au dessin du texte scanné, avec leur version **grasse** : si le texte est en gras, la case « Gras » est cochée d'office. À égalité, les polices courantes passent devant. Compter moins d'une seconde à l'ouverture de la fenêtre. Testé sur des scans simulés : Liberation Serif/Sans, DejaVu Serif, Carlito et C059 (une police absente de la liste précédente) sont retrouvées ; un texte en gras donne une police à empattements en gras.

## 0.10.60

- **Corriger le texte sur un scan : la police est devinée.** Quand le document n'a pas de police dans le fichier (page scannée, reconnue par OCR), le programme essaie maintenant une trentaine de polices courantes installées (Liberation, DejaVu, Noto, Source, Nimbus, FreeSerif…), les écrit à la même largeur et sur la même ligne de base que le mot d'origine, compare le dessin des lettres avec l'image, et propose la plus ressemblante (« Police estimée (d'après l'image) »). Avant, c'était toujours Arial, même pour un texte à empattements. Testé sur des scans simulés (flous + bruit) : Liberation Serif, Liberation Sans et DejaVu Serif sont retrouvées, Nimbus Roman donne FreeSerif (même dessin). Compter environ 0,3 s à l'ouverture de la fenêtre.
- Sur un scan, la hauteur de la ligne n'est plus ramenée à la « hauteur médiane des mots » (réservée aux PDF numériques) : l'aperçu ne coupait plus le haut des lettres.

## 0.10.59

Testé sur la vraie page du manuel (lignes serrées, touches « shift » / « EXE » dessinées dans le texte).

- **Corriger toute la ligne : le nouveau texte garde la taille et la hauteur de l'original.** Les petites images de touches rendaient le rectangle de la ligne plus haut et plus large que le texte : le nouveau texte sortait trop grand et trop bas, et écrasait la ligne suivante. La taille est maintenant calée sur la médiane des mots (les icônes ne comptent plus), et le texte est posé sur la même ligne de base que l'ancien (mesurée sur la page). Sur la page de test, la ligne de base retrouvée est identique à une rangée de pixels près.
- **Aperçu de la correction : seulement la ligne corrigée**, sans la moitié des lignes voisines.
- **La zone effacée suit la hauteur du texte, pas celle des icônes** : sur ce manuel, le rectangle d'une ligne contenant une touche dessinée montait jusque dans la ligne du dessus ; corriger la ligne du dessous en abîmait donc le bas. Une ligne est aussi reconnue par le centre de ses mots (et non plus par un simple recouvrement), ce qui évite de prendre dans « la ligne » les icônes de la ligne voisine.
- **Corrections successives sur des lignes voisines** : l'image de travail (couleurs, aperçu « Avant », encre voisine) tient compte des corrections déjà faites, donc la deuxième ligne corrigée ne fait plus réapparaître l'ancien texte de la première.
- **Clic sur une ligne serrée : le mot le plus proche du clic est choisi**, et non le premier de la liste (les rectangles de deux lignes serrées se chevauchent).

## 0.10.58

- **Corriger le texte, texte serré : la détection des lignes voisines est refaite** (la 0.10.57 ne suffisait pas sur le manuel de test). Le programme ne suppose plus que les lettres de la ligne voisine commencent juste sous le rectangle du mot : il cherche le creux d'encre entre les deux lignes, puis remet par-dessus l'effacement tout ce qui appartient à la ligne du dessous ou du dessus, même quand le rectangle donné par le PDF mord largement dedans (jusqu'à 1,5 fois l'interligne dans mes tests).

## 0.10.57

- **Corriger le texte : la zone effacée ne mord plus sur la ligne voisine.** Sur un texte à interligne serré (manuels, livres), corriger une ligne écrasait le haut des lettres de la ligne du dessous (points des i, hampes des l, d, t) ou le bas de celle du dessus (queues des p, g, y). Le programme repère maintenant l'encre qui appartient à la ligne voisine et la remet par-dessus l'effacement. Vérifié sur une page de test à interligne serré : l'encre des lignes voisines est conservée, et l'ancienne ligne est bien effacée. Sans voisin qui chevauche, rien ne change.

## 0.10.56

Relecture complète du code, en vue d'une publication.

- **Installation : plus aucune case cochée d'office**. Chacun choisit ce qu'il veut (ou « Tout sélectionner »). Le bouton « Installer » reste grisé tant que rien n'est coché.
- **Commentaires et documentation du code** mis à jour :
  - éditeur de PDF : nouvelle présentation en tête de fichier (fonctions, modes de lancement, outils utilisés, plan du fichier), description des données de la fenêtre principale, et une courte explication ajoutée sur près de 170 fonctions qui n'en avaient pas ;
  - install.sh : sommaire réécrit (l'ancien donnait des numéros de ligne périmés et disait l'installeur réservé à Fedora), avec la marche à suivre pour ajouter une fonctionnalité ;
  - en-tête explicatif ajouté aux scripts qui n'en avaient pas (conversion d'images, redimensionnement, conversion en PDF, empreintes, vidéo, audio) ;
  - descriptions corrigées là où elles ne correspondaient plus au code (assistant d'installation, visionneuse HTML, formatage, polices, rendu de secours en 5 étapes).
- **Fenêtre « À propos »** à jour : onglets Annoter et Texte, signatures multiples, « Corriger le texte ». README mis à jour de la même façon.
- **Messages d'aide** : « sudo dnf install … » (Fedora seulement) remplacé par « relance install.sh, ou installe le paquet … », valable sur toutes les distributions.
- **Petites corrections** :
  - conversion d'images : un échec est maintenant signalé (avant, « Conversion terminée » s'affichait même en cas d'échec) ;
  - conversion HTML -> PDF : les chemins de fichiers ne sont plus collés dans du code Python (plus sûr) ;
  - icône « Masquer » de la visionneuse : elle prend la couleur du thème (elle restait noire en thème sombre) ;
  - code mort ou inutilisé retiré (variables et imports jamais utilisés, calcul en double dans l'affichage de la visionneuse), sans changement de comportement.
- Vérifié avec les outils d'analyse automatique (pyflakes, shellcheck) : plus aucun avertissement significatif.

## 0.10.55

- **Corriger le texte : saisie fluide**. La mesure d'épaisseur du texte (introduite en 0.10.51) était refaite à chaque lettre dès que le nouveau texte était plus long que l'ancien (≈ 0,5 s sur une ligne entière, d'où le retard du curseur et de la touche Supprimer). Elle est maintenant faite une seule fois : ≈ 1 à 3 ms par lettre dans mon test.

## 0.10.54

- **Corriger le texte : police d'origine absente, trois boutons dans l'encadré jaune**.
  - « Installer cette police… » (Fedora uniquement) : cherche dans les dépôts avec `dnf repoquery`, demande confirmation, installe avec `pkexec dnf install`, puis utilise la police tout de suite, sans relancer le programme.
  - « Où la trouver ? » : ouvre Google Fonts ou une recherche web avec le nom de la police.
  - « Ajouter un fichier de police… » : copie un .ttf/.otf téléchargé dans `~/.local/share/fonts` et l'utilise immédiatement (marche sur toutes les distributions).
  - Non testé sur un vrai Fedora : le nom exact du paquet dépend des dépôts.

## 0.10.53

- **Corriger le texte : curseur « Épaisseur »** dans la fenêtre, de −5 (plus clair, plus fin) à +5 (plus foncé, plus épais), avec aperçu en direct. Sert à affiner le rendu quand la police de remplacement n'est pas exactement celle d'origine ; 0 = réglage automatique. Bouton « 0 » pour revenir au réglage de départ.

## 0.10.52

- **Corriger le texte : fin du lissage « couleur »**. Qt écrivait le nouveau texte avec le lissage LCD (franges orange/bleu visibles sur ta capture, traits d'apparence plus pâle). Le texte est maintenant lissé en niveaux de gris sans hinting, comme le reste de la page.

## 0.10.51

- **Corriger le texte : épaisseur des traits ajustée**. Le programme mesure la quantité d'encre du mot d'origine dans l'image, la compare à celle du même mot écrit avec la police retenue, et allège légèrement la couleur du nouveau texte si celui-ci serait plus gras que l'original (jusqu'à 20 % au maximum). Ça corrige l'effet « un peu plus foncé / plus gras » quand la police installée est proche mais pas identique (ex. Source Serif 4 au lieu de Source Serif Pro Light). À l'inverse, si le texte « Light » est mesuré plus pâle que l'original, la graisse normale est utilisée à la place (correction d'un texte trop clair signalé en test).

## 0.10.50

- **Corriger le texte : famille de police retrouvée plus largement**. Une police d'origine « Source Serif Pro » est reconnue même si l'ordinateur a « Source Serif 4 » (ou une variante : suffixes Pro, Std, Display, numéros de version).

## 0.10.49

- **Corriger le texte : police retrouvée même sur une page déjà retouchée**. Après une première correction, la page devient une image et ses mots viennent de l'OCR ; la police d'origine n'était alors plus lue et le repli était Times/Arial. Elle est maintenant relue dans le PDF d'origine (même taille de page, sans rotation).
- La fenêtre de correction explique sa situation dans un encadré jaune : police d'origine non détectée (scan), ou police détectée mais non installée sur l'ordinateur (avec son nom).

## 0.10.48

- **Corriger le texte : police fine (Light) reconnue**. Une police d'origine « Light » (par ex. Source Serif Pro Light) est reprise en graisse fine quand elle est installée, et signalée « (fine) » dans la liste des polices.

## 0.10.47

- **Corriger le texte : saisie fluide**. L'aperçu attend une courte pause dans la frappe (140 ms) au lieu de se recalculer à chaque lettre, et les couleurs de la zone ne sont mesurées qu'une fois : sur une ligne entière, un aperçu passe de ~150 ms à ~30 ms.

## 0.10.46

- **Corriger le texte : couleur fidèle**. Sur un PDF numérique, la couleur exacte du texte d'origine est lue dans le PDF. Sur un scan, elle est estimée sur les pixels les plus foncés (centre des traits) au lieu d'une moyenne qui éclaircissait le texte corrigé.

## 0.10.45

- **Annuler / Rétablir dans la barre d'outils du haut** de la visionneuse (même effet que Ctrl+Z / Ctrl+Maj+Z), à droite de « Gommer » : plus besoin de connaître le raccourci. Ils n'étaient qu'en bas à gauche, loin du regard. « Original » et « Imprimer » restent en bas.
- La visionneuse ne peut plus être réduite sous 1060 px de large, pour que la barre d'outils tienne toujours en entier.

## 0.10.44

- **Trois onglets dans la visionneuse** : « Réglages », « Annoter » (Sélection, Surligneur, Stylo, Flèche, Rectangle, Ovale, Masquer) et « Texte » (Sélection, Texte, Signature, Tampon, Corriger le texte). Le panneau n'affiche que ce qui sert à l'outil choisi : couleur et taille pour dessiner et écrire, liste des tampons pour le tampon, liste des signatures pour la signature ; pour « Corriger le texte », ni couleur ni taille (police, gras et couleur d'origine sont repris automatiquement) mais un petit encadré d'explication. Loupe, grille et Supprimer restent disponibles dans les deux onglets.

## 0.10.43

- **Corriger le texte : police d'origine reconnue** (PDF numériques) : le programme lit la police et le gras du texte à corriger (via pdftohtml) et les reprend automatiquement si la police est installée sur l'ordinateur, sinon l'équivalent le plus proche (Times / Arial / Carlito pour Calibri...). La case « petits traits » est remplacée par une liste « Police » : police d'origine, Arial, Times, ou n'importe quelle police installée, avec aperçu en direct. Même liste dans la fenêtre de modification d'un texte déjà posé.
- Sur un scan, la police ne peut pas être lue : on la choisit dans la liste.

## 0.10.42

- **Modifier un texte déjà posé** (double-clic en mode Sélection) : la fenêtre propose maintenant le texte (retour à la ligne automatique), la case « Gras » et la case « Police à petits traits (Times) », avec effet immédiat sur la page. Annuler remet tout comme avant ; Ctrl+Z défait la modification d'un coup.

## 0.10.41

- « Modifier le texte » (double-clic sur un texte posé) : fenêtre plus large et retour à la ligne automatique, tout le texte est visible sans défiler horizontalement.

## 0.10.40

- **Fermer le programme avec la visionneuse ouverte** : la demande de fermeture (clic droit sur l'icône de la barre des tâches, croix...) était ignorée en silence, car Qt ignore toute fermeture d'une fenêtre bloquée par une fenêtre modale. La visionneuse n'est plus « modale » au sens Qt (la fenêtre principale reste simplement inactive à la souris et au clavier) : la demande de fermeture ferme d'abord la visionneuse en gardant ses retouches, puis suit le déroulement habituel (avec la question « Fermer sans enregistrer ? » s'il y a du travail non enregistré).

## 0.10.39

- « Corriger le texte » : fenêtre plus large et aperçus « Avant » / « Aperçu » toujours affichés en entier (ils étaient coupés), mot seul comme ligne entière ; le champ de saisie montre la ligne complète.

## 0.10.38

- **Corriger le texte, ligne entière** : la boîte propose une case « Corriger toute la ligne » qui affiche la phrase complète à modifier ; la ligne est effacée puis réécrite d'un seul tenant à la bonne largeur.
- **Aperçu en direct** dans la boîte : « Avant » et « Aperçu » se mettent à jour pendant la frappe (texte, gras, police), avant de valider.
- README : signatures multiples.

## 0.10.37

- **Signatures multiples** : on peut enregistrer plusieurs signatures (dessinées ou importées), leur donner un nom, les renommer, les supprimer. Un menu « Signature » dans le panneau de l'outil choisit celle qui sera posée au prochain clic. L'ancienne signature unique est reprise automatiquement sous le nom « Ma signature ».
- **Corriger le texte** : quand le nouveau texte est plus long que l'ancien, la zone effacée s'agrandit automatiquement vers la droite (jusqu'au mot suivant ou à la marge). Le texte n'est réduit (au plus 30 %) que s'il n'y a vraiment pas la place.

## 0.10.36

- « Corriger le texte » : la taille du nouveau texte est calibrée sur la largeur de l'ancien mot (même taille réelle que le reste de la ligne) au lieu d'être estimée sur la hauteur de la zone, ce qui la rendait trop petite.
- Info-bulle et libellé de la case « police à empattements » simplifiés.

## 0.10.35

- Info-bulle de « Netteté » mise à jour : elle disait que toutes les pages devenaient des images, alors que depuis la 0.10.30 seules les pages scannées sont traitées.

## 0.10.34

- Pastille « i » de Netteté : elle débordait du bouton étroit, donc rognée et sans info-bulle au survol ; elle reste maintenant entièrement dans le bouton.

## 0.10.33

- **Ctrl+Z progressif** : chaque action (ajout d'un trait, d'un texte, d'une flèche, déplacement, suppression, changement de couleur ou de taille, correction de texte, rotation, réglage…) est annulée une par une, dans l'ordre inverse, et Ctrl+Y les rétablit. Avant, les annotations étaient toujours annulées avant le reste et déplacer/supprimer ne s'annulait pas.
- **Fenêtres de saisie** (« Nouveau document », « Texte », « Tampon », « Modifier le texte », « Déplacer la page », « Corriger le texte ») : largeur minimale pour que le titre et le texte soient toujours lisibles en entier.
- **Pastille « i » de Netteté** : plus grande, police nette ; son info-bulle n'est plus en rouge gras italique (la règle de style ne s'applique plus qu'à la pastille).

## 0.10.32
- Éditeur PDF avancé, visionneuse (onglet Annoter) : nouvel outil **« Corriger le texte »**. Les mots de la page sont repérés et entourés (texte du PDF pour une page numérique, reconnaissance de caractères `tesseract` pour un scan). On clique sur un mot, ou on en entoure plusieurs en glissant, puis on tape le texte correct (cases Gras et Police à empattements si besoin). L'ancien texte est recouvert à la couleur du fond et le nouveau est écrit à la même taille et à la même couleur ; une zone sans texte reconnu peut aussi être remplie en y glissant un rectangle. Une fois la page validée, l'ancien texte n'existe plus dans le fichier (la page devient une image : son texte n'est plus sélectionnable, l'OCR peut le rétablir). Une seule annulation (Ctrl+Z) défait toute la correction ; le texte ajouté reste déplaçable et redimensionnable avant validation.

## 0.10.31
- Visionneuse : en quittant une page déjà nettoyée par « Netteté » (ou retouchée puis enregistrée) sans nouvelle retouche, la question est maintenant claire, avec trois choix : « Garder la page modifiée » (par défaut), « Revenir à la page d'origine », « Annuler » (on reste dans la visionneuse). Avant, deux boutons Oui/Non demandaient de « remettre la page à l'origine », et « Non » fermait quand même.
- L'infobulle de la pastille ✎ mentionne « Netteté » et le moyen de revenir en arrière.

## 0.10.30
- Éditeur PDF avancé, « Netteté » : seules les pages qui sont de vrais scans ou photos (image couvrant au moins 80 % de la page) sont traitées. Les pages numériques (texte, tableaux, graphiques en couleur) étaient aussi passées en images grises avec des halos, ce qui leur faisait perdre leur texte et faisait passer un document de 8 à 23 Mo. Un message dit combien de pages ont été laissées telles quelles.
- Fenêtres d'attente de « Créer le PDF » et de « Netteté » : vraie barre de progression de 0 à 100 %, plus fine et aux couleurs du thème. Elle suit l'avancement réel page par page pour « Netteté » et pour la compression ; pour les autres étapes (assemblage, normalisation, vérification), l'outil n'indique pas sa progression : la barre avance par étapes et doucement à l'intérieur de chacune.

## 0.10.29
- Éditeur PDF avancé : **Maj + clic** sur une page coche (ou décoche) d'un coup toute la série entre la dernière page cliquée et celle-ci, comme dans un gestionnaire de fichiers. Utile pour garder ou retirer des dizaines de pages d'un gros document. Ctrl + clic (page isolée) fonctionnait déjà : un clic sur une carte bascule uniquement cette page.

## 0.10.28
- Impression virtuelle : le bouton « Remplacer l'ancien » devient « Écraser l'ancien » (le mot habituel, plus clair sur la perte du fichier).

## 0.10.27
- Impression virtuelle : la fenêtre « Enregistrer le PDF » prévient maintenant quand le nom choisi existe déjà (choix : autre nom, remplacer l'ancien, annuler) au lieu de l'écraser en silence. Cela avait fait perdre un document d'origine imprimé sur son propre nom. Nécessite une réinstallation de l'impression virtuelle pour mettre à jour le script.
- README (français et anglais) mis à jour : 18 fonctionnalités, bouton « Netteté », distributions réellement testées (Fedora, Debian 13, Mageia 10), détection du texte illisible, ancienne capture « combiner » retirée.

## 0.10.26
- Éditeur PDF avancé : le bouton « Rendre lisible » devient « Netteté », avec un petit « i » rouge cerclé qui attire l'attention sur son info-bulle (les pages passent en niveaux de gris et deviennent des images : texte non sélectionnable ; retour possible avec « Restaurer »).
- « Netteté » sur beaucoup de pages et « Tout sélectionner » sur un gros document ne figent plus la fenêtre sans explication : une fenêtre « Merci de patienter » s'affiche, avec le compteur « page 12 sur 200 » pour « Netteté ».

## 0.10.25
- Éditeur PDF avancé : la fenêtre ne se fige plus (« ne répond pas », fond blanc) pendant « Créer le PDF » ou « Enregistrer ». Tout le travail (assemblage, nettoyage, normalisation A4, compression, vérification) se faisait dans le fil de l'interface, qui ne pouvait plus se repeindre ; il tourne maintenant en arrière-plan et une fenêtre « Merci de patienter » indique l'étape en cours.

## 0.10.24
- Imprimante virtuelle : la file « Imprimer en PDF (Boîte à outils Dolphin) » était créée sans modèle (PPD). CUPS la traitait alors comme une imprimante « brute » et certains programmes (dont LibreOffice) produisaient un PDF d'une page blanche, en pouvant écraser le fichier d'origine. L'installeur donne maintenant le modèle fourni par cups-pdf (`CUPS-PDF_noopt.ppd`) ; une réinstallation répare une file déjà créée sans modèle.

## 0.10.23
- Convertir en PDF : la notification « Conversion en PDF terminée » s'affichait même quand LibreOffice (ou ImageMagick, WeasyPrint) avait échoué. Elle n'apparaît plus que si le PDF a bien été créé ; sinon un message d'erreur donne le nom du fichier concerné.

## 0.10.22
- PDF vers ODT et OCR : une fenêtre « Merci de patienter » reste affichée pendant la reconnaissance de texte et pendant la conversion (longues sur un document de plusieurs dizaines de pages), pour qu'on ne croie pas que l'outil est bloqué. Elle se ferme toute seule à la fin, ou si le script s'arrête sur une erreur.

## 0.10.21
- PDF vers ODT et OCR : un PDF dont le texte caché est du charabia (symboles à la place des lettres, typique d'un PDF imprimé dont la police n'a pas de table Unicode) était pris pour un bon PDF : l'ODT produit contenait des pages de symboles et l'OCR ne le corrigeait pas (`--skip-text` saute les pages qui ont déjà du texte). Les deux scripts détectent maintenant ce cas (moins de 25 % de lettres et de chiffres dans le texte extrait ; un tableau de chiffres n'est pas touché) et proposent l'OCR avec `--force-ocr`. Sans OCR installé (Mageia), le message l'explique.

## 0.10.20
- Debian : la désinstallation ne retirait pas le bloc AppArmor et une réinstallation l'aurait ajouté une seconde fois, car le fichier de réglages local (créé en lecture réservée à root par la 0.10.18) était lu sans les droits administrateur : la présence du bloc n'était jamais détectée. Le fichier est maintenant lu avec les droits administrateur ; s'il existe déjà avec des droits trop restreints, ils sont aussi remis à 644.

## 0.10.19
- Debian : le fichier de réglages local d'AppArmor créé par l'installeur est lisible par tous (644), comme les autres fichiers du dossier `local/`, au lieu d'être réservé à root.

## 0.10.18
- Debian : l'autorisation AppArmor n'était toujours pas ajoutée à l'installation, parce que `apparmor_parser` est dans `/usr/sbin`, absent du PATH d'un utilisateur normal sous Debian : la recherche concluait à tort qu'AppArmor n'était pas là, et le journal restait muet. L'installeur cherche maintenant ce programme aussi dans `/usr/sbin` et `/sbin`, et l'appelle par son chemin complet.

## 0.10.17
- Debian : l'autorisation AppArmor de la 0.10.15 n'était jamais ajoutée, car le profil de `cups-pdf` n'est pas dans un fichier à part mais dans un second bloc de `usr.sbin.cupsd`, et son réglage local est déclaré par `#include if exists <local/…>`. La recherche reconnaît maintenant ces deux formes (et choisit bien le réglage local de `cups-pdf`, pas celui de `cupsd`). Le fichier de réglages local est créé s'il n'existe pas ; le profil est rechargé depuis le fichier qui le contient.
- Journal : si le profil `cups-pdf` ne peut pas être trouvé, l'installeur l'écrit dans son journal au lieu de passer sans rien dire.

## 0.10.16
- Éditeur PDF : **correction d'un vrai défaut de taille de page pour les images PNG.** Un PNG enregistre sa résolution en points par centimètre ; la conversion lisait « 300 » comme des points par pouce et fabriquait une page 2,54 fois trop petite (un A4 scanné à 300 ppp donnait une page de 8 × 12 cm, qui sortait minuscule à l'impression). La résolution est maintenant déclarée explicitement en points par pouce.
- Éditeur PDF : si une résolution lue dans une image est aberrante (au-dessus de 600 ppp), elle est ignorée au profit de celle qui donne une page proche d'un A4.
- Éditeur PDF : à la création, si des pages sont plus petites qu'un A6, une fenêtre propose de normaliser en A4 (« Garder la taille actuelle » est mémorisé pour la session).
- Imprimante virtuelle : le nom de la file devient `Imprimer_en_PDF_(Boite_a_outils_Dolphin)`. C'est le nom, pas la description, que montre la fenêtre d'impression de KDE. L'ancienne file `Imprimer_en_PDF` d'une version précédente est supprimée à l'installation ; la désinstallation retire les deux noms.

## 0.10.15
- Debian / Ubuntu : correction de l'imprimante virtuelle. AppArmor interdisait à `cups-pdf` de lancer le script de notification : le PDF était bien créé dans `~/PDF`, mais la fenêtre « Enregistrer le PDF » n'apparaissait jamais. L'installeur ajoute maintenant une autorisation précise (script de notification + lecture de `/etc/paperspecs`) dans le fichier de réglages locaux d'AppArmor prévu pour cela (bloc balisé « boite-a-outils-dolphin »), puis recharge le profil. La désinstallation retire ce bloc et recharge le profil. Sans AppArmor (Fedora, Mageia), rien ne change.

## 0.10.14
- Imprimante virtuelle : son nom affiché devient « Imprimer en PDF (Boîte à outils Dolphin) », pour la reconnaître au premier coup d'œil parmi les autres entrées « PDF » et « Imprimer dans un fichier » des fenêtres d'impression. Le nom technique `Imprimer_en_PDF` ne change pas ; une réinstallation met à jour la description d'une imprimante déjà créée.
- Désinstallation : le journal n'annonce plus « imprimante retirée » si elle n'existait déjà plus ; il indique alors seulement que la configuration CUPS-PDF a été restaurée.

## 0.10.13
- Assistant : les apostrophes des textes (avertissement Mageia, noms et descriptions de paquets) ne s'affichent plus sous la forme `&#x27;`.
- Assistant : le texte sous le titre « Paquets système » (trois ou quatre lignes) n'est plus coupé.
- Journaux : les séquences de contrôle du terminal émises par `su` (ex. `]3008;start=…`) sont retirées du journal technique.
- Mageia / Debian : l'installeur ne tente plus de régler SELinux (`semanage`) quand SELinux n'est pas actif, ce qui produisait une erreur « La stratégie SELinux n'est pas gérée » dans le journal. Le marqueur SELinux n'est écrit que si le réglage a réellement réussi.

## 0.10.12
- Installation des composants Qt : fonctionne maintenant sur les systèmes où `sudo` n'est pas autorisé pour l'utilisateur (cas par défaut de Mageia, fréquent sur Debian). Sur Mageia, le mot de passe demandé est celui de **root** (via `su`) ; ailleurs `sudo` est essayé d'abord, puis `su`. Le message d'erreur précise que le mot de passe est refusé ou que le compte n'a pas de droits d'administration. Nouveau script `scripts/su_run.py`.

## 0.10.11
- Installeur : la fenêtre « Emplacement permanent de l'installeur » n'apparaît plus avant la question sur les composants Qt (elle donnait l'impression de lancer l'ancien installeur). L'information est maintenant donnée sur la dernière page de l'assistant ; seul le menu classique (si l'assistant est impossible ou refusé) l'affiche en fenêtre kdialog, juste avant ce menu.

## 0.10.10
- Mageia : correction de la détection. Mageia déclare `ID_LIKE="mandriva fedora"` et était pris pour une Fedora (RPM Fusion, options propres à Fedora) ; son `ID` est maintenant testé en premier.
- Mageia : noms de paquets vérifiés sur Mageia 10 (dnf) : `python3-qt6` (+ `python3-qt6-webengine`) au lieu de `python3-pyqt6`, `poppler` au lieu de `poppler-utils`, `tesseract-fra` au lieu de `tesseract-langpack-fra`, `imagemagick` en minuscules. `python3-pymupdf` et `ocrmypdf` n'existent pas dans les dépôts : l'éditeur PDF fonctionne sans PyMuPDF (moteur de lecture de secours) et la fonction OCR n'est pas proposée sur Mageia (un avertissement l'indique).
- Toutes distributions : si PyQt6 est absent (système tout neuf), l'installeur propose d'abord de l'installer (avec un mot de passe), puis ouvre l'assistant graphique ; en cas de refus ou d'échec, l'ancien menu est utilisé comme avant. Ces composants ne sont pas retirés par une désinstallation ultérieure.

## 0.10.9
- Éditeur PDF avancé : le premier « Enregistrer » d'un fichier ouvert demande « Enregistrer par-dessus « nom.pdf » ? » avec trois choix (Écraser / Autre nom… / Annuler, « Autre nom… » par défaut, info-bulle sur chaque bouton). Après, chaque enregistrement est immédiat. Pour un nouveau document ou un assemblage, la fenêtre de nom reste utilisée. Un enregistrement par « Autre nom… » reste silencieux (message dans la barre du bas).
- Éditeur PDF avancé : le nom affiché en haut (et le titre de la fenêtre) suit le fichier réellement enregistré, avec un repère « • modifié » tant que le travail n'est pas enregistré. « Nouveau » repart sans fichier associé.

## 0.10.8
- Éditeur PDF avancé : création et enregistrement plus sûrs. Le PDF est d'abord construit dans un fichier temporaire (même dossier), vérifié (`qpdf --check`, bon nombre de pages), puis remplace d'un coup le fichier précédent. Si une étape échoue ou dépasse son délai (conversion, qpdf, normalisation, compression), un message clair s'affiche, le PDF précédent reste intact, le travail dans l'éditeur est conservé et les fichiers temporaires sont supprimés.

## 0.10.7
- Éditeur PDF avancé : bouton « Enregistrer » (et Ctrl+S) qui réécrit directement le dernier PDF créé, sans fenêtre ni question (un message dans la barre du bas confirme l'heure). Avant le premier enregistrement, il demande le nom comme « Créer le PDF » ; il n'écrase jamais le fichier d'origine tout seul. « Créer le PDF » propose maintenant le dernier nom utilisé.
- Éditeur PDF avancé : le cadre « Ordre final » se règle en largeur en tirant sa bordure gauche ; la largeur est mémorisée.

## 0.10.6
- Éditeur PDF avancé : en fermant (bouton Annuler, Échap ou croix) avec du travail non enregistré (pages cochées, ordre changé, pages supprimées ou retouchées), une confirmation « Oui, fermer / Non, continuer » évite la fermeture accidentelle. Pas de question si rien n'a changé, ni après la création du PDF.

## 0.10.5
- Éditeur PDF avancé : texte en gras plus net (graisse 600 au lieu de 700) et plus de rognage sur l'onglet « Vignettes » : les deux onglets ont la même graisse, et leur largeur est calculée pour le texte gras.

## 0.10.4
- Éditeur PDF avancé : la touche Suppr supprime les pages cochées de la grille (même fonction et même confirmation que le bouton « Supprimer »). Le texte d'aide au-dessus de la grille reste maintenant à jour après une suppression, un import ou « Nouveau ».

## 0.10.3
- Éditeur PDF avancé : bouton « ↺ Ordre d'origine » au-dessus de la grille, qui remet toutes les pages dans leur ordre de départ (après confirmation). Grisé tant qu'aucune page n'a été déplacée.

## 0.10.2
- Éditeur PDF avancé, grille de gauche : les pages sont plus grandes par défaut et un curseur « Taille des pages » (ou Ctrl + molette dans la grille) règle leur taille ; le réglage est mémorisé.
- Remettre les pages dans l'ordre directement dans la grille : on glisse une page à sa nouvelle place. Un trait bleu montre où elle sera insérée, la page d'origine est grisée, la grille défile toute seule près des bords, Échap annule. Les autres pages se décalent (insertion, plus d'échange).
- Clic droit sur une page : déplacer au début, à la fin, à une position précise, ou l'ouvrir dans la visionneuse.
- Cocher une page se fait maintenant au relâchement du clic (pour ne pas cocher en commençant à glisser).
- « Ordre final » (à droite) : fonctionnement inchangé (échange de deux pages), il reste synchronisé avec la grille.

## 0.10.0
- Multi-distributions (expérimental) : l'installeur détecte la distribution (`/etc/os-release`), la famille (Fedora, Mageia, Debian/Ubuntu et dérivés) et la version de Plasma. Colonne de gauche de l'assistant : « Distribution · gestionnaire · Plasma x.y ». Sous Plasma 5 : note d'avertissement (installation non bloquée). Sans Dolphin/kdialog ou distribution inconnue : installation refusée avec un message clair.
- Gestionnaire de paquets abstrait : `dnf` (Fedora, Mageia) ou `apt` (Debian, Ubuntu, Kubuntu). Les noms de paquets sont traduits (ex. `ImageMagick` → `imagemagick`, `cups-pdf` → `printer-driver-cups-pdf`). Les listes de paquets de l'installation et de la désinstallation viennent d'une source unique.
- Désinstallation sûre sous apt : simulation (`apt-get -s remove`) ; un paquet qui entraînerait le retrait d'un autre paquet est écarté ; suppression sans cascade (`--no-autoremove`).
- RPM Fusion et SELinux uniquement sur Fedora / si `semanage` existe.
- Éditeur PDF : repli sur le module `fitz` quand `pymupdf` n'existe pas (Ubuntu 24.04).
- Fedora : comportement inchangé (mêmes commandes, vérifié par test automatique). Mageia : noms de paquets à confirmer en test réel. Messages d'erreur des scripts : citent encore `dnf`.

## 0.9.21
- Assistant : le titre de la fenêtre dit « Désinstallation » (et non plus « Installation ») en mode désinstallation.

## 0.9.20
- Désinstallation dans l'assistant (même cadre que l'installation) : Bienvenue, Choix de ce qu'on retire (rien de coché au départ, boutons Tout sélectionner / désélectionner), Mot de passe, Paquets (page dédiée, seulement ceux proposés en toute sécurité, rien de coché), Désinstallation (progression), Terminé (résumé de ce qui a été retiré). L'ancien parcours kdialog reste le repli sans PyQt6.

## 0.9.19
- Installeur : correction d'un ralentissement introduit en 0.9.18 (la liste des paquets installés était relue 40 fois, disque très sollicité, fenêtre qui semblait figée). Elle n'est lue qu'une fois.

## 0.9.18
- Désinstallation : le suivi des paquets ignore la casse (dnf accepte `python3-pymupdf`, rpm exige `python3-PyMuPDF`) : un paquet déjà présent n'est plus noté à tort comme ajouté par l'installeur, et les noms exacts sont utilisés à la suppression. Les listes créées par les versions 0.9.13 à 0.9.17 sont mises à niveau automatiquement (l'entrée douteuse `python3-pymupdf` est retirée).

## 0.9.17
- Le nom affiché de l'installeur devient « Boîte à outils Dolphin » (titre de fenêtre, colonne de gauche, menu de repli, désinstallation, raccourci caché) au lieu de « Dolphin & CUPS-PDF ».

## 0.9.16
- Assistant : correction de la fermeture inattendue après le mot de passe. Quand on validait avec la touche Entrée, le champ mot de passe se désactivait, le focus passait au bouton « Annuler » qui devenait le bouton par défaut, et l'Entrée en cours « appuyait » dessus : la fenêtre se fermait pendant que l'installation continuait. Désormais Annuler et Précédent ne sont plus des boutons par défaut, Entrée est gérée par l'assistant, le champ est mis en lecture seule (au lieu d'être désactivé) et aucune annulation n'est possible pendant la vérification ou l'installation.

## 0.9.15
- Assistant : une exception interne ne ferme plus la fenêtre (PyQt6 arrête tout le programme sinon) ; elle est tracée dans le journal de session avec les étapes de l'assistant (pages, messages reçus, fermeture).
- Installeur : si l'assistant se ferme avant la fin, le résumé de l'installation s'affiche quand même dans une fenêtre à part, et la trace de l'assistant est conservée dans le journal.

## 0.9.14
- Installeur : journal de session (`~/.local/state/dolphin-scripts/logs/session-*.log`) : version, système, étapes franchies, erreurs, messages de l'assistant et fin du journal détaillé — sans jamais le mot de passe. Purge automatique : rien de plus vieux que 14 jours, 10 fichiers au maximum.
- Installeur : si l'assistant se ferme de façon inattendue en cours d'installation, une fenêtre l'indique avec le chemin du journal, au lieu de tout fermer en silence.

## 0.9.13
- Désinstallation, paquets système : l'installeur note désormais les paquets qu'il ajoute réellement (`~/.local/share/dolphin-scripts/packages-installed.txt`) et les fonctionnalités installées. À la désinstallation, seuls sont proposés les paquets qu'il avait ajoutés lui-même, que plus aucune fonctionnalité conservée n'utilise, et que rpm confirme pouvoir retirer sans casser un autre paquet (test à blanc). Plus de `dnf remove -y` (qui retirait aussi, sans prévenir, les logiciels dépendants) : suppression exacte avec `rpm -e`. Paquets système sensibles (cups, system-config-printer, e2fsprogs…) jamais proposés. Installation antérieure à la 0.9.13 : aucun paquet n'est proposé.
- Nouvelle icône de l'installeur (flèche d'installation verte) pour l'assistant et le menu.

## 0.9.12
- Installeur : si l'assistant ne démarre pas, l'erreur est écrite dans `/tmp/install-wizard-last.log` et affichée avant l'ancien menu, au lieu d'un repli silencieux.
- Installeur : correction du vrai défaut — le catalogue des fonctionnalités n'était défini qu'après le lancement de l'assistant (catalogue vide, l'assistant se fermait aussitôt). Il est maintenant défini avant.

## 0.9.11
- Installeur : nouvel assistant en une seule fenêtre à cadre unique (style Windows), avec colonne d'étapes à gauche (Accueil, Fonctionnalités, Mot de passe, Installation, Fin) et boutons Précédent / Continuer. Il remplace la suite de petites fenêtres : accueil (Installer / Désinstaller), choix des fonctionnalités, mot de passe (vérifié, nouvel essai possible), progression et résumé final dans le même cadre. L'information « emplacement permanent » est affichée sur la page finale.
- La désinstallation lancée depuis l'assistant passe encore par les fenêtres kdialog habituelles.
- Sans PyQt6, ou sans kdialog, l'ancien parcours (fenêtres kdialog) est conservé.
- Nouveau fichier `scripts/install_wizard.py`.

## 0.9.10
- Installeur : correction de la fenêtre de progression qui s'étirait sur tout l'écran (la liste des étapes tenait sur une seule ligne). Elle est maintenant une vraie fenêtre Qt de largeur fixe (600 px), au thème de KDE (clair ou sombre), avec barre de progression arrondie et liste des étapes qui passe à la ligne. Sans PyQt6, repli sur la barre kdialog, désormais à largeur fixe aussi.
- Installeur : la fenêtre de fin est aussi une fenêtre Qt (thème clair/sombre, défilement si besoin, bouton « Terminer ») ; repli sur kdialog sans PyQt6.
- Nouveau fichier `scripts/install_ui.py` (progression + message final).

## 0.9.9
- Installeur : nouvelle fenêtre de choix des fonctionnalités (PyQt6) : pictogrammes, groupes (PDF, Images, Vidéo et audio, Fichiers et dossiers), pastilles « Qt ~50 Mo », boutons « Tout sélectionner » / « Tout désélectionner », compteur. La longue fenêtre d'explication qui précédait est supprimée (les descriptions sont dans la liste). Sans PyQt6, l'installeur retombe sur la liste kdialog, avec émojis et une ligne « Tout sélectionner » en tête.
- Installeur : la barre de progression indique « Étape k sur N », le nom de l'étape et la liste ✓ / ⏳ / · des étapes.
- Installeur : la fenêtre de fin est plus claire : bandeau de succès, tableau « Où la trouver » (menu clic droit, imprimante, raccourci), tableau « Où c'est installé », chemin du journal.
- Éditeur : repère de déplacement dans « Ordre final » plus épais et plus visible.

## 0.9.8
- « Ordre final » : le glisser-déposé natif de Qt est remplacé par un déplacement à la souris géré par l'outil (il affichait un « sens interdit » partout selon le système). On appuie sur une vignette, on la déplace, un repère coloré montre où elle ira, on relâche. Échap annule, la liste défile toute seule près des bords, un simple clic sélectionne comme avant. Fonctionne en mode Vignettes et en mode Liste.

## 0.9.7
- Glisser-déposé dans « Ordre final » : la liste accepte maintenant tout dépôt venant d'elle-même. Avant, Qt pouvait refuser le dépôt (curseur au milieu d'une vignette, ou entre deux) et le geste ne faisait rien, surtout en mode « Vignettes ». Les boutons ▲/▼ restent disponibles.

## 0.9.6
- « Normaliser en A4 » (éditeur et fusion clic droit) : les pages sont maintenant mises en A4 EXACT en gardant l'orientation de chaque page. Une page paysage donne une feuille A4 paysage (avant, elle était tournée de 90° sur une feuille portrait, et la taille obtenue n'était pas toujours exactement A4). Le contenu est mis à l'échelle sans déformation et centré. Utilise `pdftocairo` (poppler), repli sur l'ancienne méthode Ghostscript s'il est absent.
- Libellés et aide plus clairs : l'option concerne TOUTES les pages et précise que portrait/paysage est conservé.

## 0.9.5
- « Fusionner en PDF » (clic droit) : quand les 2 fichiers sélectionnés sont des PDF d'une seule page (ex. deux pages de passeport, recto/verso d'une carte), nouvelle option « Recto/verso » : les deux pages sont placées sur UNE seule feuille A4, l'une au-dessus de l'autre ou côte à côte, avec rognage du blanc (comme le bouton « Combiner » de l'éditeur). Les autres cas (3 PDF ou plus, PDF de plusieurs pages) ne changent pas. Pour un assemblage plus poussé, l'entrée « PDF : Assembler dans l'éditeur avancé… » reste disponible.

## 0.9.4
- Compression du PDF en 4 niveaux au choix : Légère (300 ppp), Moyenne (200 ppp), Forte (150 ppp), Maximale (100 ppp), dans l'éditeur (liste à côté de « Compresser ») et dans la fusion de PDF du clic droit. Le texte n'est pas touché ; la taille avant/après est affichée ; le PDF n'est remplacé que s'il est plus petit.
- La définition de compression est calculée pour une page A4 : un scan placé sur une page minuscule n'est plus réduit à ~500 px (l'ancienne compression « ebook » ramenait un devoir de 46 Mo à 0,5 Mo inutilisable).
- Nouveau module partagé `pdf_compress.py` (installé avec la fusion de PDF et l'éditeur).
- La fenêtre de l'éditeur s'ouvre un peu plus large (1500 px) pour que la barre d'outils tienne en entier.

## 0.9.3
- Nouveau bouton « Restaurer » (barre d'outils) : remet les pages cochées dans leur état d'origine (annule « Rendre lisible », filtres, rotation, annotations).
- Visionneuse : « Quitter sans enregistrer » propose aussi de remettre la page dans son état d'origine quand elle avait déjà été modifiée avant l'ouverture ; le bouton « Fermer » devient « Appliquer ».
- Barre d'outils plus compacte (largeur des boutons ajustée au texte) pour tenir sur 1440 px avec les nouveaux boutons.

## 0.9.2
- Les pages de PDF de scans à page minuscule (ex. 241 x 331 pt contenant une image 2550 x 3508 px) étaient rendues à seulement ~900 px dans la visionneuse et pour « Rendre lisible » : texte gras et écriture abîmée. La résolution de rendu est maintenant adaptée à la taille de la page (≈3500 px sur le grand côté, 200 ppp minimum).

## 0.9.1
- Filtre Auto / bouton « Rendre lisible » corrigé : sur un scan propre en 300 ppp, il épaississait le texte et effaçait l'écriture au stylo. Il garde maintenant l'épaisseur du texte et l'écriture, et ne lisse plus le grain qu'en fonction du bruit réellement mesuré.
- Visionneuse : bouton « Quitter sans enregistrer » (abandonne les retouches de la page affichée). La touche Échap ne ferme plus la visionneuse (elle désélectionne l'annotation).

## 0.9.0 — première version numérotée
Reprend tout le travail des anciennes versions v1 à v36 (ancienne numérotation).

- Éditeur de PDF avancé : sélection, réordonnancement, import, scanner, fusion recto/verso, normalisation A4, compression, réparation des PDF abîmés.
- Nouvelle interface : barre d'outils à icônes, thème automatique KDE (clair/sombre), vignettes soignées, « Ordre final » en vignettes ou en liste, barre d'état, bouton À propos (F1).
- Visionneuse : zoom et déplacement, navigation page par page, rotation, miroir, filtres (Auto « rendre lisible », gris, noir et blanc, document), luminosité/contraste, redressement, rognage, capture/gommage, annuler/rétablir/original, impression.
- Annotations : surligneur fluo, stylo, texte, flèche, formes, signature (dessinée ou importée), tampons, masquage, loupe, grille.
- Bouton « Rendre lisible » : applique le filtre Auto à toutes les pages cochées.
- Clic droit : « Assembler dans l'éditeur avancé » (2 fichiers ou plus), fusion PDF avec options A4/compression, images → PDF avec correction EXIF, option recto/verso sur une page A4.

À valider par des tests réels avant de passer en 1.0.0.
