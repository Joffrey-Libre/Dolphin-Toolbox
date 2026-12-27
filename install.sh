#!/bin/bash

# ════════════════════════════════════════════════════════════
# BOÎTE À OUTILS DOLPHIN
# VERSION 0.13.244
# (numéro à vérifier ici en cas de doute sur la version utilisée)
# ════════════════════════════════════════════════════════════

# Emplacement réel de ce script (permet de trouver le dossier
# scripts/ juste à côté, peu importe d'où l'utilisateur le lance)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# Chemin absolu de ce fichier (lu plus tard pour son numéro de version,
# même si le dossier courant a changé entre-temps).
INSTALLER_FILE="$SCRIPT_DIR/$(basename "${BASH_SOURCE[0]}")"

# ============================================================
# Copie automatique vers un emplacement permanent
# ============================================================
# Deux emplacements distincts et complémentaires sont utilisés par cet
# installeur, à ne pas confondre :
#   - ~/scripts/dolphin/         : les scripts ACTIFS, ceux que Dolphin
#                                   utilise réellement au clic droit.
#                                   Installer/désinstaller une fonctionnalité
#                                   ajoute/retire ses fichiers ici - inchangé,
#                                   c'est le fonctionnement historique du
#                                   projet, rapide et simple.
#   - ~/Logiciels/dolphin-scripts/ : une RÉSERVE permanente et complète de
#                                   l'installeur lui-même (install.sh + tous
#                                   les scripts sources, même ceux non
#                                   installés). Jamais touchée par une
#                                   désinstallation. Sert uniquement à
#                                   pouvoir relancer l'installeur plus tard
#                                   (désinstaller, ou ajouter une nouvelle
#                                   fonctionnalité) sans avoir à retélécharger
#                                   le projet, même si le dossier d'origine
#                                   (ex: Téléchargements) a été supprimé.
#
# Note : cette réserve est une copie figée au moment de l'installation.
# Si les scripts sont modifiés individuellement plus tard (mise à jour
# manuelle d'un seul fichier par exemple), il faut relancer un cycle
# d'installation complet pour que la réserve reste à jour - elle ne se
# synchronise pas toute seule.
PERSIST_DIR="$HOME/Logiciels/dolphin-scripts"

# Mode « mise à jour simple » : on ne remet à jour que les fonctions déjà installées, sans assistant ni choix.
# Il est demandé par le mode --mise-a-jour (variable DOLPHIN_MAJ_SIMPLE) ; les anciennes versions de l'éditeur relançaient
# l'installeur téléchargé sans rien préciser : on le reconnaît alors à son dossier temporaire.
MAJ_SIMPLE=false
[ "${DOLPHIN_MAJ_SIMPLE:-}" = "1" ] && MAJ_SIMPLE=true
case "$SCRIPT_DIR" in */tmp.*/x/*-Dolphin-Toolbox-*) MAJ_SIMPLE=true ;; esac

# Imprimante virtuelle : le nom de la file est ce que montre la fenêtre d'impression de KDE
# (la description, elle, n'y apparaît pas) : on y met donc l'identification de l'outil.
# L'ancien nom reste connu pour migrer et désinstaller les anciennes versions.
PRINTER_NAME="Imprimer_en_PDF_(Boite_a_outils_Dolphin)"
PRINTER_OLD_NAME="Imprimer_en_PDF"

# Assistant Qt en un seul cadre (scripts/install_wizard.py) : utilisé si PyQt6
# est présent, sinon les fenêtres kdialog habituelles.
wizard_possible() {
    [ -f "$SCRIPT_DIR/scripts/install_wizard.py" ] && [ -f "$SCRIPT_DIR/scripts/install_choice.py" ] \
        && [ -f "$SCRIPT_DIR/scripts/install_ui.py" ] && command -v python3 >/dev/null 2>&1 \
        && python3 -c "import PyQt6.QtWidgets, PyQt6.QtSvg" 2>/dev/null
}
PERSIST_NOTICE=false
PERSIST_PENDING=false
persist_msgbox() {
    kdialog --title "Installeur Dolphin" --msgbox \
"<b><font color='red'>IMPORTANT — Emplacement permanent de l'installeur</font></b><br><br>
Une copie de cet installeur (avec ses scripts) vient d'être enregistrée
ici, de façon permanente :<br><br>
<b>$PERSIST_DIR</b><br><br>
Pour désinstaller ou ajouter des fonctionnalités plus tard, utilise
toujours ce nouvel emplacement.<br><br>
Vous pouvez maintenant supprimer sans problème le dossier que vous venez de
télécharger (par exemple dans votre dossier Téléchargements) - il ne
sert plus à rien.<br><br>
Un raccourci simple : <b>$PERSIST_DIR/install.sh</b>" \
        --geometry 480x340
    PERSIST_PENDING=false
}

# Fichier journal à nom fixe dans /tmp, créé sans suivre un lien posé par quelqu'un d'autre : si le chemin existe et n'est pas
# un fichier ordinaire à nous, on le retire (ou, à défaut, on prend un nom unique). Affiche le chemin retenu.
safe_log_file() {
    local p="$1"
    if [ -L "$p" ] || { [ -e "$p" ] && { [ ! -O "$p" ] || [ ! -f "$p" ]; }; }; then rm -f "$p" 2>/dev/null; fi
    if [ -e "$p" ]; then : > "$p" 2>/dev/null && { printf '%s' "$p"; return 0; }; fi
    if ! ( set -o noclobber; : > "$p" ) 2>/dev/null; then p=$(mktemp "${p%.log}.XXXXXX.log"); fi
    printf '%s' "$p"
}

# Boîtes de dialogue kdialog traduites : textes passés par le catalogue (scripts/i18n.py --kd) et boutons (Oui/Non…)
# d'après LANGUAGE. La langue est relue à chaque appel (variable DOLPHIN_LANG, choix mémorisé, puis langue du système),
# donc même les premières fenêtres suivent la langue du système. Sans effet en français ; en cas d'échec, texte français.
if command -v kdialog >/dev/null 2>&1 && command -v python3 >/dev/null 2>&1 && [ -f "$SCRIPT_DIR/scripts/i18n.py" ]; then
    KDIALOG_BIN="$(command -v kdialog)"
    kdialog() {
        local _args=() _l
        _l=$(python3 "$SCRIPT_DIR/scripts/i18n.py" --lang 2>/dev/null)
        if [ "$_l" = "en" ]; then
            mapfile -d '' -t _args < <(python3 "$SCRIPT_DIR/scripts/i18n.py" --kd "$@" 2>/dev/null)
            [ "${#_args[@]}" -eq "$#" ] || _args=("$@")
            LANGUAGE=en LC_MESSAGES=C "$KDIALOG_BIN" "${_args[@]}"
        else
            "$KDIALOG_BIN" "$@"
        fi
    }
fi

# Cherche qdbus (nom variable selon la distribution) : sert à piloter la barre de progression kdialog.
find_qdbus() {
    local candidate
    QDBUS_CMD=""
    for candidate in qdbus6 qdbus-qt6 qdbus; do
        if command -v "$candidate" &> /dev/null; then
            QDBUS_CMD="$candidate"
            break
        fi
    done
}

# Options de curl pour la mise à jour : HTTPS seulement (redirections comprises), 300 Mo au plus.
CURL_MAJ=(-fsSL --proto '=https' --max-filesize 314572800)

# Vrai si l'adresse finale (après redirections) est un serveur de GitHub ; la liste est celle de miseajour.py.
adresse_github() {
    python3 -c "import sys; sys.path.insert(0, sys.argv[1]); import miseajour; sys.exit(not miseajour._adresse_permise(sys.argv[2]))" \
        "$SCRIPT_DIR/scripts" "$1" 2>/dev/null
}

# Téléchargement de la mise à jour avec une barre de progression (kdialog, bouton Annuler). Pas de durée maximale fixe :
# curl abandonne seulement si le débit reste sous 1 Ko/s pendant une minute (connexion coupée ou bloquée).
# $1 = adresse, $2 = fichier de destination. Code de retour : 0 = fichier complet, 2 = annulé, autre = échec.
telecharger_avec_progression() {
    local url="$1" dest="$2" total ref service chemin pid taille pct rc modele texte
    total=$(curl -I "${CURL_MAJ[@]}" --max-time 20 "$url" 2>/dev/null | tr -d '\r' | awk 'tolower($1)=="content-length:"{n=$2} END{print n+0}')
    curl "${CURL_MAJ[@]}" --connect-timeout 20 --speed-limit 1024 --speed-time 60 -w '%{url_effective}' "$url" -o "$dest" >"$dest.adresse" 2>/dev/null &
    pid=$!
    find_qdbus
    ref=""
    if [ -n "$QDBUS_CMD" ] && command -v kdialog >/dev/null 2>&1; then
        ref=$(kdialog --title "Mise à jour" --progressbar "Téléchargement de la mise à jour…" 100 2>/dev/null)
        modele=$(python3 "$SCRIPT_DIR/scripts/i18n.py" --kd "Téléchargement de la mise à jour… {} Mo sur {} Mo" 2>/dev/null | tr -d '\0')
        case "$modele" in *"{}"*"{}"*) ;; *) modele="Téléchargement de la mise à jour… {} Mo sur {} Mo" ;; esac
    fi
    if [ -n "$ref" ]; then
        service=${ref%% *}; chemin=${ref#* }
        "$QDBUS_CMD" "$service" "$chemin" showCancelButton true >/dev/null 2>&1
        while kill -0 "$pid" 2>/dev/null; do
            if [ "$("$QDBUS_CMD" "$service" "$chemin" wasCancelled 2>/dev/null)" = "true" ]; then
                kill "$pid" 2>/dev/null; wait "$pid" 2>/dev/null
                "$QDBUS_CMD" "$service" "$chemin" close >/dev/null 2>&1
                return 2
            fi
            taille=$(stat -c %s "$dest" 2>/dev/null || echo 0)
            if [ "${total:-0}" -gt 0 ]; then
                pct=$(( taille * 100 / total )); [ "$pct" -gt 99 ] && pct=99
                "$QDBUS_CMD" "$service" "$chemin" Set "" value "$pct" >/dev/null 2>&1
                texte=${modele/"{}"/$(( taille / 1048576 ))}
                "$QDBUS_CMD" "$service" "$chemin" setLabelText "${texte/"{}"/$(( total / 1048576 ))}" >/dev/null 2>&1
            fi
            sleep 0.5
        done
        wait "$pid"; rc=$?
        "$QDBUS_CMD" "$service" "$chemin" close >/dev/null 2>&1
        return $rc
    fi
    command -v kdialog >/dev/null 2>&1 && kdialog --passivepopup "Téléchargement de la mise à jour en cours…" 6 >/dev/null 2>&1 &
    wait "$pid"
}

# Mode « Mise à jour » (lancé par l'éditeur après accord de la personne) : télécharge la dernière version publiée
# sur GitHub, puis relance l'installeur de cette version. Les réglages (~/.config) ne sont jamais touchés.
if [ "${1:-}" = "--mise-a-jour" ]; then
    _depot=$(python3 -c "import sys; sys.path.insert(0, '$SCRIPT_DIR/scripts'); import projet; print(projet.DEPOT_GITHUB)" 2>/dev/null)
    _ref="${2:-}"                                             # étiquette de la version (ex. v0.13.190) ; à défaut, la dernière publiée
    if [ -z "$_ref" ] && [ -n "$_depot" ]; then
        _ref=$(curl -fsSL --max-time 20 "https://api.github.com/repos/$_depot/releases/latest" 2>/dev/null | python3 -c "import sys,json; print(json.load(sys.stdin).get('tag_name',''))" 2>/dev/null)
    fi
    case "$_ref" in *[!A-Za-z0-9._-]*|"") _ref="" ;; esac       # étiquette de version : lettres, chiffres, point, tiret seulement
    _tmp=$(mktemp -d)
    if [ -n "$_depot" ] && [ -n "$_ref" ]; then
        # Archive de la version publiée + son empreinte SHA-256 (publiées ensemble). Depuis la 0.13.211 l'empreinte est
        # obligatoire : sans elle, ou si elle ne correspond pas, rien n'est installé (aucun repli sur une archive non vérifiée).
        _nomzip="Boite-a-outils-Dolphin-${_ref#v}.zip"
        _base="https://github.com/$_depot/releases/download/$_ref"
        telecharger_avec_progression "$_base/$_nomzip" "$_tmp/maj.zip"; _rc=$?
        if [ "$_rc" = 2 ]; then                               # « Annuler » pendant le téléchargement : rien n'est installé
            rm -rf "$_tmp"
            exit 0
        fi
        if [ "$_rc" = 0 ] && adresse_github "$(cat "$_tmp/maj.zip.adresse" 2>/dev/null)"; then
            _attendu=""
            if _adr=$(curl "${CURL_MAJ[@]}" --max-time 30 -w '%{url_effective}' "$_base/$_nomzip.sha256" -o "$_tmp/maj.sha256" 2>/dev/null) \
                && adresse_github "$_adr"; then
                _attendu=$(awk 'NR==1{print $1}' "$_tmp/maj.sha256" | tr 'A-F' 'a-f')
            fi
            case "$_attendu" in
                *[!0-9a-f]*) _attendu="" ;;                    # une empreinte SHA-256 ne contient que des chiffres hexadécimaux
            esac
            [ "${#_attendu}" -eq 64 ] || _attendu=""
            _obtenu=$(sha256sum "$_tmp/maj.zip" | awk '{print $1}')
            if [ -z "$_attendu" ]; then
                rm -rf "$_tmp"
                kdialog --error "La mise à jour ne peut pas être vérifiée : son fichier d'empreinte de contrôle est introuvable ou illisible. Par sécurité, elle n'est pas installée.\n\nRéessayez plus tard, ou téléchargez la dernière version sur la page du projet." 2>/dev/null \
                    || echo "Mise à jour refusée : empreinte SHA-256 introuvable ou illisible." >&2
                exit 1
            elif [ "$_attendu" != "$_obtenu" ]; then
                rm -rf "$_tmp"
                kdialog --error "La mise à jour téléchargée ne correspond pas à son empreinte de contrôle : elle n'est pas installée.\n\nRéessayez plus tard, ou téléchargez la dernière version sur la page du projet." 2>/dev/null \
                    || echo "Mise à jour refusée : empreinte SHA-256 différente." >&2
                exit 1
            fi
        else
            rm -f "$_tmp/maj.zip"
        fi
    fi
    if [ -s "$_tmp/maj.zip" ] \
        && python3 "$SCRIPT_DIR/scripts/archive_sure.py" "$_tmp/maj.zip" "$_tmp/x" \
        && _nouveau=$(find "$_tmp/x" -maxdepth 2 -name install.sh | head -n1) && [ -n "$_nouveau" ]; then
        chmod +x "$_nouveau"
        DOLPHIN_MAJ_SIMPLE=1 bash "$_nouveau"; _rc=$?
        rm -rf "$_tmp"
        exit $_rc
    fi
    rm -rf "$_tmp"
    kdialog --error "La mise à jour n'a pas pu être téléchargée.\n\nVérifiez votre connexion, ou téléchargez la dernière version sur la page du projet." 2>/dev/null \
        || echo "Mise à jour impossible (téléchargement)." >&2
    exit 1
fi

# Copie permanente : la liste des fichiers copiés (fichiers-installes.txt) est gardée d'une installation à la suivante.
# Un fichier qui figurait dans la liste précédente et n'existe plus dans cette version est retiré (une seule liste à
# comparer, pas d'historique). Seuls des fichiers ordinaires sous scripts/ de la copie permanente sont concernés.
FICHIERS_OBSOLETES_RETIRES=""
retirer_fichiers_obsoletes() {
    local liste="$PERSIST_DIR/fichiers-installes.txt" neuve f
    neuve=$(cd "$SCRIPT_DIR" && find scripts -type f ! -path '*/__pycache__/*' 2>/dev/null | LC_ALL=C sort)
    [ -n "$neuve" ] || return 0                           # rien de lisible : on ne touche à rien
    if [ -f "$liste" ] && [ ! -L "$liste" ]; then
        while IFS= read -r f; do
            case "$f" in scripts/*) ;; *) continue ;; esac     # seulement le dossier scripts/
            case "$f" in *..*|*/./*|*[[:cntrl:]]*) continue ;; esac
            grep -qxF -- "$f" <<<"$neuve" && continue
            if [ -f "$PERSIST_DIR/$f" ] && [ ! -L "$PERSIST_DIR/$f" ]; then
                rm -f -- "$PERSIST_DIR/$f" && FICHIERS_OBSOLETES_RETIRES+="$f"$'\n'
            fi
        done < "$liste"
    fi
    printf '%s\n' "$neuve" > "$liste"
}

if [ "$SCRIPT_DIR" != "$PERSIST_DIR" ]; then
    mkdir -p "$PERSIST_DIR"
    cp -f "${BASH_SOURCE[0]}" "$PERSIST_DIR/install.sh"
    cp -Rf "$SCRIPT_DIR/scripts" "$PERSIST_DIR/"
    retirer_fichiers_obsoletes
    # Mode d'emploi (PDF) : copié à côté de l'installeur, ouvert par le bouton « Mode d'emploi » de l'éditeur
    [ -f "$SCRIPT_DIR/Mode-d-emploi.pdf" ] && cp -f "$SCRIPT_DIR/Mode-d-emploi.pdf" "$PERSIST_DIR/Mode-d-emploi.pdf"
    chmod +x "$PERSIST_DIR/install.sh"

    PERSIST_PENDING=true    # annonce affichée plus tard (après la question sur les composants Qt)
    $MAJ_SIMPLE && PERSIST_PENDING=false
fi

# ---- Droits d'administration : sudo si possible, sinon su (Mageia, Debian…) ----
ROOT_MODE=""
SU_HELPER="$SCRIPT_DIR/scripts/su_run.py"
# Méthode préférée : l'autorisation est demandée par le SYSTÈME (pkexec / polkit), ce script ne voit jamais le mot de passe.
# Ancienne méthode (mot de passe saisi, sudo ou su) en secours si pkexec ou sa fenêtre d'autorisation manquent.
ROOT_SESSION_DIR="$SCRIPT_DIR/scripts"
[ -f "$ROOT_SESSION_DIR/root_session.sh" ] && . "$ROOT_SESSION_DIR/root_session.sh"
ROOT_AUTH_MODE=password
type root_pkexec_possible >/dev/null 2>&1 && root_pkexec_possible && ROOT_AUTH_MODE=pkexec
# Vérifie $SUDO_PASS ; fixe ROOT_MODE (sudo ou su). Sur Mageia, « su » (mot de
# passe de root) est essayé en premier : sudo n'y est pas configuré par défaut.
root_auth() {
    if [ "$ROOT_AUTH_MODE" = pkexec ]; then
        root_pkexec_start; ROOT_AUTH_RC=$?
        case $ROOT_AUTH_RC in
            0) ROOT_MODE=pkexec; return 0 ;;
            2) slog "pkexec : aucune fenêtre d'autorisation disponible, retour à la saisie du mot de passe"
               ROOT_AUTH_MODE=password; return 2 ;;
            3) return 3 ;;
            4) return 4 ;;
            5) slog "autorisation : saisie du mot de passe dans l'assistant demandée"
               ROOT_AUTH_MODE=password; return 2 ;;
            *) return 1 ;;
        esac
    fi
    local order="sudo su" m
    [ "$DIST_FAMILY" = "mageia" ] && order="su sudo"
    for m in $order; do
        if [ "$m" = sudo ]; then
            echo "$SUDO_PASS" | timeout 20 sudo -S -p "" -v &>/dev/null && { ROOT_MODE=sudo; return 0; }
        else
            [ -f "$SU_HELPER" ] && echo "$SUDO_PASS" | timeout 25 python3 "$SU_HELPER" true &>/dev/null && { ROOT_MODE=su; return 0; }
        fi
    done
    return 1
}
# Pendant l'attente de la fenêtre d'autorisation du système, l'assistant reste à l'écoute : Annuler, Réessayer,
# « Saisir le mot de passe ici ». Appelée par root_pkexec_start ; 0 = continuer, 3 = abandon, 4 = réessayer, 5 = mot de passe.
ROOT_WAIT_WIZARD=false
root_wait_hook() {
    $ROOT_WAIT_WIZARD || return 0
    local k="" _a=""
    if IFS=$'\t' read -r -t 0.05 -u 8 k _a; then
        case "$k" in
            CANCEL)    slog "autorisation : annulée dans l'assistant"; return 3 ;;
            AUTHRETRY) slog "autorisation : nouvel essai demandé"; return 4 ;;
            AUTHPASS)  return 5 ;;
        esac
        return 0
    fi
    kill -0 "$WIZ_PID" 2>/dev/null || { slog "autorisation : l'assistant a disparu pendant l'attente"; return 3; }
    return 0
}
run_sudo() {
    if [ "$ROOT_MODE" = pkexec ]; then
        root_pkexec_run "$@"
    elif [ "$ROOT_MODE" = su ]; then
        echo "$SUDO_PASS" | python3 "$SU_HELPER" "$@"
    else
        echo "$SUDO_PASS" | sudo -S "$@"
    fi
}
# Nom du mot de passe à demander (texte des fenêtres)
admin_pw_name() { if [ "$DIST_FAMILY" = "mageia" ]; then echo "root"; else echo "administrateur"; fi; }

# ---- AppArmor (Debian/Ubuntu) : autoriser cups-pdf à lancer notre script de notification ----
# Sans cela, AppArmor bloque l'exécution de /usr/local/bin/cups-pdf-notify.sh : le PDF est
# créé mais la fenêtre « Enregistrer le PDF » n'apparaît jamais. On ajoute un petit bloc
# marqué dans le fichier « local/ » prévu pour ça, sans toucher au profil du système.
AA_DIR="${AA_DIR:-/etc/apparmor.d}"
AA_MARK_BEGIN="# >>> boite-a-outils-dolphin >>>"
AA_MARK_END="# <<< boite-a-outils-dolphin <<<"
aa_find() {   # remplit AA_PROFILE et AA_LOCAL ; échoue si AppArmor ne gère pas cups-pdf
    AA_PROFILE=""; AA_LOCAL=""
    # Sur Debian, /usr/sbin n'est pas dans le PATH d'un utilisateur normal : on le cherche aussi là.
    AA_PARSER=""
    local p
    for p in "$(command -v apparmor_parser 2>/dev/null)" /usr/sbin/apparmor_parser /sbin/apparmor_parser; do
        [ -n "$p" ] && [ -x "$p" ] && { AA_PARSER="$p"; break; }
    done
    [ -n "$AA_PARSER" ] || return 1
    # Le profil de cups-pdf peut avoir son propre fichier (Ubuntu) ou être un second bloc
    # dans usr.sbin.cupsd (Debian) : on cherche la ligne qui ouvre ce profil.
    AA_PROFILE=$(grep -lsE '^(profile +[^ ]+ +)?/usr/lib/cups/backend/cups-pdf( |$)' "$AA_DIR"/* 2>/dev/null | head -1)
    [ -n "$AA_PROFILE" ] || return 1
    # Son fichier de réglages locaux : « #include <local/…cups-pdf> » avec ou sans « if exists »
    # (le fichier de cupsd contient aussi un include local pour cupsd : on prend celui de cups-pdf).
    local inc
    inc=$(grep -oE '#include( if exists)? <local/[^>]*cups-pdf[^>]*>' "$AA_PROFILE" | head -1 | sed -E 's/.*<(local\/[^>]*)>.*/\1/')
    [ -n "$inc" ] || return 1
    AA_LOCAL="$AA_DIR/$inc"
}
aa_has_block() {   # le fichier local peut être illisible pour l'utilisateur (600) : lecture avec les droits admin
    run_sudo grep -qF "$AA_MARK_BEGIN" "$AA_LOCAL" &>/dev/null
}
aa_setup() {
    if ! aa_find; then
        [ -n "$AA_PARSER" ] && slog "AppArmor : profil cups-pdf ou son fichier local introuvable, rien ajouté"
        return 0
    fi
    if aa_has_block; then run_sudo chmod 644 "$AA_LOCAL" &>> "$LOG" || true; return 0; fi
    local tmp; tmp=$(mktemp /tmp/aa-cups-pdf.XXXXXX)
    printf '%s\n%s\n%s\n%s\n' "$AA_MARK_BEGIN" \
        "/usr/local/bin/cups-pdf-notify.sh Ux," "/etc/paperspecs r," "$AA_MARK_END" > "$tmp"
    run_sudo mkdir -p "$(dirname "$AA_LOCAL")" &>> "$LOG"
    if [ -f "$AA_LOCAL" ]; then
        run_sudo sh -c "cat '$tmp' >> '$AA_LOCAL'" &>> "$LOG"
    else
        run_sudo cp "$tmp" "$AA_LOCAL" &>> "$LOG"
    fi
    rm -f "$tmp"
    run_sudo chmod 644 "$AA_LOCAL" &>> "$LOG" || true    # mktemp crée en 600 : on aligne sur les autres fichiers « local/ »
    run_sudo "$AA_PARSER" -r "$AA_PROFILE" &>> "$LOG" || slog "AppArmor : rechargement du profil cups-pdf impossible"
    slog "AppArmor : autorisation ajoutée dans $AA_LOCAL"
}
aa_teardown() {
    aa_find || return 0
    aa_has_block || return 0
    run_sudo sed -i "/$AA_MARK_BEGIN/,/$AA_MARK_END/d" "$AA_LOCAL" &>> "$LOG" || true
    run_sudo "$AA_PARSER" -r "$AA_PROFILE" &>> "$LOG" || true
    slog "AppArmor : autorisation retirée de $AA_LOCAL"
}

# ╔══════════════════════════════════════════════════════════════════╗
# ║  SOMMAIRE — pour se repérer dans ce fichier                       ║
# ╚══════════════════════════════════════════════════════════════════╝
#
# Ce fichier installe ou désinstalle les fonctionnalités de la « Boîte à
# outils Dolphin » (menus du clic droit de Dolphin, KDE Plasma 6), sur
# Fedora (référence), Mageia et Debian/Ubuntu/Kubuntu.
#
# ⚠️ Il a besoin du dossier scripts/ juste à côté de lui : il y copie les
# scripts plutôt que de les contenir. Garde toujours les deux ensemble.
#
# Ordre du fichier :
#   1. Copie permanente de l'installeur (~/Logiciels/dolphin-scripts)
#   2. Droits d'administration (sudo, ou su sur Mageia), AppArmor (Debian)
#   3. Fenêtre de fin et journaux (emplacements, rapport d'installation)
#   4. Progression et étapes communes, puis install_<id>() : une fonction par fonctionnalité,
#      appelées par run_install() (choix, paquets système, fonctionnalités, résumé)
#   5. uninstall_<id>() : une fonction par fonctionnalité, appelées par run_uninstall()
#   6. Assistant graphique (scripts/install_wizard.py), dialogue par tubes nommés
#   7. Couche « distribution » : détection, noms de paquets, dnf/apt
#   8. Suivi des paquets ajoutés, journal de session
#   9. Catalogue des fonctionnalités (FEATURE_CATALOG) et démarrage
#
# Chaque fonctionnalité a une fonction d'installation (install_<id>) et une
# fonction de désinstallation (uninstall_<id>), précédées d'une bannière ▓▓▓.
# Pour y aller : cherche « (INSTALLATION) » ou « (DÉSINSTALLATION) » précédé
# du nom, par exemple « RENOMMAGE AVANCÉ (INSTALLATION) ». L'ordre d'exécution
# est celui de MENU_FEATURES (l'imprimante virtuelle passe en dernier).
#
# Pour ajouter une fonctionnalité : une ligne dans FEATURE_CATALOG, ses
# paquets dans feature_pkgs_fedora (+ map_pkg si le nom diffère ailleurs),
# son identifiant dans MENU_FEATURES (ou FEATURE_IDS), puis les fonctions
# install_<id> et uninstall_<id>. Les indicateurs DO_<ID> sont créés tout seuls.
#
# ---- Éléments communs au départ de l'installation et de la désinstallation ----
require_kdialog() {
    if ! command -v kdialog &> /dev/null; then
        echo "kdialog est introuvable. Ce script nécessite un environnement KDE Plasma."
        exit 1
    fi
}

# Demande le mot de passe administrateur (fenêtre kdialog) et le vérifie.
# $1 = « l'installation » / « la désinstallation » ; $2 = « Installation » / « Désinstallation » (messages d'annulation).
ask_admin_password() {
    if [ "$ROOT_AUTH_MODE" = pkexec ]; then
        kdialog --passivepopup "Le système va vous demander votre mot de passe pour $1." 5 &>/dev/null &
        root_auth; local rc=$?
        [ $rc = 0 ] && return 0
        if [ $rc = 1 ]; then
            kdialog --msgbox "$2 annulée (autorisation refusée ou fermée)."
            exit 0
        fi
        # rc = 2 : pas de fenêtre d'autorisation du système, on continue avec la saisie du mot de passe ci-dessous
    fi
    SUDO_PASS=$(kdialog --password "Mot de passe $(admin_pw_name) requis pour $1 :")
    if [ -z "$SUDO_PASS" ]; then
        kdialog --msgbox "$2 annulée (aucun mot de passe saisi)."
        exit 0
    fi
    if ! root_auth; then
        kdialog --error "Mot de passe incorrect. $2 annulée."
        exit 1
    fi
}

# ============================================================
#  Outil unique : Installation OU Désinstallation
#  Menus Dolphin + CUPS-PDF (KDE)
# ============================================================

require_kdialog

find_qdbus

# ============================================================
# Fin d'installation / de désinstallation : emplacements + journal conservé
# ============================================================
# - La liste des emplacements n'est PAS recopiée à la main : elle est
#   reconstruite à partir de ce que cette installation vient réellement
#   d'écrire (fichiers plus récents que le repère horaire INSTALL_MARKER,
#   créé juste avant le premier bloc d'installation) et des emplacements
#   fixes. Elle ne peut donc pas dériver des vrais blocs d'installation.
# - Le journal est enregistré AUTOMATIQUEMENT dans un dossier visible
#   (~/Logiciels/dolphin-scripts/journaux/), un fichier daté par opération,
#   et son chemin exact est affiché dans la fenêtre finale. Le journal
#   technique de /tmp, lui, disparaît au redémarrage.
# --- début fenêtre emplacements ---
tilde_path() {
    # Affichage seulement : le « ~ » est voulu tel quel (chemin plus court à lire).
    # shellcheck disable=SC2088
    case "$1" in
        "$INSTALL_HOME") printf '~' ;;
        "$INSTALL_HOME"/*) printf '~/%s' "${1#"$INSTALL_HOME"/}" ;;
        *) printf '%s' "$1" ;;
    esac
}

html_escape() {
    sed -e 's/&/\&amp;/g' -e 's/</\&lt;/g' -e 's/>/\&gt;/g'
}

join_comma() {
    # Joint les arguments avec ", " (IFS ne sait joindre qu'avec 1 caractère)
    local out="" item
    for item in "$@"; do
        out+="${out:+, }$item"
    done
    printf '%s' "$out"
}

# Une entrée par emplacement : titre, chemin, détail complet (pour le
# journal), détail court (pour la fenêtre) et visibilité dans la fenêtre
# (1 = affiché, 0 = seulement dans le journal).
add_location_row() {
    R_TITLE+=("$1")
    R_PATH+=("$2")
    R_DETAIL+=("${3:-}")
    R_SHORT+=("${4:-${3:-}}")
    R_SHOW+=("${5:-1}")
}

collect_install_locations() {
    R_TITLE=(); R_PATH=(); R_DETAIL=(); R_SHORT=(); R_SHOW=()
    local scripts_dir="$INSTALL_HOME/scripts/dolphin"
    local menu_dir="$INSTALL_HOME/.local/share/kio/servicemenus"
    local f label n bak
    local new_scripts=() menu_labels=()

    if [ -n "${INSTALL_MARKER:-}" ] && [ -f "$INSTALL_MARKER" ]; then
        while IFS= read -r f; do
            new_scripts+=("$(basename "$f")")
        done < <(find "$scripts_dir" -maxdepth 1 -type f -newer "$INSTALL_MARKER" 2>/dev/null | sort)

        while IFS= read -r f; do
            label=$(grep -m1 '^Name=' "$f" 2>/dev/null | cut -d= -f2-)
            [ -z "$label" ] && label="$(basename "$f")"
            n=$(grep -c '^\[Desktop Action' "$f" 2>/dev/null)
            [ "${n:-0}" -gt 1 ] && label="$label (+$((n - 1)) autre(s) action(s))"
            menu_labels+=("$label")
        done < <(find "$menu_dir" -maxdepth 1 -type f -name '*.desktop' -newer "$INSTALL_MARKER" 2>/dev/null | sort)
    fi

    if [ "${#new_scripts[@]}" -gt 0 ]; then
        add_location_row "Scripts actifs" "$scripts_dir/" \
            "${#new_scripts[@]} fichier(s) : $(join_comma "${new_scripts[@]}")" \
            "${#new_scripts[@]} fichier(s)"
    fi
    if [ "${#menu_labels[@]}" -gt 0 ]; then
        add_location_row "Entrées du menu clic droit" "$menu_dir/" \
            "${#menu_labels[@]} fichier(s) : $(join_comma "${menu_labels[@]}")" \
            "${#menu_labels[@]} entrée(s)"
    fi
    if [ -n "${PERSIST_DIR:-}" ] && [ -d "$PERSIST_DIR" ]; then
        add_location_row "Copie permanente de l'installeur" "$PERSIST_DIR/" \
            "à relancer pour désinstaller ou ajouter une fonctionnalité"
    fi
    if [ -f "${PERSIST_DIR:-/nonexistent}/Mode-d-emploi.pdf" ]; then
        add_location_row "Mode d'emploi (PDF)" "$PERSIST_DIR/Mode-d-emploi.pdf" \
            "aussi accessible par le bouton « Mode d'emploi » de la fenêtre À propos (F1) de l'éditeur"
    fi
    if [ -n "${DESKTOP_DIR:-}" ] && [ "$DESKTOP_DIR/editeur-pdf-avance.desktop" -nt "$INSTALL_MARKER" ]; then
        add_location_row "Raccourci Bureau (éditeur PDF)" "$DESKTOP_DIR/editeur-pdf-avance.desktop"
        add_location_row "Icône de l'éditeur PDF" "$INSTALL_HOME/.local/share/icons/pdf-editor-icon.png" "" "" 0
    fi
    if $DO_CUPS_PDF; then
        add_location_row "Dossier des PDF imprimés" "$INSTALL_HOME/PDF/" \
            "dossier de sortie par défaut de l'imprimante virtuelle"
        bak=""
        [ -e /etc/cups/cups-pdf.conf.bak ] && bak="sauvegarde de l'ancienne : /etc/cups/cups-pdf.conf.bak"
        add_location_row "Configuration de l'imprimante (système)" "/etc/cups/cups-pdf.conf" "$bak"
        add_location_row "Script de notification (système)" "/usr/local/bin/cups-pdf-notify.sh" "" "" 0
        if [ -e "$INSTALL_HOME/.local/share/dolphin-scripts/selinux-cups-pdf-permissive-added" ]; then
            add_location_row "Repère du réglage SELinux" \
                "$INSTALL_HOME/.local/share/dolphin-scripts/selinux-cups-pdf-permissive-added" \
                "permet de retirer proprement ce réglage à la désinstallation" "" 0
        fi
    fi
    # Les lignes marquées 0 n'apparaissent que dans le journal (la fenêtre finale
    # doit rester assez courte pour un écran de portable) :
    if [ "${#PKGS[@]}" -gt 0 ]; then
        add_location_row "Paquets système" "gérés par $PM" \
            "demandés à $PM (certains étaient peut-être déjà présents) : $(printf '%s\n' "${PKGS[@]}" | sort -u | paste -sd',' | sed 's/,/, /g')" \
            "" 0
    fi
}

# Tableau compact pour la fenêtre finale (détails courts, lignes visibles).
render_locations_html() {
    local i bg shown=0 html
    html="<table width='640' cellspacing='0' cellpadding='3'>"
    for i in "${!R_TITLE[@]}"; do
        [ "${R_SHOW[$i]}" = "1" ] || continue
        bg="#ffffff"; [ $((shown % 2)) -eq 0 ] && bg="#f1f3f6"
        shown=$((shown + 1))
        html+="<tr bgcolor='$bg'><td valign='top' width='190'><b>$(printf '%s' "${R_TITLE[$i]}" | html_escape)</b></td>"
        html+="<td valign='top'><code>$(tilde_path "${R_PATH[$i]}" | html_escape)</code>"
        if [ -n "${R_SHORT[$i]}" ]; then
            html+="<br><small><font color='#555555'>$(printf '%s' "${R_SHORT[$i]}" | html_escape)</font></small>"
        fi
        html+="</td></tr>"
    done
    html+="</table>"
    printf '%s' "$html"
}

# Version texte complète pour le journal (chemins absolus, tous les détails).
render_locations_text() {
    local i
    for i in "${!R_TITLE[@]}"; do
        printf '* %s\n    %s\n' "${R_TITLE[$i]}" "${R_PATH[$i]}"
        [ -n "${R_DETAIL[$i]}" ] && printf '    %s\n' "${R_DETAIL[$i]}"
    done
}

# Tableau « où la trouver / ce que ça fait » construit à partir des lignes
# « - Sur un PDF : Reconnaître le texte... » du résumé.
render_features_html() {
    local line where what shown=0 bg html
    html="<table width='640' cellspacing='0' cellpadding='3'>"
    while IFS= read -r line; do
        case "$line" in "- "*) ;; *) continue ;; esac
        line="${line#- }"
        if [[ "$line" == *" : "* ]]; then
            where="${line%% : *}"; what="${line#* : }"
        else
            where="Partout"; what="$line"
        fi
        bg="#ffffff"; [ $((shown % 2)) -eq 0 ] && bg="#f1f3f6"
        shown=$((shown + 1))
        html+="<tr bgcolor='$bg'><td valign='top' width='190'><b>$(printf '%s' "$where" | html_escape)</b></td>"
        html+="<td valign='top'>$(printf '%s' "$what" | html_escape)</td></tr>"
    done <<< "$SUMMARY"
    html+="</table>"
    printf '%s' "$html"
}

# Message final : bandeau de succès, fonctions et où les trouver, où c'est
# installé, chemin du journal.
render_final_window_html() {
    local report="$1" out feats FEATURE_ROWS
    feats="$(render_features_html)"
    FEATURE_ROWS=$(printf '%s\n' "$SUMMARY" | grep -c '^- ')
    out="<table width='640' cellspacing='0' cellpadding='8'><tr bgcolor='#e6f4ea'><td>"
    out+="<b><font size='+1' color='#1e6b34'>✅ Installation terminée</font></b><br>"
    out+="<font color='#333333'>${FEATURE_ROWS} entrée(s) ajoutée(s) (clic droit dans Dolphin, imprimante, raccourci)</font>"
    out+="</td></tr></table><br>"
    if [ "${#PKGS_INTROUVABLES[@]}" -gt 0 ]; then
        out+="<table width='640' cellspacing='0' cellpadding='8'><tr bgcolor='#fff4e0'><td>"
        out+="<b><font color='#9a5b00'>⚠ Certains paquets n'ont pas pu être installés</font></b><br>"
        out+="<font color='#333333'>Introuvables dans vos sources de logiciels : <b>$(printf '%s ' "${PKGS_INTROUVABLES[@]}" | html_escape)</b><br>"
        out+="Les fonctions qui en dépendent peuvent ne pas marcher. Vérifiez que vos sources de logiciels sont toutes activées "
        out+="(commande : <code>$(sources_hint)</code>), puis relancez l'installeur : il installera ce qui manque.</font>"
        out+="</td></tr></table><br>"
    fi
    out+="<b>Où la trouver</b><br>$feats<br>"
    out+="<b>Où c'est installé</b><br>$(render_locations_html)<br>"
    if [ -n "$report" ]; then
        out+="<b>Journal d'installation conservé (trace) :</b><br><code>$(tilde_path "$report" | html_escape)</code><br>"
    else
        out+="<b>Le journal n'a pas pu être enregistré</b> - copie temporaire : <code>$LOG</code><br>"
    fi
    out+="<br><small>Redémarrez Dolphin si les menus n'apparaissent pas immédiatement.</small>"
    printf '%s' "$out"
}

# Dossier visible des journaux (repli : dossier personnel si impossible).
report_dir() {
    local dir="${PERSIST_DIR:-$INSTALL_HOME}/journaux"
    if mkdir -p "$dir" 2>/dev/null && [ -w "$dir" ]; then
        printf '%s' "$dir"
    else
        printf '%s' "$INSTALL_HOME"
    fi
}

report_header() {
    local kind="$1" when="${2:-}" version os_name
    version=$(sed -n 's/^# VERSION \([0-9][0-9.]*[0-9]\).*/\1/p' "${INSTALLER_FILE:-}" 2>/dev/null | head -1)
    os_name=$( (. /etc/os-release 2>/dev/null && printf '%s' "$PRETTY_NAME") )
    echo "JOURNAL $kind - Boîte à outils Dolphin v${version:-?}"
    echo "Date : ${when:-$(date '+%d/%m/%Y %H:%M')}   |   Utilisateur : $(whoami)   |   Système : ${os_name:-?}"
}

# Écrit le journal d'installation ; affiche son chemin, code 1 si impossible.
write_install_report() {
    local file
    file="$(report_dir)/installation-$(date +%Y-%m-%d_%H-%M-%S).txt"
    {
        report_header "D'INSTALLATION" "${INSTALL_DATE:-}"
        echo
        echo "=== Ce qui a été installé ==="
        printf '%s\n' "$SUMMARY"
        echo
        if [ "${#PKGS_INTROUVABLES[@]}" -gt 0 ]; then
            echo "=== Paquets introuvables dans vos sources de logiciels (non installés) ==="
            printf '%s\n' "${PKGS_INTROUVABLES[@]}"
            echo "Vérification des sources : $(sources_hint)"
            echo
        fi
        echo "=== Où ont été installés les fichiers ==="
        render_locations_text
        echo
        echo "=== Journal technique ($LOG) ==="
        cat "$LOG" 2>/dev/null || echo "(journal technique introuvable)"
    } 2>/dev/null > "$file" || return 1
    printf '%s' "$file"
}

write_uninstall_report() {
    local file
    file="$(report_dir)/desinstallation-$(date +%Y-%m-%d_%H-%M-%S).txt"
    {
        report_header "DE DÉSINSTALLATION"
        echo
        echo "=== Ce qui a été retiré ==="
        printf '%s\n' "$REMOVED"
        echo
        echo "=== Journal technique ($LOG) ==="
        cat "$LOG" 2>/dev/null || echo "(journal technique introuvable)"
    } 2>/dev/null > "$file" || return 1
    printf '%s' "$file"
}
# --- fin fenêtre emplacements ---

# ============================================================
# Progression et étapes (communes à l'installation et à la désinstallation)
# ============================================================
# Fonctionnalités qui ajoutent un menu clic droit dans Dolphin, dans l'ordre d'exécution.
MENU_FEATURES=(dolphin_convert ocr convert_pdf_odt resize video audio checksum compare_folders format_removable clean_filenames find_duplicates advanced_rename contact_sheet open_krename sync_folders file_rights file_crypt cd_rip pdf_page_picker)
# Tous les identifiants de fonctionnalités (un indicateur DO_<ID> par identifiant).
FEATURE_IDS=("${MENU_FEATURES[@]}" cups_pdf pdf_desktop_shortcut ai_assistant pdf_fonts user_data)
# Étapes affichées dans la fenêtre de progression : « Étape k sur N », le nom
# de l'étape en cours et la liste ✓ (fait) / ⏳ (en cours) / · (à venir).
STEP_ORDER=(pkgs "${MENU_FEATURES[@]}" ai_assistant pdf_fonts cups_pdf)
STEPS=()
CUR_STEP=""
RUN_MODE=""          # « install » ou « uninstall » (change seulement la façon de fermer la fenêtre)

# Remet tous les indicateurs DO_<ID> à « false », puis active ceux de la sélection ($1, un identifiant par ligne).
init_feature_flags() {
    local id
    for id in "${FEATURE_IDS[@]}"; do printf -v "DO_${id^^}" '%s' false; done
}
parse_selection() {
    local item id
    while IFS= read -r item; do
        for id in "${FEATURE_IDS[@]}"; do
            [ "$item" = "$id" ] && printf -v "DO_${id^^}" '%s' true
        done
    done <<< "$1"
}

# Exécute « <prefixe>_<id> » (install_ocr, uninstall_ocr…) si la fonctionnalité est choisie.
run_feature() {
    local flag="DO_${2^^}"
    if [ "${!flag}" = "true" ]; then "$1_$2"; fi
}

# Vrai si au moins une fonctionnalité qui ajoute un menu Dolphin est choisie.
menu_feature_selected() {
    local id flag
    for id in "${MENU_FEATURES[@]}"; do
        flag="DO_${id^^}"
        [ "${!flag}" = "true" ] && return 0
    done
    return 1
}

# Recharge le cache des menus de KDE ($1 = pourcentage affiché).
reload_kde_menus() {
    progress "$1" "Rechargement du cache KDE..."
    kbuildsycoca6 --noincremental &>> "$LOG" || kbuildsycoca5 --noincremental &>> "$LOG" || true
}

feature_title() {
    # titre d'une fonctionnalité d'après le catalogue ; « pkgs » = paquets système
    if [ "$1" = "pkgs" ]; then printf 'Paquets système'; return; fi
    printf '%s\n' "$FEATURE_CATALOG" | awk -F'\t' -v id="$1" '$1==id {print $4; exit}'
}

build_steps() {
    # STEPS = paquets système + fonctionnalités choisies, dans l'ordre d'exécution
    STEPS=()
    local id flag
    for id in "${STEP_ORDER[@]}"; do
        if [ "$id" = "pkgs" ]; then STEPS+=(pkgs); continue; fi
        flag="DO_${id^^}"
        [ "${!flag}" = "true" ] && STEPS+=("$id")
    done
}

step_begin() { CUR_STEP="$1"; slog "étape : $1"; }

progress_parts() {
    # Remplit P_K, P_N, P_NAME, P_LIST_QT (pour la fenêtre Qt) et P_LIST_HTML (kdialog)
    local i id state="done" title
    P_K=""; P_N="${#STEPS[@]}"; P_NAME=""; P_LIST_QT=""; P_LIST_HTML=""
    [ -z "$CUR_STEP" ] || [ "$P_N" -eq 0 ] && return
    for i in "${!STEPS[@]}"; do
        id="${STEPS[$i]}"; title="$(feature_title "$id")"
        if [ "$id" = "$CUR_STEP" ]; then
            P_K=$((i + 1)); P_NAME="$title"; state="todo"
            P_LIST_QT+="c:$title|"
            P_LIST_HTML+="<b>⏳&nbsp;${title// /&nbsp;}</b> &nbsp; "
        elif [ "$state" = "done" ]; then
            P_LIST_QT+="d:$title|"
            P_LIST_HTML+="<font color='#2e7d32'>✓&nbsp;${title// /&nbsp;}</font> &nbsp; "
        else
            P_LIST_QT+="t:$title|"
            P_LIST_HTML+="<font color='#777777'>·&nbsp;${title// /&nbsp;}</font> &nbsp; "
        fi
    done
}

progress_label() {
    # Texte pour la fenêtre kdialog de secours : largeur FIXE (sans cela la
    # fenêtre s'étirait sur tout l'écran avec une longue liste d'étapes).
    local text="$1"
    progress_parts
    if [ -z "$P_K" ]; then printf '%s' "$text"; return; fi
    printf "<table width='520'><tr><td><b>Étape %s sur %s — %s</b><br>%s<br><br>%s</td></tr></table>" \
        "$P_K" "$P_N" "$P_NAME" "$text" "$P_LIST_HTML"
}

progress() {
    local value="$1" text="$2" clean
    if [ "${UI_QT:-false}" = "true" ]; then
        progress_parts
        clean="${text//$'\t'/ }"; clean="${clean//$'\n'/ }"
        printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$value" "$P_K" "$P_N" "$P_NAME" "$clean" "$P_LIST_QT" >&9 2>/dev/null || true
        return
    fi
    text="$(progress_label "$text")"
    if [ -n "$QDBUS_CMD" ]; then
        "$QDBUS_CMD" "$DBUS_SERVICE" "$DBUS_PATH" Set "" value "$value" &> /dev/null || true
        "$QDBUS_CMD" "$DBUS_SERVICE" "$DBUS_PATH" setLabelText "$text" &> /dev/null || true
    fi
}

close_progress() {
    if [ "${UI_QT:-false}" = "true" ]; then
        [ "$RUN_MODE" = "uninstall" ] && return 0      # désinstallation : l'assistant reste ouvert pour le résumé
        printf 'CLOSE\n' >&9 2>/dev/null || true
        exec 9>&-
        [ -n "$UI_PID" ] && wait "$UI_PID" 2>/dev/null
        rm -f "$PROGRESS_FIFO"
        keep_wizard_log
        wizard_cleanup
        UI_QT=false
        return
    fi
    if [ -n "$QDBUS_CMD" ]; then
        "$QDBUS_CMD" "$DBUS_SERVICE" "$DBUS_PATH" close &> /dev/null || true
    fi
}

# ============================================================
# Installation : une fonction par étape
# ============================================================
check_step() {
    local exit_code=$1
    local step_name="$2"
    if [ "$exit_code" -ne 0 ]; then
        slog "ÉCHEC de l'étape : $step_name (code $exit_code)"
        INSTALL_DONE=true
        close_progress
        if [ "${UI_QT:-false}" = "true" ] && [ -n "${WIZ_PID:-}" ]; then      # désinstallation : l'assistant restait ouvert
            printf 'CLOSE\n' >&9 2>/dev/null || true; sleep 0.5; kill "$WIZ_PID" 2>/dev/null || true; UI_QT=false
        fi
        kdialog --error "Échec de l'étape : $step_name

Consultez le journal pour le détail :
/tmp/install-dolphin-cups.log"
        exit 1
    fi
}

# Étape « paquets système » : installe ce que les fonctionnalités choisies demandent.
install_system_packages() {
    if $MAJ_SIMPLE && ! $MAJ_NEED_ROOT; then
        progress 10 "Aucun composant à ajouter..."
        return 0
    fi
    progress 5 "Préparation de la liste des paquets..."
    PKGS=()
    # Les paquets viennent de feature_pkgs (noms adaptés à la distribution). ffmpeg est traité à part plus bas.
    # poppler-utils (pdftotext) sert à détecter si le PDF contient du texte exploitable.
    for id in $SELECTION; do
        for p in $(feature_pkgs "$id"); do
            [ "$p" = "ffmpeg" ] && continue
            [[ " ${PKGS[*]} " == *" $p "* ]] || PKGS+=("$p")
        done
    done

    if [ "${#PKGS[@]}" -gt 0 ]; then
        record_new_packages "${PKGS[@]}"
        progress 10 "Installation des paquets système..."
        pm_refresh
        pm_install_tolerant "${PKGS[@]}" &>> "$LOG"
        check_step $? "Installation des paquets système"
    fi

    if $DO_CUPS_PDF; then
        run_sudo systemctl enable --now cups &>> "$LOG"
        check_step $? "Démarrage du service CUPS"
    fi

    if $DO_VIDEO || $DO_AUDIO || $DO_CD_RIP; then
        if [ "$DIST_FAMILY" = "fedora" ]; then
            progress 25 "Ajout du dépôt RPM Fusion..."
            run_sudo dnf install -y "https://download1.rpmfusion.org/free/fedora/rpmfusion-free-release-$(rpm -E %fedora).noarch.rpm" &>> "$LOG" || true
        fi

        record_new_packages ffmpeg
        progress 28 "Installation de ffmpeg..."
        if [ "$DIST_FAMILY" = "fedora" ] && rpm -q ffmpeg-free &> /dev/null; then
            run_sudo dnf install -y --allowerasing ffmpeg &>> "$LOG"
        else
            pm_install ffmpeg &>> "$LOG"
        fi
        check_step $? "Installation de ffmpeg"
    fi
}

# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 🖼️  CONVERSION D'IMAGES / PDF / ICO (INSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
install_dolphin_convert() {
    step_begin dolphin_convert
    progress 30 "Installation des scripts de conversion..."

    cp "$SCRIPT_DIR/scripts/convert_to_pdf.sh" "$INSTALL_HOME/scripts/dolphin/convert_to_pdf.sh"

    cp "$SCRIPT_DIR/scripts/convert_image.sh" "$INSTALL_HOME/scripts/dolphin/convert_image.sh"

    cp "$SCRIPT_DIR/scripts/merge_pdf.sh" "$INSTALL_HOME/scripts/dolphin/merge_pdf.sh"
    cp -f "$SCRIPT_DIR/scripts/i18n.py" "$INSTALL_HOME/scripts/dolphin/i18n.py"
    cp -f "$SCRIPT_DIR/scripts/i18n_en.py" "$INSTALL_HOME/scripts/dolphin/i18n_en.py"
    cp "$SCRIPT_DIR/scripts/pdf_compress.py" "$INSTALL_HOME/scripts/dolphin/pdf_compress.py"
    chmod +x "$INSTALL_HOME/scripts/dolphin/pdf_compress.py"
    cp "$SCRIPT_DIR/scripts/pdf_finish.py" "$INSTALL_HOME/scripts/dolphin/pdf_finish.py"
    cp "$SCRIPT_DIR/scripts/pdf_ai.py" "$INSTALL_HOME/scripts/dolphin/pdf_ai.py"
    cp "$SCRIPT_DIR/scripts/pdf_ai_review.py" "$INSTALL_HOME/scripts/dolphin/pdf_ai_review.py"
    cp "$SCRIPT_DIR/scripts/pdf_ui.py" "$INSTALL_HOME/scripts/dolphin/pdf_ui.py"
    cp "$SCRIPT_DIR/scripts/pdf_render.py" "$INSTALL_HOME/scripts/dolphin/pdf_render.py"
    cp "$SCRIPT_DIR/scripts/pdf_fixtext.py" "$INSTALL_HOME/scripts/dolphin/pdf_fixtext.py"
    cp "$SCRIPT_DIR/scripts/pdf_scanclean.py" "$INSTALL_HOME/scripts/dolphin/pdf_scanclean.py"
    cp "$SCRIPT_DIR/scripts/pdf_photo.py" "$INSTALL_HOME/scripts/dolphin/pdf_photo.py"
    cp "$SCRIPT_DIR/scripts/pdf_papier.py" "$INSTALL_HOME/scripts/dolphin/pdf_papier.py"
    cp "$SCRIPT_DIR/scripts/pdf_masque.py" "$INSTALL_HOME/scripts/dolphin/pdf_masque.py"
    cp "$SCRIPT_DIR/scripts/pdf_numeros.py" "$INSTALL_HOME/scripts/dolphin/pdf_numeros.py"
    cp "$SCRIPT_DIR/scripts/pdf_rectoverso.py" "$INSTALL_HOME/scripts/dolphin/pdf_rectoverso.py"
    cp "$SCRIPT_DIR/scripts/pdf_viewer_pages.py" "$INSTALL_HOME/scripts/dolphin/pdf_viewer_pages.py"
    cp "$SCRIPT_DIR/scripts/pdf_annot.py" "$INSTALL_HOME/scripts/dolphin/pdf_annot.py"
    cp "$SCRIPT_DIR/scripts/pdf_grid.py" "$INSTALL_HOME/scripts/dolphin/pdf_grid.py"
    cp "$SCRIPT_DIR/scripts/pdf_canvas.py" "$INSTALL_HOME/scripts/dolphin/pdf_canvas.py"
    cp "$SCRIPT_DIR/scripts/pdf_dialogs.py" "$INSTALL_HOME/scripts/dolphin/pdf_dialogs.py"
    cp "$SCRIPT_DIR/scripts/pdf_viewer.py" "$INSTALL_HOME/scripts/dolphin/pdf_viewer.py"
    cp "$SCRIPT_DIR/scripts/pdf_scan_ui.py" "$INSTALL_HOME/scripts/dolphin/pdf_scan_ui.py"
    cp "$SCRIPT_DIR/scripts/pdf_calib_ui.py" "$INSTALL_HOME/scripts/dolphin/pdf_calib_ui.py"
    cp "$SCRIPT_DIR/scripts/pdf_print_ui.py" "$INSTALL_HOME/scripts/dolphin/pdf_print_ui.py"
    cp "$SCRIPT_DIR/scripts/pdf_create.py" "$INSTALL_HOME/scripts/dolphin/pdf_create.py"
    cp "$SCRIPT_DIR/scripts/pdf_import.py" "$INSTALL_HOME/scripts/dolphin/pdf_import.py"
    cp "$SCRIPT_DIR/scripts/pdf_accounts.py" "$INSTALL_HOME/scripts/dolphin/pdf_accounts.py"
    cp "$SCRIPT_DIR/scripts/projet.py" "$INSTALL_HOME/scripts/dolphin/projet.py"
    cp "$SCRIPT_DIR/scripts/signalement.py" "$INSTALL_HOME/scripts/dolphin/signalement.py"
    cp "$SCRIPT_DIR/scripts/nouveautes.py" "$INSTALL_HOME/scripts/dolphin/nouveautes.py"
    cp "$SCRIPT_DIR/scripts/dons.py" "$INSTALL_HOME/scripts/dolphin/dons.py"
    cp "$SCRIPT_DIR/scripts/nouveautes.png" "$SCRIPT_DIR/scripts/nouveautes_en.png" "$INSTALL_HOME/scripts/dolphin/"
    cp "$SCRIPT_DIR/scripts/miseajour.py" "$INSTALL_HOME/scripts/dolphin/miseajour.py"
    cp "$SCRIPT_DIR/scripts/ocr_langues.py" "$INSTALL_HOME/scripts/dolphin/ocr_langues.py"
    cp "$SCRIPT_DIR/scripts/office.py" "$INSTALL_HOME/scripts/dolphin/office.py"
    cp "$SCRIPT_DIR/scripts/pdf_viewer_ia.py" "$INSTALL_HOME/scripts/dolphin/pdf_viewer_ia.py"
    cp "$SCRIPT_DIR/scripts/pdf_viewer_texte.py" "$INSTALL_HOME/scripts/dolphin/pdf_viewer_texte.py"
    cp "$SCRIPT_DIR/scripts/pdf_viewer_gomme.py" "$INSTALL_HOME/scripts/dolphin/pdf_viewer_gomme.py"
    cp "$SCRIPT_DIR/scripts/pdf_lot.py" "$INSTALL_HOME/scripts/dolphin/pdf_lot.py"
    cp "$SCRIPT_DIR/scripts/pdf_envoi.py" "$INSTALL_HOME/scripts/dolphin/pdf_envoi.py"
    cp "$SCRIPT_DIR/scripts/pdf_ordre.py" "$INSTALL_HOME/scripts/dolphin/pdf_ordre.py"
    cp "$SCRIPT_DIR/scripts/outils_commun.py" "$INSTALL_HOME/scripts/dolphin/outils_commun.py"
    cp "$SCRIPT_DIR/scripts/pdf_print.py" "$INSTALL_HOME/scripts/dolphin/pdf_print.py"
    cp "$SCRIPT_DIR/scripts/scan_tools.py" "$INSTALL_HOME/scripts/dolphin/scan_tools.py"
    cp "$SCRIPT_DIR/scripts/printer_calibration.py" "$INSTALL_HOME/scripts/dolphin/printer_calibration.py"
    chmod +x "$INSTALL_HOME/scripts/dolphin/pdf_finish.py"
    cp "$SCRIPT_DIR/scripts/pdf_forms_engine.py" "$INSTALL_HOME/scripts/dolphin/pdf_forms_engine.py"
    cp "$SCRIPT_DIR/scripts/pdf_forms_ui.py" "$INSTALL_HOME/scripts/dolphin/pdf_forms_ui.py"
    chmod +x "$INSTALL_HOME/scripts/dolphin/pdf_forms_engine.py" "$INSTALL_HOME/scripts/dolphin/pdf_forms_ui.py"

    cp "$SCRIPT_DIR/scripts/images_to_pdf.sh" "$INSTALL_HOME/scripts/dolphin/images_to_pdf.sh"

    chmod +x "$INSTALL_HOME/scripts/dolphin/convert_to_pdf.sh" "$INSTALL_HOME/scripts/dolphin/convert_image.sh" "$INSTALL_HOME/scripts/dolphin/merge_pdf.sh" "$INSTALL_HOME/scripts/dolphin/images_to_pdf.sh"

    cat > "$INSTALL_HOME/.local/share/kio/servicemenus/convert-to-pdf.desktop" << EOF
[Desktop Entry]
Type=Service
ServiceTypes=KonqPopupMenu/Plugin
MimeType=application/vnd.openxmlformats-officedocument.wordprocessingml.document;application/vnd.oasis.opendocument.text;text/plain;image/jpeg;image/png;
X-KDE-Priority=TopLevel
Actions=convertToPDF

[Desktop Action convertToPDF]
Name=PDF : Convertir en PDF
Icon=application-pdf
Exec=$INSTALL_HOME/scripts/dolphin/convert_to_pdf.sh "%F"
EOF

    cat > "$INSTALL_HOME/.local/share/kio/servicemenus/convert-to-pdf-fusion.desktop" << EOF
[Desktop Entry]
Type=Service
ServiceTypes=KonqPopupMenu/Plugin
MimeType=application/pdf;
X-KDE-Priority=TopLevel
X-KDE-MinNumberOfUrls=2
Actions=mergePDF

[Desktop Action mergePDF]
Name=PDF : Fusionner en PDF
Icon=application-pdf
Exec=$INSTALL_HOME/scripts/dolphin/merge_pdf.sh %F
EOF

    cat > "$INSTALL_HOME/.local/share/kio/servicemenus/images-to-pdf.desktop" << EOF
[Desktop Entry]
Type=Service
ServiceTypes=KonqPopupMenu/Plugin
MimeType=image/jpeg;image/png;image/gif;image/webp;image/bmp;
X-KDE-Priority=TopLevel
X-KDE-MinNumberOfUrls=2
Actions=imagesToPDF

[Desktop Action imagesToPDF]
Name=PDF : Combiner en 1 seul PDF
Icon=application-pdf
Exec=$INSTALL_HOME/scripts/dolphin/images_to_pdf.sh %F
EOF

    cat > "$INSTALL_HOME/.local/share/kio/servicemenus/convert-images.desktop" << EOF
[Desktop Entry]
Type=Service
ServiceTypes=KonqPopupMenu/Plugin
MimeType=image/*;image/jpeg;image/png;image/gif;image/webp;image/vnd.microsoft.icon;image/x-icon;
X-KDE-Priority=TopLevel
Actions=convertToPNG;convertToJPG;convertToGIF;convertToWEBP;convertToICO;convertICOtoPNG
Icon=image-x-generic

[Desktop Action convertToPNG]
Name=Convertir en PNG
Icon=image-x-generic
Exec=$INSTALL_HOME/scripts/dolphin/convert_image.sh png "%f"

[Desktop Action convertToJPG]
Name=Convertir en JPG
Icon=image-x-generic
Exec=$INSTALL_HOME/scripts/dolphin/convert_image.sh jpg "%f"

[Desktop Action convertToGIF]
Name=Convertir en GIF
Icon=image-x-generic
Exec=$INSTALL_HOME/scripts/dolphin/convert_image.sh gif "%f"

[Desktop Action convertToWEBP]
Name=Convertir en WEBP
Icon=image-x-generic
Exec=$INSTALL_HOME/scripts/dolphin/convert_image.sh webp "%f"

[Desktop Action convertToICO]
Name=Convertir en ICO
Icon=image-x-generic
Exec=$INSTALL_HOME/scripts/dolphin/convert_image.sh ico "%f"

[Desktop Action convertICOtoPNG]
Name=Convertir ICO en PNG
Icon=image-x-generic
Exec=$INSTALL_HOME/scripts/dolphin/convert_image.sh png "%f"
EOF

    chmod +x "$INSTALL_HOME/.local/share/kio/servicemenus/convert-to-pdf.desktop" \
        "$INSTALL_HOME/.local/share/kio/servicemenus/convert-to-pdf-fusion.desktop" \
        "$INSTALL_HOME/.local/share/kio/servicemenus/images-to-pdf.desktop" \
        "$INSTALL_HOME/.local/share/kio/servicemenus/convert-images.desktop"
}

# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 🔍 OCR - RECONNAISSANCE DE TEXTE SUR PDF (INSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
install_ocr() {
    step_begin ocr
    progress 45 "Installation du script OCR..."

    cp "$SCRIPT_DIR/scripts/ocr_pdf.sh" "$INSTALL_HOME/scripts/dolphin/ocr_pdf.sh"

    chmod +x "$INSTALL_HOME/scripts/dolphin/ocr_pdf.sh"

    cat > "$INSTALL_HOME/.local/share/kio/servicemenus/ocr-pdf.desktop" << EOF
[Desktop Entry]
Type=Service
ServiceTypes=KonqPopupMenu/Plugin
MimeType=application/pdf;
X-KDE-Priority=TopLevel
Actions=ocrPDF

[Desktop Action ocrPDF]
Name=Reconnaître le texte du PDF (OCR)
Icon=application-pdf
Exec=$INSTALL_HOME/scripts/dolphin/ocr_pdf.sh %F
EOF

    chmod +x "$INSTALL_HOME/.local/share/kio/servicemenus/ocr-pdf.desktop"
}

# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 📄 CONVERSION PDF → ODT (INSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
install_convert_pdf_odt() {
    step_begin convert_pdf_odt
    progress 50 "Installation du script de conversion PDF -> ODT..."

    cp "$SCRIPT_DIR/scripts/convert_pdf_to_odt.sh" "$INSTALL_HOME/scripts/dolphin/convert_pdf_to_odt.sh"

    chmod +x "$INSTALL_HOME/scripts/dolphin/convert_pdf_to_odt.sh"

    cat > "$INSTALL_HOME/.local/share/kio/servicemenus/convert-pdf-odt.desktop" << EOF
[Desktop Entry]
Type=Service
ServiceTypes=KonqPopupMenu/Plugin
MimeType=application/pdf;
X-KDE-Priority=TopLevel
Actions=convertPdfOdt

[Desktop Action convertPdfOdt]
Name=Convertir en ODT
Icon=application-pdf
Exec=$INSTALL_HOME/scripts/dolphin/convert_pdf_to_odt.sh %F
EOF

    chmod +x "$INSTALL_HOME/.local/share/kio/servicemenus/convert-pdf-odt.desktop"
}

# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 📐 REDIMENSIONNEMENT D'IMAGES EN MASSE (INSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
install_resize() {
    step_begin resize
    progress 55 "Installation du script de redimensionnement..."

    cp "$SCRIPT_DIR/scripts/resize_images.sh" "$INSTALL_HOME/scripts/dolphin/resize_images.sh"

    chmod +x "$INSTALL_HOME/scripts/dolphin/resize_images.sh"

    cat > "$INSTALL_HOME/.local/share/kio/servicemenus/resize-images.desktop" << EOF
[Desktop Entry]
Type=Service
ServiceTypes=KonqPopupMenu/Plugin
MimeType=image/*;image/jpeg;image/png;image/gif;image/webp;
X-KDE-Priority=TopLevel
Actions=resizeImages

[Desktop Action resizeImages]
Name=Redimensionner les images
Icon=image-resize-symbolic
Exec=$INSTALL_HOME/scripts/dolphin/resize_images.sh %F
EOF

    chmod +x "$INSTALL_HOME/.local/share/kio/servicemenus/resize-images.desktop"
}

# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 🎬 TRAITEMENT VIDÉO (MP4/WEBM/MKV) (INSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
install_video() {
    step_begin video
    progress 58 "Installation du script vidéo..."

    cp "$SCRIPT_DIR/scripts/convert_video.sh" "$INSTALL_HOME/scripts/dolphin/convert_video.sh"

    chmod +x "$INSTALL_HOME/scripts/dolphin/convert_video.sh"

    cat > "$INSTALL_HOME/.local/share/kio/servicemenus/convert-video.desktop" << EOF
[Desktop Entry]
Type=Service
ServiceTypes=KonqPopupMenu/Plugin
MimeType=video/*;
X-KDE-Priority=TopLevel
Actions=videoToMP4;videoToWEBM;videoToMKVH265;videoExtractAudio;videoCompress
Icon=video-x-generic

[Desktop Action videoToMP4]
Name=Convertir en MP4
Icon=video-x-generic
Exec=$INSTALL_HOME/scripts/dolphin/convert_video.sh mp4 "%f"

[Desktop Action videoToWEBM]
Name=Convertir en WEBM
Icon=video-x-generic
Exec=$INSTALL_HOME/scripts/dolphin/convert_video.sh webm "%f"

[Desktop Action videoToMKVH265]
Name=Convertir en MKV (H.265, meilleure compression)
Icon=video-x-generic
Exec=$INSTALL_HOME/scripts/dolphin/convert_video.sh mkv_h265 "%f"

[Desktop Action videoExtractAudio]
Name=Extraire l'audio
Icon=audio-x-generic
Exec=$INSTALL_HOME/scripts/dolphin/convert_video.sh extract_audio %F

[Desktop Action videoCompress]
Name=Compresser la vidéo
Icon=video-x-generic
Exec=$INSTALL_HOME/scripts/dolphin/convert_video.sh compress "%f"
EOF

    chmod +x "$INSTALL_HOME/.local/share/kio/servicemenus/convert-video.desktop"
}

# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 🎵 TRAITEMENT AUDIO (MP3/OGG/WAV/FLAC) (INSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
install_audio() {
    step_begin audio
    progress 59 "Installation du script audio..."

    cp "$SCRIPT_DIR/scripts/convert_audio.sh" "$INSTALL_HOME/scripts/dolphin/convert_audio.sh"

    chmod +x "$INSTALL_HOME/scripts/dolphin/convert_audio.sh"

    cat > "$INSTALL_HOME/.local/share/kio/servicemenus/convert-audio.desktop" << EOF
[Desktop Entry]
Type=Service
ServiceTypes=KonqPopupMenu/Plugin
MimeType=audio/*;
X-KDE-Priority=TopLevel
Actions=audioConvert;audioNormalize;audioMerge
Icon=audio-x-generic

[Desktop Action audioConvert]
Name=Convertir l'audio
Icon=audio-x-generic
Exec=$INSTALL_HOME/scripts/dolphin/convert_audio.sh convert "%f"

[Desktop Action audioNormalize]
Name=Normaliser le volume
Icon=audio-x-generic
Exec=$INSTALL_HOME/scripts/dolphin/convert_audio.sh normalize "%f"

[Desktop Action audioMerge]
Name=Fusionner les fichiers audio sélectionnés (bout à bout)
Icon=audio-x-generic
Exec=$INSTALL_HOME/scripts/dolphin/convert_audio.sh merge %F
EOF

    chmod +x "$INSTALL_HOME/.local/share/kio/servicemenus/convert-audio.desktop"
}

# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 🔐 EMPREINTES DE FICHIERS (CHECKSUM) (INSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# ============================================================
# ▓▓▓ ASSISTANT IA LOCAL (INSTALLATION) ▓▓▓
# Tout est automatique quand la case est cochée (après une fenêtre de confirmation) : installe Ollama s'il
# manque (script officiel d'ollama.com), le démarre, télécharge le modèle fixe, l'essaie pour de vrai, puis
# active l'assistant dans l'éditeur de PDF (fichier-témoin). En cas de problème : message clair, rien de cassé.
# ============================================================
AI_MODEL="gemma4:12b"          # identique à MODEL_DEFAULT dans scripts/pdf_ai.py
AI_FLAG_DIR_REL=".config/dolphin-scripts"
AI_NOTE=""

# Dossier où Ollama range ses modèles (pour mesurer la place libre)
ai_models_dir() {
    if [ -n "$OLLAMA_MODELS" ]; then echo "$OLLAMA_MODELS"
    elif [ -d /usr/share/ollama/.ollama/models ]; then echo /usr/share/ollama/.ollama/models
    else echo "${INSTALL_HOME:-$HOME}/.ollama/models"; fi
}

# Un lecteur de CD/DVD est-il présent ? (le noyau crée /dev/sr0 dès qu'un lecteur est détecté, disque ou non).
# DOLPHIN_LECTEUR_OPTIQUE=non|oui force la réponse (essais).
lecteur_optique_present() {
    local d
    case "${DOLPHIN_LECTEUR_OPTIQUE:-}" in non) return 1 ;; oui) return 0 ;; esac
    for d in /dev/sr[0-9]* /dev/cdrom /dev/dvd; do [ -e "$d" ] && return 0; done
    [ -r /proc/sys/dev/cdrom/info ] && grep -Eq '^drive name:[[:space:]]*[^[:space:]]' /proc/sys/dev/cdrom/info 2>/dev/null && return 0
    return 1
}

# Remplit AI_BLOCK_REASON (vide = la machine convient). Critères : 8 Go de RAM, 10 Go de mémoire vidéo,
# et assez de place disque pour garder 20 Go libres après le modèle (~8 Go).
ai_hardware_check() {
    AI_BLOCK_REASON=""
    local ram_mb vram_mb=0 f v dir free_gb need
    ram_mb=$(awk '/^MemTotal:/{print int($2/1024)}' /proc/meminfo 2>/dev/null)
    ram_mb=${ram_mb:-0}
    for f in /sys/class/drm/card*/device/mem_info_vram_total; do
        [ -r "$f" ] || continue
        v=$(( $(cat "$f" 2>/dev/null || echo 0) / 1048576 ))
        [ "$v" -gt "$vram_mb" ] && vram_mb=$v
    done
    if command -v nvidia-smi >/dev/null 2>&1; then
        for v in $(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits 2>/dev/null); do
            case "$v" in ''|*[!0-9]*) continue ;; esac
            [ "$v" -gt "$vram_mb" ] && vram_mb=$v
        done
    fi
    if [ "$ram_mb" -lt 7500 ]; then
        AI_BLOCK_REASON="moins de 8 Go de mémoire vive ($(( ram_mb / 1024 )) Go détectés)."
    elif [ "$vram_mb" -eq 0 ]; then
        AI_BLOCK_REASON="aucune carte graphique avec assez de mémoire détectée (il faut au moins 10 Go de mémoire vidéo ; sans elle l'IA serait beaucoup trop lente)."
    elif [ "$vram_mb" -lt 9500 ]; then
        AI_BLOCK_REASON="la carte graphique n'a que $(( vram_mb / 1024 )) Go de mémoire vidéo (il en faut au moins 10)."
    else
        dir=$(ai_models_dir)
        while [ ! -d "$dir" ] && [ "$dir" != "/" ]; do dir=$(dirname "$dir"); done
        free_gb=$(df -Pk "$dir" 2>/dev/null | awk 'NR==2{print int($4/1048576)}')
        free_gb=${free_gb:-0}
        need=30                                   # ~8 Go de modèle + 20 Go à garder libres + marge
        if command -v ollama >/dev/null 2>&1 && ollama list 2>/dev/null | awk 'NR>1{print $1}' | grep -qx "$AI_MODEL"; then need=20; fi
        if [ "$free_gb" -lt "$need" ]; then
            AI_BLOCK_REASON="pas assez de place disque (${free_gb} Go libres ; il faut en garder au moins 20 après le modèle, soit ${need} Go libres avant)."
        fi
    fi
}

# Télécharge puis lance le script d'installation officiel d'Ollama (ollama.com) avec les droits administrateur.
# Sert aussi à METTRE À JOUR Ollama (le script remplace la version existante ; les modèles sont conservés).
ai_install_ollama() {
    local sc
    sc=$(mktemp /tmp/ollama-install.XXXXXX)
    slog "assistant IA : téléchargement du script officiel d'Ollama"
    if ! curl -fsSL --retry 3 --connect-timeout 20 https://ollama.com/install.sh -o "$sc" >> "$LOG" 2>&1; then
        rm -f "$sc"; return 1
    fi
    run_sudo sh "$sc" >> "$LOG" 2>&1
    local rc=$?
    rm -f "$sc"
    [ "$rc" -eq 0 ] && command -v ollama >/dev/null 2>&1
}

# Attend qu'Ollama réponde (le démarre au besoin) ; échoue si rien ne répond après ~60 s.
ai_wait_ollama() {
    local i started=false
    for i in $(seq 1 30); do
        ollama list >/dev/null 2>&1 && return 0
        if ! $started && [ "$i" -ge 4 ]; then
            started=true
            if command -v systemctl >/dev/null 2>&1 && systemctl list-unit-files ollama.service >/dev/null 2>&1; then
                run_sudo systemctl enable --now ollama >> "$LOG" 2>&1
            else
                nohup ollama serve >> "$LOG" 2>&1 &
            fi
        fi
        sleep 2
    done
    return 1
}

install_ai_assistant() {
    step_begin ai_assistant
    local cfg="$INSTALL_HOME/$AI_FLAG_DIR_REL" out updated=false
    mkdir -p "$cfg"
    # 1) Ollama : installé s'il manque
    if ! command -v ollama >/dev/null 2>&1; then
        progress 86 "Assistant IA : installation d'Ollama (téléchargement de plusieurs centaines de Mo)..."
        if ! ai_install_ollama; then
            AI_NOTE="Ollama n'a pas pu être installé automatiquement (pas de connexion, ou script refusé) : l'assistant IA n'est PAS activé. Installez-le depuis https://ollama.com/download puis relancez l'installeur. Détails dans le journal."
            slog "assistant IA : échec de l'installation d'Ollama"
            return 0
        fi
        updated=true
    fi
    # 2) Ollama répond
    progress 88 "Assistant IA : démarrage d'Ollama..."
    if ! ai_wait_ollama; then
        AI_NOTE="Ollama est installé mais ne répond pas : l'assistant IA n'est PAS activé. Essayez : systemctl status ollama (puis relancez l'installeur). Détails dans le journal."
        slog "assistant IA : ollama ne répond pas"
        return 0
    fi
    # 3) modèle : téléchargé s'il manque (si Ollama est trop ancien pour lui, il est mis à jour une fois)
    if ! ollama list 2>>"$LOG" | awk 'NR>1{print $1}' | grep -qx "$AI_MODEL"; then
        progress 90 "Assistant IA : téléchargement du modèle $AI_MODEL (environ 8 Go, de 10 à 40 minutes selon la connexion)..."
        slog "assistant IA : ollama pull $AI_MODEL"
        out=$(ollama pull "$AI_MODEL" 2>&1); local rc=$?
        printf '%s\n' "$out" >> "$LOG"
        if [ "$rc" -ne 0 ] && ! $updated && printf '%s' "$out" | grep -qi "newer version\|requires a newer\|unsupported"; then
            progress 91 "Assistant IA : mise à jour d'Ollama (trop ancien pour ce modèle)..."
            if ai_install_ollama && ai_wait_ollama; then
                out=$(ollama pull "$AI_MODEL" 2>&1); rc=$?
                printf '%s\n' "$out" >> "$LOG"
            fi
        fi
        if [ "$rc" -ne 0 ]; then
            AI_NOTE="Le modèle $AI_MODEL n'a pas pu être téléchargé (connexion interrompue, ou place insuffisante). L'assistant IA n'est PAS activé. Relancez l'installeur, ou essayez : ollama pull $AI_MODEL"
            slog "assistant IA : échec du téléchargement du modèle"
            return 0
        fi
    fi
    # 4) essai réel : le modèle se charge-t-il et répond-il ? (vérifie aussi la carte graphique)
    progress 96 "Assistant IA : essai du modèle..."
    if ! curl -s -m 900 http://127.0.0.1:11434/api/generate \
         -d "{\"model\":\"$AI_MODEL\",\"prompt\":\"Réponds seulement : OK\",\"stream\":false,\"options\":{\"num_predict\":8}}" \
         2>>"$LOG" | grep -q '"response"'; then
        AI_NOTE="Le modèle $AI_MODEL est téléchargé mais ne répond pas à l'essai (mémoire insuffisante ?) : l'assistant IA n'est PAS activé. Détails dans le journal."
        slog "assistant IA : essai du modèle échoué"
        return 0
    fi
    printf '%s\n' "$AI_MODEL" > "$cfg/assistant_ia_modele.txt"
    : > "$cfg/assistant_ia_actif"
    slog "assistant IA activé (modèle $AI_MODEL)"
}

install_checksum() {
    step_begin checksum
    progress 61 "Installation du script checksum..."

    cp "$SCRIPT_DIR/scripts/checksum.sh" "$INSTALL_HOME/scripts/dolphin/checksum.sh"

    chmod +x "$INSTALL_HOME/scripts/dolphin/checksum.sh"

    cat > "$INSTALL_HOME/.local/share/kio/servicemenus/checksum.desktop" << EOF
[Desktop Entry]
Type=Service
ServiceTypes=KonqPopupMenu/Plugin
MimeType=all/allfiles;
X-KDE-Priority=TopLevel
Actions=checksumGenerate;checksumVerify
Icon=security-high

[Desktop Action checksumGenerate]
Name=Générer une empreinte (checksum)
Icon=security-high
Exec=$INSTALL_HOME/scripts/dolphin/checksum.sh generate %F

[Desktop Action checksumVerify]
Name=Vérifier une empreinte (checksum)
Icon=security-high
Exec=$INSTALL_HOME/scripts/dolphin/checksum.sh verify "%f"
EOF

    chmod +x "$INSTALL_HOME/.local/share/kio/servicemenus/checksum.desktop"
}

# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 📊 COMPARAISON DE DOSSIERS (INSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
install_compare_folders() {
    step_begin compare_folders
    progress 63 "Installation de la comparaison de dossiers..."

    cp "$SCRIPT_DIR/scripts/compare_folders.sh" "$INSTALL_HOME/scripts/dolphin/compare_folders.sh"

    cp "$SCRIPT_DIR/scripts/html_viewer.py" "$INSTALL_HOME/scripts/dolphin/html_viewer.py"

    cp "$SCRIPT_DIR/scripts/copy_missing.sh" "$INSTALL_HOME/scripts/dolphin/copy_missing.sh"

    cp "$SCRIPT_DIR/scripts/export_pdf.sh" "$INSTALL_HOME/scripts/dolphin/export_pdf.sh"

    chmod +x "$INSTALL_HOME/scripts/dolphin/compare_folders.sh" "$INSTALL_HOME/scripts/dolphin/html_viewer.py" "$INSTALL_HOME/scripts/dolphin/copy_missing.sh" "$INSTALL_HOME/scripts/dolphin/export_pdf.sh"

    cat > "$INSTALL_HOME/.local/share/kio/servicemenus/compare-folders.desktop" << EOF
[Desktop Entry]
Type=Service
ServiceTypes=KonqPopupMenu/Plugin
MimeType=inode/directory;
X-KDE-Priority=TopLevel
Actions=compareFolders
Icon=folder-txt

[Desktop Action compareFolders]
Name=Comparer avec un autre dossier...
Icon=folder-txt
Exec=$INSTALL_HOME/scripts/dolphin/compare_folders.sh "%f"
EOF

    chmod +x "$INSTALL_HOME/.local/share/kio/servicemenus/compare-folders.desktop"
}

# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 💾 FORMATAGE RAPIDE (USB / CARTE SD) (INSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
install_format_removable() {
    step_begin format_removable
    progress 64 "Installation du formatage rapide..."

    cp "$SCRIPT_DIR/scripts/format_removable.sh" "$INSTALL_HOME/scripts/dolphin/format_removable.sh"

    cp "$SCRIPT_DIR/scripts/format_dialog.py" "$INSTALL_HOME/scripts/dolphin/format_dialog.py"
    cp "$SCRIPT_DIR/scripts/su_run.py" "$INSTALL_HOME/scripts/dolphin/su_run.py"
    cp "$SCRIPT_DIR/scripts/root_session.sh" "$SCRIPT_DIR/scripts/root_broker.py" "$SCRIPT_DIR/scripts/root_run.py" "$INSTALL_HOME/scripts/dolphin/"
    chmod +x "$INSTALL_HOME/scripts/dolphin/root_broker.py" "$INSTALL_HOME/scripts/dolphin/root_run.py"

    chmod +x "$INSTALL_HOME/scripts/dolphin/format_removable.sh" "$INSTALL_HOME/scripts/dolphin/format_dialog.py"

    cat > "$INSTALL_HOME/.local/share/kio/servicemenus/format-removable.desktop" << EOF
[Desktop Entry]
Type=Service
ServiceTypes=KonqPopupMenu/Plugin
MimeType=inode/directory;
X-KDE-Priority=TopLevel
Actions=formatRemovable

[Desktop Action formatRemovable]
Name=Formatage rapide d'un périphérique amovible...
Icon=drive-removable-media
Exec=$INSTALL_HOME/scripts/dolphin/format_removable.sh
EOF

    chmod +x "$INSTALL_HOME/.local/share/kio/servicemenus/format-removable.desktop"
}

# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 🧹 NETTOYAGE DES NOMS DE FICHIERS (INSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
install_clean_filenames() {
    step_begin clean_filenames
    progress 65 "Installation du nettoyage de noms de fichiers..."

    cp "$SCRIPT_DIR/scripts/clean_filenames.sh" "$INSTALL_HOME/scripts/dolphin/clean_filenames.sh"

    chmod +x "$INSTALL_HOME/scripts/dolphin/clean_filenames.sh"

    cat > "$INSTALL_HOME/.local/share/kio/servicemenus/clean-filenames.desktop" << EOF
[Desktop Entry]
Type=Service
ServiceTypes=KonqPopupMenu/Plugin
MimeType=all/allfiles;inode/directory;
X-KDE-Priority=TopLevel
Actions=cleanFilenames

[Desktop Action cleanFilenames]
Name=Nettoyer le(s) nom(s) de fichier(s)
Icon=edit-rename
Exec=$INSTALL_HOME/scripts/dolphin/clean_filenames.sh %F
EOF
    chmod +x "$INSTALL_HOME/.local/share/kio/servicemenus/clean-filenames.desktop"
}

# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 🔍 DÉTECTION DE DOUBLONS (INSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
install_find_duplicates() {
    step_begin find_duplicates
    progress 66 "Installation de la détection de doublons..."

    cp "$SCRIPT_DIR/scripts/find_duplicates.py" "$INSTALL_HOME/scripts/dolphin/find_duplicates.py"

    chmod +x "$INSTALL_HOME/scripts/dolphin/find_duplicates.py"

    cat > "$INSTALL_HOME/.local/share/kio/servicemenus/find-duplicates.desktop" << EOF
[Desktop Entry]
Type=Service
ServiceTypes=KonqPopupMenu/Plugin
MimeType=inode/directory;
X-KDE-Priority=TopLevel
Actions=findDuplicates

[Desktop Action findDuplicates]
Name=Détecter les doublons...
Icon=edit-copy
Exec=$INSTALL_HOME/scripts/dolphin/find_duplicates.py %f
EOF
    chmod +x "$INSTALL_HOME/.local/share/kio/servicemenus/find-duplicates.desktop"
}

# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# ✏️ RENOMMAGE AVANCÉ (INSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
install_advanced_rename() {
    step_begin advanced_rename
    progress 67 "Installation du renommage avancé..."

    cp "$SCRIPT_DIR/scripts/advanced_rename.py" "$INSTALL_HOME/scripts/dolphin/advanced_rename.py"

    chmod +x "$INSTALL_HOME/scripts/dolphin/advanced_rename.py"

    cat > "$INSTALL_HOME/.local/share/kio/servicemenus/advanced-rename.desktop" << EOF
[Desktop Entry]
Type=Service
ServiceTypes=KonqPopupMenu/Plugin
MimeType=all/allfiles;
X-KDE-Priority=TopLevel
X-KDE-MinNumberOfUrls=1
Actions=advancedRename

[Desktop Action advancedRename]
Name=Renommage avancé...
Icon=edit-rename
Exec=$INSTALL_HOME/scripts/dolphin/advanced_rename.py %F
EOF
    chmod +x "$INSTALL_HOME/.local/share/kio/servicemenus/advanced-rename.desktop"
}

# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 📸 PLANCHE CONTACT PHOTOS (INSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
install_contact_sheet() {
    step_begin contact_sheet
    progress 68 "Installation de la planche contact..."

    cp "$SCRIPT_DIR/scripts/contact_sheet.py" "$INSTALL_HOME/scripts/dolphin/contact_sheet.py"
    chmod +x "$INSTALL_HOME/scripts/dolphin/contact_sheet.py"

    cat > "$INSTALL_HOME/.local/share/kio/servicemenus/contact-sheet.desktop" << EOF
[Desktop Entry]
Type=Service
ServiceTypes=KonqPopupMenu/Plugin
MimeType=inode/directory;image/*;
X-KDE-Priority=TopLevel
X-KDE-MinNumberOfUrls=1
Actions=contactSheet

[Desktop Action contactSheet]
Name=Créer une planche contact...
Icon=view-preview
Exec=$INSTALL_HOME/scripts/dolphin/contact_sheet.py %F
EOF
    chmod +x "$INSTALL_HOME/.local/share/kio/servicemenus/contact-sheet.desktop"
}

# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 🏷️ OUVRIR DANS KRENAME (INSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
install_open_krename() {
    step_begin open_krename
    progress 69 "Installation du raccourci KRename..."

    cp "$SCRIPT_DIR/scripts/open_krename.sh" "$INSTALL_HOME/scripts/dolphin/open_krename.sh"
    chmod +x "$INSTALL_HOME/scripts/dolphin/open_krename.sh"

    # Sous Debian, le paquet krename ajoute déjà « Renommer avec KRename » au clic droit : pas de doublon.
    # On retire alors notre entrée (la fonction reste cochée : elle installe krename).
    local propre
    propre=$(find /usr/share/kio/servicemenus /usr/share/kservices5/ServiceMenus /usr/share/kservices6/ServiceMenus \
                  -maxdepth 1 -type f -iname '*krename*' 2>/dev/null | head -n 1)
    if [ -n "$propre" ]; then
        echo "KRename ajoute déjà son entrée de clic droit ($propre) : l'entrée « Ouvrir dans KRename » n'est pas créée" >> "$LOG"
        rm -f "$INSTALL_HOME/.local/share/kio/servicemenus/open-krename.desktop"
        return 0
    fi

    cat > "$INSTALL_HOME/.local/share/kio/servicemenus/open-krename.desktop" << EOF
[Desktop Entry]
Type=Service
ServiceTypes=KonqPopupMenu/Plugin
MimeType=all/allfiles;
X-KDE-Priority=TopLevel
X-KDE-MinNumberOfUrls=1
Actions=openKrename

[Desktop Action openKrename]
Name=Ouvrir dans KRename...
Icon=krename
Exec=$INSTALL_HOME/scripts/dolphin/open_krename.sh %F
EOF
    chmod +x "$INSTALL_HOME/.local/share/kio/servicemenus/open-krename.desktop"
}

# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 🔄 SYNCHRONISATION DE DOSSIERS (INSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
install_sync_folders() {
    step_begin sync_folders
    progress 70 "Installation de la synchronisation de dossiers..."

    cp "$SCRIPT_DIR/scripts/sync_folders.py" "$INSTALL_HOME/scripts/dolphin/sync_folders.py"
    chmod +x "$INSTALL_HOME/scripts/dolphin/sync_folders.py"

    cat > "$INSTALL_HOME/.local/share/kio/servicemenus/sync-folders.desktop" << EOF
[Desktop Entry]
Type=Service
ServiceTypes=KonqPopupMenu/Plugin
MimeType=inode/directory;
X-KDE-Priority=TopLevel
Actions=syncFolders

[Desktop Action syncFolders]
Name=Synchroniser avec un autre dossier...
Icon=folder-sync
Exec=$INSTALL_HOME/scripts/dolphin/sync_folders.py %f
EOF
    chmod +x "$INSTALL_HOME/.local/share/kio/servicemenus/sync-folders.desktop"
}

# Logo « Boîte à outils Dolphin » : icône + .desktop caché, utilisés par les fenêtres des outils (et par l'assistant)
install_logo() {
    mkdir -p "$INSTALL_HOME/scripts/dolphin"
    # Éléments communs des petites fenêtres (logo, info-bulles au fond jaune), à côté des outils
    cp -f "$SCRIPT_DIR/scripts/outils_commun.py" "$INSTALL_HOME/scripts/dolphin/outils_commun.py"
    cp "$SCRIPT_DIR/scripts/i18n.py" "$INSTALL_HOME/scripts/dolphin/i18n.py"
    cp "$SCRIPT_DIR/scripts/i18n_en.py" "$INSTALL_HOME/scripts/dolphin/i18n_en.py"
    [ -f "$SCRIPT_DIR/scripts/installer-icon.png" ] || return 0
    mkdir -p "$INSTALL_HOME/.local/share/icons" "$INSTALL_HOME/.local/share/applications"
    cp -f "$SCRIPT_DIR/scripts/installer-icon.png" "$INSTALL_HOME/.local/share/icons/dolphin-scripts-installer.png"
    printf '[Desktop Entry]\nType=Application\nName=Boîte à outils Dolphin\nIcon=%s/.local/share/icons/dolphin-scripts-installer.png\nNoDisplay=true\nExec=true\n' "$INSTALL_HOME" \
        > "$INSTALL_HOME/.local/share/applications/dolphin-scripts-installer.desktop"
}

# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 🔑 DROITS D'UN FICHIER (ADMINISTRATEUR) ET CHIFFREMENT GNUPG (INSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
install_file_rights() {
    step_begin file_rights
    progress 70 "Installation des droits d'un fichier (administrateur)..."

    cp "$SCRIPT_DIR/scripts/file_rights.py" "$INSTALL_HOME/scripts/dolphin/file_rights.py"
    chmod +x "$INSTALL_HOME/scripts/dolphin/file_rights.py"

    cat > "$INSTALL_HOME/.local/share/kio/servicemenus/file-rights.desktop" << EOF
[Desktop Entry]
Type=Service
ServiceTypes=KonqPopupMenu/Plugin
MimeType=all/all;inode/directory;
X-KDE-Priority=TopLevel
Actions=fileRights

[Desktop Action fileRights]
Name=Droits d'accès (administrateur)...
Icon=emblem-locked
Exec=$INSTALL_HOME/scripts/dolphin/file_rights.py %F
EOF
    chmod +x "$INSTALL_HOME/.local/share/kio/servicemenus/file-rights.desktop"
}

install_file_crypt() {
    step_begin file_crypt
    progress 70 "Installation du chiffrement GnuPG..."

    cp "$SCRIPT_DIR/scripts/file_crypt.py" "$INSTALL_HOME/scripts/dolphin/file_crypt.py"
    chmod +x "$INSTALL_HOME/scripts/dolphin/file_crypt.py"

    cat > "$INSTALL_HOME/.local/share/kio/servicemenus/file-crypt.desktop" << EOF
[Desktop Entry]
Type=Service
ServiceTypes=KonqPopupMenu/Plugin
MimeType=all/all;inode/directory;
X-KDE-Priority=TopLevel
Actions=fileEncrypt

[Desktop Action fileEncrypt]
Name=Chiffrer avec GnuPG...
Icon=document-encrypt
Exec=$INSTALL_HOME/scripts/dolphin/file_crypt.py encrypt %F
EOF
    chmod +x "$INSTALL_HOME/.local/share/kio/servicemenus/file-crypt.desktop"

    cat > "$INSTALL_HOME/.local/share/kio/servicemenus/file-decrypt.desktop" << EOF
[Desktop Entry]
Type=Service
ServiceTypes=KonqPopupMenu/Plugin
MimeType=application/pgp-encrypted;application/pgp-keys;application/pgp-signature;
X-KDE-Priority=TopLevel
Actions=fileDecrypt

[Desktop Action fileDecrypt]
Name=Déchiffrer avec GnuPG...
Icon=document-decrypt
Exec=$INSTALL_HOME/scripts/dolphin/file_crypt.py decrypt %F
EOF
    chmod +x "$INSTALL_HOME/.local/share/kio/servicemenus/file-decrypt.desktop"
}

# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 💿 EXTRAIRE UN CD AUDIO (INSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
install_cd_rip() {
    step_begin cd_rip
    progress 70 "Installation de l'extraction de CD audio..."

    cp "$SCRIPT_DIR/scripts/cd_rip.py" "$INSTALL_HOME/scripts/dolphin/cd_rip.py"
    cp "$SCRIPT_DIR/scripts/cd_burn.py" "$INSTALL_HOME/scripts/dolphin/cd_burn.py"
    chmod +x "$INSTALL_HOME/scripts/dolphin/cd_rip.py" "$INSTALL_HOME/scripts/dolphin/cd_burn.py"

    # 1) Action proposée par Plasma quand un CD audio est inséré (menu du gestionnaire de périphériques)
    mkdir -p "$INSTALL_HOME/.local/share/solid/actions"
    cat > "$INSTALL_HOME/.local/share/solid/actions/dolphin-cd-rip.desktop" << EOF
[Desktop Entry]
Type=Service
ServiceTypes=SolidDevice
X-KDE-Solid-Predicate=OpticalDisc.availableContent & 'Audio'
Actions=cdRip

[Desktop Action cdRip]
Name=Extraire avec la Boîte à outils Dolphin
Icon=media-optical-audio
Exec=$INSTALL_HOME/scripts/dolphin/cd_rip.py %d
EOF
    chmod +x "$INSTALL_HOME/.local/share/solid/actions/dolphin-cd-rip.desktop"

    # 2) Entrée dans le menu des applications (CD déjà dans le lecteur, ou lancement à la main)
    mkdir -p "$INSTALL_HOME/.local/share/applications"
    cat > "$INSTALL_HOME/.local/share/applications/dolphin-cd-rip.desktop" << EOF
[Desktop Entry]
Type=Application
Name=Extraire un CD audio
GenericName=Copie d'un CD audio
Comment=Copie un CD audio en FLAC, MP3... avec titres et pochette
Icon=media-optical-audio
Exec=$INSTALL_HOME/scripts/dolphin/cd_rip.py
Terminal=false
Categories=AudioVideo;Audio;
EOF

    # 3) Graver un CD audio (musique choisie sur l'ordinateur) : entrée du menu des applications
    cat > "$INSTALL_HOME/.local/share/applications/dolphin-cd-burn.desktop" << EOF
[Desktop Entry]
Type=Application
Name=Graver un CD audio
GenericName=Gravure de CD audio
Comment=Grave de la musique sur un CD audio, avec la pochette à imprimer
Icon=media-optical-audio
Exec=$INSTALL_HOME/scripts/dolphin/cd_burn.py %F
Terminal=false
Categories=AudioVideo;Audio;
EOF
}

# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 📑 ÉDITEUR DE PDF AVANCÉ (INSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
install_pdf_page_picker() {
    step_begin pdf_page_picker
    progress 71 "Installation du créateur de PDF personnalisé..."

    cp "$SCRIPT_DIR/scripts/pdf_page_picker.py" "$INSTALL_HOME/scripts/dolphin/pdf_page_picker.py"
    cp "$SCRIPT_DIR/scripts/i18n.py" "$INSTALL_HOME/scripts/dolphin/i18n.py"
    cp "$SCRIPT_DIR/scripts/i18n_en.py" "$INSTALL_HOME/scripts/dolphin/i18n_en.py"
    cp "$SCRIPT_DIR/scripts/pdf_compress.py" "$INSTALL_HOME/scripts/dolphin/pdf_compress.py"
    chmod +x "$INSTALL_HOME/scripts/dolphin/pdf_compress.py"
    cp "$SCRIPT_DIR/scripts/pdf_finish.py" "$INSTALL_HOME/scripts/dolphin/pdf_finish.py"
    cp "$SCRIPT_DIR/scripts/pdf_ai.py" "$INSTALL_HOME/scripts/dolphin/pdf_ai.py"
    cp "$SCRIPT_DIR/scripts/pdf_ai_review.py" "$INSTALL_HOME/scripts/dolphin/pdf_ai_review.py"
    cp "$SCRIPT_DIR/scripts/pdf_ui.py" "$INSTALL_HOME/scripts/dolphin/pdf_ui.py"
    cp "$SCRIPT_DIR/scripts/pdf_render.py" "$INSTALL_HOME/scripts/dolphin/pdf_render.py"
    cp "$SCRIPT_DIR/scripts/pdf_fixtext.py" "$INSTALL_HOME/scripts/dolphin/pdf_fixtext.py"
    cp "$SCRIPT_DIR/scripts/pdf_scanclean.py" "$INSTALL_HOME/scripts/dolphin/pdf_scanclean.py"
    cp "$SCRIPT_DIR/scripts/pdf_photo.py" "$INSTALL_HOME/scripts/dolphin/pdf_photo.py"
    cp "$SCRIPT_DIR/scripts/pdf_papier.py" "$INSTALL_HOME/scripts/dolphin/pdf_papier.py"
    cp "$SCRIPT_DIR/scripts/pdf_masque.py" "$INSTALL_HOME/scripts/dolphin/pdf_masque.py"
    cp "$SCRIPT_DIR/scripts/pdf_numeros.py" "$INSTALL_HOME/scripts/dolphin/pdf_numeros.py"
    cp "$SCRIPT_DIR/scripts/pdf_rectoverso.py" "$INSTALL_HOME/scripts/dolphin/pdf_rectoverso.py"
    cp "$SCRIPT_DIR/scripts/pdf_viewer_pages.py" "$INSTALL_HOME/scripts/dolphin/pdf_viewer_pages.py"
    cp "$SCRIPT_DIR/scripts/pdf_annot.py" "$INSTALL_HOME/scripts/dolphin/pdf_annot.py"
    cp "$SCRIPT_DIR/scripts/pdf_grid.py" "$INSTALL_HOME/scripts/dolphin/pdf_grid.py"
    cp "$SCRIPT_DIR/scripts/pdf_canvas.py" "$INSTALL_HOME/scripts/dolphin/pdf_canvas.py"
    cp "$SCRIPT_DIR/scripts/pdf_dialogs.py" "$INSTALL_HOME/scripts/dolphin/pdf_dialogs.py"
    cp "$SCRIPT_DIR/scripts/pdf_viewer.py" "$INSTALL_HOME/scripts/dolphin/pdf_viewer.py"
    cp "$SCRIPT_DIR/scripts/pdf_scan_ui.py" "$INSTALL_HOME/scripts/dolphin/pdf_scan_ui.py"
    cp "$SCRIPT_DIR/scripts/pdf_calib_ui.py" "$INSTALL_HOME/scripts/dolphin/pdf_calib_ui.py"
    cp "$SCRIPT_DIR/scripts/pdf_print_ui.py" "$INSTALL_HOME/scripts/dolphin/pdf_print_ui.py"
    cp "$SCRIPT_DIR/scripts/pdf_create.py" "$INSTALL_HOME/scripts/dolphin/pdf_create.py"
    cp "$SCRIPT_DIR/scripts/pdf_import.py" "$INSTALL_HOME/scripts/dolphin/pdf_import.py"
    cp "$SCRIPT_DIR/scripts/pdf_accounts.py" "$INSTALL_HOME/scripts/dolphin/pdf_accounts.py"
    cp "$SCRIPT_DIR/scripts/projet.py" "$INSTALL_HOME/scripts/dolphin/projet.py"
    cp "$SCRIPT_DIR/scripts/signalement.py" "$INSTALL_HOME/scripts/dolphin/signalement.py"
    cp "$SCRIPT_DIR/scripts/nouveautes.py" "$INSTALL_HOME/scripts/dolphin/nouveautes.py"
    cp "$SCRIPT_DIR/scripts/dons.py" "$INSTALL_HOME/scripts/dolphin/dons.py"
    cp "$SCRIPT_DIR/scripts/nouveautes.png" "$SCRIPT_DIR/scripts/nouveautes_en.png" "$INSTALL_HOME/scripts/dolphin/"
    cp "$SCRIPT_DIR/scripts/miseajour.py" "$INSTALL_HOME/scripts/dolphin/miseajour.py"
    cp "$SCRIPT_DIR/scripts/ocr_langues.py" "$INSTALL_HOME/scripts/dolphin/ocr_langues.py"
    cp "$SCRIPT_DIR/scripts/office.py" "$INSTALL_HOME/scripts/dolphin/office.py"
    cp "$SCRIPT_DIR/scripts/pdf_viewer_ia.py" "$INSTALL_HOME/scripts/dolphin/pdf_viewer_ia.py"
    cp "$SCRIPT_DIR/scripts/pdf_viewer_texte.py" "$INSTALL_HOME/scripts/dolphin/pdf_viewer_texte.py"
    cp "$SCRIPT_DIR/scripts/pdf_viewer_gomme.py" "$INSTALL_HOME/scripts/dolphin/pdf_viewer_gomme.py"
    cp "$SCRIPT_DIR/scripts/pdf_lot.py" "$INSTALL_HOME/scripts/dolphin/pdf_lot.py"
    cp "$SCRIPT_DIR/scripts/pdf_envoi.py" "$INSTALL_HOME/scripts/dolphin/pdf_envoi.py"
    cp "$SCRIPT_DIR/scripts/pdf_ordre.py" "$INSTALL_HOME/scripts/dolphin/pdf_ordre.py"
    cp "$SCRIPT_DIR/scripts/outils_commun.py" "$INSTALL_HOME/scripts/dolphin/outils_commun.py"
    cp "$SCRIPT_DIR/scripts/pdf_print.py" "$INSTALL_HOME/scripts/dolphin/pdf_print.py"
    cp "$SCRIPT_DIR/scripts/scan_tools.py" "$INSTALL_HOME/scripts/dolphin/scan_tools.py"
    cp "$SCRIPT_DIR/scripts/printer_calibration.py" "$INSTALL_HOME/scripts/dolphin/printer_calibration.py"
    chmod +x "$INSTALL_HOME/scripts/dolphin/pdf_finish.py"
    cp "$SCRIPT_DIR/scripts/pdf_forms_engine.py" "$INSTALL_HOME/scripts/dolphin/pdf_forms_engine.py"
    cp "$SCRIPT_DIR/scripts/pdf_forms_ui.py" "$INSTALL_HOME/scripts/dolphin/pdf_forms_ui.py"
    chmod +x "$INSTALL_HOME/scripts/dolphin/pdf_forms_engine.py" "$INSTALL_HOME/scripts/dolphin/pdf_forms_ui.py"
    chmod +x "$INSTALL_HOME/scripts/dolphin/pdf_page_picker.py"

    cat > "$INSTALL_HOME/.local/share/kio/servicemenus/pdf-page-picker.desktop" << EOF
[Desktop Entry]
Type=Service
ServiceTypes=KonqPopupMenu/Plugin
MimeType=application/pdf;
X-KDE-Priority=TopLevel
X-KDE-MinNumberOfUrls=1
X-KDE-MaxNumberOfUrls=1
Actions=pdfPagePicker

[Desktop Action pdfPagePicker]
Name=PDF : Éditeur avancé...
Icon=application-pdf
Exec=$INSTALL_HOME/scripts/dolphin/pdf_page_picker.py %f
EOF
    chmod +x "$INSTALL_HOME/.local/share/kio/servicemenus/pdf-page-picker.desktop"

    # Assemblage de plusieurs fichiers (PDF et/ou images) dans l'éditeur :
    # ordre, rotation, rognage du blanc et normalisation A4 y sont ensuite
    # disponibles avant de créer le PDF final.
    cat > "$INSTALL_HOME/.local/share/kio/servicemenus/pdf-assembler.desktop" << EOF
[Desktop Entry]
Type=Service
ServiceTypes=KonqPopupMenu/Plugin
MimeType=application/pdf;image/jpeg;image/png;image/gif;image/webp;image/bmp;
X-KDE-Priority=TopLevel
X-KDE-MinNumberOfUrls=2
Actions=pdfAssembler

[Desktop Action pdfAssembler]
Name=PDF : Assembler dans l'éditeur avancé...
Icon=application-pdf
Exec=$INSTALL_HOME/scripts/dolphin/pdf_page_picker.py %F
EOF
    chmod +x "$INSTALL_HOME/.local/share/kio/servicemenus/pdf-assembler.desktop"

    if $DO_PDF_DESKTOP_SHORTCUT; then
        mkdir -p "$INSTALL_HOME/.local/share/icons"
        cp "$SCRIPT_DIR/scripts/pdf-editor-icon.png" "$INSTALL_HOME/.local/share/icons/pdf-editor-icon.png"

        # Détecte le vrai dossier Bureau (le nom varie selon la
        # langue du système - "Bureau" en français, "Desktop" en
        # anglais...) plutôt que de supposer un nom fixe.
        DESKTOP_DIR=$(xdg-user-dir DESKTOP 2>/dev/null)
        if [ -z "$DESKTOP_DIR" ] || [ ! -d "$DESKTOP_DIR" ]; then
            if [ -d "$INSTALL_HOME/Bureau" ]; then
                DESKTOP_DIR="$INSTALL_HOME/Bureau"
            else
                DESKTOP_DIR="$INSTALL_HOME/Desktop"
                mkdir -p "$DESKTOP_DIR"
            fi
        fi

        cat > "$DESKTOP_DIR/editeur-pdf-avance.desktop" << EOF
[Desktop Entry]
Type=Application
Name=Éditeur de PDF avancé
Comment=Créer, combiner et éditer des PDF
Exec=$INSTALL_HOME/scripts/dolphin/pdf_page_picker.py
Icon=$INSTALL_HOME/.local/share/icons/pdf-editor-icon.png
Terminal=false
Categories=Office;
StartupWMClass=editeur-pdf-avance
EOF
        chmod +x "$DESKTOP_DIR/editeur-pdf-avance.desktop"
    fi
}

# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 🖨️  IMPRESSION VIRTUELLE PDF (CUPS-PDF) (INSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
install_cups_pdf() {
    step_begin cups_pdf
    progress 70 "Création de l'imprimante virtuelle..."
    mkdir -p "$INSTALL_HOME/PDF"

    CUPS_PDF_SETUP_FAILED=false
    # Migration : une version précédente avait créé la file « Imprimer_en_PDF » : on la remplace
    if lpstat -p "$PRINTER_OLD_NAME" &>/dev/null; then
        run_sudo lpadmin -x "$PRINTER_OLD_NAME" &>> "$LOG" || true
        slog "ancienne imprimante '$PRINTER_OLD_NAME' supprimée (remplacée par '$PRINTER_NAME')"
    fi
    # Sans modèle (PPD), CUPS crée une file « brute » : le document n'est pas
    # préparé avant Ghostscript et certains programmes (dont LibreOffice)
    # donnent une page blanche. On donne donc le modèle fourni
    # par le paquet cups-pdf ; on cherche son nom exact, qui varie selon la distribution.
    # lpinfo est rangé dans /usr/sbin, absent du PATH d'un utilisateur ordinaire sous Debian/Ubuntu
    # (constaté en test Debian 13) : sans ce détour, aucun modèle n'était trouvé.
    PRINTER_MODELS=$(PATH="$PATH:/usr/sbin:/sbin" lpinfo -m 2>/dev/null)
    PRINTER_MODEL=$(printf '%s\n' "$PRINTER_MODELS" | awk '/CUPS-PDF_noopt\.ppd|CUPS-PDF\.ppd/ {print $1; exit}')
    [ -z "$PRINTER_MODEL" ] && PRINTER_MODEL=$(printf '%s\n' "$PRINTER_MODELS" | awk '/CUPS-PDF_opt\.ppd/ {print $1; exit}')
    if [ -n "$PRINTER_MODEL" ]; then
        slog "modèle d'imprimante : $PRINTER_MODEL"
        run_sudo lpadmin -p "$PRINTER_NAME" -E -v cups-pdf:/ -m "$PRINTER_MODEL" -D "Imprimer en PDF (Boîte à outils Dolphin)" &>> "$LOG"
    else
        slog "aucun modèle CUPS-PDF trouvé : file créée sans modèle (peut donner des pages blanches)"
        run_sudo lpadmin -p "$PRINTER_NAME" -E -v cups-pdf:/ -D "Imprimer en PDF (Boîte à outils Dolphin)" &>> "$LOG"
    fi
    [ $? -ne 0 ] && CUPS_PDF_SETUP_FAILED=true
    run_sudo cupsenable "$PRINTER_NAME" &>> "$LOG"
    [ $? -ne 0 ] && CUPS_PDF_SETUP_FAILED=true
    run_sudo cupsaccept "$PRINTER_NAME" &>> "$LOG"
    [ $? -ne 0 ] && CUPS_PDF_SETUP_FAILED=true

    if $CUPS_PDF_SETUP_FAILED; then
        kdialog --title "Impression virtuelle en PDF" --sorry \
"La création de l'imprimante virtuelle '$PRINTER_NAME' a rencontré\nun problème - elle pourrait ne pas fonctionner correctement.\n\nLe reste de l'installation continue normalement.\nDétail de l'erreur dans le journal :\n$LOG"
    fi

    progress 80 "Configuration de CUPS-PDF..."
    # Ne sauvegarde que si aucune sauvegarde n'existe déjà, pour éviter
    # qu'une réinstallation n'écrase la toute première sauvegarde
    # (la plus proche du fichier d'origine) par une version déjà
    # modifiée par nous lors d'une installation précédente.
    if ! run_sudo test -f /etc/cups/cups-pdf.conf.bak; then
        run_sudo cp /etc/cups/cups-pdf.conf /etc/cups/cups-pdf.conf.bak 2>/dev/null || true
    fi

    run_sudo sed -i \
        -e "s|^#*Out .*|Out $INSTALL_HOME/PDF|" \
        -e "s|^#*PostProcessing .*|PostProcessing /usr/local/bin/cups-pdf-notify.sh|" \
        /etc/cups/cups-pdf.conf

    NOTIFY_TMP=$(mktemp /tmp/cups-pdf-notify.XXXXXX)      # fichier à nom imprévisible : il est copié ensuite avec les droits root
    cat > "$NOTIFY_TMP" << SCRIPT_NOTIFY
#!/bin/bash
export HOME="$INSTALL_HOME"
export DISPLAY="$CAPTURED_DISPLAY"
export WAYLAND_DISPLAY="$CAPTURED_WAYLAND_DISPLAY"
export XDG_RUNTIME_DIR="/run/user/$INSTALL_UID"
export DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$INSTALL_UID/bus"
export XDG_SESSION_TYPE="$CAPTURED_XDG_SESSION_TYPE"
export XDG_CURRENT_DESKTOP="KDE"
export QT_QPA_PLATFORMTHEME="kde"

# Langue (fichier écrit par l'installeur / l'éditeur) : français par défaut
L_TITLE_SAVE="Enregistrer le PDF"; L_TITLE_EXISTS="Ce fichier existe déjà"
L_EXISTS="Un fichier porte déjà ce nom :\\n"; L_EXISTS2="\\n\\nL'écraser le détruirait définitivement."
L_OTHER="Choisir un autre nom"; L_OVER="Écraser l'ancien"; L_CANCEL="Annuler"
L_TITLE_DONE="PDF enregistré"; L_DONE="Fichier enregistré :\\n"
L_TITLE_NONE="Impression annulée"; L_NONE="Aucun fichier PDF n'a été enregistré."
if [ "\$(tr -d ' \\n\\r' < "\$HOME/.config/dolphin-scripts/langue.txt" 2>/dev/null)" = "en" ]; then
    export LANGUAGE=en
    L_TITLE_SAVE="Save the PDF"; L_TITLE_EXISTS="This file already exists"
    L_EXISTS="A file with this name already exists:\\n"; L_EXISTS2="\\n\\nOverwriting it would destroy it permanently."
    L_OTHER="Choose another name"; L_OVER="Overwrite the old one"; L_CANCEL="Cancel"
    L_TITLE_DONE="PDF saved"; L_DONE="File saved:\\n"
    L_TITLE_NONE="Printing cancelled"; L_NONE="No PDF file was saved."
fi

FILE="\$1"
ORIG="\$(basename "\$FILE")"
START="\$HOME/PDF/\$ORIG"
# L'imprimante virtuelle vient d'écrire le PDF dans le dossier PDF : on le met de côté, caché, le temps de choisir où
# l'enregistrer. Sinon la boîte de dialogue montre un fichier « déjà enregistré », et le garde-fou d'écrasement
# se déclenche sur ce même fichier.
HIDDEN="\$(dirname "\$FILE")/.en-attente-\$\$-\$ORIG"
if mv -f "\$FILE" "\$HIDDEN" 2>/dev/null; then FILE="\$HIDDEN"; fi
while true; do
    DEST=\$(kdialog --getsavefilename "\$START" "*.pdf" --title "\$L_TITLE_SAVE")
    [ -z "\$DEST" ] && break
    # Garde-fou : ne jamais écraser un fichier existant sans le dire clairement
    # (cela a déjà fait perdre un document d'origine imprimé sur son propre nom).
    if [ -e "\$DEST" ]; then
        kdialog --title "\$L_TITLE_EXISTS" --warningyesnocancel \\
"\$L_EXISTS\$DEST\$L_EXISTS2" \\
            --yes-label "\$L_OTHER" --no-label "\$L_OVER" --cancel-label "\$L_CANCEL"
        case \$? in
            0) START="\$DEST"; continue ;;
            1) ;;
            *) DEST=""; break ;;
        esac
    fi
    break
done

if [ -n "\$DEST" ]; then
    mv -f "\$FILE" "\$DEST"
    kdialog --title "\$L_TITLE_DONE" --passivepopup "\$L_DONE\$DEST" 5
else
    rm -f "\$FILE"
    kdialog --title "\$L_TITLE_NONE" --passivepopup "\$L_NONE" 4
fi
SCRIPT_NOTIFY

    run_sudo cp "$NOTIFY_TMP" /usr/local/bin/cups-pdf-notify.sh
    check_step $? "Installation du script de notification CUPS-PDF"
    run_sudo chmod 755 /usr/local/bin/cups-pdf-notify.sh
    rm -f "$NOTIFY_TMP"

    progress 85 "Configuration d'AppArmor (si présent)..."
    aa_setup

    progress 90 "Configuration de SELinux..."
    # ⚠️ Contournement connu et à améliorer : ceci rend tout le domaine
    # SELinux cups_pdf_t permissif, plutôt que d'autoriser précisément
    # l'action bloquée (via une règle générée par audit2allow à partir
    # du vrai journal ausearch). Fonctionnel mais plus large que
    # nécessaire - à corriger via un vrai diagnostic SELinux.
    #
    # On ne l'active que si ce n'est pas déjà le cas, et on note qu'on
    # l'a fait nous-mêmes (fichier marqueur) - pour pouvoir le
    # retirer proprement à la désinstallation sans jamais toucher à
    # un réglage SELinux préexistant qu'on n'a pas créé.
    mkdir -p "$INSTALL_HOME/.local/share/dolphin-scripts"
    SELINUX_MARKER="$INSTALL_HOME/.local/share/dolphin-scripts/selinux-cups-pdf-permissive-added"
    if ! command -v semanage >/dev/null 2>&1 || { command -v selinuxenabled >/dev/null 2>&1 && ! selinuxenabled; }; then
        : # pas de SELinux actif (Mageia, Debian…) : rien à régler
    elif semanage permissive -l 2>/dev/null | grep -qw cups_pdf_t; then
        : # déjà permissif avant nous - on n'y touche pas, pas de marqueur
    else
        run_sudo semanage permissive -a cups_pdf_t &>> "$LOG" && touch "$SELINUX_MARKER"
    fi

    progress 98 "Redémarrage de CUPS..."
    run_sudo systemctl restart cups &>> "$LOG"
    check_step $? "Redémarrage du service CUPS"
}

run_install() {
RUN_MODE=install

INSTALL_HOME="$HOME"
INSTALL_UID="$(id -u)"

CAPTURED_DISPLAY="${DISPLAY:-:0}"
CAPTURED_WAYLAND_DISPLAY="${WAYLAND_DISPLAY:-wayland-0}"
CAPTURED_XDG_SESSION_TYPE="${XDG_SESSION_TYPE:-wayland}"

# ============================================================
# Choix des fonctionnalités
# ============================================================
# Catalogue unique : identifiant, groupe, pictogramme, titre, description,
# pastille, coché par défaut (séparés par des tabulations). Tout est décoché
# par défaut : chacun choisit (boutons « Tout sélectionner » disponibles). Il sert à la
# fenêtre Qt (scripts/install_choice.py : pictogrammes, boutons « Tout
# sélectionner / désélectionner ») ET à la liste kdialog de secours.

# Liste kdialog de secours (si la fenêtre Qt n'est pas disponible) :
# émojis à la place des pictogrammes + une ligne « Tout sélectionner ».
choose_with_kdialog() {
    local all_on="$1" id group icon title _desc tag on emoji args=() label
    [ "$all_on" = "yes" ] || args+=(__all "☑ TOUT SÉLECTIONNER (valide, la liste se rouvre tout cochée)" off)
    while IFS=$'\t' read -r id group icon title _desc tag on _reason force; do
        [ "$on" = "uninstall" ] && continue        # ligne réservée à la désinstallation
        if [ "$on" = "blocked" ]; then
            [ "$force" = "force" ] || continue     # matériel insuffisant (ex. assistant IA) : non proposé
            on="off"; title+=" (aucun lecteur détecté : cochez pour installer quand même)"
        fi
        case "$icon" in
            pdf) emoji="📄" ;; print) emoji="🖨️" ;; ocr) emoji="🔎" ;; odt) emoji="📝" ;;
            edit) emoji="✏️" ;; desktop) emoji="🖥️" ;; resize) emoji="📐" ;; grid) emoji="🖼️" ;;
            video) emoji="🎬" ;; audio) emoji="🎧" ;; shield) emoji="🔐" ;; clean) emoji="🧹" ;;
            dup) emoji="🧬" ;; rename) emoji="✏️" ;; tag) emoji="🏷️" ;; sync) emoji="🔄" ;;
            cmp) emoji="📊" ;; usb) emoji="💾" ;; key) emoji="🔑" ;; lock) emoji="🔒" ;; disc) emoji="💿" ;; *) emoji="•" ;;
        esac
        label="$emoji $group — $title"
        [ "$tag" != "-" ] && label+="  ⚙ $tag"
        [ "$all_on" = "yes" ] && on="on"
        args+=("$id" "$label" "$on")
    done <<< "$FEATURE_CATALOG"
    kdialog --title "Installation — choix des fonctionnalités" --separate-output \
        --geometry 760x560 --checklist "Choisissez les fonctionnalités à installer :" "${args[@]}"
}

choose_features() {
    local cat_file rc out
    CHOICE_CANCELLED=false
    CHOSEN=""
    if [ -f "$SCRIPT_DIR/scripts/install_choice.py" ] && command -v python3 >/dev/null 2>&1 \
       && python3 -c "import PyQt6.QtWidgets, PyQt6.QtSvg" 2>/dev/null; then
        cat_file=$(mktemp /tmp/install-catalog.XXXXXX)
        printf '%s\n' "$FEATURE_CATALOG" > "$cat_file"
        out=$(python3 "$SCRIPT_DIR/scripts/install_choice.py" "$cat_file" 2>/dev/null)
        rc=$?
        rm -f "$cat_file"
        if [ "$rc" -eq 0 ]; then CHOSEN="$out"; return 0; fi
        if [ "$rc" -eq 10 ]; then CHOICE_CANCELLED=true; return 0; fi
        # autre code : problème d'affichage -> liste kdialog ci-dessous
    fi
    out=$(choose_with_kdialog no)
    if [ $? -ne 0 ]; then CHOICE_CANCELLED=true; return 0; fi
    if printf '%s\n' "$out" | grep -qx '__all'; then
        out=$(choose_with_kdialog yes)
        if [ $? -ne 0 ]; then CHOICE_CANCELLED=true; return 0; fi
    fi
    CHOSEN=$(printf '%s\n' "$out" | grep -vx '__all')
}

if $WIZ_ACTIVE; then
    SELECTION="$WIZ_SELECTION"
elif $MAJ_SIMPLE; then
    SELECTION="$MAJ_SELECTION"
else
    choose_features
    if $CHOICE_CANCELLED; then
        kdialog --msgbox "Installation annulée."
        exit 0
    fi
    SELECTION="$CHOSEN"
fi

if [ -z "$SELECTION" ]; then
    kdialog --msgbox "Aucune fonctionnalité sélectionnée. Installation annulée."
    exit 0
fi

init_feature_flags
parse_selection "$SELECTION"

# ---- Assistant IA : confirmation claire avant de télécharger quoi que ce soit ----
if $DO_AI_ASSISTANT; then
    # Le texte annonce ce qui sera VRAIMENT fait : Ollama et le modèle déjà présents ne sont ni réinstallés
    # ni retéléchargés.
    ai_have_ollama=false; ai_have_model=false; ai_list_ok=false
    if command -v ollama >/dev/null 2>&1; then
        ai_have_ollama=true
        if ai_models_now=$(timeout 15 ollama list 2>/dev/null); then
            ai_list_ok=true
            if printf '%s\n' "$ai_models_now" | awk 'NR>1{print $1}' | grep -qx "$AI_MODEL"; then ai_have_model=true; fi
        fi
    fi
    ai_msg="Vous avez coché l'assistant IA local.\n\n"
    if $ai_have_ollama && $ai_have_model; then
        ai_msg+="Ollama (le moteur d'IA) et le modèle $AI_MODEL sont déjà installés sur votre ordinateur : rien à télécharger.\nL'installeur va seulement :\n• vérifier qu'Ollama répond ;\n• essayer le modèle (le premier essai peut prendre une minute) ;\n• l'activer dans l'éditeur de PDF.\n\n"
    elif $ai_have_ollama; then
        ai_msg+="Ollama (le moteur d'IA) est déjà installé : il ne sera pas réinstallé.\nL'installeur va, tout seul :\n"
        if $ai_list_ok; then
            ai_msg+="• télécharger le modèle $AI_MODEL (environ 8 Go), absent de votre ordinateur ;\n"
        else
            ai_msg+="• démarrer Ollama (il ne répondait pas), puis télécharger le modèle $AI_MODEL (environ 8 Go) s'il manque ;\n"
        fi
        ai_msg+="• l'essayer, puis l'activer dans l'éditeur de PDF.\n\nCela peut durer de 10 à 40 minutes selon votre connexion.\n\n"
    else
        ai_msg+="L'installeur va, tout seul :\n• installer Ollama (le moteur d'IA) avec le script officiel d'ollama.com, avec les droits administrateur (1 à 4 Go selon votre carte graphique) ;\n• télécharger le modèle $AI_MODEL (environ 8 Go) ;\n• l'essayer, puis l'activer dans l'éditeur de PDF.\n\nCela peut durer de 10 à 40 minutes selon votre connexion.\n\n"
    fi
    ai_msg+="Ensuite l'IA tourne uniquement sur votre ordinateur : aucun document ne part sur Internet.\n\nPour tout retirer plus tard : décochez-la à la désinstallation, puis « ollama rm $AI_MODEL » libère le modèle.\n\nContinuer avec l'assistant IA ?"
    if $WIZ_ACTIVE; then ai_ok=$(wiz_ask "Assistant IA local" "$ai_msg" && echo yes || echo no)
    else ai_ok=$(kdialog --title "Assistant IA local" --yesno "$ai_msg" && echo yes || echo no); fi
    if [ "$ai_ok" != "yes" ]; then
        SELECTION=$(printf '%s\n' "$SELECTION" | grep -vx ai_assistant)
        init_feature_flags
        parse_selection "$SELECTION"
        slog "assistant IA : refusé à la confirmation"
        if [ -z "${SELECTION//[$' \t\n']/}" ]; then
            kdialog --msgbox "Rien d'autre n'était sélectionné. Installation annulée."
            exit 0
        fi
    fi
fi

# ---- Mot de passe administrateur via fenêtre graphique ----
if $MAJ_SIMPLE; then
    # Mise à jour simple : le mot de passe n'est demandé que si la nouvelle version a besoin d'un paquet absent.
    for _id in $SELECTION; do
        for _p in $(feature_pkgs "$_id"); do
            [ "$_p" = "ffmpeg" ] && continue
            # présent sous son nom, ou fourni par un autre paquet (nom « capacité ») : sinon il manque vraiment
            if ! real_pkg_name "$_p" >/dev/null 2>&1 && ! { [ "$PM" != "apt" ] && rpm -q --whatprovides "$_p" >/dev/null 2>&1; } \
               && ! { [ "$PM" = "apt" ] && dpkg -s "$_p" >/dev/null 2>&1; }; then
                MAJ_NEED_ROOT=true; slog "mise à jour simple : paquet absent : $_p"
            fi
        done
    done
    $MAJ_NEED_ROOT && ask_admin_password "la mise à jour (de nouveaux composants sont nécessaires)" "Mise à jour"
    slog "mise à jour simple : droits administrateur $($MAJ_NEED_ROOT && echo demandés || echo inutiles)"
else
    $WIZ_ACTIVE || ask_admin_password "l'installation" "Installation"
fi

# Sécurité : efface le mot de passe de la mémoire dès que le script se
# termine, quelle que soit la façon (succès, erreur, interruption Ctrl+C).
trap on_exit EXIT


# ============================================================
# Barre de progression
# ============================================================
# Fenêtre Qt (scripts/install_ui.py, thème de KDE) pilotée par un tube nommé ;
# à défaut (PyQt6 absent, ou fenêtre qui ne démarre pas) : barre kdialog.
UI_QT=false
UI_PID=""
if $WIZ_ACTIVE; then
    UI_QT=true          # la progression s'affiche dans l'assistant (descripteur 9)
    UI_PID="$WIZ_PID"
elif [ -f "$SCRIPT_DIR/scripts/install_ui.py" ] && command -v python3 >/dev/null 2>&1 \
   && python3 -c "import PyQt6.QtWidgets" 2>/dev/null; then
    PROGRESS_FIFO=$(mktemp -u /tmp/install-progress.XXXXXX)
    if mkfifo "$PROGRESS_FIFO" 2>/dev/null; then
        python3 "$SCRIPT_DIR/scripts/install_ui.py" progress "$PROGRESS_FIFO" "$($MAJ_SIMPLE && echo "Mise à jour en cours" || echo "Installation en cours")" >/dev/null 2>&1 &
        UI_PID=$!
        exec 9<>"$PROGRESS_FIFO"
        sleep 1.5
        if kill -0 "$UI_PID" 2>/dev/null; then
            UI_QT=true
        else
            exec 9>&-
            rm -f "$PROGRESS_FIFO"
        fi
    fi
fi
if ! $UI_QT; then
    DBUS_REF=$(kdialog --title "$($MAJ_SIMPLE && echo "Mise à jour en cours" || echo "Installation en cours")" --progressbar "Démarrage..." 100)
    DBUS_SERVICE=$(echo "$DBUS_REF" | cut -d' ' -f1)
    DBUS_PATH=$(echo "$DBUS_REF" | cut -d' ' -f2)
fi


LOG=$(safe_log_file /tmp/install-dolphin-cups.log)
: > "$LOG"

# Repère horaire : tout fichier écrit à partir d'ici est, par définition,
# un fichier de CETTE installation (voir collect_install_locations).
INSTALL_MARKER="$(mktemp /tmp/dolphin-install-marker.XXXXXX)"
# Reculé de 2 s : les dates de fichiers sont arrondies à quelques ms, un
# fichier copié aussitôt après aurait sinon la MÊME date que le repère et
# ne serait pas vu comme "plus récent".
touch -d '2 seconds ago' "$INSTALL_MARKER" 2>/dev/null || true
INSTALL_DATE="$(date '+%d/%m/%Y %H:%M')"

mkdir -p "$INSTALL_HOME/scripts/dolphin"
mkdir -p "$INSTALL_HOME/.local/share/kio/servicemenus/"

# ============================================================
# Étape 1 - Paquets système (uniquement ce qui est nécessaire)
# ============================================================
build_steps
step_begin pkgs
record_features $SELECTION
install_system_packages

install_logo
for fid in "${MENU_FEATURES[@]}"; do run_feature install "$fid"; done


















# ============================================================
# Rechargement du cache KDE (si un menu a été ajouté)
# ============================================================
# Noms des entrées de menu (clic droit, lanceurs, raccourci Bureau) dans la langue choisie : les fichiers viennent d'être
# écrits en français, on récrit seulement les lignes Name=/Comment=/GenericName= de CEUX de cette installation.
translate_menu_entries() {
    [ "${DOLPHIN_LANG:-}" = "en" ] || return 0
    [ -f "$SCRIPT_DIR/scripts/i18n.py" ] && command -v python3 >/dev/null 2>&1 || return 0
    local d files=()
    for d in "$INSTALL_HOME/.local/share/kio/servicemenus" "$INSTALL_HOME/.local/share/applications" "$INSTALL_HOME/.local/share/solid/actions" "${DESKTOP_DIR:-/nonexistent}"; do
        [ -d "$d" ] || continue
        while IFS= read -r f; do files+=("$f"); done < <(find "$d" -maxdepth 1 -type f -name '*.desktop' -newer "$INSTALL_MARKER" 2>/dev/null)
    done
    [ "${#files[@]}" -gt 0 ] && python3 "$SCRIPT_DIR/scripts/i18n.py" --desktop "${files[@]}" >> "$LOG" 2>&1 || true
    # Plasma relit le raccourci du Bureau seulement si sa date change : sans cela, l'ancien nom (français) reste affiché
    if [ -f "${DESKTOP_DIR:-/nonexistent}/editeur-pdf-avance.desktop" ]; then
        sleep 1
        touch "$DESKTOP_DIR/editeur-pdf-avance.desktop" 2>/dev/null || true
    fi
}
translate_menu_entries
if menu_feature_selected; then reload_kde_menus 62; fi


run_feature install ai_assistant
run_feature install cups_pdf

progress 100 "Installation terminée !"
sleep 1
$WIZ_ACTIVE || close_progress

if $MAJ_SIMPLE; then
    INSTALL_DONE=true
    _ver=$(sed -n 's/^# VERSION \([0-9][0-9.]*[0-9]\).*/\1/p' "$INSTALLER_FILE" 2>/dev/null | head -1)
    slog "mise à jour simple terminée (version $_ver)"
    if $DO_PDF_PAGE_PICKER && [ -x "$INSTALL_HOME/scripts/dolphin/pdf_page_picker.py" ]; then
        if kdialog --title "Mise à jour terminée" --yes-label "Relancer l'éditeur" --no-label "Plus tard" --yesno \
"La mise à jour vers la version $_ver est terminée.

Vos réglages et vos signatures sont conservés."; then
            ( cd "$INSTALL_HOME" && setsid "$INSTALL_HOME/scripts/dolphin/pdf_page_picker.py" >/dev/null 2>&1 & )
        fi
    else
        kdialog --title "Mise à jour terminée" --msgbox "La mise à jour vers la version $_ver est terminée.

Vos réglages sont conservés."
    fi
    exit 0
fi

# ============================================================
# Message final - adapté à ce qui a réellement été installé
# ============================================================
SUMMARY="L'installation est terminée avec succès !

Ce qui a été installé (clic droit sur un fichier, directement ou
sous 'Actions' selon la place disponible dans le menu) :
"

$DO_DOLPHIN_CONVERT && SUMMARY+="
- Sur une image : Convertir en PNG/JPG/GIF/WEBP/ICO
- Sur un docx/odt/txt/html/image : Convertir en PDF"

$DO_OCR && SUMMARY+="
- Sur un PDF : Reconnaître le texte du PDF (OCR)"

$DO_CONVERT_PDF_ODT && SUMMARY+="
- Sur un PDF : Convertir en ODT"

$DO_RESIZE && SUMMARY+="
- Sur une/des image(s) : Redimensionner les images"

$DO_VIDEO && SUMMARY+="
- Sur une vidéo : Convertir en MP4/WEBM/MKV(H.265), extraire l'audio, compresser"

$DO_AUDIO && SUMMARY+="
- Sur un audio : Convertir (MP3/OGG/WAV/FLAC), normaliser le volume, fusionner"

$DO_CHECKSUM && SUMMARY+="
- Sur n'importe quel fichier : Générer/vérifier une empreinte (checksum)"

$DO_COMPARE_FOLDERS && SUMMARY+="
- Sur un dossier : Comparer avec un autre dossier (rapport visuel, copie, export PDF)"

$DO_FORMAT_REMOVABLE && SUMMARY+="
- Dans un dossier (clic droit vide) : Formatage rapide d'un périphérique amovible"

$DO_CLEAN_FILENAMES && SUMMARY+="
- Sur des fichiers sélectionnés : Nettoyer le(s) nom(s) de fichier(s)"

$DO_FIND_DUPLICATES && SUMMARY+="
- Sur un dossier (clic droit vide) : Détecter les doublons"

$DO_ADVANCED_RENAME && SUMMARY+="
- Sur des fichiers sélectionnés : Renommage avancé"

$DO_CONTACT_SHEET && SUMMARY+="
- Sur un dossier ou une sélection de photos : Créer une planche contact"

$DO_OPEN_KRENAME && SUMMARY+="
- Sur n'importe quel fichier : Ouvrir dans KRename"

$DO_SYNC_FOLDERS && SUMMARY+="
- Sur un dossier (clic droit) : Synchroniser avec un autre dossier"

$DO_FILE_RIGHTS && SUMMARY+="
- Sur un fichier ou un dossier : Droits d'accès (administrateur), cet élément seulement"

$DO_CD_RIP && SUMMARY+="
- Quand un CD audio est inséré, et dans le menu des applications : Extraire un CD audio (FLAC, MP3...), copier sur un CD vierge, Graver un CD audio"

$DO_FILE_CRYPT && SUMMARY+="
- Sur un fichier ou un dossier : Chiffrer avec GnuPG ; sur un .gpg : Déchiffrer"

$DO_PDF_PAGE_PICKER && SUMMARY+="
- Sur un PDF : PDF : Éditeur avancé...
- Sur 2 fichiers ou plus (PDF et/ou images) : PDF : Assembler dans l'éditeur avancé..."

$DO_AI_ASSISTANT && {
    if [ -n "$AI_NOTE" ]; then SUMMARY+="
- Assistant IA : $AI_NOTE"
    else SUMMARY+="
- Assistant IA activé (Ollama + modèle $AI_MODEL) : le bouton « Masquage auto » de l'éditeur de PDF cherche aussi les noms et adresses ; tout reste sur l'ordinateur"; fi
}

$DO_PDF_DESKTOP_SHORTCUT && SUMMARY+="
- Raccourci sur le Bureau : Éditeur de PDF avancé (double-clic, sans passer par Dolphin)"

$DO_CUPS_PDF && SUMMARY+="
- Nouvelle imprimante « Imprimer_en_PDF_(Boite_a_outils_Dolphin) » disponible dans toutes les applications
  (une fenêtre demande où enregistrer à chaque impression)"

# Journal enregistré AUTOMATIQUEMENT dans un dossier visible (pas besoin
# d'y penser) ; son chemin est affiché dans la fenêtre finale, avec
# les emplacements d'installation.
collect_install_locations
REPORT_FILE="$(write_install_report)" || REPORT_FILE=""
FINAL_MSG="$(render_final_window_html "$REPORT_FILE")"
[ -z "$FINAL_MSG" ] && FINAL_MSG="$SUMMARY"   # secours : l'ancien message simple
if $PERSIST_NOTICE; then
    FINAL_MSG+="<br><br><b>Copie permanente de l'installeur</b> : <code>$(tilde_path "$PERSIST_DIR" | html_escape)/install.sh</code><br><small>Pour désinstaller ou ajouter une fonctionnalité plus tard, lancez toujours ce fichier. Vous pouvez supprimer le dossier téléchargé.</small>"
fi
FINAL_HTML_FILE=$(mktemp /tmp/install-final.XXXXXX.html)
printf '%s' "$FINAL_MSG" > "$FINAL_HTML_FILE"
if $WIZ_ACTIVE && [ -n "$WIZ_PID" ] && ! kill -0 "$WIZ_PID" 2>/dev/null; then
    # L'assistant s'est fermé en cours de route : on garde sa trace et on affiche le résumé autrement.
    slog "l'assistant n'était plus ouvert à la fin de l'installation"
    keep_wizard_log
    wizard_cleanup
    WIZ_ACTIVE=false
    INSTALL_DONE=true
    UI_QT=false
    exec 9>&- 2>/dev/null
    if [ -f "$SCRIPT_DIR/scripts/install_ui.py" ] && python3 "$SCRIPT_DIR/scripts/install_ui.py" message "Installation terminée" "$FINAL_HTML_FILE" 2>/dev/null; then
        :
    else
        kdialog --title "Installation terminée" --msgbox "$FINAL_MSG"
    fi
elif $WIZ_ACTIVE; then
    INSTALL_DONE=true
    slog "installation terminée, affichage du résumé"
    printf 'DONE\t%s\n' "$FINAL_HTML_FILE" >&9 2>/dev/null || true
    exec 9>&-
    [ -n "$WIZ_PID" ] && wait "$WIZ_PID" 2>/dev/null
    keep_wizard_log
    wizard_cleanup
    UI_QT=false
elif [ -f "$SCRIPT_DIR/scripts/install_ui.py" ] && python3 -c "import PyQt6.QtWidgets" 2>/dev/null \
   && python3 "$SCRIPT_DIR/scripts/install_ui.py" message "Installation terminée" "$FINAL_HTML_FILE" 2>/dev/null; then
    :
else
    kdialog --title "Installation terminée" --msgbox "$FINAL_MSG"
fi
rm -f "$FINAL_HTML_FILE"
rm -f "$INSTALL_MARKER"

if menu_feature_selected; then
    killall dolphin &> /dev/null || true
fi
}

# ============================================================
# Désinstallation : une fonction par fonctionnalité
# ============================================================
# ============================================================
# Conversion Dolphin
# ============================================================
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 🖼️  CONVERSION D'IMAGES / PDF / ICO (DÉSINSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
uninstall_dolphin_convert() {
    progress 10 "Suppression de la conversion Dolphin..."
    rm -f "$INSTALL_HOME/scripts/dolphin/convert_to_pdf.sh"
    rm -f "$INSTALL_HOME/scripts/dolphin/convert_image.sh"
    rm -f "$INSTALL_HOME/scripts/dolphin/merge_pdf.sh"
    # pdf_compress.py est partagé avec l'éditeur de PDF : retiré seulement si l'éditeur n'est plus là
    [ -f "$INSTALL_HOME/scripts/dolphin/pdf_page_picker.py" ] || rm -f "$INSTALL_HOME/scripts/dolphin/pdf_compress.py"
    rm -f "$INSTALL_HOME/scripts/dolphin/images_to_pdf.sh"
    rm -f "$INSTALL_HOME/.local/share/kio/servicemenus/convert-to-pdf.desktop"
    rm -f "$INSTALL_HOME/.local/share/kio/servicemenus/convert-to-pdf-fusion.desktop"
    rm -f "$INSTALL_HOME/.local/share/kio/servicemenus/images-to-pdf.desktop"
    rm -f "$INSTALL_HOME/.local/share/kio/servicemenus/convert-images.desktop"
    REMOVED+="
- Conversion Dolphin (scripts et menus)"
}

# ============================================================
# OCR
# ============================================================
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 🔍 OCR - RECONNAISSANCE DE TEXTE SUR PDF (DÉSINSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
uninstall_ocr() {
    progress 25 "Suppression de l'OCR..."
    rm -f "$INSTALL_HOME/scripts/dolphin/ocr_pdf.sh"
    rm -f "$INSTALL_HOME/.local/share/kio/servicemenus/ocr-pdf.desktop"
    REMOVED+="
- OCR PDF (script et menu)"
}

# ============================================================
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 📄 CONVERSION PDF → ODT (DÉSINSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
uninstall_convert_pdf_odt() {
    progress 27 "Suppression de la conversion PDF -> ODT..."
    rm -f "$INSTALL_HOME/scripts/dolphin/convert_pdf_to_odt.sh"
    rm -f "$INSTALL_HOME/.local/share/kio/servicemenus/convert-pdf-odt.desktop"
    REMOVED+="
- Conversion PDF -> ODT (script et menu)"
}

# ============================================================
# Redimensionnement
# ============================================================
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 📐 REDIMENSIONNEMENT D'IMAGES EN MASSE (DÉSINSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
uninstall_resize() {
    progress 35 "Suppression du redimensionnement..."
    rm -f "$INSTALL_HOME/scripts/dolphin/resize_images.sh"
    rm -f "$INSTALL_HOME/.local/share/kio/servicemenus/resize-images.desktop"
    REMOVED+="
- Redimensionnement d'images (script et menu)"
}

# ============================================================
# Traitement vidéo
# ============================================================
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 🎬 TRAITEMENT VIDÉO (MP4/WEBM/MKV) (DÉSINSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
uninstall_video() {
    progress 40 "Suppression du traitement vidéo..."
    rm -f "$INSTALL_HOME/scripts/dolphin/convert_video.sh"
    rm -f "$INSTALL_HOME/.local/share/kio/servicemenus/convert-video.desktop"
    REMOVED+="
- Traitement vidéo (script et menu)"
}

# ============================================================
# Traitement audio
# ============================================================
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 🎵 TRAITEMENT AUDIO (MP3/OGG/WAV/FLAC) (DÉSINSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
uninstall_audio() {
    progress 42 "Suppression du traitement audio..."
    rm -f "$INSTALL_HOME/scripts/dolphin/convert_audio.sh"
    rm -f "$INSTALL_HOME/.local/share/kio/servicemenus/convert-audio.desktop"
    REMOVED+="
- Traitement audio (script et menu)"
}

# ============================================================
# Empreintes de fichiers (checksum)
# ============================================================
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 🔐 EMPREINTES DE FICHIERS (CHECKSUM) (DÉSINSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
uninstall_checksum() {
    progress 43 "Suppression des empreintes de fichiers..."
    rm -f "$INSTALL_HOME/scripts/dolphin/checksum.sh"
    rm -f "$INSTALL_HOME/.local/share/kio/servicemenus/checksum.desktop"
    REMOVED+="
- Empreintes de fichiers (script et menu)"
}

# ============================================================
# Comparaison de dossiers
# ============================================================
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 📊 COMPARAISON DE DOSSIERS (DÉSINSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
uninstall_compare_folders() {
    progress 44 "Suppression de la comparaison de dossiers..."
    rm -f "$INSTALL_HOME/scripts/dolphin/compare_folders.sh"
    rm -f "$INSTALL_HOME/scripts/dolphin/html_viewer.py"
    rm -f "$INSTALL_HOME/scripts/dolphin/copy_missing.sh"
    rm -f "$INSTALL_HOME/scripts/dolphin/export_pdf.sh"
    rm -f "$INSTALL_HOME/.local/share/kio/servicemenus/compare-folders.desktop"
    REMOVED+="
- Comparaison de dossiers (scripts et menu)"
}

# ============================================================
# Formatage rapide de périphérique amovible
# ============================================================
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 💾 FORMATAGE RAPIDE (USB / CARTE SD) (DÉSINSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
uninstall_format_removable() {
    progress 45 "Suppression du formatage rapide..."
    rm -f "$INSTALL_HOME/scripts/dolphin/format_removable.sh"
    rm -f "$INSTALL_HOME/scripts/dolphin/format_dialog.py"
    rm -f "$INSTALL_HOME/scripts/dolphin/su_run.py" "$INSTALL_HOME/scripts/dolphin/root_session.sh" \
          "$INSTALL_HOME/scripts/dolphin/root_broker.py" "$INSTALL_HOME/scripts/dolphin/root_run.py"
    rm -f "$INSTALL_HOME/.local/share/kio/servicemenus/format-removable.desktop"
    REMOVED+="
- Formatage rapide (scripts et menu)"
}

# ============================================================
# Nettoyer les noms de fichiers
# ============================================================
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 🧹 NETTOYAGE DES NOMS DE FICHIERS (DÉSINSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
uninstall_clean_filenames() {
    progress 46 "Suppression du nettoyage de noms de fichiers..."
    rm -f "$INSTALL_HOME/scripts/dolphin/clean_filenames.sh"
    rm -f "$INSTALL_HOME/.local/share/kio/servicemenus/clean-filenames.desktop"
    REMOVED+="
- Nettoyer les noms de fichiers (script et menu)"
}

# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 🔍 DÉTECTION DE DOUBLONS (DÉSINSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
uninstall_find_duplicates() {
    progress 47 "Suppression de la détection de doublons..."
    rm -f "$INSTALL_HOME/scripts/dolphin/find_duplicates.py"
    rm -f "$INSTALL_HOME/.local/share/kio/servicemenus/find-duplicates.desktop"
    REMOVED+="
- Détection de doublons (script et menu)"
}

# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# ✏️ RENOMMAGE AVANCÉ (DÉSINSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
uninstall_advanced_rename() {
    progress 48 "Suppression du renommage avancé..."
    rm -f "$INSTALL_HOME/scripts/dolphin/advanced_rename.py"
    rm -f "$INSTALL_HOME/.local/share/kio/servicemenus/advanced-rename.desktop"
    REMOVED+="
- Renommage avancé (script et menu)"
}

# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 📸 PLANCHE CONTACT PHOTOS (DÉSINSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
uninstall_contact_sheet() {
    progress 49 "Suppression de la planche contact..."
    rm -f "$INSTALL_HOME/scripts/dolphin/contact_sheet.py"
    rm -f "$INSTALL_HOME/.local/share/kio/servicemenus/contact-sheet.desktop"
    REMOVED+="
- Planche contact photos (script et menu)"
}

# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 🏷️ OUVRIR DANS KRENAME (DÉSINSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
uninstall_open_krename() {
    progress 50 "Suppression du raccourci KRename..."
    rm -f "$INSTALL_HOME/scripts/dolphin/open_krename.sh"
    rm -f "$INSTALL_HOME/.local/share/kio/servicemenus/open-krename.desktop"
    REMOVED+="
- Ouvrir dans KRename (script et menu)"
}

# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 🔄 SYNCHRONISATION DE DOSSIERS (DÉSINSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
uninstall_sync_folders() {
    progress 51 "Suppression de la synchronisation de dossiers..."
    rm -f "$INSTALL_HOME/scripts/dolphin/sync_folders.py"
    rm -f "$INSTALL_HOME/.local/share/kio/servicemenus/sync-folders.desktop"
    REMOVED+="
- Synchronisation de dossiers (script et menu)"
}

# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 🔑 DROITS D'UN FICHIER ET CHIFFREMENT GNUPG (DÉSINSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
uninstall_file_rights() {
    progress 52 "Suppression des droits d'un fichier (administrateur)..."
    rm -f "$INSTALL_HOME/scripts/dolphin/file_rights.py" "$INSTALL_HOME/scripts/dolphin/__pycache__"/file_rights.*.pyc
    rm -f "$INSTALL_HOME/.local/share/kio/servicemenus/file-rights.desktop"
    REMOVED+="
- Droits d'un fichier (administrateur) (script et menu)"
}

uninstall_cd_rip() {
    progress 52 "Suppression de l'extraction de CD audio..."
    rm -f "$INSTALL_HOME/scripts/dolphin/cd_rip.py" "$INSTALL_HOME/scripts/dolphin/__pycache__"/cd_rip.*.pyc
    rm -f "$INSTALL_HOME/scripts/dolphin/cd_burn.py" "$INSTALL_HOME/scripts/dolphin/__pycache__"/cd_burn.*.pyc
    rm -f "$INSTALL_HOME/.local/share/solid/actions/dolphin-cd-rip.desktop" "$INSTALL_HOME/.local/share/applications/dolphin-cd-rip.desktop" "$INSTALL_HOME/.local/share/applications/dolphin-cd-burn.desktop"
    REMOVED+="
- Extraction et gravure de CD audio (scripts, action du lecteur et entrées du menu ; la musique déjà extraite n'est jamais touchée)"
}

uninstall_file_crypt() {
    progress 52 "Suppression du chiffrement GnuPG..."
    rm -f "$INSTALL_HOME/scripts/dolphin/file_crypt.py" "$INSTALL_HOME/scripts/dolphin/__pycache__"/file_crypt.*.pyc
    rm -f "$INSTALL_HOME/.local/share/kio/servicemenus/file-crypt.desktop" "$INSTALL_HOME/.local/share/kio/servicemenus/file-decrypt.desktop"
    REMOVED+="
- Chiffrement GnuPG (script et menus ; vos clés et fichiers chiffrés ne sont jamais touchés)"
}

# Éléments communs des petites fenêtres : retirés quand plus aucun outil installé ne s'en sert
# (le logo et l'icône restent : l'assistant d'installation les utilise aussi).
cleanup_commun() {
    local d="$INSTALL_HOME/scripts/dolphin" f
    [ -f "$d/outils_commun.py" ] || return 0
    for f in "$d"/*.py; do
        case "$f" in "$d/outils_commun.py"|"$d/i18n.py"|"$d/i18n_en.py") continue ;; esac
        grep -q "outils_commun\|import i18n" "$f" 2>/dev/null && return 0
    done
    rm -f "$d/outils_commun.py" "$d/i18n.py" "$d/i18n_en.py" "$d/__pycache__"/outils_commun.*.pyc "$d/__pycache__"/i18n*.pyc
    rmdir "$d/__pycache__" 2>/dev/null || true
    REMOVED+="
- Éléments communs des petites fenêtres (outils_commun.py)"
}

# Dossiers laissés vides par la désinstallation (~/scripts/dolphin puis ~/scripts) : retirés s'ils ne contiennent plus rien
cleanup_dossiers_vides() {
    local d="$INSTALL_HOME/scripts/dolphin"
    rmdir "$d/__pycache__" 2>/dev/null || true
    rmdir "$d" "$INSTALL_HOME/scripts" 2>/dev/null || true
}

# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 📑 ÉDITEUR DE PDF AVANCÉ (DÉSINSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
uninstall_pdf_page_picker() {
    progress 52 "Suppression du créateur de PDF personnalisé..."
    rm -f "$INSTALL_HOME/scripts/dolphin/pdf_page_picker.py"
    rm -f "$INSTALL_HOME/scripts/dolphin/pdf_finish.py"   # utilisé seulement par l'éditeur
    rm -f "$INSTALL_HOME/scripts/dolphin/pdf_ai.py"
    rm -f "$INSTALL_HOME/scripts/dolphin/pdf_ai_review.py"
    rm -f "$INSTALL_HOME/scripts/dolphin/pdf_ui.py" "$INSTALL_HOME/scripts/dolphin/pdf_render.py" "$INSTALL_HOME/scripts/dolphin/pdf_fixtext.py" "$INSTALL_HOME/scripts/dolphin/pdf_scanclean.py" "$INSTALL_HOME/scripts/dolphin/pdf_photo.py" "$INSTALL_HOME/scripts/dolphin/pdf_papier.py" "$INSTALL_HOME/scripts/dolphin/pdf_masque.py" "$INSTALL_HOME/scripts/dolphin/pdf_numeros.py" "$INSTALL_HOME/scripts/dolphin/pdf_rectoverso.py" "$INSTALL_HOME/scripts/dolphin/pdf_viewer_pages.py" "$INSTALL_HOME/scripts/dolphin/pdf_annot.py" "$INSTALL_HOME/scripts/dolphin/pdf_grid.py" "$INSTALL_HOME/scripts/dolphin/pdf_canvas.py" "$INSTALL_HOME/scripts/dolphin/pdf_dialogs.py"
    rm -f "$INSTALL_HOME/scripts/dolphin/pdf_viewer.py"
    rm -f "$INSTALL_HOME/scripts/dolphin/pdf_scan_ui.py"
    rm -f "$INSTALL_HOME/scripts/dolphin/pdf_calib_ui.py"
    rm -f "$INSTALL_HOME/scripts/dolphin/pdf_print_ui.py"
    rm -f "$INSTALL_HOME/scripts/dolphin/pdf_create.py"
    rm -f "$INSTALL_HOME/scripts/dolphin/pdf_import.py"
    rm -f "$INSTALL_HOME/scripts/dolphin/pdf_accounts.py"
    rm -f "$INSTALL_HOME/scripts/dolphin/projet.py" "$INSTALL_HOME/scripts/dolphin/signalement.py" "$INSTALL_HOME/scripts/dolphin/miseajour.py"
    rm -f "$INSTALL_HOME/scripts/dolphin/dons.py" "$INSTALL_HOME/scripts/dolphin/nouveautes.py" "$INSTALL_HOME/scripts/dolphin/nouveautes.png" "$INSTALL_HOME/scripts/dolphin/nouveautes_en.png"
    rm -f "$INSTALL_HOME/scripts/dolphin/ocr_langues.py" "$INSTALL_HOME/scripts/dolphin/office.py"
    rm -f "$INSTALL_HOME/scripts/dolphin/pdf_viewer_ia.py" "$INSTALL_HOME/scripts/dolphin/pdf_viewer_texte.py" "$INSTALL_HOME/scripts/dolphin/pdf_viewer_gomme.py" "$INSTALL_HOME/scripts/dolphin/pdf_lot.py" "$INSTALL_HOME/scripts/dolphin/pdf_envoi.py" "$INSTALL_HOME/scripts/dolphin/pdf_ordre.py"
    rm -f "$INSTALL_HOME/scripts/dolphin/pdf_print.py"
    rm -f "$INSTALL_HOME/scripts/dolphin/scan_tools.py"
    rm -f "$INSTALL_HOME/scripts/dolphin/printer_calibration.py"
    rm -f "$INSTALL_HOME/scripts/dolphin/pdf_forms_engine.py" "$INSTALL_HOME/scripts/dolphin/pdf_forms_ui.py"
    # Copies compilées par Python (créées au premier lancement) et fichiers temporaires de l'éditeur
    rm -f "$INSTALL_HOME/scripts/dolphin/__pycache__"/pdf_*.pyc "$INSTALL_HOME/scripts/dolphin/__pycache__"/scan_tools.*.pyc "$INSTALL_HOME/scripts/dolphin/__pycache__"/printer_calibration.*.pyc "$INSTALL_HOME/scripts/dolphin/__pycache__"/outils_commun.*.pyc
    rm -rf "$INSTALL_HOME/.cache/dolphin-scripts"
    [ -f "$INSTALL_HOME/scripts/dolphin/merge_pdf.sh" ] || rm -f "$INSTALL_HOME/scripts/dolphin/pdf_compress.py"
    rm -f "$INSTALL_HOME/.local/share/kio/servicemenus/pdf-page-picker.desktop"
    rm -f "$INSTALL_HOME/.local/share/kio/servicemenus/pdf-assembler.desktop"
    REMOVED+="
- Éditeur de PDF avancé (script et menu)"
}

uninstall_ai_assistant() {
    rm -f "$INSTALL_HOME/$AI_FLAG_DIR_REL/assistant_ia_actif" "$INSTALL_HOME/$AI_FLAG_DIR_REL/assistant_ia_modele.txt"
    REMOVED+="
- Assistant IA de l'éditeur de PDF (désactivé ; Ollama et le modèle téléchargé ne sont pas supprimés : « ollama rm $AI_MODEL » pour libérer la place)"
}

uninstall_pdf_desktop_shortcut() {
    rm -f "$INSTALL_HOME/.local/share/icons/pdf-editor-icon.png"
    DESKTOP_DIR=$(xdg-user-dir DESKTOP 2>/dev/null)
    [ -z "$DESKTOP_DIR" ] && DESKTOP_DIR="$INSTALL_HOME/Bureau"
    rm -f "$DESKTOP_DIR/editeur-pdf-avance.desktop"
    [ -d "$INSTALL_HOME/Desktop" ] && rm -f "$INSTALL_HOME/Desktop/editeur-pdf-avance.desktop"
    REMOVED+="
- Raccourci Bureau de l'Éditeur de PDF avancé"
}

# Réglages et données personnelles de l'éditeur (jamais retirés sans que vous le demandiez : signatures, profils…)
uninstall_user_data() {
    local cfg="$INSTALL_HOME/.config/dolphin-scripts"
    rm -rf "$cfg" "$INSTALL_HOME/.cache/dolphin-scripts"
    REMOVED+="
- Vos réglages et données personnelles de l'éditeur (signatures, profils d'impression et de scanner, thème, préférences, journaux)"
}

# Polices installées avec « Chercher plus loin » (éditeur de PDF) : on retire exactement ces paquets.
uninstall_pdf_fonts() {
    step_begin pdf_fonts
    progress 50 "Retrait des polices ajoutées par l'éditeur de PDF..."
    FONTS_FILE="$(track_dir)/polices-installees.txt"
    FONT_PKGS=()
    FONT_KEPT=()
    if [ -f "$FONTS_FILE" ]; then
        load_installed_names
        while IFS= read -r p; do
            p="${p//[$'\r ']/}"
            [ -n "$p" ] || continue
            rp=$(real_pkg_name "$p") || continue            # déjà retiré : rien à faire
            [[ " ${FONT_PKGS[*]} " == *" $rp "* ]] || FONT_PKGS+=("$rp")
        done < "$FONTS_FILE"
    fi
    if [ "${#FONT_PKGS[@]}" -eq 0 ]; then
        rm -f "$FONTS_FILE"
        REMOVED+="
- Polices ajoutées par l'éditeur : plus aucune n'était installée"
    else
        if pm_remove_progress "Retrait de ${#FONT_PKGS[@]} paquets de polices" 50 40 "${FONT_PKGS[@]}"; then
            rm -f "$FONTS_FILE"
            REMOVED+="
- Polices ajoutées par l'éditeur de PDF : ${#FONT_PKGS[@]} paquets retirés"
        else
            # un paquet bloque (un autre logiciel s'en sert) : on retire les autres un par un
            ok=0; n=0
            for p in "${FONT_PKGS[@]}"; do
                n=$((n + 1))
                if pm_remove_progress "Retrait des polices une par une ($n sur ${#FONT_PKGS[@]})" $((50 + 40 * (n - 1) / ${#FONT_PKGS[@]})) $((40 / ${#FONT_PKGS[@]} + 1)) "$p"; then ok=$((ok + 1)); else FONT_KEPT+=("$p"); fi
            done
            if [ "${#FONT_KEPT[@]}" -gt 0 ]; then printf '%s\n' "${FONT_KEPT[@]}" > "$FONTS_FILE"; else rm -f "$FONTS_FILE"; fi
            REMOVED+="
- Polices ajoutées par l'éditeur de PDF : $ok paquets retirés, ${#FONT_KEPT[@]} conservés (utilisés par un autre logiciel)"
        fi
        progress 90 "Mise à jour de la liste des polices du système..."
        fc-cache -f &>> "$LOG" || true
    fi
    INSTALLED_NAMES=""
}

# ============================================================
# CUPS-PDF
# ============================================================
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
# 🖨️  IMPRESSION VIRTUELLE PDF (CUPS-PDF) (DÉSINSTALLATION)
# ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
uninstall_cups_pdf() {
    progress 55 "Suppression de l'imprimante virtuelle..."
    PRINTER_EXISTED=false
    for _prn in "$PRINTER_NAME" "$PRINTER_OLD_NAME"; do
        if lpstat -p "$_prn" &>/dev/null; then
            PRINTER_EXISTED=true
            run_sudo lpadmin -x "$_prn" &>> "$LOG" || true
        fi
    done

    progress 70 "Restauration de la configuration CUPS-PDF..."
    if [ -f /etc/cups/cups-pdf.conf.bak ]; then
        run_sudo cp /etc/cups/cups-pdf.conf.bak /etc/cups/cups-pdf.conf &>> "$LOG" || true
    fi

    aa_teardown
    run_sudo rm -f /usr/local/bin/cups-pdf-notify.sh &>> "$LOG" || true

    # Retire le mode permissif SELinux uniquement si c'est nous qui
    # l'avions activé à l'installation (présence du marqueur) - ne
    # touche jamais à un réglage préexistant qu'on n'a pas créé.
    SELINUX_MARKER="$INSTALL_HOME/.local/share/dolphin-scripts/selinux-cups-pdf-permissive-added"
    if [ -f "$SELINUX_MARKER" ]; then
        command -v semanage >/dev/null 2>&1 && ! { command -v selinuxenabled >/dev/null 2>&1 && ! selinuxenabled; } && { run_sudo semanage permissive -d cups_pdf_t &>> "$LOG" || true; }
        rm -f "$SELINUX_MARKER"
    fi

    progress 85 "Redémarrage de CUPS..."
    run_sudo systemctl restart cups &>> "$LOG" || true

    if $PRINTER_EXISTED; then
        REMOVED+="
- Imprimante virtuelle 'Imprimer_en_PDF_(Boite_a_outils_Dolphin)' et sa configuration"
    else
        REMOVED+="
- Configuration CUPS-PDF restaurée (l'imprimante virtuelle n'existait déjà plus)"
    fi
}

run_uninstall() {
RUN_MODE=uninstall

INSTALL_HOME="$HOME"

# ============================================================
# Explication + choix de ce qui doit être désinstallé
# ============================================================
if $WIZ_ACTIVE; then
    SELECTION="$WIZ_SELECTION"
else
if ! kdialog --title "Désinstallation - Boîte à outils Dolphin" --geometry 600x350 --yesno \
"<qt>Cet outil retire les fonctionnalités ajoutées par l'installeur :
scripts, menus contextuels Dolphin, imprimante virtuelle CUPS-PDF.<br><br>

Les paquets système ne sont jamais supprimés automatiquement. Une
fenêtre vous proposera seulement ceux que l'installeur a lui-même
ajoutés, que plus rien n'utilise et que le système peut retirer sans
rien casser. Un paquet déjà présent avant l'installation n'est jamais
proposé.<br><br>

Continuer vers le choix de ce qui doit être désinstallé ?</qt>"; then
    kdialog --msgbox "Désinstallation annulée."
    exit 0
fi

FONT_ENTRY=()
[ -s "$(track_dir)/polices-installees.txt" ] && FONT_ENTRY=(pdf_fonts "Polices ajoutées par l'éditeur de PDF (chercher plus loin)" off)
DATA_ENTRY=()
[ -d "$INSTALL_HOME/.config/dolphin-scripts" ] && DATA_ENTRY=(user_data "Mes réglages et données personnelles (signatures, profils, thème, journaux)" off)
SELECTION=$(kdialog --separate-output --geometry 700x400 --checklist "Choisissez ce qui doit être désinstallé :" \
    dolphin_convert "Conversion Dolphin (images, PDF, ICO, fusion PDF)" on \
    cups_pdf "Impression virtuelle en PDF" on \
    ocr "OCR - reconnaissance de texte PDF" on \
    convert_pdf_odt "Convertir un PDF en ODT (LibreOffice)" off \
    resize "Redimensionnement d'images en masse" on \
    video "Traitement vidéo (MP4/WEBM/MKV, extraction audio)" on \
    audio "Traitement audio (conversion, normalisation, fusion)" on \
    cd_rip "Extraction de CD audio (FLAC, MP3...)" on \
    checksum "Empreintes de fichiers (générer/vérifier)" on \
    compare_folders "Comparaison de dossiers" on \
    format_removable "Formatage rapide clé USB/carte SD" on \
    clean_filenames "Nettoyer les noms de fichiers" on \
    find_duplicates "Détection de doublons" on \
    advanced_rename "Renommage avancé" on \
    contact_sheet "Planche contact photos" on \
    open_krename "Ouvrir dans KRename..." on \
    sync_folders "Synchronisation de dossiers" on \
    file_rights "Droits d'accès d'un fichier (administrateur)" on \
    file_crypt "Chiffrement GnuPG (chiffrer / déchiffrer)" on \
    pdf_page_picker "Éditeur de PDF avancé" on \
    pdf_desktop_shortcut "Raccourci Bureau de l'Éditeur de PDF avancé" on \
    ai_assistant "Assistant IA de l'éditeur de PDF (désactivation)" on \
    "${FONT_ENTRY[@]}" "${DATA_ENTRY[@]}")

if [ -z "$SELECTION" ]; then
    kdialog --msgbox "Rien de sélectionné. Désinstallation annulée."
    exit 0
fi
fi

init_feature_flags
parse_selection "$SELECTION"

$WIZ_ACTIVE || ask_admin_password "la désinstallation" "Désinstallation"

trap on_exit EXIT


# ============================================================
# Paquets système : seulement ceux que l'installeur a lui-même ajoutés,
# que plus aucune fonctionnalité restante n'utilise, et que rpm confirme
# pouvoir retirer sans rien casser.
# ============================================================
PKG_MANIFEST="$(track_dir)/packages-installed.txt"
FEAT_MANIFEST="$(track_dir)/features-installed.txt"
PROTECTED_PKGS=" cups system-config-printer policycoreutils-python-utils e2fsprogs sane-backends sane-utils qt6-qtsvg "
PKGS_TO_REMOVE=()
PKG_NOTE=""

manifest_upgrade
if [ ! -f "$PKG_MANIFEST" ] || [ ! -f "$FEAT_MANIFEST" ]; then
    PKG_NOTE="Aucun paquet système n'a été proposé : cette installation ne date pas d'une version qui note ce qu'elle ajoute, donc impossible de savoir lesquels étaient déjà sur la machine."
else
    NEEDED=" "
    while IFS= read -r f; do
        [ -z "$f" ] && continue
        grep -qx "$f" <<< "$SELECTION" && continue
        for p in $(feature_pkgs "$f"); do NEEDED+="$p "; done
    done < "$FEAT_MANIFEST"

    CAND=()
    load_installed_names
    for f in $SELECTION; do
        for p in $(feature_pkgs "$f"); do
            case "$PROTECTED_PKGS" in *" $p "*) continue ;; esac
            case "$NEEDED" in *" $p "*) continue ;; esac
            grep -qixF -- "$p" "$PKG_MANIFEST" || continue
            rp=$(real_pkg_name "$p") || continue
            [[ " ${CAND[*]} " == *" $rp "* ]] || CAND+=("$rp")
        done
    done

    SAFE=()
    [ "${#CAND[@]}" -gt 0 ] && mapfile -t SAFE < <(safe_removal_set "${CAND[@]}")

    if [ "${#SAFE[@]}" -eq 0 ]; then
        PKG_NOTE="Aucun paquet système n'est supprimé : ceux que l'installeur avait ajoutés servent encore à une fonctionnalité conservée ou à un autre logiciel, ou étaient déjà présents avant l'installation."
    elif $WIZ_ACTIVE; then
        PKG_SPEC=""
        for p in "${SAFE[@]}"; do
            d=$(pm_summary "$p"); d="${d//|/ /}"; d="${d//$'\t'/ }"
            PKG_SPEC+="${p}§${d}|"
        done
        printf 'PKGS\t%s\n' "$PKG_SPEC" >&9 2>/dev/null || true
        wizard_read
        if [ "$WIZ_KIND" = "PKGSEL" ]; then
            while IFS= read -r item; do
                [ -n "$item" ] && PKGS_TO_REMOVE+=("$item")
            done < <(printf '%s\n' "$WIZ_ARG" | tr ',' '\n')
        fi
    else
        PKG_ARGS=()
        for p in "${SAFE[@]}"; do
            PKG_ARGS+=("$p" "$p - $(pm_summary "$p")" off)
        done
        kdialog --title "Paquets système" --msgbox \
"Les scripts et menus vont être retirés.

La liste suivante ne contient que des paquets :
- que l'installeur avait ajoutés lui-même (ils n'étaient pas là avant) ;
- que plus aucune fonctionnalité conservée n'utilise ;
- que le système confirme pouvoir retirer sans rien casser.

Rien n'est coché par défaut. Ne cochez que ce dont vous n'avez plus besoin."
        PKG_SELECTION=$(kdialog --separate-output --checklist \
            "Paquets pouvant être supprimés en toute sécurité :" "${PKG_ARGS[@]}")
        while IFS= read -r item; do
            [ -n "$item" ] && PKGS_TO_REMOVE+=("$item")
        done <<< "$PKG_SELECTION"
    fi
fi
if $WIZ_ACTIVE && [ -z "${PKG_SPEC:-}" ]; then
    printf 'PKGS\t\n' >&9 2>/dev/null || true
    wizard_read      # PKGSEL (vide) renvoyé aussitôt par l'assistant
fi

if $WIZ_ACTIVE; then
    UI_QT=true
    UI_PID="$WIZ_PID"
else
DBUS_REF=$(kdialog --title "Désinstallation en cours" --progressbar "Démarrage..." 100)
DBUS_SERVICE=$(echo "$DBUS_REF" | cut -d' ' -f1)
DBUS_PATH=$(echo "$DBUS_REF" | cut -d' ' -f2)
fi

LOG=$(safe_log_file /tmp/uninstall-dolphin-cups.log)
: > "$LOG"

REMOVED=""

for fid in "${MENU_FEATURES[@]}" pdf_desktop_shortcut ai_assistant pdf_fonts user_data; do run_feature uninstall "$fid"; done
cleanup_commun
cleanup_dossiers_vides



















if menu_feature_selected; then
    reload_kde_menus 45
    killall dolphin &> /dev/null || true
fi


run_feature uninstall cups_pdf

# ============================================================
# Paquets système (uniquement ceux choisis, revérifiés juste avant)
# ============================================================
if [ "${#PKGS_TO_REMOVE[@]}" -gt 0 ]; then
    progress 92 "Suppression des paquets sélectionnés..."
    FINAL_PKGS=()
    mapfile -t FINAL_PKGS < <(safe_removal_set "${PKGS_TO_REMOVE[@]}")
    if [ "${#FINAL_PKGS[@]}" -gt 0 ] && pm_remove "${FINAL_PKGS[@]}" &>> "$LOG"; then
        for p in "${FINAL_PKGS[@]}"; do sed -i "/^${p}\$/Id" "$PKG_MANIFEST"; done
        REMOVED+="
- Paquets système : ${FINAL_PKGS[*]}"
    else
        PKG_NOTE="Les paquets choisis n'ont pas été supprimés (le système a signalé que d'autres logiciels en dépendent)."
    fi
fi
[ -n "$PKG_NOTE" ] && REMOVED+="
- $PKG_NOTE"

# Les fonctionnalités désinstallées sortent de la liste de suivi.
if [ -f "$FEAT_MANIFEST" ]; then
    for f in $SELECTION; do sed -i "/^$f\$/d" "$FEAT_MANIFEST"; done
fi

progress 100 "Désinstallation terminée !"
sleep 1
close_progress

if [ -z "$REMOVED" ]; then
    REMOVED="
(rien n'a été trouvé à supprimer pour les éléments sélectionnés)"
fi

UNINSTALL_REPORT="$(write_uninstall_report)" || UNINSTALL_REPORT=""
if [ -n "$UNINSTALL_REPORT" ]; then
    LOG_LINE="Journal conservé (trace) :
$UNINSTALL_REPORT"
else
    LOG_LINE="Le journal n'a pas pu être enregistré - copie temporaire :
$LOG"
fi

if $WIZ_ACTIVE; then
    FINAL_HTML_FILE=$(mktemp /tmp/uninstall-final.XXXXXX.html)
    {
        printf '<p style="font-size:14px"><b>Ce qui a été retiré</b></p><ul>'
        printf '%s\n' "$REMOVED" | html_escape | awk 'NF { if ($0 ~ /^- /) { sub(/^- /,""); print "<li>" $0 "</li>" } else print "<li style=\"list-style:none\">" $0 "</li>" }'
        printf '</ul><p style="color:#555555"><small>%s</small></p>' "$(printf '%s' "$LOG_LINE" | html_escape | sed ':a;N;$!ba;s/\n/<br>/g')"
    } > "$FINAL_HTML_FILE"
    INSTALL_DONE=true
    slog "désinstallation terminée, affichage du résumé"
    WIZ_LOST=false
    { printf 'DONE\t%s\n' "$FINAL_HTML_FILE" >&9; } 2>/dev/null || WIZ_LOST=true
    kill -0 "$WIZ_PID" 2>/dev/null || WIZ_LOST=true
    exec 9>&-
    [ -n "$WIZ_PID" ] && wait "$WIZ_PID" 2>/dev/null
    keep_wizard_log
    wizard_cleanup
    UI_QT=false
    rm -f "$FINAL_HTML_FILE"
    # Filet de sécurité : si la fenêtre a disparu, le résumé s'affiche quand même (jamais de fin silencieuse)
    if $WIZ_LOST; then
        slog "assistant absent à la fin : résumé affiché par kdialog"
        kdialog --title "Désinstallation terminée" --msgbox \
"La désinstallation est terminée.

Ce qui a été retiré :
$REMOVED

$LOG_LINE" 2>/dev/null || true
    fi
else
kdialog --title "Désinstallation terminée" --msgbox \
"La désinstallation est terminée.

Ce qui a été retiré :
$REMOVED

$LOG_LINE"
fi
}

# ============================================================
# Point d'entrée : choix Installer / Désinstaller
# ============================================================
WIZ_ACTIVE=false
WIZ_PID=""
WIZ_DIR=""
WIZ_SELECTION=""

wizard_cleanup() {
    [ -n "${WIZ_DIR:-}" ] && rm -rf "$WIZ_DIR"
    WIZ_DIR=""
}

# Pose une question oui/non DANS l'assistant (fenêtre modale par-dessus : une fenêtre kdialog séparée pouvait rester
# cachée derrière l'assistant et bloquer l'installation). $1 = titre, $2 = texte. Code 0 = oui.
wiz_ask() {
    printf 'ASK\t%s\t%s\n' "$(printf '%s' "$1" | base64 -w0)" "$(printf '%s' "$2" | base64 -w0)" >&9
    wizard_read
    [ "$WIZ_KIND" = "ANSWER" ] && [ "$WIZ_ARG" = "yes" ]
}

# Lit un message de l'assistant (tube RES) ; renvoie CANCEL si l'assistant a disparu.
wizard_read() {
    WIZ_KIND=""; WIZ_ARG=""
    while true; do
        if IFS=$'\t' read -r -t 2 -u 8 WIZ_KIND WIZ_ARG; then return 0; fi
        if ! kill -0 "$WIZ_PID" 2>/dev/null; then slog "l'assistant a disparu"; keep_wizard_log; WIZ_KIND="CANCEL"; return 0; fi
    done
}

# Lance l'assistant et déroule ses pages Bienvenue > Choix > Mot de passe.
# Résultat : ACTION (install/uninstall), WIZ_SELECTION, SUDO_PASS ; WIZ_ACTIVE=true
# tant que l'assistant reste ouvert pour la suite (progression, fin).
run_wizard() {
    local cat_file b64
    WIZ_DIR=$(mktemp -d /tmp/install-wiz.XXXXXX) || return 1
    chmod 700 "$WIZ_DIR"
    mkfifo "$WIZ_DIR/cmd" "$WIZ_DIR/res" || return 1
    # Icône de la fenêtre (Wayland la retrouve via un .desktop caché portant le même nom)
    if [ -f "$SCRIPT_DIR/scripts/installer-icon.png" ]; then
        mkdir -p "$HOME/.local/share/icons" "$HOME/.local/share/applications"
        cp -f "$SCRIPT_DIR/scripts/installer-icon.png" "$HOME/.local/share/icons/dolphin-scripts-installer.png"
        printf '[Desktop Entry]\nType=Application\nName=Boîte à outils Dolphin\nIcon=%s/.local/share/icons/dolphin-scripts-installer.png\nNoDisplay=true\nExec=true\n' "$HOME" \
            > "$HOME/.local/share/applications/dolphin-scripts-installer.desktop"
    fi
    # Système sans pkexec (Debian 13…) : l'assistant affiche une page d'information avec la commande à copier
    PKEXEC_HINT=""
    if [ "$ROOT_AUTH_MODE" = password ] && [ "$PM" = apt ] && [ "${DOLPHIN_ROOT_AUTH:-}" != password ] \
       && [ "$(id -u)" != 0 ] && ! command -v pkexec >/dev/null 2>&1; then
        if apt-cache show pkexec >/dev/null 2>&1; then PKEXEC_HINT="sudo apt install pkexec"
        else PKEXEC_HINT="sudo apt install policykit-1"; fi
    fi
    cat_file="$WIZ_DIR/catalog.tsv"
    printf '%s\n' "$FEATURE_CATALOG" > "$cat_file"
    DOLPHIN_VERSION="$(sed -n 's/^# VERSION \([0-9][0-9.]*[0-9]\).*/\1/p' "$SCRIPT_DIR/install.sh" 2>/dev/null | head -1)" DOLPHIN_PW_NAME="$(admin_pw_name)" DOLPHIN_ROOT_AUTH="$ROOT_AUTH_MODE" DOLPHIN_PKEXEC_HINT="$PKEXEC_HINT" python3 "$SCRIPT_DIR/scripts/install_wizard.py" "$cat_file" "$WIZ_DIR/cmd" "$WIZ_DIR/res" "$PLATFORM_TEXT" "$PLATFORM_WARN" >"$WIZ_DIR/wizard.log" 2>&1 </dev/null &
    WIZ_PID=$!
    exec 9<>"$WIZ_DIR/cmd"
    exec 8<>"$WIZ_DIR/res"
    sleep 1.5
    if ! kill -0 "$WIZ_PID" 2>/dev/null; then
        exec 9>&- 8>&-
        WIZ_LAST_LOG=$(safe_log_file /tmp/install-wizard-last.log)
        cp -f "$WIZ_DIR/wizard.log" "$WIZ_LAST_LOG" 2>/dev/null
        wait "$WIZ_PID" 2>/dev/null; WIZ_RC=$?
        echo "code de sortie : $WIZ_RC" >> "$WIZ_LAST_LOG"
        wizard_cleanup
        return 1
    fi
    trap on_exit EXIT
    trap 'USER_STOP=true; exit 143' TERM        # « Arrêter » demandé dans l'assistant pendant l'opération
    wizard_read
    case "$WIZ_KIND" in
        ACTION) ACTION="$WIZ_ARG" ;;
        *) exec 9>&- 8>&-; wizard_cleanup; ACTION=quit; return 0 ;;
    esac
    wizard_read
    [ "$WIZ_KIND" = "CHOICE" ] || { exec 9>&- 8>&-; wizard_cleanup; ACTION=quit; return 0; }
    WIZ_SELECTION=$(printf '%s' "$WIZ_ARG" | tr ',' '\n')
    while true; do
        wizard_read
        if [ "$WIZ_KIND" != "PASS" ]; then
            printf 'CLOSE\n' >&9; exec 9>&- 8>&-
            wait "$WIZ_PID" 2>/dev/null
            wizard_cleanup; ACTION=quit; return 0
        fi
        if [ "$WIZ_ARG" = "PKEXEC" ]; then
            SUDO_PASS=""
        else
            b64="$WIZ_ARG"
            SUDO_PASS=$(printf '%s' "$b64" | base64 -d 2>/dev/null)
        fi
        slog "autorisation du système demandée (${ROOT_AUTH_MODE})"
        ROOT_WAIT_WIZARD=true
        root_auth; _wiz_rc=$?
        while [ $_wiz_rc = 4 ]; do root_auth; _wiz_rc=$?; done
        ROOT_WAIT_WIZARD=false
        if [ $_wiz_rc = 3 ]; then
            printf 'CLOSE\n' >&9 2>/dev/null; exec 9>&- 8>&-
            wait "$WIZ_PID" 2>/dev/null
            keep_wizard_log; wizard_cleanup; ACTION=quit; return 0
        fi
        if [ $_wiz_rc = 0 ]; then
            slog "mot de passe accepté ; sélection : $(printf '%s' "$WIZ_SELECTION" | tr '\n' ' ')"
            printf 'GOODPASS\n' >&9
            WIZ_ACTIVE=true
            return 0
        fi
        if [ $_wiz_rc = 2 ]; then
            printf 'NOAGENT\n' >&9                              # pas de fenêtre d'autorisation : l'assistant demande le mot de passe
        else
            slog "autorisation refusée"
            printf 'BADPASS\n' >&9
        fi
        # l'assistant renvoie ACTION/CHOICE/PASS : on les relit proprement
        wizard_read; ACTION="$WIZ_ARG"   # ACTION
        wizard_read   # CHOICE
        WIZ_SELECTION=$(printf '%s' "$WIZ_ARG" | tr ',' '\n')
    done
}

# ============================================================
# Couche « distribution » : famille, gestionnaire de paquets, noms de paquets
# ============================================================
# Fedora : référence (dnf/rpm). Mageia : même outils, noms de paquets à confirmer
# en test réel. Debian/Ubuntu/Kubuntu : apt/dpkg, noms mappés ci-dessous.
OS_RELEASE_FILE="${OS_RELEASE_FILE:-/etc/os-release}"
DIST_ID=""; DIST_NAME=""; DIST_VERSION=""; DIST_FAMILY="unknown"; PM=""
PLASMA_VER=""; PLASMA_MAJOR=""

detect_platform() {
    local id="" like="" name="" ver=""
    if [ -r "$OS_RELEASE_FILE" ]; then
        id=$(sed -n 's/^ID=//p' "$OS_RELEASE_FILE" | head -n 1 | tr -d '"')
        like=$(sed -n 's/^ID_LIKE=//p' "$OS_RELEASE_FILE" | head -n 1 | tr -d '"')
        name=$(sed -n 's/^NAME=//p' "$OS_RELEASE_FILE" | head -n 1 | tr -d '"')
        ver=$(sed -n 's/^VERSION_ID=//p' "$OS_RELEASE_FILE" | head -n 1 | tr -d '"')
    fi
    # DIST_ID (identifiant brut, ex. « fedora ») n'est pas encore utilisé : gardé pour de futurs besoins.
    # shellcheck disable=SC2034
    DIST_ID="$id"; DIST_NAME="${name:-$id}"; DIST_VERSION="$ver"
    # Mageia déclare ID_LIKE="mandriva fedora" : on teste donc son ID AVANT « fedora »
    case " $id $like " in
        *" mageia "*)            DIST_FAMILY="mageia"; PM="urpmi" ;;   # outil de référence de Mageia (urpmi et dnf ne partagent pas leur historique)
        *" fedora "*|*" rhel "*) DIST_FAMILY="fedora"; PM="dnf" ;;
        *" debian "*|*" ubuntu "*) DIST_FAMILY="debian"; PM="apt" ;;
        *) DIST_FAMILY="unknown"; PM="" ;;
    esac
    PLASMA_VER=$(plasmashell --version 2>/dev/null | grep -o '[0-9][0-9.]*' | head -n 1)
    PLASMA_MAJOR="${PLASMA_VER%%.*}"
}

# Texte affiché dans la colonne de gauche de l'assistant et dans le journal.
platform_text() {
    local t="$DIST_NAME"
    [ -n "$DIST_VERSION" ] && t+=" $DIST_VERSION"
    t+=" · ${PM:-?}"
    [ -n "$PLASMA_VER" ] && t+=" · Plasma $PLASMA_VER"
    printf '%s' "$t"
}

# Avertissement éventuel (Plasma 5, version inconnue, Mageia non confirmée…)
platform_warning() {
    if [ -n "$PLASMA_MAJOR" ] && [ "$PLASMA_MAJOR" -lt 6 ] 2>/dev/null; then
        printf 'Plasma %s détecté : cet outil est conçu pour Plasma 6. Certaines fonctions peuvent manquer ou ne pas apparaître dans le menu clic droit.' "$PLASMA_VER"
    elif [ "$DIST_FAMILY" = "mageia" ]; then
        printf "%s" "Mageia (testé sous Mageia 10) : deux composants manquent dans les dépôts. ocrmypdf : l'entrée « OCR » du clic droit sur un PDF n'est pas proposée ; l'éditeur PDF, lui, fait quand même l'OCR avec Tesseract. PyMuPDF : l'éditeur PDF fonctionne sans, mais le menu du profil au clic ne suggère rien sur les formulaires non éditables. ffmpeg : celui des dépôts principaux suffit pour l'audio, l'extraction de CD et la vidéo WebM ; pour les conversions vidéo en MP4 (H.264) et H.265, activez le dépôt Tainted dans le Centre de contrôle Mageia (« Gérer les sources de logiciels »), puis mettez ffmpeg à jour."
    fi
}

# Vrai si le paquet « $1 » existe dans les dépôts (ou est déjà installé). Sans gestionnaire de paquets utilisable
# (test, système inconnu), on suppose qu'il existe pour ne rien retirer à tort.
pkg_exists() {
    if [ "$PM" = "apt" ] && command -v apt-cache >/dev/null 2>&1; then
        [ -n "$(apt-cache policy "$1" 2>/dev/null | sed -n 's/ *Candidate: //p' | grep -v '(none)')" ]
    elif [ "$PM" = "dnf" ] && command -v dnf >/dev/null 2>&1; then
        dnf -q list --available "$1" >/dev/null 2>&1 || rpm -q "$1" >/dev/null 2>&1
    elif [ "$PM" = "urpmi" ] && command -v urpmq >/dev/null 2>&1; then
        urpmq "$1" >/dev/null 2>&1 || rpm -q "$1" >/dev/null 2>&1
    else
        return 0
    fi
}

# Affiche le premier nom de paquet qui existe parmi ceux donnés (rien si aucun).
first_pkg() {
    local c
    for c in "$@"; do
        if pkg_exists "$c"; then echo "$c"; return 0; fi
    done
    return 0
}

# Traduit un nom de paquet Fedora vers celui de la distribution (affiche 0, 1 ou plusieurs noms).
map_pkg() {
    local p="$1"
    if [ "$DIST_FAMILY" = "mageia" ]; then
        # Noms vérifiés sur Mageia 10 (dnf). Retour vide = paquet inutile ou inexistant là-bas.
        case "$p" in
            ImageMagick) echo imagemagick ;;
            poppler-utils) echo poppler ;;                      # pdftoppm, pdftotext… sont dans « poppler »
            python3-pyqt6) echo python3-qt6 ;;                  # inclut core, gui, widgets, svg, printsupport
            python3-pyqt6-webengine) echo python3-qt6 python3-qt6-webengine ;;
            tesseract-langpack-fra) echo tesseract-fra ;;
            qt6-qtsvg) ;;                                       # déjà inclus dans python3-qt6
            python3-pymupdf|ocrmypdf) ;;                        # absents des dépôts Mageia
            eject) ;;                                           # la commande eject fait partie d'util-linux (toujours installé)
            pinentry-qt) first_pkg pinentry-qt6 pinentry-qt5 ;; # fenêtre de mot de passe de GnuPG ; Mageia les sépare par version de Qt
            kleopatra) first_pkg kleopatra ;;                   # facultatif : si le dépôt ne l'a pas, on l'ignore au lieu de tout arrêter
            *) echo "$p" ;;
        esac
        return
    fi
    if [ "$DIST_FAMILY" != "debian" ]; then printf '%s\n' "$p"; return; fi
    case "$p" in
        ImageMagick) echo imagemagick ;;
        python3-weasyprint) echo weasyprint ;;
        cups-pdf) echo printer-driver-cups-pdf ;;
        policycoreutils-python-utils|qt6-qtsvg) ;;                 # inutiles ici (SELinux / déjà inclus)
        polkit) first_pkg pkexec policykit-1 ;;                    # pkexec : paquet « pkexec » (Debian 12+, Ubuntu 22.04+), sinon l'ancien « policykit-1 »
        gnupg2) first_pkg gnupg gnupg2 ;;                          # sous Debian le vrai paquet est « gnupg » (« gnupg2 » n'est qu'un alias)
        pinentry-qt|kleopatra) first_pkg "$p" ;;                   # facultatifs : ignorés si absents plutôt que d'arrêter l'installation
        tesseract) echo tesseract-ocr ;;
        tesseract-langpack-fra) echo tesseract-ocr-fra ;;
        python3-pyqt6-webengine) echo python3-pyqt6.qtwebengine ;;
        python3-pyqt6) echo python3-pyqt6 python3-pyqt6.qtsvg ;;
        perl-Image-ExifTool) echo libimage-exiftool-perl ;;
        sane-backends) echo sane-utils ;;
        python3-pymupdf)
            if [ -n "$(apt-cache policy python3-pymupdf 2>/dev/null | sed -n 's/ *Candidate: //p' | grep -v '(none)')" ]; then
                echo python3-pymupdf
            else
                echo python3-fitz
            fi ;;
        *) echo "$p" ;;
    esac
}

pm_refresh() {
    [ "$PM" = "apt" ] && { run_sudo env DEBIAN_FRONTEND=noninteractive apt-get update &>> "$LOG" || true; }
    [ "$PM" = "urpmi" ] && { run_sudo urpmi.update -a &>> "$LOG" || true; }      # listes des sources à jour (urpmi)
    return 0
}

# Installe des paquets (noms déjà traduits).
pm_install() {
    case "$PM" in
        apt) run_sudo env DEBIAN_FRONTEND=noninteractive apt-get install -y "$@" ;;
        urpmi) run_sudo urpmi --auto "$@" ;;
        *) run_sudo dnf install -y "$@" ;;
    esac
}

# Paquets que les sources de logiciels n'ont pas pu fournir (remplie par pm_install_tolerant).
PKGS_INTROUVABLES=()

# Comme pm_install, mais un paquet introuvable ne fait plus échouer toute l'étape : si l'installation groupée échoue, on
# réessaie paquet par paquet, on installe ce qui existe et on note le reste (PKGS_INTROUVABLES, affiché dans le résumé).
# Échec réel (code 1) seulement si RIEN n'a pu être installé : mauvais mot de passe, réseau coupé, sources inutilisables.
pm_install_tolerant() {
    pm_install "$@" && return 0
    slog "installation groupée en échec : nouvel essai paquet par paquet"
    local p reussis=0 debut
    for p in "$@"; do
        debut=$SECONDS
        if pm_install "$p"; then
            reussis=$((reussis + 1))
        else
            # Un paquet absent des sources échoue vite. Un échec LENT, c'est le réseau ou un dépôt qui ne répond pas :
            # inutile de recommencer pour chaque paquet, on s'arrête là (vraie erreur).
            if [ $((SECONDS - debut)) -gt "${PM_ESSAI_LENT:-45}" ]; then
                slog "échec lent sur $p : réseau ou dépôts injoignables, abandon"
                PKGS_INTROUVABLES=()
                return 1
            fi
            PKGS_INTROUVABLES+=("$p")
            slog "paquet non installé (introuvable dans vos sources de logiciels ?) : $p"
        fi
    done
    [ "$reussis" -gt 0 ]
}

# Texte (une ligne) qui aide à vérifier les sources de logiciels, selon le gestionnaire de paquets.
sources_hint() {
    case "$PM" in
        apt) printf '%s' "apt policy" ;;
        urpmi) printf '%s' "urpmq --list-media active" ;;
        *) printf '%s' "dnf repo list --all" ;;
    esac
}

# Retire exactement ces paquets (jamais de cascade).
pm_remove() {
    if [ "$PM" = "apt" ]; then
        run_sudo env DEBIAN_FRONTEND=noninteractive apt-get remove -y --no-autoremove "$@"
    else
        run_sudo rpm -e "$@"
    fi
}

# Comme pm_remove, mais la fenêtre de progression reste vivante : un retrait de
# plusieurs dizaines de paquets dure des minutes, et une barre immobile donne
# l'impression que tout est figé. Affiche le temps écoulé et fait avancer la barre
# doucement de $2 vers $2+$3 (jamais au-delà). Renvoie le code de pm_remove.
# Usage : pm_remove_progress "texte" départ amplitude paquet...
pm_remove_progress() {
    local text="$1" base="$2" span="$3" start="$SECONDS" pid elapsed
    shift 3
    pm_remove "$@" &>> "$LOG" &
    pid=$!
    while kill -0 "$pid" 2>/dev/null; do
        elapsed=$((SECONDS - start))
        progress $((base + span * elapsed / (elapsed + 60))) \
            "$text — en cours depuis $((elapsed / 60)) min $((elapsed % 60)) s. Cela peut durer plusieurs minutes : tout va bien, merci de patienter."
        sleep 1
    done
    wait "$pid"
}

pm_summary() {
    if [ "$PM" = "apt" ]; then dpkg-query -W -f='${binary:Summary}' "$1" 2>/dev/null
    else rpm -q --qf '%{SUMMARY}' "$1" 2>/dev/null; fi
}

# ============================================================
# Paquets système : liste par fonctionnalité + suivi de ce que l'installeur ajoute
# ============================================================
# Paquets nécessaires à chaque fonctionnalité (installation ET désinstallation).
feature_pkgs_fedora() {
    case "$1" in
        dolphin_convert) echo ImageMagick ghostscript poppler-utils python3-weasyprint ;;
        cups_pdf) echo cups cups-pdf system-config-printer policycoreutils-python-utils ;;
        ocr) echo ocrmypdf tesseract-langpack-fra ;;
        convert_pdf_odt) echo poppler-utils ;;
        resize) echo ImageMagick ;;
        video|audio) echo ffmpeg ;;
        compare_folders) echo ImageMagick python3-pyqt6-webengine python3-weasyprint ;;
        format_removable) echo parted dosfstools exfatprogs e2fsprogs ntfs-3g python3-pyqt6 ;;
        find_duplicates) echo fdupes perl-Image-ExifTool python3-pyqt6 ;;
        advanced_rename) echo perl-Image-ExifTool python3-pyqt6 ;;
        contact_sheet) echo ImageMagick perl-Image-ExifTool python3-pyqt6 ;;
        open_krename) echo krename ;;
        sync_folders) echo python3-pyqt6 ;;
        file_rights) echo python3-pyqt6 polkit ;;
        file_crypt) echo python3-pyqt6 gnupg2 pinentry-qt tar kleopatra ;;
        cd_rip) echo python3-pyqt6 cdparanoia ffmpeg eject cdrdao ;;
        ai_assistant) echo curl zstd pciutils ;;
        pdf_page_picker) echo python3-pyqt6 qt6-qtsvg qpdf openssl ghostscript python3-pymupdf sane-backends poppler-utils ImageMagick tesseract tesseract-langpack-fra ;;
    esac
}

# Paquets d'une fonctionnalité, avec les noms de la distribution détectée.
feature_pkgs() {
    local p
    for p in $(feature_pkgs_fedora "$1"); do map_pkg "$p"; done
}

# Dossier des listes de suivi (jamais supprimé par une désinstallation de fonctionnalités)
track_dir() { echo "${INSTALL_HOME:-$HOME}/.local/share/dolphin-scripts"; }

# Nom exact d'un paquet installé (dnf accepte « python3-pymupdf » pour « python3-PyMuPDF », pas rpm).
# Affiche le vrai nom ; échoue si le paquet n'est pas installé.
INSTALLED_NAMES=""
load_installed_names() {
    if [ "$PM" = "apt" ]; then
        INSTALLED_NAMES=$(dpkg-query -W -f='${Package} ${Status}\n' 2>/dev/null | awk '$NF=="installed"{print $1}')
    else
        INSTALLED_NAMES=$(rpm -qa --qf '%{NAME}\n' 2>/dev/null)
    fi
}
real_pkg_name() {
    [ -n "$INSTALLED_NAMES" ] || load_installed_names     # lu une seule fois (rpm -qa est lent)
    printf '%s\n' "$INSTALLED_NAMES" | grep -ixF -- "$1" | head -n 1 | grep .
}

# Anciennes listes (0.9.13 à 0.9.17) : « python3-pymupdf » pouvait y être noté à tort (voir ci-dessus).
# On le retire par prudence, puis on marque la liste comme mise à niveau (« #v2 »).
manifest_upgrade() {
    local f
    f="$(track_dir)/packages-installed.txt"
    [ -f "$f" ] || return 0
    [ "$(head -n 1 "$f")" = "#v2" ] && return 0
    sed -i '/^python3-pymupdf$/d' "$f"
    sed -i '1i #v2' "$f"
}

# Note les paquets qui ne sont PAS encore présents sur la machine (donc ajoutés par nous).
record_new_packages() {
    local f p
    mkdir -p "$(track_dir)"; f="$(track_dir)/packages-installed.txt"
    [ -f "$f" ] || echo "#v2" > "$f"
    manifest_upgrade
    load_installed_names
    for p in "$@"; do
        real_pkg_name "$p" >/dev/null && continue
        grep -qixF -- "$p" "$f" || echo "$p" >> "$f"
    done
}

record_features() {
    local f id
    mkdir -p "$(track_dir)"; f="$(track_dir)/features-installed.txt"; touch "$f"
    for id in "$@"; do
        [ -n "$id" ] && { grep -qx "$id" "$f" || echo "$id" >> "$f"; }
    done
}

# Variante apt : on simule la suppression de chaque paquet ; s'il entraînerait le retrait
# d'un autre paquet qui n'est pas dans la liste, on l'écarte.
safe_removal_set_apt() {
    local p out extra all
    all=$(printf '%s\n' "$@")
    for p in "$@"; do
        out=$(LC_ALL=C apt-get -s remove "$p" 2>/dev/null | awk '/^Remv /{print $2}')
        extra=$(printf '%s\n' "$out" | grep -v '^$' | grep -vxF -e "$p" | grep -vxF -f <(printf '%s\n' "$all"))
        [ -z "$extra" ] && printf '%s\n' "$p"
    done
}

# Reçoit des paquets, affiche (un par ligne) ceux qu'on peut retirer SANS casser rien d'autre.
# Test à blanc avec rpm : rpm refuse (au lieu de tout cascader) si un autre paquet dépend d'eux.
safe_removal_set() {
    if [ "$PM" = "apt" ]; then safe_removal_set_apt "$@"; return 0; fi
    local set=("$@") out n m best bestn p q tmp
    while [ "${#set[@]}" -gt 0 ]; do
        out=$(run_sudo env LC_ALL=C rpm -e --test "${set[@]}" 2>&1) && break
        n=$(printf '%s\n' "$out" | grep -c 'needed by')
        [ "$n" -eq 0 ] && { set=(); break; }
        best=""; bestn=$n
        for p in "${set[@]}"; do
            tmp=(); for q in "${set[@]}"; do [ "$q" != "$p" ] && tmp+=("$q"); done
            if [ "${#tmp[@]}" -eq 0 ]; then m=0
            else m=$(run_sudo env LC_ALL=C rpm -e --test "${tmp[@]}" 2>&1 | grep -c 'needed by'); fi
            if [ "$m" -lt "$bestn" ]; then bestn=$m; best=$p; fi
        done
        [ -z "$best" ] && { set=(); break; }
        tmp=(); for q in "${set[@]}"; do [ "$q" != "$best" ] && tmp+=("$q"); done
        set=("${tmp[@]}")
    done
    [ "${#set[@]}" -gt 0 ] && printf '%s\n' "${set[@]}"
    return 0
}

# ============================================================
# Journal de session (aide au dépannage) — jamais de mot de passe dedans
# ============================================================
# Un petit fichier par lancement, dans un dossier discret. Purge automatique :
# rien de plus vieux que 14 jours, et 10 fichiers au maximum.
LOG_DIR="$HOME/.local/state/dolphin-scripts/logs"
SESSION_LOG=""
INSTALL_DONE=false

purge_logs() {
    find "$LOG_DIR" -type f -name '*.log' -mtime +14 -delete 2>/dev/null
    ls -1t "$LOG_DIR"/*.log 2>/dev/null | tail -n +11 | while IFS= read -r f; do rm -f "$f"; done
}

start_session_log() {
    mkdir -p "$LOG_DIR" 2>/dev/null || return 0
    purge_logs
    SESSION_LOG="$LOG_DIR/session-$(date +%Y%m%d-%H%M%S).log"
    {
        echo "Boîte à outils Dolphin (installeur) — version $(sed -n 's/^# VERSION \([0-9][0-9.]*[0-9]\).*/\1/p' "$INSTALLER_FILE" 2>/dev/null | head -1)"
        echo "Date : $(date '+%F %T')  |  Session : ${XDG_SESSION_TYPE:-?}"
        echo "PyQt6 : $(python3 -c 'import PyQt6.QtCore as q; print(q.PYQT_VERSION_STR)' 2>/dev/null || echo absent)"
        echo "----"
    } > "$SESSION_LOG" 2>/dev/null
}

slog() { [ -n "$SESSION_LOG" ] && printf '%s  %s\n' "$(date +%T)" "$*" >> "$SESSION_LOG"; return 0; }

# Copie les messages de l'assistant dans le journal de session (à appeler avant wizard_cleanup).
keep_wizard_log() {
    [ -n "$SESSION_LOG" ] && [ -n "${WIZ_DIR:-}" ] && [ -s "$WIZ_DIR/wizard.log" ] || return 0
    { echo "---- messages de l'assistant ----"; cat "$WIZ_DIR/wizard.log"; } >> "$SESSION_LOG"
    : > "$WIZ_DIR/wizard.log"
}

# Appelé à la fin du script, quelle que soit la façon (succès, erreur, arrêt).
on_exit() {
    local rc=$?
    unset SUDO_PASS
    type root_pkexec_stop >/dev/null 2>&1 && root_pkexec_stop
    [ -n "${INSTALL_MARKER:-}" ] && rm -f "$INSTALL_MARKER"
    slog "fin du script (code $rc)"
    case "$SCRIPT_DIR" in */tmp.*/x/*-Dolphin-Toolbox-*) rm -rf "${SCRIPT_DIR%/x/*}" 2>/dev/null ;; esac
    if [ -n "$SESSION_LOG" ]; then
        keep_wizard_log
        if [ -n "${LOG:-}" ] && [ -s "$LOG" ]; then
            { echo "---- fin du journal détaillé ----"; tail -n 60 "$LOG"; } >> "$SESSION_LOG"
        fi
    fi
    if ${WIZ_ACTIVE:-false} && ! $INSTALL_DONE && command -v kdialog >/dev/null 2>&1; then
        # l'assistant est fermé AVANT la boîte : sinon elle pourrait rester cachée derrière lui
        if [ -n "${WIZ_PID:-}" ] && kill -0 "$WIZ_PID" 2>/dev/null; then
            printf 'CLOSE\n' >&9 2>/dev/null || true
            sleep 0.5
            kill "$WIZ_PID" 2>/dev/null || true
        fi
        if ${USER_STOP:-false}; then
            kdialog --title "Opération arrêtée" --msgbox \
"Vous avez arrêté l'opération.

Ce qui était déjà fait reste en place ; vous pouvez relancer l'installeur quand vous voulez.

Journal : $SESSION_LOG"
        else
            kdialog --title "Opération interrompue" --error \
"L'opération s'est arrêtée de façon inattendue.

Journal à joindre pour demander de l'aide :
$SESSION_LOG"
        fi
    fi
    wizard_cleanup
}

# Catalogue des fonctionnalités (global : utilisé par l'assistant et par run_install)
FEATURE_CATALOG=$(cat <<'CATALOG_EOF'
dolphin_convert	PDF	pdf	Conversion et fusion de PDF	Clic droit : convertir en PDF/PNG/JPG/WEBP/ICO, fusionner des PDF, recto/verso sur 1 page A4, images en PDF	-	off
cups_pdf	PDF	print	Impression virtuelle en PDF	Imprimante « Imprimer_en_PDF_(Boite_a_outils_Dolphin) » avec choix du dossier de destination	-	off
ocr	PDF	ocr	OCR : texte cherchable	Rend un PDF scanné consultable et cherchable	-	off
convert_pdf_odt	PDF	odt	PDF vers ODT	Document LibreOffice modifiable (mise en page ou texte brut)	-	off
pdf_page_picker	PDF	edit	Éditeur de PDF avancé	Pages, ordre, scanner, filtres, annotations, signature, compression	Qt ~50 Mo	off
pdf_desktop_shortcut	PDF	desktop	Raccourci Bureau de l'éditeur	Icône sur le Bureau, sans passer par Dolphin (nécessite l'éditeur)	-	off
ai_assistant	PDF	ai	Assistant IA local (éditeur de PDF)	Repère aussi les noms et adresses avec un modèle qui tourne sur votre ordinateur : installe tout seul Ollama et le modèle (téléchargement). Rien de vos documents ne part sur Internet. Nécessite l'éditeur	Télécharge ~10 Go	off
pdf_fonts	PDF	edit	Polices ajoutées par l'éditeur de PDF	Retire les paquets de polices installés avec le bouton « Chercher plus loin » de « Corriger le texte »	-	uninstall
user_data	PDF	edit	Mes réglages et données personnelles	Signatures enregistrées, profils d'impression et de scanner, thème, préférences et journaux de l'éditeur. À ne cocher que pour tout effacer : sinon ils sont conservés pour une réinstallation	-	uninstall
resize	Images	resize	Redimensionner en masse	Plusieurs tailles prédéfinies, jamais d'agrandissement flou	-	off
contact_sheet	Images	grid	Planche contact photos	Miniatures d'un dossier sur une page, RAW pris en charge	Qt ~25 Mo	off
video	Vidéo et audio	video	Vidéo	MP4 / WEBM / MKV, extraire l'audio, compresser (ajoute RPM Fusion + ffmpeg)	RPM Fusion	off
audio	Vidéo et audio	audio	Audio	Conversion, normalisation du volume, fusion (utilise ffmpeg)	ffmpeg	off
cd_rip	Vidéo et audio	disc	Extraire et graver un CD audio	Pour sauvegarder simplement ses anciens CD audio : copie en FLAC, MP3, Opus... avec titres et pochette trouvés automatiquement, regravure possible, pochette à imprimer	Qt ~25 Mo	off
checksum	Fichiers et dossiers	shield	Empreintes de fichiers	Générer / vérifier MD5, SHA (contrôle après téléchargement)	-	off
clean_filenames	Fichiers et dossiers	clean	Nettoyer les noms de fichiers	Sans accents ni espaces ni caractères problématiques	-	off
find_duplicates	Fichiers et dossiers	dup	Détection de doublons	Fichiers identiques, miniatures, suppression vers la corbeille	Qt ~25 Mo	off
advanced_rename	Fichiers et dossiers	rename	Renommage avancé	Opérations empilées avec aperçu en direct	Qt ~25 Mo	off
open_krename	Fichiers et dossiers	tag	Ouvrir dans KRename	Lance KRename avec les fichiers sélectionnés	-	off
sync_folders	Fichiers et dossiers	sync	Synchronisation de dossiers	Miroir ou bidirectionnel, aperçu avant validation	Qt ~25 Mo	off
file_rights	Fichiers et dossiers	key	Droits d'accès d'un fichier	Propriétaire et droits d'un seul élément, mot de passe administrateur à la validation	Qt ~25 Mo	off
file_crypt	Fichiers et dossiers	lock	Chiffrement GnuPG	Chiffrer / déchiffrer un fichier ou un dossier avec vos clés ou un mot de passe	Qt ~25 Mo	off
compare_folders	Fichiers et dossiers	cmp	Comparaison de dossiers	Rapport visuel des différences entre deux dossiers	Qt ~170 Mo	off
format_removable	Fichiers et dossiers	usb	Formatage rapide clé USB / carte SD	FAT32 / exFAT / ext4 / NTFS, confirmation avant effacement	Qt ~25 Mo	off
CATALOG_EOF
)

ACTION=""
start_session_log
trap on_exit EXIT
detect_platform
slog "plateforme : $(platform_text) (famille $DIST_FAMILY)"
if [ -n "$FICHIERS_OBSOLETES_RETIRES" ]; then
    while IFS= read -r _f; do [ -n "$_f" ] && slog "fichier obsolète retiré de la copie permanente : $_f"; done <<<"$FICHIERS_OBSOLETES_RETIRES"
fi
# Fonctionnalités indisponibles sur cette distribution (paquet absent des dépôts)
if [ "$DIST_FAMILY" = "mageia" ]; then
    FEATURE_CATALOG=$(printf '%s\n' "$FEATURE_CATALOG" | grep -v '^ocr	')
fi
# Assistant IA : case grisée (7e colonne « blocked » + raison) si la machine ne convient pas
ai_hardware_check
if [ -n "$AI_BLOCK_REASON" ] && [ ! -e "$HOME/$AI_FLAG_DIR_REL/assistant_ia_actif" ]; then
    slog "assistant IA indisponible : $AI_BLOCK_REASON"
    FEATURE_CATALOG=$(printf '%s\n' "$FEATURE_CATALOG" | awk -F'\t' -v OFS='\t' -v r="$AI_BLOCK_REASON" '$1=="ai_assistant"{$7="blocked"; $8=r} {print}')
fi
# Extraction de CD : case grisée s'il n'y a aucun lecteur, mais installation possible si l'utilisateur le demande
# (9e colonne « force » : un lecteur externe peut être branché plus tard)
if ! lecteur_optique_present && [ ! -e "$HOME/scripts/dolphin/cd_rip.py" ]; then
    slog "aucun lecteur de CD/DVD détecté : extraction de CD grisée (installation forçable)"
    FEATURE_CATALOG=$(printf '%s\n' "$FEATURE_CATALOG" | awk -F'\t' -v OFS='\t' -v r="aucun lecteur de CD/DVD n'a été détecté sur cet ordinateur, c'est la raison pour laquelle cette option est grisée. Vous pouvez l'installer quand même (lecteur externe branché plus tard, par exemple)." '$1=="cd_rip"{$7="blocked"; $8=r; $9="force"} {print}')
fi
# Ligne « polices » : seulement à la désinstallation, et seulement s'il y a des polices à retirer
[ -s "$(track_dir)/polices-installees.txt" ] || FEATURE_CATALOG=$(printf '%s\n' "$FEATURE_CATALOG" | grep -v '^pdf_fonts	')
[ -d "$HOME/.config/dolphin-scripts" ] || FEATURE_CATALOG=$(printf '%s\n' "$FEATURE_CATALOG" | grep -v '^user_data	')
pm_available() {
    case "$PM" in
        apt) command -v apt-get >/dev/null 2>&1 && command -v dpkg-query >/dev/null 2>&1 ;;
        dnf) command -v dnf >/dev/null 2>&1 && command -v rpm >/dev/null 2>&1 ;;
        urpmi) command -v urpmi >/dev/null 2>&1 && command -v urpmq >/dev/null 2>&1 && command -v rpm >/dev/null 2>&1 ;;
        *) return 1 ;;
    esac
}
if ! pm_available; then
    MSG="Distribution non prise en charge ($DIST_NAME). Cet outil fonctionne sur Fedora, Mageia, Debian et leurs dérivés (Ubuntu, Kubuntu…) avec KDE Plasma."
    slog "BLOQUÉ : $MSG"
    if command -v kdialog >/dev/null 2>&1; then kdialog --title "Boîte à outils Dolphin" --error "$MSG"; else echo "$MSG" >&2; fi
    exit 1
fi
if ! command -v kdialog >/dev/null 2>&1 || ! command -v dolphin >/dev/null 2>&1; then
    MSG="KDE (Dolphin et kdialog) est nécessaire : les menus du clic droit n'auraient aucun effet sans lui."
    slog "BLOQUÉ : $MSG"
    if command -v kdialog >/dev/null 2>&1; then kdialog --title "Boîte à outils Dolphin" --error "$MSG"; else echo "$MSG" >&2; fi
    exit 1
fi
PLATFORM_TEXT="$(platform_text)"
PLATFORM_WARN="$(platform_warning)"
[ -n "$PLATFORM_WARN" ] && slog "AVERTISSEMENT : $PLATFORM_WARN"
rm -f /tmp/install-wizard-last.log

# PyQt6 absent (distribution toute neuve) : propose de l'installer pour pouvoir
# afficher l'assistant graphique, puis le relance tout seul. Refus ou échec :
# l'ancien menu kdialog est utilisé comme avant.
bootstrap_qt() {
    [ -f "$SCRIPT_DIR/scripts/install_wizard.py" ] && [ -f "$SCRIPT_DIR/scripts/install_choice.py" ] \
        && [ -f "$SCRIPT_DIR/scripts/install_ui.py" ] || return 1
    command -v python3 >/dev/null 2>&1 && command -v kdialog >/dev/null 2>&1 || return 1
    python3 -c "import PyQt6.QtWidgets, PyQt6.QtSvg" 2>/dev/null && return 0
    local pkgs bs_log; bs_log=$(safe_log_file /tmp/install-qt-bootstrap.log)
    pkgs="$(map_pkg python3-pyqt6 | tr '\n' ' ')"
    [ -n "${pkgs// /}" ] || return 1
    slog "PyQt6 absent : proposition d'installer $pkgs"
    # Lancé depuis un terminal, l'installeur attend la réponse à la fenêtre ci-dessous : on le dit, au cas où elle serait cachée.
    printf '%s\n' "Une fenêtre vous demande d'installer les composants Qt : répondez-y pour continuer (si vous ne la voyez pas, regardez derrière vos autres fenêtres)." >&2
    kdialog --title "Boîte à outils Dolphin" --yesno "Pour afficher l'assistant d'installation, il faut d'abord installer les composants Qt pour Python :

$pkgs

Un mot de passe administrateur sera demandé. Sans cela, l'ancien menu (plus simple) sera utilisé.

Les installer maintenant ?" || { slog "composants Qt refusés : ancien menu"; return 1; }
    local askmsg _qt_rc=1
    if [ "$ROOT_AUTH_MODE" = pkexec ]; then
        root_auth; _qt_rc=$?
        [ $_qt_rc = 1 ] && { slog "composants Qt : autorisation refusée : ancien menu"; return 1; }
    fi
    if [ $_qt_rc != 0 ]; then
        askmsg="Mot de passe $(admin_pw_name) (installation des composants Qt) :"
        SUDO_PASS=$(kdialog --password "$askmsg")
        [ -n "$SUDO_PASS" ] || return 1
        root_auth
        _qt_rc=$?
    fi
    if [ $_qt_rc != 0 ]; then
        slog "composants Qt : mot de passe refusé (sudo/su)"
        SUDO_PASS=""
        kdialog --error "Mot de passe refusé (ou aucun droit d'administration pour ce compte) : l'ancien menu sera utilisé."
        return 1
    fi
    slog "composants Qt : élévation par $ROOT_MODE"
    kdialog --passivepopup "Installation des composants Qt en cours, patientez quelques instants…" 8 &
    : > "$bs_log"
    LOG="$bs_log" pm_refresh
    # shellcheck disable=SC2086  # $pkgs : liste de noms fixes (map_pkg), séparés par des espaces
    pm_install $pkgs >>"$bs_log" 2>&1
    SUDO_PASS=""
    if python3 -c "import PyQt6.QtWidgets, PyQt6.QtSvg" 2>/dev/null; then
        slog "composants Qt installés : assistant graphique disponible"
        return 0
    fi
    slog "ÉCHEC de l'installation des composants Qt (voir $bs_log)"
    kdialog --error "Les composants Qt n'ont pas pu être installés. L'ancien menu sera utilisé.

Détail : $bs_log"
    return 1
}
bootstrap_qt || true

# ---- Mise à jour simple : fonctions déjà installées (liste tenue par l'installeur) ----
# Sont laissés de côté : l'imprimante virtuelle et l'assistant IA (éléments du système ou lourds, qui ne changent pas
# d'une version à l'autre), et les lignes réservées à la désinstallation. Sans liste exploitable : installeur normal.
MAJ_SELECTION=""
MAJ_NEED_ROOT=false
if $MAJ_SIMPLE; then
    _manif="$(track_dir)/features-installed.txt"
    if [ -s "$_manif" ]; then
        while IFS= read -r _id; do
            [ -n "$_id" ] || continue
            case "$_id" in cups_pdf|ai_assistant|pdf_fonts|user_data) continue ;; esac
            printf '%s\n' "$FEATURE_CATALOG" | awk -F'\t' -v id="$_id" '$1==id && $7!="uninstall" {f=1} END{exit !f}' || continue
            MAJ_SELECTION+="$_id"$'\n'
        done < "$_manif"
    fi
    if [ -z "${MAJ_SELECTION//[$' \t\n']/}" ]; then
        slog "mise à jour simple : aucune fonction installée trouvée, installeur normal"
        MAJ_SIMPLE=false
    else
        slog "mise à jour simple : $(printf '%s' "$MAJ_SELECTION" | tr '\n' ' ')"
    fi
fi

# Langue de l'interface (Français / English) : demandée une seule fois, mémorisée dans ~/.config/dolphin-scripts/langue.txt
# et reprise par l'assistant et par tous les outils. Lors d'une mise à jour, jamais de question : langue enregistrée, sinon
# langue du système. Sans Qt, tout reste en français.
if [ -f "$SCRIPT_DIR/scripts/install_langue.py" ] && python3 -c "import PyQt6.QtWidgets" 2>/dev/null; then
    _opt_langue="--si-absent"; $MAJ_SIMPLE && _opt_langue="--maj"
    DOLPHIN_LANG_CHOICE=$(python3 "$SCRIPT_DIR/scripts/install_langue.py" "$_opt_langue" 2>/dev/null) || DOLPHIN_LANG_CHOICE=""
    [ -n "$DOLPHIN_LANG_CHOICE" ] && export DOLPHIN_LANG="$DOLPHIN_LANG_CHOICE"
    slog "langue : ${DOLPHIN_LANG:-fr}"
fi

# Emplacement permanent : sur la dernière page de l'assistant s'il est possible,
# sinon fenêtre kdialog (menu classique) affichée juste avant ce menu.
if [ "$PERSIST_PENDING" = true ] && wizard_possible; then
    PERSIST_NOTICE=true
fi

if $MAJ_SIMPLE; then
    WIZ_ACTIVE=false
    ACTION=install
elif wizard_possible && command -v kdialog >/dev/null 2>&1 && run_wizard; then
    :
else
    WIZ_ACTIVE=false
    [ "$PERSIST_PENDING" = true ] && persist_msgbox
    if [ -n "$PLATFORM_WARN" ]; then
        kdialog --title "Boîte à outils Dolphin" --warningcontinuecancel "$PLATFORM_WARN

Continuer quand même ?" || exit 0
    fi
    if [ -s /tmp/install-wizard-last.log ] && command -v kdialog >/dev/null 2>&1; then
        kdialog --title "Assistant indisponible" --msgbox "L'assistant n'a pas pu démarrer, l'ancien menu est utilisé.\n\n$(tail -n 12 /tmp/install-wizard-last.log)\n\n(journal : /tmp/install-wizard-last.log)"
    fi
    ACTION=$(kdialog --title "Boîte à outils Dolphin" --icon "$SCRIPT_DIR/scripts/installer-icon.png" --geometry 400x150 --menu "Que voulez-vous faire ?" \
        install "Installer des fonctionnalités" \
        uninstall "Désinstaller des fonctionnalités")
fi

case "$ACTION" in
    install) run_install ;;
    uninstall) run_uninstall ;;
    *) exit 0 ;;
esac
