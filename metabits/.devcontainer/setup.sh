#!/usr/bin/env bash
# Codespaces: Blender 4.5 LTS + Xvfb + ffmpeg + font Noto (Latin & Arab) + Bob. Jalan otomatis saat codespace dibuat.
set -euo pipefail
cd "$(dirname "$0")/.."
SERIES=${BLENDER_SERIES:-4.5}
sudo apt-get update -q
sudo apt-get install -y -q xvfb ffmpeg fonts-noto-core xz-utils libxi6 libxxf86vm1 libxfixes3 libxrender1 \
  libgl1 libegl1 libxkbcommon0 libsm6 libice6 libgl1-mesa-dri
DIR=$HOME/.local/blender
if [ ! -x "$DIR/blender" ]; then
  TAR=$(curl -fsSL "https://download.blender.org/release/Blender$SERIES/" | grep -o "blender-$SERIES\.[0-9]*-linux-x64\.tar\.xz" | sort -uV | tail -1)
  echo "download $TAR"; mkdir -p "$DIR"
  curl -fL "https://download.blender.org/release/Blender$SERIES/$TAR" | tar -xJ --strip-components=1 -C "$DIR"
fi
PY=$(ls "$DIR"/*/python/bin/python3* | head -1)
"$PY" -m ensurepip -q 2>/dev/null || true
"$PY" -m pip install -q arabic-reshaper python-bidi
if ! command -v bob >/dev/null; then
  curl -fsSL https://raw.githubusercontent.com/bndrwe/bob/main/tools/install.sh | sh || {
    mkdir -p "$HOME/.local/bin"; curl -fL -o "$HOME/.local/bin/bob" \
      https://github.com/bndrwe/bob/releases/latest/download/bob-linux-x86_64 && chmod +x "$HOME/.local/bin/bob"; } \
    || echo "[setup] Bob tidak terpasang - tidak masalah, parts/rice_cooker.glb dipakai apa adanya"
fi
BOB=$(command -v bob || echo "$HOME/.local/bin/bob")
cat > .env <<EOT
export BLENDER_BIN=$DIR/blender
export BOB_BIN=$BOB
export PATH=\$HOME/.local/bin:\$PATH
EOT
pip install -q arabic-reshaper python-bidi || true
echo "SIAP. Tes: MODE=preview LANGS=id SHOT=2 ./render_all.sh"
