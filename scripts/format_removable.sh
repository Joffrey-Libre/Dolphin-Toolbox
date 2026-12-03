#!/bin/bash
# Formate rapidement un périphérique amovible (clé USB, disque externe USB,
# carte SD - via lecteur externe USB ou lecteur intégré), même sans système
# de fichiers reconnu (périphérique corrompu).
# Détection au niveau matériel (lsblk), donc indépendant du montage.
#
# L'interface de sélection (avertissement, périphérique, libellé, système
# de fichiers) est une fenêtre Python/Qt unique (format_dialog.py), tandis
# que ce script gère l'exécution réelle avec les droits administrateur.

set -e

SCRIPT_DIR="$(dirname "$0")"
DIALOG="$SCRIPT_DIR/format_dialog.py"

QDBUS_CMD=""
for candidate in qdbus6 qdbus-qt6 qdbus; do
    if command -v "$candidate" &> /dev/null; then
        QDBUS_CMD="$candidate"
        break
    fi
done

update_progress_percent() {
    if [ -n "$QDBUS_CMD" ]; then
        "$QDBUS_CMD" "$DBUS_SERVICE" "$DBUS_PATH" Set "" value "$1" &> /dev/null || true
    fi
}

update_progress_text() {
    if [ -n "$QDBUS_CMD" ]; then
        "$QDBUS_CMD" "$DBUS_SERVICE" "$DBUS_PATH" setLabelText "$1" &> /dev/null || true
    fi
}

# ============================================================
# Étape 1 - Détection des disques amovibles (au niveau matériel)
# ============================================================
DEVICE_ARGS=()
i=0

while IFS= read -r line; do
    NAME=$(grep -oP 'NAME="\K[^"]*' <<< "$line")
    SIZE=$(grep -oP 'SIZE="\K[^"]*' <<< "$line")
    MODEL=$(grep -oP 'MODEL="\K[^"]*' <<< "$line")
    TRAN=$(grep -oP 'TRAN="\K[^"]*' <<< "$line")

    if [ "$TRAN" == "usb" ] || [ "$TRAN" == "mmc" ]; then
        [ -z "$MODEL" ] && MODEL="Périphérique amovible"
        DEVICE_ARGS+=("/dev/$NAME|$SIZE|$MODEL")
        i=$((i + 1))
    fi
done < <(lsblk -d -n -P -o NAME,SIZE,MODEL,TRAN)

if [ "$i" -eq 0 ]; then
    kdialog --error "Aucun périphérique amovible détecté.\n\nVérifiez qu'il est bien branché/inséré, puis réessayez."
    exit 1
fi

# ============================================================
# Étape 2 - Fenêtre unique de sélection (Python/Qt)
# ============================================================
set +e
DIALOG_ERR=$(mktemp "${XDG_RUNTIME_DIR:-/tmp}/format-dialog-error.XXXXXX")
DIALOG_OUTPUT=$(python3 "$DIALOG" "${DEVICE_ARGS[@]}" 2>"$DIALOG_ERR")
DIALOG_EXIT=$?
set -e

if [ "$DIALOG_EXIT" -eq 2 ]; then
    kdialog --error "Cette fonctionnalité nécessite le paquet python3-pyqt6.\n\nRelancez install.sh (il installe ce qui manque).\n\nDétail : $DIALOG_ERR"
    exit 1
elif [ "$DIALOG_EXIT" -ne 0 ] || [ -z "$DIALOG_OUTPUT" ]; then
    exit 0
fi

DEVICE=$(echo "$DIALOG_OUTPUT" | grep "^DEVICE=" | cut -d'=' -f2-)
FS_CHOICE=$(echo "$DIALOG_OUTPUT" | grep "^FS=" | cut -d'=' -f2-)
VOLUME_LABEL=$(echo "$DIALOG_OUTPUT" | grep "^LABEL=" | cut -d'=' -f2-)
ORIGINAL_SIZE=$(echo "$DIALOG_OUTPUT" | grep "^SIZE=" | cut -d'=' -f2-)
ORIGINAL_MODEL=$(echo "$DIALOG_OUTPUT" | grep "^MODEL=" | cut -d'=' -f2-)

if [ -z "$DEVICE" ] || [ -z "$FS_CHOICE" ]; then
    kdialog --error "Erreur inattendue : sélection incomplète."
    exit 1
fi

[ -z "$VOLUME_LABEL" ] && VOLUME_LABEL="USB"

# FAT32/exFAT limitent les étiquettes à 11 caractères, en majuscules
VOLUME_LABEL_FAT="${VOLUME_LABEL^^}"
VOLUME_LABEL_FAT="${VOLUME_LABEL_FAT:0:11}"

# ============================================================
# Étape 3 - Mot de passe administrateur
# ============================================================
# sudo si l'utilisateur y a droit, sinon « su » (mot de passe de root : cas de Mageia)
SU_HELPER="$SCRIPT_DIR/su_run.py"
ROOT_MODE=""
# Méthode préférée : autorisation demandée par le SYSTÈME (pkexec / polkit), ce script ne voit jamais le mot de passe.
ROOT_SESSION_DIR="$SCRIPT_DIR"
[ -f "$ROOT_SESSION_DIR/root_session.sh" ] && . "$ROOT_SESSION_DIR/root_session.sh"
if type root_pkexec_possible >/dev/null 2>&1 && root_pkexec_possible; then
    kdialog --passivepopup "Le système va vous demander votre mot de passe pour formater $DEVICE." 5 &>/dev/null &
    root_pkexec_start; _rc=$?
    if [ $_rc = 0 ]; then
        ROOT_MODE=pkexec
    elif [ $_rc = 1 ]; then
        kdialog --msgbox "Formatage rapide annulé (autorisation refusée ou fermée)."
        exit 0
    fi        # 2 : pas de fenêtre d'autorisation du système, on retombe sur la saisie du mot de passe
fi
if [ -r /etc/os-release ] && grep -qiE '^ID=("?)mageia' /etc/os-release; then
    PW_NAME="root"; ORDER="su sudo"
else
    PW_NAME="administrateur"; ORDER="sudo su"
fi
if [ "$ROOT_MODE" != pkexec ]; then
SUDO_PASS=$(kdialog --password "Mot de passe $PW_NAME requis pour formater $DEVICE :")
if [ -z "$SUDO_PASS" ]; then
    kdialog --msgbox "Formatage rapide annulé (aucun mot de passe saisi)."
    exit 0
fi

for m in $ORDER; do
    if [ "$m" = sudo ]; then
        echo "$SUDO_PASS" | sudo -S -v &> /dev/null && { ROOT_MODE=sudo; break; }
    else
        [ -f "$SU_HELPER" ] && echo "$SUDO_PASS" | python3 "$SU_HELPER" true &> /dev/null && { ROOT_MODE=su; break; }
    fi
done
if [ -z "$ROOT_MODE" ]; then
    kdialog --error "Mot de passe incorrect (ou aucun droit d'administration). Formatage rapide annulé."
    exit 1
fi
fi

trap 'unset SUDO_PASS; type root_pkexec_stop >/dev/null 2>&1 && root_pkexec_stop' EXIT

run_sudo() {
    if [ "$ROOT_MODE" = pkexec ]; then
        root_pkexec_run "$@"
    elif [ "$ROOT_MODE" = su ]; then
        echo "$SUDO_PASS" | python3 "$SU_HELPER" "$@"
    else
        echo "$SUDO_PASS" | sudo -S "$@"
    fi
}

# ============================================================
# Étape 4 - Formatage (avec fenêtre de progression)
# ============================================================
LOG=$(mktemp /tmp/format-usb-XXXXXX.log)

DBUS_REF=$(kdialog --title "Formatage rapide en cours" --progressbar "Formatage rapide de $DEVICE en cours...\nMerci de patienter, ne débranche pas le périphérique." 100)
DBUS_SERVICE=$(echo "$DBUS_REF" | cut -d' ' -f1)
DBUS_PATH=$(echo "$DBUS_REF" | cut -d' ' -f2)

(
    set +e

    update_progress_text "Vérification finale du périphérique..."
    update_progress_percent 10
    # Revalide que le périphérique correspond toujours exactement à
    # ce qui a été présenté et confirmé - au cas, rare mais possible,
    # où le périphérique d'origine aurait été débranché entre la
    # confirmation et maintenant, et qu'un autre appareil ait entre
    # temps récupéré le même /dev/sdX.
    CURRENT_SIZE=$(lsblk -d -n -o SIZE "$DEVICE" 2>/dev/null)
    CURRENT_MODEL=$(lsblk -d -n -o MODEL "$DEVICE" 2>/dev/null | sed 's/[[:space:]]*$//')
    if [ "$CURRENT_SIZE" != "$ORIGINAL_SIZE" ] || { [ -n "$ORIGINAL_MODEL" ] && [ "$ORIGINAL_MODEL" != "Périphérique amovible" ] && [ "$CURRENT_MODEL" != "$ORIGINAL_MODEL" ]; }; then
        echo "=== ÉCHEC DE LA REVALIDATION - formatage annulé par sécurité ===" >> "$LOG"
        echo "Attendu : $ORIGINAL_SIZE / $ORIGINAL_MODEL" >> "$LOG"
        echo "Obtenu  : $CURRENT_SIZE / $CURRENT_MODEL" >> "$LOG"
        echo "1" > "$LOG.exitcode"
        touch "$LOG.done"
        exit 1
    fi

    update_progress_text "Démontage des partitions existantes..."
    update_progress_percent 15
    # Démonte toutes les partitions existantes du périphérique
    for part in $(lsblk -ln -o NAME "$DEVICE" | tail -n +2); do
        run_sudo umount "/dev/$part" &>> "$LOG"
    done

    update_progress_text "Suppression des anciennes signatures..."
    update_progress_percent 20
    echo "=== Suppression des anciennes signatures ===" >> "$LOG"
    run_sudo wipefs -a "$DEVICE" &>> "$LOG"

    update_progress_text "Création de la table de partitions..."
    update_progress_percent 25
    echo "=== Création de la table de partitions ===" >> "$LOG"
    run_sudo parted -s "$DEVICE" mklabel msdos &>> "$LOG"
    run_sudo parted -s "$DEVICE" mkpart primary 0% 100% &>> "$LOG"

    sleep 2
    run_sudo partprobe "$DEVICE" &>> "$LOG"
    sleep 1

    PARTITION="${DEVICE}1"
    if [ ! -b "$PARTITION" ]; then
        PARTITION="${DEVICE}p1"
    fi

    # Sécurité : KDE peut remonter automatiquement la partition
    # fraîchement créée avant qu'on ait eu le temps de la formater.
    run_sudo umount "$PARTITION" &>> "$LOG"
    sleep 1

    update_progress_percent 35
    echo "=== Création du système de fichiers ($FS_CHOICE) sur $PARTITION ===" >> "$LOG"
    MKFS_EXIT=1
    case "$FS_CHOICE" in
        fat32)
            update_progress_text "Création du système de fichiers FAT32..."
            run_sudo mkfs.vfat -F 32 -n "$VOLUME_LABEL_FAT" "$PARTITION" &>> "$LOG"
            MKFS_EXIT=$?
            ;;
        exfat)
            update_progress_text "Création du système de fichiers exFAT..."
            run_sudo mkfs.exfat -n "$VOLUME_LABEL_FAT" "$PARTITION" &>> "$LOG"
            MKFS_EXIT=$?
            ;;
        ext4)
            update_progress_text "Création du système de fichiers ext4 (peut prendre du temps)..."
            # -E root_owner=UID:GID donne la main à l'utilisateur courant
            # (pas root) sur le dossier racine dès la création - sinon
            # ext4, contrairement à FAT32/exFAT/NTFS, applique de vraies
            # permissions Unix et seul root peut y écrire après coup.
            run_sudo mkfs.ext4 -L "$VOLUME_LABEL" -E root_owner="$(id -u):$(id -g)" "$PARTITION" &>> "$LOG"
            MKFS_EXIT=$?
            ;;
        ntfs)
            update_progress_text "Création du système de fichiers NTFS..."
            run_sudo mkfs.ntfs -f -L "$VOLUME_LABEL" "$PARTITION" &>> "$LOG"
            MKFS_EXIT=$?
            ;;
    esac

    echo "$MKFS_EXIT" > "$LOG.exitcode"
    touch "$LOG.done"
) &
WORK_PID=$!

while kill -0 "$WORK_PID" 2>/dev/null; do
    sleep 0.4
done
wait "$WORK_PID"

update_progress_percent 100
if [ -n "$QDBUS_CMD" ]; then
    "$QDBUS_CMD" "$DBUS_SERVICE" "$DBUS_PATH" close &> /dev/null || true
fi

# ============================================================
# Étape 5 - Rapport final
# ============================================================
EXIT_CODE=$(cat "$LOG.exitcode" 2>/dev/null || echo "1")

if [ -f "$LOG.done" ] && [ "$EXIT_CODE" -eq 0 ]; then
    kdialog --title "Formatage rapide terminé" --msgbox \
"Le formatage rapide de $DEVICE s'est déroulé avec succès.

Système de fichiers : ${FS_CHOICE^^}
Le périphérique est prêt à être utilisé.

Vous pouvez le débrancher et le rebrancher pour qu'il apparaisse
correctement dans Dolphin."
else
    kdialog --title "Échec du formatage rapide" --msgbox \
"Le formatage rapide de $DEVICE a échoué.

Consultez le journal détaillé pour comprendre l'erreur :
$LOG"
fi

rm -f "$LOG.exitcode" "$LOG.done"
