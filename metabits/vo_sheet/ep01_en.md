# EP01 Rice Cooker Cutaway - Voice EN (MiniMax web, manual & gratis)

1. Buka https://www.minimax.io/audio/text-to-speech , login (poin gratis harian).
2. Model: **speech-2.8-hd** | Language (kiri bawah): **English** (jangan Detect Language).
3. Voice: **Captivating Storyteller** (opsi 1 narator utk semua bahasa: Captivating Storyteller).
4. Settings: Speed **1.0**, Pitch **0**, Volume **1**, Voice Modifier **off**.
5. Per baris: paste teks -> blok semua teks -> **+ Emotion** sesuai tabel -> Generate -> dengar ->
   Download MP3 -> ganti nama persis kolom *simpan*. Tag `<#0.4#>` = jeda (biarkan, itu tombol Pause).
6. Setelah 6 file lengkap: `python3 vo.py align --lang all` lalu render. Timeline BERSAMA: durasi shot = suara terpanjang antar bahasa; ganti klip bahasa mana pun -> jalankan align lagi (semua bahasa).

| shot | emosi | perkiraan | simpan | teks (copy-paste) |
|---|---|---|---|---|
| 1 | surprised | 6.4s | audio/en/shot_1.mp3 | How does a rice cooker know when the rice is done? <#0.4#> Banny takes a closer look. |
| 2 | calm | 7.4s | audio/en/shot_2.mp3 | Sondy measures the pot. <#0.4#> While the water boils, it stays at 100 degrees Celsius, no hotter. |
| 3 | calm | 9.7s | audio/en/shot_3.mp3 | The rice soaks up the water, and the rest turns to steam. <#0.4#> With no water left, the bottom heats past 100 degrees Celsius. |
| 4 | surprised | 7.4s | audio/en/shot_4.mp3 | Under the pot sits a ferrite magnet. <#0.4#> At about 103 degrees Celsius, it loses its magnetism. |
| 5 | happy | 6.6s | audio/en/shot_5.mp3 | The magnet lets go, a spring pushes the lever, and the switch flips from Cook to Warm. |
| 6 | happy | 3.6s | audio/en/shot_6.mp3 | No timer needed. <#0.4#> Just water and physics! |

Cek kualitas: angka dibaca jelas, tidak terpotong di akhir, emosi tidak berlebihan. Salah ucap? Generate ulang baris itu saja, timpa file-nya, jalankan align lagi.
