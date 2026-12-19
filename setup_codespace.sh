#!/usr/bin/env bash
# Setup Codespaces (Ubuntu): Blender 4.2 LTS, ffmpeg, font Arab, Xvfb, paket Arab untuk Python Blender.
# Pakai: bash setup_codespace.sh   (Bob dibangun terpisah, lihat README Bob)
set -euo pipefail
BLENDER_VER=${BLENDER_VER:-4.2.3}; BL_MAJOR=${BLENDER_VER%.*}
sudo apt-get update
sudo apt-get install -y ffmpeg xvfb xz-utils curl fonts-noto-core fonts-dejavu-core \
  libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libsm6 libgl1 libegl1 libgl1-mesa-dri
if [ ! -x /opt/blender/blender ]; then
  curl -L "https://download.blender.org/release/Blender${BL_MAJOR}/blender-${BLENDER_VER}-linux-x64.tar.xz" -o /tmp/blender.tar.xz
  sudo mkdir -p /opt/blender && sudo tar -xf /tmp/blender.tar.xz -C /opt/blender --strip-components=1
fi
sudo ln -sf /opt/blender/blender /usr/local/bin/blender
PY=$(find /opt/blender -path '*python/bin/python3*' -type f | head -1)
sudo "$PY" -m ensurepip || true
sudo "$PY" -m pip install arabic-reshaper python-bidi
blender -b --version | head -1
ffmpeg -version | head -1
fc-list | grep -qi "Noto Sans Arabic" && echo "font Arab OK" || echo "font Arab TIDAK ada"
echo 'export METABITS_FONT_AR=$(fc-list | grep -i "NotoSansArabic-Regular" | head -1 | cut -d: -f1)' >> ~/.bashrc
echo "Selesai. Buka terminal baru, lalu: MODE=preview LANGS=en ./render_all.sh"
