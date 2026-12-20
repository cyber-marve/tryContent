# EP01 Rice Cooker Cutaway - Voice ID (MiniMax web, manual & gratis)

1. Buka https://www.minimax.io/audio/text-to-speech , login (poin gratis harian).
2. Model: **speech-2.8-hd** | Language (kiri bawah): **Indonesian** (jangan Detect Language).
3. Voice: **Caring Man** (opsi 1 narator utk semua bahasa: Captivating Storyteller).
4. Settings: Speed **1.0**, Pitch **0**, Volume **1**, Voice Modifier **off**.
5. Per baris: paste teks -> blok semua teks -> **+ Emotion** sesuai tabel -> Generate -> dengar ->
   Download MP3 -> ganti nama persis kolom *simpan*. Tag `<#0.4#>` = jeda (biarkan, itu tombol Pause).
6. Setelah 6 file lengkap: `python3 vo.py align --lang all` lalu render. Timeline BERSAMA: durasi shot = suara terpanjang antar bahasa; ganti klip bahasa mana pun -> jalankan align lagi (semua bahasa).

| shot | emosi | perkiraan | simpan | teks (copy-paste) |
|---|---|---|---|---|
| 1 | surprised | 6.2s | audio/id/shot_1.mp3 | Bagaimana rice cooker tahu nasinya sudah matang? <#0.4#> Banny mengintip lebih dekat. |
| 2 | calm | 8.0s | audio/id/shot_2.mp3 | Sondy mengukur suhu panci. <#0.4#> Selama air mendidih, suhunya tertahan di 100 derajat Celsius, tidak lebih. |
| 3 | calm | 8.3s | audio/id/shot_3.mp3 | Beras menyerap air, dan sisanya menguap. <#0.4#> Saat air habis, dasar panci memanas melewati 100 derajat Celsius. |
| 4 | surprised | 7.7s | audio/id/shot_4.mp3 | Di bawah panci ada magnet ferit. <#0.4#> Sekitar 103 derajat Celsius, magnet ini kehilangan daya tariknya. |
| 5 | happy | 5.8s | audio/id/shot_5.mp3 | Magnet terlepas, pegas mendorong tuas, dan saklar pindah dari Masak ke Hangat. |
| 6 | happy | 3.0s | audio/id/shot_6.mp3 | Tanpa timer. <#0.4#> Cukup air dan fisika! |

Cek kualitas: angka dibaca jelas, tidak terpotong di akhir, emosi tidak berlebihan. Salah ucap? Generate ulang baris itu saja, timpa file-nya, jalankan align lagi.
