"""METABITS framework - konfigurasi global (brand, render, bahasa, roster karakter).
Episode baru = 1 file di episodes/ (lihat episodes/ep01_rice_cooker.py). File ini jarang diubah."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
BOB = os.environ.get("BOB_BIN", "bob")
PARTS_DIR = os.path.join(HERE, "parts")
SUB_DIR = os.path.join(HERE, "subtitles")

# ---------- render ----------
FPS = 24
RES = {"preview": (540, 960), "final": (1080, 1920)}
SAMPLES = {"eevee": {"preview": 16, "final": 64}, "cycles": {"preview": 32, "final": 128}}

# ---------- brand (kunci warna, jangan diubah per episode) ----------
PAL = {"SLATE_BLUE": "#46607A", "CHARCOAL": "#2C2F33", "SIGNAL_RED": "#D63838",
       "CYAN_GLOW": "#38D9F5", "WOOD": "#8C6239"}
BRAND = "METABITS"

# ---------- bahasa ----------
LANGS = ["en", "id", "de", "ar"]
RTL = {"ar"}
ISO = {"en": "eng", "id": "ind", "de": "deu", "ar": "ara"}          # tag bahasa trek audio
NAME = {"en": "English", "id": "Bahasa Indonesia", "de": "Deutsch", "ar": "العربية"}
# TIMELINE BERSAMA (default): satu video bersih untuk semua bahasa; tiap shot sepanjang suara TERPANJANG di antara
# semua bahasa. Audio per bahasa & SRT menempel di video yang sama (YouTube: Languages -> Dub / Subtitles).
# METABITS_TIMELINE=per-lang -> mode lama: durasi & video terpisah per bahasa.
SHARED = os.environ.get("METABITS_TIMELINE", "shared") != "per-lang"
DEFAULT_LANG = os.environ.get("DEFAULT_LANG", "en")
# font teks 3D di adegan; Arab wajib font ber-glyph Arab (.ttf), mis. NotoSansArabic-Bold.ttf
FONT_LATIN = os.environ.get("METABITS_FONT", "")
FONT_AR = os.environ.get("METABITS_FONT_AR", "")

# ---------- roster karakter (builder di build_and_render.py: CHAR_BUILDERS) ----------
# role dipakai untuk penulisan naskah; idle = amplitudo naik-turun (unit), float = melayang
ROSTER = {
    "banny":  {"role": "Explorer (kamera + kaca pembesar, observasi)", "idle": .02},
    "labby":  {"role": "Analyst (hologram data, penjelasan sains)", "idle": .08, "float": .55},
    "hubby":  {"role": "Tech Hub (sinyal, layar, koneksi)", "idle": .02},
    "tinkie": {"role": "Maker (kunci pas, obeng, bongkar-pasang)", "idle": .015},
    "sondy":  {"role": "Measurer (laser, ukur suhu/jarak)", "idle": .02},
}

# LARANGAN MUTLAK semua episode: tanpa manusia, tangan, hewan, serangga, makhluk organik.
# Semua aktor = robot METABITS / drone mini tanpa wajah; gripper selalu capit mekanis.


def lin(c):
    return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4


def rgb(h, a=1.0):
    h = h.lstrip("#")
    return tuple(lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (a,)

# ---------- timeline otomatis (durasi shot mengikuti narasi) ----------
import json, re
LEAD, HOLD = .25, .7          # jeda sebelum suara mulai, jeda setelah suara (biar sempat dicerna)
CPS = {"en": 13, "id": 13.5, "de": 12.5, "ar": 11}  # perkiraan huruf/detik voice storytelling @speed 1
UNIT = {"en": " degrees Celsius", "id": " derajat Celsius", "de": " Grad Celsius", "ar": " درجة مئوية"}


def spoken(text, lang, pause=.4):
    """teks untuk TTS: angka+°C dibaca benar, jeda <#x#> antar kalimat (gaya bercerita)."""
    t = re.sub(r"(\d+)\s*°\s*[CcمM]", lambda m: m.group(1) + UNIT[lang], text)
    t = re.sub(r"\s*[—–]\s*", ", ", t)
    return re.sub(r"([.?!؟])\s+(?=\S)", rf"\1 <#{pause}#> ", t).strip()


def est(text, lang):
    t = re.sub(r"<#[\d.]+#>", "", text)
    return len(t) / CPS[lang] + sum(float(x) for x in re.findall(r"<#([\d.]+)#>", text))


def speech_lens(ep, lang):
    """durasi suara per shot: hasil ukur klip asli (audio/<lang>/durations.json dari vo.py align) atau perkiraan."""
    p = os.path.join(HERE, "audio", lang, "durations.json")
    if os.path.exists(p):
        d = json.load(open(p))
        if d.get("lines") == ep.LINES[lang]:
            return d["lens"]
    return [est(spoken(t, lang), lang) if t else 0 for t in ep.LINES[lang]]


def timeline(ep, lang):
    """[(frame_awal, frame_akhir)] per shot: max(SHOT_MIN, LEAD + suara + HOLD); suara = terpanjang antar bahasa bila SHARED."""
    shots, f = [], 1
    langs = LANGS if SHARED else [lang]
    per_shot = [max(c) for c in zip(*[speech_lens(ep, lg) for lg in langs])]  # bersama: ambil bahasa terpanjang
    for mn, d in zip(ep.SHOT_MIN, per_shot):
        n = round(max(mn, LEAD + d + HOLD) * FPS)
        shots.append((f, f + n - 1))
        f += n
    return shots


def cues(text, st, d):
    """pecah 1 baris narasi jadi cue per kalimat, waktu proporsional jumlah huruf."""
    parts = [p for p in re.split(r"(?<=[.?!؟])\s+", text.strip()) if p]
    tot, out, t = sum(len(p) for p in parts), [], st
    for p in parts:
        dd = d * len(p) / tot
        out.append((t, t + dd, p))
        t += dd
    return out


def srt(items):
    def tc(x):
        ms = int(round(x * 1000))
        return "%02d:%02d:%02d,%03d" % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)
    return "\n".join(f"{i}\n{tc(a)} --> {tc(b)}\n{t}\n" for i, (a, b, t) in enumerate(items, 1))
