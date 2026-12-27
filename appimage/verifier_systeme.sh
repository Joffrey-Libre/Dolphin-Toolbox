# Lu par AppRun avant tout le reste : le processeur et le système sont-ils assez récents pour l'éditeur ?
# Python et Qt, fournis dans le fichier, demandent SSE4.2 (ordinateurs d'environ 2011 et après) et glibc 2.38. Sans ce contrôle,
# l'éditeur s'arrêtait sans rien afficher. Seuls les outils du système servent ici ; dans le doute, on laisse démarrer.
CPUINFO="${CPUINFO:-/proc/cpuinfo}"
GLIBC_MINI="2.38"

systeme_trop_ancien() {        # affiche « processeur », « systeme » ou rien
    local indicateurs i glibc
    indicateurs=" $(grep -m1 '^flags' "$CPUINFO" 2>/dev/null | cut -d: -f2-) "
    if [ "$indicateurs" != "  " ]; then
        for i in ssse3 sse4_1 sse4_2 popcnt; do
            case "$indicateurs" in *" $i "*) ;; *) echo processeur; return ;; esac
        done
    fi
    glibc="$(getconf GNU_LIBC_VERSION 2>/dev/null | cut -d' ' -f2)"
    if [ -n "$glibc" ] && [ "$(printf '%s\n' "$GLIBC_MINI" "$glibc" | sort -V | head -n1)" != "$GLIBC_MINI" ]; then
        echo systeme
    fi
}

message_systeme() {            # $1 : cause ; en français ou en anglais selon la langue du bureau
    case "${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}:$1" in
        fr*:processeur) echo "L'éditeur ne peut pas démarrer : le processeur de cet ordinateur est trop ancien. Il doit connaître les instructions SSE4.2 (ordinateurs fabriqués depuis 2011 environ). Votre ordinateur et vos documents n'ont pas été modifiés." ;;
        fr*:*)          echo "L'éditeur ne peut pas démarrer : cette distribution Linux est trop ancienne. Il faut par exemple Linux Mint 22, Ubuntu 24.04, Debian 13, Fedora 39 ou plus récent. Votre ordinateur et vos documents n'ont pas été modifiés." ;;
        *:processeur)   echo "The editor cannot start: this computer's processor is too old. It must support SSE4.2 instructions (computers made since about 2011). Your computer and documents have not been changed." ;;
        *)              echo "The editor cannot start: this Linux distribution is too old. You need for example Linux Mint 22, Ubuntu 24.04, Debian 13, Fedora 39 or later. Your computer and documents have not been changed." ;;
    esac
}

afficher_message() {           # première fenêtre disponible sur le système ; toujours aussi dans le terminal
    local titre="Éditeur de PDF avancé"
    case "${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}" in fr*) ;; *) titre="Advanced PDF Editor" ;; esac
    echo "$titre : $1" >&2
    if command -v kdialog >/dev/null 2>&1; then kdialog --title "$titre" --error "$1"
    elif command -v zenity >/dev/null 2>&1; then zenity --error --width=420 --title="$titre" --text="$1"
    elif command -v notify-send >/dev/null 2>&1; then notify-send -u critical "$titre" "$1"
    elif command -v xmessage >/dev/null 2>&1; then xmessage -center "$titre : $1"
    fi >/dev/null 2>&1
}

CAUSE="$(systeme_trop_ancien)"
if [ -n "$CAUSE" ]; then
    afficher_message "$(message_systeme "$CAUSE")"
    exit 1
fi
