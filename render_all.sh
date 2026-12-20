#!/usr/bin/env bash
# Pakai: MODE=preview|final LANGS="en id ar de" OUT=out ./render_all.sh
# Env opsional: BLENDER_BIN, BOB_BIN, METABITS_FONT_AR (.ttf untuk teks Arab di adegan),
#   ENGINE=eevee|cycles, FONT_LATIN (default Arial), FONT_AR_NAME (default "Noto Sans Arabic"), FONTS_DIR, SKIP_RENDER=1, GEN_VO=1 (buat voice via MiniMax API, butuh MINIMAX_API_KEY + MINIMAX_VOICE_ID_<LANG>)
set -euo pipefail
MODE=${MODE:-preview}; OUT=${OUT:-out}; LANGS=${LANGS:-"en id ar de"}
BLENDER=${BLENDER_BIN:-blender}; ENGINE=${ENGINE:-eevee}
# tanpa layar (Codespaces): pakai Xvfb agar EEVEE punya konteks OpenGL
if [ -z "${DISPLAY:-}" ] && command -v xvfb-run >/dev/null; then BLENDER="xvfb-run -a $BLENDER"; fi
FONT_LATIN=${FONT_LATIN:-Arial}; FONT_AR_NAME=${FONT_AR_NAME:-Noto Sans Arabic}
for lang in $LANGS; do
  if [ "${SKIP_RENDER:-0}" != 1 ]; then
    $BLENDER -b -P build_and_render.py -- --mode "$MODE" --shot all --out "$OUT" --lang "$lang" --engine "$ENGINE"
  fi
  [ "${GEN_VO:-0}" = 1 ] && python3 gen_voice.py --lang "$lang"
  first=$(ls "$OUT/$lang"/shot_01/f_*.png | head -1)
  W=$(ffprobe -v error -select_streams v:0 -show_entries stream=width  -of csv=p=0 "$first")
  H=$(ffprobe -v error -select_streams v:0 -show_entries stream=height -of csv=p=0 "$first")
  FONT=$FONT_LATIN; [ "$lang" = ar ] && FONT=$FONT_AR_NAME
  FS=$((W/20)); MV=$((W*28/100)); ML=$((W/18))
  VF="subtitles=subtitles/ep01_${lang}.srt:original_size=${W}x${H}"
  [ -n "${FONTS_DIR:-}" ] && VF="$VF:fontsdir=$FONTS_DIR"
  VF="$VF:force_style='FontName=${FONT},FontSize=${FS},PrimaryColour=&H00FFFFFF,OutlineColour=&H00222222,Outline=3,Alignment=2,MarginV=${MV},MarginL=${ML},MarginR=${ML}'"
  AUD=()
  [ -f "audio/$lang/vo_full.wav" ] && AUD=(-i "audio/$lang/vo_full.wav" -c:a aac -shortest)
  ffmpeg -y -framerate 24 -pattern_type glob -i "$OUT/$lang/shot_*/f_*.png" \
    ${AUD[@]+"${AUD[@]}"} -vf "$VF" -r 24 -c:v libx264 -pix_fmt yuv420p \
    "metabits_ep01_${lang}_${MODE}_sub.mp4"
done
