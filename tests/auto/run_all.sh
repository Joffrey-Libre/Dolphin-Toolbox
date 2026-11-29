#!/bin/bash
# Lance tous les tests automatiques (hors écran) : bash tests/auto/run_all.sh [motif]
# Un test échoue s'il affiche « ÉCHEC », plante ou dépasse 240 s.
cd "$(dirname "$0")" || exit 1
export QT_QPA_PLATFORM=offscreen
ok=0; ko=0; liste=""
for t in t_*${1}*.py; do
    out=$(timeout 240 python3 "$t" 2>&1); code=$?
    if [ $code -ne 0 ] || echo "$out" | grep -q "^ÉCHEC \|Traceback"; then
        ko=$((ko+1)); liste="$liste $t"; echo "ÉCHEC  $t (code $code)"
        echo "$out" | grep "ÉCHEC\|Error\|Traceback" | head -3 | sed 's/^/    /'
    else ok=$((ok+1)); echo "ok     $t"; fi
done
echo "--- $ok réussis, $ko en échec"; [ $ko -eq 0 ]
