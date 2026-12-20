"""LibreOffice en Flatpak : reconnu, lancé avec « flatpak run --command=libreoffice », et le bac à sable n'ouvre que les dossiers
de la conversion (document, sortie, profil). Le script de conversion en ODT fait de même."""
import os, subprocess, sys, tempfile
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(ICI, "..", "..", "scripts"))
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
import office
r = tempfile.mkdtemp(); vide = tempfile.mkdtemp()
ok(not office.flatpak_libreoffice(racine=r) and office.commande_libreoffice(["--headless"], path=vide, racine=r) is None, "rien d'installé : rien")
os.makedirs(r + "/var/lib/flatpak/app/org.libreoffice.LibreOffice/current")
ok(office.flatpak_libreoffice(racine=r) and office.libreoffice_present(path=vide, racine=r), "Flatpak (système) reconnu")
doc = tempfile.mkdtemp(); f = doc + "/lettre.docx"; open(f, "w").write("x"); sortie = tempfile.mkdtemp(); prof = tempfile.mkdtemp() + "/profil"
cmd = office.commande_libreoffice(["--headless", "-env:UserInstallation=file://" + prof, "--convert-to", "pdf", f, "--outdir", sortie], path=vide, racine=r)
ok(cmd[:3] == ["flatpak", "run", "--command=libreoffice"] and "org.libreoffice.LibreOffice" in cmd, "lancé par flatpak run --command=libreoffice")
acces = [a for a in cmd if a.startswith("--filesystem=")]
ok(sorted(acces) == sorted(["--filesystem=" + doc, "--filesystem=" + sortie, "--filesystem=" + prof]), "accès limité au document, à la sortie et au profil")
ok(os.path.isdir(prof), "profil créé")
c = tempfile.mkdtemp(); open(c + "/soffice", "w").write("#!/bin/sh\n"); os.chmod(c + "/soffice", 0o755)
ok(office.commande_libreoffice(["--headless"], path=c, racine=r) == [c + "/soffice", "--headless"], "paquet de la distribution préféré au Flatpak")
# script shell : faux flatpak qui note ses arguments
fb = tempfile.mkdtemp(); journal = fb + "/args"
open(fb + "/flatpak", "w").write('#!/bin/bash\nprintf "%%s\\n" "$@" > %s\n' % journal); os.chmod(fb + "/flatpak", 0o755)
script = os.path.join(ICI, "..", "..", "scripts", "convert_pdf_to_odt.sh")
src = open(script, encoding="utf-8").read()
debut = src.index("lo_flatpak() {"); fin = src.index("\n}\n", src.index("lo() {")) + 3
test = 'lo_bin="flatpak:org.libreoffice.LibreOffice"\n' + src[debut:fin] + 'lo --headless "-env:UserInstallation=file://%s" --convert-to odt "%s" --outdir "%s"\n' % (prof + "2", f, sortie)
env = dict(os.environ, PATH=fb + os.pathsep + os.environ["PATH"]); env.pop("APPDIR_EDITEUR", None)
subprocess.run(["bash", "-c", test], env=env, check=True)
a = open(journal).read().split("\n")
ok(a[:2] == ["run", "--command=libreoffice"] and "org.libreoffice.LibreOffice" in a, "script ODT : lancé par flatpak run")
ok({"--filesystem=" + doc, "--filesystem=" + sortie, "--filesystem=" + prof + "2"} <= set(a) and len([x for x in a if x.startswith("--filesystem")]) == 3,
   "script ODT : accès limité au document, à la sortie et au profil")
env["APPDIR_EDITEUR"] = "/tmp/x"
subprocess.run(["bash", "-c", test], env=env, check=True)
ok(open(journal).read().split("\n")[:2] == ["run", "--command=libreoffice"], "script ODT depuis l'AppImage : même lancement")

# Depuis l'éditeur : une seule fenêtre de progression (celle de l'éditeur), le script n'ouvre pas la sienne ; textes au « vous ».
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts", "convert_pdf_to_odt.sh"), encoding="utf-8").read()
ok('[ -n "${ODT_DEPUIS_EDITEUR:-}" ] && return' in src, "script ODT lancé par l'éditeur : pas de deuxième fenêtre « patientez »")
env_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts", "pdf_envoi.py"), encoding="utf-8").read()
ok('ODT_DEPUIS_EDITEUR="1"' in env_src and "Réponds " not in env_src, "l'éditeur le signale au script et vouvoie")

# Depuis l'éditeur (AppImage ou paquet) : LibreOffice reçoit le PATH du système, sans les programmes de l'éditeur
# (avec son python3 en tête du PATH, LibreOffice plantait : « std::bad_alloc »).
import subprocess as _sp
_fn = src[src.index("path_systeme() {"):]; _fn = _fn[:_fn.index("\n}\n") + 3]
_r = _sp.run(["bash", "-c", _fn + "path_systeme"], capture_output=True, text=True,
             env={"APPDIR_EDITEUR": "/opt/ed", "PATH": "/opt/ed/usr/bin:/usr/bin:/opt/ed:/bin"})
ok(_r.stdout == "/usr/bin:/bin", "PATH du système pour LibreOffice (dossiers de l'éditeur retirés)")
ok(src.count('PATH="$(path_systeme)"') == 2, "les deux façons de lancer LibreOffice reçoivent ce PATH")

# Depuis l'éditeur seul (AppImage ou paquet), les questions passent par nos fenêtres Qt, jamais par le kdialog du système.
_d = src[src.index("dlg() {"):]; _d = _d[:_d.index("\n}\n") + 3]
_bin = tempfile.mkdtemp(); open(_bin + "/kdialog", "w").write("#!/bin/sh\necho KDIALOG\n"); os.chmod(_bin + "/kdialog", 0o755)
_r = _sp.run(["bash", "-c", _d + 'dlg --yesno test'], capture_output=True, text=True,
             env={"APPDIR_EDITEUR": "/opt/ed", "PATH": _bin + ":/usr/bin:/bin", "DOLPHIN_SANS_KDE": ""})
ok("KDIALOG" not in _r.stdout, "éditeur seul : le kdialog du système n'est jamais lancé")
_r = _sp.run(["bash", "-c", _d + 'dlg --yesno test'], capture_output=True, text=True, env={"PATH": _bin + ":/usr/bin:/bin", "DOLPHIN_SANS_KDE": ""})
ok("KDIALOG" in _r.stdout, "Boîte à outils sous KDE : kdialog toujours utilisé")
