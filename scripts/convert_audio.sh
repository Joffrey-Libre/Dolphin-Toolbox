#!/bin/bash
# Traitement audio avec ffmpeg, avec une barre de progression réelle.
# Usage : convert_audio.sh convert fichier1 [...]    conversion (MP3, OGG, WAV, FLAC)
#         convert_audio.sh normalize fichier1 [...]  volume normalisé (loudnorm, -16 LUFS)
#         convert_audio.sh merge fichier1 fichier2 [...]  fusion en un seul MP3
# Journal : /tmp/audio-convert-PID.log
action="$1"
shift

if [ -z "$action" ]; then
    kdialog --error "Aucune action spécifiée."
    exit 1
fi

# Nom unique par exécution (PID) - évite que deux conversions
# lancées en parallèle n'écrivent dans le même fichier de log.
LOG_FILE="/tmp/audio-convert-$$.log"

QDBUS_CMD=""
for candidate in qdbus6 qdbus-qt6 qdbus; do
    if command -v "$candidate" &> /dev/null; then
        QDBUS_CMD="$candidate"
        break
    fi
done

time_to_seconds() {
    awk -F: -v t="$1" 'BEGIN { split(t, a, ":"); print (a[1]*3600)+(a[2]*60)+a[3] }'
}

run_ffmpeg_with_progress() {
    local window_title="$1"
    local message="$2"
    local duration="$3"

    DBUS_REF=$(kdialog --title "$window_title" --progressbar "$message" 100)
    DBUS_SERVICE=$(echo "$DBUS_REF" | cut -d' ' -f1)
    DBUS_PATH=$(echo "$DBUS_REF" | cut -d' ' -f2)

    PROGRESS_FILE="/tmp/ffmpeg-audio-progress-$$.txt"
    rm -f "$PROGRESS_FILE"

    "${FFMPEG_CMD[@]}" -progress "$PROGRESS_FILE" -nostats &>> "$LOG_FILE" &
    FFMPEG_PID=$!

    while kill -0 "$FFMPEG_PID" 2>/dev/null; do
        if [ -f "$PROGRESS_FILE" ] && [ -n "$duration" ]; then
            CURRENT=$(grep -a "^out_time=" "$PROGRESS_FILE" | tail -1 | cut -d= -f2)
            if [ -n "$CURRENT" ] && [ "$CURRENT" != "N/A" ]; then
                CURRENT_SEC=$(time_to_seconds "$CURRENT")
                PERCENT=$(awk -v c="$CURRENT_SEC" -v d="$duration" 'BEGIN { p=(c/d)*100; if (p>99) p=99; if (p<0) p=0; printf "%d", p }')
                if [ -n "$QDBUS_CMD" ]; then
                    "$QDBUS_CMD" "$DBUS_SERVICE" "$DBUS_PATH" Set "" value "$PERCENT" &> /dev/null || true
                fi
            fi
        fi
        sleep 1
    done

    wait "$FFMPEG_PID"
    rm -f "$PROGRESS_FILE"

    if [ -n "$QDBUS_CMD" ]; then
        "$QDBUS_CMD" "$DBUS_SERVICE" "$DBUS_PATH" Set "" value 100 &> /dev/null || true
        "$QDBUS_CMD" "$DBUS_SERVICE" "$DBUS_PATH" close &> /dev/null || true
    fi
}

case "$action" in

    convert)
        FORMAT_CHOICE=$(kdialog --title "Convertir l'audio" --radiolist \
            "Choisissez le format et la qualité :" \
            mp3_128 "MP3 128 kbps (léger)" off \
            mp3_192 "MP3 192 kbps (bonne qualité)" on \
            mp3_320 "MP3 320 kbps (qualité maximale MP3)" off \
            ogg_normal "OGG Vorbis - qualité normale" off \
            ogg_haute "OGG Vorbis - haute qualité" off \
            wav "WAV (brut, non compressé)" off \
            flac "FLAC (sans perte)" off)

        if [ -z "$FORMAT_CHOICE" ]; then
            exit 0
        fi

        case "$FORMAT_CHOICE" in
            mp3_128) EXT="mp3"; CODEC_ARGS=(-c:a libmp3lame -b:a 128k); LABEL="MP3 128 kbps" ;;
            mp3_192) EXT="mp3"; CODEC_ARGS=(-c:a libmp3lame -b:a 192k); LABEL="MP3 192 kbps" ;;
            mp3_320) EXT="mp3"; CODEC_ARGS=(-c:a libmp3lame -b:a 320k); LABEL="MP3 320 kbps" ;;
            ogg_normal) EXT="ogg"; CODEC_ARGS=(-c:a libvorbis -q:a 4); LABEL="OGG qualité normale" ;;
            ogg_haute) EXT="ogg"; CODEC_ARGS=(-c:a libvorbis -q:a 8); LABEL="OGG haute qualité" ;;
            wav) EXT="wav"; CODEC_ARGS=(-c:a pcm_s16le); LABEL="WAV" ;;
            flac) EXT="flac"; CODEC_ARGS=(-c:a flac); LABEL="FLAC" ;;
        esac

        for file in "$@"; do
            if [ -f "$file" ]; then
                base="${file%.*}"
                output="${base}.${EXT}"

                DURATION=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$file" 2>/dev/null)
                FFMPEG_CMD=(ffmpeg -y -i "$file" "${CODEC_ARGS[@]}" "$output")

                run_ffmpeg_with_progress "Conversion audio - $LABEL" "$(basename "$file")" "$DURATION"

                if [ ! -f "$output" ]; then
                    kdialog --error "Échec de la conversion de $(basename "$file").\nDétail : $LOG_FILE"
                fi
            fi
        done
        ;;

    normalize)
        for file in "$@"; do
            if [ -f "$file" ]; then
                base="${file%.*}"
                ext="${file##*.}"
                output="${base}-normalise.${ext}"

                DURATION=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$file" 2>/dev/null)
                FFMPEG_CMD=(ffmpeg -y -i "$file" -af loudnorm=I=-16:TP=-1.5:LRA=11 "$output")

                run_ffmpeg_with_progress "Normalisation du volume" "Analyse en cours, patientez...\n$(basename "$file")" "$DURATION"

                if [ ! -f "$output" ]; then
                    kdialog --error "Échec de la normalisation de $(basename "$file").\nDétail : $LOG_FILE"
                fi
            fi
        done
        ;;

    merge)
        if [ "$#" -lt 2 ]; then
            kdialog --error "Sélectionne au moins 2 fichiers audio à fusionner."
            exit 1
        fi

        OUTPUT=$(kdialog --getsavefilename "$(dirname "$1")/fusion.mp3" "*.mp3" --title "Enregistrer la fusion audio")
        if [ -z "$OUTPUT" ]; then
            exit 0
        fi

        INPUT_ARGS=()
        FILTER_INPUTS=""
        TOTAL_DURATION=0
        i=0
        for file in "$@"; do
            INPUT_ARGS+=(-i "$file")
            FILTER_INPUTS+="[${i}:a]"
            D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$file" 2>/dev/null)
            TOTAL_DURATION=$(awk -v t="$TOTAL_DURATION" -v d="$D" 'BEGIN { print t + d }')
            i=$((i + 1))
        done

        FILTER="${FILTER_INPUTS}concat=n=${i}:v=0:a=1[out]"
        FFMPEG_CMD=(ffmpeg -y "${INPUT_ARGS[@]}" -filter_complex "$FILTER" -map "[out]" -c:a libmp3lame -b:a 192k "$OUTPUT")

        run_ffmpeg_with_progress "Fusion audio" "$i fichiers en cours de fusion..." "$TOTAL_DURATION"

        if [ -f "$OUTPUT" ]; then
            kdialog --title "Fusion terminée" --passivepopup "Fichier créé :\n$OUTPUT" 5
        else
            kdialog --error "Échec de la fusion.\nDétail : $LOG_FILE"
        fi
        ;;

    *)
        kdialog --error "Action inconnue : $action"
        exit 1
        ;;
esac
