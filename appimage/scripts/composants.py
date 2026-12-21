#!/usr/bin/env python3
"""Éditeur de PDF avancé (AppImage) : composants du système à ajouter pour profiter de toutes les fonctions.

Certains éléments sont trop volumineux pour l'AppImage (LibreOffice, par exemple) ou dépendent du système (scanner,
impression). Au démarrage, on regarde ce qui MANQUE réellement sur l'ordinateur ; s'il manque quelque chose, une fenêtre
l'explique et propose de l'installer avec le gestionnaire de paquets de la distribution (mot de passe administrateur
demandé par le système, via pkexec). Si tout est déjà là, rien ne s'affiche.

Tout le code « système » est ici et reste simple à relire : les noms de paquets viennent d'une table fixe, jamais de
l'utilisateur, et la commande d'installation est lancée sans passer par un interpréteur de commandes.
"""
import os
import re
import shutil
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)

# Langues d'OCR proposées en plus du français et de l'anglais (incluses dans l'AppImage).
LANGUES_OCR = ("deu", "spa", "ita", "por", "nld")
NOMS_LANGUES = {"deu": "allemand", "spa": "espagnol", "ita": "italien", "por": "portugais", "nld": "néerlandais"}

# Dossiers où les distributions rangent les données de Tesseract.
DOSSIERS_TESSDATA = ("/usr/share/tesseract-ocr/5/tessdata", "/usr/share/tesseract-ocr/4.00/tessdata",
                     "/usr/share/tessdata", "/usr/share/tesseract/tessdata", "/usr/share/tesseract-ocr/tessdata")


# ── Environnement ─────────────────────────────────────────────────────────────

def dossier_appimage():
    """Dossier de l'AppImage décompressée en mémoire, ou None si l'éditeur ne tourne pas dans une AppImage."""
    d = os.environ.get("APPDIR_EDITEUR", "")
    return d if d and os.path.isdir(d) else None


def _hors_appimage(valeur):
    """Retire d'une liste de dossiers (séparés par « : ») ceux qui appartiennent à l'AppImage."""
    d = dossier_appimage()
    if not valeur or not d:
        return valeur or ""
    return ":".join(x for x in valeur.split(":") if x and not os.path.realpath(x).startswith(d + os.sep))


def env_systeme():
    """Environnement pour lancer un outil DU SYSTÈME : sans les bibliothèques ni les variables de l'AppImage."""
    env = dict(os.environ)
    if dossier_appimage():
        env["PATH"] = _hors_appimage(env.get("PATH", "")) or "/usr/local/bin:/usr/bin:/bin"
        ld = _hors_appimage(env.get("LD_LIBRARY_PATH", ""))
        if ld: env["LD_LIBRARY_PATH"] = ld
        else: env.pop("LD_LIBRARY_PATH", None)
        for k in ("PYTHONHOME", "PYTHONPATH", "QT_PLUGIN_PATH", "TESSDATA_PREFIX", "GS_LIB", "GS_OPTIONS", "MAGICK_CONFIGURE_PATH",
                  "MAGICK_CODER_MODULE_PATH", "MAGICK_FILTER_MODULE_PATH"):
            env.pop(k, None)
    return env


def _chemin_systeme():
    return env_systeme().get("PATH", "")


def commande_systeme(nom):
    """Chemin d'un programme installé sur le système (pas celui de l'AppImage), ou None."""
    return shutil.which(nom, path=_chemin_systeme())


def isoler_programmes_du_systeme():
    """Les programmes du SYSTÈME lancés par l'éditeur (scanner, impression, xdg-open, pkexec…) ne doivent pas charger les
    bibliothèques de l'AppImage. On règle cela une fois pour toutes : si le programme lancé n'est pas dans l'AppImage et
    qu'aucun environnement n'est imposé, il reçoit l'environnement du système."""
    import subprocess
    d = dossier_appimage()
    if not d or getattr(subprocess.Popen, "_isole", False):
        return
    original = subprocess.Popen.__init__

    def init(self, args, *a, **k):
        try:
            if k.get("env") is None:
                prog = args if isinstance(args, (str, bytes, os.PathLike)) and not k.get("shell") else (args[0] if args else "")
                prog = os.fsdecode(prog) if prog else ""
                if not k.get("shell") and prog:
                    chemin = prog if os.path.sep in prog else shutil.which(prog)
                    if chemin and not os.path.realpath(chemin).startswith(d + os.sep):
                        k["env"] = env_systeme()
        except Exception:
            pass
        original(self, args, *a, **k)
    subprocess.Popen.__init__ = init
    subprocess.Popen._isole = True


# ── Distribution ──────────────────────────────────────────────────────────────

def lire_os_release(chemin="/etc/os-release"):
    infos = {}
    try:
        with open(chemin, encoding="utf-8") as f:
            for ligne in f:
                m = re.match(r'^([A-Z_]+)=(.*)$', ligne.strip())
                if m:
                    infos[m.group(1)] = m.group(2).strip().strip('"')
    except OSError:
        pass
    return infos


# Gestionnaires avec lesquels l'éditeur installe lui-même les composants ; sur les systèmes en lecture seule (rpm-ostree,
# transactional-update), il affiche seulement la commande à copier, car il faut redémarrer pour en profiter.
INSTALLATION_AUTO = ("dnf", "urpmi", "zypper", "pacman", "apt")
LECTURE_SEULE = ("rpm-ostree", "transactional-update")


def detecter_distribution(chemin="/etc/os-release", ostree="/run/ostree-booted",
                          transactionnel="/usr/sbin/transactional-update"):
    """(famille, gestionnaire, nom affichable). Mêmes règles que l'installeur de la Boîte à outils Dolphin."""
    infos = lire_os_release(chemin)
    ident, like = infos.get("ID", ""), infos.get("ID_LIKE", "")
    nom = infos.get("PRETTY_NAME") or infos.get("NAME") or ident or "?"
    mots = f" {ident} {like} ".lower()
    if " mageia " in mots:
        famille, gestionnaire = "mageia", "urpmi"          # outil de référence de Mageia (urpmi et dnf ne partagent pas leur historique)
    elif " fedora " in mots or " rhel " in mots:
        famille, gestionnaire = "fedora", "dnf"
    elif " suse " in mots or " opensuse " in mots or ident.lower().startswith("opensuse") or ident.lower() == "sles":
        famille, gestionnaire = "suse", "zypper"
        # Éditions à système en lecture seule (MicroOS, Aeon, Kalpa) : paquets ajoutés par transactional-update.
        if any(x in mots for x in ("microos", "aeon", "kalpa")) or os.path.exists(transactionnel):
            gestionnaire = "transactional-update"
    elif " arch " in mots or " manjaro " in mots or ident.lower() in ("arch", "manjaro", "endeavouros"):
        famille, gestionnaire = "arch", "pacman"
    elif " debian " in mots or " ubuntu " in mots:
        famille, gestionnaire = "debian", "apt"
    else:
        return "inconnue", "", nom
    # Système immuable (Silverblue, Kinoite…) : paquets ajoutés par rpm-ostree ; ailleurs, pas de commande connue.
    if os.path.exists(ostree):
        if famille != "fedora":
            return "inconnue", "", nom
        gestionnaire = "rpm-ostree"
    return famille, gestionnaire, nom


# ── Ce qui peut manquer ───────────────────────────────────────────────────────

def langues_ocr_presentes(dossiers=None):
    """Codes des langues de Tesseract disponibles sur le SYSTÈME (hors AppImage)."""
    trouvees = set()
    for d in (dossiers if dossiers is not None else DOSSIERS_TESSDATA):
        if os.path.isdir(d):
            for n in os.listdir(d):
                if n.endswith(".traineddata"):
                    trouvees.add(n[:-len(".traineddata")])
    return trouvees


def _paquets(famille, noms_fedora):
    """Traduit des noms de paquets Fedora vers ceux de la famille (table du fichier install.sh de la Boîte à outils)."""
    if famille == "debian":
        table = {"libreoffice-writer": "libreoffice-writer", "libreoffice-draw": "libreoffice-draw",
                 "sane-backends": "sane-utils", "cups": "cups"}
        return [table.get(n, re.sub(r"^tesseract-langpack-", "tesseract-ocr-", n).replace("_", "-")) for n in noms_fedora]
    if famille == "mageia":
        return [re.sub(r"^tesseract-langpack-", "tesseract-", n) for n in noms_fedora]
    if famille == "suse":
        # openSUSE Leap 16 : tesseract-ocr-traineddata-<code> (code tesseract, trait bas conservé) ; liste vérifiée sur Leap 16.1
        return [re.sub(r"^tesseract-langpack-", "tesseract-ocr-traineddata-", n) for n in noms_fedora]
    if famille == "arch":
        table = {"libreoffice-writer": "libreoffice-fresh", "libreoffice-draw": "libreoffice-fresh", "sane-backends": "sane"}
        sortie = []
        for n in noms_fedora:
            n = table.get(n, re.sub(r"^tesseract-langpack-", "tesseract-data-", n))
            if n not in sortie:            # LibreOffice est un seul paquet sur Arch
                sortie.append(n)
        return sortie
    return list(noms_fedora)


def composants_manquants(famille, dossiers_tessdata=None, presents=None, langues=None):
    """Liste de dictionnaires {id, nom, role, paquets} pour ce qui manque sur le système.

    `presents` (tests) : ensemble de noms de programmes considérés comme installés.
    `langues` : codes d'OCR voulus (par défaut le lot européen d'origine) ; le français et l'anglais sont dans l'AppImage."""
    def a(nom):
        return (nom in presents) if presents is not None else commande_systeme(nom) is not None

    manquants = []
    def office_present():
        if presents is not None:
            return "soffice" in presents
        if a("libreoffice") or a("soffice"):
            return True
        import office                                  # site officiel (/opt), Snap, Flatpak…
        return office.libreoffice_present(path=_chemin_systeme())
    if not office_present():
        manquants.append({"id": "office", "nom": "LibreOffice",
                          "role": "import de documents (docx, odt, txt…) et conversion en ODT",
                          "paquets": _paquets(famille, ["libreoffice-writer", "libreoffice-draw"])})
    if not a("scanimage"):
        manquants.append({"id": "sane", "nom": "SANE",
                          "role": "numérisation avec un scanner",
                          "paquets": _paquets(famille, ["sane-backends"])})
    if not (a("lpstat") and a("lp")):
        manquants.append({"id": "cups", "nom": "CUPS",
                          "role": "impression",
                          "paquets": _paquets(famille, ["cups"])})
    import ocr_langues
    presentes = langues_ocr_presentes(dossiers_tessdata) | set(ocr_langues.INTEGREES)
    voulues = LANGUES_OCR if langues is None else langues
    absentes = [c for c in voulues if c not in presentes]
    if absentes:
        manquants.append({"id": "ocr", "nom": "Langues d'OCR supplémentaires",
                          "role": "reconnaissance de texte en " + ", ".join(ocr_langues.nom(c) for c in absentes),
                          "paquets": _paquets(famille, [f"tesseract-langpack-{c}" for c in absentes])})
    return manquants


SCRIPT_APT = 'DEBIAN_FRONTEND=noninteractive; export DEBIAN_FRONTEND; apt-get update; exec apt-get install -y "$@"'


def _pkexec():
    return shutil.which("pkexec", path=_chemin_systeme()) or ("/usr/bin/pkexec" if os.path.exists("/usr/bin/pkexec") else None)


def commande_installation(gestionnaire, paquets, mode="pkexec"):
    """Liste d'arguments pour installer `paquets`, ou None si impossible.

    mode : « pkexec » (autorisation demandée par le système, notre programme ne voit jamais le mot de passe),
           « sudo » ou « su » (mot de passe saisi dans l'éditeur et transmis par l'entrée standard, jamais en argument).
    Les noms de paquets viennent d'une table fixe et ne passent jamais par un interpréteur de commandes."""
    if not paquets:
        return None
    if gestionnaire == "apt":
        # Le script est une constante ; les paquets sont passés en paramètres ($@), jamais collés dans le texte.
        base = ["/bin/sh", "-c", SCRIPT_APT, "sh"] + list(paquets)
    elif gestionnaire == "dnf":
        base = ["dnf", "install", "-y"] + list(paquets)
    elif gestionnaire == "urpmi":
        base = ["urpmi", "--auto"] + list(paquets)
    elif gestionnaire == "zypper":
        base = ["zypper", "--non-interactive", "install", "--"] + list(paquets)
    elif gestionnaire == "pacman":
        base = ["pacman", "-S", "--needed", "--noconfirm", "--"] + list(paquets)
    else:
        return None
    return _envelopper(base, mode)


def _envelopper(base, mode):
    """Ajoute devant `base` ce qu'il faut pour l'exécuter en administrateur selon le mode."""
    if mode == "pkexec":
        px = _pkexec()
        return [px] + base if px else None
    if mode == "sudo":
        return ["sudo", "-S", "-p", ""] + base
    if mode == "su":
        return [sys.executable, os.path.join(ICI, "su_run.py")] + base
    return None


def verifier_mot_de_passe(mot_de_passe, famille):
    """Essaie le mot de passe avec sudo puis su (su d'abord sur Mageia). Renvoie « sudo », « su » ou None."""
    import subprocess
    env = env_systeme()
    ordre = ("su", "sudo") if famille == "mageia" else ("sudo", "su")
    for m in ordre:
        try:
            if m == "sudo":
                if not commande_systeme("sudo"):
                    continue
                r = subprocess.run(["sudo", "-S", "-p", "", "-v"], input=mot_de_passe + "\n", text=True,
                                   capture_output=True, timeout=25, env=env)
            else:
                r = subprocess.run([sys.executable, os.path.join(ICI, "su_run.py"), "true"], input=mot_de_passe + "\n",
                                   text=True, capture_output=True, timeout=30)
            if r.returncode == 0:
                return m
        except (subprocess.TimeoutExpired, OSError):
            continue
    return None


def texte_commande(gestionnaire, paquets):
    """Commande à copier-coller dans un terminal, pour installer soi-même les composants."""
    if gestionnaire == "rpm-ostree":
        return "rpm-ostree install " + " ".join(paquets)
    if gestionnaire == "transactional-update":
        return "sudo transactional-update pkg install " + " ".join(paquets)
    if gestionnaire == "apt":
        return "sudo apt-get update && sudo apt-get install -y " + " ".join(paquets)
    if gestionnaire == "zypper":
        return "sudo zypper install " + " ".join(paquets)
    if gestionnaire == "pacman":
        return "sudo pacman -S --needed " + " ".join(paquets)
    if gestionnaire == "urpmi":
        return 'su -c "urpmi ' + " ".join(paquets) + '"'
    return "sudo dnf install -y " + " ".join(paquets)


# ── Tesseract : langues du système + langues de l'AppImage ────────────────────

def fusionner_tessdata():
    """Prépare un dossier qui réunit les langues de l'AppImage et celles installées sur le système, et pointe Tesseract
    dessus. Les liens sont refaits à chaque démarrage (quelques fichiers, instantané)."""
    d = dossier_appimage()
    if not d:
        return None
    base = os.path.join(d, "usr", "share", "tessdata")
    cache = os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache")
    cible = os.path.join(cache, "editeur-pdf-avance", "tessdata")
    try:
        os.makedirs(cible, exist_ok=True)
        for n in os.listdir(cible):                       # dossier à nous : on repart d'un état propre
            p = os.path.join(cible, n)
            if os.path.islink(p):
                os.unlink(p)
        for source in (base,) + tuple(x for x in DOSSIERS_TESSDATA if os.path.isdir(x)):
            for n in os.listdir(source):
                if n.endswith((".traineddata", ".ttf")) or n in ("configs", "tessconfigs"):
                    lien = os.path.join(cible, n)
                    if not os.path.lexists(lien):
                        os.symlink(os.path.join(source, n), lien)
        os.environ["TESSDATA_PREFIX"] = cible
        return cible
    except OSError:
        return None


# ── Fenêtres ──────────────────────────────────────────────────────────────────

def _t(texte):
    try:
        from i18n import tr
        return tr(texte)
    except Exception:
        return texte


def griser(widget, opacite=0.45):
    """Rend nettement visible qu'une case ou un texte n'est pas utilisable (le gris de Qt est trop discret sur fond clair)."""
    from PyQt6.QtWidgets import QGraphicsOpacityEffect
    effet = QGraphicsOpacityEffect(widget)
    effet.setOpacity(opacite)
    widget.setGraphicsEffect(effet)


def _exec(d):
    """Affiche une fenêtre au premier plan (KDE laisse sinon derrière une fenêtre sans parent) puis l'exécute."""
    d.show()
    d.raise_()
    d.activateWindow()
    return d.exec()


def _fenetre(titre, html, boutons, parent=None):
    from PyQt6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QDialogButtonBox
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QIcon, QPixmap
    d = QDialog(parent)
    d.setWindowTitle(titre)
    d.setMinimumWidth(560)
    pix = QPixmap()
    for nom in ("pdf-editor-icon.png", "installer-icon.png"):
        p = os.path.join(ICI, nom)
        if os.path.isfile(p):
            d.setWindowIcon(QIcon(p))
            pix = QPixmap(p)
            break
    haut = QVBoxLayout(d)
    ligne = QHBoxLayout()
    logo = QLabel()
    if not pix.isNull():
        logo.setPixmap(pix.scaled(48, 48, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
    logo.setAlignment(Qt.AlignmentFlag.AlignTop)
    ligne.addWidget(logo)
    texte = QLabel(html)
    texte.setWordWrap(True)
    texte.setTextFormat(Qt.TextFormat.RichText)
    texte.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    ligne.addWidget(texte, 1)
    haut.addLayout(ligne)
    bb = QDialogButtonBox()
    haut.addWidget(bb)
    return d, bb, haut


def installer(manquants, gestionnaire, parent=None, mode="pkexec", mot_de_passe=None):
    """Lance l'installation avec une fenêtre de suivi. Renvoie (réussi, texte du journal)."""
    paquets = [p for m in manquants for p in m["paquets"]]
    return executer(commande_installation(gestionnaire, paquets, mode), mode, mot_de_passe, parent,
                    _t("Installation en cours"),
                    _t("Installation des composants… Merci de patienter ; si le système demande votre mot de passe, saisissez-le dans sa fenêtre."))


def executer(cmd, mode, mot_de_passe, parent, titre, intro, garder_ouvert=False):
    """Exécute une commande d'administration avec une fenêtre de suivi (journal en direct). Renvoie (réussi, journal)."""
    from PyQt6.QtCore import QProcess, QProcessEnvironment
    from PyQt6.QtWidgets import QDialog, QVBoxLayout, QProgressBar, QPlainTextEdit, QLabel, QDialogButtonBox
    if cmd is None:
        return False, _t("pkexec est introuvable : installation automatique impossible.")
    d = QDialog(parent)
    d.setWindowTitle(titre)
    d.setMinimumSize(560, 360)
    v = QVBoxLayout(d)
    lab = QLabel(intro)
    lab.setWordWrap(True)
    v.addWidget(lab)
    barre = QProgressBar()
    barre.setRange(0, 0)
    v.addWidget(barre)
    journal = QPlainTextEdit()
    journal.setReadOnly(True)
    v.addWidget(journal, 1)
    bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
    copier = bb.addButton(_t("Copier le journal"), QDialogButtonBox.ButtonRole.ActionRole)
    copier.setToolTip(_t("Copie le journal dans le presse-papiers"))
    copier.clicked.connect(lambda: __import__("PyQt6.QtWidgets", fromlist=["QApplication"]).QApplication.clipboard().setText(journal.toPlainText()))
    bb.button(QDialogButtonBox.StandardButton.Close).setText(_t("Fermer"))
    bb.button(QDialogButtonBox.StandardButton.Close).setEnabled(False)
    bb.rejected.connect(d.reject)
    v.addWidget(bb)
    p = QProcess(d)
    env = QProcessEnvironment()
    for k, val in (os.environ if mode == "su" else env_systeme()).items():   # su_run.py (Python de l'AppImage) nettoie lui-même
        env.insert(k, val)
    p.setProcessEnvironment(env)
    p.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
    resultat = {"code": None}

    def lire():
        t = bytes(p.readAllStandardOutput()).decode("utf-8", "replace")
        if t:
            journal.appendPlainText(t.rstrip())

    def fini(code, _statut):
        lire()
        resultat["code"] = code
        barre.setRange(0, 1)
        barre.setValue(1 if code == 0 else 0)
        bb.button(QDialogButtonBox.StandardButton.Close).setEnabled(True)
        if code == 0 and not garder_ouvert:
            d.accept()

    p.readyReadStandardOutput.connect(lire)
    p.finished.connect(fini)
    p.errorOccurred.connect(lambda _e: fini(-1, None) if resultat["code"] is None and p.state() == QProcess.ProcessState.NotRunning else None)
    p.start(cmd[0], cmd[1:])
    if mot_de_passe is not None:
        p.write((mot_de_passe + "\n").encode())
        p.closeWriteChannel()
    _exec(d)
    if p.state() != QProcess.ProcessState.NotRunning:
        p.kill()
        p.waitForFinished(2000)
    return resultat["code"] == 0, journal.toPlainText()


def conseil_pkexec(famille):
    """Commande qui installe pkexec (famille Debian/Ubuntu sans pkexec), sinon chaîne vide. Même conseil que l'installeur."""
    import subprocess
    if famille != "debian" or _pkexec() or os.geteuid() == 0:
        return ""
    try:
        r = subprocess.run(["apt-cache", "show", "pkexec"], capture_output=True, timeout=20)
        return "sudo apt install pkexec" if r.returncode == 0 else "sudo apt install policykit-1"
    except (OSError, subprocess.TimeoutExpired):
        return "sudo apt install pkexec"


def _cadre_pkexec(commande):
    """Cadre jaune : pkexec est absent, voici la commande pour l'installer (ou continuer avec le mot de passe ci-dessous)."""
    from PyQt6.QtWidgets import QFrame, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QApplication
    cadre = QFrame()
    cadre.setObjectName("cadrepk")
    cadre.setStyleSheet("QFrame#cadrepk{background:#fff4b8;border:2px solid #d9a400;border-radius:10px}"
                        "QFrame#cadrepk QLabel{background:transparent;color:#000000}")
    v = QVBoxLayout(cadre)
    v.setContentsMargins(14, 10, 14, 10)
    v.setSpacing(6)
    t = QLabel("<b>\u26a0 " + _t("Composant d'autorisation absent") + "</b>")
    v.addWidget(t)
    l = QLabel(_t("Sur ce système, le composant « pkexec » n'est pas installé. C'est lui qui permet d'ouvrir la fenêtre d'autorisation du système, sans que l'éditeur ne voie votre mot de passe. Sous Debian, il s'installe en ligne de commande : ouvrez un terminal, tapez la commande ci-dessous, puis relancez l'éditeur.")
               )
    l.setWordWrap(True); v.addWidget(l)
    h = QHBoxLayout()
    code = QLineEdit(commande)
    code.setReadOnly(True)
    code.setStyleSheet("QLineEdit{background:#ffffff;color:#000000;border:1px solid #888;border-radius:6px;padding:6px;font-family:monospace}")
    h.addWidget(code, 1)
    b = QPushButton(_t("Copier"))
    b.setToolTip(_t("Copie la commande dans le presse-papiers"))
    b.clicked.connect(lambda: (QApplication.clipboard().setText(commande), b.setText(_t("Copié ✓"))))
    h.addWidget(b)
    v.addLayout(h)
    g = QLabel("<b>" + _t("Vous pouvez aussi continuer sans l'installer : saisissez le mot de passe ci-dessous.") + "</b>")
    g.setWordWrap(True)
    v.addWidget(g)
    r = QLabel(_t("Dans ce cas, l'éditeur reçoit lui-même votre mot de passe. Il n'est ni enregistré ni envoyé ailleurs : il reste en mémoire le temps de l'installation, puis il est effacé. Le risque est donc faible, mais la fenêtre du système reste la solution la plus propre."))
    r.setWordWrap(True)
    v.addWidget(r)
    return cadre


def demander_mot_de_passe(famille, refuse=False, parent=None):
    """Fenêtre de saisie du mot de passe administrateur (repli quand pkexec est absent). Renvoie le texte ou None."""
    from PyQt6.QtWidgets import QDialogButtonBox, QLineEdit
    conseil = conseil_pkexec(famille)
    intro = ("Saisissez le mot de passe administrateur : celui de root, ou le vôtre si sudo est configuré. Il n’est utilisé que pour cette installation, jamais enregistré."
             if conseil else
             "Votre système n’a pas de fenêtre d’autorisation (pkexec). Saisissez le mot de passe administrateur : celui de root, ou le vôtre si sudo est configuré. Il n’est utilisé que pour cette installation, jamais enregistré.")
    html = (f"<p><b>{_t('Mot de passe administrateur')}</b></p><p>{_t(intro)}</p>")
    if refuse:
        html += f"<p><b>{_t('Mot de passe refusé : essayez de nouveau.')}</b></p>"
    d, bb, haut = _fenetre(_t("Éditeur de PDF avancé"), html, None, parent)
    champ = QLineEdit()
    champ.setEchoMode(QLineEdit.EchoMode.Password)
    champ.setToolTip(_t("Mot de passe administrateur"))
    haut.insertWidget(1, champ)
    if conseil:
        haut.insertWidget(1, _cadre_pkexec(conseil))
    B = QDialogButtonBox.StandardButton
    bb.addButton(B.Ok).setText(_t("Valider"))
    bb.addButton(B.Cancel).setText(_t("Annuler"))
    bb.button(B.Ok).clicked.connect(d.accept)
    bb.button(B.Cancel).clicked.connect(d.reject)
    bb.button(B.Ok).setDefault(True)
    champ.returnPressed.connect(d.accept)
    champ.setFocus()
    return champ.text() if _exec(d) == 1 and champ.text() else None


def obtenir_droits(famille, parent=None):
    """(mode, mot de passe) : pkexec si le système le propose, sinon saisie du mot de passe (3 essais). None si abandon."""
    if _pkexec():
        return "pkexec", None
    refuse = False
    for _ in range(3):
        mdp = demander_mot_de_passe(famille, refuse, parent)
        if mdp is None:
            return None
        mode = verifier_mot_de_passe(mdp, famille)
        if mode:
            return mode, mdp
        refuse = True
    return None


# ── Ce que l'éditeur a ajouté, et sa désinstallation ──────────────────────────

PROTEGES = ("cups", "sane-utils", "sane-backends", "sane")      # jamais retirés : d'autres logiciels s'en servent (comme l'installeur)


def dossier_donnees():
    return os.path.join(os.path.expanduser("~"), ".local", "share", "editeur-pdf-avance")


def fichier_registre():
    return os.path.join(dossier_donnees(), "composants-installes.txt")


def paquet_installe(gestionnaire, nom):
    import subprocess
    try:
        if gestionnaire == "apt":
            r = subprocess.run(["dpkg-query", "-W", "-f=${Status}", nom], capture_output=True, text=True, timeout=20)
            return r.returncode == 0 and "install ok installed" in r.stdout
        if gestionnaire == "pacman":
            return subprocess.run(["pacman", "-Q", nom], capture_output=True, timeout=20).returncode == 0
        r = subprocess.run(["rpm", "-q", nom], capture_output=True, timeout=20)
        return r.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return True            # dans le doute, on considère le paquet comme déjà là : on ne l'inscrira pas, on ne le retirera pas


def paquets_ajoutes():
    try:
        with open(fichier_registre(), encoding="utf-8") as f:
            return [l.strip() for l in f if re.fullmatch(r"[a-z0-9][a-z0-9+.\-]*", l.strip())]
    except OSError:
        return []


def enregistrer_paquets_ajoutes(gestionnaire, deja_la, demandes):
    """Après une installation : inscrit les paquets qui n'étaient PAS là avant et le sont maintenant."""
    nouveaux = [p for p in demandes if p not in deja_la and paquet_installe(gestionnaire, p)]
    if not nouveaux:
        return
    os.makedirs(dossier_donnees(), exist_ok=True)
    connus = paquets_ajoutes()
    with open(fichier_registre(), "w", encoding="utf-8") as f:
        f.write("\n".join(connus + [p for p in nouveaux if p not in connus]) + "\n")


def plan_retrait(gestionnaire, paquets):
    """(à retirer, conservés avec la raison). Aucun retrait en cascade : un paquet dont le retrait en entraînerait d'autres reste."""
    import subprocess
    a_retirer, conserves = [], []
    for p in paquets:
        if p in PROTEGES:
            conserves.append((p, "utilisé par d'autres logiciels (impression, scanner)"))
            continue
        try:
            if gestionnaire == "apt":
                r = subprocess.run(["apt-get", "-s", "remove", p], capture_output=True, text=True, timeout=60,
                                   env=dict(env_systeme(), LC_ALL="C"))
                retires = {l.split()[1].split(":")[0] for l in r.stdout.splitlines() if l.startswith("Remv ")}
                ok = r.returncode == 0 and retires <= {p}
            elif gestionnaire == "pacman":
                # -R sans -s : aucun paquet de plus ; pacman refuse déjà si un autre paquet en dépend.
                r = subprocess.run(["pacman", "-R", "--print", "--print-format", "%n", p], capture_output=True, text=True,
                                   timeout=60, env=dict(env_systeme(), LC_ALL="C"))
                ok = r.returncode == 0 and {l.strip() for l in r.stdout.splitlines() if l.strip()} <= {p}
            else:
                ok = subprocess.run(["rpm", "-e", "--test", p], capture_output=True, timeout=60).returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            ok = False
        (a_retirer if ok else conserves).append(p if ok else (p, "d'autres logiciels en dépendent"))
    return a_retirer, conserves


def commande_retrait(gestionnaire, paquets, mode="pkexec"):
    if not paquets:
        return None
    if gestionnaire == "apt":
        base = ["apt-get", "remove", "-y", "--no-autoremove"] + list(paquets)
    elif gestionnaire in ("dnf", "urpmi", "zypper"):
        base = ["rpm", "-e"] + list(paquets)          # rpm -e : jamais de cascade
    elif gestionnaire == "pacman":
        base = ["pacman", "-R", "--noconfirm"] + list(paquets)      # sans -s : jamais de cascade
    else:
        return None
    return _envelopper(base, mode)


def toolbox_presente():
    return os.path.isdir(os.path.join(os.path.expanduser("~"), "Logiciels", "dolphin-scripts"))


def elements_editeur():
    """Ce que « Supprimer l'éditeur lui-même » retire : (raccourcis, AppImage). Les réglages restent, sauf « tout effacer »."""
    raccourcis = list(fichiers_raccourcis())
    if not toolbox_presente():                            # icône posée autrefois par l'éditeur ; à la Boîte à outils sinon
        raccourcis.append(os.path.join(os.path.expanduser("~"), ".local", "share", "icons", "pdf-editor-icon.png"))
    return [f for f in raccourcis if os.path.isfile(f) and not os.path.islink(f)], _chemin_appimage()


def retirer_editeur(raccourcis, appimage):
    """Supprime exactement ce qui est listé (jamais un dossier de documents). Renvoie le nombre d'éléments retirés."""
    n = 0
    for f in list(raccourcis) + ([appimage] if appimage else []):
        try: os.remove(f); n += 1
        except OSError: pass
    return n


def dossiers_donnees():
    """« Tout effacer » : réglages, signatures, journaux et cache. Les dossiers « dolphin-scripts » sont communs avec la
    Boîte à outils Dolphin : si elle est installée, on n'y touche pas."""
    h = os.path.expanduser("~")
    ds = [os.path.join(h, ".cache", "editeur-pdf-avance"), dossier_donnees()]
    if not toolbox_presente():
        ds += [os.path.join(h, ".config", "dolphin-scripts"), os.path.join(h, ".cache", "dolphin-scripts")]
    return [d for d in ds if os.path.isdir(d) and not os.path.islink(d)]


def effacer_donnees(dossiers, garder=()):
    """Vide les dossiers listés, sauf les fichiers de `garder` (registre des composants encore installés). Un dossier
    n'est touché que s'il est dans le dossier personnel et porte le nom d'un des nôtres."""
    import shutil as sh
    h = os.path.realpath(os.path.expanduser("~")) + os.sep
    garder = {os.path.realpath(g) for g in garder if os.path.isfile(g)}
    for d in dossiers:
        r = os.path.realpath(d)
        if not r.startswith(h) or os.path.basename(r) not in ("editeur-pdf-avance", "dolphin-scripts"):
            continue
        if not any(g.startswith(r + os.sep) for g in garder):
            sh.rmtree(r, ignore_errors=True)
            continue
        for nom in os.listdir(r):
            c = os.path.join(r, nom)
            if os.path.realpath(c) in garder:
                continue
            if os.path.isdir(c) and not os.path.islink(c):
                sh.rmtree(c, ignore_errors=True)
            else:
                try: os.remove(c)
                except OSError: pass


def desinstaller(parent=None):
    """Fenêtre « Désinstaller » : composants ajoutés et/ou éditeur lui-même."""
    from PyQt6.QtWidgets import QCheckBox, QDialogButtonBox, QMessageBox, QDialog
    famille, gestionnaire, nom = detecter_distribution()
    ajoutes = paquets_ajoutes() if gestionnaire in INSTALLATION_AUTO else []
    _raccourcis, appimage = elements_editeur()
    html = (f"<p><b>{_t('Désinstaller')}</b></p>"
            f"<p>{_t('Choisissez ce que vous voulez retirer. Vos documents ne sont jamais touchés.')}</p>")
    d, bb, haut = _fenetre(_t("Éditeur de PDF avancé"), html, None, parent)
    case_c = QCheckBox(_t("Retirer les composants ajoutés par l’éditeur"))
    if ajoutes:
        case_c.setChecked(True)
        case_c.setToolTip(", ".join(ajoutes))
        info_c = ", ".join(ajoutes)
    else:
        case_c.setEnabled(False)
        griser(case_c)
        info_c = _t("aucun composant n’a été ajouté par l’éditeur")
    from PyQt6.QtWidgets import QLabel
    lc = QLabel("<i>" + info_c + "</i>")
    lc.setWordWrap(True)
    if not ajoutes:
        griser(lc, 0.7)
    case_e = QCheckBox(_t("Supprimer l’éditeur lui-même (fichier AppImage et raccourcis)"))
    case_e.setChecked(False)          # par prudence : l'éditeur ne se supprime jamais sans que l'utilisateur l'ait coché
    case_e.setToolTip(appimage or _t("Le fichier AppImage n’a pas été retrouvé : seuls les raccourcis seront retirés."))
    paquet = os.environ.get("EDITEUR_PAQUET", "")
    if paquet in ("deb", "rpm"):
        # Installé par un paquet : c'est le gestionnaire de paquets qui le retire (les fichiers appartiennent au système).
        case_e.setText(_t("Supprimer l’éditeur lui-même"))
        case_e.setEnabled(False)
        griser(case_e)
        commande = {"deb": "sudo apt remove editeur-pdf-avance"}.get(paquet) or {
            "urpmi": 'su -c "urpme editeur-pdf-avance"', "zypper": "sudo zypper remove editeur-pdf-avance"}.get(
            gestionnaire, "sudo dnf remove editeur-pdf-avance")
        le = QLabel("<i>" + _t("L’éditeur a été installé par un paquet : désinstallez-le avec votre logithèque, ou avec la commande :")
                    + " <nobr><code>" + commande + "</code></nobr></i>")      # la commande ne se coupe jamais
    else:
        le = QLabel("<i>" + _t("Vos réglages sont conservés, pour une réinstallation plus tard.") + "</i>")
    le.setWordWrap(True)
    case_r = QCheckBox(_t("Effacer aussi mes réglages, signatures et journaux"))
    case_r.setChecked(False)
    case_r.setToolTip(_t("Pour repartir de zéro : l’éditeur oubliera vos réglages, vos signatures enregistrées et ses journaux. "
                         "C’est définitif. L’éditeur se fermera ensuite."))
    lr = QLabel("<i>" + (_t("La Boîte à outils Dolphin est installée : les réglages qu’elle partage avec l’éditeur sont conservés.")
                         if toolbox_presente() else _t("Définitif : vos documents ne sont pas concernés.")) + "</i>")
    lr.setWordWrap(True)
    if not dossiers_donnees():
        case_r.setEnabled(False)
        griser(case_r)
    for w in (case_c, lc, case_e, le, case_r, lr):
        haut.insertWidget(haut.count() - 1, w)
    B = QDialogButtonBox.StandardButton
    bb.addButton(B.Ok).setText(_t("Désinstaller"))
    bb.addButton(B.Cancel).setText(_t("Annuler"))
    bb.button(B.Ok).setToolTip(_t("Retire ce qui est coché, après une dernière confirmation"))
    bb.button(B.Cancel).setToolTip(_t("Ne rien retirer"))
    bb.button(B.Ok).clicked.connect(d.accept)
    bb.button(B.Cancel).clicked.connect(d.reject)
    if _exec(d) != QDialog.DialogCode.Accepted or not (case_c.isChecked() or case_e.isChecked() or case_r.isChecked()):
        return
    retirables, conserves = ([], [])
    if case_c.isChecked() and ajoutes:
        retirables, conserves = plan_retrait(gestionnaire, ajoutes)
    lignes = []
    if retirables: lignes.append(_t("Paquets retirés :") + " " + ", ".join(retirables))
    for p, raison in conserves: lignes.append(_t("Conservé :") + f" {p} ({_t(raison)})")
    if retirables: lignes.append(_t("Les paquets arrivés en même temps par dépendance restent en place : d’autres logiciels peuvent s’en servir."))
    if case_e.isChecked(): lignes.append(_t("L’éditeur sera supprimé ; il se fermera ensuite."))
    if case_r.isChecked(): lignes.append(_t("Vos réglages, signatures et journaux seront effacés ; l’éditeur se fermera ensuite."))
    if QMessageBox.question(parent, _t("Éditeur de PDF avancé"), _t("Confirmer ?") + "\n\n" + "\n".join(lignes)) != QMessageBox.StandardButton.Yes:
        return
    if retirables:
        droits = obtenir_droits(famille, parent)
        if droits is None:
            return
        mode, mdp = droits
        ok, _journal = executer(commande_retrait(gestionnaire, retirables, mode), mode, mdp, parent,
                                _t("Retrait en cours"), _t("Retrait des composants… Merci de patienter. Cette fenêtre reste ouverte à la fin : vous pourrez lire et copier le journal, puis la fermer."),
                                garder_ouvert=True)
        mdp = None
        if ok:
            reste = [p for p in paquets_ajoutes() if p not in retirables]
            os.makedirs(dossier_donnees(), exist_ok=True)
            with open(fichier_registre(), "w", encoding="utf-8") as f:
                f.write("\n".join(reste) + ("\n" if reste else ""))
        else:
            QMessageBox.warning(parent, _t("Éditeur de PDF avancé"), _t("Le retrait des composants n’a pas abouti. Rien d’autre n’a été retiré."))
            return
    if case_r.isChecked():
        effacer_donnees(dossiers_donnees(), garder=[fichier_registre()] if paquets_ajoutes() else [])
        retirer_favori_gnome()
        if mode_paquet():                                # raccourci du Bureau posé par l'assistant (l'AppImage a sa case)
            r = raccourci_bureau_paquet()
            if r and os.path.isfile(r) and not os.path.islink(r):
                os.remove(r)
    if case_e.isChecked():
        retirer_editeur(*elements_editeur())
        QMessageBox.information(parent, _t("Éditeur de PDF avancé"), _t("L’éditeur a été désinstallé. Il va se fermer."))
        os._exit(0)
    if case_r.isChecked():
        QMessageBox.information(parent, _t("Éditeur de PDF avancé"),
                                _t("Vos réglages ont été effacés. L’éditeur va se fermer : au prochain lancement, il repartira de zéro."))
        os._exit(0)
    QMessageBox.information(parent, _t("Éditeur de PDF avancé"), _t("Composants retirés."))


# ── Menu des applications et raccourci sur le Bureau ──────────────────────────

def _chemin_appimage():
    app = os.environ.get("APPIMAGE", "")
    ok = (app.endswith(".AppImage") and os.path.isfile(app) and os.path.basename(app).lower().startswith("editeur-pdf-avance")
          and not any(ord(c) < 32 for c in app))
    return app if ok else ""


def dossier_bureau():
    import subprocess
    try:
        r = subprocess.run(["xdg-user-dir", "DESKTOP"], capture_output=True, text=True, timeout=5, env=env_systeme())
        d = r.stdout.strip()
        if r.returncode == 0 and d and os.path.isdir(d) and d != os.path.expanduser("~"):
            return d
    except (OSError, subprocess.TimeoutExpired):
        pass
    for n in ("Bureau", "Desktop"):
        d = os.path.join(os.path.expanduser("~"), n)
        if os.path.isdir(d):
            return d
    return ""


def fichiers_raccourcis():
    h = os.path.expanduser("~")
    r = [os.path.join(h, ".local", "share", "applications", "editeur-pdf-avance.desktop"),
         os.path.join(h, ".local", "share", "icons", "editeur-pdf-avance.png")]
    b = dossier_bureau()
    if b:
        r.append(os.path.join(b, "editeur-pdf-avance.desktop"))
    return r


def contenu_desktop(appimage, icone):
    """Fichier .desktop ; le chemin de l'AppImage est mis entre guillemets (échappement de la spécification)."""
    ex = appimage.replace("\\", "\\\\").replace('"', '\\"').replace("`", "\\`").replace("$", "\\$")
    return ("[Desktop Entry]\nType=Application\nName=Éditeur de PDF avancé\nName[en]=Advanced PDF Editor\n"
            "Comment=Composer, retoucher et enregistrer des PDF\nComment[en]=Compose, edit and save PDF files\n"
            f'Exec="{ex}" %F\nIcon={icone}\nTerminal=false\nCategories=Office;Graphics;\nMimeType=application/pdf;\n'
            "StartupWMClass=editeur-pdf-avance\n")


def creer_raccourcis(appimage):
    """Menu des applications + Bureau. Renvoie la liste des fichiers créés."""
    import shutil as sh
    menu, icone, bureau = (fichiers_raccourcis() + [""])[:3]
    os.makedirs(os.path.dirname(menu), exist_ok=True)
    os.makedirs(os.path.dirname(icone), exist_ok=True)
    source = os.path.join(ICI, "pdf-editor-icon.png")
    if os.path.isfile(source):
        sh.copyfile(source, icone)
    texte = contenu_desktop(appimage, icone)
    crees = []
    for f in (menu, bureau):
        if f:
            with open(f, "w", encoding="utf-8") as fh:
                fh.write(texte)
            os.chmod(f, 0o755)                  # KDE et d'autres ne font confiance à un lanceur du Bureau que s'il est exécutable
            crees.append(f)
    return crees + [icone]


def mettre_a_jour_raccourcis():
    """Si l'AppImage a été déplacée, les lanceurs déjà créés pointent au bon endroit."""
    app = _chemin_appimage()
    menu = fichiers_raccourcis()[0]
    if not app or not os.path.isfile(menu):
        return
    try:
        if contenu_desktop(app, fichiers_raccourcis()[1]) != open(menu, encoding="utf-8").read():
            creer_raccourcis(app)
    except OSError:
        pass


# ------------------------------------------------------------------ version paquet (.deb / .rpm) : raccourci proposé
LANCEUR_PAQUET = "/usr/share/applications/editeur-pdf-avance.desktop"
FAVORI = "editeur-pdf-avance.desktop"                 # identifiant du lanceur installé par le paquet


def mode_paquet():
    """L'éditeur vient d'un paquet .deb ou .rpm (installé dans /opt par le gestionnaire de paquets)."""
    return os.environ.get("EDITEUR_PAQUET", "") in ("deb", "rpm") and os.path.isfile(LANCEUR_PAQUET)


def _gsettings(*args):
    import subprocess
    try:
        r = subprocess.run(["gsettings", *args], capture_output=True, text=True, timeout=5, env=env_systeme())
        return r.stdout.strip() if r.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def gnome_sans_icones_bureau():
    """GNOME de base n'affiche rien sur le Bureau ; Ubuntu, Zorin… ajoutent une extension qui le fait (« desktop icons », « ding »)."""
    if "gnome" not in os.environ.get("XDG_CURRENT_DESKTOP", "").lower():
        return False
    ext = _gsettings("get", "org.gnome.shell", "enabled-extensions") or ""
    return not re.search(r"desktop-icons|ding@", ext)


def raccourci_bureau_paquet():
    """Chemin du raccourci que l'éditeur (version paquet) a posé sur le Bureau, ou ""."""
    b = dossier_bureau()
    return os.path.join(b, FAVORI) if b else ""


def creer_raccourci_bureau_paquet():
    """Copie le lanceur du paquet sur le Bureau, rendu utilisable (exécutable ; « autorisé » pour GNOME). Renvoie le chemin."""
    import subprocess
    cible = raccourci_bureau_paquet()
    if not cible:
        return ""
    shutil.copyfile(LANCEUR_PAQUET, cible)
    os.chmod(cible, 0o755)                       # KDE, Cinnamon… : un lanceur du Bureau doit être exécutable
    try:
        subprocess.run(["gio", "set", cible, "metadata::trusted", "true"], capture_output=True, timeout=5, env=env_systeme())
    except (OSError, subprocess.TimeoutExpired):
        pass
    return cible


def _favoris_gnome():
    """Favoris de la barre des applications de GNOME (liste), ou None si illisible."""
    import ast
    actuel = _gsettings("get", "org.gnome.shell", "favorite-apps")
    try:
        return list(ast.literal_eval(actuel.replace("@as ", ""))) if actuel else None
    except (ValueError, SyntaxError):
        return None


def favori_gnome_present():
    """GNOME garde ses favoris même quand l'application est désinstallée : à la réinstallation, l'icône revient seule."""
    return FAVORI in (_favoris_gnome() or [])


def ajouter_favori_gnome():
    """Épingle l'éditeur dans la barre des applications de GNOME (favoris). Renvoie True si c'est fait."""
    favoris = _favoris_gnome()
    if favoris is None:
        return False
    if FAVORI in favoris:
        return True
    return _gsettings("set", "org.gnome.shell", "favorite-apps", str(favoris + [FAVORI])) is not None


def retirer_favori_gnome():
    """« Tout effacer » : retire l'éditeur des favoris de GNOME (il les y avait mis). Sans effet hors GNOME."""
    favoris = _favoris_gnome()
    if favoris and FAVORI in favoris:
        _gsettings("set", "org.gnome.shell", "favorite-apps", str([f for f in favoris if f != FAVORI]))


def proposer_raccourcis(parent=None):
    """Une seule question, au premier lancement : Oui crée le menu et le raccourci ; Non ne sera plus demandé."""
    app = _chemin_appimage()
    marque = os.path.join(dossier_donnees(), "raccourcis-refuses")
    if not app or os.path.exists(fichiers_raccourcis()[0]) or os.path.exists(marque):
        return
    from PyQt6.QtWidgets import QDialogButtonBox, QDialog
    html = (f"<p><b>{_t('Ajouter l’éditeur à votre bureau ?')}</b></p>"
            f"<p>{_t('L’éditeur apparaîtra dans le menu des applications, avec son icône, et un raccourci sera placé sur le Bureau. Rien d’autre n’est modifié, et le Désinstaller… les retire.')}</p>")
    d, bb, _ = _fenetre(_t("Éditeur de PDF avancé"), html, None, parent)
    B = QDialogButtonBox.StandardButton
    bb.addButton(B.Yes).setText(_t("Oui"))
    bb.addButton(B.No).setText(_t("Non"))
    bb.button(B.Yes).setToolTip(_t("Crée l’entrée du menu et le raccourci sur le Bureau"))
    bb.button(B.No).setToolTip(_t("Ne rien créer ; cette question ne sera plus posée"))
    bb.button(B.Yes).clicked.connect(d.accept)
    bb.button(B.No).clicked.connect(d.reject)
    bb.button(B.Yes).setDefault(True)
    try:
        if _exec(d) == QDialog.DialogCode.Accepted:
            creer_raccourcis(app)
        else:
            os.makedirs(dossier_donnees(), exist_ok=True)
            open(marque, "w").close()
    except OSError:
        pass


def traductions_qt():
    """Boutons standard de Qt (Oui, Non, Annuler, Enregistrer…) en français : sur KDE c'est le thème du système qui les traduit,
    dans l'AppImage on charge donc le fichier de traduction de Qt."""
    try:
        from i18n import langue
        if langue() != "fr":
            return False
        from PyQt6.QtCore import QTranslator, QLibraryInfo, QCoreApplication
    except Exception:
        return False
    d = dossier_appimage()
    dossiers = ([os.path.join(d, "usr", "lib", "python3.13", "site-packages", "PyQt6", "Qt6", "translations")] if d else []) \
        + [QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)]
    charge = False
    for nom in ("qtbase_fr", "qt_fr"):
        for dossier in dossiers:
            t = QTranslator(QCoreApplication.instance())
            if os.path.isdir(dossier) and t.load(nom, dossier):
                QCoreApplication.installTranslator(t)
                charge = True
                break
    return charge


def verifier_au_demarrage(chemin_os_release="/etc/os-release"):
    """À appeler une fois, après la création de QApplication. Ne fait rien hors AppImage (sauf DOLPHIN_COMPOSANTS=1)."""
    if not dossier_appimage() and os.environ.get("DOLPHIN_COMPOSANTS") != "1":
        return
    isoler_programmes_du_systeme()
    traductions_qt()
    fusionner_tessdata()
    if os.environ.get("DOLPHIN_SANS_COMPOSANTS") == "1":
        return
    famille, gestionnaire, nom = detecter_distribution(chemin_os_release)
    mettre_a_jour_raccourcis()
    import assistant
    import ocr_langues
    manquants = composants_manquants(famille, langues=ocr_langues.lire())
    if not assistant.deja_vu():
        assistant.lancer(famille, gestionnaire, nom, depart=0)          # première fois : bienvenue, composants, résumé
    elif manquants and not assistant.composants_refuses():
        assistant.lancer(famille, gestionnaire, nom, depart=1)          # il manque encore quelque chose : on le repropose
    else:
        proposer_raccourcis()


if __name__ == "__main__":
    from PyQt6.QtWidgets import QApplication
    app = QApplication(sys.argv)
    verifier_au_demarrage()
