# EP01 Rice Cooker Cutaway - Voice DE (MiniMax web, manual & gratis)

1. Buka https://www.minimax.io/audio/text-to-speech , login (poin gratis harian).
2. Model: **speech-2.8-hd** | Language (kiri bawah): **German** (jangan Detect Language).
3. Voice: **Friendly Man** (opsi 1 narator utk semua bahasa: Captivating Storyteller).
4. Settings: Speed **1.0**, Pitch **0**, Volume **1**, Voice Modifier **off**.
5. Per baris: paste teks -> blok semua teks -> **+ Emotion** sesuai tabel -> Generate -> dengar ->
   Download MP3 -> ganti nama persis kolom *simpan*. Tag `<#0.4#>` = jeda (biarkan, itu tombol Pause).
6. Setelah 6 file lengkap: `python3 vo.py align --lang all` lalu render. Timeline BERSAMA: durasi shot = suara terpanjang antar bahasa; ganti klip bahasa mana pun -> jalankan align lagi (semua bahasa).

| shot | emosi | perkiraan | simpan | teks (copy-paste) |
|---|---|---|---|---|
| 1 | surprised | 6.7s | audio/de/shot_1.mp3 | Woher weiß ein Reiskocher, wann der Reis fertig ist? <#0.4#> Banny schaut genauer hin. |
| 2 | calm | 7.9s | audio/de/shot_2.mp3 | Sondy misst den Topf. <#0.4#> Solange das Wasser kocht, bleibt er bei 100 Grad Celsius, nicht heißer. |
| 3 | calm | 9.3s | audio/de/shot_3.mp3 | Der Reis saugt Wasser auf, der Rest verdampft. <#0.4#> Ist das Wasser weg, wird der Boden heißer als 100 Grad Celsius. |
| 4 | surprised | 8.2s | audio/de/shot_4.mp3 | Unter dem Topf sitzt ein Ferritmagnet. <#0.4#> Bei etwa 103 Grad Celsius verliert er seinen Magnetismus. |
| 5 | happy | 7.7s | audio/de/shot_5.mp3 | Der Magnet lässt los, eine Feder drückt den Hebel, und der Schalter springt von Kochen auf Warm. |
| 6 | happy | 3.7s | audio/de/shot_6.mp3 | Kein Timer nötig. <#0.4#> Nur Wasser und Physik! |

Cek kualitas: angka dibaca jelas, tidak terpotong di akhir, emosi tidak berlebihan. Salah ucap? Generate ulang baris itu saja, timpa file-nya, jalankan align lagi.
