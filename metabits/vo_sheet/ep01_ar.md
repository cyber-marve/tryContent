# EP01 Rice Cooker Cutaway - Voice AR (MiniMax web, manual & gratis)

1. Buka https://www.minimax.io/audio/text-to-speech , login (poin gratis harian).
2. Model: **speech-2.8-hd** | Language (kiri bawah): **Arabic** (jangan Detect Language).
3. Voice: **Friendly Guy** (opsi 1 narator utk semua bahasa: Captivating Storyteller).
4. Settings: Speed **1.0**, Pitch **0**, Volume **1**, Voice Modifier **off**.
5. Per baris: paste teks -> blok semua teks -> **+ Emotion** sesuai tabel -> Generate -> dengar ->
   Download MP3 -> ganti nama persis kolom *simpan*. Tag `<#0.4#>` = jeda (biarkan, itu tombol Pause).
6. Setelah 6 file lengkap: `python3 vo.py align --lang all` lalu render. Timeline BERSAMA: durasi shot = suara terpanjang antar bahasa; ganti klip bahasa mana pun -> jalankan align lagi (semua bahasa).

| shot | emosi | perkiraan | simpan | teks (copy-paste) |
|---|---|---|---|---|
| 1 | surprised | 5.3s | audio/ar/shot_1.mp3 | كيف يعرف طباخ الأرز أن الأرز قد نضج؟ <#0.4#> باني يقترب ليرى. |
| 2 | calm | 7.4s | audio/ar/shot_2.mp3 | سوندي يقيس حرارة القدر. <#0.4#> ما دام الماء يغلي، تبقى عند 100 درجة مئوية ولا تزيد. |
| 3 | calm | 7.7s | audio/ar/shot_3.mp3 | يمتص الأرز الماء ويتبخر الباقي. <#0.4#> وحين ينفد الماء، يسخن القاع فوق 100 درجة مئوية. |
| 4 | surprised | 7.3s | audio/ar/shot_4.mp3 | تحت القدر مغناطيس من الفريت. <#0.4#> عند نحو 103 درجات مئوية يفقد قوته المغناطيسية. |
| 5 | happy | 6.4s | audio/ar/shot_5.mp3 | يُفلت المغناطيس، فيدفع النابض الذراع، وينتقل المفتاح من طهي إلى تدفئة. |
| 6 | happy | 3.3s | audio/ar/shot_6.mp3 | لا حاجة لمؤقت. <#0.4#> فقط ماء وفيزياء! |

Cek kualitas: angka dibaca jelas, tidak terpotong di akhir, emosi tidak berlebihan. Salah ucap? Generate ulang baris itu saja, timpa file-nya, jalankan align lagi.
