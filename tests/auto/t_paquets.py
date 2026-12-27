"""Paquets .deb/.rpm de l'éditeur : lanceur qui signale le paquet, mise à jour par la page de la version, désinstallation
laissée au gestionnaire de paquets ; script de construction (configuration nFPM)."""
import os, sys, tempfile, importlib
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["HOME"] = tempfile.mkdtemp()
ICI = os.path.dirname(os.path.abspath(__file__)); RAC = os.path.join(ICI, "..", "..")
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
sys.path.insert(0, os.path.join(RAC, "scripts"))
cp = os.path.join(RAC, "appimage", "construire_paquets.py")
if not os.path.exists(cp):
    cp = os.path.join(RAC, "construire_paquets.py")          # dépôt de l'AppImage : à la racine
sys.path.insert(0, os.path.dirname(cp))
import construire_paquets as P
ok("EDITEUR_PAQUET=rpm exec /opt/editeur-pdf-avance/AppRun" in P.lanceur("rpm"), "lanceur : signale le paquet et lance l'AppRun de /opt")
r = tempfile.mkdtemp(); t = tempfile.mkdtemp()
open(os.path.join(r, P.NOM + ".desktop"), "w", encoding="utf-8").write("[Desktop Entry]\nIcon=%s\nTerminal=false\n" % P.NOM)
conf = open(P.configuration("0.1.25", r, t, "deb"), encoding="utf-8").read()
ok("Icon=/usr/share/icons/hicolor/scalable/apps/%s.svg\n" % P.NOM in open(os.path.join(t, P.NOM + ".desktop"), encoding="utf-8").read(), "icône du menu : chemin complet")
ok('version: "0.1.25"' in conf and "dst: /opt/editeur-pdf-avance" in conf and "dst: /usr/bin/editeur-pdf-avance" in conf
   and "/usr/share/applications/editeur-pdf-avance.desktop" in conf, "configuration : contenu dans /opt, lanceur, raccourci du menu")
ok("  - sane-utils" in conf and "libreoffice" not in conf, ".deb : SANE et CUPS recommandés ; pas LibreOffice (déjà installé autrement chez beaucoup)")
ok("  - sane-backends" in open(P.configuration("0.1.25", r, t, "rpm"), encoding="utf-8").read(), ".rpm : noms des paquets Fedora")
ok(P.version_de("/x/Editeur-PDF-avance-0.1.25-x86_64.AppImage") == "0.1.25", "version lue dans le nom de l'AppImage")
# mise à jour : en paquet, page de la version
os.environ["EDITEUR_PAQUET"] = "deb"
import projet
projet.APPIMAGE = True
import miseajour; importlib.reload(miseajour)
ok(miseajour.PAQUET == "deb" and miseajour.page_version().startswith("https://github.com/"), "paquet reconnu, mise à jour par la page de la version")
os.environ["EDITEUR_PAQUET"] = "rien"; importlib.reload(miseajour)
ok(miseajour.PAQUET == "", "valeur inconnue : pas de mode paquet")
src = open(os.path.join(RAC, "scripts", "pdf_dialogs.py"), encoding="utf-8").read()
ok("if miseajour.PAQUET:" in src and "QDesktopServices.openUrl(QUrl(miseajour.page_version()))" in src, "fenêtre de mise à jour : ouvre la page de la version")
compo = os.path.join(RAC, "appimage", "scripts", "composants.py")
if not os.path.exists(compo):
    compo = os.path.join(RAC, "scripts", "composants.py")
ok("sudo dnf remove editeur-pdf-avance" in open(os.path.join(os.path.dirname(compo), "desinstallation.py"), encoding="utf-8").read(), "désinstallation : laissée au gestionnaire de paquets")
d = tempfile.mkdtemp(); os.makedirs(d + "/a/b"); open(d + "/a/b/f", "w").write("x"); open(d + "/a/x", "w").write("x")
os.chmod(d + "/a/x", 0o700); os.chmod(d + "/a/b/f", 0o600); os.chmod(d + "/a/b", 0o700); os.chmod(d + "/a", 0o700)
P.droits_lecture(d + "/a")
ok(oct(os.stat(d + "/a/b").st_mode)[-3:] == "755" and oct(os.stat(d + "/a/b/f").st_mode)[-3:] == "644" and oct(os.stat(d + "/a/x").st_mode)[-3:] == "755",
   "contenu lisible par tous (dossiers 755, fichiers 644 ou 755), écrit par root seul")
fiche = P.fiche_appstream("0.1.28")
ok("    dst: /usr/share/metainfo/%s.metainfo.xml" % P.IDENT in conf and "<launchable type=\"desktop-id\">editeur-pdf-avance.desktop" in fiche
   and fiche.count("<screenshot>") + fiche.count("<screenshot type") == 3 and P.CAPTURES + "vue-principale.png" in fiche, "fiche AppStream installée, avec 3 captures du dépôt")
ok("<pkgname>editeur-pdf-avance</pkgname>" in fiche and '<icon type="stock">editeur-pdf-avance</icon>' in fiche
   and "dst: /usr/share/icons/hicolor/scalable/apps/editeur-pdf-avance.svg" in conf, "fiche reliée au paquet, icône vectorielle installée")
ok("  postinstall: " in conf and "  postremove: " in conf and "appstreamcli refresh-cache --force" in P.SCRIPT_INDEX
   and P.SCRIPT_INDEX.rstrip().endswith("exit 0"), "index des logithèques remis à jour à l'installation et à la suppression")
ok("  - pkexec | policykit-1" in conf, ".deb : pkexec recommandé (fenêtre d'autorisation du système)")
dn = tempfile.mkdtemp()
open(dn + "/CHANGELOG.md", "w", encoding="utf-8").write("# H\n\n## 0.1.30\n\n- Bouton A & <b>.\n- Button A & <b>.\n\n## 0.1.29\n\n- Vieux.\n- Old.\n\n## 0.1.28\n\n- Publié.\n- Published.\n")
open(dn + "/CHANGELOG-paquets.md", "w", encoding="utf-8").write("# P\n\n## 0.1.30\n\n- Raccourci.\n- Shortcut.\n")
ok(P.notes_de_version("0.1.30", dn) == (["Bouton A & <b>.", "Raccourci."], ["Button A & <b>.", "Shortcut."]), "notes : section de la version (éditeur + paquets)")
ok(P.notes_de_version("0.1.30", dn, "0.1.28")[1] == ["Button A & <b>.", "Old.", "Shortcut."], "notes : tout depuis la dernière version publiée")
fn = P.fiche_appstream("0.1.30", dn)
ok("<li>Button A &amp; &lt;b&gt;.</li>" in fn and '<li xml:lang="fr">Raccourci.</li>' in fn, "fiche : notes de version (échappées) sous le numéro de version")
ok("<description>" not in P.fiche_appstream("9.9.9", dn).split("<releases>")[1], "fiche : pas de notes si la version n'est pas dans le journal")
import shutil as _sh, subprocess as _sp
if _sh.which("appstreamcli"):
    f = os.path.join(t, P.IDENT + ".metainfo.xml"); open(f, "w", encoding="utf-8").write(fiche)
    ok(_sp.run(["appstreamcli", "validate", "--no-net", "--pedantic", f], capture_output=True).returncode == 0, "fiche AppStream valide (appstreamcli)")
depot = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "appimage", "depot", "screenshots")
if not os.path.isdir(depot):
    depot = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "screenshots")
ok(all(os.path.isfile(os.path.join(depot, n)) for n in ("vue-principale.png", "annoter.png", "formulaire-cerfa.png")), "les 3 captures sont dans le dépôt")
os._exit(0)
