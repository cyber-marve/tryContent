"""EP01 - RICE COOKER CUTAWAY. Template episode: salin -> epXX_topik.py, ubah blok data + direct().
Waktu animasi RELATIF per shot: F(shot, 0..1). Durasi shot otomatis mengikuti narasi tiap bahasa (config.timeline)."""
import math

META = {"id": "ep01", "title": "Rice Cooker Cutaway", "pipe": "rice_cooker.pipe", "fstop": 6.0}

# part dari .pipe -> fallback primitif tanpa Bob: (kind, dims, loc, cutaway?)
PARTS = {
    "base_housing": ("cyl", {"r": 1.8, "d": 2.4}, (0, 0, 1.2), True),
    "lid": ("cyl", {"r": 1.84, "d": .4}, (0, 0, 2.65), True),
    "vent": ("cyl", {"r": .16, "d": .14}, (.5, .9, 2.92), False),
    "pot_inner": ("cyl", {"r": 1.45, "d": 1.3}, (0, 0, 1.65), True),
    "pot_glow": ("cyl", {"r": 1.4, "d": .06}, (0, 0, 1.03), True),
    "water": ("cyl", {"r": 1.385, "d": .8}, (0, 0, 1.46), True),
    "heating_plate": ("cyl", {"r": 1.2, "d": .1}, (0, 0, .93), True),
    "magnet_ring": ("cyl", {"r": .32, "d": .18}, (0, 0, .9), False),
    "coil_spring": ("cyl", {"r": .22, "d": .6}, (0, 0, .49), False),
    "lever": ("box", {"sc": (1.9, .12, .1)}, (.9, 0, .22), False),
}
PART_MAT = {"base_housing": "slate", "lid": "slate", "vent": "char", "pot_inner": "steel", "pot_glow": "glow",
            "water": "water", "heating_plate": "plate", "magnet_ring": "magnet", "coil_spring": "steel", "lever": "red"}
PIVOT = {}  # default "axis" (alas, sumbu cooker). "bottom"/"center" = pusat bbox

# karakter: (x, y), yaw derajat ATAU (tx, ty) titik yang dihadap (depan karakter = -Y)
CAST = {"banny": ((-2.9, -1.1), (0, -2.2)), "sondy": ((-1.9, -2.9), (0, -1.2)), "labby": ((2.7, .7), (0, -3.5)),
        "tinkie": ((2.9, -1.7), (0, -2.0)), "hubby": ((2.5, 1.9), (0, -3))}
HOLO_AT = ((.95, -2.6, 1.0), -12)  # hologram Labby di shot 4 (posisi dunia, yaw)

SHOT_MIN = [3, 4, 4, 4, 4, 3]  # detik minimum per shot; diperpanjang otomatis bila narasi lebih panjang
SHOTS = None                  # diisi engine dari config.timeline(ep, lang)
# per shot: [(t 0..1 dalam shot, posisi kamera, target, lensa mm), ...] (linear)
CAMS = [
    [(0, (-5.4, -4.9, 2.3), (-1.3, -.6, 1.4), 30), (1, (-4.7, -4.3, 2.1), (-1.2, -.5, 1.35), 34)],
    [(0, (-.9, -7.8, 2.6), (-.5, -.4, 1.35), 30), (1, (-.5, -6.6, 2.3), (-.3, -.3, 1.35), 34)],
    [(0, (1.6, -7.6, 3.4), (.6, -.3, 1.9), 28), (1, (1.3, -6.6, 3.1), (.7, -.3, 1.8), 32)],
    [(0, (.6, -5.8, 1.0), (.25, -.3, .85), 26), (1, (.5, -5.2, .95), (.25, -.3, .8), 28)],
    [(0, (2.4, -5.6, 1.5), (.75, -.3, 1.0), 26), (1, (2.6, -5.0, 1.7), (.9, -.35, 1.2), 28)],
    [(0, (0, -8.6, 2.9), (0, -.3, 1.4), 26), (1, (0, -10.4, 3.4), (0, -.3, 1.5), 26)],
]

# narasi: 1 entri per shot (boleh 2 kalimat; subtitle dipecah per kalimat). Sains harus benar.
LINES = {
    "en": ["How does a rice cooker know when the rice is done? Banny takes a closer look.",
           "Sondy measures the pot. While the water boils, it stays at 100°C, no hotter.",
           "The rice soaks up the water, and the rest turns to steam. With no water left, the bottom heats past 100°C.",
           "Under the pot sits a ferrite magnet. At about 103°C, it loses its magnetism.",
           "The magnet lets go, a spring pushes the lever, and the switch flips from Cook to Warm.",
           "No timer needed. Just water and physics!"],
    "id": ["Bagaimana rice cooker tahu nasinya sudah matang? Banny mengintip lebih dekat.",
           "Sondy mengukur suhu panci. Selama air mendidih, suhunya tertahan di 100°C, tidak lebih.",
           "Beras menyerap air, dan sisanya menguap. Saat air habis, dasar panci memanas melewati 100°C.",
           "Di bawah panci ada magnet ferit. Sekitar 103°C, magnet ini kehilangan daya tariknya.",
           "Magnet terlepas, pegas mendorong tuas, dan saklar pindah dari Masak ke Hangat.",
           "Tanpa timer. Cukup air dan fisika!"],
    "de": ["Woher weiß ein Reiskocher, wann der Reis fertig ist? Banny schaut genauer hin.",
           "Sondy misst den Topf. Solange das Wasser kocht, bleibt er bei 100 °C, nicht heißer.",
           "Der Reis saugt Wasser auf, der Rest verdampft. Ist das Wasser weg, wird der Boden heißer als 100 °C.",
           "Unter dem Topf sitzt ein Ferritmagnet. Bei etwa 103 °C verliert er seinen Magnetismus.",
           "Der Magnet lässt los, eine Feder drückt den Hebel, und der Schalter springt von Kochen auf Warm.",
           "Kein Timer nötig. Nur Wasser und Physik!"],
    "ar": ["كيف يعرف طباخ الأرز أن الأرز قد نضج؟ باني يقترب ليرى.",
           "سوندي يقيس حرارة القدر. ما دام الماء يغلي، تبقى عند 100 درجة مئوية ولا تزيد.",
           "يمتص الأرز الماء ويتبخر الباقي. وحين ينفد الماء، يسخن القاع فوق 100 درجة مئوية.",
           "تحت القدر مغناطيس من الفريت. عند نحو 103 درجات مئوية يفقد قوته المغناطيسية.",
           "يُفلت المغناطيس، فيدفع النابض الذراع، وينتقل المفتاح من طهي إلى تدفئة.",
           "لا حاجة لمؤقت. فقط ماء وفيزياء!"],
}
# setelan suara MiniMax (manual web). emosi per shot; voice per bahasa (nama di menu Voice)
VO = {"model": "speech-2.8-hd", "speed": 1.0, "pitch": 0, "vol": 1,
      "emotion": ["surprised", "calm", "calm", "surprised", "happy", "happy"],
      "voice": {"en": "Captivating Storyteller", "id": "Caring Man", "de": "Friendly Man", "ar": "Friendly Guy"}}
# label di adegan HARUS identik antar bahasa (satu video bersama): hanya angka + satuan universal. Indikator Cook/Warm = ikon.
_L = {"t100": "100°C", "t103": "103°C"}
LABELS = {lg: dict(_L) for lg in ("en", "id", "de", "ar")}


# SFX alami saja (lihat sfx.py; DILARANG musik/nada). (nama, (shot, t) mulai, (shot, t) selesai | None, gain)
SFX = [("boil", (2, .20), (3, .45), .55),      # air mendidih: gelembung muncul s/d air habis
       ("steam", (2, .88), (4, .70), .50),     # desis uap dari vent
       ("clack", (5, .33), None, .60)]         # tuas terdorong pegas (sinkron dengan animasi)


def direct(K):
    """props + keyframe. K = engine: mk, txt, kloc, krot, kscl, kem, pop, spin, M, P, CH, F(shot, t)."""
    M, P, CH, PI, V, F = K.M, K.P, K.CH, K.PI, K.Vector, K.F
    rnd, mk, kloc, krot, kscl, kem, pop = K.rnd, K.mk, K.kloc, K.krot, K.kscl, K.kem, K.pop
    END = F(6, 1)

    # --- panel indikator (kanan-depan, di luar potongan) ---
    a = math.radians(-31)
    pan = K.emp((1.83 * math.cos(a), 1.83 * math.sin(a), 1.75), None, "panel", (0, 0, a + PI / 2))
    mk("box", (0, 0, 0), (.8, .05, .56), mat=M["char"], par=pan, bev=.03)
    lamp = {}
    for k, z, m in (("cook", .12, "red"), ("warm", -.13, "cyan")):
        mt = K.material("lamp_" + k, K.C.PAL["SIGNAL_RED" if k == "cook" else "CYAN_GLOW"], 0, .3, 0)
        mk("sph", (-.28, -.03, z), mat=mt, par=pan, r=.06, seg=16)
        K.icon("play" if k == "cook" else "pause", pan, (.08, -.035, z), .2, M[m])  # ikon netral, bukan teks
        lamp[k] = mt
    for k, vals in (("cook", (6, 6, 0, 0)), ("warm", (0, 0, 8, 8))):
        for f, v in zip((1, F(5, .34), F(5, .42), END), vals):
            kem(lamp[k], f, v)

    # --- shot 1: BANNY maju, miring kepala, angkat kaca pembesar ---
    b = CH["banny"]
    r0 = V(b["root"].location)
    kloc(b["root"], 1, tuple(r0)); kloc(b["root"], F(1, .8), tuple(r0 + V((.35, .2, 0))))
    krot(b["head"], 1, (0, 0, 0)); krot(b["head"], F(1, .4), (0, .32, -.15)); krot(b["head"], F(1, 1), (.12, .32, -.2))
    krot(b["head"], F(2, .3), (.12, .32, -.2)); krot(b["head"], F(2, .6), (0, 0, 0))
    krot(b["arm_r"], 1, (.9, 0, 0)); krot(b["arm_r"], F(1, .55), (-.15, 0, .25)); krot(b["arm_r"], F(2, 1), (-.15, 0, .25))
    krot(b["arm_r"], F(3, .2), (.9, 0, 0))

    # --- shot 2: laser SONDY ke dasar panci + gelembung + 100°C ---
    s = CH["sondy"]
    s["head"].rotation_euler = (-.12, 0, .1)  # pose bidik -> posisi ujung laser
    K.bpy.context.view_layer.update()
    E, T = s["tip"].matrix_world.translation.copy(), V((-.5, -.25, 1.07))
    krot(s["head"], 1, (0, 0, 0)); krot(s["head"], F(2, .05), (-.12, 0, .1)); krot(s["head"], F(2, 1), (-.12, 0, .1))
    krot(s["head"], F(3, .12), (0, 0, 0))
    v = T - E
    laser = mk("cyl", tuple((E + T) / 2), rot=tuple(v.to_track_quat("Z", "Y").to_euler()), mat=M["laser"], r=.018, d=v.length, seg=12)
    dot = mk("sph", tuple(T), mat=M["laser"], r=.06, seg=16)
    for o in (laser, dot):
        pop(o, F(2, .12), F(3, .03), dur=4)
    for i in range(22):  # gelembung dekat bidang potong supaya terlihat
        side, u = rnd.choice((-1, 1)), rnd.uniform(.12, 1.2)
        bx, by = side * u, -u + rnd.uniform(.05, .3)
        bb = mk("sph", (bx, by, 1.1), mat=M["bub"], r=rnd.uniform(.035, .07), seg=12)
        f0, stop = F(2, .2) + rnd.randint(0, 20), F(3, .4)
        kscl(bb, 1, .001)
        while f0 + 16 < stop:
            kloc(bb, f0, (bx, by, 1.1)); kscl(bb, f0, .001)
            kloc(bb, f0 + 8, (bx + .02, by, 1.45)); kscl(bb, f0 + 8, 1)
            kloc(bb, f0 + 16, (bx, by, 1.8)); kscl(bb, f0 + 16, .001)
            f0 += 16 + rnd.randint(0, 5)
    bill = (PI / 2, 0, 0)
    t100 = K.txt(K.tr("t100"), (-.4, -1.9, 3.35), .5, K.material("t100", K.C.PAL["SIGNAL_RED"], 0, .4, 5), rot=bill, ext=.03)
    pop(t100, F(2, .3), F(3, .12))
    t103 = K.txt(K.tr("t103"), (-.2, -1.6, 1.7), .3, K.material("t103", "#FF8A1F", 0, .4, 6), rot=bill, ext=.02)
    pop(t103, F(4, .08), F(4, .98))

    # --- shot 3: air habis, uap dari vent, dasar membara; TINKIE mengintip bawa kunci pas ---
    w = P["water"]
    kscl(w, 1, 1); kscl(w, F(3, 0), 1); kscl(w, F(3, .35), (1, 1, .35)); kscl(w, F(3, .85), (1, 1, .02)); kscl(w, F(3, .97), .001)
    for i in range(70):  # uap: banyak puff kecil, melebar & naik dari vent
        x0, y0 = .5 + rnd.uniform(-.05, .05), .9 + rnd.uniform(-.05, .05)
        st = mk("sph", (x0, y0, 3.0), mat=M["steam"], r=rnd.uniform(.07, .11), seg=12)
        f0 = rnd.randint(F(2, .85), F(4, .5))
        dx, dy, life = rnd.uniform(-.2, .7), rnd.uniform(-.2, .4), rnd.randint(55, 80)
        kscl(st, 1, .001); kloc(st, f0, (x0, y0, 3.0)); kscl(st, f0, .4)
        kloc(st, f0 + life // 2, (x0 + dx * .4, y0 + dy * .4, 3.9)); kscl(st, f0 + life // 2, 1.8)
        kloc(st, f0 + life, (x0 + dx, y0 + dy, 5.0)); kscl(st, f0 + life, 3.2)
        kscl(st, f0 + life + 1, .001)
    fr = (1, F(2, .18), F(2, .6), F(3, 0), F(3, .45), F(3, 1), F(4, .7), F(5, .6), END)
    for m, vals in ((P["pot_glow"].data.materials[0], (0, 0, .6, 1.5, 6, 8, 5, 2, .5)),
                    (P["heating_plate"].data.materials[0], (0, 0, .8, 2, 5, 6, 3, 1, .3))):
        for f, v_ in zip(fr, vals):
            kem(m, f, v_)
    t = CH["tinkie"]
    r0 = V(t["root"].location)
    kloc(t["root"], 1, tuple(r0 + V((.6, .3, 0)))); kloc(t["root"], F(3, .17), tuple(r0 + V((.6, .3, 0))))
    kloc(t["root"], F(3, .48), tuple(r0))
    krot(t["head"], 1, (0, 0, 0)); krot(t["head"], F(3, .33), (0, .28, .3)); krot(t["head"], F(3, .85), (0, .28, .3))
    krot(t["head"], F(4, .1), (.25, 0, .35))
    krot(t["arm_l"], 1, (0, 0, 0)); krot(t["arm_l"], F(3, .17), (0, 0, 0)); krot(t["arm_l"], F(3, .48), (-1.2, 0, 0))
    krot(t["arm_l"], F(3, .97), (-1.2, 0, 0)); krot(t["arm_l"], F(4, .2), (0, 0, 0))

    # --- shot 4: macro kolong panci; hologram LABBY magnet ferit melemah; TINKIE tunjuk pegas ---
    mm = P["magnet_ring"].data.materials[0]
    for f, v_ in ((1, 0), (F(4, 0), 0), (F(4, .1), 8), (F(4, .37), 6), (F(4, .68), 2), (F(4, 1), .2), (F(5, .6), 0)):
        kem(mm, f, v_)
    aura = mk("tor", (0, 0, .74), mat=K.material("aura", K.C.PAL["CYAN_GLOW"], 0, .3, 6, alpha=.6), r=.36, t=.03)
    a0, a1 = F(4, .05), F(4, .98)
    pop(aura, a0, a1, dur=6)
    for f in range(a0 + 6, a1 - 12, 12):  # denyut makin lemah
        k = (f - a0) / (a1 - a0)
        kscl(aura, f, 1 - .5 * k); kscl(aura, f + 6, .82 - .5 * k)
    lb = CH["labby"]
    hp = lb["holo"]
    hp.parent = None
    hp.location, hp.rotation_euler = HOLO_AT[0], (0, 0, math.radians(HOLO_AT[1]))
    K.bpy.context.view_layer.update()
    E2, T2 = lb["bob"].matrix_world @ V((0, -.58, 1.07)), V(HOLO_AT[0])
    v2 = T2 - E2
    beam = mk("cone", (0, 0, 0), mat=M["holo"], r=.02, r2=.4, d=1, seg=24)
    beam.location, beam.rotation_euler = tuple((E2 + T2) / 2), tuple(v2.to_track_quat("Z", "Y").to_euler())
    h0, h1 = F(4, .03), F(5, .12)
    pop(hp, h0, h1, dur=10)
    pop(beam, h0, h1, (1, 1, v2.length), dur=10)
    for i, bar in enumerate(lb["bars"]):
        kscl(bar, F(4, .2), 1); kscl(bar, F(4, .92), (1, 1, .2 + .1 * i))
    kscl(lb["mag"], F(4, .2), 1); kscl(lb["mag"], F(4, .92), .45)
    krot(lb["body"], 1, (0, 0, 0)); krot(lb["body"], h0, (0, 0, -.25)); krot(lb["body"], h1, (0, 0, -.25))
    krot(lb["body"], F(5, .35), (0, 0, 0))
    krot(t["arm_r"], 1, (0, 0, 0)); krot(t["arm_r"], F(4, .26), (0, 0, 0)); krot(t["arm_r"], F(4, .52), (-1.0, 0, -.35))
    krot(t["fore_r"], F(4, .26), (0, 0, 0)); krot(t["fore_r"], F(4, .52), (.55, 0, 0))
    krot(t["arm_r"], F(5, .2), (-1.0, 0, -.35)); krot(t["arm_r"], F(5, .46), (0, 0, 0)); krot(t["fore_r"], F(5, .46), (0, 0, 0))

    # --- shot 5: magnet lepas -> pegas dorong tuas naik; Cook merah -> Warm cyan; 2 drone ---
    sp, lv = P["coil_spring"], P["lever"]
    z0, s0, s1, s2 = lv.location.z, F(5, .25), F(5, .33), F(5, .4)
    for f, k_, dz in ((1, 1, 0), (s0, 1, 0), (s1, 1.3, .17), (s2, 1.22, .13), (END, 1.22, .13)):
        kscl(sp, f, (1, 1, k_)); kloc(lv, f, (lv.location.x, 0, z0 + dz))
    for x, y, z in ((-1.3, 2.4, 3.6), (2.0, 2.2, 3.9)):
        d, rot = K.drone((x, y, z))
        for f in range(1, END + 24, 24):
            kloc(d, f, (x + .12 * math.sin(f / 30), y, z + (.12 if (f // 24) % 2 else 0)))
        for p in rot:
            K.spin(p, 1, END, END / 7.5)
    K.spin(CH["hubby"]["dish"], 1, END, END / 350)

    # --- shot 6: semua menoleh ke cooker mode Warm ---
    h = CH["hubby"]
    krot(h["head"], 1, (0, 0, 0)); krot(h["head"], F(6, .2), (0, 0, 0)); krot(h["head"], F(6, .6), (0, 0, -.35))
    krot(h["arm_r"], F(6, .2), (-1.1, 0, 0)); krot(h["arm_r"], F(6, .6), (-2.6, 0, .3))
    krot(b["head"], F(6, .05), (0, 0, 0)); krot(b["head"], F(6, .45), (0, -.25, .1))
    krot(s["head"], F(6, .05), (0, 0, 0)); krot(s["head"], F(6, .45), (0, 0, .25))
