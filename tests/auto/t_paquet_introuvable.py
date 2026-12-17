"""Un paquet introuvable dans les sources de logiciels (cas d'un PC Mageia aux sources incomplètes) ne fait plus échouer
toute l'étape « paquets système » : on installe ce qui existe, on note le reste pour le résumé final."""
import os as _os_garde, sys as _sys_garde
if not _os_garde.path.isfile(_os_garde.path.join(_os_garde.path.dirname(_os_garde.path.abspath(__file__)), "..", "..", "install.sh")):
    _sys_garde.exit(0)                  # éditeur seul (AppImage) : pas d'installeur, test sans objet
import os, re, subprocess, tempfile
ICI = os.path.dirname(os.path.abspath(__file__))
INSTALL = os.path.join(ICI, "..", "..", "install.sh")
texte = open(INSTALL, encoding="utf-8").read()
echecs = []
def ok(c, t):
    print(("OK  " if c else "ÉCHEC"), t)
    if not c: echecs.append(t)
def fonction(nom):
    m = re.search(r"^%s\(\) \{\n.*?^\}\n" % re.escape(nom), texte, re.S | re.M)
    assert m, nom
    return m.group(0)
CODE = "PKGS_INTROUVABLES=()\nslog() { :; }\n" + "\n".join(fonction(n) for n in ("pm_install_tolerant", "sources_hint"))
def lancer(existants, paquets, extra=""):
    """pm_install factice : réussit seulement si TOUS les paquets demandés sont dans $EXISTANTS."""
    script = CODE + '''
pm_install() { local p; for p in "$@"; do case " $EXISTANTS " in *" $p "*) ;; *) return 1 ;; esac; done; echo "installés: $*" >> "$TRACE"; return 0; }
PM=dnf
pm_install_tolerant %s; code=$?
echo "code=$code introuvables=${PKGS_INTROUVABLES[*]}"
''' % paquets
    trace = tempfile.mktemp()
    r = subprocess.run(["bash", "-c", script], capture_output=True, text=True,
                       env=dict(os.environ, EXISTANTS=existants, TRACE=trace))
    inst = open(trace).read() if os.path.exists(trace) else ""
    return r.stdout.strip(), inst
out, inst = lancer("cups qpdf tesseract", "cups qpdf tesseract")
ok(out == "code=0 introuvables=" and inst.count("installés") == 1, "tout existe : une seule installation groupée, rien de noté")
out, inst = lancer("cups tesseract", "cups qpdf tesseract")
ok(out == "code=0 introuvables=qpdf", "qpdf introuvable : l'étape réussit, qpdf est noté (%s)" % out)
ok("installés: cups" in inst and "installés: tesseract" in inst, "les autres paquets sont bien installés un par un (%s)" % inst.replace("\n", " | "))
out, inst = lancer("", "cups qpdf tesseract")
ok(out.startswith("code=1"), "rien n'a pu s'installer (réseau, sources inutilisables) : vraie erreur (%s)" % out)
# échec LENT (réseau coupé) : on abandonne au premier paquet au lieu de tout réessayer
script = CODE + '''
pm_install() { sleep 2; return 1; }
PM_ESSAI_LENT=1
pm_install_tolerant cups qpdf tesseract; code=$?
echo "code=$code introuvables=${PKGS_INTROUVABLES[*]} essais=$SECONDS"
'''
r = subprocess.run(["bash", "-c", script], capture_output=True, text=True).stdout.strip()
ok(r.startswith("code=1 introuvables= ") and int(r.split("essais=")[1]) <= 5, "réseau coupé (échecs lents) : abandon dès le premier paquet, erreur franche (%s)" % r)
ok("dnf repo list" in subprocess.run(["bash", "-c", CODE + "\nPM=dnf; sources_hint"], capture_output=True, text=True).stdout, "conseil dnf pour vérifier les sources")
ok("apt policy" in subprocess.run(["bash", "-c", CODE + "\nPM=apt; sources_hint"], capture_output=True, text=True).stdout, "conseil apt pour vérifier les sources")
ok("pm_install_tolerant \"${PKGS[@]}\"" in texte and "check_step $? \"Installation des paquets système\"" in texte, "l'étape paquets système utilise la version tolérante")
ok('PKGS_INTROUVABLES[@]' in fonction("render_final_window_html") and "Paquets introuvables" in fonction("write_install_report"), "résumé final et journal signalent les paquets introuvables")
# rendu du résumé final avec un paquet introuvable (le reste du rendu est factice)
rendu = subprocess.run(["bash", "-c", CODE + "\n" + fonction("render_final_window_html") + '''
html_escape() { cat; }; render_features_html() { echo F; }; render_locations_html() { echo L; }; tilde_path() { echo "$1"; }
SUMMARY="- a"; PM=dnf; PKGS_INTROUVABLES=(qpdf kleopatra)
render_final_window_html ""'''], capture_output=True, text=True).stdout
ok("qpdf kleopatra" in rendu and "dnf repo list" in rendu and "Installation terminée" in rendu, "résumé final : bloc d'avertissement avec les paquets et le conseil")
sans = subprocess.run(["bash", "-c", CODE + "\n" + fonction("render_final_window_html") + '''
html_escape() { cat; }; render_features_html() { echo F; }; render_locations_html() { echo L; }; tilde_path() { echo "$1"; }
SUMMARY="- a"; PM=dnf
render_final_window_html ""'''], capture_output=True, text=True).stdout
ok("n'ont pas pu être installés" not in sans, "résumé final : pas d'avertissement quand tout est installé")
print("--- %d échec(s)" % len(echecs)); raise SystemExit(1 if echecs else 0)
