#!/usr/bin/env python3
"""Voice-over MANUAL (MiniMax web, gratis) -> durasi shot & subtitle mengikuti suara asli.
  python3 vo.py sheet [--ep ep01_rice_cooker]   # vo_sheet/<id>_<lang>.md: teks + voice/emosi/speed/pitch/volume
  python3 vo.py align --lang all                # audio/<lang>/shot_N.mp3 (semua bahasa) -> durations.json + vo_full.wav + SRT
  python3 vo.py mock  --lang id                 # klip nada dummy (uji pipeline tanpa MiniMax)
Urutan: sheet -> rekam di MiniMax -> align -> render (render membaca durations.json). Bahasa: id|in, en, ar, de, all."""
import os, sys, json, argparse, subprocess, importlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import config as C
import sfx

LANG_UI = {"en": "English", "id": "Indonesian", "de": "German", "ar": "Arabic"}


def ep_load(name):
    return importlib.import_module("episodes." + name)


def ff(*a):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *a], check=True)


def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]))


def sheet(ep):
    vo, n = ep.VO, len(ep.SHOT_MIN)
    os.makedirs(os.path.join(HERE, "vo_sheet"), exist_ok=True)
    for lg in C.LANGS:
        L = [f"# {ep.META['id'].upper()} {ep.META['title']} - Voice {lg.upper()} (MiniMax web, manual & gratis)", "",
             "1. Buka https://www.minimax.io/audio/text-to-speech , login (poin gratis harian).",
             f"2. Model: **{vo['model']}** | Language (kiri bawah): **{LANG_UI[lg]}** (jangan Detect Language).",
             f"3. Voice: **{vo['voice'][lg]}** (opsi 1 narator utk semua bahasa: {vo['voice']['en']}).",
             f"4. Settings: Speed **{vo['speed']}**, Pitch **{vo['pitch']}**, Volume **{vo['vol']}**, Voice Modifier **off**.",
             "5. Per baris: paste teks -> blok semua teks -> **+ Emotion** sesuai tabel -> Generate -> dengar ->",
             "   Download MP3 -> ganti nama persis kolom *simpan*. Tag `<#0.4#>` = jeda (biarkan, itu tombol Pause).",
             f"6. Setelah {n} file lengkap: `python3 vo.py align --lang all` lalu render. Timeline BERSAMA: durasi shot = suara terpanjang "
             "antar bahasa; ganti klip bahasa mana pun -> jalankan align lagi (semua bahasa).", "",
             "| shot | emosi | perkiraan | simpan | teks (copy-paste) |", "|---|---|---|---|---|"]
        for i, t in enumerate(ep.LINES[lg], 1):
            sp = C.spoken(t, lg)
            L.append(f"| {i} | {vo['emotion'][i - 1]} | {C.est(sp, lg):.1f}s | audio/{lg}/shot_{i}.mp3 | {sp} |")
        L += ["", "Cek kualitas: angka dibaca jelas, tidak terpotong di akhir, emosi tidak berlebihan. "
              "Salah ucap? Generate ulang baris itu saja, timpa file-nya, jalankan align lagi."]
        p = os.path.join(HERE, "vo_sheet", f"{ep.META['id']}_{lg}.md")
        open(p, "w", encoding="utf-8").write("\n".join(L) + "\n")
        print("->", p)


def find_clip(lg, i):
    d = os.path.join(HERE, "audio", lg)
    for n in (f"shot_{i}", f"shot_{i:02d}", f"{i}"):
        for ext in (".mp3", ".wav", ".m4a", ".ogg", ".flac"):
            if os.path.exists(os.path.join(d, n + ext)):
                return os.path.join(d, n + ext)


def clean(lg, i, src):
    """mono 44.1 kHz, buang hening depan & belakang."""
    out = os.path.join(HERE, "audio", lg, f".clean_{i}.wav")
    tr = "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.03"
    ff("-i", src, "-af", f"{tr},areverse,{tr},areverse", "-ar", "44100", "-ac", "1", out)
    return out, dur(out)


def collect(ep, lg, strict):
    """klip -> .clean_N.wav + durations.json. None bila klip belum lengkap (strict: berhenti dengan error)."""
    n = len(ep.SHOT_MIN)
    clips = [find_clip(lg, i) for i in range(1, n + 1)]
    miss = [f"audio/{lg}/shot_{i}.mp3" for i, c in enumerate(clips, 1) if not c and ep.LINES[lg][i - 1]]
    if miss:
        if strict:
            sys.exit(f"[{lg}] klip belum ada: " + ", ".join(miss))
        if any(clips):
            print(f"[{lg}] dilewati, klip belum lengkap: " + ", ".join(miss))
        return None
    cl = [clean(lg, i, c) if c else (None, 0) for i, c in enumerate(clips, 1)]
    json.dump({"lines": ep.LINES[lg], "lens": [d for _, d in cl]},
              open(os.path.join(HERE, "audio", lg, "durations.json"), "w"), ensure_ascii=False)
    return cl


def build(ep, lg, cl):
    shots = C.timeline(ep, lg)  # timeline bersama: ditentukan suara SEMUA bahasa (durations.json sudah diperbarui)
    T = shots[-1][1] / C.FPS
    ins, fl, items, rep = [], [], [], []
    for i, ((p, d), (a, b), t) in enumerate(zip(cl, shots, ep.LINES[lg]), 1):
        st = (a - 1) / C.FPS + C.LEAD
        rep.append(f"  shot {i}: {(a - 1) / C.FPS:6.2f}-{b / C.FPS:6.2f}s  suara {st:6.2f}-{st + d:6.2f}s")
        if p:
            ins += ["-i", p]
            j = len(fl)
            fl.append(f"[{j}:a]adelay={int(round(st * 1000))}:all=1[a{j}]")
            items += [(s_, e_, t_, b / C.FPS) for s_, e_, t_ in C.cues(t, st, d)]
    k = len(fl)
    fl.append("".join(f"[a{j}]" for j in range(k)) + f"amix=inputs={k}:normalize=0[vo]")
    sx = sfx.timed(ep, shots)  # SFX alami (bukan musik), netral bahasa, ikut timeline bersama
    if sx:
        fl.append("[vo]asplit=2[v1][v2]")
        for n_, (wav, t0, g) in enumerate(sx):
            ins += ["-i", wav]
            fl.append(f"[{k + n_}:a]adelay={int(round(t0 * 1000))}:all=1,volume={g}[s{n_}]")
        fl.append("".join(f"[s{n_}]" for n_ in range(len(sx))) + f"amix=inputs={len(sx)}:normalize=0[sfx]")
        fl.append("[sfx][v1]sidechaincompress=threshold=0.02:ratio=12:attack=25:release=350[sd]")  # SFX mengalah saat narasi
        fl.append("[v2][sd]amix=inputs=2:normalize=0[mix]")
    else:
        fl.append("[vo]anull[mix]")
    fl.append(f"[mix]loudnorm=I=-16:TP=-1.5:LRA=11,aresample=44100,asetpts=N/SR/TB,apad,atrim=end={T:.3f}[out]")
    out = os.path.join(HERE, "audio", lg, "vo_full.wav")
    ff(*ins, "-filter_complex", ";".join(fl), "-map", "[out]", "-ac", "1", "-t", f"{T:.3f}", out)
    # cue terakhir tiap shot ditahan sampai ~akhir shot agar sempat dibaca
    sub = [(s_, (min(e_ + .5, end - .05) if j + 1 == len(items) or items[j + 1][3] != end else e_), t_)
           for j, (s_, e_, t_, end) in enumerate(items)]
    os.makedirs(C.SUB_DIR, exist_ok=True)
    srt = os.path.join(C.SUB_DIR, f"{ep.META['id']}_{lg}.srt")
    open(srt, "w", encoding="utf-8").write(C.srt(sub))
    json.dump({"shots": shots, "total": T}, open(os.path.join(HERE, "audio", lg, "timing.json"), "w"))
    print(f"[{lg}] total {T:.2f}s ({shots[-1][1]} frame)\n" + "\n".join(rep))
    print(f"[{lg}] OK -> {out} ({dur(out):.2f}s) + {srt}")


def align(ep, langs):
    """ukur klip SEMUA bahasa dulu (timeline bersama bergantung pada semuanya), lalu susun audio+SRT tiap bahasa yang lengkap."""
    got = {lg: collect(ep, lg, strict=(len(langs) == 1 and lg in langs)) for lg in C.LANGS}
    for lg, cl in got.items():
        if cl:
            build(ep, lg, cl)


def mock(ep, lg):
    os.makedirs(os.path.join(HERE, "audio", lg), exist_ok=True)
    for i, t in enumerate(ep.LINES[lg], 1):
        d = C.est(C.spoken(t, lg), lg) * (1 + .1 * (i % 2))
        ff("-f", "lavfi", "-i", "anullsrc=r=32000:cl=mono:d=0.3", "-f", "lavfi", "-i", f"sine=f={300 + 60 * i}:d={d:.2f}:r=32000",
           "-f", "lavfi", "-i", "anullsrc=r=32000:cl=mono:d=0.4", "-filter_complex",
           "[1]volume=0.4[s];[0][s][2]concat=n=3:v=0:a=1", os.path.join(HERE, "audio", lg, f"shot_{i}.mp3"))
    print(f"[{lg}] mock -> audio/{lg}/shot_*.mp3")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["sheet", "align", "mock"])
    ap.add_argument("--ep", default=os.environ.get("EP", "ep01_rice_cooker"))
    ap.add_argument("--lang", default="all")
    a = ap.parse_args()
    ep = ep_load(a.ep)
    if a.cmd == "sheet":
        sheet(ep)
    else:
        langs = C.LANGS if a.lang == "all" else [{"in": "id"}.get(a.lang, a.lang)]
        if a.cmd == "align":
            align(ep, langs)
        else:
            for lg in langs:
                mock(ep, lg)
