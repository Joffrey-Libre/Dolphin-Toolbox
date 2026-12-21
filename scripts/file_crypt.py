#!/usr/bin/env python3
"""Chiffrer / déchiffrer des fichiers et des dossiers avec GnuPG (gpg), depuis le clic droit de Dolphin.

Usage : file_crypt.py encrypt <élément> [<élément> ...]
        file_crypt.py decrypt <fichier.gpg> [...]

 - Chiffrer : avec une de VOS clés GnuPG (la liste est lue dans gpg) ou avec un mot de passe seul. Un dossier devient
   une archive « nom.tar.gpg ». L'original est conservé, sauf si vous demandez de le mettre à la corbeille ; il n'y va
   qu'après vérification du fichier chiffré.
 - Déchiffrer : gpg demande le mot de passe dans sa propre fenêtre (pinentry de KDE) ; une archive « .tar.gpg »
   est de nouveau étendue en dossier. Rien n'est jamais écrasé : un nom déjà pris reçoit « (2) ».
 - Tester une clé : signe un court texte avec la clé choisie ; si le mot de passe est faux, c'est refusé.

Ce programme n'appelle que `gpg`, `tar` et `gio` : il ne dépend ni de Kleopatra ni de KGpg, seulement de leurs clés.
Les fonctions du haut (sans interface) sont testées à part ; `passphrase=` sert aux tests (mode « loopback » de gpg).
"""
import os
import shutil
import subprocess
import sys
import tempfile
import threading

EXT_GPG = (".gpg", ".pgp", ".asc")


from outils_commun import info_bulle, logo_boite
try:                                                       # textes composés à l'exécution : traduits avant d'être assemblés
    from i18n import tr as _tr
except ImportError:
    def _tr(x):
        return x


class ErreurGpg(Exception):
    pass


# --------------------------------------------------------------------------------------------- sans interface
def _env(gnupghome=None):
    env = dict(os.environ)
    if gnupghome:
        env["GNUPGHOME"] = gnupghome
    return env


def _gpg(args, gnupghome=None, passphrase=None, entree=None):
    """Lance gpg ; renvoie le CompletedProcess. `passphrase` : mot de passe donné d'avance (tests), via un descripteur."""
    cmd = ["gpg"]
    pass_fds = ()
    lecture = ecriture = None
    if passphrase is not None:
        lecture, ecriture = os.pipe()
        os.write(ecriture, (passphrase + "\n").encode())
        os.close(ecriture)
        cmd += ["--batch", "--pinentry-mode", "loopback", "--passphrase-fd", str(lecture)]
        pass_fds = (lecture,)
    try:
        return subprocess.run(cmd + args, input=entree, capture_output=True, env=_env(gnupghome), pass_fds=pass_fds)
    finally:
        if lecture is not None:
            os.close(lecture)


def liste_cles(gnupghome=None):
    """[{fpr, id, nom, expiree, revoquee, privee}] — clés publiques connues de gpg ; `privee` : vous en avez la clé privée."""
    def lire(sous_commande):
        res = _gpg([sous_commande, "--with-colons", "--fixed-list-mode"], gnupghome)
        if res.returncode != 0:
            return []
        out, cur = [], None
        for ligne in res.stdout.decode("utf-8", "replace").splitlines():
            f = ligne.split(":")
            if f[0] in ("pub", "sec"):
                cur = {"id": f[4], "fpr": "", "nom": "", "expiree": f[1] == "e", "revoquee": f[1] == "r",
                       "desactivee": f[1] == "d"}
                out.append(cur)
            elif f[0] == "fpr" and cur is not None and not cur["fpr"]:
                cur["fpr"] = f[9]
            elif f[0] == "uid" and cur is not None and not cur["nom"]:
                cur["nom"] = f[9]
        return out
    privees = {k["fpr"] for k in lire("--list-secret-keys")}
    cles = lire("--list-keys")
    for k in cles:
        k["privee"] = k["fpr"] in privees
    return cles


def libelle_cle(k):
    marque = []
    if k.get("revoquee"):
        marque.append("révoquée")
    if k.get("expiree"):
        marque.append("expirée")
    if k.get("desactivee"):
        marque.append("désactivée")
    marque.append("clé privée présente" if k.get("privee") else "clé publique seulement : vous ne pourrez pas relire")
    return "%s  [%s]  (%s)" % (k.get("nom") or "(sans nom)", k.get("id", "")[-8:], ", ".join(marque))


def nom_libre(chemin):
    """Ajoute « (2) », « (3) »… tant que le nom est pris : jamais d'écrasement."""
    if not os.path.lexists(chemin):
        return chemin
    base, ext = os.path.splitext(chemin)
    if base.endswith(".tar"):
        base, ext = base[:-4], ".tar" + ext
    n = 2
    while os.path.lexists("%s (%d)%s" % (base, n, ext)):
        n += 1
    return "%s (%d)%s" % (base, n, ext)


def sortie_chiffree(chemin):
    chemin = chemin.rstrip("/")
    return nom_libre(chemin + (".tar.gpg" if os.path.isdir(chemin) else ".gpg"))


def _message_erreur(stderr):
    s = stderr.decode("utf-8", "replace") if isinstance(stderr, bytes) else str(stderr)
    bas = s.lower()
    if "bad passphrase" in bas or "bad session key" in bas or "mauvaise phrase" in bas:
        return "Mot de passe incorrect."
    if "no secret key" in bas or "secret key not available" in bas:
        return ("Aucune clé privée correspondante : ce fichier a été chiffré pour une autre clé que celles de cet "
                "ordinateur.")
    if "decryption failed" in bas and "no" in bas:
        return "Le déchiffrement a échoué : " + s.strip().splitlines()[-1]
    if "operation cancelled" in bas or "cancelled" in bas or "annul" in bas:
        return "Annulé."
    if "no public key" in bas or "unusable public key" in bas or "unusable" in bas:
        return "La clé choisie est inutilisable (expirée, révoquée ou sans clé de chiffrement)."
    return s.strip().splitlines()[-1] if s.strip() else "erreur inconnue"


def _est_chiffre(chemin, gnupghome=None):
    """Vrai si le fichier contient bien des données chiffrées OpenPGP. `--list-only` : aucune tentative de déchiffrement,
    donc aucune demande de mot de passe pendant cette vérification."""
    res = _gpg(["--list-only", "--list-packets", chemin], gnupghome, entree=b"")
    return (b":encrypted data packet" in res.stdout or b":aead encrypted packet" in res.stdout) and \
        (b":pubkey enc packet" in res.stdout or b":symkey enc packet" in res.stdout)


def chiffrer(src, destinataire=None, passphrase=None, gnupghome=None):
    """Chiffre un fichier ou un dossier ; renvoie le chemin créé. `destinataire` : empreinte de la clé ; sans
    destinataire, chiffrement par mot de passe seul (gpg le demande ; `passphrase=` le donne d'avance, pour les tests)."""
    src = os.path.abspath(src.rstrip("/"))
    if not os.path.lexists(src):
        raise ErreurGpg("« %s » n'existe pas." % src)
    out = sortie_chiffree(src)
    if destinataire:
        args = ["--trust-model", "always", "-r", destinataire, "-o", out, "--encrypt"]
    else:
        args = ["--symmetric", "--cipher-algo", "AES256", "-o", out]
    try:
        if os.path.isdir(src):
            tar = subprocess.Popen(["tar", "-C", os.path.dirname(src), "-cf", "-", os.path.basename(src)],
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            res = _gpg(args, gnupghome, passphrase, entree=tar.stdout.read())
            tar.wait()
            if tar.returncode != 0:
                raise ErreurGpg("Lecture du dossier impossible : " + tar.stderr.read().decode("utf-8", "replace").strip())
        else:
            res = _gpg(args + [src], gnupghome, passphrase)
        if res.returncode != 0:
            raise ErreurGpg(_message_erreur(res.stderr))
        if not os.path.isfile(out) or not _est_chiffre(out, gnupghome):
            raise ErreurGpg("Le fichier chiffré n'a pas pu être vérifié.")
    except BaseException:
        if os.path.lexists(out):
            os.remove(out)                                # jamais de fichier chiffré à moitié écrit
        raise
    return out


def _entrees_sures(archive):
    """Vrai si l'archive tar ne contient ni chemin absolu ni « .. »."""
    res = subprocess.run(["tar", "-tf", archive], capture_output=True)
    if res.returncode != 0:
        return False
    for nom in res.stdout.decode("utf-8", "replace").splitlines():
        if nom.startswith("/") or ".." in nom.split("/"):
            return False
    return True


def dechiffrer(src, passphrase=None, gnupghome=None):
    """Déchiffre `src` à côté de lui ; renvoie la liste des chemins créés (une archive .tar redonne son dossier)."""
    src = os.path.abspath(src)
    dossier = os.path.dirname(src)
    nom = os.path.basename(src)
    for e in EXT_GPG:
        if nom.lower().endswith(e) and len(nom) > len(e):
            nom = nom[:-len(e)]
            break
    else:
        nom += ".dechiffre"
    tmp = os.path.join(dossier, ".%s.partiel" % nom)
    tmp = nom_libre(tmp)
    try:
        res = _gpg(["-o", tmp, "--decrypt", src], gnupghome, passphrase)
        if res.returncode != 0 or not os.path.isfile(tmp):
            raise ErreurGpg(_message_erreur(res.stderr))
        if nom.endswith(".tar") and _entrees_sures(tmp):
            temp_dir = tempfile.mkdtemp(prefix=".extraction-", dir=dossier)
            crees = []
            try:
                # Tout se passe d'abord dans un dossier temporaire : si l'extraction échoue (archive tronquée, disque
                # plein…), rien n'apparaît à côté du fichier chiffré.
                res = subprocess.run(["tar", "-xf", tmp, "-C", temp_dir], capture_output=True)
                if res.returncode != 0:
                    raise ErreurGpg("L'archive déchiffrée n'a pas pu être extraite (fichier tronqué ou disque plein). "
                                    "Rien n'a été restauré. " + res.stderr.decode(errors="replace").strip()[:200])
                for entree in sorted(os.listdir(temp_dir)):
                    dest = nom_libre(os.path.join(dossier, entree))
                    shutil.move(os.path.join(temp_dir, entree), dest)
                    crees.append(dest)
            except BaseException:
                # Échec en cours de déplacement : on retire ce qui vient d'être posé, pour ne jamais laisser un
                # dossier à moitié restauré.
                for c in crees:
                    if os.path.isdir(c) and not os.path.islink(c):
                        shutil.rmtree(c, ignore_errors=True)
                    elif os.path.lexists(c):
                        os.remove(c)
                raise
            finally:
                shutil.rmtree(temp_dir, ignore_errors=True)
            return crees
        dest = nom_libre(os.path.join(dossier, nom))
        os.rename(tmp, dest)
        tmp = None
        return [dest]
    finally:
        if tmp and os.path.lexists(tmp):
            os.remove(tmp)


def tester_cle(empreinte, passphrase=None, gnupghome=None):
    """(ok, message) : signe un court texte avec la clé ; seul le bon mot de passe y parvient. Si gpg-agent a déjà le
    mot de passe en mémoire, il est accepté sans être redemandé."""
    res = _gpg(["--local-user", empreinte, "--armor", "--clearsign"], gnupghome, passphrase, entree=b"test")
    if res.returncode == 0 and b"BEGIN PGP SIGNED MESSAGE" in res.stdout:
        return True, "Cette clé fonctionne : le mot de passe est le bon."
    return False, _message_erreur(res.stderr)


def commande_installer_kleopatra(os_release="/etc/os-release"):
    """Commande à taper pour installer Kleopatra selon la distribution (Fedora : dnf ; Mageia : urpmi ; Debian, Ubuntu : apt)."""
    try:
        with open(os_release, encoding="utf-8") as fh:
            t = fh.read().lower()
    except OSError:
        t = ""
    ids = " ".join(l.split("=", 1)[1].strip().strip('"') for l in t.splitlines() if l.startswith(("id=", "id_like=")))
    if "mageia" in ids.split():
        return 'su -c "urpmi kleopatra"'
    if "debian" in ids.split() or "ubuntu" in ids.split():
        return "sudo apt install kleopatra"
    return "sudo dnf install kleopatra"


def kleopatra_installee():
    return shutil.which("kleopatra") is not None


def fichier_intro():
    """Marqueur « explication déjà lue » (même dossier de réglages que les autres outils)."""
    return os.path.expanduser("~/.config/dolphin-scripts/file_crypt_intro_vue.txt")


def intro_deja_vue():
    return os.path.isfile(fichier_intro())


def marquer_intro_vue():
    os.makedirs(os.path.dirname(fichier_intro()), exist_ok=True)
    with open(fichier_intro(), "w") as f:
        f.write("1\n")


def texte_intro(kleopatra):
    """Explication affichée au premier chiffrement."""
    t = ("<b>Avant de chiffrer : à lire une fois</b>"
         "<p>Cet outil chiffre avec <b>GnuPG</b>. Vos clés se créent et se gèrent dans <b>Kleopatra</b> ; l'outil les "
         "retrouve tout seul. Sans clé, vous pouvez aussi chiffrer avec un simple mot de passe.</p>"
         "<ul>"
         "<li>Sans la clé privée (ou le mot de passe choisi), les données chiffrées sont <b>définitivement illisibles</b>. "
         "Personne ne peut les récupérer : ni vous, ni ce programme.</li>"
         "<li>Enregistrez le mot de passe dans votre gestionnaire de mots de passe <b>avant</b> de créer la clé.</li>"
         "<li>Sauvegardez votre clé privée et un certificat de révocation (Kleopatra : Exporter).</li>"
         "<li>Essayez d'abord sur une <b>copie</b> : chiffrez, déchiffrez, vérifiez le contenu.</li>"
         "<li>L'original n'est jamais supprimé sans votre demande ; s'il l'est, il va à la corbeille, après vérification.</li>"
         "</ul>")
    if not kleopatra:
        t += (_tr("<p><b>Kleopatra n'est pas installée</b> : sans elle, vous ne pourrez pas créer de clé ici (le mot de passe seul "
                  "reste possible). Pour l'installer : <tt>%s</tt></p>") % commande_installer_kleopatra())
    return t


def vers_corbeille(chemin):
    res = subprocess.run(["gio", "trash", chemin], capture_output=True)
    return res.returncode == 0


# ------------------------------------------------------------------------------------------------ interface
def _en_arriere_plan(fonction):
    """Exécute `fonction` dans un fil pour que la fenêtre reste vivante (gpg attend la fenêtre de mot de passe)."""
    from PyQt6.QtCore import QEventLoop, QTimer
    res = {}

    def cible():
        try:
            res["valeur"] = fonction()
        except Exception as e:                                  # noqa: BLE001
            res["erreur"] = e
    th = threading.Thread(target=cible, daemon=True)
    th.start()
    boucle, minuteur = QEventLoop(), QTimer()
    minuteur.timeout.connect(lambda: boucle.quit() if not th.is_alive() else None)
    minuteur.start(100)
    boucle.exec()
    minuteur.stop()
    return res


def montrer_intro(QDialog, QVBoxLayout, QHBoxLayout, QLabel, QCheckBox, QPushButton):
    """Fenêtre d'explication du premier chiffrement. Renvoie (continuer, ne_plus_afficher)."""
    dlg = QDialog()
    dlg.setWindowTitle("Chiffrement GnuPG : à lire avant de commencer")
    dlg.setMinimumWidth(560)
    lay = QVBoxLayout(dlg)
    lab = QLabel(texte_intro(kleopatra_installee()))
    lab.setWordWrap(True)
    lay.addWidget(lab)
    case = QCheckBox("Ne plus afficher ce message")
    info_bulle(case, "Coché : cette explication ne s'affichera plus au prochain chiffrement.")
    lay.addWidget(case)
    bas = QHBoxLayout()
    bas.addStretch(1)
    b_ok, b_non = QPushButton("J'ai compris, continuer"), QPushButton("Annuler")
    b_ok.setObjectName("primary")
    info_bulle(b_ok, "Passe au choix de la clé ou du mot de passe.")
    info_bulle(b_non, "Ferme la fenêtre sans chiffrer ; cette explication reviendra la prochaine fois.")
    bas.addWidget(b_ok)
    bas.addWidget(b_non)
    lay.addLayout(bas)
    b_ok.clicked.connect(dlg.accept)
    b_non.clicked.connect(dlg.reject)
    ok_ = dlg.exec() == QDialog.DialogCode.Accepted
    return ok_, case.isChecked()


def main(argv):
    try:
        from PyQt6.QtWidgets import (QApplication, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QCheckBox,
                                     QPushButton, QMessageBox, QRadioButton, QButtonGroup)
    except ImportError:
        print("ERREUR: python3-pyqt6 n'est pas installé.", file=sys.stderr)
        return 1
    app = QApplication.instance() or QApplication(sys.argv)
    logo_boite(app)
    if len(argv) < 2 or argv[0] not in ("encrypt", "decrypt"):
        QMessageBox.warning(None, "GnuPG", "Usage : file_crypt.py encrypt|decrypt <éléments>")
        return 1
    if not shutil.which("gpg"):
        QMessageBox.critical(None, "GnuPG", "gpg est introuvable (paquet gnupg2).")
        return 1
    action, elements = argv[0], [os.path.abspath(a) for a in argv[1:]]
    titre = "Chiffrer avec GnuPG" if action == "encrypt" else "Déchiffrer avec GnuPG"
    manquants = [e for e in elements if not os.path.lexists(e)]
    if manquants:
        QMessageBox.warning(None, titre, "Introuvable : " + manquants[0])
        return 1

    destinataire, corbeille = None, False
    if action == "encrypt":
        if not intro_deja_vue():
            continuer, plus = montrer_intro(QDialog, QVBoxLayout, QHBoxLayout, QLabel, QCheckBox, QPushButton)
            if not continuer:
                return 0
            if plus:
                try:
                    marquer_intro_vue()
                except OSError:
                    pass
        utilisables = []
        dlg = QDialog()
        dlg.setWindowTitle(titre)
        dlg.setMinimumWidth(560)
        lay = QVBoxLayout(dlg)
        noms = ", ".join(os.path.basename(e) for e in elements[:4]) + (" …" if len(elements) > 4 else "")
        lay.addWidget(QLabel("<b>%s</b><br>%s" % (_tr(titre), _tr("%d élément(s) : %s") % (len(elements), noms))))
        r_cle = QRadioButton("Avec une de mes clés GnuPG")
        r_mdp = QRadioButton("Avec un mot de passe seulement (pas de clé)")
        groupe = QButtonGroup(dlg)
        groupe.addButton(r_cle)
        groupe.addButton(r_mdp)
        combo = QComboBox()
        info_bulle(r_cle, "Le fichier chiffré ne pourra être ouvert qu'avec la clé privée de cette clé et son mot de passe.")
        info_bulle(r_mdp, "Le fichier chiffré s'ouvrira avec un mot de passe que vous choisissez, sans clé. Si vous l'oubliez, "
                         "les données sont perdues.")
        info_bulle(combo, "Clés GnuPG trouvées sur cet ordinateur (créées avec Kleopatra). « Clé publique seulement » veut dire "
                         "que vous ne pourrez pas rouvrir le fichier avec cette clé.")
        ligne = QHBoxLayout()
        ligne.addWidget(combo, 1)
        b_test = QPushButton("Tester cette clé…")
        info_bulle(b_test, "Demande le mot de passe de la clé choisie et dit s'il est correct. Rien n'est chiffré ni modifié. "
                          "Si le mot de passe est déjà en mémoire (gpg-agent), il est accepté sans être redemandé.")
        ligne.addWidget(b_test)
        lay.addWidget(r_cle)
        lay.addLayout(ligne)
        lay.addWidget(r_mdp)
        aide = QLabel()
        aide.setWordWrap(True)
        lay.addWidget(aide)
        b_kleo = QPushButton("Gérer mes clés (Kleopatra)…")
        info_bulle(b_kleo, "Ouvre Kleopatra pour créer, importer ou sauvegarder des clés. À sa fermeture, la liste ci-dessus est mise à jour.")
        lay.addWidget(b_kleo)

        def maj():
            b_test.setEnabled(r_cle.isChecked() and bool(utilisables))
            combo.setEnabled(r_cle.isChecked() and bool(utilisables))

        def recharger():
            """Relit les clés de gpg (au départ, et après un passage dans Kleopatra)."""
            utilisables[:] = [k for k in liste_cles() if not (k["revoquee"] or k["expiree"] or k["desactivee"])]
            combo.clear()
            for k in utilisables:
                combo.addItem(libelle_cle(k), k["fpr"])
            r_cle.setEnabled(bool(utilisables))
            if utilisables:
                r_cle.setChecked(True)
                aide.setText("")
            else:
                r_mdp.setChecked(True)
                aide.setText("Aucune clé GnuPG utilisable n'a été trouvée. " + (
                    "Créez-en une avec « Gérer mes clés (Kleopatra) » (Fichier → Nouvelle paire de clés), ou choisissez le "
                    "mot de passe seul." if kleopatra_installee() else
                    "Kleopatra n'est pas installée (%s) ; en attendant, choisissez le mot de passe seul." % commande_installer_kleopatra()))
            maj()

        def ouvrir_kleopatra():
            _en_arriere_plan(lambda: subprocess.run(["kleopatra"], capture_output=True))
            recharger()
        b_kleo.setVisible(kleopatra_installee())
        b_kleo.clicked.connect(ouvrir_kleopatra)
        r_cle.toggled.connect(maj)
        r_mdp.toggled.connect(maj)
        recharger()

        def tester():
            fpr = combo.currentData()
            k = next((x for x in utilisables if x["fpr"] == fpr), None)
            if not k or not k["privee"]:
                QMessageBox.information(dlg, titre, "Cette clé est publique seulement : il n'y a pas de mot de passe à tester "
                                        "(et vous ne pourrez pas relire ce que vous chiffrez avec).")
                return
            res = _en_arriere_plan(lambda: tester_cle(fpr))
            if "erreur" in res:
                QMessageBox.critical(dlg, titre, str(res["erreur"]))
                return
            ok_, msg = res["valeur"]
            (QMessageBox.information if ok_ else QMessageBox.warning)(dlg, titre, msg)
        b_test.clicked.connect(tester)
        c_corbeille = QCheckBox("Mettre l'original à la corbeille après le chiffrement (vérifié avant)")
        info_bulle(c_corbeille, "Par défaut l'original est conservé à côté du fichier chiffré. Coché : il est mis à la corbeille "
                               "seulement après vérification du fichier chiffré (récupérable depuis la corbeille).")
        lay.addWidget(c_corbeille)
        pr = QLabel("<b>À savoir :</b> sans la clé privée (ou le mot de passe choisi), les données chiffrées sont "
                    "<b>définitivement illisibles</b>. Personne ne peut les récupérer.")
        pr.setWordWrap(True)
        lay.addWidget(pr)
        bas = QHBoxLayout()
        bas.addStretch(1)
        b_ok, b_non = QPushButton("Chiffrer"), QPushButton("Annuler")
        b_ok.setObjectName("primary")
        info_bulle(b_ok, "Chiffre les éléments sélectionnés. Un dossier devient une archive « .tar.gpg ». Un fichier existant n'est jamais écrasé.")
        info_bulle(b_non, "Ferme la fenêtre sans rien chiffrer.")
        bas.addWidget(b_ok)
        bas.addWidget(b_non)
        lay.addLayout(bas)
        b_ok.clicked.connect(dlg.accept)
        b_non.clicked.connect(dlg.reject)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return 0
        destinataire = combo.currentData() if r_cle.isChecked() else None
        k_choisie = next((x for x in utilisables if x["fpr"] == destinataire), None)
        if k_choisie and not k_choisie["privee"]:
            if QMessageBox.question(dlg, titre, "Vous n'avez que la clé publique de ce destinataire : <b>vous ne pourrez pas "
                                    "relire</b> ce que vous allez chiffrer. Continuer ?") != QMessageBox.StandardButton.Yes:
                return 0
        corbeille = c_corbeille.isChecked()

    rapport, erreurs = [], []
    for e in elements:
        if action == "encrypt":
            res = _en_arriere_plan(lambda e=e: chiffrer(e, destinataire))
            if "erreur" in res:
                erreurs.append("%s : %s" % (os.path.basename(e), res["erreur"]))
                continue
            rapport.append("%s → %s" % (os.path.basename(e), os.path.basename(res["valeur"])))
            if corbeille:
                rapport.append("   original %s" % ("mis à la corbeille" if vers_corbeille(e) else "CONSERVÉ (corbeille impossible)"))
        else:
            res = _en_arriere_plan(lambda e=e: dechiffrer(e))
            if "erreur" in res:
                erreurs.append("%s : %s" % (os.path.basename(e), res["erreur"]))
                continue
            rapport.append("%s → %s" % (os.path.basename(e), ", ".join(os.path.basename(c) for c in res["valeur"])))
    texte = ""
    if rapport:
        texte += "Terminé :\n" + "\n".join(rapport)
    if erreurs:
        texte += ("\n\n" if texte else "") + "Échec :\n" + "\n".join(erreurs)
    (QMessageBox.warning if erreurs else QMessageBox.information)(None, titre, texte or "Rien à faire.")
    return 1 if erreurs and not rapport else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
