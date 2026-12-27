#!/usr/bin/env python3
"""Construit l'AppImage de l'Éditeur de PDF avancé : Python autonome, PyQt6, PyMuPDF, ocrmypdf, Tesseract (toutes les langues),
Poppler, qpdf, Ghostscript, ImageMagick et LibreOffice, avec leurs bibliothèques. Usage : python3 construire_appimage.py VERSION"""
import sys, os, re, shutil, subprocess, glob

RACINE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(RACINE, "src") if os.path.isdir(os.path.join(RACINE, "src", "scripts")) else RACINE   # dépôt : tout à plat ; espace de travail : dossier src/
APPDIR = os.path.join(RACINE, "AppDir")
VERSION = sys.argv[1] if len(sys.argv) > 1 else "0.1.0"
PY = "3.13"
AVEC_LIBREOFFICE = False          # trop lourd : l'AppImage doit rester sous ~200 Mo
LANGUES_OCR = ("fra", "eng", "osd")
IMAGEMAGICK = os.path.join(RACINE, "outils", "imagemagick", "usr")          # résultat de construire_imagemagick.sh
EXCLURE = re.compile(r"^(libc\.so|libm\.so|libdl\.so|librt\.so|libpthread\.so|libutil\.so|libresolv\.so|libnsl\.so|ld-linux|linux-vdso|"
                     r"libGL\.so|libGLX|libGLdispatch|libOpenGL|libEGL|libdrm|libgbm|libnvidia|libcuda|libasound|libpulse|libpam|libcrypt\.so)")


def sh(cmd, **k):
    print("+", cmd if isinstance(cmd, str) else " ".join(cmd)); subprocess.run(cmd, shell=isinstance(cmd, str), check=True, **k)


def deps(fichier):
    r = subprocess.run(["ldd", fichier], capture_output=True, text=True)
    out = []
    for l in r.stdout.splitlines():
        m = re.match(r"\s*(\S+) => (/\S+)", l)
        if m and not EXCLURE.match(m.group(1)):
            out.append(m.group(2))
    return out


def copier_libs(fichiers, dest_lib, deja):
    file_ = list(fichiers)
    while file_:
        f = file_.pop()
        for d in deps(f):
            if os.path.realpath(d).startswith(APPDIR + os.sep): continue   # déjà dans l'AppImage (Qt, LibreOffice) : pas de doublon
            nom = os.path.basename(d)
            if nom in deja: continue
            deja.add(nom)
            shutil.copy2(os.path.realpath(d), os.path.join(dest_lib, nom))
            file_.append(d)


QT_GARDER = {"Core", "Gui", "Widgets", "PrintSupport", "Svg", "DBus"}


def alleger(u, sp):
    """Retire ce que l'éditeur n'utilise pas (modules Qt, QML, traductions, aides de développement, tests…)."""
    pq = os.path.join(sp, "PyQt6")
    for n in os.listdir(pq):
        m = re.match(r"Qt(\w+)\.(abi3\.so|pyi)$", n)
        if m and m.group(1) not in QT_GARDER: os.remove(os.path.join(pq, n))
        elif n.endswith(".pyi"): os.remove(os.path.join(pq, n))
    q6 = os.path.join(pq, "Qt6")
    for d in ("qml", "metatypes", "resources", "libexec", "modules", "bin"):
        shutil.rmtree(os.path.join(q6, d), ignore_errors=True)
    tr = os.path.join(q6, "translations")                 # on ne garde que le français de Qt (boutons Oui, Non, Annuler…)
    if os.path.isdir(tr):
        for n in os.listdir(tr):
            if n not in ("qtbase_fr.qm", "qt_fr.qm"):
                os.remove(os.path.join(tr, n))
    lib = os.path.join(q6, "lib")
    for n in os.listdir(lib):
        m = re.match(r"libQt6(\w+?)\.so", n)
        if not m: shutil.rmtree(os.path.join(lib, n), ignore_errors=True) if os.path.isdir(os.path.join(lib, n)) else None; continue
        base = m.group(1)
        if base not in QT_GARDER | {"XcbQpa", "WaylandClient", "WaylandEglClientHwIntegration", "OpenGL", "EglFSDeviceIntegration"} - {"EglFSDeviceIntegration"}:
            os.remove(os.path.join(lib, n))
    pl = os.path.join(q6, "plugins")
    for n in os.listdir(pl):
        if n not in ("platforms", "imageformats", "iconengines", "platformthemes", "xcbglintegrations", "wayland-decoration-client",
                     "wayland-graphics-integration-client", "wayland-shell-integration", "platforminputcontexts", "tls",
                     "printsupport"):                 # printsupport : liste des imprimantes (CUPS)
            shutil.rmtree(os.path.join(pl, n), ignore_errors=True)
    for n in glob.glob(os.path.join(pl, "platforms", "*")):
        if not any(k in n for k in ("xcb", "wayland", "offscreen", "minimal")): os.remove(n)
    # paquets Python inutiles ou de développement
    for dossier, noms, _ in os.walk(os.path.join(u, "lib")):
        for n in list(noms):
            if n in ("__pycache__", "tests", "test", "testing", "include") and "libreoffice" not in dossier:
                shutil.rmtree(os.path.join(dossier, n), ignore_errors=True)
    for n in glob.glob(sp + "/*.dist-info") + glob.glob(sp + "/pip*") + glob.glob(sp + "/_distutils_hack*"):
        shutil.rmtree(n, ignore_errors=True) if os.path.isdir(n) else os.remove(n)
    for n in ("onnxruntime", "networkx", "pymupdf4llm", "flatbuffers", "numpy", "numpy.libs", "pypdfium2_cli", "pypdfium2_cfg"):
        shutil.rmtree(os.path.join(sp, n), ignore_errors=True)
    # symboles de débogage
    for dossier, _, noms in os.walk(u):
        for n in noms:
            p = os.path.join(dossier, n)
            if os.path.islink(p) or not os.path.isfile(p): continue
            if n.startswith(("python", "libpython")): continue      # le strip casse l'interpréteur
            if n.endswith(".so") or ".so." in n or dossier.endswith("/bin"):
                subprocess.run(["strip", "--strip-unneeded", p], capture_output=True)


def main():
    u = os.path.join(APPDIR, "usr")
    if os.path.isdir(u): shutil.rmtree(u)
    for d in ("bin", "lib", f"lib/python{PY}", "share/tessdata"):
        os.makedirs(os.path.join(u, d), exist_ok=True)
    deja = set()
    # --- application
    app = os.path.join(u, "share", "editeur-pdf-avance")
    if os.path.isdir(app): shutil.rmtree(app)
    shutil.copytree(os.path.join(SRC, "scripts"), app, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.copy2(os.path.join(RACINE, "Mode-d-emploi-Editeur-PDF-avance.pdf"), os.path.join(app, "Mode-d-emploi.pdf"))
    doc = os.path.join(u, "share", "doc", "editeur-pdf-avance")          # licence et sources des composants embarqués
    os.makedirs(doc, exist_ok=True)
    for n in ("LICENSE", "LICENCES-ET-SOURCES.md"):
        shutil.copy2(os.path.join(SRC, n), os.path.join(doc, n))
    # --- Python autonome
    shutil.copy2(f"/usr/local/bin/python{PY}", os.path.join(u, "bin", "python3"))
    stdlib = f"/usr/local/lib/python{PY}"
    cible = os.path.join(u, "lib", f"python{PY}")
    for n in os.listdir(stdlib):
        if n in ("site-packages", "test", "tests", "idlelib", "tkinter", "turtledemo", "__pycache__", "ensurepip", "config-3.13-x86_64-linux-gnu", "dist-packages"): continue
        s = os.path.join(stdlib, n)
        (shutil.copytree(s, os.path.join(cible, n), ignore=shutil.ignore_patterns("__pycache__", "test", "tests")) if os.path.isdir(s)
         else shutil.copy2(s, cible))
    sp = os.path.join(cible, "site-packages"); os.makedirs(sp, exist_ok=True)
    sh([sys.executable, "-m", "pip", "install", "--quiet", "--no-compile", "--target", sp, "PyQt6", "PyMuPDF", "ocrmypdf"])
    for d in glob.glob(sp + "/*.dist-info"): pass
    # --- outils
    outils = ["tesseract", "pdftoppm", "pdftotext", "pdfinfo", "pdftocairo", "pdfimages", "pdftohtml", "qpdf", "gs"]
    bins = []
    for o in outils:
        # Les VRAIS programmes (/usr/bin), jamais les petits lanceurs de /usr/local/bin qui renvoient vers le système.
        chemin = shutil.which(o, path="/usr/bin:/bin")
        if not chemin: print("ABSENT :", o); continue
        reel = os.path.realpath(chemin)
        with open(reel, "rb") as fh: tete = fh.read(4)
        if tete != b"\x7fELF":
            sys.exit(f"ERREUR : {o} ({reel}) n'est pas un programme compilé")
        with open(reel, "rb") as fh:
            if b"a wrapper for" in fh.read():
                sys.exit(f"ERREUR : {o} ({reel}) est un lanceur, pas le vrai programme")
        shutil.copy2(reel, os.path.join(u, "bin", o)); bins.append(reel)
    # ocrmypdf : lanceur qui passe par le Python embarqué
    with open(os.path.join(u, "bin", "ocrmypdf"), "w") as f:
        f.write('#!/bin/bash\nexec "$(dirname "$(readlink -f "$0")")/python3" -m ocrmypdf "$@"\n')
    os.chmod(os.path.join(u, "bin", "ocrmypdf"), 0o755)
    # tessdata (toutes les langues disponibles)
    for f in glob.glob("/usr/share/tesseract-ocr/5/tessdata/*"):
        if os.path.basename(f).split(".")[0] not in LANGUES_OCR + ("configs", "tessconfigs", "pdf"): continue
        d = os.path.join(u, "share", "tessdata", os.path.basename(f))
        shutil.copytree(f, d) if os.path.isdir(f) else shutil.copy2(f, d)
    # ghostscript : ressources
    for src, dst in (("/usr/share/ghostscript", "share/ghostscript"), ("/usr/share/color/icc", "share/color/icc")):
        if os.path.isdir(src): shutil.copytree(src, os.path.join(u, dst), dirs_exist_ok=True)
    # ImageMagick 7, compilé à part : programme, noms habituels (convert, identify), bibliothèques, configuration et règles
    shutil.copy2(os.path.join(IMAGEMAGICK, "bin", "magick"), os.path.join(u, "bin", "magick"))
    for n in ("convert", "identify"): os.symlink("magick", os.path.join(u, "bin", n))
    for f in glob.glob(os.path.join(IMAGEMAGICK, "lib", "libMagick*.so.*")):
        if os.path.islink(f): shutil.copy2(os.path.realpath(f), os.path.join(u, "lib", os.path.basename(f)))
    im = os.path.join(u, "share", "ImageMagick-7")
    for src in ("etc", "share"):
        shutil.copytree(os.path.join(IMAGEMAGICK, src, "ImageMagick-7"), im, dirs_exist_ok=True)
    shutil.copy2(os.path.join(SRC, "imagemagick-policy.xml"), os.path.join(im, "policy.xml"))
    # LibreOffice (Writer + Draw)
    if AVEC_LIBREOFFICE and os.path.isdir("/usr/lib/libreoffice"):
        shutil.copytree("/usr/lib/libreoffice", os.path.join(u, "lib", "libreoffice"), symlinks=True)
        lo = os.path.join(u, "lib", "libreoffice")
        # paquet Debian/Ubuntu : chemins absolus -> on les rend relatifs à l'AppImage
        reg = os.path.join(lo, "share", "registry")
        if os.path.islink(reg): os.remove(reg)
        shutil.copytree("/etc/libreoffice/registry", reg, symlinks=True, dirs_exist_ok=True)
        for rc in ("fundamentalrc", "bootstraprc", "sofficerc"):
            pr = os.path.join(lo, "program", rc)
            if os.path.isfile(pr):
                t = open(pr, encoding="utf-8").read()
                t = t.replace("BRAND_BASE_DIR=file:///usr/lib/libreoffice", "BRAND_BASE_DIR=${ORIGIN}/..")
                t = t.replace("xcsxcu:file:///etc/libreoffice/registry res:file:///etc/libreoffice/registry",
                              "xcsxcu:${BRAND_BASE_DIR}/share/registry res:${BRAND_BASE_DIR}/share/registry")
                t = t.replace("file:///usr/share/java/hsqldb1.8.0.jar", "")
                open(pr, "w", encoding="utf-8").write(t)
        with open(os.path.join(u, "bin", "soffice"), "w") as f:
            f.write('#!/bin/bash\nexec "$(dirname "$(readlink -f "$0")")/../lib/libreoffice/program/soffice" "$@"\n')
        os.chmod(os.path.join(u, "bin", "soffice"), 0o755)
    alleger(u, sp)
    # --- bibliothèques : celles de tous les exécutables et modules copiés
    elfs = [os.path.join(u, "bin", n) for n in os.listdir(os.path.join(u, "bin"))]
    for dossier, _, noms in os.walk(u):
        for n in noms:
            p = os.path.join(dossier, n)
            if (n.endswith(".so") or ".so." in n) and not os.path.islink(p): elfs.append(p)
    elfs = [e for e in elfs if os.path.isfile(e) and subprocess.run(["file", "-b", e], capture_output=True, text=True).stdout.startswith("ELF")]
    print(len(elfs), "fichiers binaires à examiner")
    copier_libs(elfs, os.path.join(u, "lib"), deja)
    # --- contrôle : sans cette bibliothèque, Qt ne démarre pas sur un système où elle n'est pas installée (ex. Linux Mint)
    for lib in ("libxcb-cursor.so.0",):
        if not os.path.exists(os.path.join(u, "lib", lib)):
            sys.exit(f"ERREUR : {lib} n'est pas dans l'AppImage (installer le paquet libxcb-cursor0 dans l'environnement de construction)")
    # --- lanceur
    shutil.copy2(os.path.join(SRC, "AppRun.modele"), os.path.join(APPDIR, "AppRun")); os.chmod(os.path.join(APPDIR, "AppRun"), 0o755)
    shutil.copy2(os.path.join(SRC, "verifier_systeme.sh"), os.path.join(APPDIR, "verifier_systeme.sh"))
    sortie = os.path.join(RACINE, f"Editeur-PDF-avance-{VERSION}-x86_64.AppImage")
    env = dict(os.environ, ARCH="x86_64")
    sh([os.path.join(RACINE, "outils", "appimagetool"), "--appimage-extract-and-run", "-n", "--comp", "zstd", "--mksquashfs-opt", "-Xcompression-level", "--mksquashfs-opt", "19", APPDIR, sortie], env=env)
    print(sortie, round(os.path.getsize(sortie) / 1e6), "Mo")


if __name__ == "__main__":
    main()
