#!/usr/bin/env python3
"""Éditeur de PDF avancé (AppImage, .deb, .rpm) : fenêtre « Désinstaller… » et bilan de fin.

On coche ce qu'on veut retirer (composants ajoutés, éditeur, réglages), on confirme, puis un seul message de fin dit ce qui a
été retiré. Installé par un paquet, l'éditeur ne peut pas se supprimer lui-même (ses fichiers appartiennent au système) : la
commande à copier est donnée au début et à la fin. Les retraits eux-mêmes sont dans composants.py.
"""
import os

import composants as c
from composants import _t


def commande_paquet(paquet, gestionnaire):
    """Commande qui retire l'éditeur installé par un paquet .deb ou .rpm ; vide pour l'AppImage."""
    if paquet == "deb":
        return "sudo apt remove editeur-pdf-avance"
    if paquet != "rpm":
        return ""
    return {"urpmi": 'su -c "urpme editeur-pdf-avance"', "zypper": "sudo zypper remove editeur-pdf-avance",
            "rpm-ostree": "rpm-ostree uninstall editeur-pdf-avance",
            "transactional-update": "sudo transactional-update pkg remove editeur-pdf-avance"}.get(
                gestionnaire, "sudo dnf remove editeur-pdf-avance")


def desinstaller(parent=None):
    """Fenêtre « Désinstaller » : composants ajoutés, éditeur lui-même et réglages, puis le bilan."""
    famille, gestionnaire, _nom = c.detecter_distribution()
    commande = commande_paquet(os.environ.get("EDITEUR_PAQUET", ""), gestionnaire)
    ajoutes = c.paquets_ajoutes() if gestionnaire in c.INSTALLATION_AUTO else []
    choix = _choisir(ajoutes, commande, parent)
    if not choix or not any(choix):
        return
    composants, editeur, reglages = choix
    retirables, conserves = c.plan_retrait(gestionnaire, ajoutes) if composants else ([], [])
    if not _confirmer(retirables, conserves, editeur, reglages, parent):
        return
    if retirables and not _retirer_composants(famille, gestionnaire, retirables, parent):
        return
    if reglages:
        c.effacer_donnees(c.dossiers_donnees(), garder=[c.fichier_registre()] if c.paquets_ajoutes() else [])
        c.retirer_favori_gnome()
        if c.mode_paquet():                              # raccourci du Bureau posé par l'assistant (l'AppImage a sa case)
            r = c.raccourci_bureau_paquet()
            if r and os.path.isfile(r) and not os.path.islink(r):
                os.remove(r)
    if editeur:
        c.retirer_editeur(*c.elements_editeur())
    ferme = _bilan(retirables, editeur, reglages, commande, parent)
    if editeur or reglages:                              # sans passer par la fermeture normale, qui réécrirait les réglages
        os._exit(0)
    if ferme and parent is not None:
        parent.close()


def _choisir(ajoutes, commande, parent):
    """(composants, éditeur, réglages) cochés, ou None si la fenêtre est annulée."""
    from PyQt6.QtWidgets import QCheckBox, QDialog, QDialogButtonBox, QLabel
    _raccourcis, appimage = c.elements_editeur()
    html = (f"<p><b>{_t('Désinstaller')}</b></p>"
            f"<p>{_t('Choisissez ce que vous voulez retirer. Vos documents ne sont jamais touchés.')}</p>")
    d, bb, haut = c._fenetre(_t("Éditeur de PDF avancé"), html, None, parent)

    def detail(texte):
        lab = QLabel("<i>" + texte + "</i>")
        lab.setWordWrap(True)
        return lab
    case_c = QCheckBox(_t("Retirer les composants ajoutés par l’éditeur"))
    lc = detail(", ".join(ajoutes) or _t("aucun composant n’a été ajouté par l’éditeur"))
    if ajoutes:
        case_c.setChecked(True)
        case_c.setToolTip(", ".join(ajoutes))
    else:
        case_c.setEnabled(False)
        c.griser(case_c)
        c.griser(lc, 0.7)
    case_r = QCheckBox(_t("Effacer aussi mes réglages, signatures et journaux"))
    case_r.setToolTip(_t("Pour repartir de zéro : l’éditeur oubliera vos réglages, vos signatures enregistrées et ses journaux. "
                         "C’est définitif. L’éditeur se fermera ensuite."))
    lr = detail(_t("La Boîte à outils Dolphin est installée : les réglages qu’elle partage avec l’éditeur sont conservés.")
                if c.toolbox_presente() else _t("Définitif : vos documents ne sont pas concernés."))
    if not c.dossiers_donnees():
        case_r.setEnabled(False)
        c.griser(case_r)
    if commande:                     # installé par un paquet : pas de case, c'est le gestionnaire de paquets qui le retire
        case_e = None
        bloc_e = [detail(_t("L’éditeur lui-même a été installé par un paquet. Pour le retirer, passez par votre logithèque, ou copiez "
                            "cette commande dans un terminal :")), c.ligne_commande(commande)]
        widgets = [case_c, lc, case_r, lr] + bloc_e
    else:
        case_e = QCheckBox(_t("Supprimer l’éditeur lui-même (fichier AppImage et raccourcis)"))   # jamais cochée d'office
        case_e.setToolTip(appimage or _t("Le fichier AppImage n’a pas été retrouvé : seuls les raccourcis seront retirés."))
        widgets = [case_c, lc, case_e, detail(_t("Vos réglages sont conservés, pour une réinstallation plus tard.")), case_r, lr]
    for w in widgets:
        haut.insertWidget(haut.count() - 1, w)
    B = QDialogButtonBox.StandardButton
    retirer = bb.addButton(B.Ok)
    retirer.setText(_t("Retirer ce qui est coché"))
    retirer.setToolTip(_t("Retire ce qui est coché, après une dernière confirmation"))
    annuler = bb.addButton(B.Cancel)
    annuler.setText(_t("Annuler"))
    annuler.setToolTip(_t("Ne rien retirer"))
    cases = [x for x in (case_c, case_e, case_r) if x is not None]

    def actualiser():
        retirer.setEnabled(any(x.isChecked() for x in cases))
    for x in cases:
        x.toggled.connect(actualiser)
    actualiser()
    retirer.clicked.connect(d.accept)
    annuler.clicked.connect(d.reject)
    if c._exec(d) != QDialog.DialogCode.Accepted:
        return None
    return case_c.isChecked(), bool(case_e and case_e.isChecked()), case_r.isChecked()


def _confirmer(retirables, conserves, editeur, reglages, parent):
    """Dernière confirmation, avec la liste exacte de ce qui va être retiré."""
    from PyQt6.QtWidgets import QMessageBox
    lignes = []
    if retirables:
        lignes.append(_t("Paquets retirés :") + " " + ", ".join(retirables))
    for p, raison in conserves:
        lignes.append(_t("Conservé :") + f" {p} ({_t(raison)})")
    if retirables:
        lignes.append(_t("Les paquets arrivés en même temps par dépendance restent en place : d’autres logiciels peuvent s’en servir."))
    if editeur:
        lignes.append(_t("L’éditeur sera supprimé ; il se fermera ensuite."))
    if reglages:
        lignes.append(_t("Vos réglages, signatures et journaux seront effacés ; l’éditeur se fermera ensuite."))
    return QMessageBox.question(parent, _t("Éditeur de PDF avancé"),
                                _t("Confirmer ?") + "\n\n" + "\n".join(lignes)) == QMessageBox.StandardButton.Yes


def _retirer_composants(famille, gestionnaire, retirables, parent):
    """Retire les paquets (droits d'administrateur, journal affiché) et les raye de la liste. Vrai si tout s'est bien passé."""
    from PyQt6.QtWidgets import QMessageBox
    droits = c.obtenir_droits(famille, parent)
    if droits is None:
        return False
    mode, mdp = droits
    ok, _journal = c.executer(c.commande_retrait(gestionnaire, retirables, mode), mode, mdp, parent,
                              _t("Retrait en cours"), _t("Retrait des composants… Merci de patienter."),
                              fin=(_t("Retrait terminé"), _t("Les composants ont été retirés. Le journal ci-dessous peut être lu et copié.")))
    if not ok:
        QMessageBox.warning(parent, _t("Éditeur de PDF avancé"), _t("Le retrait des composants n’a pas abouti. Rien d’autre n’a été retiré."))
        return False
    reste = [p for p in c.paquets_ajoutes() if p not in retirables]
    os.makedirs(c.dossier_donnees(), exist_ok=True)
    with open(c.fichier_registre(), "w", encoding="utf-8") as f:
        f.write("\n".join(reste) + ("\n" if reste else ""))
    return True


def _bilan(retirables, editeur, reglages, commande, parent):
    """Seul message de fin : ce qui a été retiré et, pour un paquet, comment retirer l'éditeur. Vrai si on ferme l'éditeur."""
    from PyQt6.QtWidgets import QDialog, QDialogButtonBox
    faits = []
    if retirables:
        faits.append(_t("Composants retirés."))
    if editeur:
        faits.append(_t("L’éditeur a été désinstallé."))
    if reglages:
        faits.append(_t("Réglages, signatures et journaux effacés."))
    if not faits:
        faits.append(_t("Aucun composant n’a été retiré : ils servent à d’autres logiciels."))
    html = f"<p><b>{_t('Terminé')}</b></p><p>" + "<br>".join(faits) + "</p>"
    if commande:
        html += "<p>" + _t("L’éditeur lui-même est encore installé. Pour le retirer aussi, passez par votre logithèque ou copiez "
                           "cette commande dans un terminal, puis fermez cette fenêtre :") + "</p>"
    d, bb, haut = c._fenetre(_t("Éditeur de PDF avancé"), html, None, parent)
    if commande:
        haut.insertWidget(haut.count() - 1, c.ligne_commande(commande))
    R = QDialogButtonBox.ButtonRole
    fermer = bb.addButton(_t("Fermer") if editeur else _t("Fermer l’éditeur"), R.AcceptRole)
    fermer.setToolTip(_t("Ferme cette fenêtre et l’éditeur"))
    fermer.clicked.connect(d.accept)
    if not (editeur or reglages):                        # rien n'oblige à fermer l'éditeur
        rester = bb.addButton(_t("Revenir à l’éditeur"), R.RejectRole)
        rester.setToolTip(_t("Ferme cette fenêtre et garde l’éditeur ouvert"))
        rester.clicked.connect(d.reject)
    return c._exec(d) == QDialog.DialogCode.Accepted
