# shellcheck shell=bash
# Droits d'administration par le SYSTÈME (pkexec / polkit) : la fenêtre d'autorisation est celle de KDE, ce script ne voit
# jamais le mot de passe. Un petit broker (root_broker.py) est lancé une seule fois par pkexec ; run_sudo lui transmet ensuite
# les commandes (root_run.py). Si pkexec est absent, l'appelant retombe sur l'ancienne méthode (mot de passe saisi).
#   root_pkexec_possible : pkexec et les deux programmes sont présents
#   root_pkexec_start    : 0 = autorisé, 1 = refusé ou annulé, 2 = pas de fenêtre d'autorisation disponible,
#                          3 = abandon demandé, 4 = nouvel essai demandé, 5 = saisie du mot de passe demandée
#                          (3, 4 et 5 : seulement si l'appelant définit root_wait_hook, appelée pendant l'attente)
#   root_pkexec_run ARGS : exécute la commande en administrateur
#   root_pkexec_stop     : arrête le broker (à appeler à la fin)
ROOT_BROKER_PID=""
ROOT_BROKER_DIR=""

root_pkexec_possible() {
    [ "${DOLPHIN_ROOT_AUTH:-}" = "password" ] && return 1
    command -v pkexec >/dev/null 2>&1 && command -v python3 >/dev/null 2>&1 \
        && [ -f "$ROOT_SESSION_DIR/root_broker.py" ] && [ -f "$ROOT_SESSION_DIR/root_run.py" ]
}

root_pkexec_start() {
    local py sock err i rc
    py=$(command -v python3)
    ROOT_BROKER_DIR=$(mktemp -d "${TMPDIR:-/tmp}/dolphin-root.XXXXXX") || return 2
    chmod 700 "$ROOT_BROKER_DIR"
    sock="$ROOT_BROKER_DIR/s"; err="$ROOT_BROKER_DIR/err"
    pkexec "$py" "$ROOT_SESSION_DIR/root_broker.py" "$sock" "$$" 2>"$err" &
    ROOT_BROKER_PID=$!
    for ((i = 0; i < 900; i++)); do                    # jusqu'à 3 minutes : le temps de saisir le mot de passe
        [ -S "$sock" ] && break
        kill -0 "$ROOT_BROKER_PID" 2>/dev/null || break
        if type root_wait_hook >/dev/null 2>&1; then
            root_wait_hook; rc=$?
            if [ "$rc" != 0 ]; then                      # l'utilisateur abandonne, réessaie ou choisit le mot de passe
                kill "$ROOT_BROKER_PID" 2>/dev/null
                wait "$ROOT_BROKER_PID" 2>/dev/null
                root_pkexec_stop
                return "$rc"
            fi
        fi
        sleep 0.2
    done
    if [ -S "$sock" ]; then
        export DOLPHIN_ROOT_SOCK="$sock"
        if [ "$(python3 "$ROOT_SESSION_DIR/root_run.py" id -u 2>/dev/null)" = "0" ]; then
            return 0
        fi
    fi
    if kill -0 "$ROOT_BROKER_PID" 2>/dev/null; then      # broker vivant mais injoignable : on l'arrête
        root_pkexec_stop; return 1
    fi
    wait "$ROOT_BROKER_PID" 2>/dev/null; rc=$?
    local msg; msg=$(cat "$err" 2>/dev/null)
    root_pkexec_stop
    if [ "$rc" = 127 ] && printf '%s' "$msg" | grep -qiE 'no authentication agent|error getting authority|cannot autolaunch|authentication agent'; then
        return 2
    fi
    return 1
}

root_pkexec_run() {
    python3 "$ROOT_SESSION_DIR/root_run.py" "$@"
}

root_pkexec_stop() {
    if [ -n "$ROOT_BROKER_PID" ] && [ -n "${DOLPHIN_ROOT_SOCK:-}" ] && kill -0 "$ROOT_BROKER_PID" 2>/dev/null; then
        python3 "$ROOT_SESSION_DIR/root_run.py" --quit >/dev/null 2>&1
    fi
    [ -n "$ROOT_BROKER_DIR" ] && rm -rf "$ROOT_BROKER_DIR" 2>/dev/null
    ROOT_BROKER_PID=""; ROOT_BROKER_DIR=""; unset DOLPHIN_ROOT_SOCK
}
