#!/usr/bin/env python3
"""SFX ALAMI (tanpa musik, tanpa nada/melodi) - disintesis lokal dengan ffmpeg: gratis, tanpa unduhan, bebas lisensi.
Semua resep murni NOISE yang difilter (desis, gelembung, klik, hujan, guntur, angin). Tidak ada osilator bernada.
Di episode: SFX = [(nama, (shot, t_mulai), (shot, t_selesai) | None, gain), ...]  (None = sekali bunyi, mis. klik)
Uji dengar sendiri: python3 sfx.py boil 6   -> audio/sfx/boil_6.0.wav"""
import os, sys, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import config as C

DIR = os.path.join(HERE, "audio", "sfx")


def _env(d, fi=.6, fo=1.0):
    fi, fo = min(fi, d / 3), min(fo, d / 3)
    return f"afade=t=in:d={fi:.2f},afade=t=out:st={d - fo:.2f}:d={fo:.2f}"


N = "r=44100"
RECIPES = {  # d = durasi detik -> filtergraph ffmpeg berakhir di [out]
    "boil": lambda d: f"anoisesrc=d={d:.2f}:c=pink:{N}:a=.5:seed=11,highpass=f=180,lowpass=f=1500,"
                      f"tremolo=f=11:d=.9,tremolo=f=4.7:d=.6,volume=2,{_env(d)}[out]",
    "steam": lambda d: f"anoisesrc=d={d:.2f}:c=white:{N}:a=.35:seed=23,highpass=f=3000,lowpass=f=10000,"
                       f"tremolo=f=.7:d=.25,{_env(d, 1.2, 1.5)}[out]",
    "clack": lambda d: f"anoisesrc=d=0.25:c=white:{N}:a=.8:seed=5,highpass=f=900,lowpass=f=7000,"
                       f"afade=t=out:st=0:d=0.08:curve=exp[a];anoisesrc=d=0.25:c=brown:{N}:a=.9:seed=6,lowpass=f=260,"
                       f"afade=t=out:st=0:d=0.18:curve=exp[b];[a][b]amix=inputs=2:normalize=0[out]",
    "rain": lambda d: f"anoisesrc=d={d:.2f}:c=pink:{N}:a=.5:seed=31,highpass=f=1000,lowpass=f=9000,volume=1.4,{_env(d, 1.5, 2)}[out]",
    "thunder": lambda d: f"anoisesrc=d={d:.2f}:c=brown:{N}:a=.9:seed=41,lowpass=f=300,tremolo=f=2.5:d=.7,volume=0.8,{_env(d, .3, d * .7)}[out]",
    "wind": lambda d: f"anoisesrc=d={d:.2f}:c=pink:{N}:a=.5:seed=51,highpass=f=200,lowpass=f=900,tremolo=f=.3:d=.5,volume=1.6,{_env(d, 1.5, 1.5)}[out]",
}
ONESHOT = {"clack": .25}


def make(name, d):
    assert name in RECIPES, f"SFX '{name}' tidak ada. Tersedia: {', '.join(RECIPES)} (hanya suara alami, DILARANG musik/nada)"
    d = ONESHOT.get(name, max(round(d, 1), .5))
    os.makedirs(DIR, exist_ok=True)
    p = os.path.join(DIR, f"{name}_{d}.wav")
    if not os.path.exists(p):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-filter_complex", RECIPES[name](d), "-map", "[out]",
                        "-ac", "1", "-ar", "44100", p], check=True)
    return p, d


def at(shots, shot, t):
    a, b = shots[shot - 1]
    return (round(a + t * (b - a)) - 1) / C.FPS


def timed(ep, shots):
    """[(wav, detik_mulai, gain)] mengikuti timeline (bersama) -> sinkron dengan animasi di semua bahasa."""
    if os.environ.get("NO_SFX") == "1":
        return []
    out = []
    for name, a, b, g in getattr(ep, "SFX", []):
        t0 = at(shots, *a)
        t1 = at(shots, *b) if b else t0 + ONESHOT.get(name, 1)
        p, _ = make(name, t1 - t0)
        out.append((p, t0, g))
    return out


if __name__ == "__main__":
    print(make(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 4)[0])
