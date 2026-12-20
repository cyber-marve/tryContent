import os
HERE = os.path.dirname(os.path.abspath(__file__))
BOB = os.environ.get("BOB_BIN", "bob")
PIPE = os.path.join(HERE, "parts", "rice_cooker.pipe")
GLB = os.path.join(HERE, "parts", "rice_cooker.glb")
STL = os.path.join(HERE, "parts", "rice_cooker.stl")

FPS, TOTAL = 24, 528
RES = {"preview": (540, 960), "final": (1080, 1920)}
SAMPLES = {"eevee": {"preview": 16, "final": 64}, "cycles": {"preview": 32, "final": 128}}
SHOTS = {1: (1, 72), 2: (73, 168), 3: (169, 264), 4: (265, 360), 5: (361, 456), 6: (457, 528)}

PAL = {"SLATE_BLUE": "#46607A", "CHARCOAL": "#2C2F33", "SIGNAL_RED": "#D63838",
       "CYAN_GLOW": "#38D9F5", "WOOD": "#8C6239"}

PARTS = ["base_housing", "pot_inner", "water", "pot_glow", "heating_plate",
         "magnet_ring", "spring_ring", "lever"]
PART_POS = {"base_housing": (0, 0, .8), "pot_inner": (0, 0, 1.9), "water": (0, 0, .4),
            "pot_glow": (0, 0, 1.36), "heating_plate": (0, 0, 1.2), "magnet_ring": (0, 0, .85),
            "spring_ring": (1.35, .3, .12), "lever": (1.35, .3, .6)}
PART_MAT = {"base_housing": "slate", "pot_inner": "steel", "water": "water", "pot_glow": "glow",
            "heating_plate": "plate", "magnet_ring": "magnet", "spring_ring": "steel", "lever": "red"}
PART_DIMS = {"base_housing": ("cyl", 1.8, 1.6), "pot_inner": ("cyl", 1.45, 1.3),
             "water": ("cyl", 1.33, .8), "pot_glow": ("cyl", 1.3, .02),
             "heating_plate": ("cyl", 1.2, .1), "magnet_ring": ("cyl", .9, .2),
             "spring_ring": ("cyl", .32, .07), "lever": ("box", .6, .12, .12)}

# (x, y), yaw
CHARS = {"banny": ((-3.4, -2.0), .5), "sondy": ((-2.0, -2.4), .4), "labby": ((-.2, -2.7), 0.0),
         "tinkie": ((1.9, -2.0), -.45), "hubby": ((3.5, -1.5), -.6)}
LASER_FROM, LASER_TO = (-2.0, -2.3, .7), (-.2, -.1, 1.3)
SPRING_XY, SPRING_N = (1.35, .3), 8

# camera: shot -> (start, end), each (frame, loc, target, lens)
CAMS = {
    1: ((1, (-3.2, -7.0, 2.2), (-2.4, -1.2, 1.4), 35), (72, (-2.6, -5.8, 2.0), (-1.8, -.8, 1.4), 38)),
    2: ((73, (-1.0, -7.2, 2.3), (-1.0, -.8, 1.4), 30), (168, (-.6, -5.2, 2.0), (-.3, -.3, 1.3), 34)),
    3: ((169, (1.4, -6.8, 2.6), (.8, -.4, 1.8), 30), (264, (1.2, -5.4, 2.4), (.9, -.3, 1.8), 34)),
    4: ((265, (.5, -5.2, .9), (.5, -.4, .7), 24), (360, (.6, -4.6, .8), (.7, -.4, .65), 24)),
    5: ((361, (.8, -4.9, 1.3), (.6, -.2, 1.0), 24), (456, (.9, -4.2, 1.5), (.8, -.2, 1.2), 26)),
    6: ((457, (0, -9.5, 2.6), (0, -.5, 1.3), 24), (528, (0, -12, 3.4), (0, -.5, 1.3), 24)),
}


def lin(c):
    return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4


def rgb(h, a=1.0):
    h = h.lstrip("#")
    return tuple(lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (a,)

# label di dalam adegan per bahasa (METABITS tetap nama merek)
LANGS = ["en", "id", "de", "ar"]
LABELS = {
    "en": {"cook": "COOK", "warm": "WARM", "temp": "100°C"},
    "id": {"cook": "MASAK", "warm": "HANGAT", "temp": "100°C"},
    "de": {"cook": "KOCHEN", "warm": "WARM", "temp": "100 °C"},
    "ar": {"cook": "طهي", "warm": "تدفئة", "temp": "100°م"},
}
# Arab: butuh font ber-glyph Arab (mis. Noto Sans Arabic .ttf); set env METABITS_FONT_AR
FONT_AR = os.environ.get("METABITS_FONT_AR", "")
