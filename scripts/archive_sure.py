"""Extraction prudente du zip de mise à jour (appelée par install.sh, après vérification de l'empreinte SHA-256).

    python3 archive_sure.py fichier.zip dossier

Refuse toute l'archive, sans rien laisser sur le disque, si elle est anormale : contenu démesuré (« bombe » de décompression),
trop de fichiers, chemin qui sort du dossier, lien symbolique. La taille est comptée pendant l'écriture : celle qu'annonce
le zip peut mentir."""
import os
import shutil
import stat
import sys
import zipfile

TAILLE_MAX = 500 * 1024 * 1024          # contenu décompressé ; une version normale en fait une trentaine de Mo
FICHIERS_MAX = 5000                     # une version normale en compte environ 600


class ArchiveRefusee(Exception):
    pass


def _controler(infos):
    if len(infos) > FICHIERS_MAX:
        raise ArchiveRefusee("trop de fichiers")
    if sum(i.file_size for i in infos) > TAILLE_MAX:
        raise ArchiveRefusee("contenu trop gros")
    for i in infos:
        nom = i.filename.replace("\\", "/")
        if nom.startswith("/") or ".." in nom.split("/") or any(ord(c) < 32 for c in nom):
            raise ArchiveRefusee("chemin interdit")
        genre = stat.S_IFMT(i.external_attr >> 16)
        if genre not in (0, stat.S_IFREG, stat.S_IFDIR):
            raise ArchiveRefusee("lien ou fichier spécial")


def extraire(chemin, dossier):
    """Extrait `chemin` dans `dossier` (créé ici, il ne doit pas exister). Lève ArchiveRefusee, zipfile.BadZipFile ou OSError."""
    os.mkdir(dossier, 0o700)
    try:
        with zipfile.ZipFile(chemin) as z:
            infos = z.infolist()
            _controler(infos)
            reste = TAILLE_MAX
            for i in infos:
                cible = os.path.join(dossier, i.filename.replace("\\", "/"))
                if i.is_dir():
                    os.makedirs(cible, exist_ok=True)
                    continue
                os.makedirs(os.path.dirname(cible), exist_ok=True)
                with z.open(i) as entree, open(cible, "xb") as sortie:
                    while morceau := entree.read(256 * 1024):
                        reste -= len(morceau)
                        if reste < 0:
                            raise ArchiveRefusee("contenu trop gros")
                        sortie.write(morceau)
    except BaseException:
        shutil.rmtree(dossier, ignore_errors=True)
        raise


if __name__ == "__main__":
    try:
        extraire(sys.argv[1], sys.argv[2])
    except (ArchiveRefusee, zipfile.BadZipFile, OSError, RuntimeError, NotImplementedError) as e:
        sys.exit("Mise à jour refusée : archive anormale (%s)." % e)
