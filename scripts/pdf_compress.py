#!/usr/bin/env python3
"""
Compression de PDF par niveaux (Légère, Moyenne, Forte, Maximale), partagée
par l'éditeur de PDF et la fusion de PDF du clic droit.

Usage : pdf_compress.py entrée.pdf sortie.pdf niveau
  niveau = legere | moyenne | forte | maximale
Affiche "taille_avant taille_après" (octets) et renvoie 0 si la sortie est
plus petite que l'entrée ; renvoie 1 sinon (la sortie n'est alors pas créée).

La définition des images est exprimée pour une page A4 : sur un PDF dont les
pages sont plus petites (ex. un scan placé sur une page de 241 x 331 pt), la
définition demandée à ghostscript est augmentée en proportion, sinon les images
seraient réduites à quelques centaines de pixels.
"""
import os
import re
import subprocess
import sys

# niveau : (définition en ppp pour une page A4, facteur de qualité JPEG
#           ghostscript - plus petit = meilleure qualité, libellé)
LEVELS = {
    "legere":   (300, 0.15, "Légère"),
    "moyenne":  (200, 0.40, "Moyenne"),
    "forte":    (150, 0.76, "Forte"),
    "maximale": (100, 1.30, "Maximale"),
}
LEVEL_ORDER = ["legere", "moyenne", "forte", "maximale"]
LEVEL_DESCRIPTIONS = {
    "legere": "300 ppp, qualité très haute - perte invisible, gain modeste",
    "moyenne": "200 ppp - texte et écriture restent nets, bon compromis",
    "forte": "150 ppp - lisible à l'écran et à l'impression, moins fin en zoom",
    "maximale": "100 ppp - très léger, flou en zoom : pour un envoi par mail",
}
A4_LONG_PT = 842.0


def smallest_long_side(pdf_path):
    """Plus petit grand côté (en points) parmi les pages, ou None."""
    try:
        info = subprocess.run(["pdfinfo", pdf_path], capture_output=True, text=True, timeout=30).stdout
        m = re.search(r"^Pages:\s+(\d+)", info, re.M)
        if not m:
            return None
        n = int(m.group(1))
        sizes = subprocess.run(["pdfinfo", "-f", "1", "-l", str(n), pdf_path],
                               capture_output=True, text=True, timeout=60).stdout
        longs = [max(float(w), float(h)) for w, h in
                 re.findall(r"^Page\s+\d+\s+size:\s+([\d.]+)\s+x\s+([\d.]+)", sizes, re.M)]
        return min(longs) if longs else None
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return None


def gs_command(src, dst, level):
    dpi, q, _label = LEVELS[level]
    small = smallest_long_side(src)
    factor = 1.0
    if small and small < A4_LONG_PT:
        factor = min(4.0, A4_LONG_PT / small)
    eff = int(round(dpi * factor))
    dict_q = (f"<< /ColorACSImageDict << /QFactor {q} /Blend 1 /HSamples [1 1 1 1] /VSamples [1 1 1 1] >> "
              f"/GrayACSImageDict << /QFactor {q} /Blend 1 /HSamples [1 1 1 1] /VSamples [1 1 1 1] >> >> "
              "setdistillerparams")
    return ["gs", "-q", "-dNOPAUSE", "-dBATCH", "-sDEVICE=pdfwrite", "-dCompatibilityLevel=1.5",
            f"-sOutputFile={dst}",
            "-dDownsampleColorImages=true", "-dColorImageDownsampleType=/Bicubic",
            f"-dColorImageResolution={eff}", "-dColorImageDownsampleThreshold=1.0",
            "-dDownsampleGrayImages=true", "-dGrayImageDownsampleType=/Bicubic",
            f"-dGrayImageResolution={eff}", "-dGrayImageDownsampleThreshold=1.0",
            "-dAutoFilterColorImages=false", "-dColorImageFilter=/DCTEncode",
            "-dAutoFilterGrayImages=false", "-dGrayImageFilter=/DCTEncode",
            "-c", dict_q, "-f", src]


def _page_count(pdf_path):
    try:
        info = subprocess.run(["pdfinfo", pdf_path], capture_output=True, text=True, timeout=30).stdout
        m = re.search(r"^Pages:\s+(\d+)", info, re.M)
        return int(m.group(1)) if m else 0
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return 0


def _run_with_progress(cmd, src, timeout, progress):
    """Lance ghostscript sans l'option silencieuse : il écrit « Page N » à chaque
    page traitée, ce qui donne un avancement réel (progress(fraction 0-1))."""
    import time
    total = _page_count(src) or 1
    cmd = [c for c in cmd if c != "-q"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, errors="replace")
    t0 = time.time()
    for line in proc.stdout:
        m = re.match(r"\s*Page\s+(\d+)", line)
        if m:
            progress(int(m.group(1)) / total)
        if time.time() - t0 > timeout:
            proc.kill()
            raise subprocess.TimeoutExpired(cmd, timeout)
    proc.wait()
    return subprocess.CompletedProcess(cmd, proc.returncode)


def compress(src, dst, level, timeout=600, progress=None):
    """Compresse src vers dst. Renvoie (réussi, taille_avant, taille_après) ;
    dst n'est créé que si le résultat est plus petit."""
    if level not in LEVELS:
        level = "moyenne"
    before = os.path.getsize(src)
    tmp = dst + ".tmp-compress.pdf"
    try:
        if progress is None:
            res = subprocess.run(gs_command(src, tmp, level), capture_output=True, timeout=timeout)
        else:
            res = _run_with_progress(gs_command(src, tmp, level), src, timeout, progress)
    except (OSError, subprocess.TimeoutExpired):
        res = None
    after = os.path.getsize(tmp) if os.path.isfile(tmp) else None
    if res is not None and res.returncode == 0 and after and after < before:
        os.replace(tmp, dst)
        return True, before, after
    if os.path.isfile(tmp):
        os.remove(tmp)
    return False, before, before


def main(argv):
    if len(argv) != 4:
        print("Usage : pdf_compress.py entrée.pdf sortie.pdf legere|moyenne|forte|maximale", file=sys.stderr)
        return 2
    ok, before, after = compress(argv[1], argv[2], argv[3])
    print(before, after)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
