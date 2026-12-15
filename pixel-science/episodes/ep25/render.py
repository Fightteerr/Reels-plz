# Pixel Science EP25 (v2, engine B ZOOM) - "How Small Is an Atom?"
# Copy this folder for every new episode and rewrite the parts marked  # <<< EPISODE.
# v2 skeleton (keep it): 0-1.5 s hook with NO title (everyday moment already happening)
#   -> 1.5-3.0 s REWIND + SLOW replay of the hook (fx.replay_src / fx.replay_fx, channel signature)
#   -> 3.0-5.0 s one continuous zoom / cutaway into the subject (no hard cut)
#   -> 5-17 s 3-4 stages: top-left time/scale tag (fx.time_tag) + ONE noun callout at a time (fx.callout),
#      one motion per stage
#   -> 17-22 s payoff in the SAME framing as the hook (before/after at a glance)
#   -> 22-24.5 s still stage-map save frame (fx.stage_map, >= 1.5 s, nothing moves)
#   -> 24.5-26 s loop: the hook's start pose comes back and fx.loop_blend melts into frame 0.
# Mascot John (NO NECK) appears only in the hook and the loop ending, small. Bright backgrounds
# (cream indoors / cyan sky), side view, subject ~70% of the frame, cross-section style inside.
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
# episode colours  # <<< EPISODE
SHELL = (214, 64, 64); SHELL2 = (170, 40, 48); CAPC = (60, 90, 200); CAPC2 = (40, 60, 150)
COF = (120, 70, 40); COF2 = (96, 54, 30); AIRW = (255, 214, 170); VAC = (226, 230, 250); VAC2 = (200, 206, 236)
SILV = (206, 216, 232); SILV2 = (150, 160, 184); CORK = (210, 168, 112); CORK2 = (170, 128, 80)
HEAT = (255, 110, 40); RAY = (255, 170, 40); STEAM = (255, 255, 255); MUG = (240, 240, 240)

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

# episode colours  # <<< EPISODE
PLATE = (236, 240, 248); PLATE2 = (190, 198, 220); FRY = (255, 200, 70); FRY2 = (220, 150, 40)
SHK = (230, 236, 246); SHK2 = (176, 186, 210); LID = (170, 176, 196)
SALT = (252, 252, 255); SALT2 = (214, 226, 246); SALT3 = (176, 194, 226)
NA = (176, 96, 236); NA2 = (120, 60, 180); CL = (110, 214, 100); CL2 = (60, 160, 60)
CLOUD = (120, 214, 250); NUC = (255, 90, 70)

# ---------------- narration timing & subtitles ----------------
# <<< EPISODE: <= 35 words, one sentence per stage, nothing over 0-3 s.
DUR = 26.0
VO = [  # id, start, subtitle words, keyword set
    ("N1", 5.30, "One grain of salt is a tiny cube.", {"cube."}),
    ("N2", 9.30, "Inside, sodium and chlorine ions alternate in a grid.", {"sodium", "chlorine", "grid."}),
    ("N3", 13.30, "Each atom is mostly empty space.", {"empty", "space."}),
    ("N4", 17.70, "One grain holds about a billion billion atoms.", {"billion", "atoms."}),
    ("N5", 22.20, "Save the zoom map.", {"Save", "map."}),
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

T_HIT = 0.45                 # the big grain lands on the table and bounces
HOOK_END, REW_END, SLOW_END = 1.5, 2.1, 3.0
KEY = (0.25, 0.75)
T_SLOWHIT = REW_END + (T_HIT - KEY[0]) / (KEY[1] - KEY[0]) * (SLOW_END - REW_END)
ENTER_END = 5.0
ST = [5.0, 9.0, 13.0]        # SALT CUBE -> ION GRID -> ATOM
PAY = 17.0
SAVE = 22.0
LOOP = 24.5
CUTS = [SAVE, LOOP]

# ---------------- scenes ----------------
def kitchen_bg():
    img = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(img)
    for y in range(0, 232, 8):
        for x in range((y // 8) % 2 * 4, W, 8):
            d.point((x, y), fill=CREAM2)
    d.rectangle([110, 40, 166, 92], fill=SKY, outline=K)            # window
    d.line([(138, 40), (138, 92)], fill=K); d.line([(110, 66), (166, 66)], fill=K)
    d.ellipse([116, 46, 128, 58], fill=YEL)
    d.rectangle([0, 232, W, 244], fill=WOOD, outline=K)              # table top
    d.line([(0, 238), (W, 238)], fill=WOOD2)
    d.rectangle([0, 244, W, H], fill=FLOOR)
    for x in range(0, W, 24):
        d.line([(x, 244), (x - 10, H)], fill=FLOOR2)
    # plate of fries
    d.ellipse([88, 224, 168, 236], fill=PLATE, outline=K)
    d.ellipse([96, 226, 160, 233], fill=PLATE2)
    for i, (x, h, a) in enumerate([(102, 20, -2), (110, 26, 1), (118, 22, -1), (126, 28, 2), (134, 21, 0),
                                   (142, 24, 3), (150, 18, -2), (114, 16, 4), (138, 17, -3)]):
        d.polygon([(x, 230), (x + 5, 230), (x + 5 + a, 230 - h), (x + a, 230 - h)], fill=FRY, outline=K)
        d.line([(x + 4, 229), (x + 4 + a, 231 - h)], fill=FRY2)
    return img
KIT = kitchen_bg()

GRAIN = (60, 229)            # where the hero grain lands (canvas coords)
FALL = [((i * 37) % 23 - 11, (i * 0.137) % 1.0) for i in range(14)]

def shaker(d, x, y, tilt):
    # tilted salt shaker: body + lid, drawn as a polygon so the tilt reads
    c, s = math.cos(tilt), math.sin(tilt)
    def P(px, py):
        return (x + px * c - py * s, y + px * s + py * c)
    body = [P(-12, -30), P(12, -30), P(14, 18), P(-14, 18)]
    lid = [P(-11, 18), P(11, 18), P(9, 30), P(-9, 30)]
    d.polygon(body, fill=SHK, outline=K)
    d.polygon([P(4, -26), P(9, -26), P(10, 14), P(5, 14)], fill=SHK2)
    d.polygon(lid, fill=LID, outline=K)
    for k in (-5, 0, 5):
        hx, hy = P(k, 28)
        d.point((hx, hy), fill=K)
    # salt inside
    d.polygon([P(-11, -2), P(11, -2), P(13, 16), P(-13, 16)], fill=SALT)
    return P(0, 32)

def kitchen(t, shake=1.0, landed=False, bounce=0.0, salted=0.0, john=None):
    img = KIT.copy()
    d = ImageDraw.Draw(img)
    tilt = 0.35 + 0.18 * math.sin(t * 18) * shake
    hole = shaker(d, 112, 150 + 4 * math.sin(t * 18) * shake, tilt)
    if shake > 0:   # small grains raining onto the fries
        for dx, ph in FALL:
            p = (t * 1.6 + ph) % 1.0
            gx = hole[0] + dx * p; gy = hole[1] + 70 * p
            if gy < 228:
                d.rectangle([gx, gy, gx + 1, gy + 1], fill=SALT, outline=None)
                d.point((gx + 1, gy + 1), fill=SALT3)
    if salted > 0:
        for i in range(int(30 * salted)):
            gx = 100 + (i * 29) % 58; gy = 206 + (i * 13) % 24
            d.point((gx, gy), fill=SALT)
    # hero grain
    gx, gy = GRAIN
    if landed:
        by = gy - int(6 * bounce)
        d.rectangle([gx - 3, by - 6, gx + 3, by], fill=SALT, outline=K)
        d.rectangle([gx + 1, by - 4, gx + 2, by - 1], fill=SALT3); d.point((gx - 2, by - 5), fill=WHITE)
    if john:
        draw_john(d, 14, 192, 2, john)
    return img

def scene_hook(src):
    if src < T_HIT:   # the hero grain flies off the shaker towards the table
        img = kitchen(src, 1.0, False, 0.0, 0.0, "neutral")
        d = ImageDraw.Draw(img)
        u = src / T_HIT
        x = 104 + (GRAIN[0] - 104) * u; y = 176 + (GRAIN[1] - 4 - 176) * u * u
        d.rectangle([x - 3, y - 6, x + 3, y], fill=SALT, outline=K)
        return img
    k = src - T_HIT
    b = abs(math.sin(k * 9)) * math.exp(-k * 5)
    img = kitchen(src, 1.0, True, b, 0.0, "surprised")
    if k < 0.35:   # impact sparkle
        d = ImageDraw.Draw(img)
        r = int(4 + 18 * k)
        for a in range(8):
            ang = a * math.pi / 4
            d.point((GRAIN[0] + r * math.cos(ang), GRAIN[1] - 2 + r * math.sin(ang)), fill=YEL)
    return img

def bg_lab(col=CREAM, col2=CREAM2):
    img = Image.new("RGB", (W, H), col)
    d = ImageDraw.Draw(img)
    for y in range(0, H, 10):
        for x in range((y // 10) % 2 * 5, W, 10):
            d.point((x, y), fill=col2)
    return img, d

def scene_cube(t):
    img, d = bg_lab()
    d.rectangle([0, 236, W, H], fill=WOOD, outline=K)    # the table surface under the grain
    d.line([(0, 244), (W, 244)], fill=WOOD2)
    cx, cy, s = 90, 206, 40
    by = int(2 * math.sin(t * 2.4))
    top = [(cx, cy - s - 20 + by), (cx + s, cy - s + by), (cx, cy - s + 20 + by), (cx - s, cy - s + by)]
    left = [(cx - s, cy - s + by), (cx, cy - s + 20 + by), (cx, cy + 20 + by), (cx - s, cy + by)]
    right = [(cx + s, cy - s + by), (cx, cy - s + 20 + by), (cx, cy + 20 + by), (cx + s, cy + by)]
    d.polygon(left, fill=SALT2, outline=K); d.polygon(right, fill=SALT3, outline=K); d.polygon(top, fill=SALT, outline=K)
    for i in range(4):   # faint growth steps on the faces (hopper-crystal look)
        k = 8 + i * 8
        d.line([(cx - s + k * 0.2, cy - s + k + by), (cx - k * 0.1, cy - s + 20 + k + by)], fill=mix(SALT2, SALT3, 0.4))
    for i in range(3):   # glints sweeping across
        ph = (t * 0.6 + i / 3) % 1.0
        gx = int(cx - s + 2 * s * ph); gy = int(cy - s + by + 20 * abs(2 * ph - 1) - 20)
        d.rectangle([gx - 1, gy - 1, gx + 1, gy + 1], fill=WHITE)
    return img

LAT_DX = 24
def scene_lattice(t):
    img, d = bg_lab((236, 244, 255), (222, 232, 250))
    for r in range(-1, 15):
        for c in range(-1, 9):
            x = 90 + (c - 4) * LAT_DX; y = 160 + (r - 7) * LAT_DX   # (c=4, r=7) is a Cl ion at the centre
            jx = 0.8 * math.sin(t * 7 + r * 1.3 + c); jy = 0.8 * math.cos(t * 6 + c * 1.7 + r)
            if (r + c) % 2 == 1:
                rr = 9
                d.ellipse([x - rr + jx, y - rr + jy, x + rr + jx, y + rr + jy], fill=CL, outline=K)
                d.ellipse([x - 5 + jx, y - 6 + jy, x - 1 + jx, y - 2 + jy], fill=mix(CL, WHITE, 0.5))
            else:
                rr = 5
                d.ellipse([x - rr + jx, y - rr + jy, x + rr + jx, y + rr + jy], fill=NA, outline=K)
                d.point((x - 2 + jx, y - 2 + jy), fill=mix(NA, WHITE, 0.5))
    return img

CLOUD_PTS = []
_rng = np.random.default_rng(25)
for _ in range(900):
    rr = abs(_rng.normal(0, 30))
    a = _rng.uniform(0, 2 * math.pi)
    if rr < 74:
        CLOUD_PTS.append((rr, a))
def scene_atom(t):
    img, d = bg_lab((236, 244, 255), (222, 232, 250))
    cx, cy = 90, 160
    d.ellipse([cx - 74, cy - 74, cx + 74, cy + 74], fill=(214, 238, 252))
    for i, (rr, a) in enumerate(CLOUD_PTS):   # electron cloud shimmering
        aa = a + 0.25 * math.sin(t * 2 + i)
        if (i + int(t * 10)) % 3 == 0:
            continue
        d.point((cx + rr * math.cos(aa), cy + rr * math.sin(aa)), fill=mix(CLOUD, (60, 140, 220), rr / 74))
    d.ellipse([cx - 74, cy - 74, cx + 74, cy + 74], outline=mix(CLOUD, K, 0.3))
    for j in range(3):   # a few electron "flashes"
        ph = t * (1.3 + 0.4 * j) + j * 2.1
        ex = cx + (40 + 18 * j) * math.cos(ph); ey = cy + (40 + 18 * j) * math.sin(ph * 1.3)
        d.rectangle([ex - 1, ey - 1, ex + 1, ey + 1], fill=CYAN, outline=K)
    # nucleus: a single pixel speck (real ratio would be far smaller still)
    p = 0.5 + 0.5 * math.sin(t * 8)
    d.rectangle([cx - 1, cy - 1, cx + 1, cy + 1], fill=K)
    d.point((cx, cy), fill=mix(NUC, YEL, p))
    return img
# ---------------- camera ----------------
def view(img, z=1.0, c=(90, 160)):
    if z <= 1.0001:
        return img.resize((FW, FH), Image.NEAREST)
    w, h = W / z, H / z
    x0 = min(max(c[0] - w / 2, 0), W - w); y0 = min(max(c[1] - h / 2, 0), H - h)
    return img.resize((FW, FH), Image.NEAREST, box=(x0, y0, x0 + w, y0 + h))


KZ, KC = 1.35, (84, 176)
CUBE_C = (90, 196)
def frame_img(t):
    src = fx.replay_src(t, HOOK_END, REW_END, SLOW_END, KEY)
    if src is not None:
        return view(scene_hook(src), KZ + 0.03 * ease(t / 1.5), KC), None
    if t < ENTER_END:   # one continuous push-in onto the grain, dissolve into the big cube at peak zoom
        u = (t - SLOW_END) / (ENTER_END - SLOW_END)
        outside = view(kitchen(t, 0.0, True, 0.0, 0.6, None), KZ + 7.0 * ease(min(1, u / 0.7)) ** 1.8, (GRAIN[0], GRAIN[1] - 2))
        if u < 0.55:
            return outside, None
        inside = view(scene_cube(t), 2.2 - 1.2 * ease((u - 0.55) / 0.45), CUBE_C)
        return Image.blend(outside, inside, ease((u - 0.55) / 0.2)), None
    if t < PAY:
        st = max(i for i, s in enumerate(ST) if t >= s)
        if st == 0:
            return view(scene_cube(t), 1.0 + 0.05 * ease((t - ST[0]) / 4), CUBE_C), 0
        if st == 1:
            u = (t - ST[1]) / 0.8
            lat = view(scene_lattice(t), 1.0 + 0.08 * ease((t - ST[1] - 0.8) / 3.2), (90, 160))
            if u < 1:   # dive into the cube's face
                cube = view(scene_cube(t), 1.0 + 6.0 * ease(u) ** 1.6, (90, 170))
                if u < 0.45:
                    return cube, 1
                lat_in = view(scene_lattice(t), 1.8 - 0.8 * ease((u - 0.45) / 0.55), (90, 160))
                return Image.blend(cube, lat_in, ease((u - 0.45) / 0.3)), 1
            return lat, 1
        u = (t - ST[2]) / 0.8
        atom = view(scene_atom(t), 1.0 + 0.06 * ease((t - ST[2] - 0.8) / 3.2), (90, 160))
        if u < 1:   # dive into one chlorine ion
            lat = view(scene_lattice(t), 1.08 + 5.0 * ease(u) ** 1.6, (90, 160))
            if u < 0.45:
                return lat, 2
            return Image.blend(lat, view(scene_atom(t), 2.0 - 1.0 * ease((u - 0.45) / 0.55), (90, 160)), ease((u - 0.45) / 0.3)), 2
        return atom, 2
    if t < SAVE:   # payoff: back to the hook's framing, fries salted, the same grain on the table
        u = clamp01((t - PAY) / 1.2)
        ins = view(scene_atom(t), 1.0 + 0.8 * ease(u / 0.5), (90, 160))
        out = view(kitchen(t, 0.0, True, 0.0, 1.0, None), KZ + 7.0 * (1 - ease((u - 0.2) / 0.6)) ** 1.8, (GRAIN[0], GRAIN[1] - 2))
        if u < 0.2:
            return ins, None
        return Image.blend(ins, out, ease((u - 0.2) / 0.25)), None
    if t < LOOP:
        return Image.new("RGB", (FW, FH), CREAM), None
    return view(scene_hook(0.0 + (t - LOOP) * 0.0), KZ, KC), None

# ---------------- overlays ----------------
def overlay(fr, t, st):
    d = ImageDraw.Draw(fr)
    if COVER:
        return fr
    if T_HIT <= t < HOOK_END:   # hook word (default since EP23)
        f = font(SILK, 112); txt = "HOW SMALL?!"
        k = ease((t - T_HIT) / 0.12); w = d.textlength(txt, font=f)
        y = 410 - int(40 * (1 - k))
        d.text(((FW - w) / 2, y), txt, font=f, fill=YEL, stroke_width=10, stroke_fill=K)
    if SLOW_END + 0.6 <= t < SLOW_END + 1.5:
        fx.callout(d, t, SLOW_END + 0.6, "ONE GRAIN", (540, 960), (300, 760), SILK, 60)
    if st == 0:
        fx.time_tag(d, t, ST[0], "0.3 MM", SILK, "ONE GRAIN OF SALT")
        fx.callout(d, t, ST[0] + 0.5, "SALT CUBE", (540, 820), (560, 660), SILK, 60, WHITE)
    elif st == 1 and t >= ST[1] + 0.6:
        fx.time_tag(d, t, ST[1] + 0.6, "UNDER 1 NM", SILK, "IONS TAKE TURNS")
        if t < ST[1] + 2.3:
            fx.callout(d, t, ST[1] + 1.0, "SODIUM", (396, 960), (130, 1260), SILK, 60, NA)
        else:
            fx.callout(d, t, ST[1] + 2.3, "CHLORINE", (684, 1104), (560, 1260), SILK, 60, CL)
    elif st == 2 and t >= ST[2] + 0.6:
        fx.time_tag(d, t, ST[2] + 0.6, "ONE ATOM", SILK, "MOSTLY EMPTY SPACE")
        fx.callout(d, t, ST[2] + 1.0, "NUCLEUS", (540, 960), (560, 1250), SILK, 60, NUC)
    if PAY + 1.4 <= t < SAVE:
        fx.time_tag(d, t, PAY + 1.4, "1 GRAIN", SILK, "~1 BILLION BILLION ATOMS")
    if SAVE <= t < LOOP:
        fx.stage_map(fr, d, t, SAVE, "HOW SMALL IS SALT?", [
            ([SALT], "1  ABOUT 0.3 MM", "SALT CUBE"),
            ([NA, CL], "2  UNDER 1 NM", "ION GRID"),
            ([CLOUD], "3  MOSTLY EMPTY", "ATOM"),
        ], SILK, footer="BILLION BILLION ATOMS")
    if not (SAVE <= t < LOOP):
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
