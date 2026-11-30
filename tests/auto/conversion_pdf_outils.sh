#!/bin/bash
# Conversion en PDF (menu Dolphin) : HTML sans extension reconnu par son contenu, messages honnêtes.
# Les outils externes (kdialog, weasyprint, magick) sont remplacés par de faux outils qui notent ce qu'on leur demande.
cd "$(dirname "$0")/../.." || exit 1
SCRIPT="$PWD/scripts/convert_to_pdf.sh"
T="$(mktemp -d)"; BIN="$T/bin"; mkdir -p "$BIN" "$T/doc"
LOG="$T/appels.log"; : > "$LOG"
cat > "$BIN/kdialog" <<'K'
#!/bin/bash
echo "kdialog $*" >> "$LOG"
K
cat > "$BIN/weasyprint" <<'K'
#!/bin/bash
echo "weasyprint $1 $2" >> "$LOG"; echo "%PDF-1.4 faux" > "$2"
K
cat > "$BIN/magick" <<'K'
#!/bin/bash
echo "magick $1 $2" >> "$LOG"; echo "%PDF-1.4 faux" > "$2"
K
chmod +x "$BIN"/*; export LOG PATH="$BIN:$PATH"
fail=0; ok() { if [ "$1" = 0 ]; then echo "OK   $2"; else echo "ÉCHEC $2"; fail=1; fi; }

# 1. page HTML sans extension, dossier avec un point dans le nom
mkdir -p "$T/doc/mes.rapports"
printf '<!DOCTYPE html><html><head><title>t</title></head><body><table><tr><td>1</td></tr></table></body></html>' > "$T/doc/mes.rapports/valeur nette aujourd'hui"
bash "$SCRIPT" "$T/doc/mes.rapports/valeur nette aujourd'hui"; rc=$?
[ -s "$T/doc/mes.rapports/valeur nette aujourd'hui.pdf" ]; ok $? "HTML sans extension : PDF créé à côté, au bon endroit"
[ "$rc" = 0 ]; ok $? "code de sortie 0"
grep -q "passivepopup PDF créé : valeur nette aujourd'hui.pdf 4" "$LOG"; ok $? "message : « PDF créé : nom »"
! grep -q "terminée" "$LOG"; ok $? "plus de « terminée »"

# 2. fichier .html classique : toujours converti
printf '<html><head></head><body>x</body></html>' > "$T/doc/page.html"; : > "$LOG"
bash "$SCRIPT" "$T/doc/page.html"; [ -s "$T/doc/page.pdf" ]; ok $? "HTML avec extension : converti comme avant"

# 3. type inconnu : message clair avec le nom, pas de succès annoncé
head -c 300 /dev/urandom > "$T/doc/inconnu.bin"; : > "$LOG"
bash "$SCRIPT" "$T/doc/inconnu.bin"; rc=$?
grep -q -- "--error Type de fichier non pris en charge" "$LOG" && grep -q "inconnu.bin" "$LOG"; ok $? "type inconnu : message avec le nom du fichier"
! grep -q "passivepopup" "$LOG"; ok $? "type inconnu : pas de message de réussite"
[ "$rc" != 0 ]; ok $? "type inconnu : code de sortie non nul"

# 4. plusieurs fichiers : un seul message de fin avec le nombre
cp "$T/doc/page.html" "$T/doc/p2.html"; : > "$LOG"
bash "$SCRIPT" "$T/doc/page.html" "$T/doc/p2.html"
grep -q "passivepopup 2 PDF créés 4" "$LOG"; ok $? "deux fichiers : « 2 PDF créés »"

# 5. image sans extension
printf '\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00\xff\xd9' > "$T/doc/photo"; : > "$LOG"
bash "$SCRIPT" "$T/doc/photo"; grep -q "^magick" "$LOG"; ok $? "image JPEG sans extension reconnue par son contenu"

# 6. texte sans extension -> LibreOffice (copie nommée correctement)
printf 'Bonjour\nceci est un test\n' > "$T/doc/note"; : > "$LOG"
bash "$SCRIPT" "$T/doc/note"; [ -s "$T/doc/note.pdf" ]; ok $? "texte sans extension : converti par LibreOffice"
rm -rf "$T"; exit $fail
