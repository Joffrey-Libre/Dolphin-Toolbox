# -*- coding: utf-8 -*-
"""Texte du mode d'emploi (HTML), au vouvoiement. Les titres <h1>/<h2> alimentent le sommaire."""

def _raccourcis_du_code():
    """Les raccourcis viennent de la liste unique SHORTCUT_SECTIONS de l'éditeur : le guide ne peut pas la contredire."""
    import ast, os
    src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "pdf_dialogs.py"),
               encoding="utf-8").read()
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "SHORTCUT_SECTIONS":
            return ast.literal_eval(node.value)
    raise LookupError("SHORTCUT_SECTIONS introuvable dans scripts/pdf_dialogs.py : le guide n'aurait plus de raccourcis")


def _tables_raccourcis():
    import html as h
    out = []
    for titre, lignes in _raccourcis_du_code():
        out.append(f"<h2>{h.escape(titre)}</h2>\n<table class=\"liste\">\n<tr><th>Touche</th><th>Action</th></tr>")
        for touches, quoi, _q in lignes:
            out.append(f"<tr><td>{h.escape(touches)}</td><td>{h.escape(quoi)}</td></tr>")
        out.append("</table>")
    return "\n".join(out)


def fig(nom, legende, largeur=100):
    return (f'<figure style="width:{largeur}%"><img src="captures/{nom}" alt="{legende}">'
            f'<figcaption>{legende}</figcaption></figure>')

def astuce(titre, texte):
    return f'<div class="note"><b>{titre}</b> {texte}</div>'

def attention(texte):
    return f'<div class="warn"><b>À savoir.</b> {texte}</div>'

def corps(version):
    P = []
    a = P.append

    # ───────────────────────── 1. Bienvenue
    a(f'''<section class="chap" id="bienvenue"><h1>Bienvenue</h1>
<p>La <b>Boîte à outils Dolphin</b> ajoute à votre gestionnaire de fichiers <b>Dolphin</b> (KDE Plasma) des
fonctions utiles au quotidien, directement dans le menu du clic droit : convertir ou fusionner des PDF,
rendre un scan lisible, redimensionner des photos, comparer deux dossiers, formater une clé USB…
Son outil principal est un <b>éditeur de PDF avancé</b>, qui occupe la plus grande partie de ce guide.</p>

<h2>Comment lire ce guide</h2>
<ul>
<li>Vous voulez simplement <b>installer</b> la boîte à outils : lisez le chapitre « Installer et désinstaller ».</li>
<li>Vous voulez savoir ce que le <b>clic droit</b> sait faire : voyez « Les fonctions du clic droit ».</li>
<li>Vous voulez <b>modifier un PDF</b> : lisez les chapitres sur l'éditeur, dans l'ordre la première fois.
Vous pourrez ensuite revenir à la page qui vous intéresse grâce au sommaire cliquable.</li>
<li>Un souci ? Allez directement à « Dépannage ».</li>
</ul>
{astuce("Astuce.", "Ce document est interactif : chaque ligne du sommaire est un lien, les signets du lecteur PDF permettent de naviguer, et le lien « ↑ Sommaire » en haut de chaque chapitre ramène ici.")}

<h2>Ce que contient la boîte à outils</h2>
<table class="liste">
<tr><th>Famille</th><th>Fonctions</th></tr>
<tr><td><b>PDF</b></td><td>Conversion et fusion de PDF · impression virtuelle en PDF · OCR (texte cherchable) · PDF vers ODT · <b>éditeur de PDF avancé</b> · raccourci sur le Bureau · assistant IA local (facultatif)</td></tr>
<tr><td><b>Images</b></td><td>Redimensionnement en masse · planche contact de photos</td></tr>
<tr><td><b>Vidéo et audio</b></td><td>Conversion, extraction de l'audio, compression · conversion, normalisation du volume, fusion · extraction et gravure d'un CD audio</td></tr>
<tr><td><b>Fichiers et dossiers</b></td><td>Empreintes (MD5, SHA) · nettoyage des noms de fichiers · détection de doublons · renommage avancé · ouverture dans KRename · synchronisation de dossiers · droits d'accès d'un fichier · chiffrement GnuPG · comparaison de dossiers · formatage rapide d'une clé USB ou d'une carte SD</td></tr>
</table>
<p>Chaque fonction est <b>indépendante</b> : vous n'installez que ce dont vous avez besoin, et l'installeur
ne télécharge que les paquets système qui lui sont nécessaires.</p>

<h2>Distributions prises en charge</h2>
<p>Fedora (testé en conditions réelles), Debian 13, Kubuntu 26.04 et Mageia 10 (testés en machine virtuelle). Ubuntu 26.10 :
l'installation a été signalée comme fonctionnelle par un utilisateur. Il faut KDE Plasma 6 (Dolphin et kdialog). L'installeur reconnaît la distribution et adapte
la commande de paquets (<code>dnf</code> sous Fedora, <code>urpmi</code> sous Mageia, <code>apt</code> sous Debian et Ubuntu) et les noms de paquets : par exemple, pour les droits d'accès, <code>polkit</code> sous Fedora et Mageia, <code>pkexec</code> sous Debian et Ubuntu ; pour le chiffrement, <code>gnupg</code> sous Debian et <code>pinentry-qt5</code> ou <code>pinentry-qt6</code> sous Mageia. Kleopatra est facultatif : si le dépôt de la distribution ne la propose pas, l'installation continue sans elle et le chiffrement par mot de passe seul reste possible.</p>
<p><b>Debian 13</b> : le composant <code>pkexec</code> n'est pas installé par défaut. Si besoin, l'assistant le signale dans une page jaune avec la commande à copier (<code>sudo apt install pkexec</code>) ; il peut aussi continuer sans, en demandant le mot de passe dans sa propre fenêtre.</p>
<p>Sous Mageia, deux composants manquent dans les dépôts : <code>ocrmypdf</code> et <code>PyMuPDF</code>. L'éditeur de PDF fonctionne sans eux ; seuls l'entrée « OCR » du clic droit et les suggestions du profil dans les formulaires non éditables ne sont pas proposées. Le <code>ffmpeg</code> des dépôts principaux suffit pour l'audio, l'extraction de CD et la vidéo WebM ; pour les conversions vidéo en MP4 (H.264) et H.265, activez le dépôt « Tainted » dans le Centre de contrôle Mageia (« Gérer les sources de logiciels »), puis mettez <code>ffmpeg</code> à jour.</p>
<p>Si un paquet n'existe pas dans les sources de logiciels de votre ordinateur (c'est possible si certaines sources sont désactivées), l'installation continue avec tout le reste : le résumé final indique les paquets manquants et la commande qui permet de vérifier vos sources (<code>dnf repo list --all</code> ou <code>apt policy</code>). Une fois les sources corrigées, relancez l'installeur : il ajoute ce qui manque.</p>
</section>''')

    # ───────────────────────── 2. Installer
    a(f'''<section class="chap" id="installer"><h1>Installer et désinstaller</h1>
<h2>Lancer l'installation</h2>
<p>C'est le plus simple : <b>double-cliquez sur le fichier <code>install.sh</code></b> dans Dolphin, dans le dossier de la boîte à outils. Si Dolphin vous demande ce qu'il doit faire du fichier, choisissez de l'<b>exécuter</b>. Ce double-clic a fonctionné sur toutes les distributions testées (Fedora, Debian 13 et Mageia 10) : aucune commande à taper.</p>
<p>Une fenêtre graphique prend le relais. Elle vous guide en quatre temps : <b>Bienvenue</b>, <b>Choix des fonctionnalités</b>,
<b>Mot de passe</b> (demandé une seule fois, pour les paquets système), puis <b>Installation</b> et <b>Terminé</b>.</p>
<ul>
<li>Chaque fonctionnalité se coche <b>case par case</b>. Une pastille « Qt » signale qu'elle a besoin des composants Python/Qt
(un petit téléchargement).</li>
<li>Rien n'est coché d'office : vous décidez.</li>
<li>La fenêtre de fin indique <b>où tout a été installé</b>.</li>
</ul>
<h3>Si le double-clic ne lance rien</h3>
<p>Cela arrive quand le fichier a perdu son droit d'exécution (certains outils de décompression l'enlèvent) : il s'ouvre alors dans un éditeur de texte, ou rien ne se passe. Pas besoin du terminal : <b>clic droit sur <code>install.sh</code> → Propriétés → onglet « Droits d'accès »</b>, puis cochez <b>« Autoriser l'exécution du fichier en tant que programme »</b> (case entourée en rouge ci-dessous). Validez avec « Ok », puis double-cliquez de nouveau sur le fichier.</p>
{fig("40-droit-executer.png", "Clic droit sur install.sh, Propriétés, onglet « Droits d'accès » : la case à cocher est entourée en rouge.", 60)}
<p><b>Dernier recours seulement</b> (si même cela ne suffit pas), ouvrez un terminal dans le dossier de la boîte à outils et tapez :</p>
<pre>chmod +x install.sh
./install.sh</pre>
<p>Cette ligne de commande fait la même chose que la case cochée, puis lance la même installation : le résultat est identique.</p>

<h2>Où se trouve quoi</h2>
<table class="liste">
<tr><th>Élément</th><th>Emplacement</th></tr>
<tr><td>Scripts lancés par le clic droit</td><td><code>~/scripts/dolphin/</code></td></tr>
<tr><td>Entrées du menu clic droit</td><td><code>~/.local/share/kio/servicemenus/</code></td></tr>
<tr><td>Copie permanente de l'installeur (pour ajouter ou retirer des fonctions plus tard)</td><td><code>~/Logiciels/dolphin-scripts/</code></td></tr>
<tr><td>Ce mode d'emploi</td><td><code>~/Logiciels/dolphin-scripts/Mode-d-emploi.pdf</code></td></tr>
<tr><td>Journaux d'installation et de désinstallation</td><td><code>~/Logiciels/dolphin-scripts/journaux/</code></td></tr>
<tr><td>Dossier de sortie de l'imprimante virtuelle PDF</td><td><code>~/PDF/</code></td></tr>
<tr><td>Signatures et profils de l'éditeur</td><td><code>~/.config/dolphin-scripts/</code></td></tr>
</table>
{astuce("Bon à savoir.", "Après une installation, redémarrez Dolphin si les nouvelles entrées n'apparaissent pas tout de suite dans le menu du clic droit.")}

<h2>L'assistant IA (facultatif)</h2>
<p>Une case permet d'installer l'<b>assistant IA local</b> : l'installeur met en place Ollama et un modèle de langage
(téléchargement d'environ 10 Go, après confirmation). Tout fonctionne ensuite <b>sur votre ordinateur</b> :
aucun document ne part sur Internet. L'éditeur s'en sert pour repérer les noms et adresses à masquer,
relire le texte lu par l'OCR et traduire un document. Voir le chapitre « L'assistant IA ».</p>

<h2>Ajouter ou retirer des fonctions</h2>
<p>Relancez simplement <code>~/Logiciels/dolphin-scripts/install.sh</code> : le menu propose d'installer d'autres fonctions
ou de <b>désinstaller</b> celles dont vous n'avez plus besoin. Rien n'est jamais retiré sans confirmation. La désinstallation
propose aussi de retirer les paquets système que l'installeur avait lui-même ajoutés et que plus rien n'utilise ;
aucune case n'est cochée par défaut.</p>
{attention("Le sous-dossier <code>journaux/</code> n'est jamais effacé, ni par une mise à jour, ni par une désinstallation : il vous sert de trace en cas de problème.")}
<p class="retour"><a href="#sommaire">↑ Sommaire</a></p></section>''')

    # ───────────────────────── 3. Clic droit
    a(f'''<section class="chap" id="clicdroit"><h1>Les fonctions du clic droit</h1>
<p>Dans Dolphin, faites un clic droit sur un ou plusieurs fichiers : les entrées de la boîte à outils apparaissent selon
le type de fichier choisi. Chaque fonction ouvre une petite fenêtre qui demande ce qu'il faut, puis travaille et vous prévient à la fin.
Vos fichiers d'origine ne sont jamais écrasés.</p>

<h2>PDF et documents</h2>
<h3>Convertir et fusionner</h3>
<ul>
<li><b>Convertir en PDF / PNG / JPG / GIF / WEBP / ICO</b> : clic droit sur une image ou un document. Le type est reconnu d'après le <b>contenu</b> du fichier, pas seulement son extension : une page web (HTML) enregistrée sans extension, comme certains exports de KMyMoney, est convertie en PDF. Le message final dit ce qui a été réellement créé, et nomme les fichiers refusés.</li>
<li><b>Fusionner en PDF</b> : sélectionnez au moins deux PDF. Si ce sont deux PDF d'une seule page (les deux faces d'un passeport, par exemple),
l'option <i>Recto/verso</i> les place sur <b>une seule feuille A4</b>, l'une au-dessus de l'autre ou côte à côte, avec rognage du blanc.
Deux cases facultatives : <i>Normaliser toutes les pages en A4</i> et <i>Compresser le PDF final</i>.</li>
<li><b>Combiner plusieurs images en un seul PDF</b> : une image par page, dans l'ordre de sélection. Les photos de téléphone sont redressées
(orientation EXIF). La case <i>Mettre toutes les pages au format A4</i> centre chaque image sur une page blanche sans l'agrandir ni la déformer.</li>
<li><b>Assembler dans l'éditeur avancé</b> : sélectionnez au moins deux fichiers (PDF et/ou images) ; tout arrive dans l'éditeur, où vous choisissez l'ordre,
faites pivoter, rognez, avant de créer le PDF.</li>
</ul>
<h3>Rendre un scan utilisable</h3>
<ul>
<li><b>OCR : texte cherchable</b> : un PDF scanné devient consultable (recherche de texte, copier-coller), grâce à <code>ocrmypdf</code>.
Sous Mageia, ce paquet n'existe pas : l'entrée « OCR » du clic droit sur un PDF n'est donc pas proposée, mais l'éditeur de PDF fait quand même l'OCR (avec Tesseract) sur une page scannée.</li>
<li><b>PDF vers ODT</b> : crée un document LibreOffice modifiable. À chaque fois, vous choisissez entre <i>garder la mise en page</i> (tableaux, mise en forme)
ou <i>extraire le texte brut</i>. Si le PDF est un scan sans texte, l'outil propose de lancer l'OCR d'abord plutôt que de produire un document vide.</li>
</ul>
<h3>Imprimer en PDF</h3>
<p>Une vraie imprimante système, nommée « Imprimer_en_PDF_(Boite_a_outils_Dolphin) », est ajoutée. Contrairement à l'option « Imprimer dans un fichier »
de Qt/KDE, elle est disponible dans <b>toutes</b> les applications, y compris celles qui n'utilisent pas Qt. Les PDF arrivent dans <code>~/PDF/</code>.</p>

<h2>Images</h2>
<ul>
<li><b>Redimensionner en masse</b> : plusieurs tailles prédéfinies ; jamais d'agrandissement flou (une image n'est pas agrandie au-delà de sa taille d'origine).</li>
<li><b>Planche contact</b> : une grille de miniatures (image ou PDF) à partir d'un dossier ou d'une sélection, fichiers RAW pris en charge ;
si les photos sont trop nombreuses, la planche est découpée en plusieurs pages lisibles.</li>
</ul>

<h2>Vidéo et audio</h2>
<ul>
<li><b>Vidéo</b> : convertir en MP4, WEBM ou MKV (H.265), extraire l'audio, compresser. L'installeur ajoute au besoin le dépôt RPM Fusion et <code>ffmpeg</code>.</li>
<li><b>Audio</b> : convertir en MP3, OGG, WAV ou FLAC ; normaliser le volume ; fusionner plusieurs fichiers.</li>
<li><b>Extraire et graver un CD audio</b> : copie un CD en FLAC, MP3, Opus… avec titres, pochette et paroles trouvés automatiquement, puis regrave un CD si vous le souhaitez, avec la pochette à imprimer (voir « Extraire un CD audio : pas à pas » et « Graver un CD audio : pas à pas » plus loin). L'installeur ajoute <code>cdparanoia</code>, <code>ffmpeg</code>, <code>eject</code> et <code>cdrdao</code>. Sans lecteur de CD/DVD détecté, l'option est grisée avec l'explication, et une case « Installer quand même » permet de l'installer malgré tout (lecteur externe branché plus tard, par exemple).</li>
</ul>

<h2>Fichiers et dossiers</h2>
<ul>
<li><b>Empreintes (checksum)</b> : génère ou vérifie une empreinte MD5/SHA, pratique pour contrôler un téléchargement. Collez l'empreinte publiée par le site : l'outil dit si elle correspond.</li>
<li><b>Nettoyer les noms</b> : retire les accents, remplace les espaces par des tirets, enlève les caractères problématiques.</li>
<li><b>Détection de doublons</b> : analyse un dossier, suggère automatiquement le fichier à garder, affiche des miniatures (RAW compris) et envoie à la corbeille ce que vous supprimez.</li>
<li><b>Renommage avancé</b> : empilez plusieurs opérations (supprimer, insérer, remplacer, majuscules/minuscules, date de prise de vue, numérotation) avec un aperçu en direct,
une protection contre les conflits de noms et des modèles prêts à l'emploi.</li>
<li><b>Ouvrir dans KRename</b> : lance KRename avec les fichiers sélectionnés (s'il est installé).</li>
<li><b>Synchronisation de dossiers</b> : mode <i>Miroir</i> ou <i>Bidirectionnel</i>, filtre d'exclusion par extension, aperçu visuel avant toute validation ; les suppressions vont toujours à la corbeille.</li>
<li><b>Droits d'accès (administrateur)</b> : clic droit sur un fichier ou un dossier. La fenêtre montre le propriétaire, le groupe et les droits actuels ; vous cochez les droits voulus (ou un préréglage : « Privé (moi seul) », « Lisible par tous », « Modifiable par mon groupe », « Rendre exécutable »), ou « Devenir le propriétaire ». Si vous ne pouviez plus modifier l'élément après le changement (c'est ce que signale le cadenas de Dolphin), une question propose d'en devenir le propriétaire, de laisser l'actuel ou d'annuler ; les éléments des dossiers du système demandent une confirmation renforcée. Le mot de passe d'administrateur n'est demandé qu'en validant, après un résumé du changement. Seul l'élément cliqué est modifié ; la case « Appliquer aussi à tout le contenu » étend le changement au dossier entier (les fichiers y perdent le droit d'exécution, la fenêtre le rappelle). Les dossiers du système, la racine et les dossiers personnels entiers sont refusés.</li>
<li><b>Extraire un CD audio</b> : fenêtre dédiée, lancée à l'insertion d'un CD audio (action proposée par Plasma) ou depuis le menu des applications. Copie en FLAC (par défaut, sans perte), WAV, ALAC, Opus, MP3 ou Ogg Vorbis, avec titres et pochette trouvés automatiquement.</li>
<li><b>Chiffrement GnuPG</b> : « Chiffrer avec GnuPG... » sur un fichier ou un dossier (un dossier devient une archive « .tar.gpg »). Choisissez une de vos clés, lues dans GnuPG (celles de Kleopatra ou KGpg), ou un mot de passe seul ; « Tester cette clé » vérifie le mot de passe de la clé ; « Gérer mes clés (Kleopatra) » ouvre Kleopatra pour en créer une, et la liste se met à jour à son retour. Au tout premier chiffrement, une fenêtre explique le fonctionnement et les précautions ; une case permet de ne plus l'afficher. L'installation ajoute Kleopatra si elle manque. Une clé dont vous n'avez que la partie publique est signalée : vous ne pourriez pas relire le fichier. « Déchiffrer avec GnuPG... » sur un fichier « .gpg » le rétablit à côté, sans rien écraser. L'original reste en place, sauf si vous cochez de le mettre à la corbeille (après vérification du fichier chiffré). Sans la clé privée ou le mot de passe, les données chiffrées sont définitivement illisibles.</li>
<li><b>Comparaison de dossiers</b> : compare deux dossiers (même sur des disques différents) et produit un rapport visuel des différences, avec miniatures et export PDF.</li>
<li><b>Formatage rapide</b> : formate une clé USB, un disque externe ou une carte SD, même non reconnus ou corrompus (FAT32, exFAT, ext4, NTFS). En ext4, la clé est directement utilisable par votre compte.</li>
</ul>
<h3>Droits d'accès : pas à pas</h3>
<p>Un clic droit sur un fichier ou un dossier, puis « Droits d'accès (administrateur)... ». La fenêtre indique le propriétaire, le groupe et les droits actuels, et <b>ne modifie que cet élément</b>. Rien n'est appliqué tant que vous n'avez pas cliqué sur « Appliquer… » : l'autorisation d'administrateur n'est demandée qu'à ce moment-là, après un résumé du changement, par la fenêtre d'authentification de votre système (le logiciel ne voit pas votre mot de passe ; sans cette fenêtre, il le demande lui-même).</p>
{fig("41-droits-fenetre.png", "La fenêtre des droits d'un fichier (comptes et fichier fictifs) : propriétaire, groupe, droits en lecture, écriture et exécution, boutons de préréglages.", 62)}
<ul>
<li><b>Les cases</b> : trois lignes (le propriétaire, le groupe, les autres), trois colonnes (lire, écrire, exécuter ; pour un dossier, « Entrer »). Survolez un bouton pour voir une explication.</li>
<li><b>Les préréglages</b> : « Privé (moi seul) », « Lisible par tous », « Modifiable par mon groupe » et « Rendre exécutable » cochent les bonnes cases d'un clic ; vous pouvez ensuite les ajuster.</li>
<li><b>Devenir le propriétaire</b> : choisit votre compte comme propriétaire. Utile pour un fichier créé par l'administrateur, que vous ne pouvez plus modifier (Dolphin affiche alors un cadenas dessus).</li>
</ul>
{fig("42-droits-avertissement.png", "Si le résultat vous empêcherait d'ouvrir ou de modifier le fichier, une question s'affiche avant d'appliquer.", 50)}
<p>Cette question apparaît quand le propriétaire choisi n'est pas vous et que ni votre groupe ni « les autres » n'ont les droits nécessaires. Trois réponses : <b>devenir le propriétaire</b> (la fenêtre continue), <b>laisser l'autre propriétaire</b> (vous gardez votre choix) ou <b>annuler</b>.</p>
{attention("Pour un élément situé dans un dossier du système (par exemple sous <code>/etc</code> ou <code>/usr</code>), un avertissement renforcé s'affiche, avec « Annuler » comme choix par défaut : un mauvais réglage peut empêcher l'ordinateur de démarrer. Après chaque changement, une fenêtre indique si les droits ont bien été appliqués, avec les droits avant et maintenant.")}

<h3>Extraire un CD audio : pas à pas</h3>
<p><b>Sauvegarder vos vieux CD, simplement.</b> Cet outil ne servira sans doute presque jamais : il est dans la boîte à outils pour ceux qui possèdent encore des CD audio et veulent les conserver sur l'ordinateur, sans se prendre la tête. Un clic suffit pour copier un disque, avec ses titres et sa pochette ; et si vous le souhaitez, vous pouvez le regraver ensuite sur un CD vierge.</p>
<p><b>Si l'option est grisée à l'installation.</b> L'installeur cherche un lecteur de CD/DVD sur l'ordinateur. S'il n'en trouve aucun, l'option est grisée, car elle serait inutile, et il écrit pourquoi.</p>
{fig("48-installeur-sans-lecteur.png", "Aucun lecteur détecté : l'option est grisée, avec la raison et une case pour l'installer quand même.", 62)}
<p>Il peut pourtant être utile de la forcer, en cochant « Installer quand même » : par exemple si vous branchez plus tard un lecteur externe (USB), si un lecteur n'est pas encore reconnu, ou si vous préparez l'installation pour un autre usage. Sans lecteur, l'outil s'installe mais ne trouvera aucun disque à lire tant qu'un lecteur n'est pas branché.</p>
<p>Insérez un CD audio : Plasma propose « Extraire avec la Boîte à outils Dolphin ». Si le CD est déjà dans le lecteur, ouvrez « Extraire un CD audio » depuis le menu des applications. La fenêtre lit le CD, puis cherche toute seule l'artiste, l'album, l'année, les titres et la pochette.</p>
{fig("45-extraction-cd.png", "La fenêtre d'extraction (album fictif) : titres et pochette trouvés, réglages en quelques clics.", 62)}
<ul>
<li><b>Format et qualité</b> : FLAC garde exactement le son du CD (recommandé pour archiver) ; WAV et ALAC sont aussi sans perte. MP3, Opus et Ogg sont plus légers : choisissez alors la qualité (maximale, haute ou compacte). Un format grisé « encodeur absent » demande la version complète de ffmpeg ; FLAC reste toujours possible.</li>
<li><b>Dossier de destination</b> : « Changer… » choisit où ranger la musique ; l'aperçu montre le chemin exact d'un fichier. La case « Me demander le dossier à chaque fois » ouvre un choix de dossier au moment d'extraire.</li>
<li><b>Titres</b> : double-clic sur un titre pour le corriger ; « Corriger les titres… » change l'artiste, l'album ou l'année. Si le CD est inconnu ou sans Internet, les pistes s'appellent « Piste 01… » et vous saisissez les titres. Si le service de recherche n'a pas répondu, la fenêtre le dit : un clic sur « Nouveau CD » refait la recherche (une réponse trouvée est gardée pour ce CD). Plusieurs albums possibles : un menu permet de choisir le bon. Si aucune pochette n'est trouvée, « Choisir une pochette… » permet d'indiquer une image JPG ou PNG.</li>
<li><b>Options</b> : paroles (cherchées sur la base ouverte LRCLIB, intégrées aux fichiers, avec un fichier « .lrc » synchronisé quand il existe ; tous les titres n'en ont pas), pochette (intégrée aux fichiers et enregistrée en « cover.jpg »), éjecter le CD à la fin, vérification renforcée (plus lente, repère mieux les rayures). Décochez des pistes pour n'en extraire que certaines.</li>
<li><b>Enchaîner plusieurs CD</b> : « Nouveau CD » éjecte le disque terminé, remet l'écran à zéro (le format et le dossier choisis sont gardés), puis lit tout seul le CD suivant dès qu'il est inséré. Inutile de relancer la fenêtre.</li>
<li><b>Faire une copie</b> : cette case (grisée s'il n'y a pas de graveur, avec la raison en info-bulle) éjecte le CD d'origine à la fin de l'extraction, crée la pochette en PDF dans le dossier de l'album, puis une fenêtre vous demande d'insérer un CD vierge pour le graver. Pour une copie fidèle, gardez un format sans perte (FLAC ou WAV).</li>
<li>Rien n'est jamais écrasé : un fichier existant reçoit un numéro. Une piste illisible est signalée, les autres sont extraites. À la fin, un bilan propose d'ouvrir le dossier.</li>
<li><b>Disque rayé ou sale</b> : si la lecture d'une piste n'avance plus du tout, elle est abandonnée au bout d'un moment et l'extraction continue avec les suivantes (une piste lente qui avance n'est jamais coupée). Si elle était déjà lue presque jusqu'au bout, ce qui a été lu est gardé et la piste est signalée « incomplète » : il ne manque que les dernières secondes. Le bouton « Annuler » garde toujours les pistes déjà terminées et indique leur dossier. Un nettoyage doux du disque aide souvent.</li>
</ul>
{astuce("Pourquoi FLAC ?", "Le MP3 retire une partie du son pour réduire la taille, définitivement. Le FLAC est une compression sans perte : le fichier est plus petit que le CD mais redonne exactement le même son, et vous pourrez toujours le convertir plus tard en MP3 ou en Opus.")}
{attention("Seul le sommaire du disque (nombre de pistes et durées) est envoyé aux bases MusicBrainz et Cover Art Archive pour trouver l'album. Rien de personnel n'est transmis.")}

<h3>Graver un CD audio : pas à pas</h3>
<p>Deux façons de graver. Dans la foulée d'une extraction : cochez « Faire une copie (graver un CD à la fin) ». Ou à partir de musique déjà sur l'ordinateur : ouvrez « Graver un CD audio » depuis le menu des applications, puis ajoutez des fichiers ou un dossier d'album (FLAC, MP3, WAV, Ogg, Opus, M4A…).</p>
{fig("46-graver-cd.png", "La fenêtre de gravure (album fictif) : pistes dans l'ordre du CD, durée restante, pochette.", 62)}
<ul>
<li><b>Pistes</b> : « Monter » et « Descendre » changent l'ordre, « Retirer » enlève une piste de la liste (le fichier n'est pas effacé), un double-clic corrige un titre ou un artiste. La durée totale est comparée aux 80 minutes d'un CD : en rouge, elle indique ce qu'il y a en trop et la gravure est bloquée.</li>
<li><b>Chercher les infos de l'album</b> : cherche sur Internet le nom exact de l'album, les titres et la pochette, pour que le nom s'affiche plus tard sur le lecteur de CD (CD-Text). Si plusieurs albums correspondent, vous choisissez le bon. Seuls l'artiste, l'album et le nombre de pistes sont envoyés.</li>
<li><b>Gravure</b> : les pistes sont converties au format d'un CD audio (WAV 44,1 kHz, 16 bits), puis gravées avec les titres. Une fenêtre vous demande d'insérer un CD vierge (CD-R) ; un disque qui contient déjà des données n'est jamais gravé. À la fin, la table des pistes du disque est relue et comparée à ce qui devait être gravé. L'option « Lente » est parfois mieux lue par les vieux autoradios.</li>
<li><b>Pochette PDF</b> : une page A4 à imprimer et découper, avec la face avant (12 × 12 cm) et le dos du boîtier cristal (liste des pistes et durées, tranches comprises). Le fond du dos est la pochette agrandie et floutée, assombrie avec un texte blanc ; si la pochette est claire, il est éclairci et le texte devient noir pour rester lisible. « Pochette PDF seule… » la crée sans graver.</li>
</ul>
{fig("47-pochette-pdf.png", "La pochette à imprimer (album fictif) : face avant en haut, dos du boîtier en bas.", 48)}
{attention("Le CD-Text n'est affiché que par les lecteurs qui le gèrent (beaucoup d'autoradios et de chaînes, mais pas tous). Un CD gravé reste lisible partout, même si aucun titre ne s'affiche. La gravure n'a pas pu être essayée avec un vrai graveur avant la publication de cette version : essayez d'abord avec un CD-R bon marché.")}

<h3>Chiffrement GnuPG : pas à pas</h3>
<p>Un clic droit sur un fichier ou un dossier, puis « Chiffrer avec GnuPG... ». Au tout premier chiffrement, une fenêtre explique le fonctionnement et les précautions à prendre ; une case permet de ne plus l'afficher.</p>
{fig("43-chiffrer-explication.png", "L'explication du premier chiffrement : sans la clé ou le mot de passe, les données sont définitivement illisibles.", 62)}
{fig("44-chiffrer-fenetre.png", "La fenêtre de chiffrement (clé de démonstration fictive) : une de vos clés, ou un mot de passe seul.", 62)}
<ul>
<li><b>Avec une de mes clés</b> : la liste reprend les clés de GnuPG (celles créées dans Kleopatra). Une clé dont vous n'avez que la partie publique est signalée : vous ne pourriez pas relire le fichier. « Tester cette clé… » vérifie que son mot de passe est le bon.</li>
<li><b>Avec un mot de passe seul</b> : pas de clé à créer, le mot de passe sert à chiffrer et à déchiffrer.</li>
<li><b>Gérer mes clés (Kleopatra)…</b> : ouvre Kleopatra pour créer une clé ; la liste se met à jour à votre retour. L'installation ajoute Kleopatra si elle manque.</li>
<li>L'<b>original reste en place</b>. Une case permet de le mettre à la corbeille, mais seulement après vérification du fichier chiffré. Un dossier devient une archive « .tar.gpg ».</li>
<li>Pour <b>déchiffrer</b> : clic droit sur le fichier « .gpg », « Déchiffrer avec GnuPG... ». Le résultat apparaît à côté, sans jamais écraser un fichier existant ; si le déchiffrement d'un dossier échoue en cours de route, rien ne reste à moitié restauré.</li>
</ul>
{attention("Sans la clé privée (ou le mot de passe choisi), les données chiffrées sont <b>définitivement illisibles</b>. Enregistrez le mot de passe dans votre gestionnaire de mots de passe <b>avant</b> de créer la clé, et essayez d'abord sur une copie.")}

{attention("Le formatage efface <b>tout</b> le contenu du support. L'outil demande une confirmation explicite avant de commencer : lisez bien le nom du périphérique affiché.")}
<p class="retour"><a href="#sommaire">↑ Sommaire</a></p></section>''')

    # ───────────────────────── 4. Éditeur : démarrer
    a(f'''<section class="chap" id="editeur"><h1>L'éditeur de PDF : prise en main</h1>
<p>L'éditeur de PDF avancé est un petit logiciel complet, intégré au clic droit. Il sert à <b>composer un document</b> à partir de pages de provenances diverses,
à <b>retoucher</b> chaque page, puis à <b>enregistrer</b> le PDF final. Votre fichier d'origine n'est jamais écrasé sans que vous l'ayez demandé.</p>

<h2 id="demarrer">Le lancer</h2>
<ul>
<li><b>Depuis Dolphin</b> : clic droit sur un PDF, puis « PDF : Éditeur avancé… ». Le fichier s'ouvre avec son vrai nom, et l'éditeur propose
d'enregistrer par-dessus ou sous un autre nom.</li>
<li><b>Avec plusieurs fichiers</b> : sélectionnez deux fichiers ou plus (PDF et/ou images), puis « PDF : Assembler dans l'éditeur avancé… ». Ils arrivent dans l'ordre, prêts à être réordonnés.</li>
<li><b>Depuis le Bureau</b> (raccourci facultatif) : l'éditeur demande d'abord ce que vous voulez faire.</li>
</ul>
{fig("18-demarrage.png", "Le choix proposé au lancement par le raccourci du Bureau.", 55)}
<p>« <b>Ouvrir un fichier existant…</b> » ouvre l'explorateur ; un seul PDF s'ouvre comme par le clic droit, plusieurs fichiers ou des images sont assemblés.
« <b>Nouveau document</b> » démarre avec une grille vide : ajoutez ensuite des pages avec « Ajouter des pages » ou « Scanner ». Si vous fermez l'explorateur sans rien choisir,
la question revient.</p>
{astuce("Nom d'un nouveau document.", "Tant que le nom reste « nouveau-document », le premier fichier ajouté lui donne son nom, et le PDF sera proposé sous la forme « nom-personnalise.pdf ». Un nom que vous avez tapé est toujours conservé.")}

<h2 id="fenetre">La fenêtre principale</h2>
{fig("01-fenetre-principale.png", "La fenêtre principale : grille de pages à gauche, « Ordre final » à droite.")}
<p>Elle se compose de trois zones :</p>
<ol>
<li><b>La barre d'outils</b> en haut : <i>Fermer le document, Ajouter des pages, Scanner</i>, les outils de page (<i>Visionneuse, Nettoyer et rogner, Fond et transparence, Restaurer, Recto/verso</i>), la sélection (<i>Tout sélectionner, Tout désélectionner, Supprimer</i>),
les options (<i>Normaliser en A4, Compresser</i>, orientation automatique des scans), <i>Finitions, Sécurité, Formulaire</i>, et pour finir <i>Imprimer, Courriel, En ODT, Enregistrer</i> et le bouton principal <b>Créer le PDF</b>.</li>
<li><b>La grille de pages</b> (au centre) : toutes les pages en miniatures numérotées. Le curseur « Taille des pages » (ou Ctrl + molette) règle leur taille.</li>
<li><b>« Ordre final »</b> (à droite, ou à gauche si vous préférez : bouton en haut du panneau) : l'ordre dans lequel les pages <i>cochées</i> seront assemblées, en vignettes ou en liste. Les flèches ▲ ▼ montent ou descendent la page choisie, « Retirer » l'enlève de l'ordre final.</li>
</ol>
<p>La barre d'état, en bas, résume le nombre de pages, le nombre de pages cochées et le format.</p>

<h2 id="grille">Composer le document</h2>
<table class="liste">
<tr><th>Pour…</th><th>Faites…</th></tr>
<tr><td>Garder ou écarter une page</td><td>Cochez ou décochez sa case, ou faites <b>Ctrl + clic</b> n'importe où sur la page (un simple clic la choisit, sans changer la case). Seules les pages cochées figureront dans le PDF final.</td></tr>
<tr><td>Cocher une série</td><td>Cliquez une page, puis <b>Maj + clic</b> sur une autre : tout ce qui est entre les deux est coché. Vous pouvez aussi tracer un cadre à la souris sur le fond de la grille.</td></tr>
<tr><td>Changer l'ordre</td><td>Glissez-déposez une page à sa nouvelle place ; ou clic droit sur une page : « début », « fin » ou « position… ». Le même menu propose « Ouvrir dans la visionneuse » et « Dupliquer la page ».</td></tr>
<tr><td>Garder une page avant ET après retouche</td><td>Clic droit sur la page, puis <b>« Dupliquer la page »</b> : une copie (avec ses retouches du moment) se place juste après elle, cochée comme elle. Retouchez ensuite l'une des deux : le PDF final contiendra les deux versions.</td></tr>
<tr><td>Supprimer des pages</td><td>Touche <b>Suppr</b> (pages cochées).</td></tr>
<tr><td>Ajouter des pages</td><td>« Ajouter des pages » : un autre PDF, des images, ou un document (docx, odt, txt, convertis automatiquement par LibreOffice). On peut aussi <b>glisser des fichiers depuis Dolphin</b> et les déposer sur la fenêtre, ou les <b>copier</b> dans Dolphin (clic droit, « Copier ») puis faire <b>Ctrl + V</b> dans l'éditeur (un clic droit sur le fond de la grille propose aussi « Ajouter des fichiers… » et « Coller les fichiers copiés ») ; une <b>image copiée</b> (une capture d'écran faite avec Spectacle, par exemple) se colle de la même façon et devient une page. Pendant l'import d'un gros document, une fenêtre indique la page en cours et l'éditeur reste utilisable. Les pages sont ajoutées comme avec « Ajouter des pages » (un dossier ou un type de fichier non pris en charge est ignoré, avec un message).</td></tr>
<tr><td>Numériser</td><td>« Scanner » : numérisation directe avec un scanner SANE ; l'éditeur mémorise le scanner choisi.</td></tr>
<tr><td>Fusionner un recto/verso</td><td>Cochez deux pages puis « Recto/verso » : elles sont placées sur <b>une seule feuille</b>. Une case rogne le blanc autour des documents ; une autre les centre sur une feuille A4 à leur taille réelle, sans les agrandir.</td></tr>
<tr><td>Revenir en arrière sur une page</td><td>« Restaurer » ou, dans la visionneuse, « Original » : la page retrouve son état de départ.</td></tr>
</table>
<p>Les pages <b>déplacées</b> et les pages <b>modifiées</b> portent des repères visuels distincts, pour retrouver d'un coup d'œil ce que vous avez touché.</p>

<h2 id="longs">Les très longs documents</h2>
<p>L'éditeur ouvre aussi des documents de plusieurs milliers de pages. À l'ouverture, il prépare une image de chaque page ; la barre avance page par page (« Page 1250 sur 10000 »). Il s'adapte de lui-même à l'ordinateur, sans réglage à faire :</p>
<ul>
<li><b>Processeur</b> : à partir de 60 pages, le travail est partagé entre plusieurs cœurs (la moitié de ceux de l'ordinateur, 8 au plus, pour que le reste demeure fluide).</li>
<li><b>Mémoire</b> : s'il reste peu de mémoire libre, il en utilise moins à la fois. Au-delà de 200 pages, les miniatures ne sont chargées que lorsqu'elles apparaissent à l'écran.</li>
<li><b>Place temporaire</b> : les images sont rangées dans le dossier temporaire (environ 2 Go pour 10 000 pages) et effacées à la fermeture.</li>
</ul>
<p><b>Exemple mesuré</b> : un PDF de test de 10 000 pages (79 Mo, 1 100 signets, 2 000 notes et surlignages) s'ouvre en 72 secondes sur l'ordinateur de l'auteur (Fedora 44, processeur Ryzen 7 5700G à 8 cœurs, 23 Go de mémoire). La durée dépend de l'ordinateur et du contenu des pages. Sur un document de cette taille, une légère attente est normale en faisant défiler les pages et au moment d'enregistrer.</p>
<h2 id="numeriser">Numériser depuis le scanner</h2>
{fig("24-scanner-personnalise.png", "Numérisation « Personnalisé… » : un seul nom par scanner, source vitre ou chargeur.", 60)}
<p>Les réglages en un clic de la liste (couleur, texte, photo…) utilisent le dernier scanner employé. Le choix <b>Personnalisé…</b> ouvre une fenêtre avec (elle n'est demandée qu'une fois : les réglages sont gardés, et le bouton Scanner numérise ensuite tout de suite, jusqu'à ce que vous changiez de choix ; une info-bulle les rappelle) :</p>
<ul>
<li><b>Scanner</b> : un seul nom par appareil (« HP Smart Tank 7300 series — réseau ») au lieu de plusieurs entrées techniques. Si un nom ne s'ouvre pas, l'éditeur essaie tout seul les autres noms du même scanner. <b>Actualiser</b> relance la recherche.</li>
<li><b>Ajouter un scanner réseau…</b> : pour un scanner non trouvé, on saisit son adresse (par exemple 192.168.1.49) ; l'éditeur la teste et la retient.</li>
<li><b>Source</b> : <b>vitre</b> (une feuille posée à plat) ou <b>chargeur</b> (pile de feuilles ; toutes sont numérisées à la suite, chacune devient une page).</li>
<li><b>Tester</b> : un essai rapide en basse définition, pour vérifier que le scanner répond ; rien n'est ajouté.</li>
<li><b>Enregistrer ce réglage…</b> : garde scanner et réglages sous un nom ; il apparaît dans la liste, avec une étoile, et se lance en un clic.</li>
<li><b>Recto-verso semi-automatique (2 passes)</b> : case proposée avec un chargeur qui ne numérise qu'une face. Le chargeur numérise d'abord les rectos ; vous retournez alors <b>toute la pile d'un bloc</b> (sans changer l'ordre) et la remettez ; les versos sont numérisés, remis dans l'ordre et <b>intercalés</b> (recto 1, verso 1, recto 2…). S'il manque un seul verso, un avertissement vous le signale (normal si la dernière feuille n'a pas de verso ; sinon, vérifiez les pages dans la grille) et l'intercalage se fait. Si l'écart est plus grand, les deux nombres sont affichés et vous choisissez d'intercaler quand même ou d'arrêter. Les versos entièrement vides sont signalés (« Tout garder » par défaut) ; un verso avec seulement un numéro de page n'est pas considéré comme vide.</li>
<li><b>Chargeur vu vide</b> : si le scanner répond « chargeur vide » (pile mal poussée, ou posée pendant qu'il finissait la passe précédente), le logiciel vous demande de recaler la pile puis de cliquer sur « Réessayer », sans essayer d'autres connexions. Chaque appel du scanner est noté dans <code>~/.config/dolphin-scripts/scan.log</code> (durée, code de retour, messages), utile en cas de problème.</li>
<li><b>Avant un scan au chargeur</b> : vitre vide, capot fermé, pile calée contre le fond, sans agrafe ni trombone. Une feuille oubliée sur la vitre peut faire passer des pages en trop (blanches ou striées) ; la fenêtre de scan le rappelle en une ligne.</li>\n<li><b>Fin du scan</b> : si la vérification de la transparence est cochée, une petite fenêtre d'attente reste affichée pendant la finition des pages (bords, sens, redressement) puis pendant la préparation de la fenêtre de vérification.</li>
<li><b>Vérifier la transparence après le scan</b> : case décochable, pour une feuille fine dont le verso se voit à travers. Une fois le scan terminé (et les deux passes intercalées), une fenêtre montre l'<b>original à gauche et le résultat à droite</b> ; on parcourt les pages avec <b>Précédente / Suivante</b>, on règle le curseur, puis <b>Appliquer à toutes les pages</b> ou <b>Garder tel quel</b>. Conseil : faire d'abord un essai sur <b>une seule feuille</b>. La même fenêtre s'ouvre à tout moment avec le bouton <b>Fond et transparence</b> de la barre d'outils, sur les scans cochés d'un PDF déjà ouvert. Sa liste <b>Couleur du fond</b> propose <b>Conserver</b> (rien ne change), <b>Uniformiser</b> (le papier de toutes les pages prend la couleur de la page choisie dans la liste « couleur de la page », utile quand quelques feuilles ont une autre teinte) et <b>Blanc</b> (fond blanc sans toucher au texte). Uniformiser et Blanc aplatissent aussi les marbrures et les taches du papier.</li>
</ul>
{fig("33-verifier-transparence.png", "Vérifier la transparence après le scan (page fictive) : original, résultat, navigation entre les pages et curseur.", 60)}
{fig("38-chargeur-vide.png", "Le scanner voit le chargeur vide : recalez la pile puis « Réessayer » (le logiciel n'essaie pas d'autre connexion).", 75)}
{fig("39-scan-attente-finition.png", "Fin de scan : une petite fenêtre reste affichée pendant la finition des pages, avant la vérification de la transparence.", 40)}
{fig("27-recto-verso-retourner.png", "Entre les deux passes : retournez la pile d'un bloc, puis « Numériser les versos ».", 45)}
{fig("28-scan-progression.png", "La fenêtre de progression rappelle la source et la passe en cours (ici la passe 2 sur 2 : les versos).", 40)}
{fig("29-recto-verso-resultat.png", "Résultat (pages fictives) : recto 1, verso 1, recto 2, verso 2… dans la grille.", 70)}
<p>Les options viennent du scanner lui-même : <b>le recto-verso automatique et le format du papier ne s'affichent que si le scanner les annonce</b>. Un scanner sans ces options ne les montre donc pas, et rien n'est proposé qu'il ne sache faire. Voir aussi « Scanner : vitre ou chargeur ? » dans le dépannage.</p>

<h2 id="options">Options de la barre d'outils</h2>
<ul>
<li><b>Normaliser en A4</b> : toutes les pages du PDF final sont mises en A4 exact (portrait ou paysage conservé). Utile quand une page importée a une taille physique très différente des autres.</li>
<li><b>Compresser</b> (avec un niveau à choisir) : réduit le poids du fichier final, surtout utile pour des scans ou des pages en haute résolution.</li>
<li><b>Orientation automatique des scans</b> : une page numérisée ou importée en image qui est à l'envers ou couchée est redressée toute seule. Décochez la case pour désactiver.</li>
<li><b>Redressement automatique des scans</b> : mesure l'inclinaison du texte de chaque page numérisée et la redresse (quelques degrés au plus ; une page droite ou sans assez de texte n'est pas touchée). La case se coche toute seule à la première numérisation avec le <b>chargeur</b> ; sur la vitre elle reste décochée tant que vous ne la cochez pas. « Restaurer » annule. Pour comprendre pourquoi une page n'a pas été redressée (ou l'a été de travers), l'éditeur tient un <b>journal</b> : <code>~/.config/dolphin-scripts/redressement.log</code> (angle mesuré, décision, angle restant, par page ; aucun contenu de document ; remis à zéro au-delà de 200 Ko).</li>
<li><b>Thème</b> (en bas) : l'éditeur suit par défaut le thème clair ou sombre de KDE ; vous pouvez le forcer.</li>
</ul>

<h2 id="enregistrer">Enregistrer, imprimer, créer</h2>
<ul>
<li><b>Créer le PDF</b> / <b>Enregistrer</b> (Ctrl + S) : produit le PDF final à partir des pages cochées, dans l'ordre choisi. Avant le premier enregistrement, l'éditeur demande où écrire ; ensuite, Ctrl + S réenregistre au même endroit. Après chaque enregistrement, une petite fenêtre propose <b>Continuer à travailler</b>, <b>Ouvrir avec Okular</b> ou <b>Fermer</b> ; sa case « Ne plus me le proposer » la coupe jusqu'à la fermeture de l'éditeur.</li>
<li><b>Signets et liens</b> : les signets du PDF (le sommaire affiché à côté du document) et les liens d'une page à l'autre sont conservés. Ils suivent les pages déplacées ; avec plusieurs PDF réunis, les signets se suivent. Un signet disparaît avec sa page. « Normaliser en A4 » garde les signets mais efface les liens placés dans les pages, et une page retouchée devient une image, sans ses liens. L'éditeur conserve les signets mais ne les affiche pas : ouvrez le PDF dans Okular pour les voir.</li>
<li><b>Vérification avant création</b> : avant d'écrire le PDF, l'éditeur affiche « Le PDF contiendra N page(s) sur M » et, s'il y en a, la liste des pages <b>non cochées</b> qui n'y figureront pas. Cliquez sur « Vérifier d'abord » pour revenir à la grille, ou « Créer le PDF » pour continuer. Quand toutes les pages sont cochées, une case « Ne plus me demander » permet de couper la question ; l'avertissement reste toujours affiché dès qu'une page est laissée de côté.</li>
<li><b>Imprimer</b> (Ctrl + P) : imprime les pages assemblées, après le <a href="#impression">volet d'impression</a> décrit plus bas.</li>
<li><b>Courriel</b> : ouvre votre messagerie par défaut avec les pages cochées en pièce jointe (un PDF au nom du document). Au-delà de 5 Mo, une question propose de <b>compresser d'abord</b> (niveau choisi dans les options) et affiche le gain. Il ne reste qu'à choisir le destinataire : rien ne part tout seul, et aucun fichier n'est créé à côté de l'original.</li>
<li><b>En ODT</b> : convertit les pages cochées en document LibreOffice modifiable (avec OCR d'abord pour un scan).</li>
</ul>
<h2 id="impression">Le volet d'impression</h2>
{fig("23-impression.png", "Le volet d'impression : à gauche les réglages (imprimante, recto-verso, couleurs, qualité, taille sur la feuille, copies, pages), à droite l'aperçu de la page avec défilement. Ici « Page entière » : les bandes blanches sont visibles dans l'aperçu (pages fictives).", 85)}
{fig("34-impression-apercu-sans-bordure.png", "Plein papier sans bordure : le recto-verso est verrouillé sur « Non » et la partie grisée de l'aperçu sera rognée.", 85)}
<p>Avant la fenêtre d'impression du système, un volet propose, <b>à chaque impression</b> :</p>
<ul>
<li><b>L'imprimante</b>, avec des noms lisibles (« Smart Tank 7300 — réseau » ou « — USB »). Les doublons créés automatiquement par la découverte réseau sont masqués (une case permet de les afficher) ; <b>Actualiser</b> relit la liste.</li>
<li>Une ligne d'état : l'imprimante est-elle joignable ? (voir « Imprimante réseau : ça ne sort plus ? » dans le dépannage).</li>
<li>Le <b>recto-verso</b> (non, bord long, bord court) — proposé <b>seulement si la file d'impression l'annonce</b>.</li>
<li><b>Taille sur la feuille</b> : <i>Page entière (marges blanches de l'imprimante)</i> (par défaut) imprime toute la page sans la déformer, en papier ordinaire et à vitesse normale ; l'imprimante garde sa fine marge blanche, et des bandes blanches s'ajoutent si la forme de la page n'est pas celle de la feuille. <i>Plein papier sans bordure (papier photo, une face, lent)</i> (quand l'imprimante le propose, par exemple <i>A4.FB</i> sur les HP Smart Tank) agrandit la page jusqu'à couvrir toute la feuille : plus de marge blanche, au prix de quelques millimètres rognés ; le pilote impose alors un <b>papier brillant</b> et <b>une seule face</b> (le recto-verso est mis sur « Non » et verrouillé, une info-bulle explique pourquoi), l'impression est plus lente et consomme plus d'encre. Sans sans-bordure possible, le choix s'appelle <i>Remplir la page</i> et garde la marge physique de l'imprimante. Le choix est mémorisé.</li>
<li><b>Aperçu à droite du volet</b> : la feuille telle qu'elle sortira, pour chaque page (case <i>Page n de N</i> et curseur pour les faire défiler). En plein papier, la partie qui sera rognée est grisée ; en page entière, on voit les bandes blanches. L'aperçu ne fait défiler que les pages à imprimer : avec « Pages de 2 à 2 », il n'affiche que la page 2. Il montre la découpe, pas les couleurs corrigées.</li>
<li><b>Couleurs plus proches de l'original</b> : <i>Aucune</i>, <i>Légère</i>, <i>Moyenne</i>, <i>Forte</i>. Un scan paraît souvent plus clair et plus pâle une fois imprimé ; cette correction renforce légèrement les couleurs <b>à l'impression seulement</b> (le PDF n'est jamais modifié). Le bouton <b>Page d'essai</b> imprime les quatre niveaux côte à côte pour choisir à l'œil ; le niveau choisi est mémorisé <b>pour chaque imprimante</b>.</li>
<li><b>Étalonner cette imprimante…</b> : la méthode précise, par imprimante (voir le paragraphe « Étalonnage de l'imprimante » juste après). Une fois faite, le choix <i>Étalonnée</i> s'ajoute à la liste des couleurs ; les niveaux manuels restent disponibles.</li>
<li>La <b>qualité d'impression</b> (Normale, Brouillon, Haute), mémorisée par imprimante : l'éditeur lit les réglages du pilote et utilise son mode « Photo » (ou « Best ») pour Haute quand il existe, sinon la qualité standard du système, que le pilote peut ignorer. Le travail est envoyé à la file avec la commande <code>lp</code> ; en cas d'échec, le détail est dans <code>~/.config/dolphin-scripts/impression.log</code>.</li>
<li>Le nombre de <b>copies</b> et, pour « Ordre final », la plage de pages.</li>
<li>« Plus d'options… » ouvre la fenêtre d'impression du système.</li>
</ul>
<h3 id="etalonnage">Étalonnage de l'imprimante</h3>
<p>Chaque imprimante, chaque papier rendent les couleurs à leur manière. L'étalonnage mesure l'écart de <b>votre</b> imprimante et en tire une correction sur mesure, appliquée à l'impression seulement (le PDF n'est jamais modifié).</p>
<ol>
<li>Dans le volet d'impression, cliquez sur <b>Étalonner cette imprimante…</b> et lisez les explications.</li>
<li>L'éditeur imprime une feuille de plages de couleur, sur le papier que vous utilisez le plus souvent (un seul étalonnage par imprimante : gardez le même papier).</li>
<li>Posez cette feuille <b>sur la vitre</b> du scanner (pas dans le chargeur), refermez le couvercle et cliquez sur <b>Numériser</b>. L'éditeur impose la couleur, 300 ppp et la vitre ; désactivez les « améliorations » automatiques éventuelles de votre scanner.</li>
<li>L'éditeur retrouve la feuille, lit les couleurs et <b>vérifie</b> le scan. Si la feuille est coupée, de travers, déformée, si le scan est trop peu défini ou si les plages sont irrégulières, il l'explique et vous propose de numériser à nouveau, sans rien enregistrer.</li>
<li>Vous voyez l'effet <b>avant / après sur votre propre page</b>, puis vous adoptez ou refusez. Si vous adoptez, <i>Étalonnée</i> devient le choix de couleur de cette imprimante.</li>
</ol>
<p><b>Mire déjà numérisée :</b> le bouton <i>J'ai déjà la feuille numérisée…</i> de la première fenêtre (et <i>Choisir un autre fichier…</i> quand une feuille est refusée) lit un fichier image ou PDF d'une mire déjà imprimée par l'éditeur puis numérisée en couleur, 300 ppp, sans amélioration : rien n'est réimprimé. Une feuille refusée est gardée dans <code>~/.config/dolphin-scripts/etalonnage-derniere-mire.png</code>, et le journal d'impression note les mesures. Les points d'encre d'une imprimante à jet d'encre ne sont pas pris pour des rayures ; de vraies bandes ou taches le sont.</p>
{fig("36-etalonnage-mire-deja-numerisee.png", "Première fenêtre de l'étalonnage : imprimer la feuille, ou utiliser une feuille déjà numérisée.", 55)}
{fig("37-etalonnage-feuille-refusee.png", "Une feuille refusée est expliquée et gardée ; « Choisir un autre fichier… » permet d'en essayer une autre.", 50)}
{fig("26-etalonnage-avant-apres.png", "L'avant / après de l'étalonnage, sur votre propre page, avant d'adopter ou de refuser.", 70)}
{attention("Utilisez, pour la mesure, le scanner avec lequel vous numérisez vos documents : l'étalonnage rapproche l'impression du résultat de ce scanner, pas d'une couleur « absolue ». Un nouvel étalonnage s'impose si vous changez de papier, de cartouches ou d'imprimante.")}
{attention("<b>Fonction expérimentale.</b> Essayée sur la HP Smart Tank 7300 de l'auteur, elle donne pour l'instant un résultat moyen : la teinte verte reste plus marquée qu'avec le niveau « Forte », qui se rapproche davantage de l'original. À essayer, mais à comparer avec « Forte ».")}
{attention("La précision dépend de votre scanner et de votre imprimante. Comparez toujours une impression étalonnée à l'original ; si le résultat ne vous convient pas, refaites l'étalonnage ou revenez aux niveaux manuels.")}
{attention("Les niveaux de couleur sont des réglages de départ, établis à partir d'un seul essai : la Page d'essai sert justement à trouver celui qui convient à votre imprimante et à votre papier.")}
{attention("Les PDF abîmés sont réparés automatiquement (cinq méthodes de secours en cascade). Si aucune ne réussit, l'éditeur préfère refuser d'ouvrir le fichier plutôt que de risquer un nombre de pages faux.")}
<p class="retour"><a href="#sommaire">↑ Sommaire</a></p></section>''')

    # ───────────────────────── 5. Visionneuse
    a(f'''<section class="chap" id="visionneuse"><h1>La visionneuse et ses outils</h1>
<p>Un <b>double-clic</b> sur une page l'ouvre dans la visionneuse (ou le bouton « Visionneuse »). C'est là que vous retouchez une page : l'agrandir,
la redresser, l'annoter, y écrire, signer, masquer des informations…</p>
{fig("02-visionneuse.png", "La visionneuse : page au centre, barre d'actions en haut, deux onglets d'outils à droite.")}

<p>Sous la barre du haut, une <b>rangée</b> montre toutes les pages du document, cochées ou non. Cliquez sur un numéro pour ouvrir cette page ; cliquez sur sa case pour la mettre dans le PDF ou l'en retirer. Un point orange signale une page retouchée.</p>

<h2 id="barre">La barre du haut : modifier la page</h2>
<table class="liste">
<tr><th>Bouton</th><th>Rôle</th></tr>
<tr><td>Précédente / Suivante</td><td>Passer à la page voisine (flèches ← →). Chaque page garde son propre historique d'annulation tant que la visionneuse reste ouverte.</td></tr>
<tr><td>Zoom −, Zoom +, Ajuster</td><td>Agrandir ou réduire (Ctrl + molette, Ctrl + 0 pour ajuster). Glissez l'image pour la déplacer.</td></tr>
<tr><td>Pivoter, Redresser, Inverser gauche/droite</td><td>Quart de tour (R) ; angle fin pour une page de travers ; page inversée comme dans un miroir (recliquez pour revenir).</td></tr>
<tr><td>Filtres et luminosité</td><td>Fenêtre de réglage de l'image (voir plus bas).</td></tr>
<tr><td>Fond et transparence</td><td>Fenêtre : transparence du papier et couleur du fond (conserver, uniformiser, blanc).</td></tr>
<tr><td>Nettoyer et rogner</td><td>Améliore une page scannée (voir plus bas).</td></tr>
<tr><td>Fond et transparence</td><td>Atténue le verso qui se voit à travers le papier et harmonise la couleur du fond des scans cochés (voir plus bas).</td></tr>
<tr><td>Rogner, Gommer</td><td>Rogner la page à la main (cadre tracé puis affiné en millimètres) ; effacer une zone.</td></tr>
<tr><td>Copier le texte</td><td>Lire et copier le texte ou le numéro d'une zone (voir plus bas).</td></tr>
<tr><td>Copier la zone, Coller</td><td>Copier une partie de la page comme image et la poser sur une autre page (voir plus bas).</td></tr>
<tr><td>Annuler, Rétablir</td><td>Ctrl + Z, Ctrl + Maj + Z.</td></tr>
</table>
<p>En bas : <b>Original</b> (retour à l'état de départ de la page), <b>Imprimer</b>, <b>En image</b> (enregistre la page en JPG ou PNG, avec un curseur de qualité et le poids du fichier affiché en direct),
<b>Formulaire</b>, <b>Masquage (IA)</b>, <b>Relire (IA)</b>, <b>Traduire (IA)</b>, puis <b>Quitter sans enregistrer</b> et <b>Terminer</b>.</p>
<ul>
<li><b>Terminer</b> ferme la visionneuse en gardant toutes vos retouches (la croix de la fenêtre et Échap font pareil).</li>
<li><b>Quitter sans enregistrer</b> abandonne les retouches de la page affichée. Les pages déjà quittées avec « Précédente / Suivante » restent enregistrées : pour elles, utilisez « Original ».</li>
<li>Rien n'est écrit dans un PDF avant <b>Enregistrer</b> dans la fenêtre principale.</li>
</ul>

<h2 id="outils">Les outils restent actifs</h2>
<p>Un outil choisi dans les onglets de droite <b>reste actif</b> tant que vous n'en choisissez pas un autre : le curseur devient un « I » pour le texte,
une croix pour les autres outils. Posez-en autant que vous voulez à la suite. « Sélection » sert à déplacer, redimensionner ou modifier ce que vous avez posé.</p>

<h2 id="annoter">L'onglet Annoter</h2>
{fig("03-annoter.png", "Annotations posées : surlignage, ovale, flèche, rectangle, tracé au stylo, masquage noir.")}
<ul>
<li><b>Sélection</b> : cliquez sur une annotation pour la déplacer, changer sa couleur ou sa taille, ou la supprimer (touche Suppr). Double-clic sur un texte pour le modifier.</li>
<li><b>Surligneur</b> : surlignage fluo qui laisse le texte lisible. La liste « Forme » propose <b>Rectangle</b> (on glisse, un rectangle bien droit couvre le passage ; un par ligne) ou <b>Trait à main levée</b>. Sept couleurs fluo au choix.</li>
<li><b>Stylo</b> : tracé à main levée. <b>Trait</b> : trait droit, d'épaisseur (jusqu'à très fin) et d'opacité réglables (curseurs « Épaisseur » et « Opacité », aussi juste après le tracé), pour refaire la ligne d'un tableau ; un trait presque horizontal ou vertical se redresse tout seul, Maj ajoute les angles de 45°. <b>Flèche, Rectangle, Ovale</b> : formes. <b>Tableau</b> : redessine un tableau dont les traits sont trop pâles (voir ci-dessous). Le curseur « Opacité » vaut aussi pour le <b>texte</b>, les <b>tampons</b>, les <b>coches</b>, les <b>signatures</b> et le <b>surligneur</b> : un texte un peu atténué s'accorde mieux avec l'encre grise d'un courrier (le <b>masquage</b> reste toujours opaque).</li>
<li><b>Masquer</b> : un aplat noir qui cache une information (voir « Masquer des informations »).</li>
<li><b>Couleur</b> et <b>Taille</b> : réglages communs. <b>Loupe</b> pour voir un détail, <b>Grille d'alignement</b> pour vérifier un alignement.</li>
</ul>
<p>Le bouton « Supprimer » enlève l'annotation sélectionnée. Pour défaire la dernière, utilisez Annuler (Ctrl + Z).</p>

<h2 id="texte">L'onglet Texte</h2>
{fig("04-texte.png", "L'onglet Texte : texte libre, coche, tampon REÇU et signature posés sur la page.")}
<ul>
<li><b>Texte</b> : cliquez à l'endroit voulu (le milieu de la première ligne du texte se pose sur le curseur), puis tapez (par exemple pour remplir un formulaire scanné). Pour le déplacer, glissez-le (un clic sur un texte déjà posé le sélectionne, sans en poser un autre) ; un double-clic le modifie. Le curseur « Taille » agit sur l'élément que vous venez de poser ou de cliquer. Cela vaut aussi pour les tampons, signatures et coches, tant que leur outil est actif. Dans la fenêtre de saisie, Entrée va à la ligne et Ctrl + Entrée valide.</li>
<li><b>Taille après la pose</b> : pour tous ces outils, posez d'abord l'élément, puis réglez le curseur « Taille » : il agit sur le dernier élément posé, jusqu'au clic suivant.</li>
<li><b>Coche</b> : pose une croix, une coche ✓ ou un rond plein, centré sur le point cliqué. Idéal pour cocher une case d'un formulaire scanné ; l'outil reste actif pour cocher plusieurs cases.</li>
<li><b>Tampon</b> : « REÇU », « PAYÉ », « PAYÉ le… » (la date se saisit, préremplie avec aujourd'hui), « NUMÉRISÉ », « NUMÉRISÉ le » et « NUMÉRISÉ ET ENVOYÉ le » (date du jour automatique), « COPIE CONFORME », date du jour, ou texte au choix.</li>
<li><b>Signature</b> : voir le chapitre dédié.</li>
<li><b>Corriger le texte</b> : voir le chapitre dédié.</li>
</ul>

<h2 id="rogner-main">Rogner la page à la main</h2>
<p>Quand le nettoyage automatique ne suffit pas (par exemple le blanc laissé par le redressement d'une page de travers) :</p>
<ol>
<li>Cliquez sur <b>Rogner</b>, puis tracez un rectangle autour de ce qui doit rester.</li>
<li>Au lâcher de la souris, une fenêtre montre la page avec le cadre ; la partie qui sera supprimée est assombrie. Réglez le cadre <b>à la souris</b> : tirez un bord ou un coin (les poignées rouges), ou glissez l'intérieur pour déplacer tout le cadre. Les cases <b>Haut, Bas, Gauche, Droite</b> (en millimètres, par pas de 0,5 mm) suivent le geste et servent aux retouches précises.</li>
<li>La case <b>Appliquer le même cadre à toutes les pages</b> reprend ce cadre, à la même place, sur toutes les autres pages du document (après confirmation) : pratique pour un défaut qui revient sur chaque feuille du chargeur. Pour effacer une trace qui revient au même endroit (marque d'agrafe, par exemple), « Gommer » a la même idée avec « Sur toutes les pages (même zone) ».</li>
<li><b>Rogner</b> valide ; <b>Annuler</b> laisse la page telle quelle. « Annuler » de la visionneuse revient ensuite en arrière ; « Restaurer » défait le rognage page par page.</li>
</ol>

<h2 id="gommer">Gommer une zone</h2>
{fig("05-gommer.png", "L'outil Gommer, avec ses deux modes : rectangle et pinceau.")}
<p>La zone que vous tracez s'affiche en rouge pointillé sur un voile clair. « Gommer » efface une zone en la remplissant de la <b>couleur du fond alentour</b> : blanc sur une page blanche, rose sur un fond rose. Quand le fond change d'un endroit à l'autre de la zone (bandes de teintes d'un tableau, ombre d'un pli), le rectangle ne remplit pas d'un aplat : chaque colonne reprend le dégradé entre le haut et le bas de la zone, pour que la partie effacée ne se voie pas. Le grain du papier, lui, n'est pas reproduit : sur un fond très granuleux, une zone effacée peut rester un peu plus lisse que son entourage. Pour atténuer cet écart, le curseur <b>Fondu avec le papier</b> du panneau de Gommer (mode rectangle) casse l'effet « rectangle » : à 0, la zone est remplie comme avant (il vaut 40 au départ) ; en montant, les bords de la zone s'estompent vers l'extérieur sur une largeur qui grandit avec le curseur, avec une limite qui ondule et des coins arrondis plutôt qu'un bord droit (sans jamais recouvrir une lettre voisine) et le grain du papier est recréé dans la zone à partir d'un morceau de papier voisin sans écriture. Le curseur est grisé avec « Pli ou traits seulement », qui ne s'en sert pas. Pour un pli ou une marque que le fondu n'efface pas assez, cochez <b>Cloner un morceau de papier</b> : après avoir tracé la zone, cliquez sur un endroit de papier propre ; la zone reçoit une copie de ce papier (même taille que la zone, centrée sur votre clic, jamais d'écriture recopiée), ajustée aux teintes qui bordent la zone, avec les bords estompés selon le curseur. Un autre clic change la source. Le clonage et « Pli ou traits seulement » s'excluent ; la qualité dépend du papier choisi : prenez-le à côté de la zone, dans les mêmes teintes. <b>La zone tracée reste ajustable</b> : elle est gommée tout de suite, puis chaque mouvement du curseur refait le rendu en direct sur la page ; « Valider la zone » la fige, « Annuler la zone » la retire (tracer une autre zone, changer d'outil ou quitter la valide aussi). Avec « Sur toutes les pages », le même fondu est appliqué aux autres pages au moment de la validation. Le panneau de droite de la visionneuse se redimensionne : tirez la séparation entre la page et le panneau pour l'élargir ; la largeur choisie est retenue.
C'est pratique pour retirer un numéro ou un montant. En mode <b>Rectangle</b>, tracez la zone (la couleur reprise est celle du fond de la zone : une case blanche sur un formulaire coloré redevient blanche) ; en mode <b>Pinceau</b>, passez sur ce que vous voulez effacer,
avec une taille réglable.</p>
<p>Deux cases complètent le mode Rectangle. <b>« Pli ou traits seulement : garder le texte »</b> n'efface pas toute la zone : seuls les traits fins et longs (pli du papier, trait de scanner) et le grain gris du fond disparaissent, le texte de la zone reste intact (un vrai trait fin et long de la zone, comme le bord d'un tableau, est effacé aussi). <b>« Sur toutes les pages (même zone) »</b> applique, après confirmation, la même zone à la même place sur toutes les autres pages : pratique pour un pli qui revient au même endroit sur toutes les feuilles passées au chargeur. « Restaurer » défait page par page.</p>
<p>Dans la visionneuse, l'outil choisi (Gommer, Rogner, Texte…) <b>reste actif</b> quand vous passez à la page suivante ou précédente ; un texte (ou tout autre élément posé : tampon, coche, signature, forme) reste <b>modifiable</b> quand vous passez à une autre page puis revenez avec ← / → : vous pouvez encore le déplacer, changer sa taille, sa couleur ou son <b>opacité</b>, ou le supprimer. Il est « fondu » dans l'image, donc plus modifiable, quand vous quittez l'onglet Annoter, changez de retouche ou fermez la visionneuse (le bouton « Annuler » permet alors de revenir en arrière).</p>
{attention("Gommer ne cache pas : cela remplace les pixels. Sur une page de PDF qui contient encore du texte, utilisez plutôt « Masquer » (qui élimine le texte sous l'aplat) ou « Corriger le texte ».")}

<h2 id="copier-texte">Copier le texte d'une zone</h2>
<p>Pour reprendre un numéro ou une phrase déjà présents ailleurs dans le document (un numéro de sécurité sociale en page 1 à reporter en page 2, par exemple) :</p>
<ol>
<li>Cliquez sur <b>Copier le texte</b> dans la barre d'outils de la visionneuse, puis tracez un rectangle autour du texte.</li>
<li>Une fenêtre montre le texte lu et vous laisse le <b>corriger</b>. Une case permet de <b>retirer les espaces</b> pour obtenir un numéro d'un seul bloc.</li>
<li>« Copier » place le texte dans le presse-papiers (Ctrl + V fonctionne ensuite dans n'importe quelle boîte de saisie) <b>et</b> le mémorise : sur l'autre page, choisissez l'outil <b>Texte</b> et cliquez à l'endroit voulu, la boîte « Texte à écrire » est déjà remplie. Cela ne sert qu'une fois ; pour recoller le même texte, utilisez Ctrl + V.</li>
</ol>
{fig("25-copier-texte.png", "La fenêtre de vérification : texte lu, modifiable, avec la case « Retirer les espaces ».", 60)}
<p>Si la page contient du vrai texte (la plupart des PDF), il est lu tel quel, sans erreur. Sur un scan, c'est l'OCR qui lit, et la fenêtre l'indique.</p>
{attention("Sur un scan, vérifiez chaque chiffre avant de copier : l'OCR confond parfois 1 et 7, 0 et O, 5 et S.")}

<h2 id="copier-zone">Copier une zone et la coller ailleurs</h2>
<p>Pour reprendre un trait, un cadre, un tampon ou une signature d'une page et le poser sur une autre (par exemple remettre le trait du bas d'une page rescannée sur l'ancienne version) :</p>
<ol>
<li>Cliquez sur <b>Copier la zone</b>, puis tracez un rectangle autour de la partie à reprendre.</li>
<li>Passez à l'autre page (ou ouvrez un autre document), puis cliquez sur <b>Coller</b> (ou Ctrl + V). La zone se pose au milieu de la partie visible, à la même taille que sur la page d'origine.</li>
<li>Déplacez-la à la souris et redimensionnez-la par ses poignées (côtés et coins), comme une image insérée.</li>
</ol>
<p>La zone copiée est aussi placée dans le presse-papiers du système : elle peut être collée dans un autre logiciel.</p>

<h2 id="filtres">Filtres et luminosité</h2>
{fig("06-filtres.png", "La fenêtre « Filtres et luminosité » : filtre, luminosité, contraste, grain.", 45)}
<p>La fenêtre reste ouverte à côté de la page ; les changements se voient en direct.</p>
<ul>
<li><b>Original (couleurs)</b> : aucune transformation.</li>
<li><b>Auto « netteté »</b> : nettoie le fond et rend le texte plus net, même sur un papier gris ou une photo ombrée. Le bon choix par défaut pour un scan médiocre.</li>
<li><b>Auto « couleurs conservées »</b> : le même nettoyage (texte noir net, papier blanc) <b>sans passer en gris</b> : logos, tampons, textes colorés <b>et fonds colorés (bandeaux d'une facture)</b> gardent leur teinte, en plus propre et plus uniforme. Pour un courrier, une facture ou une analyse avec un logo en couleur. Pour une photo, gardez « Original ».</li>
<li><b>Niveaux de gris</b>, <b>Noir et blanc</b>, <b>Document</b> (fond blanchi qui garde les nuances).</li>
<li><b>Luminosité</b> et <b>Contraste</b> : curseurs, « Réinitialiser » pour revenir à zéro.</li>
<li><b>Atténuer le grain</b> : lisse le grain du papier et du scan (marbrures, petits points, carrés de compression JPEG) là où la page est plate, et <b>garde intacts les lettres et les traits</b>. Augmentez jusqu'à ce que le papier soit propre ; trop fort, il peut adoucir de très petits caractères. Les couleurs ne changent pas. 0 = aucun effet.</li>
<li><b>Appliquer ces réglages à toutes les pages</b> : une fois le bon réglage trouvé (filtre, luminosité, contraste, grain), ce bouton le donne à toutes les autres pages, après confirmation. « Restaurer » (par page) permet de revenir en arrière ; le redressement, propre à chaque page, n'est pas touché.</li>
</ul>
<h2 id="fond">Fond et transparence</h2>
<p>Le bouton <b>Fond et transparence</b> de la visionneuse ouvre une fenêtre à côté de la page (le même réglage existe dans la grille, pour les scans cochés).</p>
<ul>
<li><b>Transparence du papier</b> : sur une feuille fine, le verso se voit à travers (les lettres de l'autre face, en miroir et pâles). Le curseur efface ce qui est à peine plus foncé que le papier ; on l'augmente jusqu'à ce que le verso disparaisse, sans toucher au texte du recto. <b>Les traits droits longs (tableaux, cadres) et les aplats de couleur (fond d'un encadré, surlignage pâle) sont protégés.</b> Montez peu : le plus faible réglage qui fait disparaître le verso est le meilleur. 0 = aucun effet.</li>
<li><b>Couleur du fond</b> : <b>Conserver</b> (rien ne change), <b>Uniformiser</b> (le papier prend la couleur de la page choisie dans la liste « Couleur de la page », utile quand quelques feuilles ont une autre teinte) ou <b>Blanc</b> (fond blanc sans toucher au texte). Uniformiser et Blanc aplanissent aussi les marbrures et les taches du papier ; la page reste en couleur.</li>
<li><b>Appliquer à toutes les pages</b> donne ces deux réglages aux autres pages, après confirmation ; <b>Réinitialiser</b> les remet à zéro sans toucher aux autres réglages. « Restaurer » (par page) permet de revenir en arrière.</li>
</ul>
{fig("30-transparence-avant-apres.png", "Avant / après (page fictive) : le verso qui se voit disparaît, le texte et le tableau restent.", 75)}
<h2 id="tableau">Redessiner un tableau</h2>
{fig("32-outil-tableau.png", "L'outil Tableau (onglet Annoter) : 4 colonnes, 7 lignes, tracé par-dessus un tableau presque effacé.", 70)}
<p>Quand les traits d'un tableau sont trop pâles ou ont disparu au scan : onglet <b>Annoter</b>, outil <b>Tableau</b>.</p>
<ol>
<li>Réglez le nombre de <b>colonnes</b> et de <b>lignes</b>, puis <b>cliquez-glissez</b> pour tracer le cadre.</li>
<li>Avec l'outil <b>Sélection</b>, <b>tirez chaque trait</b> (une séparation, ou un côté du cadre) pour le caler exactement sur le tableau d'origine. Tirer depuis l'intérieur d'une case déplace tout le tableau.</li>
<li>Réglez <b>Épaisseur</b> (jusqu'à très fin) et <b>Opacité</b> (trait léger) ; choisissez la couleur.</li>
</ol>
<p>Changer le nombre de colonnes ou de lignes d'un tableau sélectionné, ou cliquer sur <b>Répartir à égale distance</b>, remet les séparations à égale distance. Le tableau reste modifiable jusqu'à ce que vous quittiez l'onglet Annoter ou la page, puis il est fondu dans l'image.</p>
<p>Les filtres <b>Auto</b> font aussi mieux ressortir les <b>traits fins de tableau</b> : un trait droit pâle, continu sur au moins 3 % de la page, est assombri ; les lettres ne changent pas.</p>
<p class="retour"><a href="#sommaire">↑ Sommaire</a></p></section>''')

    # ───────────────────────── 6. Scans
    a(f'''<section class="chap" id="scans"><h1>Soigner un scan</h1>
<p>Les documents numérisés sont souvent de travers, tachés de gris, cernés de bandes noires. Trois outils, tous dans la visionneuse, y remédient.
Les pages traitées <b>deviennent des images</b> : leur texte n'est plus sélectionnable (utilisez l'OCR pour le retrouver).</p>

<h2 id="redresser">Redresser une page de travers</h2>
{fig("07-redresser.png", "La fenêtre « Redresser » : angle fin, grille d'alignement et détection.", 85)}
<ol>
<li>Cliquez sur <b>Redresser</b> (à côté de « Pivoter »).</li>
<li>Cliquez sur <b>Détecter l'inclinaison</b> : l'éditeur mesure l'angle des lignes de texte et règle le curseur (précision de l'ordre de 0,1°).</li>
<li>Vérifiez avec la <b>grille d'alignement</b> : les lignes de texte doivent suivre la grille. Ajustez avec « − 0,1° » et « + 0,1° » si besoin, ou « Remettre à 0 ».</li>
<li>Cliquez sur <b>Appliquer</b>.</li>
</ol>
<p>L'angle va de −10° à +10°. Un angle positif tourne la page dans le sens des aiguilles d'une montre. La détection demande une page qui contient assez de texte
(pas une photo ni un dessin). Pour un quart de tour, utilisez « Pivoter ».</p>

<h2 id="nettoyer">Nettoyer et rogner</h2>
{fig("08-nettoyer-rogner.png", "« Nettoyer et rogner » : cinq réglages combinables (dont la case « Couleurs : choix automatique »), avec aperçu avant / après.", 90)}
<p>Une fenêtre à cinq cases combinables, avec un aperçu <b>avant / après</b> :</p>
<ul>
<li><b>Netteté</b> : papier blanc, texte noir plus net ; en mode couleur, les cases ou bandeaux à fond coloré d'une facture gardent leur teinte, nettoyée. La case <b>« Couleurs : choix automatique »</b>, juste dessous, est cochée par défaut et décide <b>toute seule</b> : une page qui contient un logo, un tampon ou un texte en couleur <b>garde ses couleurs</b> ; une lettre en noir et blanc passe en niveaux de gris (fichier plus léger). Décochez-la pour passer toutes les pages en niveaux de gris. La case <b>« Garder la couleur du papier »</b> (décochée par défaut) rend au papier sa teinte d'origine, par exemple une feuille verte, au lieu de le blanchir : le texte reste net. Sur une photo, « Netteté » est décochée d'office : elle est faite pour les documents. Si une carte (pièce d'identité, permis…) ou une photo est posée sur la page, elle garde ses couleurs pendant que le papier autour devient blanc. Un papier jauni ou plus sombre d'un côté est rendu uniforme, et un texte pâle est foncé.</li>
<li><b>Effacer les bandes du scan</b> (cochée par défaut) : repeint en couleur du papier les bandes noires ou grises laissées par le scanner. <b>La page garde exactement la même taille.</b> En principe, le texte n'est pas touché ; vérifiez l'aperçu. Un cadre imprimé à moins de 1 cm du bord peut être pris pour une bande et effacé : l'aperçu le montre, décochez alors cette case.</li>
<li><b>Rogner les bords du scan</b> (fait aussi <b>automatiquement</b> à chaque page numérisée, case « Nettoyage automatique des bords des scans » dans les options ; « Restaurer » annule) : enlève les mêmes bandes (y compris un trait fin un peu en retrait du bord, et les petites marques noires isolées à moins de 5 mm du bord), puis rogne un peu plus à l'intérieur (réglable en millimètres) : la page devient plus petite. Quand cette case est cochée, « Effacer les bandes » est inutile et se grise. Si la page affichée n'a pas de bande, c'est le curseur « Rogner en plus » qui se grise ; pour couper quand même, cochez « Couper une marge fixe ». Sur l'aperçu « Avant », la partie coupée est en rouge.</li>
<li><b>Rogner le blanc autour du contenu</b> : supprime les marges vides (une marge de 6 mm est conservée).</li>
<li><b>Couper une marge fixe</b> : un nombre de millimètres choisi sur chaque bord.</li>
</ul>
<p>Depuis la fenêtre principale, le même bouton traite toutes les pages <b>scannées cochées</b> d'un coup. « Annuler » dans la visionneuse revient en arrière.</p>

<h2 id="corriger">Corriger le texte</h2>
{fig("09-corriger-le-texte.png", "L'outil « Corriger le texte » sur un scan : clic sur un mot, saisie du texte correct.")}
<p>Cet outil corrige un mot, un nombre, une date ou une ligne entière <b>directement dans la page</b>, avec la police, la taille et la couleur d'origine, y compris sur un scan.</p>
<ol>
<li>Choisissez « Corriger le texte » dans l'onglet Texte. Un bandeau jaune au-dessus de la page rappelle que l'outil est actif ; « Arrêter » l'éteint. Il s'éteint aussi quand vous changez de page ou de fonction.</li>
<li>Cliquez sur un mot (les mots reconnus sont entourés), ou entourez-en plusieurs en glissant.</li>
<li>Tapez le texte correct. L'<b>aperçu est en direct</b>. Cochez « Corriger toute la ligne » pour modifier la phrase entière.</li>
<li>Validez : l'ancien texte est <b>effacé pour de bon</b> et remplacé.</li>
</ol>
<p>Réglages : police, gras, italique, épaisseur du trait. Sur un scan, la police la plus ressemblante est trouvée automatiquement. Si elle manque sur votre ordinateur,
l'éditeur propose de l'installer (mot de passe demandé) ; le bouton « Chercher plus loin » propose, après une fenêtre de confirmation détaillée (paquets, tailles, place disponible),
d'installer d'autres polices à comparer. Elles se retirent ensuite par la ligne « Polices ajoutées par l'éditeur de PDF » de la désinstallation.</p>
{attention("Sur un scan, la correction du texte demande l'OCR (paquet <code>tesseract</code> et sa langue française). L'installeur s'en charge ; sinon relancez-le.")}
<p class="retour"><a href="#sommaire">↑ Sommaire</a></p></section>''')

    # ───────────────────────── 7. Masquer / signer
    a(f'''<section class="chap" id="proteger"><h1>Masquer, signer, protéger</h1>

<h2 id="masquer">Masquer des informations personnelles</h2>
{fig("10-masquage-auto.png", "Le masquage automatique propose une liste d'éléments à valider.", 70)}
<p>Avant de partager un document, le bouton <b>Masquage (IA)</b> de la visionneuse repère les informations sensibles de la page
(ou de toutes les pages) et vous propose de les masquer.</p>
<ul>
<li><b>Sans IA</b>, il reconnaît : IBAN, numéros de téléphone, e-mails, plaques d'immatriculation, numéros de sécurité sociale, cartes bancaires, codes postaux.</li>
<li><b>Avec l'assistant IA local</b>, il trouve aussi les <b>noms</b> et les <b>adresses</b> (même sur plusieurs lignes, comme celle de l'expéditeur en haut d'un courrier).</li>
</ul>
<p><b>Sur un formulaire</b> (feuille de soins, cerfa…), les valeurs écrites à droite des étiquettes « Nom-Prénom », « Adresse », « Date de naissance » et « N° d'immatriculation » sont aussi proposées, même sans l'IA. Sur un scan, l'éditeur fait une seconde lecture du texte pour ne pas manquer ce qui est écrit dans des cadres. Quand une étiquette est lue mais pas sa valeur (nom dans un ovale, signature manuscrite), une <b>zone à droite de l'étiquette</b> est proposée « à vérifier » : l'aperçu rouge montre où elle tombe, et vous la décochez si elle est mal placée.</p>
<p>Une liste s'affiche : décochez ce que vous voulez laisser visible, puis cliquez sur <b>Masquer</b>. Les éléments cochés sont recouverts par un aplat noir.
Sur un scan, la détection dépend de la lecture du texte par l'OCR : un mot mal lu peut être manqué.</p>
{attention("Relisez toujours la page masquée avant de l'envoyer : aucun outil automatique n'est infaillible.")}

<h2 id="signature">Signer</h2>
{fig("13-signature.png", "La fenêtre « Mes signatures » : dessiner ou importer une image.", 70)}
<ol>
<li>Dans l'onglet Texte, cliquez sur <b>Signature</b>, puis sur <b>Gérer…</b> : « Dessiner… » (à la souris ou au stylet) ou « Importer une image… » (photo ou scan de votre signature).</li>
<li>Vous pouvez en enregistrer <b>plusieurs</b>, les nommer (« Renommer… ») ou les supprimer. Elles sont conservées pour les prochaines fois, dans <code>~/.config/dolphin-scripts/signatures/</code>.</li>
<li><b>Trait trop léger ou trop gros ?</b> Dans « Mes signatures », le curseur <b>Épaisseur du trait</b> affine le tracé vers la gauche, l'épaissit et le fonce vers la droite, avec l'aperçu en direct ; le fond reste transparent. Le réglage est gardé avec la signature, et la position « trait d'origine » redonne le tracé de départ, qui n'est jamais perdu. Trop haut, les boucles se remplissent : restez sur un niveau modéré.</li>
<li>Choisissez votre signature dans la liste du panneau, puis cliquez à l'endroit voulu sur la page.</li>
<li>Déplacez-la en la glissant ; le curseur « Taille » règle sa largeur.</li>
<li><b>Pour la faire pivoter</b>, sélectionnez-la puis tirez la <b>poignée ronde</b> située au-dessus : l'angle est libre, et la signature se cale d'elle-même sur les quarts de tour (0°, 90°, 180°, 270°) ; avec Maj, elle se cale toujours. Cela vaut aussi pour une image collée.</li>
</ol>
<p class="retour"><a href="#sommaire">↑ Sommaire</a></p></section>''')

    # ───────────────────────── 8. Finitions / Sécurité
    a(f'''<section class="chap" id="finir"><h1>Finitions et sécurité du PDF final</h1>
<h2 id="finitions">Finitions : numéros de page et filigrane</h2>
{fig("14-finitions.png", "La fenêtre « Finitions », avec l'aperçu en direct à droite.", 75)}
<ul>
<li><b>Numéroter les pages</b> : position (en bas ou en haut, à gauche, au centre ou à droite), aspect (« 3 », « 3 / 12 »…), police, taille, distance du bord de la page (en millimètres : l'aperçu montre aussitôt le numéro monter ou descendre, et une loupe « Zoom sur le numéro » le montre en gros), première page numérotée.
La case « Compter depuis la première page du document » décide si la page de garde compte dans la numérotation. Les numéros se voient aussi dans la visionneuse, sur les pages cochées.
Si le document a déjà été numéroté avec l'éditeur, la case « Retirer les numéros déjà posés sur ce document » évite d'avoir deux numéros l'un sur l'autre.</li>
<li><b>Filigrane</b> : un texte (« CONFIDENTIEL », « COPIE »…) avec couleur, visibilité, sens et taille ; sur toutes les pages ou seulement certaines (« 2-4, 7 »).</li>
<li><b>Retirer le filigrane déjà présent</b> : fonctionne quand le filigrane est un élément séparé du PDF (cas fréquent d'un « BROUILLON » ajouté par un logiciel).
S'il est incrusté dans l'image d'un scan, il ne peut pas être retiré proprement ; l'éditeur vous le dit, sans rien modifier.
À utiliser sur vos propres documents ou avec l'accord de leur auteur.</li>
</ul>

<h2 id="securite">Sécurité : mot de passe et nettoyage</h2>
{fig("15-securite.png", "La fenêtre « Sécurité ».", 55)}
<ul>
<li><b>Protéger par un mot de passe</b> : chiffrement AES 256 bits. Saisissez le mot de passe deux fois ; « Afficher le mot de passe » permet de vérifier la saisie.</li>
<li><b>Interdire l'impression, la copie du texte, la modification</b> : une protection légère, que certains logiciels ignorent. Seul le mot de passe d'ouverture chiffre vraiment le fichier.</li>
<li><b>Nettoyer les informations du document</b> : retire le titre, l'auteur, le nom du logiciel utilisé, les dates de création et de modification, et les métadonnées étendues (XMP).
Le contenu des pages n'est pas modifié.</li>
</ul>
<p><b>Toujours, sans rien à cocher</b> : l'éditeur n'exécute jamais les scripts contenus dans un PDF, et il retire à l'enregistrement les <b>actions automatiques dangereuses</b> (lancer un programme, ouvrir une adresse ou exécuter un script toute seule à l'ouverture). Les calculs des champs de formulaire et les liens cliquables sont gardés. Le message de fin indique combien d'actions ont été retirées, s'il y en avait.</p>
{attention("En cas d'oubli du mot de passe, le fichier ne pourra plus être rouvert, par personne. Le mot de passe n'est enregistré nulle part : ni dans le fichier, ni dans l'éditeur.")}
<p>Un PDF protégé par un mot de passe se rouvre en le demandant (trois essais).</p>
<p class="retour"><a href="#sommaire">↑ Sommaire</a></p></section>''')

    # ───────────────────────── 9. Formulaires
    a(f'''<section class="chap" id="formulaires"><h1>Remplir un formulaire</h1>
<p>Le bouton <b>Formulaire</b> (barre principale, visionneuse, ou clic droit sur une vignette puis « Remplir comme formulaire ») remplit un cerfa ou tout autre formulaire PDF.
La fenêtre s'ouvre sur la page d'où vous venez.</p>
{fig("17-formulaire.png", "Le remplissage d'un formulaire : champs prévus, profil, signature.")}
{fig("18-formulaire-cerfa.png", "Un vrai formulaire Cerfa rempli (valeurs fictives) : champs en bleu clair, une lettre par case, compteur et « Champ vide suivant ».")}
<h2>Deux sortes de formulaires</h2>
<ul>
<li><b>Avec champs prévus</b> (texte, cases à cocher, cases rondes, listes, une lettre par case) : cliquez dans un champ et écrivez directement, ou cochez (la barre d'espace coche aussi). La touche Tab passe au champ suivant.
Les champs sont en <b>bleu clair</b>, celui en cours de saisie est encadré, et les cases « une lettre par case » sont dessinées une à une. Le texte se place comme le prévoit le formulaire (un montant à droite, par exemple) et les cases se cochent avec la marque prévue (✓, ✕, ●…).
« Surligner les champs » les fait ressortir.</li>
<li><b>Sans champs</b> (un simple scan) : utilisez « Ajouter du texte » et « Ajouter une croix », puis cliquez sur la page. Le texte se pose où vous voulez ; Alt + flèches affine sa position.</li>
</ul>
<p>Les <b>champs obligatoires</b> sont encadrés en rouge tant qu'ils sont vides. En bas de la fenêtre, un compteur indique combien de champs sont remplis, et le bouton <b>Champ vide suivant</b> vous amène au prochain champ à remplir (les obligatoires d'abord).</p>
<p>Certains formulaires contiennent des <b>calculs automatiques</b> (un total, par exemple) écrits par leur auteur. L'éditeur ne les exécute pas : un total ne se met pas à jour tout seul, tapez-le vous-même. Si vous gardez le formulaire modifiable, ces calculs restent dans le fichier et fonctionnent dans les lecteurs qui les prennent en charge.</p>
<h2>Profils : ne retapez plus votre adresse</h2>
<p>Un <b>profil</b> (nom, prénom, nom de naissance, date et lieu de naissance, adresse, code postal, ville, pays, téléphone, e-mail) est enregistré sur l'ordinateur.
Un clic droit dans un champ propose « Insérer depuis le profil » (et la date du jour).</p>
<ul>
<li><b>Plusieurs personnes</b> : vous, votre conjoint, vos enfants… chacune avec son profil et un <b>mémo libre</b> (plaque d'immatriculation, numéros de papiers…).</li>
<li><b>Préremplir</b> remplit d'un coup les champs vides dont le sens est clair. Vérifiez toujours le résultat.</li>
<li>L'<b>import de contacts</b> (.vcf) crée un profil depuis un carnet d'adresses.</li>
<li><b>Protection des profils</b> : vous pouvez les chiffrer (AES-256) avec un mot de passe, demandé à l'ouverture. Attention, en cas d'oubli, il faudra les ressaisir.</li>
</ul>
<h2>Signer et enregistrer</h2>
<p>Le bouton <b>Signature</b> pose l'une de vos signatures enregistrées (les mêmes que dans la visionneuse). La taille d'une croix, d'un texte ou d'une signature se règle avec la case « Taille » ou le curseur à côté : l'élément que vous venez de poser grandit ou rétrécit sur place, sans bouger de sa case. Pour finir, « Enregistrer sous… » écrit un <b>nouveau fichier</b>, figé ou, si vous cochez
« Garder le formulaire modifiable », encore modifiable. « <b>Mettre dans la grille</b> » referme la fenêtre : chaque page remplie prend la place de la page vide dans la grille, les autres ne changent pas, et vous continuez à composer votre document. Si le formulaire fait partie d'un document plus long, la case « Seulement les pages du formulaire » n'affiche et n'enregistre que ces pages-là.</p>
<p class="retour"><a href="#sommaire">↑ Sommaire</a></p></section>''')

    # ───────────────────────── 10. IA
    a(f'''<section class="chap" id="ia"><h1>L'assistant IA</h1>
<p>L'assistant IA est <b>facultatif</b> et <b>entièrement local</b> : il utilise un modèle de langage (via Ollama) qui tourne sur votre ordinateur.
Aucun document ne part sur Internet. Il faut cocher sa case à l'installation (voir « Installer et désinstaller »).
Au premier usage, le modèle se charge en mémoire : prévoyez un petit délai de plus. Il y reste ensuite un moment après la dernière demande,
et il est libéré à la fermeture de l'éditeur.</p>
<p>L'assistant <b>répond dans la langue du logiciel</b> : en français quand le logiciel est en français, en anglais quand il est en anglais, même si le document est dans une autre langue. Les passages cités restent dans la langue du document.</p>

<h2 id="menu-ia">Le bouton « IA »</h2>
{fig("19-menu-ia.png", "Le menu du bouton « IA » : un clic, puis le choix.", 45)}
<p>Toutes les fonctions de l'assistant sont réunies sous <b>un seul bouton « IA »</b> de la visionneuse. Un clic ouvre un menu, et vous choisissez
à chaque fois : <b>Masquer les données personnelles</b> (cette page ou toutes les pages), <b>Relire le texte</b> (OCR), <b>Traduire</b> et <b>Résumer le document…</b>.
Si l'assistant n'est pas installé, le bouton n'apparaît pas.</p>

<h2 id="resumer">Résumer le document (IA)</h2>
{fig("20-resume-options.png", "Avant le résumé : le type de document deviné par l'IA, à confirmer ou corriger, et la longueur.", 60)}
<p>Utile pour un contrat d'assurance, des conditions générales ou un courrier long. L'assistant lit <b>toutes les pages</b> du dossier et propose d'abord
de quel <b>type de document</b> il s'agit (« L'IA pense que ce document est… ») : contrat, courrier, facture, document médical, mode d'emploi, rapport de comptes, personnalisé ou autre. Vous confirmez
ou corrigez le type, puis choisissez la longueur (<i>Court</i>, <i>Normal</i>, <i>Détaillé</i>). Le type sert à chercher ce qui compte : durées, résiliation, exclusions, montants…</p>
{fig("21-resume-ia.png", "La fenêtre du résumé : tableaux colorés par thème, chiffres clés, et en bas la discussion (une question, puis l'avis de l'assistant). La poignée entre les deux se déplace à la souris. Exemple fictif.", 75)}
<ul>
<li>La fenêtre contient l'<b>essentiel</b>, des <b>chiffres clés</b> (montants, taux, dates, références, avec leur page), les <b>points importants rangés par thème</b> (parties et références, montants, dates, garanties, révisions et conditions) et les <b>petites lignes à surveiller</b>, en <b>tableaux colorés</b> avec pictogrammes ; chaque point indique sa <b>page, sur laquelle un clic vous emmène</b>.</li>
<li><b>Poser une question</b> : sous le résumé, écrivez une question libre (« jusqu'à quel âge suis-je couvert ? »). L'assistant la reformule (« J'ai compris : … »), relit le <b>document</b> (pas seulement le résumé) et répond en citant les passages avec leur page. S'il ne trouve pas, il le dit. Un extrait signalé ⚠️ n'a pas été retrouvé tel quel dans la page : vérifiez-le. Si le document ne dit rien sur votre question, la réponse commence par « Non mentionné dans le document » et rappelle ce qu'il dit de plus proche. Vous pouvez coller plusieurs questions d'un coup : elles sont posées une par une. Un encadré rouge signale un chiffre de la réponse qu'on ne retrouve nulle part dans le texte. Chaque question est indépendante.</li>
<li>Le bouton <b>💬 Avis</b> demande à l'assistant ce qu'il pense du document : ce qui est favorable, les points de vigilance, les questions à poser. C'est un <b>avis à prendre avec recul</b>, pas un conseil : il ne connaît pas les prix du marché et ne voit que ce document.</li>
<li>Une rubrique <b>« À contrôler »</b> signale ce qui ressemble à une erreur de lecture, par exemple deux numéros de police presque identiques (⚠️ sur les points concernés).</li>
<li>Une clause répétée (la même pour deux personnes, ou sur plusieurs pages) n'apparaît qu'<b>une fois</b>, avec toutes ses pages. Deux phrases qui ne diffèrent que par un chiffre (deux taux, deux montants) restent <b>séparées</b>.</li>
<li>Une section « mots à surveiller » (résiliation, franchise, exclusion, tacite reconduction…) est établie <b>sans l'IA</b>, par simple recherche de mots : elle sert de contrôle. Les passages mal lus par l'OCR ou déjà dits plus haut en sont retirés.</li>
<li><b>Long document</b> (un manuel de plusieurs centaines de pages, par exemple) : le texte d'un PDF numérique est lu directement dans le fichier, très rapidement, sans afficher les pages ; seule la fenêtre « Lecture du texte : page N sur M » apparaît. Un scan est lu par OCR, page par page, ce qui est plus long. Le résumé lui-même est fait par l'assistant, partie par partie : sur un très long document, cela prend du temps (la carte graphique tourne à fond) et la durée dépend de votre ordinateur ; vous pouvez continuer à travailler dans une autre fenêtre pendant ce temps. Les points importants et les petites lignes sont <b>répartis sur tout le document</b>, du début à la fin, et « L'essentiel » est une synthèse de l'ensemble. Si vous arrêtez avant la fin, la fenêtre indique que le résultat est partiel.</li>
<li><b>Un résumé adapté à chaque type</b> : pour un <b>contrat</b> ou un <b>courrier</b>, les rubriques sont les parties, les montants, les dates, les garanties, les révisions et la résiliation. Pour un <b>mode d'emploi ou une notice</b>, l'essentiel reste court et les points sont rangés en <i>sécurité et avertissements</i>, <i>utilisation et réglages</i>, <i>entretien et pièces</i>, <i>pannes et urgences</i> et <i>caractéristiques techniques</i>, chacun avec sa page cliquable ; les avertissements à ne pas manquer ont leur propre tableau, et la recherche de mots de contrat (résiliation, franchise…) n'est pas lancée.</li>
<li><b>Personnalisé</b> : vous écrivez vos propres rubriques (une par ligne, par exemple « Dates limites », « Montants à payer », « Pièces à fournir »). L'IA range les points dans ces rubriques, affichées dans l'ordre où vous les avez écrites ; ce qui ne correspond à aucune va dans « Autres points ».</li>
<li><b>Rapport de comptes</b> (export de KMyMoney ou d'un tableur : valeur nette, revenus et dépenses…) : ici ce n'est <b>pas l'IA qui calcule</b>. Le programme lit les lignes de chiffres, <b>recompte</b> chaque ligne « Total » à partir des lignes qu'elle résume, et signale tout écart avec la page, le montant affiché, la somme recalculée et la différence, dans le tableau « Contrôles des totaux ». Le tableau « Lignes lues par le programme » liste chaque ligne lue avec sa page, pour comparer à l'œil avec le document. L'IA se contente de rédiger un court commentaire ; s'il cite un chiffre absent des données, il est écarté. Le programme ne contrôle que la dernière colonne (celle des totaux) : un écart signalé est une raison de vérifier dans le logiciel d'origine, pas une preuve d'erreur.</li>
<li><b>Exporter en PDF</b>, <b>Enregistrer à côté du document</b> (fichier <i>nom-resume.pdf</i>, sans jamais écraser un fichier existant) ou <b>Copier le texte</b>. Un bouton arrête le travail en cours.</li>
</ul>
{attention("Le résumé est <b>automatique et à vérifier</b> : l'IA peut se tromper ou omettre un passage. Il ne remplace pas la lecture d'un contrat, surtout pour les petites lignes. Il porte sur tout le document, pas seulement sur les pages cochées.")}

<h2 id="relire">Relire (IA) : corriger la lecture d'un scan</h2>
{fig("11-relecture-ia.png", "La relecture : texte lu par l'OCR à gauche, texte corrigé à droite, changements en couleur.")}
<p>Un scan lu par l'OCR contient des fautes (lettres confondues, mots collés). <b>Relire (IA)</b> ouvre une fenêtre à deux volets :
à gauche le texte brut lu par l'OCR, à droite le texte corrigé par l'IA, avec les changements en couleur.</p>
<ul>
<li>L'IA ne réécrit pas : elle propose seulement des <b>corrections ponctuelles</b>.</li>
<li>Un <b>clic droit</b> sur un passage permet de garder l'original, de reprendre la proposition ou de corriger à la main.</li>
<li>Les <b>chiffres ne sont jamais changés sans votre accord</b> (ils apparaissent en orange, « à vérifier »).</li>
<li>« Voir le scan » affiche la page à l'endroit voulu pour comparer ; « Tout accepter » valide toutes les propositions.</li>
</ul>
{attention("Un nom propre inconnu peut être « deviné » à tort : relisez les propositions avant d'accepter.")}

<h2 id="traduire">Traduire (IA)</h2>
{fig("12-traduction-ia.png", "La traduction : texte d'origine à gauche, traduction modifiable à droite.")}
<p><b>Traduire (IA)</b> traduit la page, ou tout le document, dans la langue de votre choix (pour tout le document, le texte d'un PDF numérique est lu directement dans le fichier, très rapidement). L'IA reconnaît d'abord la langue du document : si ce n'est pas du français,
elle propose de le traduire en français.</p>
<ul>
<li><b>Qualité</b> : <i>Rapide</i> (par défaut, la plus rapide) ou <i>Soignée</i> (plus lente, un peu plus naturelle). En mode rapide, une traduction qui paraît ratée (vide, recopiée telle quelle, longueur aberrante) est refaite automatiquement en mode soigné.</li>
<li>La traduction se <b>modifie à la main</b> dans la fenêtre. Elle s'enregistre en ODT, en PDF ou en texte ; le PDF d'origine n'est <b>jamais modifié</b>.</li>
<li>Aucune mise en page n'est reproduite : c'est du texte. Pour un scan, la qualité dépend de la lecture de l'OCR : commencez par « Relire ».</li>
<li>Un paragraphe vraiment irrécupérable reste dans sa langue d'origine et est signalé en fin de travail.</li>
</ul>

<h2>Masquage des noms et adresses</h2>
<p>L'assistant complète le masquage automatique (voir « Masquer des informations personnelles ») en trouvant les noms et adresses, que les règles fixes ne peuvent pas reconnaître.</p>
{astuce("Pas d'IA ?", "Tout le reste de l'éditeur fonctionne sans elle. Si Ollama n'est pas installé ou ne répond pas, les boutons restent présents et le masquage se limite aux motifs fixes (IBAN, téléphone, e-mail…).")}
<p class="retour"><a href="#sommaire">↑ Sommaire</a></p></section>''')

    # ───────────────────────── 11. Raccourcis
    a(f'''<section class="chap" id="raccourcis"><h1>Raccourcis et aide-mémoire</h1>
<p>Cette liste est celle de la fenêtre <b>Raccourcis</b> de l'éditeur : touche <b>F1</b> (« À propos »), puis bouton « Raccourcis ».
Cette fenêtre permet aussi de <b>l'imprimer sur une page A4</b> ou de l'<b>enregistrer en PDF</b>.</p>
{fig("22-raccourcis.png", "La fenêtre « Raccourcis » : la liste complète, avec « Imprimer » et « Enregistrer en PDF ».", 70)}
{_tables_raccourcis()}

<h2>Recettes rapides</h2>
<table class="liste">
<tr><th>Je veux…</th><th>Le chemin</th></tr>
<tr><td>Envoyer un scan propre</td><td>Visionneuse → Redresser (Détecter) → Nettoyer et rogner → Enregistrer</td></tr>
<tr><td>Rendre un scan consultable</td><td>Clic droit → OCR : texte cherchable</td></tr>
<tr><td>Cacher mon IBAN avant d'envoyer</td><td>Visionneuse → Masquage → vérifier la liste → Masquer</td></tr>
<tr><td>Signer un contrat</td><td>Visionneuse → onglet Texte → Signature → cliquer à l'endroit voulu</td></tr>
<tr><td>Numéroter un dossier</td><td>Finitions → Numéroter les pages</td></tr>
<tr><td>Réduire un PDF trop lourd</td><td>Cocher « Compresser », choisir le niveau, Créer le PDF</td></tr>
<tr><td>Assembler recto et verso d'une pièce d'identité</td><td>Cocher les deux pages → Recto/verso</td></tr>
<tr><td>Envoyer un PDF par courriel</td><td>Cocher les pages → Courriel (au-delà de 5 Mo, il propose de compresser d'abord)</td></tr>
<tr><td>Traduire un courrier étranger</td><td>Visionneuse → Traduire (IA)</td></tr>
<tr><td>Remplir un cerfa</td><td>Formulaire → profil → Enregistrer sous…</td></tr>
</table>
<p class="retour"><a href="#sommaire">↑ Sommaire</a></p></section>''')

    # ───────────────────────── 12. Dépannage
    # ───────────────────────── Langue, mises à jour, assistance
    a(f'''<section class="chap" id="langue-maj"><h1>Langue, mises à jour et assistance</h1>
<h2>Choisir la langue</h2>
<p>Au début de l'installation, une petite fenêtre vous propose <b>Français</b> ou <b>English</b>. Ce choix est mémorisé : toutes les fenêtres des outils s'affichent ensuite dans cette langue.</p>
{fig("50-choix-langue.png", "Le choix de la langue, proposé une seule fois au début de l'installation.", 55)}
<p>Vous pouvez le modifier à tout moment : dans la barre d'état de l'éditeur de PDF, la liste <b>Langue :</b> permet de passer d'une langue à l'autre. Le changement s'applique <b>à la prochaine ouverture</b> de l'outil ; les fenêtres déjà ouvertes ne changent pas.</p>
<h2>Rechercher une mise à jour</h2>
<p>Dans la fenêtre « À propos » (touche F1), le bouton <b>Rechercher une mise à jour</b> vérifie si une version plus récente existe. Une vérification discrète a aussi lieu une fois par jour au plus ; vous pouvez la désactiver. Rien n'est jamais installé sans votre accord : l'éditeur vous informe (avec les nouveautés de la version), et c'est vous qui décidez.</p>
<p>Quand une nouvelle version est publiée, un <b>bandeau</b> apparaît tout en haut de l'éditeur, avec deux boutons : <b>Mettre à jour</b> et <b>Plus tard</b>. Si vous choisissez « Plus tard », le bandeau se ferme ; il reviendra environ une semaine plus tard si la mise à jour n'est pas faite (ou tout de suite si une version encore plus récente est publiée). Dans l'intervalle, vous pouvez toujours la lancer vous-même depuis « À propos » (F1), bouton <b>Rechercher une mise à jour</b>, ou avec le petit bouton « Mise à jour … disponible » placé à côté de « À propos ».</p>
{fig("53-bandeau-mise-a-jour.png", "Le bandeau annonçant une nouvelle version (exemple). « Plus tard » le ferme sans rien installer.", 85)}
<p>Si vous acceptez, une barre de progression suit d'abord le téléchargement (bouton Annuler pour l'arrêter). Puis une petite fenêtre « Mise à jour en cours » remplace les fonctions <b>déjà installées</b> par leur nouvelle version, sans rien vous demander d'autre : pas de choix à refaire, et le mot de passe administrateur n'est réclamé que si la nouvelle version a besoin d'un composant qui manque. Vos réglages et vos signatures sont conservés. Le fichier téléchargé est comparé à son empreinte de contrôle (SHA-256) quand elle est publiée, et refusé s'il ne correspond pas. À la fin, un bouton <b>Relancer l'éditeur</b> le rouvre tout de suite ; <b>Plus tard</b> ferme simplement la fenêtre. Pour ajouter une fonction que vous n'aviez pas, lancez l'installeur complet comme d'habitude.</p>
<p>Quand une mise à jour change quelque chose de visible (un bouton renommé ou déplacé, par exemple), une petite fenêtre <b>« Ce qui change »</b> le présente au premier lancement qui suit, avec une image. Elle ne s'affiche qu'une fois.</p>
<h2>Signaler un problème</h2>
<p>Le bouton <b>Signaler un problème</b> (fenêtre « À propos ») ouvre un formulaire. <b>Rien n'est envoyé automatiquement</b> : vous décrivez le problème, vous voyez la liste exacte des informations jointes (version, système, composants installés, journaux d'erreurs), dont les noms de vos dossiers et fichiers sont masqués. Le rapport est toujours complet, car sans ces informations le problème ne peut pas être corrigé. Le contenu de vos documents n'est jamais transmis. Vous pouvez ajouter des images, enregistrer le rapport dans un fichier compressé, puis l'envoyer vous-même par messagerie, ou le joindre à un signalement sur la page du projet.</p>
{fig("51-signaler-probleme.png", "La fenêtre « Signaler un problème » : tout ce qui sera joint est visible avant l'envoi.", 85)}
<p class="retour"><a href="#sommaire">↑ Sommaire</a></p></section>''')

    a(f'''<section class="chap" id="depannage"><h1>Dépannage</h1>
<table class="liste">
<tr><th>Problème</th><th>Piste</th></tr>
<tr><td>Les entrées n'apparaissent pas au clic droit</td><td>Redémarrez Dolphin (ou fermez-le puis rouvrez-le). Vérifiez que la fonction est bien cochée dans l'installeur.</td></tr>
<tr><td>« Le programme ne démarre pas » / message sur PyQt6</td><td>Relancez <code>install.sh</code> : il installe les composants qui manquent (paquet <code>python3-pyqt6</code>).</td></tr>
<tr><td>Le scanner n'est pas trouvé</td><td>Vérifiez qu'il est allumé et prêt ; en USB, essayez un autre câble ou un autre port ; en réseau, il doit être sur le même réseau que l'ordinateur. Installez au besoin le paquet SANE en relançant l'installeur, puis cliquez sur « Réessayer ».</td></tr>
<tr><td>« Corriger le texte » refuse un scan</td><td>Il faut l'OCR : paquet <code>tesseract</code> et sa langue française. Relancez l'installeur.</td></tr>
<tr><td>La police d'origine n'est pas reconnue</td><td>Choisissez-la dans la liste « Police », ou utilisez « Où la trouver ? » puis « Ajouter un fichier de police… ».</td></tr>
<tr><td>Un PDF s'ouvre avec un nombre de pages inattendu</td><td>L'éditeur tente cinq réparations ; si aucune n'aboutit, il refuse d'ouvrir le fichier plutôt que de risquer un résultat faux.</td></tr>
<tr><td>Les boutons IA ne répondent pas</td><td>Vérifiez que l'assistant IA a bien été installé, et que le service <code>ollama</code> tourne (<code>systemctl status ollama</code>). Relancez l'installeur au besoin.</td></tr>
<tr><td>Étalonnage : « la feuille n'est pas exploitable »</td><td>Vérifiez que les quatre coins noirs sont sur la vitre, que la feuille est à plat, le couvercle fermé, la vitre propre, et que le scan est bien en couleur à 300 ppp sans amélioration automatique. Puis « Numériser à nouveau ».</td></tr>
<tr><td>La traduction est lente</td><td>Utilisez la qualité « Rapide ». La première demande est plus longue (chargement du modèle).</td></tr>
<tr><td>J'ai oublié le mot de passe d'un PDF que j'ai protégé</td><td>Il ne peut pas être récupéré : il n'est enregistré nulle part. Reprenez le fichier d'origine.</td></tr>
</table>
<h2 id="imprimante-reseau">Imprimante réseau : ça ne sort plus ?</h2>
<p>Sur un réseau domestique, la box peut donner à l'imprimante une <b>nouvelle adresse</b> après une coupure : la file d'impression garde l'ancienne, et la page ne sort plus, sans message clair. Le volet d'impression le détecte :</p>
<ul>
<li>L'éditeur retrouve l'imprimante par son modèle et propose « <b>Mettre à jour</b> » avec une explication. Rien n'est changé sans votre accord.</li>
<li>Le changement demande les droits d'administration : le système affiche sa propre fenêtre de mot de passe (<b>l'éditeur ne voit jamais le mot de passe</b>), seulement quand une modification est nécessaire.</li>
<li>L'ancienne adresse est gardée, et « <b>Annuler la modification</b> » la remet.</li>
<li>Un fichier de configuration (<code>.ppd</code>) dont le groupe n'est pas <code>lp</code> empêche aussi d'imprimer : l'éditeur le repère et propose de le réparer.</li>
</ul>
{astuce("Pour que cela n'arrive plus.", "Dans l'interface de votre box, <b>réservez l'adresse</b> de l'imprimante (réservation DHCP, à partir de son adresse MAC) : elle gardera toujours la même.")}

<h2 id="vitre-chargeur">Scanner : vitre ou chargeur ?</h2>
<ul>
<li><b>Vitre</b> : une feuille à la fois, <b>face vers le bas</b>, calée contre le repère du coin. Pour les originaux fragiles, les pages d'un livre, les photos, les cartes.</li>
<li><b>Chargeur</b> (bac du dessus) : une pile de feuilles, <b>face vers le haut</b>, bien calées ; choisissez la source « Chargeur ». Chaque feuille devient une page. Un scanner sans recto-verso automatique numérise un seul côté : retournez la pile pour les versos.</li>
<li><b>À éviter dans le chargeur</b> : agrafes, trombones, feuilles froissées, déchirées ou collées, papier très fin ou très épais, photos, post-it, documents encore humides de colle ou d'encre.</li>
<li>Si la numérisation échoue avec le chargeur, vérifiez qu'il contient bien des feuilles, puis réessayez avec « Tester ».</li>
<li>Un scanner que l'éditeur ne montre pas au complet (pas d'option recto-verso, pas de choix de format) ne les propose pas parce que <b>son pilote ne les annonce pas</b>.</li>
</ul>

<h2>Où chercher la cause d'un échec ?</h2>
<p>Chaque installation et désinstallation écrit un journal daté dans <code>~/Logiciels/dolphin-scripts/journaux/</code>. En cas de problème, c'est le premier endroit où regarder, et le fichier à joindre si vous demandez de l'aide.</p>
<p class="retour"><a href="#sommaire">↑ Sommaire</a></p></section>''')

    # ───────────────────────── 13. Annexes
    a(f'''<section class="chap" id="annexes"><h1>À propos</h1>
{fig("16-a-propos.png", "La fenêtre « À propos » (touche F1) : version, fonctions, raccourcis, bouton « Mode d'emploi ».", 60)}
<p>Boîte à outils Dolphin — version {version}. Créée par Joffrey, avec l'aide de Claude (Anthropic).</p>
<p>Composants utilisés : PyQt6, qpdf, Ghostscript, PyMuPDF, poppler, ImageMagick, SANE, Tesseract ; pour l'assistant IA, Ollama.</p>
<p>Ce projet est un projet personnel, partagé librement : utilisez-le, modifiez-le, adaptez-le comme vous voulez.
Les captures d'écran de ce guide montrent des documents fictifs.</p>
<p>Ce mode d'emploi existe aussi <b>en anglais</b>, dans le même fichier : cliquez sur « English » sur la page de garde (ou sur « English version » en haut du sommaire).</p>
<p>Ce guide est régénéré à chaque version à partir du script <code>docs/generer_guide.py</code>.</p>
<h2>Soutenir le projet</h2>
<p>Le bouton <b>♥</b>, en bas de l'éditeur, ouvre la fenêtre « Soutenir le projet ». C'est <b>entièrement facultatif</b> : toutes les fonctions restent disponibles pour tout le monde. Le bouton <b>Faire un don</b> ouvre une page PayPal dans votre navigateur ; vous pouvez aussi viser le QR code avec votre téléphone. Cette fenêtre s'affiche d'elle-même une seule fois.</p>
{fig("52-soutenir-projet.png", "La fenêtre « Soutenir le projet ».", 80)}
{fig("55-page-de-don.png", "La page PayPal qui s'ouvre : vous choisissez le montant.", 60)}
<p class="retour"><a href="#sommaire">↑ Sommaire</a></p></section>''')
    return "\n".join(P)
