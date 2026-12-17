#!/usr/bin/env python3
"""Droits d'UN fichier ou dossier, avec élévation ciblée : le mot de passe administrateur n'est demandé qu'à la
validation, et seul l'élément cliqué est modifié (son contenu seulement si on le demande).

Usage : file_rights.py <fichier_ou_dossier>

Les fonctions du haut (sans interface) sont testées à part : contrôle du chemin, lecture des droits, construction de la
commande. La commande passe par pkexec (polkit) ; lancée déjà en administrateur, elle s'exécute directement.
"""
import getpass
import grp
import os
import pwd
import shutil
import stat
import subprocess
import sys

# Éléments qu'on ne modifie jamais d'ici : un faux pas rendrait le système inutilisable.
PROTEGES = {"/", "/bin", "/boot", "/dev", "/etc", "/home", "/lib", "/lib64", "/opt", "/proc", "/root", "/run",
            "/sbin", "/srv", "/sys", "/usr", "/var", "/tmp", "/mnt", "/media", "/sysroot"}
RECURSIF_MAX_AFFICHE = 200000
# Dossiers dont le CONTENU reste modifiable mais sensible : une confirmation renforcée est demandée.
ZONES_SYSTEME = ("/bin", "/boot", "/dev", "/etc", "/lib", "/lib64", "/opt", "/proc", "/root", "/run", "/sbin", "/srv",
                 "/sys", "/sysroot", "/usr", "/var")


# --------------------------------------------------------------------------------------------- sans interface
from outils_commun import info_bulle, logo_boite
try:
    from i18n import tr as _tr
except ImportError:
    def _tr(x):
        return x


def controle_cible(chemin):
    """(ok, message). Refuse ce qui n'existe pas, un lien symbolique, un dossier système ou un dossier personnel entier."""
    if not chemin or not os.path.lexists(chemin):
        return False, "Cet élément n'existe pas."
    absolu = os.path.abspath(chemin)
    if os.path.islink(absolu):
        return False, ("C'est un lien symbolique vers « %s ». Les droits d'un lien ne servent à rien : ouvrez l'élément "
                       "visé pour changer ses droits." % os.path.realpath(absolu))
    reel = os.path.realpath(absolu)
    if reel in PROTEGES or absolu in PROTEGES:
        return False, "« %s » est un dossier du système : cet outil refuse d'y toucher." % absolu
    if os.path.dirname(reel) == "/" or os.path.dirname(reel) == "/home":
        return False, ("« %s » est à la racine du système ou est le dossier personnel d'un utilisateur : cet outil refuse "
                       "d'y toucher. Choisissez un élément à l'intérieur." % reel)
    try:
        if os.path.samefile(reel, os.path.expanduser("~")):
            return False, "Votre dossier personnel entier ne se modifie pas d'ici. Choisissez un élément à l'intérieur."
    except OSError:
        pass
    return True, ""


def zone_systeme(chemin):
    """Vrai si l'élément est à l'intérieur d'un dossier du système (ex. /etc/passwd, /usr/bin/python3) : le modifier peut
    empêcher le système de démarrer ou ouvrir une faille."""
    reel = os.path.realpath(os.path.abspath(chemin))
    return any(reel == z or reel.startswith(z + "/") for z in ZONES_SYSTEME)


def lire(chemin):
    """Droits actuels : {proprietaire, groupe, mode (0..0o7777), dossier}."""
    st = os.lstat(chemin)
    try:
        prop = pwd.getpwuid(st.st_uid).pw_name
    except KeyError:
        prop = str(st.st_uid)
    try:
        grou = grp.getgrgid(st.st_gid).gr_name
    except KeyError:
        grou = str(st.st_gid)
    return {"proprietaire": prop, "groupe": grou, "mode": stat.S_IMODE(st.st_mode), "dossier": stat.S_ISDIR(st.st_mode)}


def mode_texte(mode):
    """0o754 → 'rwxr-xr--'."""
    return "".join(("r" if mode & (4 << s) else "-") + ("w" if mode & (2 << s) else "-") + ("x" if mode & (1 << s) else "-")
                   for s in (6, 3, 0))


def utilisateurs():
    """Comptes ordinaires + root (liste de noms)."""
    noms = [p.pw_name for p in pwd.getpwall() if p.pw_uid >= 1000 and p.pw_uid < 60000 or p.pw_uid == 0]
    return sorted(set(noms), key=lambda n: (n != "root", n))


def groupes():
    noms = [g.gr_name for g in grp.getgrall() if g.gr_gid >= 1000 and g.gr_gid < 60000 or g.gr_gid == 0]
    return sorted(set(noms), key=lambda n: (n != "root", n))


def preregles(dossier, courant):
    """[(titre, mode, explication)] adaptés au type de l'élément."""
    if dossier:
        return [("Privé (moi seul)", 0o700, "Seul le propriétaire entre dans le dossier et le modifie. Les autres n'ont aucun accès."),
                ("Lisible par tous", 0o755, "Tout le monde peut entrer dans le dossier et lire son contenu ; seul le propriétaire peut le modifier."),
                ("Modifiable par mon groupe", 0o770, "Le propriétaire et les membres du groupe peuvent entrer et modifier ; les autres n'ont aucun accès.")]
    return [("Privé (moi seul)", 0o600, "Seul le propriétaire peut lire et modifier le fichier. Les autres n'ont aucun accès."),
            ("Lisible par tous", 0o644, "Tout le monde peut lire le fichier ; seul le propriétaire peut le modifier."),
            ("Modifiable par mon groupe", 0o660, "Le propriétaire et les membres du groupe peuvent lire et modifier ; les autres n'ont aucun accès."),
            ("Rendre exécutable", (courant | 0o111) & 0o777, "Ajoute le droit d'exécution pour tous (nécessaire pour un script ou un programme).")]


def mes_groupes():
    """Noms des groupes du compte qui lance la fenêtre (groupe principal compris)."""
    noms = set()
    for gid in set(os.getgroups()) | {os.getgid()}:
        try:
            noms.add(grp.getgrgid(gid).gr_name)
        except KeyError:
            pass
    return noms


def acces_moi(mode, proprietaire, groupe, moi, groupes_moi, dossier=False):
    """(peut_lire, peut_modifier) pour le compte `moi` avec ce résultat : on regarde la série de droits qui s'applique à lui
    (propriétaire, sinon groupe, sinon autres), comme le fait le système. Pour un dossier, « lire » demande aussi d'y entrer."""
    if proprietaire == moi:
        s = (mode >> 6) & 7
    elif groupe in groupes_moi:
        s = (mode >> 3) & 7
    else:
        s = mode & 7
    lire = bool(s & 4) and (not dossier or bool(s & 1))
    modifier = bool(s & 2) and (not dossier or bool(s & 1))
    return lire, modifier


def perd_acces_ecriture(mode, proprietaire, groupe, moi, groupes_moi):
    """Vrai si, avec ce résultat, le compte `moi` pourra lire le fichier mais ne pourra plus le MODIFIER : le propriétaire
    n'est pas lui, et ni son groupe ni « les autres » n'ont le droit d'écriture. (C'est ce que Dolphin signale par un cadenas.)"""
    if proprietaire == moi:
        return False
    return not ((groupe in groupes_moi and mode & 0o020) or mode & 0o002)


def commande(chemin, mode, proprietaire, groupe, actuel, recursif=False, elevation=None):
    """Liste d'arguments à exécuter, ou None s'il n'y a rien à changer. Les valeurs sont validées (compte et groupe
    existants, mode entier) et passées en arguments positionnels : rien n'est jamais interprété par un shell.
    Récursif : dossiers du contenu → `mode` ; fichiers du contenu → `mode` sans exécution."""
    if not isinstance(mode, int) or not 0 <= mode <= 0o777:
        raise ValueError("Droits invalides.")
    try:
        pwd.getpwnam(proprietaire)
        grp.getgrnam(groupe)
    except KeyError as e:
        raise ValueError("Compte ou groupe inconnu : %s" % e)
    absolu = os.path.abspath(chemin)
    chown = "%s:%s" % (proprietaire, groupe)
    change_prop = (proprietaire, groupe) != (actuel["proprietaire"], actuel["groupe"])
    change_mode = mode != (actuel["mode"] & 0o777)
    if not recursif and not change_prop and not change_mode:
        return None
    if recursif and actuel["dossier"]:
        script = ('chown -R -- "$1" "$4" && chmod -- "$2" "$4" && '
                  'find "$4" -mindepth 1 -type d -exec chmod -- "$2" {} + && '
                  'find "$4" -mindepth 1 -type f -exec chmod -- "$3" {} +')
        args = [chown, "%o" % mode, "%o" % (mode & 0o666), absolu]
    else:
        parts, args = [], []
        if change_prop:
            parts.append('chown -- "$1" "$3"')
        if change_mode:
            parts.append('chmod -- "$2" "$3"')
        script = " && ".join(parts)
        args = [chown, "%o" % mode, absolu]
    base = ["sh", "-c", script, "sh"] + args
    if elevation is None:
        elevation = os.geteuid() != 0
    return (["pkexec"] + base) if elevation else base


def compter(chemin):
    """Nombre d'éléments contenus (plafonné), pour informer avant un changement récursif."""
    n = 0
    for _r, dirs, files in os.walk(chemin):
        n += len(dirs) + len(files)
        if n > RECURSIF_MAX_AFFICHE:
            return n
    return n


def executer(cmd, runner=subprocess.run):
    """(ok, annule, message)."""
    try:
        res = runner(cmd, capture_output=True, text=True)
    except OSError as e:                           # ex. pkexec absent : message clair au lieu d'un plantage
        if cmd and cmd[0] == "pkexec":
            return False, False, "Le programme d'élévation « pkexec » est introuvable (paquet polkit). Détail : %s" % e
        return False, False, str(e)
    if res.returncode == 0:
        return True, False, ""
    if res.returncode in (126, 127) and cmd and cmd[0] == "pkexec":
        return False, True, ""                     # fenêtre de mot de passe fermée ou accès refusé
    return False, False, (res.stderr or res.stdout or "erreur inconnue").strip()


# ------------------------------------------------------------------------------------------------ interface
def demander_proprietaire(parent, proprietaire, dossier, peut_lire=True):
    """Question posée à « Appliquer » quand l'utilisateur ne pourrait plus modifier l'élément.
    Renvoie « moi » (devenir le propriétaire), « garder » ou « annuler »."""
    from PyQt6.QtWidgets import QMessageBox
    chose = _tr("ce dossier") if dossier else _tr("ce fichier")
    boite = QMessageBox(parent)
    boite.setIcon(QMessageBox.Icon.Question)
    boite.setWindowTitle(_tr("Vous ne pourrez plus l'ouvrir") if not peut_lire else _tr("Vous ne pourrez plus le modifier"))
    boite.setText(_tr("Le propriétaire de %s est <b>%s</b>.") % (chose, proprietaire))
    if peut_lire:
        effet = _tr("vous pourrez le lire mais <b>pas le modifier</b> avec votre compte (Dolphin affichera un cadenas dessus)")
    else:
        effet = _tr("vous ne pourrez <b>ni l'ouvrir ni le modifier</b> avec votre compte (les autres programmes, comme "
                    "Okular, afficheront « Impossible d'ouvrir »)")
    boite.setInformativeText(_tr("Avec ces droits, %s.<br><br>Voulez-vous en devenir le propriétaire ?") % effet)
    b_moi = boite.addButton("Oui, devenir le propriétaire", QMessageBox.ButtonRole.AcceptRole)
    b_garder = boite.addButton(_tr("Non, laisser %s") % proprietaire, QMessageBox.ButtonRole.DestructiveRole)
    b_annuler = boite.addButton("Annuler", QMessageBox.ButtonRole.RejectRole)
    info_bulle(b_moi, "Votre compte devient le propriétaire : vous pourrez modifier l'élément, et la fenêtre continue.")
    info_bulle(b_garder, _tr("Garde %s comme propriétaire, avec les droits tels que vous les avez choisis.") % proprietaire)
    info_bulle(b_annuler, "Revient à la fenêtre sans rien appliquer.")
    boite.setDefaultButton(b_moi)
    boite.exec()
    cliquee = boite.clickedButton()
    return "moi" if cliquee is b_moi else "garder" if cliquee is b_garder else "annuler"


def confirmer_zone_systeme(parent, chemin):
    """Avertissement renforcé pour un élément situé dans un dossier du système. « Annuler » est le choix par défaut."""
    from PyQt6.QtWidgets import QMessageBox
    boite = QMessageBox(parent)
    boite.setIcon(QMessageBox.Icon.Warning)
    boite.setWindowTitle("Élément du système")
    boite.setText(_tr("<b>%s</b> fait partie des fichiers du système.") % chemin)
    boite.setInformativeText("Changer ses droits ou son propriétaire peut empêcher l'ordinateur de démarrer, bloquer la "
                             "connexion des comptes, ou ouvrir une faille de sécurité.<br><br>Ne continuez que si vous "
                             "savez précisément pourquoi vous le faites.")
    b_ok = boite.addButton("Je comprends le risque, continuer", QMessageBox.ButtonRole.DestructiveRole)
    b_non = boite.addButton("Annuler", QMessageBox.ButtonRole.RejectRole)
    info_bulle(b_ok, "Passe à l'étape suivante : le résumé du changement, puis le mot de passe d'administrateur.")
    info_bulle(b_non, "Revient à la fenêtre sans rien changer. Recommandé en cas de doute.")
    boite.setDefaultButton(b_non)
    boite.exec()
    return boite.clickedButton() is b_ok


def main(argv):
    try:
        from PyQt6.QtWidgets import (QApplication, QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QComboBox,
                                     QCheckBox, QPushButton, QMessageBox, QFrame)
        from PyQt6.QtCore import Qt
    except ImportError:
        print("ERREUR: python3-pyqt6 n'est pas installé.", file=sys.stderr)
        return 1
    app = QApplication.instance() or QApplication(sys.argv)
    logo_boite(app)
    if len(argv) != 1:
        QMessageBox.warning(None, "Droits d'accès", "Sélectionnez un seul élément à la fois : cet outil agit sur un fichier "
                            "ou un dossier précis.")
        return 1
    chemin = os.path.abspath(argv[0])
    ok, msg = controle_cible(chemin)
    if not ok:
        QMessageBox.warning(None, "Droits d'accès", msg)
        return 1
    if os.geteuid() != 0 and not shutil.which("pkexec"):
        QMessageBox.critical(None, "Droits d'accès", "pkexec (polkit) est introuvable : impossible de demander les droits "
                             "d'administrateur.")
        return 1
    actuel = lire(chemin)

    dlg = QDialog()
    dlg.setWindowTitle("Droits d'accès — " + os.path.basename(chemin))
    dlg.setMinimumWidth(640)
    lay = QVBoxLayout(dlg)
    t = QLabel("<b>%s</b><br>%s" % (os.path.basename(chemin) or chemin, "Dossier" if actuel["dossier"] else "Fichier"))
    lay.addWidget(t)
    ch = QLabel(chemin)
    ch.setWordWrap(True)
    ch.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    lay.addWidget(ch)
    av = QLabel("Cette fenêtre ne modifie que <b>cet élément</b>. Le mot de passe d'administrateur n'est demandé qu'au "
                "moment d'appliquer.")
    av.setWordWrap(True)
    lay.addWidget(av)
    cur = QLabel("Actuellement : propriétaire <b>%s</b>, groupe <b>%s</b>, droits <b>%s</b> (%o)" % (
        actuel["proprietaire"], actuel["groupe"], mode_texte(actuel["mode"]), actuel["mode"] & 0o777))
    cur.setWordWrap(True)
    lay.addWidget(cur)

    moi = getpass.getuser()
    cb_prop, cb_grp = QComboBox(), QComboBox()
    for n in sorted(set(utilisateurs() + [actuel["proprietaire"], moi]), key=lambda n: (n != "root", n)):
        cb_prop.addItem(n)
    for n in sorted(set(groupes() + [actuel["groupe"]]), key=lambda n: (n != "root", n)):
        cb_grp.addItem(n)
    info_bulle(cb_prop, "Le propriétaire est le compte qui décide des droits du fichier et peut les changer. Pour un fichier "
                       "créé par l'administrateur (root), changer le propriétaire permet de le modifier avec votre compte.")
    info_bulle(cb_grp, "Le groupe est un ensemble de comptes qui partagent les droits « Groupe » de la grille ci-dessous.")
    cb_prop.setCurrentText(actuel["proprietaire"])
    cb_grp.setCurrentText(actuel["groupe"])
    ligne = QHBoxLayout()
    ligne.addWidget(QLabel("Propriétaire :"))
    ligne.addWidget(cb_prop)
    ligne.addWidget(QLabel("Groupe :"))
    ligne.addWidget(cb_grp)
    b_moi = QPushButton("Devenir le propriétaire")
    info_bulle(b_moi, "Choisit votre compte (%s) comme propriétaire du fichier. Utile pour un fichier créé par l'administrateur "
                     "ou copié depuis une autre session, que vous ne pouvez pas modifier. Rien n'est changé avant « Appliquer »."
                     % getpass.getuser())
    ligne.addWidget(b_moi)
    lay.addLayout(ligne)

    grille = QGridLayout()
    cases = {}
    en_tetes = ("Lecture", "Écriture", "Entrer" if actuel["dossier"] else "Exécution")
    aides_colonnes = ("Lire le contenu du fichier" if not actuel["dossier"] else "Voir la liste des fichiers du dossier",
                      "Modifier le fichier" if not actuel["dossier"] else "Ajouter, renommer ou supprimer des fichiers dans le dossier",
                      "Lancer le fichier comme un programme ou un script" if not actuel["dossier"] else "Entrer dans le dossier et accéder à ce qu'il contient")
    aides_lignes = ("Le propriétaire du fichier (voir plus haut).", "Les comptes du groupe choisi plus haut.",
                    "Tous les autres comptes de la machine.")
    for j, e in enumerate(en_tetes):
        et = QLabel(e)
        info_bulle(et, aides_colonnes[j])
        grille.addWidget(et, 0, j + 1)
    for i, qui in enumerate(("Propriétaire", "Groupe", "Autres (tout le monde)")):
        ql = QLabel(qui)
        info_bulle(ql, aides_lignes[i])
        grille.addWidget(ql, i + 1, 0)
        for j in range(3):
            c = QCheckBox()
            info_bulle(c, "%s : %s" % (qui, aides_colonnes[j][0].lower() + aides_colonnes[j][1:]))
            cases[(i, j)] = c
            grille.addWidget(c, i + 1, j + 1)
    lay.addLayout(grille)
    octal = QLabel()
    lay.addWidget(octal)

    def mode_choisi():
        m = 0
        for (i, j), c in cases.items():
            if c.isChecked():
                m |= (4 >> j) << (6 - 3 * i)
        return m

    def poser(m):
        for (i, j), c in cases.items():
            c.setChecked(bool(m & ((4 >> j) << (6 - 3 * i))))

    def maj():
        m = mode_choisi()
        octal.setText(_tr("Droits choisis : <b>%s</b> (%o)") % (mode_texte(m), m))
    for c in cases.values():
        c.toggled.connect(maj)
    poser(actuel["mode"] & 0o777)
    maj()

    rang = QHBoxLayout()
    for titre, m, expl in preregles(actuel["dossier"], actuel["mode"]):
        b = QPushButton(titre)
        info_bulle(b, expl + " (modifie seulement les cases ci-dessus, rien n'est appliqué avant « Appliquer »)")
        b.clicked.connect(lambda _=False, m=m: poser(m))
        rang.addWidget(b)
    lay.addLayout(rang)
    b_moi.clicked.connect(lambda _=False: cb_prop.setCurrentText(moi))

    rec = QCheckBox("Appliquer aussi à tout le contenu du dossier")
    rec.setVisible(actuel["dossier"])
    info_bulle(rec, "Applique aussi ces réglages à tous les sous-dossiers et fichiers contenus. Les fichiers perdent le droit "
                   "d'exécution. Laissez décoché pour ne changer que le dossier lui-même.")
    note = QLabel("Les sous-dossiers recevront ces droits ; les fichiers aussi, <b>sans le droit d'exécution</b> (les scripts "
                  "du dossier cesseraient d'être exécutables). Le propriétaire et le groupe changent pour tout le contenu.")
    note.setWordWrap(True)
    note.setVisible(False)
    rec.toggled.connect(note.setVisible)
    lay.addWidget(rec)
    lay.addWidget(note)
    sep = QFrame()
    sep.setFrameShape(QFrame.Shape.HLine)
    lay.addWidget(sep)
    boutons = QHBoxLayout()
    boutons.addStretch(1)
    b_ok, b_non = QPushButton("Appliquer…"), QPushButton("Fermer")
    b_ok.setObjectName("primary")
    info_bulle(b_ok, "Affiche un résumé du changement, puis demande le mot de passe d'administrateur pour l'appliquer.")
    info_bulle(b_non, "Ferme la fenêtre. Rien n'est modifié tant que vous n'avez pas validé « Appliquer ».")
    boutons.addWidget(b_ok)
    boutons.addWidget(b_non)
    lay.addLayout(boutons)
    b_non.clicked.connect(dlg.reject)

    def appliquer():
        nonlocal actuel
        m, recursif = mode_choisi(), rec.isChecked() and actuel["dossier"]
        peut_lire, peut_modifier = acces_moi(m, cb_prop.currentText(), cb_grp.currentText(), moi, mes_groupes(), actuel["dossier"])
        if not peut_modifier:
            choix = demander_proprietaire(dlg, cb_prop.currentText(), actuel["dossier"], peut_lire)
            if choix == "annuler":
                return
            if choix == "moi":
                cb_prop.setCurrentText(moi)
        try:
            cmd = commande(chemin, m, cb_prop.currentText(), cb_grp.currentText(), actuel, recursif)
        except ValueError as e:
            QMessageBox.warning(dlg, "Droits d'accès", str(e))
            return
        if cmd is None:
            QMessageBox.information(dlg, "Droits d'accès", "Rien à changer : ces droits sont déjà ceux de l'élément.")
            return
        texte = "Élément : %s\nPropriétaire : %s:%s\nDroits : %s (%o)" % (chemin, cb_prop.currentText(), cb_grp.currentText(),
                                                                         mode_texte(m), m)
        if recursif:
            n = compter(chemin)
            texte += ("\n\nAppliqué aussi aux %s éléments qu'il contient%s ; les fichiers perdent le droit d'exécution."
                      % ("plus de %d" % RECURSIF_MAX_AFFICHE if n > RECURSIF_MAX_AFFICHE else n, ""))
        if m & 0o002:
            texte += "\n\nAttention : « écriture pour les autres » donne à tout compte de la machine le droit de modifier."
        if zone_systeme(chemin):
            if not confirmer_zone_systeme(dlg, chemin):
                return
        if QMessageBox.question(dlg, "Confirmer le changement", texte + "\n\nContinuer ?") != QMessageBox.StandardButton.Yes:
            return
        ok_, annule, err = executer(cmd)
        if annule:
            QMessageBox.information(dlg, "Droits d'accès", "Annulé : rien n'a été modifié.")
            return
        if not ok_:
            QMessageBox.critical(dlg, "Droits d'accès", "Le changement a échoué :\n" + err)
            return
        avant = actuel
        actuel = lire(chemin)
        cur.setText("Actuellement : propriétaire <b>%s</b>, groupe <b>%s</b>, droits <b>%s</b> (%o)" % (
            actuel["proprietaire"], actuel["groupe"], mode_texte(actuel["mode"]), actuel["mode"] & 0o777))
        voulu = (cb_prop.currentText(), cb_grp.currentText(), m)
        obtenu = (actuel["proprietaire"], actuel["groupe"], actuel["mode"] & 0o777)
        bilan = ("\n\nAvant : %s:%s, %s (%o)\nMaintenant : %s:%s, %s (%o)" % (
            avant["proprietaire"], avant["groupe"], mode_texte(avant["mode"]), avant["mode"] & 0o777,
            obtenu[0], obtenu[1], mode_texte(obtenu[2]), obtenu[2]))
        if obtenu == voulu or recursif:
            QMessageBox.information(dlg, "Droits d'accès", "Le changement a bien été appliqué." + bilan)
        else:
            QMessageBox.warning(dlg, "Droits d'accès", "Le changement n'a pas été pris en compte comme prévu." + bilan)
    def appliquer_sur():
        """Une erreur imprévue s'affiche dans une fenêtre au lieu de fermer brutalement le programme."""
        try:
            appliquer()
        except Exception as e:                     # noqa: BLE001
            import traceback
            QMessageBox.critical(dlg, "Droits d'accès", "Erreur inattendue :\n%s\n\n%s" % (e, traceback.format_exc()))
    b_ok.clicked.connect(appliquer_sur)
    dlg.exec()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
