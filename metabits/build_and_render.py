"""METABITS engine (Blender 4.2+ / 5.x, headless).
  blender -b -P build_and_render.py -- --ep ep01_rice_cooker --mode preview|final --shot all|1..N
          --out out --lang en|id|de|ar --engine eevee|cycles [--frames 1,90,300] [--no-bob]
  python3 build_and_render.py --srt --ep ep01_rice_cooker   # tulis subtitles/<id>_<lang>.srt saja
Tanpa bpy, skrip ini menulis SRT lalu menjalankan ulang dirinya di Blender (BLENDER_BIN)."""
import sys, os, math, random, subprocess, argparse, importlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import config as C

try:
    import bpy, bmesh
    from mathutils import Vector, Matrix
except ImportError:
    bpy = None

PI = math.pi
AX, AY = (PI / 2, 0, 0), (0, PI / 2, 0)  # putar silinder: sumbu Y / sumbu X
S = M = EP = None
LANG, CH, P, X = "en", {}, {}, {}
rnd = random.Random(7)


# ================= CLI / episode / subtitle =================
def cli():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep", default="ep01_rice_cooker")
    ap.add_argument("--mode", choices=list(C.RES), default="preview")
    ap.add_argument("--shot", default="all")
    ap.add_argument("--out", default="out")
    ap.add_argument("--engine", choices=["eevee", "cycles", "workbench"], default="eevee",
                    help="workbench = animatic cepat untuk cek gerak/timing")
    ap.add_argument("--scale", type=int, default=100, help="persen resolusi, mis. 50 untuk uji")
    ap.add_argument("--lang", choices=C.LANGS, default="en")
    ap.add_argument("--frames", default="", help="uji cepat: render frame tertentu saja, mis. 40,120")
    ap.add_argument("--no-bob", action="store_true", help="pakai primitif fallback")
    ap.add_argument("--srt", action="store_true", help="hanya tulis SRT")
    ap.add_argument("--save", default="", help="simpan .blend (buka di Blender GUI), tanpa render")
    return ap.parse_args(a)


def load_ep(name, lang="en"):
    ep = importlib.import_module("episodes." + name)
    n = len(ep.SHOT_MIN)
    assert len(ep.CAMS) == n, "CAMS harus 1 entri per shot"
    for lg in C.LANGS:
        assert len(ep.LINES[lg]) == n, f"LINES[{lg}] harus {n} baris"
        assert set(ep.LABELS[lg]) == set(ep.LABELS["en"]), f"LABELS[{lg}] tidak lengkap"
        if C.SHARED:
            assert ep.LABELS[lg] == ep.LABELS["en"], f"LABELS[{lg}] harus sama dengan en (video bersama = label netral: angka/ikon/brand)"
    ep.SHOTS = C.timeline(ep, lang)
    return ep


def write_srt(name):
    """SRT draf dari perkiraan; setelah `vo.py align` SRT ditulis ulang mengikuti suara asli."""
    os.makedirs(C.SUB_DIR, exist_ok=True)
    for lg in C.LANGS:
        ep = load_ep(name, lg)
        tj = os.path.join(HERE, "audio", lg, "timing.json")
        if os.path.exists(tj) and os.path.getmtime(tj) >= os.path.getmtime(ep.__file__):
            continue
        items = []
        for (a, b), t, d in zip(ep.SHOTS, ep.LINES[lg], C.speech_lens(ep, lg)):
            if t:
                items += C.cues(t, (a - 1) / C.FPS + C.LEAD, d)
        open(os.path.join(C.SUB_DIR, f"{ep.META['id']}_{lg}.srt"), "w", encoding="utf-8").write(C.srt(items))


def F(shot, t=0.):
    """frame absolut dari (nomor shot 1.., posisi 0..1 dalam shot)."""
    a, b = EP.SHOTS[shot - 1]
    return int(round(a + t * (b - a)))


if bpy is None:  # launcher
    A = cli()
    write_srt(A.ep)
    if A.srt:
        sys.exit(print("SRT ->", C.SUB_DIR))
    sys.exit(subprocess.call([os.environ.get("BLENDER_BIN", "blender"), "-b", "-P",
                              os.path.abspath(__file__), "--"] + sys.argv[1:]))


# ================= util geometri =================
def link(o, par=None):
    S.collection.objects.link(o)
    o.parent = par
    return o


def emp(loc=(0, 0, 0), par=None, name="e", rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, None)
    o.location, o.rotation_euler = loc, rot
    return link(o, par)


def _torus(bm, R, r, seg=48, sseg=16):
    vs = [[bm.verts.new(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b)))
           for b in (2 * PI * j / sseg for j in range(sseg))] for a in (2 * PI * i / seg for i in range(seg))]
    for i in range(seg):
        for j in range(sseg):
            bm.faces.new((vs[i][j], vs[(i + 1) % seg][j], vs[(i + 1) % seg][(j + 1) % sseg], vs[i][(j + 1) % sseg]))


def mk(kind, loc=(0, 0, 0), sc=(1, 1, 1), rot=(0, 0, 0), mat=None, par=None, r=.5, d=1., t=.05, r2=None,
       bev=0., seg=32, wire=0., name=None):
    """kind: box(sc=ukuran) | cyl | cone(r,r2) | sph | tor(r,t) | plane(sc=ukuran). Skala dibakar ke mesh."""
    bm = bmesh.new()
    if kind in ("box", "plane"):
        bmesh.ops.create_cube(bm, size=1)
        if kind == "plane":
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(f.normal.z) < .5 or f.normal.z < 0], context="FACES")
            bmesh.ops.translate(bm, vec=(0, 0, -.5), verts=bm.verts)
    elif kind in ("cyl", "cone"):
        bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if kind == "cyl" else (r2 or 0), depth=d)
    elif kind == "sph":
        bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
    elif kind == "tor":
        _torus(bm, r, t)
    if wire:
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=4, use_grid_fill=True)
    bmesh.ops.scale(bm, vec=sc, verts=bm.verts)
    for f in bm.faces:
        f.smooth = kind != "box" or bev > 0
    me = bpy.data.meshes.new(name or kind)
    bm.to_mesh(me)
    bm.free()
    if kind != "box" or bev:
        try:
            me.set_sharp_from_angle(angle=math.radians(40))
        except Exception:
            pass
    ob = link(bpy.data.objects.new(name or kind, me), par)
    ob.location, ob.rotation_euler = loc, rot
    if bev:
        m = ob.modifiers.new("bev", "BEVEL")
        m.width, m.segments, m.limit_method = bev, 3, "ANGLE"
    if wire:
        ob.modifiers.new("wire", "WIREFRAME").thickness = wire
    if mat:
        me.materials.append(mat)
    return ob


def seg(p0, p1, r, mat, par):
    a, b = Vector(p0), Vector(p1)
    v = b - a
    return mk("cyl", tuple((a + b) / 2), rot=tuple(v.to_track_quat("Z", "Y").to_euler()), mat=mat, par=par, r=r, d=v.length, seg=16)


def cutaway(o, z=1.5):
    """fallback tanpa Bob: buang irisan 90 derajat menghadap -Y (seperti wedge() di .pipe)."""
    w = mk("box", (0, -2.83, z), (4, 4, 6), (0, 0, PI / 4))
    m = o.modifiers.new("cut", "BOOLEAN")
    m.operation, m.object = "DIFFERENCE", w
    w.hide_render = w.hide_viewport = True


# ================= material =================
def material(name, hexc, metal=0., rough=.5, emit=0., ecol=None, alpha=1., grain=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = C.rgb(hexc)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    b.inputs["Emission Color"].default_value = C.rgb(ecol or hexc)
    b.inputs["Emission Strength"].default_value = emit
    b.inputs["Alpha"].default_value = alpha
    m.diffuse_color = C.rgb(hexc, alpha)  # warna animatic workbench
    if grain:  # serat kayu prosedural
        tc, wv, cr = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeValToRGB")
        wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = grain, 2.5
        wv.inputs["Detail"].default_value = 3
        cr.color_ramp.elements[0].color, cr.color_ramp.elements[1].color = C.rgb(hexc), C.rgb("#74502E")
        nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
        nt.links.new(wv.outputs["Fac"], cr.inputs["Fac"])
        nt.links.new(cr.outputs["Color"], b.inputs["Base Color"])
    if alpha < 1:
        for k, v in (("blend_method", "BLEND"), ("surface_render_method", "BLENDED"), ("use_transparency_overlap", True)):
            try:
                setattr(m, k, v)
            except Exception:
                pass
    return m


def emi(m):
    return m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]


def materials():
    P_ = C.PAL
    d = dict(slate=(P_["SLATE_BLUE"], .25, .45), char=(P_["CHARCOAL"], .35, .45), red=(P_["SIGNAL_RED"], 0, .4, .4),
             cyan=(P_["CYAN_GLOW"], 0, .3, 4), steel=("#B8BEC6", 1, .28), dsteel=("#5F656C", 1, .35),
             white=("#E4E7EA", 0, .35), rubber=("#17191B", 0, .9), solar=("#16264A", .6, .15),
             visor=("#0A0C10", .3, .05), lensglass=("#0B1A22", .3, .04, .15, P_["CYAN_GLOW"]),
             glass=(P_["CYAN_GLOW"], 0, .05, .4, None, .3), holo=(P_["CYAN_GLOW"], 0, .1, 1.5, None, .22),
             water=("#7FB8E0", 0, .05, .05, None, .45), glow=("#5A5F66", 1, .35, 0, "#FF6A00"),
             plate=("#2A2D31", 1, .4, 0, "#FF5A00"), magnet=("#6E737A", .8, .35, 0, P_["CYAN_GLOW"]),
             bub=("#EAF6FF", 0, .05, .8, None, .7), steam=("#F4F4F4", 0, 1, .1, None, .09),
             laser=(P_["SIGNAL_RED"], 0, .3, 25), sun=("#FFE2B0", 0, 1, 8), brass=("#B08D57", 1, .3))
    m = {k: material(k, *v) for k, v in d.items()}
    m["wood"] = material("wood", P_["WOOD"], 0, .6, grain=.35)
    m["dwood"] = material("dwood", "#6B4A2B", 0, .75, grain=.5)
    return m


# ================= animasi =================
def key(o, path, f, v, ip="BEZIER"):
    bpy.context.preferences.edit.keyframe_new_interpolation_type = ip
    setattr(o, path, v)
    o.keyframe_insert(path, frame=f)


def kloc(o, f, v, ip="BEZIER"): key(o, "location", f, v, ip)
def krot(o, f, v, ip="BEZIER"): key(o, "rotation_euler", f, v, ip)
def kscl(o, f, v, ip="BEZIER"): key(o, "scale", f, (v,) * 3 if isinstance(v, (int, float)) else v, ip)


def kem(m, f, v):
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "BEZIER"
    i = emi(m)
    i.default_value = v
    i.keyframe_insert("default_value", frame=f)


def pop(o, f_in, f_out, s=1., dur=8):
    """muncul (skala) di f_in, hilang di f_out."""
    full = s if isinstance(s, tuple) else (s,) * 3
    for f, v in ((1, .001), (f_in, .001), (f_in + dur, full), (f_out - dur, full), (f_out, .001)):
        if f >= 1:
            kscl(o, max(1, f), v)


def keys(o, path, seq, ip="BEZIER"):
    for f, v in seq:
        key(o, path, f, v, ip)


def spin(o, f0, f1, turns, axis=2):
    r = list(o.rotation_euler)
    krot(o, f0, tuple(r), "LINEAR")
    r[axis] += turns * 2 * PI
    krot(o, f1, tuple(r), "LINEAR")


# ================= teks multi-bahasa =================
_fonts = {}


def font(path):
    if path and os.path.exists(path):
        _fonts.setdefault(path, bpy.data.fonts.load(path))
        return _fonts[path]


def shape(s):
    if LANG in C.RTL:
        try:
            import arabic_reshaper
            from bidi.algorithm import get_display
            return get_display(arabic_reshaper.reshape(s))
        except ImportError:
            print("[lang] pip install arabic-reshaper python-bidi (ke Python Blender) agar huruf Arab menyambung")
    return s


def tr(k):
    return EP.LABELS[LANG][k]


def txt(s, loc, size, mat, par=None, rot=(PI / 2, 0, 0), ext=.01, local=True):
    """local=True: teks ikut bahasa (shaping RTL + font Arab). BRAND selalu Latin."""
    c = bpy.data.curves.new("t", "FONT")
    rtl = local and LANG in C.RTL and any("\u0600" <= ch <= "\u06ff" for ch in s)  # hanya teks berhuruf Arab
    f = font(C.FONT_AR if rtl else C.FONT_LATIN)
    if f:
        c.font = f
    c.body = shape(s) if rtl else s
    c.size, c.align_x, c.align_y, c.extrude = size, "CENTER", "CENTER", ext
    ob = link(bpy.data.objects.new("t", c), par)
    ob.location, ob.rotation_euler = loc, rot
    c.materials.append(mat)
    return ob


def badge(par, loc, w, h, size, rot=(PI / 2, 0, 0)):
    """pelat METABITS: dasar putih + teks charcoal, 'A' tetap merah lewat strip kecil."""
    e = emp(loc, par, "badge", (rot[0] - PI / 2, rot[1], rot[2]))
    mk("box", (0, 0, 0), (w, .02, h), mat=M["white"], par=e, bev=.006)
    txt(C.BRAND, (0, -.012, 0), size, M["char"], e, local=False, ext=.004)
    mk("box", (0, -.013, -h * .38), (w * .12, .004, h * .08), mat=M["red"], par=e)
    return e


def icon(kind, par, loc, size, mat):
    """ikon netral lintas bahasa, menghadap -Y: 'play' (segitiga = sedang memasak) | 'pause' (dua batang = menahan hangat)."""
    if kind == "pause":
        e = emp(loc, par, "icon_pause")
        for sx in (-1, 1):
            mk("box", (sx * .27 * size, 0, 0), (.3 * size, .04, size), mat=mat, par=e, bev=.004)
        return e
    bm = bmesh.new()
    t = .02
    tri = [(-.4 * size, -.5 * size), (.55 * size, 0), (-.4 * size, .5 * size)]
    fr = [bm.verts.new((x, -t, z)) for x, z in tri]
    bk = [bm.verts.new((x, t, z)) for x, z in tri]
    bm.faces.new(fr)
    bm.faces.new(bk[::-1])
    for i in range(3):
        bm.faces.new((fr[i], fr[(i + 1) % 3], bk[(i + 1) % 3], bk[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("icon_play")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = link(bpy.data.objects.new("icon_play", me), par)
    ob.location = loc
    return ob


# ================= karakter (procedural, tanpa wajah organik) =================
def _claw(par, y, m=None):
    for s in (-1, 1):
        mk("box", (s * .035, y, 0), (.025, .1, .04), (0, 0, s * .35), mat=m or M["dsteel"], par=par, bev=.008)


def _tread(par, x, w, l, h):
    mk("box", (x, 0, h / 2 + .02), (w, l, h), mat=M["rubber"], par=par, bev=h * .35)
    for y in (-l * .32, 0, l * .32):
        mk("cyl", (x, y, h / 2), rot=AY, mat=M["dsteel"], par=par, r=h * .3, d=w + .02, seg=20)


def _arm(par, loc, length, tool=None):
    a = emp(loc, par, "arm")
    mk("sph", (0, 0, 0), mat=M["slate"], par=a, r=.075, seg=16)
    mk("cyl", (0, -length / 2, 0), rot=AX, mat=M["steel"], par=a, r=.04, d=length, seg=16)
    mk("tor", (0, -length * .55, 0), rot=AX, mat=M["red"], par=a, r=.045, t=.012)
    mk("sph", (0, -length, 0), mat=M["char"], par=a, r=.055, seg=16)
    _claw(a, -length - .06)
    return a


def banny(root, b):
    for s in (-1, 1):
        _tread(b, s * .5, .28, 1.05, .42)
    mk("box", (0, 0, .86), (.82, .72, .78), mat=M["slate"], par=b, bev=.05)
    badge(b, (0, -.37, 1.0), .5, .13, .085)
    for s in (-1, 1):
        mk("box", (s * .28, -.365, .6), (.1, .02, .1), mat=M["red"], par=b)
    mk("sph", (-.3, -.37, 1.14), mat=M["laser"], par=b, r=.025, seg=12)
    mk("box", (0, .4, 1.3), (.95, .6, .04), (-.6, 0, 0), M["solar"], b, bev=.01)
    mk("box", (0, .41, 1.3), (.99, .64, .02), (-.6, 0, 0), M["char"], b)
    mk("cyl", (0, 0, 1.36), mat=M["char"], par=b, r=.07, d=.25)
    h = emp((0, 0, 1.45), b, "head")
    mk("box", (0, 0, .24), (.6, .48, .42), mat=M["slate"], par=h, bev=.05)
    mk("cyl", (0, -.33, .24), rot=AX, mat=M["char"], par=h, r=.19, d=.26)
    mk("tor", (0, -.46, .24), rot=AX, mat=M["steel"], par=h, r=.19, t=.025)
    mk("cyl", (0, -.465, .24), rot=AX, mat=M["lensglass"], par=h, r=.155, d=.02)
    mk("box", (0, 0, .5), (.2, .12, .1), mat=M["char"], par=h, bev=.02)
    mk("box", (0, -.062, .5), (.15, .01, .06), mat=M["white"], par=h)
    mk("sph", (.22, -.245, .38), mat=M["laser"], par=h, r=.025, seg=12)
    mk("cyl", (-.25, .1, .7), mat=M["char"], par=h, r=.012, d=.5)
    ar = _arm(b, (.48, -.05, 1.02), .42)
    mk("cyl", (0, -.5, .1), mat=M["char"], par=ar, r=.022, d=.2)
    mk("tor", (0, -.5, .35), rot=AX, mat=M["char"], par=ar, r=.15, t=.022)
    mk("cyl", (0, -.5, .35), rot=AX, mat=M["glass"], par=ar, r=.14, d=.01)
    al = _arm(b, (-.48, -.05, 1.02), .38)
    return dict(head=h, arm_r=ar, arm_l=al)


def labby(root, b):
    mk("cyl", (0, 0, .06), mat=M["char"], par=root, r=.55, d=.12, seg=48)
    mk("tor", (0, 0, .125), mat=M["cyan"], par=root, r=.4, t=.025)
    mk("cyl", (0, 0, .122), mat=M["holo"], par=root, r=.32, d=.01)
    mk("box", (0, -.54, .06), (.26, .02, .05), mat=M["red"], par=root)
    mk("cone", (0, 0, .4), mat=M["holo"], par=root, r=.3, r2=.5, d=.55)
    z = 1.05
    mk("sph", (0, 0, z), mat=M["slate"], par=b, r=.58, seg=48)
    mk("sph", (0, 0, z), (.6, .78, 1.02), mat=M["char"], par=b, r=.58, seg=48)
    mk("tor", (0, -.55, z + .02), rot=AX, mat=M["steel"], par=b, r=.24, t=.04)
    mk("cyl", (0, -.53, z + .02), rot=AX, mat=M["char"], par=b, r=.21, d=.06)
    mk("cyl", (0, -.565, z + .02), rot=AX, mat=M["cyan"], par=b, r=.13, d=.02)
    mk("cyl", (0, -.578, z + .02), rot=AX, mat=M["sun"], par=b, r=.045, d=.01)
    for s in (-1, 1):
        mk("cyl", (s * .57, 0, z), rot=AY, mat=M["char"], par=b, r=.2, d=.16)
        mk("tor", (s * .63, 0, z), rot=AY, mat=M["red"], par=b, r=.18, t=.022)
        mk("tor", (s * .3, 0, z), rot=AY, mat=M["red"], par=b, r=.5, t=.012)
    mk("cyl", (0, .15, z + .72), mat=M["char"], par=b, r=.012, d=.4)
    arms = [_arm(b, (s * .5, -.1, z - .22), .4) for s in (1, -1)]
    for a in arms:
        a.rotation_euler = (-.5, 0, 0)
    hp = emp((0, -.95, z - .4), b, "holo")
    mk("plane", (0, 0, 0), (1.15, .72, 1), AX, M["holo"], hp)
    for zz in (-.36, .36):
        mk("box", (0, -.01, zz), (1.15, .01, .012), mat=M["cyan"], par=hp)
    bars = [mk("box", (-.42 + i * .14, -.02, -.12), (.07, .01, .3), mat=M["cyan"], par=hp) for i in range(4)]
    mag = emp((.3, -.02, .08), hp, "mag")
    mk("tor", (0, 0, 0), rot=AX, mat=M["cyan"], par=mag, r=.13, t=.035)
    mk("box", (-.13, 0, -.12), (.07, .03, .1), mat=M["red"], par=mag)
    mk("box", (.13, 0, -.12), (.07, .03, .1), mat=M["white"], par=mag)
    return dict(body=b, holo=hp, bars=bars, mag=mag, arm_r=arms[0], arm_l=arms[1])


def hubby(root, b):
    for sx in (-1, 1):
        for sy in (-1, 1):
            mk("cyl", (sx * .44, sy * .26, .19), rot=AY, mat=M["rubber"], par=b, r=.19, d=.14)
            mk("tor", (sx * .52, sy * .26, .19), rot=AY, mat=M["red"], par=b, r=.1, t=.015)
    mk("box", (0, 0, .8), (.82, .62, .8), mat=M["slate"], par=b, bev=.06)
    badge(b, (0, -.32, 1.07), .5, .12, .08)
    mk("box", (0, -.315, .78), (.56, .02, .28), mat=M["char"], par=b, bev=.02)
    bars = [mk("box", (-.22 + i * .073, -.33, .74), (.04, .01, .06 + .14 * abs(math.sin(i * 1.3))), mat=M["cyan"], par=b)
            for i in range(7)]
    for i, x in enumerate((-.2, -.08, .16)):
        mk("box", (x, -.315, .52), (.09 if i < 2 else .12, .02, .06), mat=M["dsteel"], par=b)
    mk("cyl", (0, 0, 1.26), mat=M["char"], par=b, r=.1, d=.14)
    h = emp((0, 0, 1.32), b, "head")
    mk("box", (0, 0, .21), (.9, .48, .42), mat=M["slate"], par=h, bev=.07)
    mk("box", (0, -.24, .21), (.72, .02, .28), mat=M["char"], par=h, bev=.02)
    for i, r in enumerate((.04, .08, .12)):
        mk("tor", (-.18, -.255, .14), rot=AX, mat=M["cyan"], par=h, r=r, t=.01)
    for i in range(4):
        mk("box", (.08 + i * .05, -.255, .14 + i * .015), (.025, .01, .04 + i * .03), mat=M["cyan"], par=h)
    for s in (-1, 1):
        mk("cyl", (s * .47, 0, .21), rot=AY, mat=M["char"], par=h, r=.1, d=.08)
        mk("tor", (s * .51, 0, .21), rot=AY, mat=M["red"], par=h, r=.08, t=.015)
    dish = emp((-.22, 0, .44), h, "dish")
    mk("cyl", (0, 0, .06), mat=M["char"], par=dish, r=.03, d=.12)
    dd = emp((0, 0, .14), dish, "dd", (-.55, 0, 0))
    mk("cone", (0, 0, .06), mat=M["steel"], par=dd, r=.05, r2=.32, d=.12, seg=48)
    mk("cyl", (0, 0, .18), mat=M["steel"], par=dd, r=.01, d=.25)
    mk("sph", (0, 0, .31), mat=M["char"], par=dd, r=.025, seg=12)
    mk("box", (.2, 0, .5), (.14, .12, .12), mat=M["char"], par=h, bev=.02)
    mk("cyl", (.2, -.07, .5), rot=AX, mat=M["lensglass"], par=h, r=.035, d=.03)
    mk("cyl", (.38, .1, .7), mat=M["char"], par=h, r=.012, d=.55)
    arms = [_arm(b, (s * .48, 0, 1.0), .42) for s in (1, -1)]
    for a in arms:
        a.rotation_euler = (-1.1, 0, 0)
    return dict(head=h, dish=dish, bars=bars, arm_r=arms[0], arm_l=arms[1])


def tinkie(root, b):
    for s in (-1, 1):
        _tread(b, s * .56, .34, 1.25, .55)
    mk("box", (0, 0, .56), (.72, .6, .34), mat=M["slate"], par=b, bev=.05)
    mk("cyl", (0, 0, .79), mat=M["char"], par=b, r=.4, d=.16)
    mk("cyl", (0, 0, 1.25), mat=M["slate"], par=b, r=.55, d=.85, seg=48)
    mk("tor", (0, 0, 1.68), mat=M["char"], par=b, r=.52, t=.04)
    badge(b, (0, -.555, 1.43), .46, .12, .075)
    for z in (1.16, 1.06):
        for s in (-1, 1):
            mk("box", (s * .065, -.555, z), (.16, .02, .045), (0, s * .5, 0), M["red"], b)
    h = emp((0, 0, 1.72), b, "head")
    mk("sph", (0, 0, .25), mat=M["slate"], par=h, r=.46, seg=48)
    mk("box", (0, -.36, .27), (.62, .22, .21), mat=M["visor"], par=h, bev=.09)
    for s in (-1, 1):
        mk("cyl", (s * .45, 0, .25), rot=AY, mat=M["char"], par=h, r=.12, d=.08)
        mk("tor", (s * .49, 0, .25), rot=AY, mat=M["red"], par=h, r=.1, t=.018)
    mk("cyl", (.25, .1, .85), mat=M["char"], par=h, r=.012, d=.6)
    mk("box", (0, .7, 1.35), (.72, .36, .5), mat=M["steel"], par=b, wire=.012)
    for i, x in enumerate((-.22, 0, .22)):
        mk("box", (x, .7, 1.72), (.05, .025, .42), (0, (i - 1) * .25, 0), M["steel"], b, bev=.008)
        mk("tor", (x + (i - 1) * .09, .7, 1.95), rot=AX, mat=M["steel"], par=b, r=.06, t=.022)
    out = {}
    for s, k in ((1, "arm_r"), (-1, "arm_l")):
        a = emp((s * .68, 0, 1.45), b, k)
        mk("sph", (0, 0, 0), mat=M["slate"], par=a, r=.14)
        mk("cyl", (0, 0, -.2), mat=M["steel"], par=a, r=.08, d=.4)
        fo = emp((0, 0, -.42), a, "fore")
        mk("sph", (0, 0, 0), mat=M["char"], par=fo, r=.09)
        mk("cyl", (0, -.2, 0), rot=AX, mat=M["slate"], par=fo, r=.085, d=.4)
        mk("tor", (0, -.25, 0), rot=AX, mat=M["red"], par=fo, r=.088, t=.012)
        _claw(fo, -.46)
        out[k], out[k.replace("arm", "fore")] = a, fo
    fr, fl = out["fore_r"], out["fore_l"]
    mk("cyl", (0, -.6, 0), rot=AX, mat=M["red"], par=fr, r=.035, d=.18)
    mk("cyl", (0, -.8, 0), rot=AX, mat=M["steel"], par=fr, r=.012, d=.24)
    mk("box", (0, -.55, 0), (.06, .02, .42), (0, 0, 0), M["steel"], fl, bev=.008)  # kunci pas
    mk("tor", (0, -.55, .26), rot=AX, mat=M["steel"], par=fl, r=.07, t=.028)
    mk("box", (0, -.55, .33), (.06, .05, .08), mat=M["char"], par=fl)
    out["head"] = h
    return out


def sondy(root, b):
    mk("cyl", (0, 0, 1.05), mat=M["slate"], par=b, r=.45, d=.75, seg=48)
    mk("sph", (0, 0, .68), (1, 1, .5), mat=M["char"], par=b, r=.42)
    mk("cyl", (0, 0, 1.44), mat=M["char"], par=b, r=.42, d=.06, seg=48)
    mk("box", (-.13, -.44, 1.05), (.1, .03, .42), mat=M["char"], par=b, bev=.03)
    mk("box", (-.13, -.455, .98), (.04, .01, .18), mat=M["laser"], par=b)
    badge(b, (.14, -.45, 1.18), .26, .08, .05, (PI / 2, 0, 0))
    for s in (-1, 1):
        mk("cyl", (s * .49, 0, 1.05), rot=AY, mat=M["char"], par=b, r=.2, d=.14)
        mk("box", (s * .57, -.06, 1.05), (.02, .08, .03), mat=M["red"], par=b)
    for k in range(4):
        a = PI / 4 + k * PI / 2
        c, s_ = math.cos(a), math.sin(a)
        hip, knee, foot = (c * .33, s_ * .33, .72), (c * .78, s_ * .78, .95), (c * .98, s_ * .98, .06)
        seg(hip, knee, .055, M["char"], b)
        seg(knee, foot, .06, M["slate"], b)
        mk("sph", knee, mat=M["char"], par=b, r=.075, seg=16)
        mk("cyl", foot, mat=M["rubber"], par=b, r=.09, d=.05)
    h = emp((0, 0, 1.47), b, "head")
    mk("cyl", (0, 0, .07), mat=M["char"], par=h, r=.05, d=.15)
    mk("cyl", (-.14, -.05, .27), rot=AX, mat=M["slate"], par=h, r=.17, d=.5)
    mk("tor", (-.14, -.2, .27), rot=AX, mat=M["red"], par=h, r=.172, t=.014)
    mk("cyl", (-.14, -.3, .27), rot=AX, mat=M["lensglass"], par=h, r=.13, d=.02)
    mk("box", (.2, -.05, .22), (.2, .22, .18), mat=M["char"], par=h, bev=.03)
    mk("sph", (.2, -.165, .22), mat=M["laser"], par=h, r=.04, seg=16)
    tip = emp((.2, -.17, .22), h, "laser_tip")
    mk("cyl", (.28, .05, .55), mat=M["char"], par=h, r=.012, d=.5)
    return dict(head=h, tip=tip)


def drone(loc):
    r = emp(loc, name="drone")
    mk("sph", (0, 0, 0), (1, 1, .55), mat=M["char"], par=r, r=.22)
    mk("tor", (0, 0, -.1), mat=M["cyan"], par=r, r=.08, t=.012)
    mk("sph", (0, -.2, .02), mat=M["laser"], par=r, r=.02, seg=8)
    rot = []
    for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        seg((0, 0, 0), (sx * .3, sy * .3, .06), .02, M["slate"], r)
        p = emp((sx * .3, sy * .3, .09), r, "rotor")
        mk("cyl", (0, 0, 0), mat=M["glass"], par=p, r=.13, d=.005)
        mk("box", (0, 0, .005), (.26, .025, .008), mat=M["red"], par=p)
        rot.append(p)
    return r, rot


CHAR_BUILDERS = dict(banny=banny, labby=labby, hubby=hubby, tinkie=tinkie, sondy=sondy)


def cast(total):
    for n, spec in EP.CAST.items():
        (x, y), yaw = spec[:2]
        if isinstance(yaw, tuple):  # (tx, ty): hadapkan depan karakter (-Y) ke titik itu
            yaw = math.degrees(math.atan2(yaw[0] - x, -(yaw[1] - y)))
        root = emp((x, y, 0), None, n, (0, 0, math.radians(yaw)))
        ro = C.ROSTER[n]
        base = ro.get("float", 0)
        bob_ = emp((0, 0, base), root, n + "_bob")
        h = CHAR_BUILDERS[n](root, bob_)
        h["root"], h["bob"] = root, bob_
        amp, ph = ro["idle"], rnd.randint(0, 23)
        for f in range(1 - ph, total + 25, 24):
            if f >= 1:
                kloc(bob_, f, (0, 0, base + (amp if ((f + ph) // 24) % 2 else 0)))
        CH[n] = h


# ================= dunia =================
def world_and_set(engine, mode):
    global S, M
    bpy.ops.wm.read_factory_settings(use_empty=True)
    S = bpy.context.scene
    M = materials()
    r = S.render
    r.resolution_x, r.resolution_y = C.RES[mode]
    r.resolution_percentage, r.fps = 100, C.FPS
    r.image_settings.file_format = "PNG"
    if engine == "workbench":
        r.engine = "BLENDER_WORKBENCH"
        S.display.shading.color_type = "MATERIAL"
        S.display.shading.light = "STUDIO"
    elif engine == "cycles":
        r.engine = "CYCLES"
        S.cycles.samples = C.SAMPLES["cycles"][mode]
        S.cycles.use_denoising = True
    else:
        for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
            try:
                r.engine = e
                break
            except TypeError:
                pass
        for k, v in (("taa_render_samples", C.SAMPLES["eevee"][mode]), ("use_shadows", True), ("use_raytracing", True),
                     ("use_gtao", True), ("use_bloom", True), ("use_soft_shadows", True)):
            try:
                setattr(S.eevee, k, v)
            except Exception:
                pass
    for k, v in (("view_transform", "AgX"), ("look", "AgX - Medium High Contrast"), ("look", "Medium High Contrast")):
        try:
            setattr(S.view_settings, k, v)
        except Exception:
            pass
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value, bg.inputs[1].default_value = C.rgb("#3A2A1C"), .35
    S.world = w
    # workshop kayu hangat
    mk("box", (0, -5, -.1), (30, 25, .2), mat=M["wood"])
    for i in range(-7, 8):
        mk("box", (i * 1.2, -5, .002), (.025, 25, .004), mat=M["dwood"])
    mk("box", (0, 7.5, 9), (26, .3, 18), mat=M["dwood"])
    for i in range(-6, 7):
        mk("box", (i * 2, 7.33, 9), (.06, .04, 18), mat=M["char"])
    mk("box", (-9, -2, 9), (.3, 19, 18), mat=M["dwood"])
    mk("box", (9, -2, 9), (.3, 19, 18), mat=M["dwood"])
    for z in (8.5, 10.5):
        mk("box", (0, 7.2, z), (26, .4, .35), mat=M["dwood"])
    mk("box", (-4.5, 7.3, 4.6), (3.4, .1, 2.6), mat=M["sun"])
    for z in (3.3, 4.6, 5.9):
        mk("box", (-4.5, 7.2, z), (3.6, .12, .12), mat=M["dwood"])
    for x in (-6.2, -4.5, -2.8):
        mk("box", (x, 7.2, 4.6), (.12, .12, 2.7), mat=M["dwood"])
    for z in (1.6, 3.2):  # rak kanan
        mk("box", (5, 7.0, z), (4.5, .8, .08), mat=M["dwood"])
        for i in range(4):
            mk("box", (3.3 + i * 1.1, 7.0, z + .3), (.8, .55, .5 + .2 * (i % 2)), mat=M["char"] if i % 2 else M["slate"], bev=.03)
    sign = emp((0, 7.2, 7.4), name="sign")
    mk("box", (0, 0, 0), (6.4, .15, 1.2), mat=M["wood"], par=sign, bev=.04)
    txt(C.BRAND, (0, -.1, .05), .7, M["char"], sign, local=False, ext=.02)
    for s in (-1, 1):
        mk("cyl", (s * 2.8, 0, 1.3), mat=M["dwood"], par=sign, r=.03, d=1.4)

    def light(kind, loc, e, col, size=4, tgt=(0, 0, 1.3)):
        d = bpy.data.lights.new(kind, kind.upper())
        d.energy, d.color = e, col
        if kind == "area":
            d.size = size
        o = link(bpy.data.objects.new(kind, d))
        o.location = loc
        o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    light("area", (-4, -6, 7), 1500, (1, .84, .65), 6)
    light("area", (6, -4.5, 3.5), 500, (.6, .85, 1), 4)
    light("area", (0, 5, 6.5), 700, (1, .75, .5), 6)
    light("area", (-4.5, 6.5, 4.6), 400, (1, .85, .65), 3, (0, -2, 1))
    light("point", (0, -1.2, 1.3), 60, (.5, .85, 1))
    bloom()


def bloom():
    try:
        if hasattr(S, "compositing_node_group"):  # Blender 5.x
            ng = bpy.data.node_groups.new("comp", "CompositorNodeTree")
            S.compositing_node_group = ng
            ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
            out = ng.nodes.new("NodeGroupOutput").inputs[0]
        else:
            S.use_nodes = True
            ng = S.node_tree
            out = (ng.nodes.get("Composite") or ng.nodes.new("CompositorNodeComposite")).inputs[0]
        rl = ng.nodes.get("Render Layers") or ng.nodes.new("CompositorNodeRLayers")
        g = ng.nodes.new("CompositorNodeGlare")
        for k, v in (("glare_type", "BLOOM"), ("glare_type", "FOG_GLOW"), ("threshold", 1.0), ("size", 7)):
            try:
                setattr(g, k, v)
            except Exception:
                pass
        for k, v in (("Type", "Bloom"), ("Threshold", 1.0), ("Strength", .6), ("Size", .5)):
            try:
                g.inputs[k].default_value = v
            except Exception:
                pass
        ng.links.new(rl.outputs["Image"], g.inputs["Image"])
        ng.links.new(g.outputs["Image"], out)
    except Exception as e:
        print("[bloom] dilewati:", e)


# ================= part Bob =================
def bake(pipe, glb):
    if os.path.exists(glb) and os.path.getmtime(glb) >= os.path.getmtime(pipe):
        return True
    try:
        subprocess.run([C.BOB, "eval", "--json", "--scene", "--out", glb, pipe], check=True, capture_output=True)
        subprocess.run([C.BOB, "eval", "--scene", "--out", glb[:-4] + ".stl", pipe], capture_output=True)
        return True
    except Exception as e:
        print("[bob] gagal:", e)
        ok = os.path.exists(glb)  # GLB siap-pakai tetap dipakai walau Bob tidak terpasang
        print("[bob] pakai GLB yang sudah ada" if ok else "[bob] tidak ada GLB -> fallback primitif")
        return ok


def rebase(o, pivot="bottom"):
    o.data.transform(o.matrix_world)
    o.matrix_world = Matrix.Identity(4)
    vs = [v.co for v in o.data.vertices]
    lo = Vector([min(v[i] for v in vs) for i in range(3)])
    hi = Vector([max(v[i] for v in vs) for i in range(3)])
    p = (lo + hi) / 2
    if pivot == "bottom":
        p.z = lo.z
    if pivot == "axis":  # sumbu tengah cooker (bagian terpotong tetap berpusat di 0,0)
        p.x = p.y = 0
        p.z = lo.z
    o.data.transform(Matrix.Translation(-p))
    o.location = p


def parts(use_bob):
    pipe = os.path.join(C.PARTS_DIR, EP.META["pipe"])
    glb = pipe[:-5] + ".glb"
    found = {}
    if use_bob and bake(pipe, glb):
        before = set(bpy.data.objects)
        try:
            bpy.ops.import_scene.gltf(filepath=glb)
        except Exception as e:
            print("[glb]", e)
        new = [o for o in bpy.data.objects if o not in before]
        for o in new:
            if o.type == "MESH":
                mw = o.matrix_world.copy()
                o.parent = None
                o.matrix_world = mw
        for o in new:
            if o.type != "MESH":
                bpy.data.objects.remove(o)
            else:
                for c in o.users_collection:
                    c.objects.unlink(o)
                S.collection.objects.link(o)
        meshes = [o for o in new if o.name in bpy.data.objects and o.type == "MESH"]
        for n in EP.PARTS:
            for o in meshes:
                if (o.name.lower().startswith(n) or o.data.name.lower().startswith(n)) and o not in found.values():
                    found[n] = o
                    break
    for n, (kind, dims, loc, cut) in EP.PARTS.items():
        if n not in found:  # fallback primitif
            o = mk(kind, loc, **dims, name=n, seg=96 if kind == "cyl" else 32)
            if cut:
                cutaway(o, loc[2])
            found[n] = o
    for n, o in found.items():
        if EP.PART_MAT.get(n):
            o.data.materials.clear()
            o.data.materials.append(M[EP.PART_MAT[n]])
        if not o.modifiers:
            rebase(o, EP.PIVOT.get(n, "axis"))
        o.name = n
        P[n] = o


# ================= kamera & render =================
def camera():
    cd = bpy.data.cameras.new("cam")
    cam = link(bpy.data.objects.new("cam", cd))
    S.camera = cam
    tg = emp((0, 0, 1.3), name="cam_target")
    c = cam.constraints.new("TRACK_TO")
    c.target, c.track_axis, c.up_axis = tg, "TRACK_NEGATIVE_Z", "UP_Y"
    cd.dof.use_dof, cd.dof.focus_object = True, tg
    cd.dof.aperture_fstop = EP.META.get("fstop", 5.6)
    cd.clip_end = 200
    for n, keys_ in enumerate(EP.CAMS, 1):
        for t, loc, tgt, lens in keys_:
            f = F(n, t)
            kloc(cam, f, loc, "LINEAR")
            kloc(tg, f, tgt, "LINEAR")
            cd.lens = lens
            bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
            cd.keyframe_insert("lens", frame=f)


def main():
    global LANG, EP
    a = cli()
    write_srt(a.ep)
    if a.srt:
        return print("SRT ->", C.SUB_DIR)
    LANG, EP = a.lang, load_ep(a.ep, a.lang)
    print(f"[timeline {a.lang}] " + " ".join(f"{i}:{(e - s + 1) / C.FPS:.1f}s" for i, (s, e) in enumerate(EP.SHOTS, 1)))
    total = EP.SHOTS[-1][1]
    world_and_set(a.engine, a.mode)
    S.render.resolution_percentage = a.scale
    parts(not a.no_bob)
    cast(total)
    K = sys.modules[__name__]
    EP.direct(K)
    camera()
    out = os.path.join(os.path.abspath(a.out), a.lang)
    shots = range(1, len(EP.SHOTS) + 1) if a.shot == "all" else [int(a.shot)]
    S.frame_end = total
    if a.save:
        return bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save))
    if a.frames:
        for f in map(int, a.frames.split(",")):
            n = next(i for i, (s, e) in enumerate(EP.SHOTS, 1) if s <= f <= e)
            S.frame_set(f)
            S.render.filepath = os.path.join(out, f"shot_{n:02d}", f"f_{f:04d}.png")
            bpy.ops.render.render(write_still=True)
    else:
        import glob
        for n in shots:
            for old in glob.glob(os.path.join(out, f"shot_{n:02d}", "f_*.png")):
                os.remove(old)  # buang frame lama (durasi shot bisa berubah)
            S.frame_start, S.frame_end = EP.SHOTS[n - 1]
            S.render.filepath = os.path.join(out, f"shot_{n:02d}", "f_")
            bpy.ops.render.render(animation=True)
    print("DONE ->", out)


main()
