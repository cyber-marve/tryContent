"""python build_and_render.py --mode preview|final --shot all|1..6 --out DIR [--engine eevee|cycles]
Env: BOB_BIN (path ke bob), BLENDER_BIN (path ke blender)."""
import sys, os, math, random, subprocess, argparse

try:
    import bpy
    from mathutils import Vector
except ImportError:
    bpy = None
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import config as C

if bpy is None:  # launcher: jalankan ulang di dalam Blender headless
    sys.exit(subprocess.call([os.environ.get("BLENDER_BIN", "blender"), "-b", "-P",
                              os.path.abspath(__file__), "--"] + sys.argv[1:]))

PI = math.pi
S = M = None
LANG = "en"


# ---------- util ----------
def emp(loc=(0, 0, 0), par=None, name="e"):
    o = bpy.data.objects.new(name, None)
    S.collection.objects.link(o)
    o.location = loc
    o.parent = par
    return o


def mk(kind, loc=(0, 0, 0), sc=(1, 1, 1), rot=(0, 0, 0), mat=None, par=None, r=.5, d=1., t=.05):
    o = bpy.ops.mesh
    {"box": lambda: o.primitive_cube_add(size=1),
     "cyl": lambda: o.primitive_cylinder_add(radius=r, depth=d, vertices=32),
     "sph": lambda: o.primitive_uv_sphere_add(radius=r, segments=32, ring_count=16),
     "cone": lambda: o.primitive_cone_add(radius1=r, depth=d, vertices=32),
     "tor": lambda: o.primitive_torus_add(major_radius=r, minor_radius=t),
     "plane": lambda: o.primitive_plane_add(size=1)}[kind]()
    ob = bpy.context.active_object
    ob.location, ob.scale, ob.rotation_euler = loc, sc, rot
    if mat:
        ob.data.materials.append(mat)
    ob.parent = par
    return ob


def tr(key):
    s = C.LABELS[LANG][key]
    if LANG == "ar":
        try:
            import arabic_reshaper
            from bidi.algorithm import get_display
            s = get_display(arabic_reshaper.reshape(s))
        except ImportError:
            print("[lang] pip install arabic-reshaper python-bidi (di Python Blender) agar huruf Arab menyambung")
    return s


def txt(s, loc, size, mat, par, rot=(PI / 2, 0, 0), local=False):
    c = bpy.data.curves.new("t", "FONT")
    if local and LANG == "ar" and os.path.exists(C.FONT_AR):
        c.font = bpy.data.fonts.load(C.FONT_AR)
    c.body, c.size, c.align_x, c.align_y, c.extrude = s, size, "CENTER", "CENTER", .01
    ob = bpy.data.objects.new("t", c)
    S.collection.objects.link(ob)
    ob.location, ob.rotation_euler, ob.parent = loc, rot, par
    ob.data.materials.append(mat)
    return ob


def material(name, hexc, metal=0., rough=.5, emit=0., ecol=None, alpha=1.):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = C.rgb(hexc)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    b.inputs["Emission Color"].default_value = C.rgb(ecol or hexc)
    b.inputs["Emission Strength"].default_value = emit
    b.inputs["Alpha"].default_value = alpha
    if alpha < 1:
        for a, v in (("blend_method", "BLEND"), ("surface_render_method", "BLENDED")):
            try:
                setattr(m, a, v)
            except Exception:
                pass
    return m


def emi(m):
    return m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]


def kloc(o, f, v): o.location = v; o.keyframe_insert("location", frame=f)
def krot(o, f, v): o.rotation_euler = v; o.keyframe_insert("rotation_euler", frame=f)
def kscl(o, f, v): o.scale = (v,) * 3 if isinstance(v, (int, float)) else v; o.keyframe_insert("scale", frame=f)
def kem(m, f, v): i = emi(m); i.default_value = v; i.keyframe_insert("default_value", frame=f)


# ---------- bob ----------
def bake():
    if os.path.exists(C.GLB) and os.path.getmtime(C.GLB) >= os.path.getmtime(C.PIPE):
        return
    try:
        for out in (C.GLB, C.STL):
            subprocess.run([C.BOB, "eval", "--json", "--out", out, C.PIPE], check=True, capture_output=True)
    except Exception as e:
        print("[bob] gagal -> fallback primitif:", e)


def import_parts():
    if not os.path.exists(C.GLB):
        return {}
    before = set(bpy.data.objects)
    try:
        bpy.ops.import_scene.gltf(filepath=C.GLB)
    except Exception as e:
        print("[glb]", e)
        return {}
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    for o in meshes:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
    for o in new:
        if o.type != "MESH":
            bpy.data.objects.remove(o)
    found = {}
    for n in C.PARTS:
        for o in meshes:
            if n in o.name.lower() and o not in found.values():
                found[n] = o
                break
    if not found and len(meshes) == len(C.PARTS):
        found = dict(zip(C.PARTS, meshes))
    for o in meshes:
        if o not in found.values():
            bpy.data.objects.remove(o)
    return found


# ---------- karakter (procedural, tanpa wajah organik) ----------
def banny():
    r = emp()
    mk("box", (0, 0, .75), (1, .9, 1), mat=M["slate"], par=r)
    for s in (-1, 1):
        mk("box", (s * .7, 0, .28), (.35, 1.15, .55), mat=M["char"], par=r)
    mk("box", (0, -.46, .8), (.62, .02, .2), mat=M["white"], par=r)
    txt("METABITS", (0, -.48, .8), .11, M["char"], r)
    mk("box", (0, .25, 1.35), (.9, .5, .04), rot=(-.45, 0, 0), mat=M["solar"], par=r)
    h = emp((0, 0, 1.35), r)
    mk("box", (0, 0, .3), (.85, .7, .6), mat=M["slate"], par=h)
    mk("cyl", (0, -.45, .3), rot=(PI / 2, 0, 0), mat=M["char"], par=h, r=.27, d=.3)
    mk("cyl", (0, -.61, .3), rot=(PI / 2, 0, 0), mat=M["cyan"], par=h, r=.18, d=.02)
    mk("cyl", (.32, .1, .9), mat=M["char"], par=h, r=.015, d=.6)
    a = emp((.62, -.25, 1.0), r)
    mk("cyl", (0, -.2, 0), rot=(PI / 2, 0, 0), mat=M["char"], par=a, r=.03, d=.4)
    mk("tor", (0, -.5, 0), rot=(PI / 2, 0, 0), mat=M["char"], par=a, r=.16, t=.025)
    mk("cyl", (0, -.5, 0), rot=(PI / 2, 0, 0), mat=M["glass"], par=a, r=.15, d=.01)
    return r, dict(head=h, arm=a)


def labby():
    r = emp()
    mk("sph", (0, 0, 1.35), mat=M["slate"], par=r, r=.65)
    mk("cyl", (0, -.58, 1.35), rot=(PI / 2, 0, 0), mat=M["char"], par=r, r=.3, d=.2)
    mk("cyl", (0, -.69, 1.35), rot=(PI / 2, 0, 0), mat=M["cyan"], par=r, r=.2, d=.02)
    for s in (-1, 1):
        mk("sph", (s * .7, 0, 1.35), (.5, 1, 1), mat=M["char"], par=r, r=.25)
    mk("cyl", (0, 0, .08), mat=M["char"], par=r, r=.6, d=.14)
    mk("tor", (0, 0, .16), mat=M["red"], par=r, r=.5, t=.02)
    mk("cyl", (0, .2, 2.05), mat=M["char"], par=r, r=.012, d=.5)
    hp = emp((0, -.9, 1.1), r)
    mk("plane", (0, 0, 0), (1.3, .8, 1), rot=(PI / 2, 0, 0), mat=M["holo"], par=hp)
    bars = [mk("box", (-.4 + i * .27, -.02, -.15), (.12, .02, .4), mat=M["cyan"], par=hp) for i in range(4)]
    mg = mk("tor", (0, -.02, .2), rot=(PI / 2, 0, 0), mat=M["cyan"], par=hp, r=.17, t=.04)
    return r, dict(holo=hp, bars=bars, mag=mg)


def hubby():
    r = emp()
    mk("box", (0, 0, .85), (.9, .7, 1.0), mat=M["slate"], par=r)
    for s in (-1, 1):
        mk("cyl", (s * .55, 0, .3), rot=(0, PI / 2, 0), mat=M["char"], par=r, r=.3, d=.25)
    mk("box", (0, -.36, .8), (.65, .02, .4), mat=M["cyan"], par=r)
    mk("box", (0, -.36, 1.2), (.6, .02, .12), mat=M["white"], par=r)
    txt("METABITS", (0, -.38, 1.2), .09, M["char"], r)
    mk("box", (0, 0, 1.65), (.95, .55, .45), mat=M["slate"], par=r)
    mk("box", (0, -.28, 1.65), (.75, .02, .28), mat=M["cyan"], par=r)
    mk("cyl", (.4, .1, 2.1), mat=M["char"], par=r, r=.012, d=.7)
    dish = emp((-.2, 0, 1.95), r)
    mk("cone", (0, 0, .1), (1, 1, .3), rot=(PI, 0, 0), mat=M["steel"], par=dish, r=.35, d=.3)
    mk("cyl", (0, 0, .0), mat=M["char"], par=dish, r=.03, d=.2)
    return r, dict(dish=dish)


def tinkie():
    r = emp()
    for s in (-1, 1):
        mk("box", (s * .5, 0, .3), (.4, 1.2, .6), mat=M["char"], par=r)
    mk("cyl", (0, 0, 1.05), mat=M["slate"], par=r, r=.55, d=.9)
    mk("sph", (0, 0, 1.65), mat=M["slate"], par=r, r=.5)
    mk("box", (0, -.42, 1.65), (.6, .15, .22), mat=M["char"], par=r)
    mk("box", (0, -.56, 1.1), (.5, .02, .14), mat=M["white"], par=r)
    txt("METABITS", (0, -.58, 1.1), .08, M["char"], r)
    mk("box", (0, -.56, .85), (.2, .02, .06), rot=(0, 0, 0), mat=M["red"], par=r)
    mk("cyl", (0, .62, 1.2), mat=M["char"], par=r, r=.25, d=.5)
    for i, a in enumerate((-.4, 0, .4)):
        mk("box", (a * .35, .62, 1.55), (.05, .03, .5), rot=(0, a, 0), mat=M["steel"], par=r)
    arms = []
    for s in (1, -1):
        a = emp((s * .65, 0, 1.3), r)
        mk("cyl", (0, 0, -.35), mat=M["steel"], par=a, r=.09, d=.7)
        arms.append(a)
    mk("cyl", (0, -.02, -.85), mat=M["red"], par=arms[0], r=.03, d=.3)
    mk("box", (0, 0, -.85), (.06, .03, .4), mat=M["steel"], par=arms[1])
    mk("tor", (0, 0, -1.08), rot=(PI / 2, 0, 0), mat=M["steel"], par=arms[1], r=.07, t=.025)
    return r, dict(arm_r=arms[0], arm_l=arms[1])


def sondy():
    r = emp()
    mk("cyl", (0, 0, 1.1), mat=M["slate"], par=r, r=.55, d=.9)
    for s in (-1, 1):
        mk("cyl", (s * .62, 0, 1.1), rot=(0, PI / 2, 0), mat=M["char"], par=r, r=.22, d=.2)
    mk("cyl", (.7, 0, 1.1), rot=(0, PI / 2, 0), mat=M["red"], par=r, r=.1, d=.14)
    mk("box", (0, -.56, 1.1), (.4, .02, .12), mat=M["white"], par=r)
    txt("METABITS", (0, -.58, 1.1), .07, M["char"], r)
    for k in range(4):
        a = PI / 4 + k * PI / 2
        v = Vector((math.cos(a) * .55, math.sin(a) * .55, -.9)).normalized()
        st = Vector((math.cos(a) * .4, math.sin(a) * .4, .75))
        mk("cyl", tuple(st + v * .45), rot=tuple(v.to_track_quat("Z", "Y").to_euler()),
           mat=M["slate"], par=r, r=.06, d=.9)
        mk("sph", tuple(st + v * .9), mat=M["char"], par=r, r=.08)
    h = emp((0, 0, 1.6), r)
    mk("cyl", (-.15, -.1, .25), rot=(PI / 2, 0, 0), mat=M["slate"], par=h, r=.22, d=.4)
    mk("cyl", (-.15, -.31, .25), rot=(PI / 2, 0, 0), mat=M["glass"], par=h, r=.17, d=.02)
    mk("box", (.25, 0, .2), (.22, .2, .2), mat=M["char"], par=h)
    mk("sph", (.25, -.11, .2), mat=M["red"], par=h, r=.05)
    mk("cyl", (.4, .1, .6), mat=M["char"], par=h, r=.012, d=.6)
    return r, dict(head=h)


def drone(x, y, z):
    r = emp((x, y, z))
    mk("sph", (0, 0, 0), (1, 1, .6), mat=M["char"], par=r, r=.22)
    mk("cyl", (0, 0, -.14), mat=M["cyan"], par=r, r=.06, d=.02)
    rot = []
    for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        p = emp((sx * .3, sy * .3, .08), r)
        mk("cyl", (0, 0, 0), mat=M["steel"], par=p, r=.12, d=.01)
        mk("box", (0, 0, .01), (.3, .03, .012), mat=M["red"], par=p)
        rot.append(p)
    return r, rot


# ---------- scene ----------
def build_scene(engine, mode):
    global S, M
    bpy.ops.wm.read_factory_settings(use_empty=True)
    S = bpy.context.scene
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    P = C.PAL
    M = {"slate": material("slate", P["SLATE_BLUE"], .3, .5), "char": material("char", P["CHARCOAL"], .4, .45),
         "red": material("red", P["SIGNAL_RED"], 0, .4, emit=0.3), "cyan": material("cyan", P["CYAN_GLOW"], 0, .3, 3),
         "wood": material("wood", P["WOOD"], 0, .65), "dwood": material("dwood", "#5E4125", 0, .8),
         "steel": material("steel", "#B8BEC6", 1, .3), "white": material("white", "#D8DCE0", 0, .4),
         "solar": material("solar", "#1B2A4A", .6, .2), "glass": material("glass", P["CYAN_GLOW"], 0, .05, .4, alpha=.35),
         "holo": material("holo", P["CYAN_GLOW"], 0, .1, 1.2, alpha=.25),
         "water": material("water", "#7FB8E0", 0, .05, 0, alpha=.4), "glow": material("glow", "#FF6A00", 0, .5, 0),
         "plate": material("plate", "#555B63", 1, .4, 0, ecol="#FF6A00"), "magnet": material("magnet", "#8A8F96", 1, .35, 0, ecol=P["CYAN_GLOW"]),
         "orange": material("orange", "#FF8A1F", 0, .5, 3), "bub": material("bub", "#EAF6FF", 0, .1, 0, alpha=.6),
         "steam": material("steam", "#F2F2F2", 0, 1, 0, alpha=.35), "sun": material("sun", "#FFD9A0", 0, 1, 6)}
    s = S.render
    s.resolution_x, s.resolution_y = C.RES[mode]
    s.resolution_percentage, s.fps = 100, C.FPS
    s.image_settings.file_format = "PNG"
    if engine == "cycles":
        s.engine = "CYCLES"
        S.cycles.samples = C.SAMPLES["cycles"][mode]
    else:
        for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
            try:
                s.engine = e
                break
            except TypeError:
                pass
        for a in ("taa_render_samples",):
            try:
                setattr(S.eevee, a, C.SAMPLES["eevee"][mode])
            except Exception:
                pass
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value, bg.inputs[1].default_value = C.rgb("#4A3624"), .6
    S.world = w
    # workshop kayu
    mk("box", (0, 0, -.1), (30, 30, .2), mat=M["wood"])
    mk("box", (0, 8, 4), (30, .3, 10), mat=M["dwood"])
    mk("box", (-9, 0, 4), (.3, 30, 10), mat=M["dwood"])
    mk("plane", (-4, 7.8, 3.8), (3, 2.2, 1), rot=(PI / 2, 0, 0), mat=M["sun"])
    for i in range(3):
        mk("box", (5 + i * 1.2, 7.4, 1 + i * .4), (1, .8, 1.2 + i * .8), mat=M["char"])
    foc = emp((0, 0, 1.3), name="focus")

    def light(kind, loc, e, col, size=4):
        d = bpy.data.lights.new(kind, kind.upper())
        d.energy, d.color = e, col
        if kind == "area":
            d.size = size
        o = bpy.data.objects.new(kind, d)
        S.collection.objects.link(o)
        o.location = loc
        if kind == "area":
            c = o.constraints.new("TRACK_TO")
            c.target, c.track_axis, c.up_axis = foc, "TRACK_NEGATIVE_Z", "UP_Y"

    light("area", (-3, -6, 6), 900, (1, .82, .6), 5)
    light("area", (5, -5, 3), 300, (.6, .85, 1), 4)
    light("point", (0, 3, 4), 400, (1, .75, .5))
    light("point", (0, -2, .5), 120, (.4, .8, 1))
    return foc


def cooker():
    ck = emp(name="COOK")
    imp = import_parts()
    P = {}
    for n in C.PARTS:
        if n in imp:
            o = imp[n]
        else:
            k = C.PART_DIMS[n]
            o = mk("cyl", r=k[1], d=k[2]) if k[0] == "cyl" else mk("box", sc=k[1:])
        o.parent = ck
        o.location = C.PART_POS[n]
        o.data.materials.clear()
        o.data.materials.append(M[C.PART_MAT[n]])
        P[n] = o
    wp = emp((0, 0, 1.35), ck, "water_pivot")
    P["water"].parent, P["water"].location = wp, (0, 0, .4)
    sp = P["spring_ring"]
    rings = [sp]
    for i in range(1, C.SPRING_N):
        c = sp.copy()
        S.collection.objects.link(c)
        c.parent = ck
        rings.append(c)
    for i, c in enumerate(rings):
        c.rotation_euler = (.12 * (-1) ** i, 0, 0)
    # indikator + label
    cook = mk("sph", (1.55, -.14, 1.4), mat=material("cook", C.PAL["SIGNAL_RED"], 0, .3, 6), par=ck, r=.07)
    warm = mk("sph", (1.55, -.14, 1.2), mat=material("warm", C.PAL["CYAN_GLOW"], 0, .3, 0), par=ck, r=.07)
    txt(tr("cook"), (1.28, -.12, 1.4), .09, M["red"], ck, local=True)
    txt(tr("warm"), (1.28, -.12, 1.2), .09, M["cyan"], ck, local=True)
    return ck, P, wp, rings, cook, warm


def animate(ck, P, wp, rings, cook, warm):
    rnd = random.Random(7)
    sx, sy = C.SPRING_XY
    # karakter
    CH = {}
    for n, fn in (("banny", banny), ("labby", labby), ("hubby", hubby), ("tinkie", tinkie), ("sondy", sondy)):
        r, h = fn()
        (x, y), yaw = C.CHARS[n]
        r.location, r.rotation_euler = (x, y, 0), (0, 0, yaw)
        CH[n] = (r, h)
        amp = .08 if n == "labby" else .03
        for f in range(1, C.TOTAL + 2, 24):
            kloc(r, f, (x, y, amp if (f // 24) % 2 else 0))
    # banny
    r, h = CH["banny"]
    krot(h["head"], 1, (0, 0, 0)); krot(h["head"], 36, (.2, .35, 0)); krot(h["head"], 72, (.2, .35, 0))
    krot(h["arm"], 1, (.4, 0, 0)); krot(h["arm"], 40, (-.4, 0, 0)); krot(h["arm"], 72, (-.4, 0, 0))
    kloc(r, 1, (-3.4, -2.0, 0)); kloc(r, 72, (-3.0, -1.7, 0))
    kloc(r, 73, (-3.0, -1.7, 0)); kloc(r, 168, (-3.0, -1.7, 0)); kloc(r, 169, (-3.4, -2.0, 0))
    # laser sondy + titik panas
    E, T = Vector(C.LASER_FROM), Vector(C.LASER_TO)
    v = T - E
    laser = mk("cyl", tuple((E + T) / 2), rot=tuple(v.to_track_quat("Z", "Y").to_euler()), mat=material("laser", C.PAL["SIGNAL_RED"], 0, .3, 12), r=.02, d=v.length)
    dot = mk("sph", tuple(T), mat=laser.data.materials[0], r=.07)
    for o in (laser, dot):
        kscl(o, 1, .001); kscl(o, 83, .001); kscl(o, 90, 1); kscl(o, 168, 1); kscl(o, 169, .001)
    # teks 100C
    t100 = txt(tr("temp"), (-.2, -1.4, 3.1), .55, material("t100", C.PAL["SIGNAL_RED"], 0, .4, 5), None, rot=(PI / 2, 0, 0), local=True)
    kscl(t100, 1, .001); kscl(t100, 105, .001); kscl(t100, 118, 1); kscl(t100, 168, 1); kscl(t100, 169, .001)
    # air + gelembung
    kscl(wp, 1, (1, 1, 1)); kscl(wp, 120, (1, 1, 1)); kscl(wp, 168, (1, 1, .4)); kscl(wp, 200, (1, 1, .02))
    for _ in range(16):
        bx, by = rnd.uniform(-.9, .9), rnd.uniform(.1, .9)
        b = mk("sph", (bx, by, 1.45), mat=M["bub"], r=.07)
        f0 = 73 + rnd.randint(0, 15)
        kscl(b, 1, .001)
        while f0 + 18 < 168:
            kloc(b, f0, (bx, by, 1.45)); kscl(b, f0, .001)
            kloc(b, f0 + 9, (bx + .03, by, 1.8)); kscl(b, f0 + 9, 1)
            kloc(b, f0 + 18, (bx, by, 2.1)); kscl(b, f0 + 18, .001)
            f0 += 18 + rnd.randint(0, 6)
    # panas oranye
    for m, vals in ((P["pot_glow"].data.materials[0], (0, 0, 1, 3, 9, 9, 4, 2, 0)),
                    (P["heating_plate"].data.materials[0], (0, 0, 1, 3, 6, 6, 3, 1, 0))):
        for f, s_ in zip((1, 73, 100, 168, 200, 264, 300, 360, 420), vals):
            kem(m, f, s_)
    # uap
    for _ in range(14):
        x0, y0 = rnd.uniform(-.8, .8), rnd.uniform(.1, .9)
        st = mk("sph", (x0, y0, 2.6), mat=M["steam"], r=.25)
        f0 = 169 + rnd.randint(0, 40)
        kscl(st, 1, .001); kloc(st, f0, (x0, y0, 2.6)); kscl(st, f0, .001)
        kloc(st, f0 + 30, (x0 + .2, y0, 3.6)); kscl(st, f0 + 30, 1.2)
        kloc(st, f0 + 55, (x0 + .4, y0, 4.8)); kscl(st, f0 + 55, .001)
    # pot sinar-X: magnet melemah
    mm = P["magnet_ring"].data.materials[0]
    for f, s_ in ((1, 0), (264, 0), (265, 4), (360, .4), (456, .2)):
        kem(mm, f, s_)
    # holo labby
    r, h = CH["labby"]
    kscl(h["holo"], 1, .001); kscl(h["holo"], 264, .001); kscl(h["holo"], 285, 1); kscl(h["holo"], 360, 1); kscl(h["holo"], 372, .001)
    for b in h["bars"]:
        kscl(b, 285, (.12, .02, .4)); kscl(b, 360, (.12, .02, .1))
    kscl(h["mag"], 285, 1); kscl(h["mag"], 360, .6)
    # tinkie
    r, h = CH["tinkie"]
    krot(h["arm_l"], 1, (0, 0, 0)); krot(h["arm_l"], 169, (0, 0, 0)); krot(h["arm_l"], 200, (-1.0, 0, 0)); krot(h["arm_l"], 264, (-1.0, 0, 0)); krot(h["arm_l"], 280, (0, 0, 0))
    krot(h["arm_r"], 1, (0, 0, 0)); krot(h["arm_r"], 264, (0, 0, 0)); krot(h["arm_r"], 295, (-1.3, 0, 0)); krot(h["arm_r"], 360, (-1.3, 0, 0)); krot(h["arm_r"], 380, (0, 0, 0))
    x, y, z = r.location
    kloc(r, 169, (1.9, -2.0, 0)); kloc(r, 200, (1.3, -1.7, 0)); kloc(r, 264, (1.3, -1.7, 0)); kloc(r, 265, (1.9, -2.0, 0))
    # hubby dish
    kk = CH["hubby"][1]["dish"]
    krot(kk, 1, (0, 0, 0)); krot(kk, 528, (0, 0, 4 * PI))
    # pegas + tuas
    def spring(f, sp_):
        for i, c in enumerate(rings):
            kloc(c, f, (sx, sy, .12 + i * sp_))
    spring(1, .06); spring(360, .06); spring(400, .105); spring(528, .105)
    top = lambda s_: .12 + (C.SPRING_N - 1) * s_
    lv = P["lever"]
    kloc(lv, 1, (sx, sy, top(.06) + .06)); kloc(lv, 360, (sx, sy, top(.06) + .06))
    kloc(lv, 400, (sx, sy, top(.105) + .06)); kloc(lv, 528, (sx, sy, top(.105) + .06))
    # Cook merah -> Warm cyan
    for m, vals in ((cook.data.materials[0], (6, 6, 6, 0, 0)), (warm.data.materials[0], (0, 0, 0, 6, 6))):
        for f, s_ in zip((1, 360, 395, 410, 528), vals):
            kem(m, f, s_)
    # drone mini tanpa wajah
    for x, y, z in ((-1.8, 2.2, 2.4), (1.9, 2.6, 2.7)):
        d, rot = drone(x, y, z)
        for f in range(1, C.TOTAL + 2, 24):
            kloc(d, f, (x, y, z + (.1 if (f // 24) % 2 else 0)))
        for p in rot:
            krot(p, 1, (0, 0, 0)); krot(p, 528, (0, 0, 60 * PI))
    return CH


def camera(foc):
    cd = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cd)
    S.collection.objects.link(cam)
    S.camera = cam
    tg = emp((0, 0, 1.3), name="cam_target")
    c = cam.constraints.new("TRACK_TO")
    c.target, c.track_axis, c.up_axis = tg, "TRACK_NEGATIVE_Z", "UP_Y"
    for n, keys in C.CAMS.items():
        for f, loc, tgt, lens in keys:
            kloc(cam, f, loc); kloc(tg, f, tgt)
            cd.lens = lens
            cd.keyframe_insert("lens", frame=f)


def main():
    global LANG
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["preview", "final"], default="preview")
    ap.add_argument("--shot", default="all", choices=["all"] + [str(i) for i in range(1, 7)])
    ap.add_argument("--out", default="out")
    ap.add_argument("--engine", choices=["eevee", "cycles"], default="eevee")
    ap.add_argument("--lang", choices=C.LANGS, default="en")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    LANG = a.lang
    bake()
    foc = build_scene(a.engine, a.mode)
    ck, P, wp, rings, cook, warm = cooker()
    animate(ck, P, wp, rings, cook, warm)
    camera(foc)
    out = os.path.join(os.path.abspath(a.out), a.lang)
    for n in (range(1, 7) if a.shot == "all" else [int(a.shot)]):
        S.frame_start, S.frame_end = C.SHOTS[n]
        S.render.filepath = os.path.join(out, f"shot_{n:02d}", "f_")
        bpy.ops.render.render(animation=True)
    print("DONE ->", out)


main()
