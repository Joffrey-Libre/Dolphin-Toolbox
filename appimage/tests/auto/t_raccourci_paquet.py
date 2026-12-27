"""Version paquet (.deb/.rpm) : au premier lancement, raccourci PROPOSÉ (case décochée) ; sur GNOME sans icônes du bureau,
« Ajouter aux favoris » à la place ; le raccourci copié sur le Bureau est utilisable (exécutable)."""
import os, sys, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"; os.environ["HOME"] = tempfile.mkdtemp()
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(ICI, "..", "..", "scripts"))
ok = lambda c, t: print(("OK  " if c else "ÉCHEC"), t)
import composants as C
lanceur = os.path.join(os.environ["HOME"], "lanceur.desktop"); open(lanceur, "w").write("[Desktop Entry]\nName=Éditeur\n")
C.LANCEUR_PAQUET = lanceur
os.environ["EDITEUR_PAQUET"] = "rpm"
ok(C.mode_paquet(), "mode paquet reconnu (EDITEUR_PAQUET + lanceur du système)")
bureau = os.path.join(os.environ["HOME"], "Bureau"); os.makedirs(bureau)
C.dossier_bureau = lambda: bureau
r = C.creer_raccourci_bureau_paquet()
ok(r == os.path.join(bureau, "editeur-pdf-avance.desktop") and os.access(r, os.X_OK), "raccourci copié sur le Bureau, exécutable")
os.environ["XDG_CURRENT_DESKTOP"] = "GNOME"
C._gsettings = lambda *a: "['ding@rastersoft.com']" if a[-1] == "enabled-extensions" else None
ok(not C.gnome_sans_icones_bureau(), "GNOME avec icônes du bureau (Ubuntu, Zorin…) : raccourci sur le Bureau")
C._gsettings = lambda *a: "@as []" if a[-1] == "enabled-extensions" else None
ok(C.gnome_sans_icones_bureau(), "GNOME de base (Fedora…) : favoris à la place")
os.environ["XDG_CURRENT_DESKTOP"] = "KDE"
ok(not C.gnome_sans_icones_bureau(), "KDE : raccourci sur le Bureau")
vu = []
C._gsettings = lambda *a: (vu.append(a) or "") if a[0] == "set" else "['org.gnome.Nautilus.desktop']"
ok(C.ajouter_favori_gnome() and vu and "editeur-pdf-avance.desktop" in vu[-1][-1] and "Nautilus" in vu[-1][-1], "ajouté aux favoris sans retirer les autres")
favs = ["org.gnome.Nautilus.desktop", "editeur-pdf-avance.desktop"]
C._gsettings = lambda *a: (vu.append(a) or "") if a[0] == "set" else str(favs)
ok(C.favori_gnome_present(), "déjà dans les favoris (GNOME les garde après une désinstallation) : rien à proposer")
C.retirer_favori_gnome()
ok(vu[-1][-1] == "['org.gnome.Nautilus.desktop']", "tout effacer : retiré des favoris, les autres gardés")
n = len(vu); favs = ["org.gnome.Nautilus.desktop"]
C.retirer_favori_gnome()
ok(len(vu) == n and not C.favori_gnome_present(), "pas dans les favoris : rien n'est modifié")
C._gsettings = lambda *a: None
ok(not C.favori_gnome_present() and C.retirer_favori_gnome() is None, "hors GNOME (gsettings absent) : sans effet")
src = open(os.path.join(ICI, "..", "..", "scripts", "assistant.py"), encoding="utf-8").read()
ok("self.case_raccourci.setChecked(False)" in src, "case décochée d'office : on propose, on n'impose pas")
ok("C.favori_gnome_present()" in src and "os.path.isfile(C.raccourci_bureau_paquet())" in src, "assistant : rien proposé si le favori ou le raccourci existe déjà")
csrc = open(os.path.join(ICI, "..", "..", "scripts", "desinstallation.py"), encoding="utf-8").read()
bloc = csrc.split("effacer_donnees(c.dossiers_donnees(), ")[1][:400]
ok("retirer_favori_gnome()" in bloc and "os.remove(r)" in bloc, "tout effacer : favori et raccourci du Bureau retirés")
os._exit(0)
