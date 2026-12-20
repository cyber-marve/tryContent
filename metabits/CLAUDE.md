# METABITS - konteks proyek untuk Claude (baca dulu sebelum mengubah apa pun)

Serial animasi 3D vertikal 9:16 (1080x1920, 24 fps) sains/teknologi sehari-hari, 4 bahasa: id, en, ar, de.
Pipeline: Bob (.pipe -> GLB) -> Blender 4.2+/5.x headless (bpy) -> PNG -> ffmpeg (+subtitle +voice manual).

## Aturan audio (preferensi pemilik, mutlak)
- DILARANG musik apa pun: lagu, instrumental, melodi, nada/beep bernada, jingle, bahkan "musik latar halus". Hanya narasi + SFX alami/mekanis
  (hujan, petir, angin, desis uap, air mendidih, klik) yang berasal dari `sfx.py` (noise saja). Jangan menambah resep bernada. `vo.py mock` (nada dummy) hanya untuk uji internal.
- Semua gratis: SFX sintesis lokal ffmpeg, suara via MiniMax web manual. Jangan menambahkan layanan/API berbayar.

## Struktur
- `config.py` global: palette brand, resolusi, bahasa, ROSTER karakter. Jarang diubah.
- `build_and_render.py` engine: util geometri, material, 5 karakter + drone (CHAR_BUILDERS), workshop, kamera, CLI.
- `episodes/epXX_topik.py` SATU file per episode: META, PARTS, PART_MAT, CAST, SHOT_MIN, CAMS, LINES, VO, LABELS, `direct(K)`.
  Waktu animasi SELALU relatif: `K.F(shot, 0..1)`; kamera `(t 0..1, pos, target, lens)`. Jangan pakai frame absolut.
- Durasi shot per bahasa otomatis (`config.timeline`): max(SHOT_MIN, 0.25s + durasi suara + 0.7s). Suara asli
  diukur `vo.py align` -> `audio/<lang>/durations.json`; tanpa suara dipakai perkiraan huruf/detik.
- `parts/<topik>.pipe` model Bob (Z-up, cutaway = `cut(wedge())` buang irisan 90 derajat menghadap -Y/kamera).
- `vo.py` voice MANUAL MiniMax web: `sheet` (instruksi per shot) -> user generate & simpan `audio/<lang>/shot_N.mp3` -> `align`.
- `render_all.sh` align semua bahasa + render SEKALI + mux video bersih multi-audio + m4a & SRT per bahasa (hardsub opsional BURN=1). `.devcontainer/` setup GitHub Codespaces.

## Aturan tetap (jangan dilanggar)
- LARANGAN MUTLAK: tanpa manusia, tangan, hewan, serangga, makhluk organik. Capit selalu mekanis, drone tanpa wajah.
- Palette terkunci: SLATE_BLUE #46607A, CHARCOAL #2C2F33, SIGNAL_RED #D63838, CYAN_GLOW #38D9F5, WOOD #8C6239.
- Karakter: BANNY (explorer, kepala kamera, kaca pembesar, tread, panel surya), LABBY (bola melayang, mata cyan,
  hologram), HUBBY (roda 4, layar, parabola), TINKIE (besar, tread, visor, keranjang alat, kunci pas/obeng),
  SONDY (4 kaki laba-laba mekanis, lensa + laser merah). Depan karakter = -Y. Rig: root (posisi) -> bob (idle) -> pivot.
- Edukasi > durasi: narasi jelas, informatif, mudah dicerna (anak-remaja). Sains harus benar. 1 entri per shot
  (1-2 kalimat). LINES 4 bahasa wajib sama jumlahnya. Arab: tulis suhu dengan kata (درجة مئوية), bukan °م.
- Video BERSAMA untuk semua bahasa: teks di adegan hanya angka+satuan universal (mis. 100°C, sama persis di semua bahasa) dan
  BRAND "METABITS". Indikator/label lain = IKON atau warna (`K.icon("play"|"pause", ...)`), BUKAN kata berbahasa tertentu.
  `LABELS` harus identik antar bahasa (engine meng-assert). Teks 3D berbahasa hanya boleh bila `METABITS_TIMELINE=per-lang`.
- Timeline BERSAMA (default): durasi shot = suara terpanjang antar bahasa (`config.timeline`). Setelah klip bahasa mana pun
  berubah, jalankan `vo.py align --lang all` (render_all.sh melakukannya otomatis). Keluaran akhir: `dist/<ep>/` (video bersih +
  `audio_<lang>.m4a` + `.srt`), subtitle TIDAK dibakar kecuali `BURN=1`.
- Subtitle final SELALU dari `vo.py align` (mengikuti durasi suara asli & timeline bersama). Jangan tulis SRT manual.
- Voice: tidak pakai API berbayar. Hanya MiniMax web manual (lihat vo_sheet/). Urutan wajib: align -> render.
- Font: subtitle Arab "Noto Naskh Arabic" (libass), teks 3D Arab NotoSansArabic-Bold.ttf (METABITS_FONT_AR).

## Uji wajib sebelum menyatakan selesai
1. `python3 build_and_render.py --ep <ep> --engine cycles --frames <1 frame/shot> --out /tmp/t` lalu LIHAT PNG-nya
   (komposisi, karakter tidak menutupi objek utama, teks terbaca, tidak ada lantai/langit hitam).
2. `python3 vo.py mock --lang id && python3 vo.py align --lang id` -> cek laporan slot vs suara, tidak ada peringatan.
3. `SKIP_RENDER=1 LANGS=id ./render_all.sh` -> ffprobe: durasi video = audio = frame_terakhir/24.
4. Arab: cek label 3D tersambung (butuh arabic-reshaper + python-bidi di Python Blender + METABITS_FONT_AR).

## Membuat episode baru
Salin `episodes/ep01_rice_cooker.py` -> `episodes/ep02_<topik>.py`, buat `parts/<topik>.pipe`, ubah semua blok data
dan `direct(K)`. Jalankan langkah uji di atas, lalu `python3 vo.py sheet --ep ep02_<topik>`.

## Status (v2: video bersama)
- v2: timeline bersama, label netral (ikon ▶/⏸), output YouTube multi-audio + softsub. Diuji tanpa Blender: compile, mock+align 4 bahasa,
  timeline identik antar bahasa, mux dist/ (ffprobe). BELUM diuji: render Blender/ikon 3D (jalankan Uji wajib no.1 dan lihat PNG panel indikator).
## Status lama
- EP01 rice cooker: scene, 6 shot, 4 bahasa, vo sheet selesai. Dites: still Cycles/EEVEE per shot, animatic workbench
  penuh id & ar + mock voice: onset suara vs jadwal selisih <= 30 ms, durasi video = audio, subtitle Arab tersambung.
- Berikutnya: user rekam voice manual per bahasa -> `MODE=final ./render_all.sh`.
