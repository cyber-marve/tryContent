#!/usr/bin/env bash
# Satu VIDEO BERSIH (tanpa subtitle) + trek audio & SRT per bahasa -> siap YouTube (Languages -> Dub / Subtitles).
# Pakai : MODE=preview|final EP=ep01_rice_cooker ./render_all.sh
# Hasil : dist/<ep>/<ep>_<mode>_clean.mp4   (semua trek audio; bahasa default jadi trek pertama)
#         dist/<ep>/audio_<lang>.m4a        (file dub per bahasa, panjang = video)
#         dist/<ep>/<ep>_<lang>.srt         (softsub per bahasa, timeline sama dengan video)
# Opsi  : LANGS="en id ar de"  DEFAULT_LANG=en  BURN=1 (tambah mp4 hardsub per bahasa utk TikTok/Reels/Shorts tanpa dub)
#         ENGINE=eevee|cycles|workbench SCALE=50  SKIP_RENDER=1 (hanya mux ulang)  SHOT=all|1..6  OUT=out  BLENDER_BIN=...
#         METABITS_TIMELINE=per-lang  (mode lama: video + durasi terpisah per bahasa)
set -euo pipefail
cd "$(dirname "$0")"
[ -f .env ] && . ./.env
MODE=${MODE:-preview}; OUT=${OUT:-out}; LANGS=${LANGS:-"en id ar de"}; EP=${EP:-ep01_rice_cooker}
ENGINE=${ENGINE:-eevee}; SHOT=${SHOT:-all}; BLENDER=${BLENDER_BIN:-blender}
DEFAULT_LANG=${DEFAULT_LANG:-en}; BURN=${BURN:-0}; TL=${METABITS_TIMELINE:-shared}
export BLENDER_BIN=$BLENDER METABITS_TIMELINE=$TL DEFAULT_LANG
RUN=""; if [ -z "${DISPLAY:-}" ] && command -v xvfb-run >/dev/null; then RUN=1; fi   # EEVEE headless butuh Xvfb
FONT_LATIN=${FONT_LATIN:-Noto Sans}; FONT_AR_NAME=${FONT_AR_NAME:-Noto Naskh Arabic}
: "${METABITS_FONT_AR:=$(fc-match -f '%{file}' 'Noto Sans Arabic:bold' 2>/dev/null || true)}"; export METABITS_FONT_AR
: "${METABITS_FONT:=$(fc-match -f '%{file}' 'Noto Sans:bold' 2>/dev/null || true)}"; export METABITS_FONT
EPID=$(python3 -c "import sys;sys.path.insert(0,'.');import importlib;print(importlib.import_module('episodes.$EP').META['id'])")
iso() { python3 -c "import config as C;print(C.ISO['$1'])"; }
lname() { python3 -c "import config as C;print(C.NAME['$1'])"; }

python3 build_and_render.py --srt --ep "$EP" >/dev/null           # SRT draf (perkiraan) untuk bahasa yang belum ada suara
# Suara: ukur & selaraskan SEMUA bahasa sekaligus (timeline bersama bergantung pada suara semua bahasa). WAJIB sebelum render.
if ls audio/*/shot_1.* >/dev/null 2>&1; then python3 vo.py align --ep "$EP" --lang all; fi

render() {  # $1 = bahasa yang dipakai engine (di mode bersama label netral & timeline sama untuk semua bahasa)
  local ARGS=(--ep "$EP" --mode "$MODE" --shot "$SHOT" --out "$OUT" --lang "$1" --engine "$ENGINE" --scale "${SCALE:-100}")
  if ! command -v "$BLENDER" >/dev/null && python3 -c "import bpy" 2>/dev/null; then python3 build_and_render.py "${ARGS[@]}"
  elif [ -n "$RUN" ]; then xvfb-run -a -s "-screen 0 1920x1080x24" "$BLENDER" -b -P build_and_render.py -- "${ARGS[@]}"
  else "$BLENDER" -b -P build_and_render.py -- "${ARGS[@]}"; fi
}
if [ "${SKIP_RENDER:-0}" != 1 ]; then
  if [ "$TL" = shared ]; then render "$DEFAULT_LANG"; else for l in $LANGS; do render "$l"; done; fi
fi

ORDER="$DEFAULT_LANG"; for l in $LANGS; do if [ "$l" != "$DEFAULT_LANG" ]; then ORDER="$ORDER $l"; fi; done
DIST=dist/$EPID; mkdir -p "$DIST"
for lang in $ORDER; do   # file dub + softsub per bahasa
  [ -f "audio/$lang/vo_full.wav" ] && ffmpeg -y -loglevel error -i "audio/$lang/vo_full.wav" -c:a aac -b:a 192k "$DIST/audio_${lang}.m4a"
  [ -f "subtitles/${EPID}_${lang}.srt" ] && cp "subtitles/${EPID}_${lang}.srt" "$DIST/${EPID}_${lang}.srt"
done

enc() { echo -c:v libx264 -crf 18 -preset veryfast -pix_fmt yuv420p -r 24 -movflags +faststart; }
mux() {  # $1=folder frame  $2=nama file  $3...=bahasa (urut trek audio)
  local fd=$1 name=$2; shift 2
  local FR=("$fd"/shot_*/f_*.png); local N=${#FR[@]} AIN=() AMAP=() META=() j=0
  for lang in "$@"; do
    [ -f "audio/$lang/vo_full.wav" ] || continue
    AIN+=(-i "audio/$lang/vo_full.wav"); AMAP+=(-map "$((j + 1)):a")
    META+=(-metadata:s:a:$j "language=$(iso "$lang")" -metadata:s:a:$j "title=$(lname "$lang")" -disposition:a:$j "$([ $j = 0 ] && echo default || echo 0)")
    j=$((j + 1))
  done
  ffmpeg -y -loglevel error -framerate 24 -pattern_type glob -i "$fd/shot_*/f_*.png" ${AIN[@]+"${AIN[@]}"} -map 0:v ${AMAP[@]+"${AMAP[@]}"} \
    ${META[@]+"${META[@]}"} -frames:v "$N" $(enc) -c:a aac -b:a 192k -shortest "$name"
  echo "OK -> $name ($N frame, $j trek audio)"
}
burn() {  # $1=folder frame  $2=bahasa : hardsub 1 bahasa (utk platform tanpa trek audio/subtitle ganda)
  local fd=$1 lang=$2 FR=("$1"/shot_*/f_*.png); local N=${#FR[@]}
  local W H; W=$(ffprobe -v error -select_streams v:0 -show_entries stream=width -of csv=p=0 "${FR[0]}")
  H=$(ffprobe -v error -select_streams v:0 -show_entries stream=height -of csv=p=0 "${FR[0]}")
  local FONT=$FONT_LATIN; [ "$lang" = ar ] && FONT=$FONT_AR_NAME
  local FS=$((W * 9 / 200)) MV=$((H * 14 / 100)) ML=$((W / 14))
  local VF="subtitles=subtitles/${EPID}_${lang}.srt:original_size=${W}x${H}"
  [ -n "${FONTS_DIR:-}" ] && VF="$VF:fontsdir=$FONTS_DIR"
  VF="$VF:force_style='FontName=${FONT},FontSize=${FS},Bold=1,PrimaryColour=&H00FFFFFF,OutlineColour=&H00202020,BackColour=&H80000000,BorderStyle=1,Outline=3,Shadow=1,Alignment=2,MarginV=${MV},MarginL=${ML},MarginR=${ML},WrapStyle=0'"
  local AUD=(); [ -f "audio/$lang/vo_full.wav" ] && AUD=(-i "audio/$lang/vo_full.wav" -map 0:v -map 1:a -c:a aac -b:a 192k -shortest)
  ffmpeg -y -loglevel error -framerate 24 -pattern_type glob -i "$fd/shot_*/f_*.png" ${AUD[@]+"${AUD[@]}"} -vf "$VF" -frames:v "$N" $(enc) \
    "$DIST/${EPID}_${lang}_${MODE}_hardsub.mp4"
  echo "OK -> $DIST/${EPID}_${lang}_${MODE}_hardsub.mp4"
}

if [ "$TL" = shared ]; then
  mux "$OUT/$DEFAULT_LANG" "$DIST/${EPID}_${MODE}_clean.mp4" $ORDER
  if [ "$BURN" = 1 ]; then for l in $ORDER; do burn "$OUT/$DEFAULT_LANG" "$l"; done; fi
else
  for l in $LANGS; do
    mux "$OUT/$l" "$DIST/${EPID}_${l}_${MODE}_clean.mp4" "$l"
    if [ "$BURN" = 1 ]; then burn "$OUT/$l" "$l"; fi
  done
fi
echo "Upload YouTube: video bersih -> Studio > Languages: tambah bahasa, Subtitles: unggah dist/$EPID/*.srt, Dub: unggah audio_<lang>.m4a"
