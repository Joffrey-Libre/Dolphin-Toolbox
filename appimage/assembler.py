#!/usr/bin/env python3
"""Assemble les sources de l'AppImage « Éditeur de PDF avancé » à partir de la Boîte à outils Dolphin.

Le code de l'éditeur n'existe qu'une fois : dans la Boîte à outils. Ce dossier appimage/ ne contient que ce qui est propre
à l'AppImage (son projet.py, l'assistant des composants, la présentation de la Boîte à outils, ses tests, son mode d'emploi,
les fichiers de son dépôt GitHub). Le résultat est le contenu complet du dépôt Editeur-PDF-avance (code source GPL compris),
prêt pour construire_appimage.py et pour le zip des sources.

Usage : python3 appimage/assembler.py DOSSIER_SORTIE
(le dossier de sortie est vidé puis rempli ; jamais le dossier de la Boîte à outils lui-même)
"""
import os
import shutil
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
BOITE = os.path.dirname(ICI)
IGNORER = shutil.ignore_patterns("__pycache__", "*.pyc")

# Dossiers et fichiers de la Boîte à outils repris tels quels (install.sh, dev/, screenshots/ restent à la Boîte à outils).
COMMUNS = ("scripts", "docs", "tests", "tools", "LICENSE")
# Fichiers propres à l'AppImage, à la racine de son dépôt.
RACINE_APPIMAGE = ("construire_appimage.py", "construire_appimage.md", "AppRun.modele", "verifier_systeme.sh", "construire_paquets.py",
                   "construire_imagemagick.sh", "imagemagick-policy.xml")
# Tests de l'installeur de la Boîte à outils (install.sh, assistant d'installation) : sans objet pour l'AppImage.
TESTS_BOITE_SEULEMENT = {
    "t_guide_raccourcis.py", "t_urpmi_mageia.py",
    "t_assistant_en_tete.py", "t_attente_autorisation.py", "t_catalogue_groupes.py", "t_desinstall_fin.py",
    "t_desinstallation_complete.py", "t_fichiers_obsoletes.py", "t_imprimante_pdf_attente.py", "t_installation_outils.py",
    "t_installeur_arret.py", "t_installeur_lecteur.py", "t_installeur_modules.py", "t_installeur_question.py",
    "t_langue_maj.py", "t_logo_info_bulles.py", "t_maj_simple.py", "t_paquet_introuvable.py", "t_paquets_distribs.py",
    "t_pkexec_page.py", "t_root_pkexec.py",
}


def copier(src, dst):
    if os.path.isdir(src):
        shutil.copytree(src, dst, ignore=IGNORER, dirs_exist_ok=True)
    else:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)


def assembler(sortie):
    sortie = os.path.abspath(sortie)
    if sortie == BOITE or BOITE.startswith(sortie + os.sep) or sortie.startswith(ICI + os.sep):
        sys.exit("Dossier de sortie refusé : il doit être en dehors de la Boîte à outils.")
    if os.path.isdir(sortie):
        shutil.rmtree(sortie)
    os.makedirs(sortie)
    for nom in COMMUNS:
        copier(os.path.join(BOITE, nom), os.path.join(sortie, nom))
    # par-dessus : ce qui est propre à l'AppImage (scripts, docs, tests)
    for nom in ("scripts", "docs", "tests"):
        if os.path.isdir(os.path.join(ICI, nom)):
            copier(os.path.join(ICI, nom), os.path.join(sortie, nom))
    for nom in TESTS_BOITE_SEULEMENT:
        chemin = os.path.join(sortie, "tests", "auto", nom)
        if os.path.exists(chemin):
            os.remove(chemin)
    copier(os.path.join(ICI, "depot"), sortie)
    for nom in RACINE_APPIMAGE:
        copier(os.path.join(ICI, nom), os.path.join(sortie, nom))
    return sortie


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    print("Sources de l'AppImage assemblées dans", assembler(sys.argv[1]))
