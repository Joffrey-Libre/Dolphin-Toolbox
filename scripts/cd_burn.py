#!/usr/bin/env python3
"""Graver un CD audio (copie d'un CD extrait, ou musique choisie sur l'ordinateur) et créer la pochette à imprimer.

Usage : cd_burn.py [fichiers ou dossiers audio…]

Les pistes sont converties en WAV 44,1 kHz 16 bits (format d'un CD audio), puis gravées avec cdrdao, titres inclus
(CD-Text). Rien n'est gravé sans votre clic, et jamais sur un disque qui contient déjà des données."""
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cd_rip                                                    # noqa: E402  (lecture de CD, recherche d'albums, pochettes)
from cd_rip import ErreurCD, duree_texte, nettoyer_nom           # noqa: E402

SECTEURS_MAX = 80 * 60 * 75          # CD de 80 minutes
EXT_AUDIO = (".flac", ".mp3", ".wav", ".ogg", ".opus", ".m4a", ".aac", ".wma", ".ape", ".alac")
URL_MB_RECHERCHE = "https://musicbrainz.org/ws/2/release/?query=%s&fmt=json&limit=10"
URL_MB_ALBUM = "https://musicbrainz.org/ws/2/release/%s?inc=recordings+artist-credits+release-groups&fmt=json"


# ───────────────────────── matériel ─────────────────────────
def graveurs(chemin_info="/proc/sys/dev/cdrom/info"):
    """Lecteurs capables de graver des CD-R : liste de {"device": "/dev/sr0", "nom": "sr0"}."""
    try:
        with open(chemin_info, encoding="utf-8", errors="replace") as f:
            lignes = f.read().splitlines()
    except OSError:
        return []
    noms, peut = [], []
    for l in lignes:
        if l.startswith("drive name:"):
            noms = l.split(":", 1)[1].split()
        elif l.startswith("Can write CD-R:"):
            peut = l.split(":", 1)[1].split()
    return [{"device": "/dev/" + n, "nom": n} for n, p in zip(noms, peut, strict=False) if p == "1"]


def cdrdao_present():
    return bool(shutil.which("cdrdao"))


# ───────────────────────── fichiers audio ─────────────────────────
def _cle_naturelle(s):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]


def lister_audio(chemins):
    """Fichiers audio trouvés dans les fichiers et dossiers donnés (dossiers parcourus, ordre naturel), sans doublon."""
    trouves, vus = [], set()
    for c in chemins:
        c = os.path.abspath(os.path.expanduser(c))
        if os.path.isdir(c):
            for racine, dossiers, fichiers in os.walk(c):
                dossiers.sort(key=_cle_naturelle)
                for f in sorted(fichiers, key=_cle_naturelle):
                    if f.lower().endswith(EXT_AUDIO):
                        trouves.append(os.path.join(racine, f))
        elif os.path.isfile(c) and c.lower().endswith(EXT_AUDIO):
            trouves.append(c)
    res = []
    for t in trouves:
        if t not in vus:
            vus.add(t)
            res.append(t)
    return res


def lire_tags(fichier, runner=subprocess.run):
    """{"titre", "artiste", "album", "annee", "piste", "duree"} d'un fichier audio (valeurs vides si absentes)."""
    info = {"titre": "", "artiste": "", "album": "", "annee": "", "piste": 0, "duree": 0.0, "fichier": fichier}
    try:
        res = runner(["ffprobe", "-v", "error", "-show_entries", "format=duration:format_tags", "-of", "json", fichier],
                     capture_output=True, text=True, timeout=30)
        d = json.loads(res.stdout or "{}").get("format", {})
    except (OSError, ValueError, subprocess.SubprocessError):
        return info
    t = {k.lower(): v for k, v in (d.get("tags") or {}).items()}
    try:
        info["duree"] = float(d.get("duration") or 0)
    except ValueError:
        pass
    info["titre"] = t.get("title", "").strip()
    info["artiste"] = (t.get("artist") or t.get("album_artist") or "").strip()
    info["album"] = t.get("album", "").strip()
    info["annee"] = (t.get("date") or t.get("year") or "")[:4]
    m = re.match(r"\s*(\d+)", t.get("track", ""))
    info["piste"] = int(m.group(1)) if m else 0
    if not info["titre"]:
        info["titre"] = re.sub(r"^\s*\d+\s*[-._)]*\s*", "", os.path.splitext(os.path.basename(fichier))[0]).strip() or os.path.basename(fichier)
    return info


def trier_pistes(pistes):
    """Ordre des numéros de piste s'ils existent tous et sont différents ; sinon ordre des noms de fichiers."""
    nums = [p["piste"] for p in pistes]
    if all(nums) and len(set(nums)) == len(nums):
        return sorted(pistes, key=lambda p: p["piste"])
    return sorted(pistes, key=lambda p: _cle_naturelle(p["fichier"]))


def infos_depuis_pistes(pistes):
    """Artiste, album et année de l'ensemble (l'artiste devient « Artistes divers » s'ils diffèrent)."""
    def commun(cle):
        vals = {p[cle] for p in pistes if p[cle]}
        return vals.pop() if len(vals) == 1 else ""
    artistes = {p["artiste"] for p in pistes if p["artiste"]}
    return {"artiste": commun("artiste") or (cd_rip.ARTISTES_DIVERS if len(artistes) > 1 else ""), "album": commun("album"), "annee": commun("annee")}


def pochette_des_fichiers(pistes, runner=subprocess.run):
    """Image de pochette : fichier cover/folder/front du dossier, sinon image intégrée au premier fichier qui en a une."""
    for d in dict.fromkeys(os.path.dirname(p["fichier"]) for p in pistes):
        for nom in ("cover", "folder", "front", "pochette", "album"):
            for ext in (".jpg", ".jpeg", ".png"):
                for f in os.listdir(d) if os.path.isdir(d) else []:
                    if f.lower() == nom + ext:
                        try:
                            with open(os.path.join(d, f), "rb") as fh:
                                data = fh.read(8_000_000)
                        except OSError:
                            continue
                        if data[:3] == b"\xff\xd8\xff" or data[:8] == b"\x89PNG\r\n\x1a\n":
                            return data
    for p in pistes[:5]:
        try:
            res = runner(["ffmpeg", "-nostdin", "-v", "error", "-i", p["fichier"], "-an", "-frames:v", "1", "-f", "image2pipe", "-vcodec", "mjpeg", "-"],
                         capture_output=True, timeout=30)
        except (OSError, subprocess.SubprocessError):
            continue
        if res.returncode == 0 and res.stdout[:3] == b"\xff\xd8\xff":
            return res.stdout
    return None


# ───────────────────────── recherche d'album (fichiers déjà sur l'ordinateur) ─────────────────────────
def _echapper(t):
    return str(t).replace("\\", " ").replace('"', " ").strip()


def chercher_album(artiste, album, nb_pistes, ouvrir=None, dormir=time.sleep):
    """Albums MusicBrainz de ce nom et de cet artiste qui ont ce nombre de pistes : même forme que pour l'extraction.
    Renvoie une liste vide si rien n'est trouvé ou si le service ne répond pas (`cd_rip.derniere_erreur` l'explique)."""
    from urllib.parse import quote
    import urllib.request
    ouvrir = ouvrir or urllib.request.urlopen
    cd_rip.derniere_erreur = ""
    if not album and not artiste:
        return []
    termes = []
    if album:
        termes.append('release:"%s"' % _echapper(album))
    if artiste and artiste != cd_rip.ARTISTES_DIVERS:
        termes.append('artist:"%s"' % _echapper(artiste))
    rep = cd_rip._json(URL_MB_RECHERCHE % quote(" AND ".join(termes)), ouvrir)
    if rep is None:
        cd_rip.derniere_erreur = "service injoignable"
        return []
    resultats = []
    candidats = rep.get("releases", [])[:8]
    vus = set()
    for r in candidats:
        if len(resultats) >= 5:
            break
        if not r.get("id"):
            continue
        dormir(1.1)                                         # MusicBrainz demande au plus une requête par seconde
        det = cd_rip._json(URL_MB_ALBUM % r["id"], ouvrir)
        for a in cd_rip.albums_possibles({"releases": [det]} if det else {}, nb_pistes):
            cle = (a["artiste"].lower(), a["album"].lower(), a["annee"])
            if cle not in vus:
                vus.add(cle)
                resultats.append(a)
    return resultats


# ───────────────────────── préparation de la gravure ─────────────────────────
def texte_cdtext(t, maxi=60):
    """Texte accepté par le CD-Text (Latin-1) écrit pour cdrdao : caractères non pris en charge simplifiés, accents gardés."""
    t = re.sub(r"[\x00-\x1f\"\\]", " ", str(t or "")).strip()[:maxi]
    out = []
    for ch in t:
        try:
            ch.encode("latin-1")
        except UnicodeEncodeError:
            ch = unicodedata.normalize("NFKD", ch).encode("ascii", "ignore").decode() or "?"
        out.append(ch)
    s = "".join(out)
    return "".join(c if ord(c) < 128 else "\\%03o" % ord(c) for c in s)


def _chemin_toc(p):
    return str(p).replace("\\", "\\\\").replace('"', '\\"')


def ecrire_toc(chemin, wavs, infos, cdtext=True):
    """Fichier de description du disque pour cdrdao. `wavs` : liste de {"wav", "titre", "artiste"}."""
    l = ["CD_DA"]
    if cdtext:
        l += ["CD_TEXT {", "  LANGUAGE_MAP { 0 : EN }", "  LANGUAGE 0 {", '    TITLE "%s"' % texte_cdtext(infos.get("album")),
              '    PERFORMER "%s"' % texte_cdtext(infos.get("artiste")), "  }", "}"]
    for w in wavs:
        l += ["", "TRACK AUDIO"]
        if cdtext:
            l += ["CD_TEXT {", "  LANGUAGE 0 {", '    TITLE "%s"' % texte_cdtext(w.get("titre")),
                  '    PERFORMER "%s"' % texte_cdtext(w.get("artiste") or infos.get("artiste")), "  }", "}"]
        l.append('FILE "%s" 0' % _chemin_toc(w["wav"]))
    with open(chemin, "w", encoding="ascii") as f:
        f.write("\n".join(l) + "\n")


def secteurs_wav(chemin):
    """Nombre de secteurs de CD (1/75 s) d'un WAV 44,1 kHz 16 bits stéréo (0 si illisible)."""
    try:
        return int(math.ceil(max(0, os.path.getsize(chemin) - 44) / 2352))
    except OSError:
        return 0


def total_secteurs(durees):
    return sum(int(math.ceil(d * 75)) for d in durees)


def resume_capacite(durees):
    """(texte, trop_long) pour la durée des pistes choisies, avec ce qu'il reste sur un CD de 80 minutes."""
    tot = total_secteurs(durees)
    if tot <= SECTEURS_MAX:
        return "Durée : %s sur 80:00 (reste %s)" % (duree_texte(tot), duree_texte(SECTEURS_MAX - tot)), False
    return "Durée : %s : %s de trop pour un CD de 80 minutes" % (duree_texte(tot), duree_texte(tot - SECTEURS_MAX)), True


def convertir_en_wav(source, cible, runner=None, annuler=None):
    cmd = ["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", source, "-vn", "-ar", "44100", "-ac", "2", "-c:a", "pcm_s16le", cible]
    res = runner(cmd, capture_output=True, text=True) if runner else cd_rip.executer_annulable(cmd, annuler)
    if res.returncode != 0 or not os.path.exists(cible):
        raise ErreurCD("Conversion impossible pour « %s » : %s" % (os.path.basename(source), (res.stderr or "").strip()[-160:] or "erreur inconnue"))


# ───────────────────────── disque vierge ─────────────────────────
def analyser_etat_disque(sortie, code):
    """Lit « cdrdao disk-info » : {"present": bool|None, "vierge": bool|None, "secteurs": int|None, "rw": bool}."""
    t = sortie or ""
    etat = {"present": None, "vierge": None, "secteurs": None, "rw": False}
    if re.search(r"(?i)no disk|no medium|not ready|medium not present|cannot (?:open|setup)|unable to", t) and not re.search(r"(?i)CD-R\s+empty", t):
        etat["present"] = False
        return etat
    etat["present"] = True if code == 0 else None
    m = re.search(r"(?i)CD-R\s+empty\s*:\s*(yes|no)", t)
    if m:
        etat["vierge"] = m.group(1).lower() == "yes"
    m = re.search(r"(?i)Total Capacity\s*:\s*\d+:\d+\.\d+\s*\((\d+)\s*blocks", t)
    if m:
        etat["secteurs"] = int(m.group(1))
    etat["rw"] = bool(re.search(r"(?i)CD-RW\s*:\s*yes", t))
    return etat


def etat_disque(device, runner=subprocess.run):
    try:
        res = runner(["cdrdao", "disk-info", "--device", device], capture_output=True, text=True, timeout=60)
    except FileNotFoundError:
        raise ErreurCD("Le programme de gravure (cdrdao) n'est pas installé. Relancez l'installeur et cochez « Extraire un CD audio ».")
    except subprocess.TimeoutExpired:
        return {"present": None, "vierge": None, "secteurs": None, "rw": False}
    return analyser_etat_disque((res.stdout or "") + "\n" + (res.stderr or ""), res.returncode)


def controle_disque(etat, besoin_secteurs):
    """(ok, message) : peut-on graver sur le disque présent ? Un état illisible laisse la gravure essayer (cdrdao refusera si besoin)."""
    if etat["present"] is False:
        return False, "Aucun disque dans le graveur. Insérez un CD vierge (CD-R), puis cliquez sur « Réessayer »."
    if etat["vierge"] is False:
        return False, "Ce disque contient déjà des données et n'est pas vierge : il ne sera pas gravé. Insérez un CD vierge (CD-R)."
    if etat["secteurs"] and besoin_secteurs > etat["secteurs"]:
        return False, "Ce CD est trop petit : il contient %s et il en faut %s." % (duree_texte(etat["secteurs"]), duree_texte(besoin_secteurs))
    return True, ""


# ───────────────────────── gravure ─────────────────────────
def commande_gravure(device, toc, vitesse=None):
    cmd = ["cdrdao", "write", "--device", device]
    if vitesse:
        cmd += ["--speed", str(int(vitesse))]
    return cmd + [toc]


def lire_progression(texte):
    """(fait, total) en Mo d'après la dernière ligne « Wrote X of Y MB » de cdrdao, ou None."""
    m = re.findall(r"Wrote (\d+) of (\d+) MB", texte or "")
    return (int(m[-1][0]), int(m[-1][1])) if m else None


def erreur_cdrdao(texte):
    lignes = [l.strip() for l in (texte or "").replace("\r", "\n").splitlines() if l.strip()]
    utiles = [l for l in lignes if re.search(r"(?i)error|cannot|failed|unable|not|no ", l)]
    return " / ".join((utiles or lignes)[-3:])[:300] or "erreur inconnue"


def lancer_cdrdao(commande, rapport=None, annuler=None, popen=subprocess.Popen):
    """Exécute cdrdao en suivant son avancement (Mo écrits). Lève ErreurCD en cas d'échec ou d'annulation."""
    try:
        p = popen(commande, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
    except FileNotFoundError:
        raise ErreurCD("Le programme de gravure (cdrdao) n'est pas installé. Relancez l'installeur et cochez « Extraire un CD audio ».")
    queue = ""
    try:
        while True:
            if annuler and annuler():
                raise ErreurCD("Gravure interrompue : le CD en cours est probablement inutilisable, prenez-en un autre.")
            bloc = cd_rip.lire_sans_bloquer(p.stdout.fileno())
            if bloc is None:
                continue                                  # cdrdao ne dit rien : on revérifie l'annulation
            if not bloc:
                break
            queue = (queue + bloc.decode("utf-8", "replace"))[-3000:]
            pr = lire_progression(queue)
            if pr and rapport and pr[1]:
                rapport(pr[0] / pr[1], None)
        code = p.wait()
    except BaseException:
        cd_rip.terminer_processus(p)                      # annulation ou erreur : le graveur n'est jamais laissé en route
        raise
    finally:
        cd_rip.terminer_processus(p)
    if code != 0:
        raise ErreurCD("La gravure a échoué : %s" % erreur_cdrdao(queue))


def verifier_cd(device, attendus, ejecter_puis_recharger=True, runner=subprocess.run):
    """Relit la table des pistes du CD gravé et la compare à ce qui devait être gravé (nombre de pistes et longueurs).
    Renvoie (ok, message). Ce contrôle ne relit pas chaque son : il attrape un disque vide, tronqué ou incomplet."""
    if ejecter_puis_recharger and shutil.which("eject"):
        runner(["eject", "-t", device], capture_output=True)
        time.sleep(0.5)
    try:
        toc = cd_rip.lire_toc(device, runner)
    except ErreurCD as e:
        return False, "le disque gravé n'a pas pu être relu (%s)" % e
    if len(toc) != len(attendus):
        return False, "le disque contient %d piste(s) au lieu de %d" % (len(toc), len(attendus))
    for p, att in zip(toc, attendus, strict=False):
        if abs(p["secteurs"] - att) > 2:
            return False, "la piste %d n'a pas la longueur attendue" % p["n"]
    return True, ""


def graver_cd(device, pistes, infos, reglages, rapport=None, annuler=None):
    """Convertit les pistes en WAV, grave le CD (CD-Text compris) et contrôle le résultat.
    `pistes` : liste de {"fichier", "titre", "artiste", "duree"}. `reglages` : vitesse, ejecter, cdtext.
    Renvoie {"controle": bool|None, "message": str}."""
    temp = tempfile.mkdtemp(prefix="graver-cd-")
    try:
        wavs = []
        n = len(pistes)
        for k, p in enumerate(pistes):
            if annuler and annuler():
                raise ErreurCD("Gravure annulée avant son début.")
            if rapport:
                rapport(0.25 * k / max(1, n), "Préparation de la piste %d sur %d : %s" % (k + 1, n, p["titre"]))
            wav = os.path.join(temp, "piste%02d.wav" % (k + 1))
            convertir_en_wav(p["fichier"], wav, annuler=annuler)
            wavs.append({"wav": wav, "titre": p["titre"], "artiste": p.get("artiste", "")})
        secteurs = [secteurs_wav(w["wav"]) for w in wavs]
        if sum(secteurs) > SECTEURS_MAX:
            raise ErreurCD("Les pistes durent %s : c'est plus que les 80 minutes d'un CD." % duree_texte(sum(secteurs)))
        toc = os.path.join(temp, "disque.toc")
        ecrire_toc(toc, wavs, infos, reglages.get("cdtext", True))
        if rapport:
            rapport(0.25, "Gravure en cours : ne retirez pas le disque")
        lancer_cdrdao(commande_gravure(device, toc, reglages.get("vitesse")),
                      (lambda f, _m: rapport(0.25 + 0.65 * f, None)) if rapport else None, annuler)
        if rapport:
            rapport(0.92, "Contrôle du disque gravé…")
        ok, msg = verifier_cd(device, secteurs)
        if reglages.get("ejecter") and ok:
            cd_rip.ejecter(device)
        if rapport:
            rapport(1.0, "Terminé")
        return {"controle": ok, "message": msg}
    finally:
        shutil.rmtree(temp, ignore_errors=True)


# ───────────────────────── pochette à imprimer (PDF) ─────────────────────────
def _duree_piste(s):
    s = int(round(s or 0))
    return "%d:%02d" % (s // 60, s % 60)


def luminosite(img):
    """Luminosité moyenne (0 = noir, 1 = blanc) d'une QImage, mesurée sur une version réduite."""
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QColor
    petit = img.scaled(16, 16, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
    total = 0.0
    for y in range(petit.height()):
        for x in range(petit.width()):
            c = QColor(petit.pixel(x, y))
            total += 0.299 * c.red() + 0.587 * c.green() + 0.114 * c.blue()
    return total / (255.0 * petit.width() * petit.height())


def creer_pochette_pdf(chemin, infos, pistes, pochette=None):
    """PDF A4 à imprimer et découper : face avant (12 × 12 cm) et dos de boîtier cristal (15 × 11,8 cm) avec la liste des
    pistes. Le fond du dos est la face avant agrandie et floutée, assombrie (texte blanc) ou, si la pochette est claire,
    éclaircie (texte noir) ; sans pochette, un fond uni foncé.
    `pistes` : liste de {"titre", "artiste", "duree"}."""
    from PyQt6.QtCore import QMarginsF, QPointF, QRectF, QSizeF, Qt
    from PyQt6.QtGui import QColor, QFont, QFontMetricsF, QImage, QPageLayout, QPageSize, QPainter, QPdfWriter, QPen
    ecrit = QPdfWriter(chemin)
    ecrit.setResolution(300)
    ecrit.setPageSize(QPageSize(QSizeF(210, 297), QPageSize.Unit.Millimeter))
    ecrit.setPageMargins(QMarginsF(0, 0, 0, 0), QPageLayout.Unit.Millimeter)
    ecrit.setTitle("Pochette — %s" % (infos.get("album") or "CD audio"))
    mm = 300 / 25.4
    img = QImage()
    if pochette:
        img.loadFromData(pochette)
    a_img = not img.isNull()
    claire = a_img and luminosite(img) > 0.55          # pochette claire : fond éclairci et texte noir ; sinon fond assombri et texte blanc

    def rect(x, y, l, h):
        return QRectF(x * mm, y * mm, l * mm, h * mm)

    def remplir(p, r, source):
        """Dessine `source` pour couvrir `r` entièrement (recadrage centré)."""
        k = max(r.width() / source.width(), r.height() / source.height())
        w, h = source.width() * k, source.height() * k
        p.save()
        p.setClipRect(r)
        p.drawImage(QRectF(r.center().x() - w / 2, r.center().y() - h / 2, w, h), source)
        p.restore()

    p = QPainter(ecrit)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    titre = infos.get("album") or "CD audio"
    artiste = infos.get("artiste") or ""

    # --- face avant
    avant = rect(15, 15, 120, 120)
    if a_img:
        remplir(p, avant, img)
    else:
        p.fillRect(avant, QColor("#2b2f36"))
        p.setPen(QColor("white"))
        f = QFont()
        f.setPointSizeF(24)
        f.setBold(True)
        p.setFont(f)
        p.drawText(avant.adjusted(10 * mm, 0, -10 * mm, 0), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, "%s\n%s" % (titre, artiste))

    # --- dos (liseré de 6 mm de chaque côté pour la tranche)
    dos = rect(15, 145, 150, 118)
    if a_img:
        petit = img.scaled(28, max(1, int(28 * img.height() / img.width())), Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        flou = petit.scaled(int(dos.width()), int(dos.width() * petit.height() / petit.width()), Qt.AspectRatioMode.IgnoreAspectRatio,
                            Qt.TransformationMode.SmoothTransformation)
        remplir(p, dos, flou)
        p.fillRect(dos, QColor(255, 255, 255, 170) if claire else QColor(0, 0, 0, 140))
    else:
        p.fillRect(dos, QColor("#2b2f36"))
    p.setPen(QColor("black") if claire else QColor("white"))
    zone = rect(15 + 6 + 4, 145 + 6, 150 - 2 * 6 - 8, 118 - 12)
    f = QFont()
    f.setPointSizeF(13)
    f.setBold(True)
    p.setFont(f)
    fm = QFontMetricsF(f, ecrit)
    p.drawText(QPointF(zone.left(), zone.top() + fm.ascent()), fm.elidedText(titre, Qt.TextElideMode.ElideRight, zone.width()))
    f2 = QFont()
    f2.setPointSizeF(9.5)
    p.setFont(f2)
    fm2 = QFontMetricsF(f2, ecrit)
    p.drawText(QPointF(zone.left(), zone.top() + fm.height() + fm2.ascent()), fm2.elidedText(artiste, Qt.TextElideMode.ElideRight, zone.width()))
    liste_haut = zone.top() + fm.height() + fm2.height() + 3 * mm
    n = max(1, len(pistes))
    colonnes = 2 if n > 14 else 1
    lignes = math.ceil(n / colonnes)
    dispo = zone.bottom() - liste_haut
    pt = max(5.5, min(10.0, dispo / mm / (lignes * 1.3 * 0.3528)))
    f3 = QFont()
    f3.setPointSizeF(pt)
    p.setFont(f3)
    fm3 = QFontMetricsF(f3, ecrit)
    larg_col = zone.width() / colonnes
    for i, t in enumerate(pistes):
        c, l = divmod(i, lignes)
        x = zone.left() + c * larg_col
        y = liste_haut + l * fm3.height() * 1.3 + fm3.ascent()
        duree = _duree_piste(t.get("duree"))
        p.drawText(QPointF(x, y), "%02d" % (i + 1))
        maxi = larg_col - fm3.horizontalAdvance("00  ") - fm3.horizontalAdvance(duree) - 6 * mm * (1 if colonnes > 1 else 0) - 2 * mm
        p.drawText(QPointF(x + fm3.horizontalAdvance("00  "), y), fm3.elidedText(t.get("titre") or (cd_rip.PISTE + " %02d") % (i + 1), Qt.TextElideMode.ElideRight, maxi))
        p.drawText(QPointF(x + larg_col - fm3.horizontalAdvance(duree) - (6 * mm if colonnes > 1 else 0), y), duree)
    # tranches : titre écrit à la verticale
    f4 = QFont()
    f4.setPointSizeF(8)
    p.setFont(f4)
    fm4 = QFontMetricsF(f4, ecrit)
    texte_tranche = fm4.elidedText("%s — %s" % (artiste, titre) if artiste else titre, Qt.TextElideMode.ElideRight, (dos.height() - 12 * mm))
    for cote, x_centre in ((-90, 15 + 3), (90, 15 + 150 - 3)):
        p.save()
        p.translate(x_centre * mm, 145 * mm + dos.height() / 2)
        p.rotate(cote)
        p.drawText(QPointF(-fm4.horizontalAdvance(texte_tranche) / 2, fm4.ascent() / 2 - fm4.descent() / 2), texte_tranche)
        p.restore()
    # --- repères de découpe
    stylo = QPen(QColor(120, 120, 120))
    stylo.setStyle(Qt.PenStyle.DashLine)
    stylo.setWidthF(0.6)
    p.setPen(stylo)
    for r in (avant, dos):
        p.drawRect(r)
    p.setPen(QColor(120, 120, 120))
    f5 = QFont()
    f5.setPointSizeF(7)
    p.setFont(f5)
    p.drawText(QPointF(15 * mm, 11 * mm), "Face avant (12 × 12 cm) : à découper suivant le trait")
    p.drawText(QPointF(15 * mm, 141 * mm), "Dos du boîtier (15 × 11,8 cm) : les 6 mm de chaque côté se plient pour la tranche")
    p.end()
    return chemin


def nom_pochette_pdf(dossier, infos):
    base = nettoyer_nom("%s - %s" % (infos.get("artiste") or "CD", infos.get("album") or "audio")) + " (pochette).pdf"
    return cd_rip.nom_libre(os.path.join(dossier, base))


# ───────────────────────── fenêtres ─────────────────────────
def pistes_de_extraction(res, infos):
    """Pistes à graver d'après le résultat d'une extraction réussie : [{"fichier", "titre", "artiste", "duree"}]."""
    titres = {p["n"]: p for p in infos["pistes"]}
    sect = res.get("secteurs", {})
    out = []
    for fichier, n in zip(res["ok"], res.get("numeros", []), strict=False):
        t = titres.get(n, {})
        out.append({"fichier": fichier, "titre": t.get("titre") or (cd_rip.PISTE + " %02d") % n, "artiste": t.get("artiste") or infos.get("artiste", ""),
                    "duree": sect.get(n, 0) / 75})
    return out


def choisir_graveur(device_source=None, liste=None):
    """Graveur à utiliser : le lecteur d'où vient le CD s'il grave, sinon le premier graveur trouvé ; None s'il n'y en a pas."""
    liste = graveurs() if liste is None else liste
    if not liste:
        return None
    for g in liste:
        if g["device"] == device_source:
            return g["device"]
    return liste[0]["device"]


def _qt():
    from PyQt6 import QtCore, QtGui, QtWidgets
    return QtCore, QtGui, QtWidgets


def graver_avec_dialogue(parent, device, pistes, infos, reglages):
    """Dialogue de gravure : contrôle du disque (avec « Réessayer »), barre de progression, bilan. Renvoie True si gravé."""
    QtCore, _QtGui, QtWidgets = _qt()
    QThread, pyqtSignal = QtCore.QThread, QtCore.pyqtSignal
    besoin = total_secteurs([p.get("duree", 0) for p in pistes])
    while True:
        try:
            etat = etat_disque(device)
        except ErreurCD as e:
            QtWidgets.QMessageBox.warning(parent, "Graver un CD audio", str(e))
            return False
        ok, msg = controle_disque(etat, besoin)
        if ok:
            break
        boite = QtWidgets.QMessageBox(parent)
        boite.setIcon(QtWidgets.QMessageBox.Icon.Information)
        boite.setWindowTitle("Graver un CD audio")
        boite.setText(msg)
        b_re = boite.addButton("Réessayer", QtWidgets.QMessageBox.ButtonRole.AcceptRole)
        boite.addButton("Annuler", QtWidgets.QMessageBox.ButtonRole.RejectRole)
        boite.exec()
        if boite.clickedButton() is not b_re:
            return False

    class Travail(QThread):
        progres = pyqtSignal(float, str)
        fini = pyqtSignal(object, object)

        def __init__(self):
            super().__init__()
            self.stop = False

        def run(self):
            try:
                self.fini.emit(graver_cd(device, pistes, infos, reglages, lambda f, m: self.progres.emit(f, m or ""), lambda: self.stop), None)
            except ErreurCD as e:
                self.fini.emit(None, str(e))
            except Exception as e:                                      # noqa: BLE001
                self.fini.emit(None, "Erreur inattendue : %s" % e)

    d = QtWidgets.QDialog(parent)
    d.setWindowTitle("Graver un CD audio — Boîte à outils Dolphin")
    d.resize(520, 150)
    v = QtWidgets.QVBoxLayout(d)
    statut = QtWidgets.QLabel("Préparation…")
    statut.setWordWrap(True)
    v.addWidget(statut)
    barre = QtWidgets.QProgressBar()
    barre.setRange(0, 1000)
    v.addWidget(barre)
    b = QtWidgets.QPushButton("Annuler")
    v.addWidget(b)
    try:
        from outils_commun import info_bulle
        info_bulle(b, "Arrête la gravure. Un CD interrompu en cours d'écriture est inutilisable.")
    except Exception:                                                   # noqa: BLE001
        pass
    t = Travail()
    resultat = {}
    t.progres.connect(lambda f, m: (barre.setValue(int(f * 1000)), statut.setText(m) if m else None))

    def fin(res, err):
        resultat["res"], resultat["err"] = res, err
        d.accept()
    t.fini.connect(fin)
    b.clicked.connect(lambda: (setattr(t, "stop", True), statut.setText("Arrêt en cours…")))
    t.start()
    d.exec()
    t.wait(10000)
    QtWidgets.QApplication.processEvents()          # reçoit le résultat si le dialogue a été fermé avant la fin
    if resultat.get("err"):
        QtWidgets.QMessageBox.warning(parent, "Graver un CD audio", resultat["err"])
        return False
    res = resultat.get("res")
    if res is None:
        return False
    if res["controle"]:
        QtWidgets.QMessageBox.information(parent, "Graver un CD audio", "Copie terminée : le CD est gravé et sa table des pistes est correcte.")
    else:
        QtWidgets.QMessageBox.warning(parent, "Graver un CD audio", "La gravure s'est terminée, mais le contrôle signale un problème : %s.\n"
                                      "Essayez le CD dans un lecteur avant de l'adopter." % res["message"])
    return True


def main(argv):
    QtCore, QtGui, QtWidgets = _qt()
    Qt = QtCore.Qt
    from outils_commun import info_bulle, logo_boite, couleur
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    logo_boite(app)
    W = QtWidgets

    class Recherche(QtCore.QThread):
        fini = QtCore.pyqtSignal(object)

        def __init__(self, artiste, album, nb):
            super().__init__()
            self.a = (artiste, album, nb)

        def run(self):
            try:
                albums = chercher_album(*self.a)
                for a in albums[:1]:
                    a["pochette_octets"] = cd_rip.pochette_pour(albums, a)
                self.fini.emit(albums)
            except Exception:                                           # noqa: BLE001
                self.fini.emit([])

    class Fenetre(W.QDialog):
        def __init__(self, chemins):
            super().__init__()
            self.pistes, self.pochette, self.albums, self.thread = [], None, [], None
            self.setWindowTitle("Graver un CD audio — Boîte à outils Dolphin")
            self.resize(720, 700)
            v = W.QVBoxLayout(self)
            v.addWidget(W.QLabel("<b style='font-size:15px'>Graver un CD audio</b><br><span style='color:" + couleur("muet") + "'>Ajoutez de la musique, vérifiez les titres, puis gravez.</span>"))
            h = W.QHBoxLayout()
            self.img = W.QLabel("pochette")
            self.img.setFixedSize(110, 110)
            self.img.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.img.setStyleSheet("background:#ddd; border:1px solid #bbb;")
            h.addWidget(self.img)
            f = W.QFormLayout()
            self.artiste, self.album, self.annee = W.QLineEdit(), W.QLineEdit(), W.QLineEdit()
            info_bulle(self.artiste, "Nom de l'artiste, écrit sur le CD (CD-Text) et sur la pochette.")
            info_bulle(self.album, "Titre de l'album, écrit sur le CD (CD-Text) et sur la pochette.")
            info_bulle(self.annee, "Année de l'album (facultatif).")
            f.addRow("Artiste :", self.artiste)
            f.addRow("Album :", self.album)
            f.addRow("Année :", self.annee)
            h.addLayout(f, 1)
            v.addLayout(h)
            lig = W.QHBoxLayout()
            self.b_fichiers, self.b_dossier = W.QPushButton("Ajouter des fichiers…"), W.QPushButton("Ajouter un dossier…")
            self.b_retirer, self.b_haut, self.b_bas = W.QPushButton("Retirer"), W.QPushButton("Monter"), W.QPushButton("Descendre")
            for b, tip in ((self.b_fichiers, "Ajoute des fichiers audio (FLAC, MP3, WAV…) pris sur l'ordinateur."),
                           (self.b_dossier, "Ajoute tous les fichiers audio d'un dossier, par exemple un album déjà extrait."),
                           (self.b_retirer, "Retire de la liste les pistes sélectionnées (les fichiers ne sont pas effacés)."),
                           (self.b_haut, "Remonte la piste sélectionnée d'un cran."), (self.b_bas, "Descend la piste sélectionnée d'un cran.")):
                info_bulle(b, tip)
                lig.addWidget(b)
            lig.addStretch()
            v.addLayout(lig)
            self.table = W.QTableWidget(0, 4)
            self.table.setAlternatingRowColors(True)
            self.table.setHorizontalHeaderLabels(["N°", "Titre", "Artiste", "Durée"])
            self.table.verticalHeader().hide()
            self.table.setColumnWidth(0, 40)
            self.table.setColumnWidth(3, 70)
            self.table.horizontalHeader().setSectionResizeMode(1, W.QHeaderView.ResizeMode.Stretch)
            self.table.horizontalHeader().setSectionResizeMode(2, W.QHeaderView.ResizeMode.Stretch)
            self.table.setSelectionBehavior(W.QAbstractItemView.SelectionBehavior.SelectRows)
            info_bulle(self.table, "Les pistes dans l'ordre de gravure. Double-cliquez sur un titre ou un artiste pour le corriger.")
            v.addWidget(self.table, 1)
            self.capacite = W.QLabel("")
            v.addWidget(self.capacite)
            lig2 = W.QHBoxLayout()
            self.b_chercher, self.b_image, self.b_pdf = (W.QPushButton("Chercher les infos de l'album"), W.QPushButton("Choisir une pochette…"),
                                                         W.QPushButton("Pochette PDF seule…"))
            for b, tip in ((self.b_chercher, "Cherche sur Internet le nom exact de l'album, les titres et la pochette, pour qu'ils s'affichent sur le CD."),
                           (self.b_image, "Choisit vous-même l'image de la pochette (JPG ou PNG)."),
                           (self.b_pdf, "Crée seulement le PDF de la pochette à imprimer, sans graver.")):
                info_bulle(b, tip)
                lig2.addWidget(b)
            lig2.addStretch()
            v.addLayout(lig2)
            self.etat = W.QLabel("")
            self.etat.setWordWrap(True)
            v.addWidget(self.etat)
            self.c_pdf = W.QCheckBox("Créer la pochette PDF à imprimer (dans le dossier de la musique)")
            self.c_pdf.setChecked(True)
            self.c_ejecter = W.QCheckBox("Éjecter le CD à la fin")
            self.c_ejecter.setChecked(True)
            self.c_cdtext = W.QCheckBox("Écrire les titres sur le CD (CD-Text, affichés par les lecteurs qui le gèrent)")
            self.c_cdtext.setChecked(True)
            info_bulle(self.c_pdf, "Crée un PDF avec la face avant et le dos du boîtier (liste des pistes), à imprimer et découper.")
            info_bulle(self.c_ejecter, "Ouvre le tiroir quand la gravure est terminée et réussie.")
            info_bulle(self.c_cdtext, "Écrit l'album, l'artiste et les titres sur le disque. Tous les lecteurs ne les affichent pas.")
            for c in (self.c_pdf, self.c_cdtext, self.c_ejecter):
                v.addWidget(c)
            lv = W.QHBoxLayout()
            self.vitesse = W.QComboBox()
            self.vitesse.addItem("Automatique", None)
            self.vitesse.addItem("Lente (la plus compatible)", 4)
            info_bulle(self.vitesse, "Une gravure lente est parfois mieux lue par les vieux autoradios et chaînes hi-fi.")
            lv.addWidget(W.QLabel("Vitesse :"))
            lv.addWidget(self.vitesse)
            lv.addStretch()
            v.addLayout(lv)
            bas = W.QHBoxLayout()
            bas.addStretch()
            self.b_annuler, self.b_go = W.QPushButton("Fermer"), W.QPushButton("Graver le CD")
            self.b_go.setObjectName("primary")
            self.b_go.setDefault(True)
            info_bulle(self.b_annuler, "Ferme la fenêtre.")
            info_bulle(self.b_go, "Convertit les pistes et grave un CD audio sur un CD vierge.")
            bas.addWidget(self.b_annuler)
            bas.addWidget(self.b_go)
            v.addLayout(bas)
            self.b_fichiers.clicked.connect(self._choisir_fichiers)
            self.b_dossier.clicked.connect(self._choisir_dossier)
            self.b_retirer.clicked.connect(self._retirer)
            self.b_haut.clicked.connect(lambda: self._deplacer(-1))
            self.b_bas.clicked.connect(lambda: self._deplacer(1))
            self.b_chercher.clicked.connect(self._chercher)
            self.b_image.clicked.connect(self._choisir_image)
            self.b_pdf.clicked.connect(self._pdf_seul)
            self.b_go.clicked.connect(self._graver)
            self.b_annuler.clicked.connect(self.reject)
            self.table.itemChanged.connect(self._modifie)
            self.graveur = choisir_graveur()
            if not cdrdao_present():
                self.etat.setText("<span style='color:" + couleur("erreur") + "'>Le programme de gravure (cdrdao) n'est pas installé : relancez l'installeur. La pochette PDF reste disponible.</span>")
                self.b_go.setEnabled(False)
            elif not self.graveur:
                self.etat.setText("<span style='color:" + couleur("erreur") + "'>Aucun graveur de CD détecté : la gravure est grisée. La pochette PDF reste disponible.</span>")
                self.b_go.setEnabled(False)
            if chemins:
                self.ajouter(lister_audio(chemins))
            self._rafraichir()

        # --- liste
        def ajouter(self, fichiers):
            connus = {p["fichier"] for p in self.pistes}
            nouveaux = [lire_tags(f) for f in fichiers if f not in connus]
            if not nouveaux:
                return
            premier = not self.pistes
            self.pistes = (trier_pistes(self.pistes + nouveaux) if premier else self.pistes + nouveaux)
            if premier or not self.album.text():
                infos = infos_depuis_pistes(self.pistes)
                for champ, k in ((self.artiste, "artiste"), (self.album, "album"), (self.annee, "annee")):
                    if not champ.text():
                        champ.setText(infos[k])
            if self.pochette is None:
                self.pochette = pochette_des_fichiers(self.pistes)
            self._rafraichir()

        def _rafraichir(self):
            self.table.blockSignals(True)
            self.table.setRowCount(len(self.pistes))
            for i, p in enumerate(self.pistes):
                for col, txt, edit in ((0, "%02d" % (i + 1), False), (1, p["titre"], True), (2, p["artiste"], True), (3, _duree_piste(p["duree"]), False)):
                    it = W.QTableWidgetItem(txt)
                    if not edit:
                        it.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
                    self.table.setItem(i, col, it)
            self.table.blockSignals(False)
            txt, trop = resume_capacite([p["duree"] for p in self.pistes])
            self.capacite.setText(("<span style='color:" + couleur("erreur") + "'>%s</span>" % txt) if trop else txt)
            pm = QtGui.QPixmap()
            if self.pochette and pm.loadFromData(self.pochette):
                self.img.setPixmap(pm.scaled(110, 110, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
            else:
                self.img.setPixmap(QtGui.QPixmap())
                self.img.setText("pas de pochette")
            ok_graver = bool(self.pistes) and not trop and self.graveur is not None and cdrdao_present()
            self.b_go.setEnabled(ok_graver)
            self.b_pdf.setEnabled(bool(self.pistes))

        def _modifie(self, item):
            if item.row() < len(self.pistes) and item.column() in (1, 2):
                self.pistes[item.row()]["titre" if item.column() == 1 else "artiste"] = item.text()

        def _choisir_fichiers(self):
            fs, _ = W.QFileDialog.getOpenFileNames(self, "Ajouter des fichiers audio", os.path.expanduser("~/Musique"),
                                                   "Audio (%s)" % " ".join("*" + e for e in EXT_AUDIO))
            if fs:
                self.ajouter(lister_audio(fs))

        def _choisir_dossier(self):
            d = W.QFileDialog.getExistingDirectory(self, "Ajouter un dossier", os.path.expanduser("~/Musique"))
            if d:
                self.ajouter(lister_audio([d]))

        def _retirer(self):
            lignes = sorted({i.row() for i in self.table.selectedIndexes()}, reverse=True)
            for r in lignes:
                if r < len(self.pistes):
                    del self.pistes[r]
            self._rafraichir()

        def _deplacer(self, sens):
            lignes = sorted({i.row() for i in self.table.selectedIndexes()})
            if len(lignes) != 1:
                return
            r, n = lignes[0], lignes[0] + sens
            if 0 <= n < len(self.pistes):
                self.pistes[r], self.pistes[n] = self.pistes[n], self.pistes[r]
                self._rafraichir()
                self.table.selectRow(n)

        # --- infos, pochette
        def _infos(self):
            return {"artiste": self.artiste.text().strip(), "album": self.album.text().strip(), "annee": self.annee.text().strip()}

        def _chercher(self):
            if not self.pistes:
                self.etat.setText("Ajoutez d'abord de la musique.")
                return
            i = self._infos()
            if not i["album"] and not i["artiste"]:
                self.etat.setText("Indiquez au moins le nom de l'album ou de l'artiste, puis cliquez de nouveau.")
                return
            self.b_chercher.setEnabled(False)
            self.etat.setText("Recherche en cours…")
            self.thread = Recherche(i["artiste"], i["album"], len(self.pistes))
            self.thread.fini.connect(self._recherche_finie)
            self.thread.start()

        def _recherche_finie(self, albums):
            self.b_chercher.setEnabled(True)
            self.albums = albums
            if not albums:
                self.etat.setText("Aucun album ne correspond (même nombre de pistes) : %s. Corrigez les noms à la main si besoin." % (
                    "le service n'a pas répondu" if cd_rip.derniere_erreur else "vérifiez l'orthographe"))
                return
            noms = [a["libelle"] for a in albums]
            choix = noms[0]
            if len(noms) > 1:
                choix, ok_ = W.QInputDialog.getItem(self, "Chercher les infos de l'album", "Plusieurs albums correspondent :", noms, 0, False)
                if not ok_:
                    self.etat.setText("")
                    return
            a = albums[noms.index(choix)]
            if "pochette_octets" not in a:
                a["pochette_octets"] = cd_rip.pochette_pour(albums, a)
            self.artiste.setText(a["artiste"])
            self.album.setText(a["album"])
            self.annee.setText(a["annee"])
            for p, t in zip(self.pistes, a["pistes"], strict=False):
                p["titre"], p["artiste"] = t["titre"], t.get("artiste") or a["artiste"]
            if a.get("pochette_octets"):
                self.pochette = a["pochette_octets"]
            self._rafraichir()
            self.etat.setText("<span style='color:" + couleur("ok") + "'>✓ Informations appliquées</span>" + (
                "" if a.get("pochette_octets") else "<br>Pas de pochette trouvée : « Choisir une pochette… » permet d'en indiquer une."))

        def _choisir_image(self):
            f, _ = W.QFileDialog.getOpenFileName(self, "Choisir une pochette", os.path.expanduser("~"), "Images (*.jpg *.jpeg *.png)")
            if not f:
                return
            try:
                with open(f, "rb") as fh:
                    data = fh.read(8_000_000)
            except OSError as e:
                W.QMessageBox.warning(self, "Pochette", "Lecture impossible : %s" % e)
                return
            if not (data[:3] == b"\xff\xd8\xff" or data[:8] == b"\x89PNG\r\n\x1a\n"):
                W.QMessageBox.warning(self, "Pochette", "Ce fichier n'est pas une image JPG ou PNG.")
                return
            self.pochette = data
            self._rafraichir()

        def _dossier_pochette(self):
            d = os.path.dirname(self.pistes[0]["fichier"]) if self.pistes else os.path.expanduser("~")
            return d if os.access(d, os.W_OK) else os.path.expanduser("~")

        def _faire_pdf(self, dossier):
            infos = self._infos()
            chemin = nom_pochette_pdf(dossier, infos)
            creer_pochette_pdf(chemin, infos, self.pistes, self.pochette)
            return chemin

        def _pdf_seul(self):
            d = W.QFileDialog.getExistingDirectory(self, "Où enregistrer la pochette PDF ?", self._dossier_pochette())
            if not d:
                return
            try:
                chemin = self._faire_pdf(d)
            except Exception as e:                                       # noqa: BLE001
                W.QMessageBox.warning(self, "Pochette", "Création impossible : %s" % e)
                return
            self.etat.setText("Pochette enregistrée : %s" % chemin)

        # --- gravure
        def _graver(self):
            if not self.pistes:
                return
            infos = self._infos()
            for p in self.pistes:
                p["artiste"] = p["artiste"] or infos["artiste"]
            reg = {"vitesse": self.vitesse.currentData(), "ejecter": self.c_ejecter.isChecked(), "cdtext": self.c_cdtext.isChecked()}
            if self.c_pdf.isChecked():
                try:
                    self.etat.setText("Pochette enregistrée : %s" % self._faire_pdf(self._dossier_pochette()))
                except Exception as e:                                   # noqa: BLE001
                    self.etat.setText("Pochette non créée (%s)." % e)
            graver_avec_dialogue(self, self.graveur, [dict(p) for p in self.pistes], infos, reg)

        def closeEvent(self, e):
            if self.thread is not None and self.thread.isRunning():
                self.thread.wait(8000)
            super().closeEvent(e)

    fen = Fenetre(argv[1:])
    fen.exec()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
