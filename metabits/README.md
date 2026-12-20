# METABITS - framework animasi edukasi 9:16 (id / en / ar / de)

## 0. Cara pakai dari nol (semua gratis)
1. Buat repo GitHub kosong (Private) -> tombol Code > Codespaces > "New with options" > pilih mesin **4-core** > Create.
2. Di Codespace: seret `metabits_framework_v2.zip` ke panel Explorer, lalu terminal: `unzip metabits_framework_v2.zip && cd metabits && bash .devcontainer/setup.sh && source .env`.
3. Suara (MiniMax web, gratis): `python3 vo.py sheet`, buka `vo_sheet/ep01_<lang>.md`, rekam 6 klip per bahasa, simpan `audio/<lang>/shot_1.mp3 ... shot_6.mp3` (unggah lewat Explorer).
   Belum punya suara? uji alurnya dulu: `python3 vo.py mock --lang all` (nada dummy, HANYA untuk uji, jangan dipublikasikan).
4. Animatic cepat: `ENGINE=workbench SCALE=50 ./render_all.sh`. Lalu `MODE=preview ./render_all.sh`. Puas? `MODE=final ./render_all.sh`.
5. Ambil hasil di `dist/ep01/` (klik kanan > Download), unggah ke YouTube (lihat 2b). Simpan kerja: `git add -A && git commit -m ep01 && git push`.
Hemat kuota gratis Codespaces (~120 core-jam/bulan; mesin 4-core = ~30 jam): render `SHOT=3` dulu untuk cek 1 shot, `final` cukup sekali di akhir,
dan **Stop Codespace** (menu Codespaces) saat tidak dipakai.

## 1. Setup GitHub Codespaces (sekali)
Push folder ini ke repo GitHub -> **Code > Codespaces > Create** (pilih mesin 4-core+).
`.devcontainer/setup.sh` otomatis memasang Blender 4.5 LTS, Xvfb, ffmpeg, font Noto (Latin+Arab), Bob.
Lalu di terminal: `source .env`

## 2. Alur kerja per episode
```bash
python3 vo.py sheet                                  # 1) instruksi suara -> vo_sheet/ep01_<lang>.md
# 2) buka sheet, rekam tiap baris di MiniMax web, simpan audio/<lang>/shot_1.mp3 ... shot_6.mp3 (4 bahasa)
python3 vo.py mock --lang all                        # (uji tanpa suara asli: nada dummy semua bahasa)
ENGINE=workbench SCALE=50 ./render_all.sh            # 3) animatic cepat: cek gerak & sinkron
MODE=preview ./render_all.sh                         # 4) preview EEVEE 540x960
MODE=final ./render_all.sh                           # 5) final 1080x1920 -> dist/ep01/ (lihat bagian YouTube)
```
- TIMELINE BERSAMA: durasi tiap shot = suara TERPANJANG di antara semua bahasa (+ jeda). Satu video bersih untuk semua bahasa;
  audio & SRT tiap bahasa mengikuti timeline itu. Ganti/rekam ulang klip bahasa mana pun -> `render_all.sh` menyelaraskan ulang semua.
- Label di adegan netral lintas bahasa (angka °C + ikon: ▶ = memasak, ⏸ = menahan hangat). Tidak ada kata berbahasa tertentu di video.
- Mode lama (video terpisah per bahasa): `METABITS_TIMELINE=per-lang LANGS="id en" ./render_all.sh`.
- Belum rekam suara? Video tetap jadi (durasi dari perkiraan), tanpa audio.
- Uji tanpa MiniMax: `python3 vo.py mock --lang id` (nada dummy).
- Cek 1 frame cepat: `python3 build_and_render.py --engine cycles --frames 100,300 --out /tmp/t` (atau via blender -b -P).
- Buka adegan di Blender GUI: `blender -b -P build_and_render.py -- --save ep01.blend`.
- Codespaces tanpa GPU: EEVEE lewat Xvfb (software). Kalau lambat/crash: `ENGINE=cycles`.

## 2b. Unggah ke YouTube (satu video, banyak bahasa)
`render_all.sh` menghasilkan `dist/<ep>/`: `<ep>_<mode>_clean.mp4` (tanpa subtitle; berisi semua trek audio, bahasa default pertama),
`audio_<lang>.m4a` (file dub), `<ep>_<lang>.srt` (softsub). Di YouTube Studio: unggah video bersih -> **Subtitles** (unggah .srt
tiap bahasa) -> **Dub**/Languages (unggah `audio_<lang>.m4a`; panjangnya sama persis dengan video). `BURN=1` menambah mp4 hardsub
per bahasa untuk TikTok/Reels yang tak mendukung trek ganda. Bahasa default trek: `DEFAULT_LANG=en`.

## 2c. SFX (alami saja, TANPA musik)
Efek suara disintesis lokal dari noise (`sfx.py`: boil, steam, clack, rain, thunder, wind) - gratis, tanpa lisensi, tanpa musik/nada.
Di episode: `SFX = [("boil", (2, .20), (3, .45), .55), ...]` = (nama, (shot, t) mulai, (shot, t) selesai atau None, gain). SFX otomatis
menyatu ke audio tiap bahasa (turun volume saat narasi bicara) dan mengikuti timeline. Matikan: `NO_SFX=1 ./render_all.sh`.
Uji dengar satu efek: `python3 sfx.py thunder 6` -> `audio/sfx/thunder_6.0.wav`. Gain terlalu keras/pelan? ubah angka terakhir di `SFX`.

## 3. Episode baru
Salin `episodes/ep01_rice_cooker.py` -> `episodes/ep02_<topik>.py`, buat `parts/<topik>.pipe`, ubah data + `direct(K)`.
Jalankan dengan `EP=ep02_<topik> ./render_all.sh`. Aturan & konteks lengkap: `CLAUDE.md`.

## 4. Lanjut di akun Claude lain
Paling akurat: buka repo ini di Codespaces, jalankan Claude Code di terminal (dia otomatis membaca `CLAUDE.md`), lalu ketik:
> Baca CLAUDE.md dan README.md. Lanjutkan proyek METABITS: <tugas, mis. "buat ep02 tentang kulkas, 6 shot, 4 bahasa">.
> Ikuti aturan tetap dan jalankan semua "Uji wajib" sebelum bilang selesai.

Kalau pakai claude.ai biasa: upload zip proyek + gambar referensi karakter, lalu kirim prompt yang sama.
