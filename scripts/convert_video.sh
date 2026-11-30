#!/bin/bash
# Traitement vidéo avec ffmpeg, avec une barre de progression réelle.
# Usage : convert_video.sh ACTION fichier1 [fichier2 ...]
#   ACTION = mp4 | webm | mkv_h265 | compress | extract_audio
# Le résultat est créé à côté de l'original (journal : /tmp/video-convert-PID.log).
action="$1"
shift

if [ -z "$action" ]; then
    kdialog --error "Aucune action spécifiée."
    exit 1
fi

# Nom unique par exécution (PID) - évite que deux conversions
# lancées en parallèle n'écrivent dans le même fichier de log.
LOG_FILE="/tmp/video-convert-$$.log"

QDBUS_CMD=""
for candidate in qdbus6 qdbus-qt6 qdbus; do
    if command -v "$candidate" &> /dev/null; then
        QDBUS_CMD="$candidate"
        break
    fi
done

FORMAT_CHOICE=""
if [ "$action" == "extract_audio" ]; then
    FORMAT_CHOICE=$(kdialog --title "Extraire l'audio" --radiolist \
        "Choisissez le format et la qualité :" \
        mp3_128 "MP3 128 kbps (léger)" off \
        mp3_192 "MP3 192 kbps (bonne qualité)" on \
        mp3_320 "MP3 320 kbps (qualité maximale MP3)" off \
        flac "FLAC (sans perte, fichier plus lourd)" off)

    if [ -z "$FORMAT_CHOICE" ]; then
        exit 0
    fi
fi

time_to_seconds() {
    awk -F: -v t="$1" 'BEGIN { split(t, a, ":"); print (a[1]*3600)+(a[2]*60)+a[3] }'
}

for file in "$@"; do
    if [ -f "$file" ]; then
        base="${file%.*}"
        output=""
        CODEC_ARGS=()

        case "$action" in
            mp4)
                output="${base}.mp4"
                CODEC_ARGS=(-c:v libx264 -crf 23 -preset medium -c:a aac)
                LABEL="Conversion vidéo - MP4"
                ;;
            webm)
                output="${base}.webm"
                CODEC_ARGS=(-c:v libvpx-vp9 -crf 30 -b:v 0 -deadline good -cpu-used 4 -row-mt 1 -c:a libopus)
                LABEL="Conversion vidéo - WEBM"
                ;;
            mkv_h265)
                output="${base}-h265.mkv"
                CODEC_ARGS=(-c:v libx265 -crf 26 -preset medium -c:a aac)
                LABEL="Conversion vidéo - MKV (H.265)"
                ;;
            extract_audio)
                case "$FORMAT_CHOICE" in
                    mp3_128) output="${base}.mp3"; CODEC_ARGS=(-vn -c:a libmp3lame -b:a 128k); LABEL="Extraction audio - MP3 128 kbps" ;;
                    mp3_192) output="${base}.mp3"; CODEC_ARGS=(-vn -c:a libmp3lame -b:a 192k); LABEL="Extraction audio - MP3 192 kbps" ;;
                    mp3_320) output="${base}.mp3"; CODEC_ARGS=(-vn -c:a libmp3lame -b:a 320k); LABEL="Extraction audio - MP3 320 kbps" ;;
                    flac)    output="${base}.flac"; CODEC_ARGS=(-vn -c:a flac); LABEL="Extraction audio - FLAC" ;;
                esac
                ;;
            compress)
                output="${base}-compresse.mp4"
                CODEC_ARGS=(-c:v libx264 -crf 28 -preset fast -c:a aac -b:a 128k)
                LABEL="Compression vidéo"
                ;;
            *)
                kdialog --error "Action inconnue : $action"
                continue
                ;;
        esac

        DURATION=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$file" 2>/dev/null)

        DBUS_REF=$(kdialog --title "$LABEL" --progressbar "$(basename "$file")\nCela peut prendre plusieurs minutes." 100)
        DBUS_SERVICE=$(echo "$DBUS_REF" | cut -d' ' -f1)
        DBUS_PATH=$(echo "$DBUS_REF" | cut -d' ' -f2)

        PROGRESS_FILE="/tmp/ffmpeg-progress-$$.txt"
        rm -f "$PROGRESS_FILE"

        ffmpeg -y -i "$file" "${CODEC_ARGS[@]}" -progress "$PROGRESS_FILE" -nostats "$output" &>> "$LOG_FILE" &
        FFMPEG_PID=$!

        while kill -0 "$FFMPEG_PID" 2>/dev/null; do
            if [ -f "$PROGRESS_FILE" ] && [ -n "$DURATION" ]; then
                CURRENT=$(grep -a "^out_time=" "$PROGRESS_FILE" | tail -1 | cut -d= -f2)
                if [ -n "$CURRENT" ] && [ "$CURRENT" != "N/A" ]; then
                    CURRENT_SEC=$(time_to_seconds "$CURRENT")
                    PERCENT=$(awk -v c="$CURRENT_SEC" -v d="$DURATION" 'BEGIN { p=(c/d)*100; if (p>99) p=99; if (p<0) p=0; printf "%d", p }')
                    if [ -n "$QDBUS_CMD" ]; then
                        "$QDBUS_CMD" "$DBUS_SERVICE" "$DBUS_PATH" Set "" value "$PERCENT" &> /dev/null || true
                    fi
                fi
            fi
            sleep 1
        done

        wait "$FFMPEG_PID"
        FFMPEG_EXIT=$?
        rm -f "$PROGRESS_FILE"

        if [ -n "$QDBUS_CMD" ]; then
            "$QDBUS_CMD" "$DBUS_SERVICE" "$DBUS_PATH" Set "" value 100 &> /dev/null || true
            "$QDBUS_CMD" "$DBUS_SERVICE" "$DBUS_PATH" close &> /dev/null || true
        fi

        if [ "$FFMPEG_EXIT" -ne 0 ] || [ ! -f "$output" ]; then
            kdialog --error "Échec du traitement de $(basename "$file").\nDétail : $LOG_FILE"
        fi
    fi
done
