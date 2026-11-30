#!/usr/bin/env bash
# Test rapide à lancer dans une machine virtuelle (Fedora, Debian, Kubuntu, Mageia…).
# Ne modifie RIEN sur le système : il regarde seulement ce qui est présent et si les scripts se chargent.
# Usage :  bash tests/test-vm.sh      → écrit aussi le rapport dans ./rapport-vm.txt
cd "$(dirname "$0")/.." || exit 1
OUT="rapport-vm.txt"; : > "$OUT"
say()  { echo "$*" | tee -a "$OUT"; }
ok()   { say "  [OK]   $*"; }
ko()   { say "  [ABSENT] $*"; }
has()  { command -v "$1" >/dev/null 2>&1; }

say "=== Boîte à outils Dolphin — test VM $(date '+%F %H:%M') ==="
say "Version : $(sed -n 's/^# VERSION //p' install.sh | head -1)"
say "Système : $(. /etc/os-release 2>/dev/null; echo "$PRETTY_NAME")"
say "Session : ${XDG_SESSION_TYPE:-?} / bureau : ${XDG_CURRENT_DESKTOP:-?} / KDE : $(plasmashell --version 2>/dev/null || echo 'plasmashell absent')"
say "Python  : $(python3 --version 2>&1)"
say
say "--- Outils en ligne de commande ---"
for t in python3 qpdf gs pdftoppm pdftotext convert magick tesseract openssl unzip zip kdialog kioclient6 kioclient5 dolphin; do
  if has "$t"; then ok "$t"; else ko "$t"; fi
done
say
say "--- Modules Python ---"
for m in PyQt6 PyQt6.QtWidgets PyQt6.QtTest pymupdf fitz pypdf PIL reportlab; do
  if python3 -c "import $m" 2>/dev/null; then ok "$m"; else ko "$m"; fi
done
say
say "--- Polices (nécessaires à l'éditeur de texte du PDF) ---"
if has fc-list; then
  for f in "DejaVu Sans" "Liberation Sans" "Noto Sans" "Carlito" "Caladea"; do
    if fc-list | grep -qi "$f"; then ok "$f"; else ko "$f"; fi
  done
else ko "fc-list"; fi
say
say "--- Scanner (SANE) ---"
if has scanimage; then
  ok "scanimage"
  say "  Appareils trouvés par « scanimage -L » :"
  timeout 30 scanimage -L 2>&1 | sed 's/^/    /' | tee -a "$OUT"
else ko "scanimage (paquet SANE absent)"; fi
say
say "--- Scripts : syntaxe ---"
for f in scripts/*.py; do
  if python3 -c "import ast,sys; ast.parse(open(sys.argv[1],encoding='utf-8').read())" "$f" 2>>"$OUT"; then ok "$f"; else say "  [ERREUR] $f"; fi
done
bash -n install.sh && ok "install.sh (syntaxe)" || say "  [ERREUR] install.sh"
for f in scripts/*.sh; do [ -e "$f" ] && { bash -n "$f" && ok "$f" || say "  [ERREUR] $f"; }; done
say
say "--- Chargement sans écran (QT_QPA_PLATFORM=offscreen) ---"
TMPH=$(mktemp -d); export HOME="$TMPH" QT_QPA_PLATFORM=offscreen
for mod in pdf_page_picker pdf_forms_engine pdf_forms_ui pdf_compress pdf_finish pdf_ai pdf_ai_review; do
  if (cd scripts && timeout 60 python3 -c "import $mod" 2>>"../$OUT"); then ok "import $mod"; else say "  [ERREUR] import $mod (détails ci-dessus)"; fi
done
(cd scripts && timeout 60 python3 - <<'PY' 2>>"../$OUT" && ok "fenêtre de l'éditeur PDF (création + raccourcis zoom)" || say "  [ERREUR] fenêtre de l'éditeur PDF"
import tempfile
from PyQt6.QtWidgets import QApplication
app = QApplication([])
import pdf_page_picker as m
w = m.PdfPagePickerWindow(None, [])
w.pdf_path = "/tmp/essai.pdf"; w.work_dir_obj = tempfile.TemporaryDirectory(); w.build_ui(); w.show(); app.processEvents()
PY
)
rm -rf "$TMPH"
say
say "Rapport enregistré dans : $(pwd)/$OUT — envoie-le-moi tel quel (avec vos remarques de la fiche)."
