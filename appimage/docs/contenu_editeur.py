# -*- coding: utf-8 -*-
"""Mode d'emploi de l'Éditeur de PDF avancé seul (AppImage) : on reprend les chapitres de l'éditeur du guide complet,
on corrige ce qui parle de Dolphin, du clic droit et de l'installeur, et on ajoute une introduction et un chapitre sur
la Boîte à outils Dolphin (pour KDE). Vouvoiement, ton grand public."""
import re
from contenu_guide import corps as corps_fr
from contenu_guide_en import corps as corps_en

DEPOT = "https://github.com/Joffrey-Libre/Dolphin-Toolbox"
DEPOT_EDITEUR = "https://github.com/Joffrey-Libre/Editeur-PDF-avance"
LIBREOFFICE_EMBARQUE = False

# Chapitres repris du guide complet (identifiants français et anglais)
GARDER_FR = ["editeur", "visionneuse", "scans", "proteger", "finir", "formulaires", "raccourcis"]
GARDER_EN = ["en-" + i for i in GARDER_FR]

LANCER_FR = '''<h2 id="demarrer">Le lancer</h2>
<ul>
<li><b>Double-clic sur l'AppImage</b> : l'éditeur demande d'abord ce que vous voulez faire (ouvrir un fichier existant ou créer un nouveau document).</li>
<li><b>Installé par un paquet .deb ou .rpm</b> : lancez-le depuis le menu des applications, comme tout autre logiciel ; la mise à jour se fait en installant le nouveau paquet, la désinstallation avec votre logithèque.</li>
<li><b>Avec un ou plusieurs fichiers</b> : « Ouvrir avec » depuis votre gestionnaire de fichiers, ou en ligne de commande en ajoutant le nom des fichiers après celui de l'AppImage. Un seul PDF s'ouvre avec son vrai nom ; plusieurs fichiers (PDF et/ou images) arrivent dans l'ordre, prêts à être réordonnés.</li>
</ul>'''
LANCER_EN = '''<h2 id="en-demarrer">Starting it</h2>
<ul>
<li><b>Double-click the AppImage</b>: the editor first asks what you want to do (open an existing file or create a new document).</li>
<li><b>Installed from a .deb or .rpm package</b>: start it from the applications menu, like any other software; you update it by installing the new package, and uninstall it with your software centre.</li>
<li><b>With one or more files</b>: “Open with” from your file manager, or on the command line by adding the file names after the AppImage name. A single PDF opens under its real name; several files (PDFs and/or images) arrive in order, ready to be reordered.</li>
</ul>'''

# (ancien, nouveau) : appliqués dans les chapitres repris ; chaque ancien texte doit être présent
REMPL_FR = [
    ("est un petit logiciel complet, intégré au clic droit.", "est un petit logiciel complet."),
    ("<li><b>Thème</b> (en bas) : l'éditeur suit par défaut le thème clair ou sombre de KDE ; vous pouvez le forcer.</li>",
     "<li><b>Thème</b> (en bas) : clair ou sombre. Au premier lancement, l'éditeur prend celui de votre système ; votre choix est ensuite mémorisé.</li>"),
    ("Si elle manque sur votre ordinateur,\nl'éditeur propose de l'installer (mot de passe demandé) ; le bouton « Chercher plus loin » propose, après une fenêtre de confirmation détaillée (paquets, tailles, place disponible),\nd'installer d'autres polices à comparer. Elles se retirent ensuite par la ligne « Polices ajoutées par l'éditeur de PDF » de la désinstallation.",
     "Si elle manque sur votre ordinateur, l'éditeur choisit la plus proche parmi celles qui sont installées : il ne modifie jamais votre système."),
    ("L'installeur s'en charge ; sinon relancez-le.", "Elle est incluse dans l'AppImage."),
    ("<b>glisser des fichiers depuis Dolphin</b>", "<b>glisser des fichiers depuis votre gestionnaire de fichiers</b>"),
    ("les <b>copier</b> dans Dolphin (clic droit, « Copier »)", "les <b>copier</b> dans votre gestionnaire de fichiers (clic droit, « Copier »)"),
    ("<tr><td>Rendre un scan consultable</td><td>Clic droit → OCR : texte cherchable</td></tr>\n", ""),
    ("Boîte à outils Dolphin — version", "Éditeur de PDF avancé, extrait de la Boîte à outils Dolphin — version"),
    ("; pour l'assistant IA, Ollama.", "."),
]
REMPL_EN = [
    ("is a small, complete piece of software, integrated into the right-click menu.", "is a small, complete piece of software."),
    ("<li><b>Theme</b> (at the bottom): the editor follows KDE’s light or dark theme by default; you can force it.</li>",
     "<li><b>Theme</b> (at the bottom): light or dark. At first launch the editor uses your system’s; your choice is then remembered.</li>"),
    ("If it is missing on your computer,\nthe editor offers to install it (password requested); the “Search further” button offers, after a detailed confirmation window (packages, sizes, available space),\nto install other fonts to compare. They can then be removed with the “Fonts added by the PDF editor” line of the uninstallation.",
     "If it is missing on your computer, the editor picks the closest one among those installed: it never changes your system."),
    ("The installer takes care of it; otherwise run it again.", "It is included in the AppImage."),
    ("<b>drag files from Dolphin</b>", "<b>drag files from your file manager</b>"),
    ("<b>copy</b> them in Dolphin (right-click, “Copy”)", "<b>copy</b> them in your file manager (right-click, “Copy”)"),
    ("<tr><td>Make a scan searchable</td><td>Right-click → OCR: searchable text</td></tr>\n", ""),
    ("Dolphin Toolbox — version", "Advanced PDF Editor, extracted from the Dolphin Toolbox — version"),
    ("; for the AI assistant, Ollama.", "."),
]


def _sans_ia(html, en=False):
    """Retire du guide ce qui suppose l'assistant IA (absent de l'AppImage) ; le masquage automatique reste."""
    if en:
        html = re.sub(r"<li><b>With the local AI assistant</b>.*?</li>\n?", "", html, flags=re.S)
        html = re.sub(r"<tr><td>Translate a foreign letter</td>.*?</tr>\n?", "", html, flags=re.S)
        html = re.sub(r",\s*(?:<[^>]+>)*(?:Proofread|Translate) \(AI\)(?:<[^>]+>)*", "", html)
        html = html.replace("Hiding (AI)", "Auto hiding")
        html = html.replace("as with the right-click menu", "as with “Open with”")
    else:
        html = re.sub(r"<li><b>Avec l'assistant IA local</b>.*?</li>\n?", "", html, flags=re.S)
        html = re.sub(r"<tr><td>Traduire un courrier étranger</td>.*?</tr>\n?", "", html, flags=re.S)
        html = re.sub(r",\s*(?:<[^>]+>)*(?:Relire|Traduire) \(IA\)(?:<[^>]+>)*", "", html)
        html = html.replace("Masquage (IA)", "Masquage auto")
        html = html.replace("comme par le clic droit", "comme avec « Ouvrir avec »")
    return html


def _decouper(html):
    """Liste [(identifiant, html)] des chapitres du guide complet."""
    res = []
    for p in re.split(r'(?=<section class="chap" id=")', html):
        m = re.match(r'<section class="chap" id="([^"]+)"', p)
        if m:
            res.append((m.group(1), p))
    return res


def _appliquer(html, remplacements, manques, en=False):
    html = _sans_ia(html, en)
    for ancien, nouveau in remplacements:
        if ancien in html:
            html = html.replace(ancien, nouveau)
        else:
            manques.append(ancien[:70])
    return html


def _lancer(html, nouveau, h2id, manques):
    m = re.search(r'<h2 id="%s">.*?</ul>' % re.escape(h2id), html, flags=re.S)
    if not m:
        manques.append("section " + h2id); return html
    return html[:m.start()] + nouveau + html[m.end():]


def _figure_lancement(html):
    """La capture du « choix au lancement par le raccourci du Bureau » reste utile : on adapte seulement sa légende."""
    return (html.replace("Le choix proposé au lancement par le raccourci du Bureau.", "Le choix proposé au lancement.")
                .replace("The choice offered at launch by the Desktop shortcut.", "The choice offered at launch."))


def chapitres_repris(version, manques):
    fr = dict(_decouper(corps_fr(version)))
    en = dict(_decouper(corps_en(version)))
    out_fr = "".join(_figure_lancement(_lancer(_appliquer(fr[i], REMPL_FR, []), LANCER_FR, "demarrer", manques)) if i == "editeur"
                     else _appliquer(fr[i], REMPL_FR, []) for i in GARDER_FR)
    out_en = "".join(_figure_lancement(_lancer(_appliquer(en[i], REMPL_EN, [], True), LANCER_EN, "en-demarrer", manques)) if i == "en-editeur"
                     else _appliquer(en[i], REMPL_EN, [], True) for i in GARDER_EN)
    # contrôle : chaque remplacement doit avoir servi quelque part
    for nom, rem, src in (("FR", REMPL_FR, "".join(fr[i] for i in GARDER_FR + ["annexes"])), ("EN", REMPL_EN, "".join(en[i] for i in GARDER_EN + ["en-annexes"]))):
        for ancien, _ in rem:
            if ancien not in src:
                manques.append(nom + " : " + ancien[:70])
    out_fr += _appliquer(fr["annexes"], REMPL_FR, [])
    out_en += _appliquer(en["en-annexes"], REMPL_EN, [], True)
    return out_fr, out_en


def _lo_fr():
    return ("LibreOffice est inclus dans l'AppImage." if LIBREOFFICE_EMBARQUE else
            "L'import de documents (docx, odt, txt…) et la conversion en ODT demandent LibreOffice, à installer sur votre système.")


def _lo_en():
    return ("LibreOffice is included in the AppImage." if LIBREOFFICE_EMBARQUE else
            "Importing documents (docx, odt, txt…) and converting to ODT need LibreOffice, to be installed on your system.")


def intro_fr(nom_fichier):
    return f'''<section class="chap" id="bienvenue"><h1>Bienvenue</h1>
<p>L'<b>Éditeur de PDF avancé</b> est un logiciel libre et gratuit pour <b>composer, retoucher et enregistrer des PDF</b> :
réordonner des pages, ajouter des images ou des scans, redresser et nettoyer un scan, masquer une information, signer, remplir un formulaire, imprimer.
Il est le cœur de la <b>Boîte à outils Dolphin</b>, créée par Joffrey pour KDE.</p>

<h2 id="pourquoi">Pourquoi une AppImage ?</h2>
<p>La Boîte à outils Dolphin s'installe sous KDE. Pour que <b>tout le monde</b> puisse utiliser l'éditeur, <b>quelle que soit la distribution</b> et
quel que soit le bureau (GNOME, Cinnamon, Xfce, KDE…), il est aussi proposé dans <b>un seul fichier</b> : une AppImage. Rien à installer pour l'éditeur lui-même : vous le téléchargez, vous le lancez.
Au premier lancement, un assistant peut en revanche ajouter à votre système les composants qui lui manquent (LibreOffice, scanner, langues de reconnaissance de texte…) :
c'est <b>facultatif</b>, cela demande <b>votre mot de passe administrateur</b>, et tout peut ensuite être désinstallé (voir plus bas).</p>

<h2 id="utiliser">Utiliser l'AppImage</h2>
<ol>
<li>Téléchargez le fichier <code>{nom_fichier}</code> depuis la page des versions du projet : <a href="{DEPOT_EDITEUR}/releases">{DEPOT_EDITEUR}/releases</a>.</li>
<li>Rendez-le exécutable : clic droit sur le fichier → Propriétés → Permissions → « Autoriser l'exécution » (sous Linux Mint : « Autoriser l'exécution du fichier comme un programme »), ou dans un terminal :
<pre>chmod +x {nom_fichier}</pre></li>
<li>Double-cliquez dessus, ou lancez-le dans un terminal :
<pre>./{nom_fichier}</pre></li>
</ol>
<div class="note"><b>Langue.</b> L'éditeur prend la langue de votre système (français ou anglais). Vous pouvez la changer en bas de la fenêtre, avec les drapeaux ; le changement s'applique à la prochaine ouverture.</div>

<h2 id="systeme">Ce qui dépend de votre ordinateur</h2>
<p>Certains éléments ne peuvent pas être inclus dans l'AppImage : soit ils sont trop volumineux (LibreOffice), soit ils font partie de votre système (scanner, impression), soit ce sont des langues de reconnaissance de texte supplémentaires.</p>
<p>Au <b>premier lancement</b>, un <b>assistant en quelques étapes</b> vous accueille :</p>
<ol>
<li><b>Bienvenue</b> : ce que fait l'éditeur, pourquoi ces composants sont nécessaires, et le rappel que tout se désinstalle. Boutons <b>Suivant</b> ou <b>Quitter</b>.</li>
<li><b>Composants</b> : l'assistant montre ce que votre ordinateur possède déjà (grisé) et ce qui manque (coché). Vous pouvez décocher ce dont vous n'avez pas besoin. Vous y choisissez aussi les <b>langues de la reconnaissance de texte</b> (voir plus bas) et si l'éditeur doit être ajouté au menu des applications et au Bureau. La liste exacte des paquets est affichée avant toute installation. Si vous préférez les installer vous-même, le bouton <b>Copier la commande</b> copie la commande à lancer dans un terminal. La case <b>Ne plus me proposer ces composants au démarrage</b> évite que l'assistant revienne pour un composant dont vous ne voulez pas ; le bouton <b>Langues OCR…</b> permet d'y revenir.</li>
<li><b>Installation</b> : le système demande votre mot de passe administrateur, puis le déroulement s'affiche en direct. Les paquets listés sont ajoutés, avec ceux dont ils ont besoin (le journal les montre) ; rien n'est retiré.</li>
<li><b>Résumé</b> : ce qui a été installé, ce qui était déjà là, les langues retenues. Le bouton <b>Voir le journal</b> montre le détail pour les plus curieux. Un rappel indique que tout reste désinstallable avec le bouton <b>Désinstaller…</b>. Le bouton <b>Lancer l'éditeur</b> ouvre ensuite l'éditeur.</li>
</ol>
<p>Si vous choisissez <b>Ne pas installer</b>, ou si l'installation n'aboutit pas, une <b>fenêtre « Fonctions indisponibles »</b> liste en <b>gras</b> tout ce qui ne marchera pas, avec un <b>cadre rouge</b> pour les fonctions perdues en entier (import de documents, conversion en ODT, scanner, impression). L'éditeur se lance quand même, mais il ne peut pas fonctionner correctement sans ces composants. Tant qu'un composant manque, l'assistant revient au lancement suivant, directement à l'étape des composants, sauf si vous avez coché « Ne plus me proposer ces composants au démarrage ».</p>
<p>Composants concernés : <b>LibreOffice</b> (import de documents, conversion en ODT), <b>SANE</b> (numériser), <b>CUPS</b> (imprimer) et les <b>langues de la reconnaissance de texte</b> en plus du français et de l'anglais.</p>
<p>L'installation automatique fonctionne sur les familles <b>Fedora</b>, <b>Debian / Ubuntu</b> (et dérivées, comme Linux Mint), <b>Mageia</b>, <b>openSUSE</b> et <b>Arch / Manjaro</b>, chacune avec son propre gestionnaire de paquets (<code>dnf</code>, <code>urpmi</code> sous Mageia, <code>apt</code>, <code>zypper</code>, <code>pacman</code>). L'éditeur demande une distribution récente (par exemple Ubuntu 24.04, Linux Mint 22, Debian 13, Fedora 39 ou openSUSE Leap 16 au minimum) et un ordinateur de 2011 environ ou plus récent (processeur 64 bits avec les instructions SSE4.2). Sinon, un message l'explique au lancement. Sur un système en lecture seule (Fedora Silverblue ou Kinoite, openSUSE MicroOS, Aeon ou Kalpa), l'éditeur n'installe rien lui-même : l'assistant affiche la commande adaptée, à copier puis lancer dans un terminal, et il faut ensuite redémarrer l'ordinateur. LibreOffice y est proposé en Flatpak, la méthode conseillée sur ces systèmes. Les langues cochées sont retenues et servent dès qu'elles sont installées. Sur une autre distribution, il affiche la liste des composants à installer vous-même avec votre gestionnaire de paquets, et un bouton pour la copier.</p>
<p><b>Testé par l'auteur</b> : Fedora 44, Debian 13, Kubuntu 26.04, Linux Mint 22.3, Zorin OS 18, Mageia 10, Manjaro et openSUSE Leap 16.1. <b>Testé par des utilisateurs</b> : Linux Mint 23, LMDE 7 et openSUSE Tumbleweed.</p>

<h2 id="ocrlangues">Langues de la reconnaissance de texte</h2>
<p>Le <b>français</b> et l'<b>anglais</b> sont inclus. L'assistant propose une quarantaine d'autres langues ; vous pouvez en <b>cocher plusieurs</b>, par exemple pour un document bilingue, et chercher une langue en tapant son nom. Les langues cochées sont utilisées ensemble par tous les outils qui lisent du texte : conversion en ODT, <b>Corriger le texte</b>, <b>Copier le texte</b> et détection du sens des scans. Plus il y a de langues, plus la lecture est lente : ne cochez que celles dont vous avez besoin.</p>
<div class="note"><b>Un document, une langue.</b> Pour un document écrit dans une seule langue, ne cochez que celle-ci : les accents et les caractères particuliers (ü, ñ, ç…) sont mieux lus. Avec plusieurs langues cochées, la lecture peut donner un mot courant à la place du mot exact (« Muller » au lieu de « Müller »).</div>
<p>Pour changer ce choix plus tard, ou installer d'autres langues, utilisez le bouton <b>Langues OCR…</b> en bas de la fenêtre de l'éditeur : il rouvre l'étape des composants.</p>

<h2 id="raccourci">Menu des applications et raccourci</h2>
<p>Une AppImage n'est pas « installée » : à l'étape des composants, une case permet d'<b>ajouter une entrée au menu des applications</b> et un <b>raccourci sur le Bureau</b>. Si vous la décochez, rien n'est créé. Si vous déplacez le fichier AppImage, les lanceurs se corrigent seuls au lancement suivant. Le bouton <b>Désinstaller…</b> les retire.</p>

<h2 id="miseajour">Mises à jour</h2>
<p>Une fois par jour au plus, l'éditeur regarde sur GitHub si une version plus récente est publiée : c'est une simple lecture de la page des versions du projet, sans rien envoyer sur vous. Si c'est le cas, un bandeau apparaît en haut de la fenêtre.</p>
<ul>
<li><b>Télécharger</b> : l'éditeur affiche les nouveautés, puis, si vous acceptez, télécharge le nouveau fichier dans le dossier que vous choisissez (par défaut, celui de l'AppImage actuelle, pour qu'ils soient côte à côte). Il vérifie son empreinte (SHA-256) avec celle publiée : si elle manque ou ne correspond pas, le fichier est supprimé et rien n'est gardé.</li>
<li><b>Plus tard</b> : le bandeau se ferme ; la mise à jour reste accessible dans « À propos » (F1), bouton « Rechercher une mise à jour ».</li>
</ul>
<p>Rien n'est téléchargé sans votre clic, et l'éditeur ne remplace jamais l'ancien fichier de lui-même : fermez-le, remplacez l'ancien fichier par le nouveau (ou gardez les deux), puis lancez-le. Vos réglages sont conservés.</p>
<p>Pour ne plus jamais faire cette vérification, décochez « Vérifier une fois par jour » dans « À propos » (F1). La mise à jour ne marche qu'à partir de la version qui contient cette fonction : si vous avez une version plus ancienne, téléchargez la nouvelle à la main une première fois.</p>

<h2 id="desinstaller">Désinstaller</h2>
<p>Le bouton <b>Désinstaller…</b>, en bas de la fenêtre de l'éditeur, propose trois choses, que vous cochez séparément :</p>
<ul>
<li><b>Retirer les composants ajoutés par l'éditeur</b> : seuls les paquets que l'éditeur a lui-même installés sont retirés, jamais ceux qui étaient déjà sur votre ordinateur. Si un paquet sert à un autre logiciel, il est conservé et la fenêtre vous le dit. Les paquets arrivés en même temps par simple dépendance restent en place : d'autres logiciels peuvent s'en servir, et la fenêtre vous le précise. Le système vous demande votre mot de passe administrateur.</li>
<li><b>Supprimer l'éditeur lui-même</b> : le fichier AppImage et ses raccourcis. Vos réglages sont conservés, pour une réinstallation plus tard. Si l'éditeur a été installé par un paquet (.deb ou .rpm), cette case est remplacée par la commande à copier dans un terminal ; vous pouvez aussi passer par votre logithèque.</li>
<li><b>Effacer aussi mes réglages, signatures et journaux</b> : pour repartir de zéro. C'est définitif, et l'éditeur se ferme ensuite. Si la Boîte à outils Dolphin est installée, les réglages qu'elle partage avec l'éditeur sont conservés.</li>
</ul>
<p>Par prudence, les cases de l'éditeur et des réglages ne sont jamais cochées d'office.</p>
<p>Une fois les composants retirés, le journal reste affiché pour être lu ou copié. Un dernier message résume ensuite ce qui a été retiré.</p>
<p>Vos documents ne sont jamais touchés. Avant de retirer quoi que ce soit, l'éditeur affiche la liste exacte de ce qui va l'être et demande une dernière confirmation.</p>

<h2 id="licence">Licence et composants</h2>
<p>L'Éditeur de PDF avancé est un <b>logiciel libre</b>, sous licence <b>GNU GPL version 3</b> : vous pouvez l'utiliser, l'étudier, le copier et le modifier. Son code source est public : <a href="{DEPOT_EDITEUR}">{DEPOT_EDITEUR}</a>.</p>
<p>L'AppImage embarque aussi des logiciels libres d'autres auteurs (Python, Qt, Ghostscript, Poppler, qpdf, ImageMagick, Tesseract…), chacun sous sa propre licence. Le fichier <code>LICENCES-ET-SOURCES.md</code>, dans le dépôt, en donne la liste, les licences et l'endroit où trouver leurs sources. Les mêmes fichiers sont aussi dans l'AppImage, dossier <code>usr/share/doc/editeur-pdf-avance</code> (visible avec <code>./{nom_fichier} --appimage-extract</code>).</p>

<h2 id="pasinclus">Ce qui n'est pas inclus</h2>
<ul>
<li>L'<b>assistant IA</b> (masquage, relecture et traduction assistés) : il demande un logiciel local supplémentaire (Ollama) et reste réservé à la Boîte à outils complète.</li>
<li>Le <b>menu clic droit de Dolphin</b> et le thème Plasma : voir le dernier chapitre.</li>
</ul>
<p class="retour"><a href="#sommaire">↑ Sommaire</a></p></section>
'''


def outro_fr():
    return f'''<section class="chap" id="boite"><h1>Aller plus loin avec la Boîte à outils Dolphin (KDE)</h1>
<p>Vous utilisez <b>KDE Plasma</b> ? La <b>Boîte à outils Dolphin</b> intègre le même éditeur directement dans votre gestionnaire de fichiers Dolphin, et ajoute de nombreuses fonctions à portée de clic droit.
Elle est libre, gratuite, et son code est public :</p>
<p style="text-align:center"><a href="{DEPOT}"><b>{DEPOT}</b></a></p>
<p>Sous KDE Plasma, sur une distribution prise en charge, l'éditeur vous la présente une fois, au deuxième lancement, dans une fenêtre avec des images. Vous la retrouvez ensuite avec le bouton <b>Découvrir la Boîte à outils Dolphin</b> de la fenêtre « À propos ». Le bouton <b>Télécharger la Boîte à outils</b> récupère la dernière version et vérifie son empreinte ; rien n'est installé sans vous : vous décompressez le fichier puis lancez l'installation. La fenêtre indique aussi si votre ordinateur convient à l'assistant IA (8 Go de mémoire vive, une carte graphique avec 10 Go de mémoire vidéo et 30 Go libres sur le disque).</p>
<figure style="width:62%"><img src="captures/54-boite-a-outils.png" alt="La présentation de la Boîte à outils Dolphin"><figcaption>La présentation de la Boîte à outils Dolphin, sous KDE Plasma (flèches pour faire défiler les images).</figcaption></figure>

<h2 id="avantages">Ce que vous y gagnez en plus</h2>
<ul>
<li><b>L'éditeur intégré à Dolphin</b> : clic droit sur un PDF, puis « PDF : Éditeur avancé… » ; plusieurs fichiers sélectionnés se rassemblent d'un seul geste.</li>
<li><b>L'apparence de votre bureau</b> : les fenêtres suivent le thème Plasma (clair, sombre, couleur d'accentuation).</li>
<li><b>Une installation guidée</b> et des <b>mises à jour intégrées</b>, avec vérification de l'intégrité des fichiers téléchargés.</li>
<li>L'<b>assistant IA local</b> (facultatif) : masquage, relecture et traduction assistés, sans rien envoyer sur Internet.</li>
</ul>

<h2 id="fonctions">Les fonctions du clic droit, une à une</h2>
<p><b>PDF et documents</b></p>
<ul>
<li>Convertir en PDF / PNG / JPG / GIF / WEBP / ICO</li>
<li>Fusionner en PDF, ou combiner plusieurs images en un seul PDF</li>
<li>Assembler dans l'éditeur avancé</li>
<li>OCR : texte cherchable</li>
<li>PDF vers ODT</li>
</ul>
<p><b>Images</b></p>
<ul><li>Redimensionner en masse</li><li>Planche contact</li></ul>
<p><b>Vidéo et audio</b></p>
<ul><li>Conversion vidéo et audio</li><li>Extraire et graver un CD audio</li></ul>
<p><b>Fichiers et dossiers</b></p>
<ul>
<li>Empreintes (checksum), nettoyage des noms, détection de doublons, renommage avancé</li>
<li>Synchronisation et comparaison de dossiers</li>
<li>Chiffrement GnuPG, droits d'accès (administrateur), formatage rapide</li>
</ul>
<div class="note"><b>Où trouver le détail.</b> Chaque fonction est décrite dans le mode d'emploi complet de la Boîte à outils Dolphin, disponible sur la page du projet :
<a href="{DEPOT}">{DEPOT}</a>.</div>
<p class="retour"><a href="#sommaire">↑ Sommaire</a></p></section>
'''


def intro_en(nom_fichier):
    return f'''<section class="chap" id="en-bienvenue"><h1>Welcome</h1>
<p>The <b>Advanced PDF Editor</b> is a free software to <b>compose, touch up and save PDFs</b>:
reorder pages, add images or scans, straighten and clean a scan, hide information, sign, fill in a form, print.
It is the heart of the <b>Dolphin Toolbox</b>, created by Joffrey for KDE.</p>

<h2 id="en-pourquoi">Why an AppImage?</h2>
<p>The Dolphin Toolbox installs under KDE. So that <b>everyone</b> can use the editor, <b>whatever the distribution</b> and
whatever the desktop (GNOME, Cinnamon, Xfce, KDE…), it is also offered as <b>a single file</b>: an AppImage. Nothing to install for the editor itself: you download it, you run it.
On first launch, an assistant can however add to your system the components it lacks (LibreOffice, scanner, text-recognition languages…):
this is <b>optional</b>, it asks for <b>your administrator password</b>, and everything can be uninstalled afterwards (see below).</p>

<h2 id="en-utiliser">Using the AppImage</h2>
<ol>
<li>Download the file <code>{nom_fichier}</code> from the project's releases page: <a href="{DEPOT_EDITEUR}/releases">{DEPOT_EDITEUR}/releases</a>.</li>
<li>Make it executable: right-click the file → Properties → Permissions → “Allow executing” (on Linux Mint: “Allow executing file as program”), or in a terminal:
<pre>chmod +x {nom_fichier}</pre></li>
<li>Double-click it, or run it in a terminal:
<pre>./{nom_fichier}</pre></li>
</ol>
<div class="note"><b>Language.</b> The editor uses your system’s language (French or English). You can change it at the bottom of the window, with the flags; the change applies the next time you open it.</div>

<h2 id="en-systeme">What depends on your computer</h2>
<p>Some items cannot be included in the AppImage: they are either too large (LibreOffice), part of your system (scanner, printing), or additional text recognition languages.</p>
<p>At the <b>first launch</b>, a <b>short step-by-step assistant</b> welcomes you:</p>
<ol>
<li><b>Welcome</b>: what the editor does, why these components are needed, and a reminder that everything can be uninstalled. Buttons <b>Next</b> or <b>Quit</b>.</li>
<li><b>Components</b>: the assistant shows what your computer already has (greyed out) and what is missing (checked). You can uncheck what you do not need. You also choose the <b>text recognition languages</b> here (see below) and whether the editor should be added to the applications menu and the Desktop. The exact list of packages is shown before anything is installed. If you prefer to install them yourself, the <b>Copy the command</b> button copies the command to run in a terminal. The <b>Don't offer these components at startup again</b> box stops the assistant from coming back for a component you do not want; the <b>OCR languages…</b> button takes you back to it.</li>
<li><b>Installation</b>: the system asks for your administrator password, then the progress is shown live. The listed packages are added, along with the ones they need (the log shows them); nothing is removed.</li>
<li><b>Summary</b>: what was installed, what was already there, the languages kept. The <b>View the log</b> button shows the details for the curious. A reminder says everything can still be uninstalled with the <b>Uninstall…</b> button. The <b>Start the editor</b> button then opens the editor.</li>
</ol>
<p>If you choose <b>Do not install</b>, or if the installation does not complete, an <b>“Unavailable features” window</b> lists in <b>bold</b> everything that will not work, with a <b>red frame</b> for the features lost entirely (importing documents, converting to ODT, scanning, printing). The editor still starts, but it cannot work properly without these components. As long as a component is missing, the assistant comes back at the next launch, straight at the components step, unless you checked “Don't offer these components at startup again”.</p>
<p>Components concerned: <b>LibreOffice</b> (importing documents, converting to ODT), <b>SANE</b> (scanning), <b>CUPS</b> (printing) and <b>text recognition languages</b> in addition to French and English.</p>
<p>Automatic installation works on the <b>Fedora</b>, <b>Debian / Ubuntu</b> (and derivatives, such as Linux Mint), <b>Mageia</b>, <b>openSUSE</b> and <b>Arch / Manjaro</b> families, each with its own package manager (<code>dnf</code>, <code>urpmi</code> on Mageia, <code>apt</code>, <code>zypper</code>, <code>pacman</code>). The editor needs a recent distribution (for example Ubuntu 24.04, Linux Mint 22, Debian 13, Fedora 39 or openSUSE Leap 16 at least) and a computer from about 2011 or later (64-bit processor with SSE4.2 instructions). Otherwise, a message explains it at launch. On a read-only system (Fedora Silverblue or Kinoite, openSUSE MicroOS, Aeon or Kalpa), the editor installs nothing itself: the assistant shows the suitable command, to copy and run in a terminal, and you then need to restart the computer. LibreOffice is offered there as a Flatpak, the recommended method on these systems. The checked languages are remembered and used as soon as they are installed. On any other distribution, it shows the list of components to install yourself with your package manager, and a button to copy it.</p>
<p><b>Tested by the author</b>: Fedora 44, Debian 13, Kubuntu 26.04, Linux Mint 22.3, Zorin OS 18, Mageia 10, Manjaro and openSUSE Leap 16.1. <b>Tested by users</b>: Linux Mint 23, LMDE 7 and openSUSE Tumbleweed.</p>

<h2 id="en-ocrlangues">Text recognition languages</h2>
<p><b>French</b> and <b>English</b> are included. The assistant offers about forty other languages; you can <b>tick several</b>, for example for a bilingual document, and search for a language by typing its name. The ticked languages are used together by every tool that reads text: conversion to ODT, <b>Correct text</b>, <b>Copy text</b> and scan orientation detection. The more languages there are, the slower the reading: tick only those you need.</p>
<div class="note"><b>One document, one language.</b> For a document written in a single language, tick only that one: accents and special characters (ü, ñ, ç…) are read better. With several languages ticked, the reading may give a common word instead of the exact one (“Muller” instead of “Müller”).</div>
<p>To change this choice later, or to install other languages, use the <b>OCR languages…</b> button at the bottom of the editor window: it reopens the components step.</p>

<h2 id="en-raccourci">Applications menu and shortcut</h2>
<p>An AppImage is not “installed”: at the components step, a box lets you <b>add an entry to the applications menu</b> and a <b>shortcut on the Desktop</b>. If you untick it, nothing is created. If you move the AppImage file, the launchers fix themselves at the next launch. The <b>Uninstall…</b> button removes them.</p>

<h2 id="en-miseajour">Updates</h2>
<p>At most once a day, the editor looks on GitHub for a newer published version: this is a simple reading of the project's releases page, sending nothing about you. If there is one, a banner appears at the top of the window.</p>
<ul>
<li><b>Download</b>: the editor shows what is new then, if you agree, downloads the new file into the folder you choose (by default the current AppImage's folder, so they sit side by side). It checks its fingerprint (SHA-256) against the published one: if it is missing or does not match, the file is deleted and nothing is kept.</li>
<li><b>Later</b>: the banner closes; the update stays available in “About” (F1), “Check for an update” button.</li>
</ul>
<p>Nothing is downloaded without your click, and the editor never replaces the old file by itself: close it, replace the old file with the new one (or keep both), then launch it. Your settings are kept.</p>
<p>To never run this check, untick “Check once a day” in “About” (F1). Updating only works from the version that contains this feature: if you have an older version, download the new one by hand once.</p>

<h2 id="en-desinstaller">Uninstalling</h2>
<p>The <b>Uninstall…</b> button, at the bottom of the editor window, offers three things, which you tick separately:</p>
<ul>
<li><b>Remove the components added by the editor</b>: only the packages the editor itself installed are removed, never those that were already on your computer. If a package is used by other software, it is kept and the window tells you. Packages that came along only as dependencies stay in place: other software may use them, and the window says so. Your system asks for your administrator password.</li>
<li><b>Delete the editor itself</b>: the AppImage file and its shortcuts. Your settings are kept, for a later reinstallation. If the editor was installed from a package (.deb or .rpm), this box is replaced by the command to copy into a terminal; you can also use your software centre.</li>
<li><b>Also erase my settings, signatures and logs</b>: to start from scratch. This is permanent, and the editor closes afterwards. If the Dolphin Toolbox is installed, the settings it shares with the editor are kept.</li>
</ul>
<p>As a precaution, the editor and settings boxes are never ticked by default.</p>
<p>Once the components are removed, the log stays on screen to be read or copied. A last message then sums up what was removed.</p>
<p>Your documents are never touched. Before removing anything, the editor shows the exact list of what will be removed and asks for a final confirmation.</p>

<h2 id="en-licence">License and components</h2>
<p>The Advanced PDF Editor is <b>free software</b>, under the <b>GNU GPL version 3</b> license: you can use it, study it, copy it and modify it. Its source code is public: <a href="{DEPOT_EDITEUR}">{DEPOT_EDITEUR}</a>.</p>
<p>The AppImage also bundles free software by other authors (Python, Qt, Ghostscript, Poppler, qpdf, ImageMagick, Tesseract…), each under its own license. The <code>LICENCES-ET-SOURCES.md</code> file, in the repository, lists them with their licenses and where to find their sources. The same files are also inside the AppImage, in the <code>usr/share/doc/editeur-pdf-avance</code> folder (visible with <code>./{nom_fichier} --appimage-extract</code>).</p>

<h2 id="en-pasinclus">What is not included</h2>
<ul>
<li>The <b>AI assistant</b> (assisted hiding, proofreading and translation): it needs an extra local program (Ollama) and stays reserved for the full toolbox.</li>
<li>The <b>Dolphin right-click menu</b> and the Plasma theme: see the last chapter.</li>
</ul>
<p class="retour"><a href="#sommaire-en">↑ Contents</a></p></section>
'''


def outro_en():
    return f'''<section class="chap" id="en-boite"><h1>Going further with the Dolphin Toolbox (KDE)</h1>
<p>Do you use <b>KDE Plasma</b>? The <b>Dolphin Toolbox</b> builds the same editor right into your Dolphin file manager, and adds many functions within a right-click.
It is free, and its code is public:</p>
<p style="text-align:center"><a href="{DEPOT}"><b>{DEPOT}</b></a></p>
<p>Under KDE Plasma, on a supported distribution, the editor presents it to you once, at the second launch, in a window with pictures. You can find it again with the <b>Discover the Dolphin Toolbox</b> button in the “About” window. The <b>Download the Toolbox</b> button fetches the latest version and checks its checksum; nothing is installed without you: you unpack the file and start the installation. The window also says whether your computer is suitable for the AI assistant (8 GB of RAM, a graphics card with 10 GB of video memory and 30 GB free on the disk).</p>
<figure style="width:62%"><img src="captures_en/54-boite-a-outils.png" alt="The Dolphin Toolbox presentation"><figcaption>The Dolphin Toolbox presentation, under KDE Plasma (arrows to scroll through the pictures).</figcaption></figure>

<h2 id="en-avantages">What you gain on top</h2>
<ul>
<li><b>The editor built into Dolphin</b>: right-click a PDF, then “PDF: Advanced editor…”; several selected files are gathered in one gesture.</li>
<li><b>Your desktop’s look</b>: the windows follow the Plasma theme (light, dark, accent colour).</li>
<li><b>A guided installation</b> and <b>built-in updates</b>, with an integrity check of the downloaded files.</li>
<li>The <b>local AI assistant</b> (optional): assisted hiding, proofreading and translation, without sending anything over the Internet.</li>
</ul>

<h2 id="en-fonctions">The right-click functions, one by one</h2>
<p><b>PDF and documents</b></p>
<ul>
<li>Convert to PDF / PNG / JPG / GIF / WEBP / ICO</li>
<li>Merge into a PDF, or combine several images into one PDF</li>
<li>Assemble in the advanced editor</li>
<li>OCR: searchable text</li>
<li>PDF to ODT</li>
</ul>
<p><b>Images</b></p>
<ul><li>Resize in bulk</li><li>Contact sheet</li></ul>
<p><b>Video and audio</b></p>
<ul><li>Video and audio conversion</li><li>Rip and burn an audio CD</li></ul>
<p><b>Files and folders</b></p>
<ul>
<li>Checksums, name cleaning, duplicate detection, advanced renaming</li>
<li>Folder synchronisation and comparison</li>
<li>GnuPG encryption, permissions (administrator), quick format</li>
</ul>
<div class="note"><b>Where to find the details.</b> Each function is described in the full Dolphin Toolbox user guide, available on the project page:
<a href="{DEPOT}">{DEPOT}</a>.</div>
<p class="retour"><a href="#sommaire-en">↑ Contents</a></p></section>
'''


def corps(version, nom_fichier):
    manques = []
    fr, en = chapitres_repris(version, manques)
    return intro_fr(nom_fichier) + fr + outro_fr(), intro_en(nom_fichier) + en + outro_en(), manques
