#!/usr/bin/env python3
"""Éditeur seul (AppImage) : présentation de la Boîte à outils Dolphin aux personnes sous KDE Plasma.

La fenêtre ne s'affiche d'elle-même qu'une fois, au deuxième lancement de l'éditeur (le premier est réservé à
l'assistant des composants), et seulement si :
  - le bureau est KDE Plasma (la Boîte à outils s'intègre au clic droit de Dolphin) ;
  - la distribution est prise en charge par la Boîte à outils (Fedora, Mageia, Debian/Ubuntu) ;
  - la Boîte à outils n'est pas déjà installée.
Elle reste ensuite accessible depuis « À propos ». Personne d'autre ne la voit.

« Télécharger » récupère le zip de la dernière version publiée de la Boîte à outils (adresses HTTPS de GitHub
uniquement), vérifie son empreinte SHA-256 (fichier .sha256 publié avec lui, obligatoire) et le range dans le
dossier choisi. Rien n'est installé ni lancé : c'est la personne qui décompresse et lance l'installation.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess

import composants
import miseajour
import projet

FICHIER = "proposition-boite.json"           # {"lancements": n, "montree": bool}
LANCEMENT_PROPOSITION = 2
TAILLE_MAX_ZIP = 300 * 1024 * 1024
MOTIF_ZIP = re.compile(r"^Boite-a-outils-Dolphin-(\d+\.\d+\.\d+)\.zip$")
# Assistant IA de la Boîte à outils : mêmes critères que son installeur
RAM_MIN_MO, VRAM_MIN_MO, DISQUE_MIN_GO = 7500, 9500, 30


# ── État ─────────────────────────────────────────────────────────────────────────
def _chemin():
    return os.path.join(composants.dossier_donnees(), FICHIER)


def _etat():
    try:
        with open(_chemin(), encoding="utf-8") as f:
            e = json.load(f)
        return e if isinstance(e, dict) else {}
    except (OSError, ValueError):
        return {}


def _ecrire(etat):
    try:
        os.makedirs(composants.dossier_donnees(), exist_ok=True)
        with open(_chemin(), "w", encoding="utf-8") as f:
            json.dump(etat, f)
    except OSError:
        pass


def noter_lancement():
    e = _etat()
    e["lancements"] = int(e.get("lancements") or 0) + 1
    _ecrire(e)
    return e["lancements"]


def noter_montree():
    e = _etat()
    e["montree"] = True
    _ecrire(e)


# ── Conditions ───────────────────────────────────────────────────────────────────
def bureau_kde(env=None):
    env = os.environ if env is None else env
    bureau = (env.get("XDG_CURRENT_DESKTOP", "") + ":" + env.get("XDG_SESSION_DESKTOP", "")).upper()
    return "KDE" in bureau or env.get("KDE_FULL_SESSION", "").lower() == "true"


def distribution_prise_en_charge(chemin_os_release="/etc/os-release"):
    """La Boîte à outils s'installe avec dnf (Fedora), urpmi (Mageia) ou apt (Debian, Ubuntu et dérivées)."""
    famille, gestionnaire, _nom = composants.detecter_distribution(chemin_os_release)
    return gestionnaire in ("dnf", "urpmi", "apt")


def concernee(env=None, chemin_os_release="/etc/os-release"):
    """Vrai si la Boîte à outils a un sens ici : KDE, distribution prise en charge, pas encore installée."""
    return (bureau_kde(env) and distribution_prise_en_charge(chemin_os_release)
            and not composants.toolbox_presente())


def a_proposer(lancements, env=None, chemin_os_release="/etc/os-release"):
    return (lancements >= LANCEMENT_PROPOSITION and not _etat().get("montree")
            and concernee(env, chemin_os_release))


# ── Assistant IA : cet ordinateur convient-il ? ─────────────────────────────────────
def materiel():
    """(mémoire vive en Mo, mémoire vidéo en Mo, place libre en Go dans le dossier personnel)."""
    ram = 0
    try:
        with open("/proc/meminfo", encoding="ascii") as f:
            m = re.search(r"^MemTotal:\s+(\d+)", f.read(), re.M)
            ram = int(m.group(1)) // 1024 if m else 0
    except OSError:
        pass
    vram = 0
    try:
        for carte in sorted(os.listdir("/sys/class/drm")):
            f = os.path.join("/sys/class/drm", carte, "device", "mem_info_vram_total")
            if os.path.isfile(f):
                with open(f, encoding="ascii") as fh:
                    vram = max(vram, int(fh.read().strip() or 0) // 1048576)
    except (OSError, ValueError):
        pass
    if shutil.which("nvidia-smi"):
        try:
            r = subprocess.run(["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
                               capture_output=True, text=True, timeout=5)
            for ligne in r.stdout.split():
                if ligne.isdigit():
                    vram = max(vram, int(ligne))
        except (OSError, subprocess.SubprocessError):
            pass
    try:
        libre = shutil.disk_usage(os.path.expanduser("~")).free // (1024 ** 3)
    except OSError:
        libre = 0
    return ram, vram, libre


def bilan_ia(mesures=None):
    """(convient, raison) d'après les critères de l'installeur de la Boîte à outils."""
    ram, vram, libre = mesures or materiel()
    if ram < RAM_MIN_MO:
        return False, "il manque de la mémoire vive"
    if vram < VRAM_MIN_MO:
        return False, "il manque de la mémoire vidéo"
    if libre < DISQUE_MIN_GO:
        return False, "il manque de la place sur le disque"
    return True, ""


# ── Téléchargement vérifié du zip ─────────────────────────────────────────────────────
def interroger(delai=8):
    """Dernière version publiée de la Boîte à outils : (version, page, {nom: adresse}) ou None."""
    import urllib.request
    req = urllib.request.Request("https://api.github.com/repos/%s/releases/latest" % projet.DEPOT_BOITE,
                                 headers={"Accept": "application/vnd.github+json", "User-Agent": "editeur-pdf-avance"})
    try:
        with urllib.request.urlopen(req, timeout=delai) as r:
            data = json.load(r)
    except Exception:                                         # noqa: BLE001
        return None
    fichiers = {str(a.get("name", "")): str(a.get("browser_download_url", "")) for a in data.get("assets") or []}
    return str(data.get("tag_name", "")).lstrip("vV"), str(data.get("html_url", "")), fichiers


def url_page():
    return "https://github.com/%s" % projet.DEPOT_BOITE


def _nom_libre(dossier, nom):
    """Nom de fichier qui n'écrase rien (« …zip », puis « … (2).zip »…)."""
    base, ext = os.path.splitext(nom)
    chemin, n = os.path.join(dossier, nom), 2
    while os.path.exists(chemin):
        chemin, n = os.path.join(dossier, "%s (%d)%s" % (base, n, ext)), n + 1
    return chemin


def telecharger(dossier, progression=None, annuler=None, infos=None):
    """Télécharge le zip de la dernière version dans `dossier` et vérifie son empreinte. Renvoie le chemin du fichier.
    Lève miseajour.ErreurTelechargement (message lisible) ; rien ne reste sur le disque en cas d'échec."""
    E = miseajour.ErreurTelechargement
    infos = infos or interroger()
    if not infos:
        raise E("Impossible de joindre GitHub. Êtes-vous connecté à Internet ?")
    _version, _page, fichiers = infos
    zips = [n for n in fichiers if MOTIF_ZIP.match(n)]
    if len(zips) != 1 or not fichiers.get(zips[0] + ".sha256"):
        raise E("Cette version ne propose pas de fichier avec son empreinte de vérification : téléchargement refusé. "
                "Vous pouvez la récupérer à la main sur la page du projet.")
    nom = zips[0]
    url, url_sha = fichiers[nom], fichiers[nom + ".sha256"]
    base = "https://github.com/%s/releases/download/" % projet.DEPOT_BOITE
    if not (url.startswith(base) and url_sha.startswith(base)):
        raise E("Adresse de téléchargement inattendue : téléchargement refusé.")
    if not os.path.isdir(dossier) or not os.access(dossier, os.W_OK):
        raise E("Ce dossier n'existe pas ou n'est pas modifiable : choisissez-en un autre.")
    try:
        with miseajour._ouvrir(url_sha) as r:
            attendue = miseajour.empreinte_attendue(r.read(4096).decode("utf-8", "replace"))
        if not attendue:
            raise E("Le fichier d'empreinte de cette version est illisible : téléchargement refusé.")
        final = _nom_libre(dossier, nom)
        partiel = final + ".part"
        h, recu, debut = hashlib.sha256(), 0, b""
        try:
            with miseajour._ouvrir(url) as r, open(partiel, "wb") as out:
                total = int(r.headers.get("Content-Length") or 0)
                if total > TAILLE_MAX_ZIP:
                    raise E("Le fichier annoncé est anormalement gros : téléchargement refusé.")
                while True:
                    morceau = r.read(256 * 1024)
                    if not morceau:
                        break
                    if annuler and annuler():
                        raise E("Téléchargement annulé.")
                    recu += len(morceau)
                    if recu > TAILLE_MAX_ZIP:
                        raise E("Le fichier reçu est anormalement gros : téléchargement interrompu.")
                    if len(debut) < 4:
                        debut += morceau[:4 - len(debut)]
                    h.update(morceau)
                    out.write(morceau)
                    if progression:
                        progression(recu, total)
            if h.hexdigest() != attendue:
                raise E("L'empreinte du fichier reçu ne correspond pas à celle publiée : "
                        "le fichier a été supprimé, ne l'utilisez pas. Réessayez plus tard.")
            if debut != b"PK\x03\x04":
                raise E("Le fichier reçu n'est pas une archive zip valide : il a été supprimé.")
            os.replace(partiel, final)
        finally:
            if os.path.exists(partiel):
                try:
                    os.remove(partiel)
                except OSError:
                    pass
        return final
    except E:
        raise
    except OSError as e:
        raise E("Téléchargement impossible (%s). Êtes-vous connecté à Internet ?" % (e.strerror or e))


# ── Fenêtre ──────────────────────────────────────────────────────────────────────────
DIAPOS = [
    ("boite-menu-pdf", "Tout est au clic droit dans Dolphin : ouvrir l'éditeur, reconnaître le texte, convertir, "
                       "chiffrer, générer une empreinte…"),
    ("boite-ia", "Un éditeur encore plus complet : l'assistant IA local résume vos documents, relit un scan et "
                 "traduit, sans rien envoyer sur Internet."),
    ("boite-menu-image", "Images : conversions (PNG, JPG, WEBP, GIF, ICO), redimensionnement, planche contact, "
                         "directement depuis le clic droit."),
    ("boite-cd", "Extraction et gravure de CD audio, avec les titres et la pochette trouvés automatiquement."),
    ("boite-installeur", "Vous choisissez les fonctions à installer, et vous pouvez en ajouter ou en retirer plus tard."),
]
ATOUTS = [
    ("🧠", "<b>Un éditeur encore plus complet</b> : le même éditeur, avec en plus l'assistant IA local "
           "(résumé, relecture d'un scan, traduction, masquage assisté)."),
    ("🖱️", "<b>Tout au clic droit</b> : convertir, fusionner, reconnaître le texte, sans ouvrir de programme."),
    ("🎬", "<b>Images, vidéo, audio</b> : conversions, extraction et gravure de CD."),
    ("🧩", "<b>À la carte</b> : vous choisissez les fonctions à ajouter ou à retirer."),
    ("🔁", "<b>Vos réglages repris</b> : langue, signatures et profils de formulaires, rien à refaire."),
]


def _image(nom):
    import i18n
    ici = os.path.join(os.path.dirname(os.path.abspath(__file__)), "boite_outils")
    for lg in (i18n.langue(), "fr"):
        chemin = os.path.join(ici, "%s-%s.jpg" % (nom, lg))
        if os.path.isfile(chemin):
            return chemin
    return ""


def fenetre(parent=None, mesures=None):
    """Construit la fenêtre de présentation (sans l'afficher)."""
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QPixmap
    from PyQt6.QtWidgets import (QDialog, QFrame, QHBoxLayout, QLabel, QPushButton, QToolButton, QVBoxLayout)
    from pdf_ui import set_tooltip

    d = QDialog(parent)
    d.setWindowTitle("Boîte à outils Dolphin")
    v = QVBoxLayout(d)
    v.setContentsMargins(20, 16, 20, 14)
    v.setSpacing(10)

    entete = QHBoxLayout()
    logo = QLabel()
    icone = os.path.join(os.path.dirname(os.path.abspath(__file__)), "installer-icon.png")
    logo.setPixmap(QPixmap(icone).scaled(60, 60, Qt.AspectRatioMode.KeepAspectRatio,
                                         Qt.TransformationMode.SmoothTransformation))
    entete.addWidget(logo, 0, Qt.AlignmentFlag.AlignTop)
    titres = QVBoxLayout()
    titres.setSpacing(2)
    titre = QLabel("Boîte à outils Dolphin")
    titre.setStyleSheet("font-size: 19px; font-weight: bold;")
    accroche = QLabel("Vous êtes sous KDE Plasma : retrouvez cet éditeur intégré au clic droit de Dolphin, "
                      "avec beaucoup plus. Gratuit et libre, comme l'éditeur.")
    accroche.setWordWrap(True)
    titres.addWidget(titre)
    titres.addWidget(accroche)
    entete.addLayout(titres, 1)
    v.addLayout(entete)

    # carrousel
    carte = QFrame()
    carte.setFrameShape(QFrame.Shape.StyledPanel)
    cv = QVBoxLayout(carte)
    ligne = QHBoxLayout()
    gauche, droite = QToolButton(), QToolButton()
    gauche.setText("‹")
    droite.setText("›")
    for b, tip in ((gauche, "Image précédente."), (droite, "Image suivante.")):
        b.setFixedSize(36, 36)
        b.setStyleSheet("font-size: 20px;")
        set_tooltip(b, tip)
    image = QLabel()
    image.setAlignment(Qt.AlignmentFlag.AlignCenter)
    image.setFixedSize(530, 292)          # taille fixe : la légende ne peut jamais chevaucher l'image
    legende = QLabel()
    legende.setWordWrap(True)
    legende.setAlignment(Qt.AlignmentFlag.AlignCenter)
    legende.setStyleSheet("font-style: italic;")
    legende.setMinimumHeight(40)
    points = QLabel()
    points.setAlignment(Qt.AlignmentFlag.AlignCenter)
    points.setStyleSheet("color: #2e8b57; font-size: 13px;")
    ligne.addWidget(gauche)
    ligne.addWidget(image, 1)
    ligne.addWidget(droite)
    cv.addLayout(ligne)
    cv.addWidget(legende)
    cv.addWidget(points)
    v.addWidget(carte)
    d.diapo = 0

    def montrer(i):
        d.diapo = i % len(DIAPOS)
        nom, texte = DIAPOS[d.diapo]
        pix = QPixmap(_image(nom))
        if not pix.isNull():
            pix = pix.scaled(530, 292, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        image.setPixmap(pix)
        legende.setText(texte)
        points.setText("  ".join("●" if k == d.diapo else "○" for k in range(len(DIAPOS))))
    gauche.clicked.connect(lambda: montrer(d.diapo - 1))
    droite.clicked.connect(lambda: montrer(d.diapo + 1))
    d.montrer = montrer
    montrer(0)

    for icone_txt, texte in ATOUTS:
        r = QHBoxLayout()
        a = QLabel(icone_txt)
        a.setFixedWidth(26)
        b = QLabel(texte)
        b.setWordWrap(True)
        r.addWidget(a, 0, Qt.AlignmentFlag.AlignTop)
        r.addWidget(b, 1)
        v.addLayout(r)

    # assistant IA : cet ordinateur convient-il ?
    convient, raison = bilan_ia(mesures)
    ia = QLabel()
    ia.setWordWrap(True)
    exigences = ("Assistant IA (facultatif) : 8 Go de mémoire vive, une carte graphique avec 10 Go de mémoire vidéo "
                 "et 30 Go libres sur le disque.")
    if convient:
        ia.setText("✅ <b>Votre ordinateur convient à l'assistant IA.</b><br>" + exigences)
        ia.setStyleSheet("background: #e9f6ee; border: 1px solid #9fd3b3; border-radius: 6px; padding: 8px; color: #1f2a33;")
    else:
        ia.setText("ℹ️ <b>Votre ordinateur ne permet pas l'assistant IA :</b> %s. "
                   "Tous les autres outils fonctionnent et valent le coup.<br>%s" % (raison, exigences))
        ia.setStyleSheet("background: #fff6e0; border: 1px solid #e9c46a; border-radius: 6px; padding: 8px; color: #1f2a33;")
    d.convient_ia = convient
    v.addWidget(ia)

    boutons = QHBoxLayout()
    boutons.addStretch()
    rester = QPushButton("Rester sur l'éditeur seul")
    set_tooltip(rester, "Ferme cette fenêtre. Vous la retrouverez dans « À propos » si vous changez d'avis.")
    page = QPushButton("Voir la page du projet")
    set_tooltip(page, "Ouvre la page de la Boîte à outils Dolphin sur GitHub (présentation, captures, mode d'emploi).")
    telech = QPushButton("Télécharger la Boîte à outils")
    telech.setObjectName("primary")
    telech.setDefault(True)
    set_tooltip(telech, "Télécharge la dernière version et vérifie son empreinte. Rien n'est installé : vous "
                        "décompressez le fichier puis lancez l'installation vous-même.")
    boutons.addWidget(rester)
    boutons.addWidget(page)
    boutons.addWidget(telech)
    v.addLayout(boutons)
    d.boutons = {"rester": rester, "page": page, "telecharger": telech}

    def ouvrir_page():
        from PyQt6.QtCore import QUrl
        from PyQt6.QtGui import QDesktopServices
        QDesktopServices.openUrl(QUrl(url_page()))
    rester.clicked.connect(d.reject)
    page.clicked.connect(ouvrir_page)
    telech.clicked.connect(lambda: _telecharger_ui(d))
    d.setMinimumWidth(720)
    d.setMinimumHeight(d.sizeHint().height())        # jamais de texte qui chevauche l'image
    d.resize(720, d.sizeHint().height())
    return d


def _telecharger_ui(parent):
    """Demande le dossier, télécharge le zip vérifié en arrière-plan, puis explique comment installer."""
    import threading
    from PyQt6.QtCore import QTimer, QUrl
    from PyQt6.QtGui import QDesktopServices
    from PyQt6.QtWidgets import QFileDialog, QMessageBox, QProgressDialog
    dossier = QFileDialog.getExistingDirectory(parent, "Où enregistrer la Boîte à outils Dolphin ?",
                                               miseajour.dossier_telechargements())
    if not dossier:
        return
    etat = {"recu": 0, "total": 0, "fin": False, "chemin": "", "erreur": "", "annule": False}

    def progression(recu, total):
        etat["recu"], etat["total"] = recu, total

    def travail():
        try:
            etat["chemin"] = telecharger(dossier, progression, lambda: etat["annule"])
        except miseajour.ErreurTelechargement as e:
            etat["erreur"] = str(e)
        except Exception as e:                                # noqa: BLE001
            etat["erreur"] = "Téléchargement impossible (%s)." % e
        etat["fin"] = True

    dlg = QProgressDialog("Téléchargement de la Boîte à outils Dolphin…", "Annuler", 0, 100, parent)
    dlg.setWindowTitle("Boîte à outils Dolphin")
    dlg.setMinimumDuration(0)
    dlg.setAutoClose(False)
    dlg.setAutoReset(False)
    dlg.setValue(0)
    dlg.canceled.connect(lambda: etat.__setitem__("annule", True))

    def suivre():
        if not etat["fin"]:
            if etat["total"] > 0:
                dlg.setValue(min(99, int(100 * etat["recu"] / etat["total"])))
            else:
                dlg.setRange(0, 0)
            QTimer.singleShot(200, suivre)
            return
        dlg.close()
        if etat["erreur"]:
            if not etat["annule"]:
                QMessageBox.warning(parent, "Boîte à outils Dolphin", etat["erreur"])
            return
        box = QMessageBox(parent)
        box.setWindowTitle("Boîte à outils Dolphin")
        box.setIcon(QMessageBox.Icon.Information)
        box.setText("La Boîte à outils Dolphin est téléchargée et vérifiée :\n%s\n\n"
                    "Pour l'installer : faites un clic droit sur le fichier puis « Extraire », ouvrez le dossier "
                    "obtenu et lancez « install.sh » (double-clic, puis « Exécuter »). Des fenêtres vous guident ; "
                    "le mode d'emploi fourni explique chaque étape." % etat["chemin"])
        ouvrir = box.addButton("Ouvrir le dossier", QMessageBox.ButtonRole.ActionRole)
        box.addButton("Fermer", QMessageBox.ButtonRole.RejectRole)
        box.exec()
        if box.clickedButton() is ouvrir:
            QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.dirname(etat["chemin"])))
        parent.accept()

    threading.Thread(target=travail, daemon=True).start()
    QTimer.singleShot(200, suivre)


def proposer(parent=None):
    """Affiche la fenêtre (depuis « À propos » ou au deuxième lancement)."""
    noter_montree()
    d = fenetre(parent)
    d.exec()


def au_demarrage(parent=None):
    """À appeler une fois par lancement de l'éditeur : compte les lancements et propose au bon moment."""
    if not composants.dossier_appimage() and os.environ.get("DOLPHIN_COMPOSANTS") != "1":
        return                                                # seulement dans l'AppImage
    try:
        n = noter_lancement()
        if a_proposer(n):
            proposer(parent)
    except Exception:                                         # noqa: BLE001 — jamais bloquant
        pass
