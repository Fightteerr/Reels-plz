# Pixel Science v2 EP21 - "How Long Is a Day on Other Planets?", engine G (RANKING LADDER), cycle 1 #3. Built from templates/v2.
# First G episode (baseline). Beats: hook (sunrise on Earth, alarm rings, John wakes) -> REWIND/SLOW
# -> push into the horizon, dissolve onto Earth on a ladder -> rungs JUPITER ~10 H / MARS ~25 H / MERCURY ~59 D / VENUS ~243 D
# -> payoff in the hook's framing on Venus (Sun creeps up in the west, calendar flips) -> stage-map save frame -> loop.
import math, subprocess, sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
for _p in (os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "engine"),
           "/home/claude/reels-plz/pixel-science/engine"):
    if os.path.exists(os.path.join(_p, "fx.py")):
        sys.path.insert(0, os.path.abspath(_p)); break
import fx

W, H = 180, 320          # pixel-art canvas
S = 6                    # upscale -> 1080x1920
FW, FH = W * S, H * S
FPS = 30
OUT = sys.argv[1] if len(sys.argv) > 1 else "video_noaudio.mp4"
STILLS = [float(x) for x in sys.argv[2:]]
COVER = os.environ.get("COVER")

# ---------------- palette (v2: bright, limited, saturated) ----------------
K = (24, 18, 30)            # dark outline
WHITE = (250, 250, 250)
CREAM = (250, 232, 200)     # indoor wall
CREAM2 = (240, 214, 176)
FLOOR = (196, 146, 104)
FLOOR2 = (170, 120, 84)
WOOD = (214, 156, 92)
WOOD2 = (160, 104, 58)
SKY = (120, 214, 250)
SKIN = (246, 196, 158)
SKIN2 = (222, 160, 124)
SHORTS = (52, 72, 150)
SHOE = (244, 244, 244)
SHOE2 = (190, 196, 214)
YEL = (255, 217, 61)
MINT = (95, 242, 200)
CYAN = (57, 198, 255)
CORAL = (255, 122, 122)
SHADE = (190, 196, 220)
GOG = (31, 181, 168); GOGL = (160, 255, 235); STRAP = (14, 94, 90)
PANTS = (42, 51, 88); JSHOE = (20, 24, 44); BLUSH = (255, 150, 140)
def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)

def clamp01(t):
    return max(0.0, min(1.0, t))

# ---------------- John sprite (NO NECK - head sits on the shoulders) ----------------
JOHN = [
    "....KKKKKKKK....",
    "..KKSSSSSSSSKK..",
    ".KDGGGGDDGGGGDK.",
    "KSDGggGDDGggGDSK",
    "KSSGGGGSSGGGGSSK",
    "KSSSSSSSSSSSSSSK",
    "KSSSESSSSSSESSSK",
    "KSSSESSSSSSESSSK",
    "KSBBSSSSSSSSBBSK",
    ".KSSSSSMMSSSSSK.",
    "..KKKKKKKKKKKK..",
    ".KWWWWWccWWWWWK.",
    "KWWWWWWccWWWWWWK",
    "KWwWWWWWWWWWWwWK",
    "KSwWWWWWWWWWWwSK",
    ".KWWWWWWWWWWWWK.",
    ".KWWWWWKKWWWWWK.",
    "..KPPK....KPPK..",
    "..KOOK....KOOK..",
    "..KKKK....KKKK..",
]
CMAP = {"K": K, "S": SKIN, "D": STRAP, "G": GOG, "g": GOGL, "E": K, "B": BLUSH,
        "M": (170, 60, 70), "W": WHITE, "w": SHADE, "c": CYAN, "P": PANTS, "O": JSHOE}

def draw_john(px, x0, y0, s=2, face="neutral"):
    g = [list(r) for r in JOHN]
    if face == "surprised":
        for r in (5, 6, 7):
            g[r][3] = "E"; g[r][4] = "E"; g[r][11] = "E"; g[r][12] = "E"
        g[9] = list(".KSSSSSKKSSSSSK.")
    elif face == "smile":
        g[8] = list("KSBBSSMSSMSSBBSK")
        g[9] = list(".KSSSSSMMSSSSSK.")
    for r, row in enumerate(g):
        for c, ch in enumerate(row):
            if ch != ".":
                px.rectangle([x0 + c * s, y0 + r * s, x0 + c * s + s - 1, y0 + r * s + s - 1], fill=CMAP[ch])

# ---------------- fonts / text ----------------
_here = os.path.dirname(os.path.abspath(__file__))
SILK = os.path.join(_here, "..", "..", "engine", "Silkscreen-Regular.ttf")
if not os.path.exists(SILK):
    SILK = "/home/claude/reels-plz/pixel-science/engine/Silkscreen-Regular.ttf"
POP = "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
_fc = {}
def font(p, s):
    k = (p, s)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(p, s)
    return _fc[k]

# ---------------- narration timing & subtitles ----------------
# <<< EPISODE: <= 35 words, one sentence per stage, nothing over the hook/replay (0-3 s).
DUR = 26.0
VO = [  # id, start, subtitle words, keyword set
    ("N2-1", 3.15, "A day is one spin.", {"one", "spin."}),
    ("N3-1", 5.25, "Jupiter: about ten hours.", {"ten", "hours."}),
    ("N3-2", 8.25, "Mars: about twenty-five, almost ours.", {"twenty-five,", "ours."}),
    ("N3-3", 11.25, "Mercury: about fifty-nine Earth days.", {"fifty-nine"}),
    ("N3-4", 14.25, "Venus: two hundred forty-three days.", {"forty-three", "days."}),
    ("N4-1", 17.70, "Longer than its year!", {"Longer", "year!"}),
    ("N4-2", 19.50, "And its Sun rises in the west.", {"west."}),
]
DURS = json.load(open("vo/durs.json"))
SPOKEN_LEN = {}
WORDS = []   # (t0, t1, word, is_kw, line_idx)
for li, (vid, st, txt, kws) in enumerate(VO):
    ws = txt.split()
    wts = [SPOKEN_LEN.get(w, len(w.strip(",.!?:"))) + 2 for w in ws]
    dd = DURS[vid] - 0.12
    tot = sum(wts); acc = st + 0.06
    for w, wt in zip(ws, wts):
        dt = dd * wt / tot
        WORDS.append((acc, acc + dt, w, w in kws, li))
        acc += dt

CHUNKS = []
for li in range(len(VO)):
    lw = [w for w in WORDS if w[4] == li]
    cur = []
    for w in lw:
        if cur and (len(cur) >= 4 or sum(len(x[2]) + 1 for x in cur) + len(w[2]) > 22):
            CHUNKS.append(cur); cur = []
        cur.append(w)
        if w[2][-1] in ".!?:,":
            CHUNKS.append(cur); cur = []
    if cur:
        CHUNKS.append(cur)

# v2 fixed beats (seconds)
T_HIT = 0.45                 # <<< EPISODE: sun pops over the hill + alarm rings
HOOK_END, REW_END, SLOW_END = 1.5, 2.1, 3.0
KEY = (0.25, 0.85)
T_SLOWHIT = REW_END + (T_HIT - KEY[0]) / (KEY[1] - KEY[0]) * (SLOW_END - REW_END)
ENTER_END = 5.0
ST = [5.0, 8.0, 11.0, 14.0]  # JUPITER / MARS / MERCURY / VENUS (rungs, short -> long)
PAY = 17.0
SAVE = 22.0
LOOP = 24.5
CUTS = [SAVE, LOOP]
# ---------------- scenes ----------------
GRASS = (104, 204, 92); GRASS2 = (70, 160, 70)
DAWN = (255, 196, 170)
SUN = (255, 214, 60); SUN2 = (255, 160, 40)
CLOCKR = (230, 60, 60)
VSKY = (250, 216, 150); VSKY2 = (240, 190, 120); VGND = (196, 120, 70); VGND2 = (160, 90, 54)
SPACE = (150, 176, 246); SPACE2 = (130, 156, 236)
RAIL = (214, 156, 92); RAIL2 = (160, 104, 58)

def hill_bg(venus=False):
    img = Image.new("RGB", (W, H), VSKY if venus else SKY)
    d = ImageDraw.Draw(img)
    if not venus:   # cloud
        for cx, cy, r in ((40, 60, 10), (52, 55, 13), (66, 61, 9)):
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=WHITE)
    else:           # thick haze bands
        for y in range(30, 200, 26):
            d.rectangle([0, y, W, y + 6], fill=VSKY2)
    g, g2 = (VGND, VGND2) if venus else (GRASS, GRASS2)
    d.ellipse([-60, 226, 240, 420], fill=g, outline=K)     # hill
    d.rectangle([0, 262, W, H], fill=g)
    for x in range(6, W, 14):
        y = 250 + int(10 * abs(math.sin(x / 30)))
        d.rectangle([x, y, x + 2, y + 2], fill=g2)
    return img
HILL = hill_bg(False)
VHILL = hill_bg(True)
HORIZON = 232

def draw_sun(d, x, y, r=17, rays=0.0):
    if rays > 0:
        for a in range(0, 360, 30):
            rr = r + 4 + int(10 * rays)
            x1 = x + rr * math.cos(math.radians(a)); y1 = y + rr * math.sin(math.radians(a))
            d.line([(x, y), (x1, y1)], fill=YEL, width=2)
    d.ellipse([x - r, y - r, x + r, y + r], fill=SUN, outline=SUN2)
    d.rectangle([x - r // 2, y - r // 2, x - r // 2 + 3, y - r // 2 + 3], fill=WHITE)

def draw_clock(d, x, y, ring=False, t=0.0):
    j = (1 if int(t * 30) % 2 else -1) if ring else 0
    x += j
    d.ellipse([x - 3, y - 15, x + 3, y - 9], fill=CLOCKR, outline=K)
    d.ellipse([x + 9, y - 15, x + 15, y - 9], fill=CLOCKR, outline=K)
    d.ellipse([x - 2, y - 12, x + 14, y + 4], fill=CLOCKR, outline=K)
    d.ellipse([x + 1, y - 9, x + 11, y + 1], fill=WHITE, outline=K)
    d.line([(x + 6, y - 4), (x + 6, y - 8)], fill=K); d.line([(x + 6, y - 4), (x + 9, y - 4)], fill=K)
    d.rectangle([x, y + 4, x + 2, y + 6], fill=K); d.rectangle([x + 10, y + 4, x + 12, y + 6], fill=K)
    if ring:
        for k in range(3):
            r = 10 + k * 4
            d.arc([x + 6 - r, y - 4 - r, x + 6 + r, y - 4 + r], 200, 250, fill=K)
            d.arc([x + 6 - r, y - 4 - r, x + 6 + r, y - 4 + r], 290, 340, fill=K)

SUN_X = 132
def sun_y(src):
    # frame 0: sun already peeking; pops up fast at T_HIT
    if src < T_HIT:
        return HORIZON + 6 - 10 * ease(src / T_HIT)
    return HORIZON - 4 - 42 * ease((src - T_HIT) / 0.35)

def scene_hook(src, john=True):
    img = HILL.copy()
    sy = sun_y(src)
    k = clamp01((src - T_HIT) / 0.3)
    sky = mix(DAWN, (255, 236, 170), k / 0.5) if k < 0.5 else mix((255, 236, 170), SKY, (k - 0.5) / 0.5)
    img = Image.new("RGB", (W, H), sky)
    base = HILL.copy()
    arr = np.asarray(base).copy()
    mask = np.all(arr == np.array(SKY, np.uint8), axis=2)
    arr[mask] = sky
    img = Image.fromarray(arr)
    d = ImageDraw.Draw(img)
    # sun behind the hill: draw then redraw hill top over it
    sun_layer = img.copy(); ds = ImageDraw.Draw(sun_layer)
    draw_sun(ds, SUN_X, int(sy), 17, clamp01((src - T_HIT) / 0.3) if src >= T_HIT else 0)
    hill_mask = Image.fromarray((~np.all(np.asarray(HILL) == np.array(SKY, np.uint8), axis=2)).astype(np.uint8) * 255)
    sun_layer.paste(img, (0, 0), hill_mask)
    img = sun_layer; d = ImageDraw.Draw(img)
    ring = src >= T_HIT
    draw_clock(d, 52, 252, ring, src)
    if john:
        draw_john(d, 8, 222, 2, "surprised" if src > T_HIT + 0.15 else "neutral")
        if src <= T_HIT + 0.15:          # sleeping: eyes closed (lines)
            d.rectangle([8 + 6, 222 + 12, 8 + 11, 222 + 13], fill=SKIN); d.rectangle([8 + 20, 222 + 12, 8 + 25, 222 + 13], fill=SKIN)
            d.rectangle([8 + 6, 222 + 14, 8 + 11, 222 + 14], fill=K); d.rectangle([8 + 20, 222 + 14, 8 + 25, 222 + 14], fill=K)
            z = int(src * 4) % 3
            d.text((30, 206 - z * 3), "z", fill=WHITE)
    return img

def scene_venus(t):
    """Payoff: hook framing on Venus - the Sun creeps up on the OTHER side, the alarm keeps ringing, calendar flips."""
    u = clamp01((t - PAY) / (SAVE - PAY))
    img = VHILL.copy()
    sun_layer = img.copy(); ds = ImageDraw.Draw(sun_layer)
    draw_sun(ds, 48, int(HORIZON + 4 - 18 * u), 17, 0)
    hill_mask = Image.fromarray((~np.all(np.asarray(VHILL) == np.array(VSKY, np.uint8), axis=2) &
                                 ~np.all(np.asarray(VHILL) == np.array(VSKY2, np.uint8), axis=2)).astype(np.uint8) * 255)
    sun_layer.paste(img, (0, 0), hill_mask)
    img = sun_layer; d = ImageDraw.Draw(img)
    d.ellipse([86, 214, 116, 234], fill=VGND2, outline=K)     # rock
    draw_clock(d, 95, 208, True, t)
    # calendar flipping (time passing)
    cx, cy = 132, 200
    d.rectangle([cx, cy, cx + 30, cy + 30], fill=WHITE, outline=K)
    d.rectangle([cx, cy, cx + 30, cy + 8], fill=CLOCKR, outline=K)
    ph = (t * 6) % 1
    for i in range(3):
        d.rectangle([cx + 5 + i * 8, cy + 13, cx + 9 + i * 8, cy + 17], fill=SHADE)
        d.rectangle([cx + 5 + i * 8, cy + 21, cx + 9 + i * 8, cy + 25], fill=SHADE)
    fl = int(30 * ph)
    d.polygon([(cx, cy + 8), (cx + 30, cy + 8), (cx + 30, cy + 8 - fl // 2), (cx, cy + 8 - fl // 2)], fill=CREAM, outline=K)
    return img

# ---- the ladder (ranking): world 180 x 800, camera pans rung to rung ----
WH = 800
PX = 112
PL = {  # name: (world y, radius, spin speed rad/s (visual), colours for save card)
    "VENUS": (130, 20, -0.05, [(240, 210, 130), (220, 180, 100)]),
    "MERCURY": (250, 12, 0.10, [(170, 165, 160), (120, 115, 112)]),
    "MARS": (370, 14, 2.3, [(220, 110, 60), (170, 70, 40)]),
    "EARTH": (480, 18, 2.4, [(60, 140, 230), (90, 190, 80)]),
    "JUPITER": (610, 34, 5.5, [(240, 210, 160), (200, 140, 90)]),
}
RNG = np.random.default_rng(3)
STARS = [(int(RNG.uniform(0, W)), int(RNG.uniform(0, WH))) for _ in range(120)]

def planet_patch(name, r, phase):
    n = 2 * r + 1
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32)
    inside = xx ** 2 + yy ** 2 <= r * r
    rowr = np.sqrt(np.maximum(r * r - yy ** 2, 1e-3))
    lon = np.arcsin(np.clip(xx / rowr, -1, 1)) + phase
    lat = yy / r
    c = np.zeros((n, n, 3), np.float32)
    def put(m, col):
        c[m] = col
    if name == "JUPITER":
        band = np.floor((lat + 1) * 5).astype(int) % 3
        put(band == 0, (240, 214, 170)); put(band == 1, (206, 146, 96)); put(band == 2, (176, 110, 70))
        spot = ((lat - 0.35) ** 2 * 30 + ((np.mod(lon, 2 * np.pi) - 1.0) ** 2) * 4) < 1
        put(spot & inside, (226, 92, 64))
    elif name == "EARTH":
        put(inside, (60, 140, 230))
        land = (np.sin(lon * 2) + np.cos(lat * 3 + lon)) > 0.7
        put(land, (90, 190, 80)); put(np.abs(lat) > 0.85, (245, 250, 255))
    elif name == "MARS":
        put(inside, (222, 112, 62)); put(np.sin(lon * 3 + lat * 2) > 0.6, (170, 72, 42)); put(np.abs(lat) > 0.86, (250, 246, 240))
    elif name == "MERCURY":
        put(inside, (172, 166, 160)); put((np.sin(lon * 5) * np.cos(lat * 6)) > 0.55, (122, 116, 112))
    else:  # VENUS
        put(inside, (242, 212, 134)); put(np.sin(lat * 6 + lon * 1.5) > 0.3, (222, 182, 102))
    marker = (np.abs(np.sin((lon) / 2)) < 0.12) & (np.abs(lat) < 0.22) & (np.cos(lon - phase) > -2)
    put(marker & inside, (255, 255, 255))
    c *= np.where(xx > r * 0.45, 0.82, 1.0)[..., None]   # shade
    a = np.zeros((n, n), np.uint8); a[inside] = 255
    return Image.fromarray(c.clip(0, 255).astype(np.uint8)), Image.fromarray(a)

def ladder_world(t):
    img = Image.new("RGB", (W, WH), SPACE)
    d = ImageDraw.Draw(img)
    for i, (sx, sy) in enumerate(STARS):
        if (i + int(t * 3)) % 9 == 0:
            d.rectangle([sx - 1, sy, sx + 1, sy], fill=WHITE); d.rectangle([sx, sy - 1, sx, sy + 1], fill=WHITE)
        else:
            d.point((sx, sy), fill=WHITE if i % 3 else SPACE2)
    # ladder rails + rungs
    d.rectangle([14, 60, 19, WH], fill=RAIL, outline=K); d.rectangle([42, 60, 47, WH], fill=RAIL, outline=K)
    for y in range(80, WH, 22):
        d.rectangle([19, y, 42, y + 3], fill=RAIL2, outline=K)
    # crown at the top of the ladder
    d.polygon([(22, 50), (26, 40), (30, 48), (34, 38), (38, 48), (42, 40), (44, 50)], fill=YEL, outline=K)
    for name, (py, r, spd, cols) in PL.items():
        d.rectangle([47, py + r - 2, PX + r + 8, py + r + 4], fill=RAIL2, outline=K)   # shelf from the ladder
        patch, a = planet_patch(name, r, spd * t)
        img.paste(patch, (PX - r, py - r), a)
        d.ellipse([PX - r, py - r, PX + r, py + r], outline=K)
        if name == "EARTH":    # tiny home flag
            d.line([(PX, py - r), (PX, py - r - 10)], fill=K)
            d.rectangle([PX + 1, py - r - 10, PX + 7, py - r - 6], fill=CORAL, outline=K)
    return img

CAM = {"EARTH": 480 + 10, "JUPITER": 610 + 30, "MARS": 370 + 10, "MERCURY": 250 + 10, "VENUS": 130 + 20}
ORDER = ["JUPITER", "MARS", "MERCURY", "VENUS"]
def cam_y(t):
    if t < ST[0]:
        return CAM["EARTH"]
    prev = CAM["EARTH"]
    cy = prev
    for i, s in enumerate(ST):
        if t >= s:
            tgt = CAM[ORDER[i]]
            cy = prev + (tgt - prev) * ease((t - s) / 0.7)
            prev = tgt
    return cy

def scene_ladder(t, cy=None):
    cy = cam_y(t) if cy is None else cy
    top = int(min(max(cy - H / 2, 0), WH - H))
    return ladder_world(t).crop((0, top, W, top + H)), top

def pscreen(name, top):
    py = PL[name][0]
    return PX * S, (py - top) * S
# ---------------- camera ----------------
def view(img, z=1.0, c=(90, 160)):
    if z <= 1.0001:
        return img.resize((FW, FH), Image.NEAREST)
    w, h = W / z, H / z
    x0 = min(max(c[0] - w / 2, 0), W - w); y0 = min(max(c[1] - h / 2, 0), H - h)
    return img.resize((FW, FH), Image.NEAREST, box=(x0, y0, x0 + w, y0 + h))

HZ_PT = (SUN_X - 30, HORIZON - 6)
def frame_img(t):
    src = fx.replay_src(t, HOOK_END, REW_END, SLOW_END, KEY)
    if src is not None:
        return view(scene_hook(src), 1.0 + 0.03 * ease(t / 1.5)), None
    if t < ENTER_END:   # continuous push into the horizon -> dissolve at peak zoom -> pull back from Earth on the ladder
        u = (t - SLOW_END) / (ENTER_END - SLOW_END)
        if u < 0.5:
            return view(scene_hook(1.2), 1.0 + 3.0 * ease(u / 0.5) ** 1.5, HZ_PT), None
        lad, top = scene_ladder(t)
        ep = (PX, PL["EARTH"][0] - top)
        z = 1.0 + 3.0 * (1 - ease((u - 0.5) / 0.5))
        inside = view(lad, z, ep)
        if u < 0.62:
            outside = view(scene_hook(1.2), 4.0, HZ_PT)
            return Image.blend(outside, inside, ease((u - 0.5) / 0.12)), None
        return inside, None
    if t < PAY:
        st = max(i for i, s in enumerate(ST) if t >= s)
        lad, top = scene_ladder(t)
        return view(lad, 1.0), st
    if t < SAVE:   # payoff: dive into Venus, open on the hook's framing - but on Venus
        u = clamp01((t - PAY) / 1.0)
        if u < 0.55:
            lad, top = scene_ladder(t)
            return view(lad, 1.0 + 3.0 * ease(u / 0.55) ** 1.5, (PX, PL["VENUS"][0] - top)), None
        ven = view(scene_venus(t), 1.0 + 3.0 * (1 - ease((u - 0.55) / 0.45)) ** 1.5, (48, HORIZON - 10))
        if u < 0.7:
            lad, top = scene_ladder(t)
            return Image.blend(view(lad, 4.0, (PX, PL["VENUS"][0] - top)), ven, ease((u - 0.55) / 0.15)), None
        return ven, None
    if t < LOOP:
        return Image.new("RGB", (FW, FH), CREAM), None
    u = clamp01((t - LOOP) / (DUR - LOOP))   # loop: back to dawn on Earth, John asleep (= frame 0)
    return view(scene_hook(0.0), 1.0), None

# ---------------- overlays ----------------
def overlay(fr, t, st):
    d = ImageDraw.Draw(fr)
    if COVER:
        return fr
    if SLOW_END + 1.35 <= t < ENTER_END:
        top = int(min(max(cam_y(t) - H / 2, 0), WH - H))
        ex, ey = pscreen("EARTH", top)
        fx.callout(d, t, SLOW_END + 1.35, "1 SPIN = 1 DAY", (ex - 30, ey - 120), (420, 560), SILK, 54, CYAN)
    if st is not None:
        name = ORDER[st]
        top = int(min(max(cam_y(t) - H / 2, 0), WH - H))
        px, py = pscreen(name, top)
        tag, sub = [("~10 HOURS", "1 SPIN"), ("~25 HOURS", "EARTH: 24 H"),
                    ("~59 DAYS", "EARTH DAYS"), ("~243 DAYS", "#1 LONGEST")][st]
        fx.time_tag(d, t, ST[st], tag, SILK, sub)
        r = PL[name][1] * S
        fx.callout(d, t, ST[st] + 0.75, name, (px - int(r * 0.7), py + int(r * 0.7)), (380, py + r + 170), SILK, 58,
                   YEL if name == "VENUS" else WHITE)
    if PAY + 1.0 <= t < SAVE:
        fx.time_tag(d, t, PAY + 1.0, "1 DAY > 1 YEAR", SILK, "243 VS 225 DAYS", col=CORAL)
        if t >= PAY + 2.4:
            sy = HORIZON + 4 - 18 * clamp01((t - PAY) / (SAVE - PAY))
            fx.callout(d, t, PAY + 2.4, "RISES IN THE WEST", (48 * S + 60, int(sy) * S - 60), (420, 820), SILK, 52, YEL)
    if SAVE <= t < LOOP:
        fx.stage_map(fr, d, t, SAVE, "HOW LONG IS 1 DAY?", [
            (PL["JUPITER"][3], "~10 HOURS", "JUPITER"),
            (PL["MARS"][3], "~25 H (EARTH 24 H)", "MARS"),
            (PL["MERCURY"][3], "~59 EARTH DAYS", "MERCURY"),
            (PL["VENUS"][3], "~243 EARTH DAYS", "VENUS"),
        ], SILK, footer="VENUS: 1 DAY > 1 YEAR")
    else:
        fx.progress_bar(d, t, DUR)
        fx.subtitles(d, t, CHUNKS, font(POP, 74))
    return fr

FIRST = None
def frame(t):
    global FIRST
    img, st = frame_img(t)
    fr = img.convert("RGB")
    fr = fx.flash(fx.punch(fr, t, CUTS), t, CUTS)
    fr = fx.replay_fx(fr, t, SILK, HOOK_END, REW_END, SLOW_END)
    fr = overlay(fr, t, st)
    if t >= DUR - 0.4:
        if FIRST is None:
            FIRST = overlay(frame_img(0.0)[0].convert("RGB"), 0.0, None)
        fr = fx.loop_blend(fr, t, DUR, FIRST, 0.35)
    return fr

if STILLS:
    for ts in STILLS:
        frame(ts).save(f"still_{ts:05.2f}.png")
    sys.exit()

n = int(DUR * FPS)
p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{FW}x{FH}",
                      "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                      "-pix_fmt", "yuv420p", OUT], stdin=subprocess.PIPE)
for i in range(n):
    p.stdin.write(frame(i / FPS).tobytes())
p.stdin.close(); p.wait()
print("done", n)
