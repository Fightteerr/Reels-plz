import math, subprocess, sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 180, 320          # pixel-art canvas
S = 6                    # upscale -> 1080x1920
FW, FH = W * S, H * S
FPS = 30
DUR = 35.0
OUT = sys.argv[1] if len(sys.argv) > 1 else "video_noaudio.mp4"
STILLS = [float(x) for x in sys.argv[2:]]  # if given, only render these times to PNG

# ---------------- palette ----------------
NAVY = (11, 16, 38)
PURPLE = (22, 14, 46)
TEALBG = (8, 30, 44)
MINT = (95, 242, 200)
CYAN = (57, 198, 255)
YEL = (255, 217, 61)
CORAL = (255, 122, 122)
K = (5, 7, 15)
WHITE = (244, 244, 248)
SHADE = (190, 196, 220)
SKIN = (242, 201, 160)
BLUSH = (255, 150, 140)
GOG = (31, 181, 168)
GOGL = (160, 255, 235)
STRAP = (14, 94, 90)
PANTS = (42, 51, 88)
SHOE = (20, 24, 44)

def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)

def clamp01(t):
    return max(0.0, min(1.0, t))

# ---------------- John sprite (NO NECK) ----------------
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
        "M": (170, 60, 70), "W": WHITE, "w": SHADE, "c": CYAN, "P": PANTS, "O": SHOE}

def john_grid(face="neutral", arm=None):
    g = [list(r) for r in JOHN]
    if face == "surprised":
        for r in (6, 7):
            g[r][4] = "E"; g[r][3] = "E"; g[r][11] = "E"; g[r][12] = "E"
        g[5][3] = "E"; g[5][4] = "E"; g[5][11] = "E"; g[5][12] = "E"
        g[9] = list(".KSSSSSKKSSSSSK.")
        g[8] = list("KSBBSSSKKSSSBBSK")
    elif face == "hic":
        g[6] = list("KSSSESSSSSSESSSK")
        g[7] = list("KSSSESSSSSSESSSK")
        g[5][3] = "E"; g[5][4] = "E"; g[5][11] = "E"; g[5][12] = "E"
        g[8] = list("KBBBBSSKKSSBBBBK")
        g[9] = list(".KBBSSSKKSSSBBK.")
    elif face == "smile":
        g[8] = list("KSBBSSMSSMSSBBSK")
        g[9] = list(".KSSSSSMMSSSSSK.")
        g[6][4] = "S"; g[7][4] = "E"; g[6][11] = "S"; g[7][11] = "E"
    extra = []
    if arm == "point":   # left arm raised toward upper-left
        for r in (13, 14):
            g[r][1] = "W"
        extra = [(-1, 12, K), (-2, 11, K), (-1, 11, WHITE), (-2, 10, WHITE), (-3, 9, WHITE),
                 (-3, 10, K), (-4, 9, K), (-4, 8, SKIN), (-5, 7, SKIN), (-5, 8, K), (-4, 7, K), (-6, 6, K), (-5, 6, SKIN)]
    if arm == "thumb":   # right arm thumbs-up
        g[14][14] = "W"
        extra = [(16, 12, WHITE), (16, 11, WHITE), (17, 10, WHITE), (16, 13, K), (17, 11, K), (18, 10, K),
                 (17, 9, SKIN), (18, 9, SKIN), (17, 8, SKIN), (16, 9, K), (19, 9, K), (17, 7, SKIN), (18, 8, K),
                 (16, 8, K), (16, 7, K), (18, 7, K), (17, 6, K), (17, 10, K), (16, 10, WHITE)]
    return g, extra

def draw_john(px, x0, y0, s=2, face="neutral", arm=None):
    g, extra = john_grid(face, arm)
    for r, row in enumerate(g):
        for c, ch in enumerate(row):
            if ch == ".":
                continue
            col = CMAP[ch]
            px.rectangle([x0 + c * s, y0 + r * s, x0 + c * s + s - 1, y0 + r * s + s - 1], fill=col)
    for (c, r, col) in extra:
        px.rectangle([x0 + c * s, y0 + r * s, x0 + c * s + s - 1, y0 + r * s + s - 1], fill=col)

JX, JY = 128, 238   # small John position (bottom-right, inside reels safe area)

# ---------------- backgrounds ----------------
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0

def make_bg(base):
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H * 0.45) / (H * 0.62)) ** 2)
    v = np.clip(d - 0.35, 0, 1)
    th = BAYER[yy % 4, xx % 4]
    dark = (v * 2.2 > th).astype(np.float32)
    lite = ((1 - np.clip(d / 0.5, 0, 1)) * 0.9 > th).astype(np.float32)
    arr = np.zeros((H, W, 3), np.float32) + np.array(base, np.float32)
    arr = arr * (1 - 0.35 * dark[..., None]) + lite[..., None] * 6
    # sparse star pixels
    rng = np.random.default_rng(7)
    for _ in range(40):
        x, y = rng.integers(0, W), rng.integers(0, H)
        arr[y, x] = np.array(base) + 28
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

BG = {"navy": make_bg(NAVY), "purple": make_bg(PURPLE), "teal": make_bg(TEALBG)}

def add_glow(img, glow, strength=1.0, radius=3):
    """glow: RGB image of bright parts. Blur at low-res, quantize to 3 steps (retro), add."""
    b = np.asarray(glow.filter(ImageFilter.GaussianBlur(radius)), np.float32)
    b = np.floor(b / 40.0) * 40.0 * 0.55 * strength
    a = np.asarray(img, np.float32) + b
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def dome_poly(xc, x0, x1, base, h, th, cam=None, n=24):
    up, lo = [], []
    hw = (x1 - x0) / 2
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        y = base - h * (1 - ((x - xc) / hw) ** 2)
        up.append((x, y)); lo.append((x, y + th))
    pts = up + lo[::-1]
    if cam:
        pts = [cam(p) for p in pts]
    return pts

# ---------------- fonts / text ----------------
SILK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Silkscreen-Regular.ttf") if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "Silkscreen-Regular.ttf")) else "/home/claude/reels-plz/pixel-science/engine/Silkscreen-Regular.ttf"
POP = "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
_fc = {}
def font(p, s):
    k = (p, s)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(p, s)
    return _fc[k]

def text_runs(d, cx, y, runs, fnt, stroke=8, anchor_center=True):
    """runs: list of (text, color). draws centered line."""
    widths = [d.textlength(t, font=fnt) for t, _ in runs]
    total = sum(widths)
    x = cx - total / 2 if anchor_center else cx
    for (t, col), w in zip(runs, widths):
        d.text((x, y), t, font=fnt, fill=col, stroke_width=stroke, stroke_fill=K)
        x += w


# ---------------- narration timing & subtitles ----------------
DUR = 34.6
VO = [  # id, start, subtitle words, keyword set
    ("N1-1", 0.20, "Chopping an onion can fire droplets at nearly 40 meters per second.", {"droplets", "40"}),
    ("N2-1", 3.70, "That's almost 90 miles an hour.", {"90"}),
    ("N2-2", 5.55, "So what's inside them? Zoom in.", {"inside", "Zoom"}),
    ("N3-1", 7.55, "Each cut bursts tiny onion cells, and an enzyme turns their sulfur compounds into an unstable acid.", {"bursts", "enzyme", "sulfur", "acid."}),
    ("N3-2", 13.30, "A second enzyme turns that into a gas scientists literally call the tear factor.", {"second", "gas", "tear", "factor."}),
    ("N3-3", 17.85, "It reaches the nerves in your eyes, and your eyes flood with tears to wash it out.", {"nerves", "tears"}),
    ("N4-1", 21.90, "Dull knife, fast chops: more droplets, flying up to 60 centimeters high.", {"Dull", "fast", "60"}),
    ("N4-2", 26.55, "Sharp knife, slow cuts: they don't even reach your eyes.", {"Sharp", "slow", "don't"}),
    ("N5-1", 29.75, "Or just wear goggles, like John.", {"goggles,"}),
    ("N5-2", 31.95, "Save this for your next trivia night.", {"Save", "trivia"}),
]
DURS = json.load(open("vo/durs.json"))
SPOKEN_LEN = {"40": 5, "90": 6, "60": 5}

WORDS = []   # (t0, t1, word, is_kw, line_idx)
for li, (vid, st, txt, kws) in enumerate(VO):
    ws = txt.split()
    wts = [SPOKEN_LEN.get(w, len(w.strip(",.!?:"))) + 2 for w in ws]
    d = DURS[vid] - 0.12
    tot = sum(wts); acc = st + 0.06
    for w, wt in zip(ws, wts):
        dt = d * wt / tot
        WORDS.append((acc, acc + dt, w, w in kws, li))
        acc += dt

def word_time(line_id, word):
    li = [v[0] for v in VO].index(line_id)
    for w in WORDS:
        if w[4] == li and w[2] == word:
            return w[0]
    raise KeyError(word)

CHUNKS = []
for li in range(len(VO)):
    lw = [w for w in WORDS if w[4] == li]
    cur = []
    for w in lw:
        if cur and (len(cur) >= 4 or sum(len(x[2]) + 1 for x in cur) + len(w[2]) > 22):
            CHUNKS.append(cur); cur = []
        cur.append(w)
        if w[2][-1] in ".!?:":
            CHUNKS.append(cur); cur = []
    if cur:
        CHUNKS.append(cur)

T_CHOP = 0.15
T_40 = word_time("N1-1", "40")
T_90 = word_time("N2-1", "90")
T_ZOOM = word_time("N2-2", "Zoom")
T_BURST = word_time("N3-1", "bursts")
T_ENZ = word_time("N3-1", "enzyme")
T_SULF = word_time("N3-1", "sulfur")
T_ACID = word_time("N3-1", "acid.")
T_SEC = word_time("N3-2", "second")
T_GAS = word_time("N3-2", "gas")
T_TEAR = word_time("N3-2", "tear")
T_NERVE = word_time("N3-3", "nerves")
T_TEARS = word_time("N3-3", "tears")
T_DULL = word_time("N4-1", "Dull")
T_60 = word_time("N4-1", "60")
T_SHARP = word_time("N4-2", "Sharp")
T_DONT = word_time("N4-2", "don't")
T_GOG = word_time("N5-1", "goggles,")
T_SAVE = word_time("N5-2", "Save")

SCENES = [(0.0, 3.6), (3.6, 7.45), (7.45, 21.75), (21.75, 29.6), (29.6, DUR)]
S3B, S3C = 13.2, 17.75
def scene_of(t):
    for i, (a, b) in enumerate(SCENES):
        if a <= t < b:
            return i
    return 4

# ---------------- scenes (low-res art) ----------------
ONI = (206, 140, 70); ONIL = (236, 186, 110); ONID = (140, 84, 36)
FLESH = (240, 232, 196); FLESHD = (206, 196, 150)
WOOD = (120, 76, 44); WOODD = (86, 52, 30)
STEEL = (200, 210, 228); STEELD = (120, 130, 150)
JUICE = (210, 255, 170)
GAS = (190, 230, 120)
BG["onion"] = make_bg((26, 18, 40))

def hexagon(d, cx, cy, r, fill=None, outline=None, width=1):
    pts = [(cx + r * math.cos(math.pi / 3 * k), cy + r * math.sin(math.pi / 3 * k)) for k in range(6)]
    d.polygon(pts, fill=fill, outline=outline, width=width)
    return pts


def onion_half(d, gd, cx, by, r=30):
    """cut onion half lying flat side down? -> show cut face (rings) facing viewer."""
    d.ellipse([cx - r, by - 2 * r + 6, cx + r, by + 6], fill=ONI, outline=K)
    d.ellipse([cx - r + 4, by - 2 * r + 10, cx + r - 4, by + 2], fill=FLESH)
    for k in range(1, 5):
        rr = r - 4 - k * 5
        if rr <= 1:
            break
        d.ellipse([cx - rr, by - r + 4 - rr, cx + rr, by - r + 4 + rr], outline=FLESHD)
    d.rectangle([cx - 2, by - 2 * r + 1, cx + 2, by - 2 * r + 7], fill=ONID)

def knife(d, x, y, dull=False, glint=0.0):
    # blade pointing down-left, handle right
    blade = STEELD if dull else STEEL
    d.polygon([(x - 34, y + 10), (x + 4, y - 2), (x + 4, y + 10)], fill=blade, outline=K)
    if dull:
        for k in range(4):
            d.rectangle([x - 28 + k * 8, y + 8, x - 26 + k * 8, y + 10], fill=K)
    d.rectangle([x + 4, y + 1, x + 26, y + 8], fill=WOODD, outline=K)
    d.rectangle([x + 10, y + 4, x + 11, y + 5], fill=YEL); d.rectangle([x + 18, y + 4, x + 19, y + 5], fill=YEL)
    if glint > 0:
        gx = x - 30 + int(30 * glint)
        d.rectangle([gx, y + 6, gx + 2, y + 7], fill=WHITE)

def droplets(d, gd, t, t0, x, y, n, vmax, seed, g=420.0, ymin=0):
    if t < t0:
        return 0
    rng = np.random.default_rng(seed)
    top = 999
    for i in range(n):
        ang = math.radians(rng.uniform(55, 125)); v = vmax * rng.uniform(0.45, 1.0)
        tt = t - t0 - rng.uniform(0, 0.08)
        if tt < 0:
            continue
        px = x + math.cos(ang) * v * tt; py = y - math.sin(ang) * v * tt + 0.5 * g * tt * tt
        if py > y + 30:
            continue
        py = max(py, ymin)
        top = min(top, py)
        col = JUICE if i % 3 else WHITE
        d.rectangle([px, py, px + 1, py + 1], fill=col)
        vx = math.cos(ang) * v; vy = -math.sin(ang) * v + g * tt
        d.line([(px, py), (px - vx * 0.02, py - vy * 0.02)], fill=mix(JUICE, NAVY, 0.4))
        gd.rectangle([px - 1, py - 1, px + 2, py + 2], fill=JUICE)
    return top

def scene1(t):
    img = BG["onion"].copy(); d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    # cutting board
    d.rectangle([14, 214, 166, 226], fill=WOOD, outline=K); d.line([(16, 217), (164, 217)], fill=(150, 98, 60))
    chops = [T_CHOP, 1.15, 2.15, 3.0]
    last = max([c for c in chops if c <= t], default=None)
    shake = 0
    if last is not None and t - last < 0.18:
        shake = [2, -2, 1, -1][int((t - last) * 22) % 4]
    cx = 90 + shake
    onion_half(d, gd, cx, 212)
    # knife: up before chop, slams down in 0.08 s, rises again
    ky = 120
    for c in chops:
        if c - 0.35 <= t < c:
            ky = 120 + 0 * (t - c)
        if c <= t < c + 0.08:
            ky = 120 + 60 * ((t - c) / 0.08)
        elif c + 0.08 <= t < c + 0.5:
            ky = 180 - 60 * ease((t - c - 0.08) / 0.42)
    knife(d, cx + 4, ky)
    for i, c in enumerate(chops):
        if 0 <= t - c < 1.2:
            droplets(d, gd, t, c + 0.04, cx - 6, 180, 26, 260, 10 + i, ymin=96)
    img = add_glow(img, glow, 1.2, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 10, 2, face="surprised" if t > T_CHOP + 0.15 else "neutral")
    return img

def cells(d, gd, t, x0, y0, cw, ch, nx, ny, crack=None):
    for j in range(ny):
        for i in range(nx):
            off = (cw // 2) if j % 2 else 0
            x = x0 + i * cw - off; y = y0 + j * ch
            d.rectangle([x + 1, y + 1, x + cw - 2, y + ch - 2], fill=(222, 228, 186), outline=(120, 160, 90))
            d.ellipse([x + cw // 2 - 3, y + ch // 2 - 3, x + cw // 2 + 3, y + ch // 2 + 3], fill=(170, 190, 120))
    return

def scene2(t):
    img = BG["onion"].copy(); d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    za = ease((t - T_ZOOM + 0.1) / 1.2)
    z = math.exp(math.log(1.0 + 0.1 * ease((t - 3.6) / 2)) * (1 - za) + math.log(30) * za)
    fx, fy = 112, 160
    def cam(p):
        return (round((p[0] - fx) * z + fx + (90 - fx) * za), round((p[1] - fy) * z + fy))
    # big onion slice cross-section
    cx, cy, R = 90, 160, 58
    a, b = cam((cx - R, cy - R)), cam((cx + R, cy + R))
    d.ellipse([a, b], fill=ONI, outline=K)
    for k in range(0, 7):
        rr = R - 4 - k * 8
        if rr <= 0:
            break
        a, b = cam((cx - rr, cy - rr)), cam((cx + rr, cy + rr))
        d.ellipse([a, b], fill=FLESH if k % 2 == 0 else (230, 222, 180), outline=FLESHD)
    gd.ellipse([cam((cx - R, cy - R)), cam((cx + R, cy + R))], fill=(40, 40, 10))
    # 90 mph: a baseball streaks across
    if T_90 - 0.4 < t < T_ZOOM - 0.2:
        u = (t - T_90 + 0.4) / 0.9
        bx = -20 + u * 230; by = 96
        d.ellipse([bx - 7, by - 7, bx + 7, by + 7], fill=WHITE, outline=K)
        d.arc([bx - 12, by - 7, bx + 2, by + 7], -60, 60, fill=CORAL)
        d.arc([bx - 2, by - 7, bx + 12, by + 7], 120, 240, fill=CORAL)
        for k in range(1, 6):
            d.line([(bx - 8 - k * 7, by - 3 + k % 3 * 3), (bx - 14 - k * 7, by - 3 + k % 3 * 3)], fill=mix(WHITE, NAVY, 0.3 + k * 0.12))
        # droplet racing alongside
        dx = bx - 4; dy = 120
        d.rectangle([dx - 2, dy - 2, dx + 2, dy + 2], fill=JUICE); gd.rectangle([dx - 4, dy - 4, dx + 4, dy + 4], fill=JUICE)
        for k in range(1, 6):
            d.point((dx - 3 - k * 6, dy), fill=mix(JUICE, NAVY, 0.3 + k * 0.12))
    if za > 0.85:
        img2 = BG["onion"].copy(); d2 = ImageDraw.Draw(img2)
        cells(d2, gd, t, 0, 70, 36, 24, 6, 7)
        img = img2
    img = add_glow(img, glow, 1.0, 3)
    d = ImageDraw.Draw(img)
    if za < 0.3:
        draw_john(d, JX + 6, JY + 10, 2, face="neutral", arm="point")
    return img, z, za

def chomper(d, gd, x, y, t, col, r=14):
    open_ = abs(math.sin(t * 8)) * 0.7 + 0.1
    a0 = math.degrees(open_ / 2)
    d.pieslice([x - r, y - r, x + r, y + r], a0, 360 - a0, fill=col, outline=K)
    d.rectangle([x - 2, y - r + 5, x + 1, y - r + 8], fill=K)
    gd.ellipse([x - r - 2, y - r - 2, x + r + 2, y + r + 2], fill=mix((0, 0, 0), col, 0.6))

def blob(d, x, y, t, k):
    j = int(2 * math.sin(t * 17 + k * 2))
    d.ellipse([x - 5 + j, y - 4, x + 5 - j, y + 4 + j], fill=CORAL, outline=K)
    d.point((x - 1, y - 1), fill=WHITE)

def puff(d, gd, x, y, s=1.0):
    for (dx, dy, r) in ((-4, 0, 5), (4, 0, 5), (0, -4, 6), (0, 3, 5)):
        d.ellipse([x + dx * s - r * s, y + dy * s - r * s, x + dx * s + r * s, y + dy * s + r * s], fill=GAS)
    gd.ellipse([x - 10 * s, y - 10 * s, x + 10 * s, y + 10 * s], fill=mix((0, 0, 0), GAS, 0.5))

def eye(d, gd, cx, cy, t, squint=0.0):
    d.ellipse([cx - 44, cy - 26, cx + 44, cy + 26], fill=WHITE, outline=K)
    look = int(4 * math.sin(t * 2))
    d.ellipse([cx - 16 + look, cy - 16, cx + 16 + look, cy + 16], fill=CYAN, outline=K)
    d.ellipse([cx - 7 + look, cy - 7, cx + 7 + look, cy + 7], fill=K)
    d.rectangle([cx - 4 + look, cy - 6, cx - 1 + look, cy - 3], fill=WHITE)
    if squint > 0:
        lid = int(30 * squint)
        d.rectangle([cx - 46, cy - 28, cx + 46, cy - 28 + lid], fill=SKIN)
        d.line([(cx - 44, cy - 28 + lid), (cx + 44, cy - 28 + lid)], fill=K, width=2)
    # red veins when irritated
    if squint > 0.2:
        for k in range(3):
            d.line([(cx - 42, cy - 4 + k * 5), (cx - 30, cy - 2 + k * 3)], fill=CORAL)
            d.line([(cx + 42, cy - 4 + k * 5), (cx + 30, cy - 2 + k * 3)], fill=CORAL)

def scene3(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    st = {}
    if t < S3B:
        img = BG["onion"].copy(); d = ImageDraw.Draw(img)
        # slice line + cracking cell
        cells(d, gd, t, 0, 70, 36, 24, 6, 7)
        burst = ease((t - T_BURST) / 0.3)
        if burst > 0:
            d.rectangle([40, 120, 140, 210], fill=(30, 22, 44), outline=CORAL)
            d.line([(40, 120), (140, 210)], fill=CORAL, width=2)
            for k in range(8):
                a = k * math.pi / 4
                r = 6 + 40 * burst
                d.rectangle([90 + math.cos(a) * r, 165 + math.sin(a) * r, 92 + math.cos(a) * r, 167 + math.sin(a) * r], fill=YEL)
        # sulfur compounds flow from left to enzyme; acid blobs out right
        if t > T_BURST + 0.2:
            for k in range(4):
                ph = ((t - T_BURST) * 0.6 + k * 0.25) % 1
                hexagon(d, 44 + ph * 40, 165 + (k % 2) * 6 - 3, 5, fill=YEL, outline=K)
                gd.ellipse([38 + ph * 40, 157, 50 + ph * 40, 172], fill=(80, 70, 0))
        if t > T_ENZ - 0.3:
            chomper(d, gd, 96, 165, t, MINT)
        if t > T_ENZ + 0.4:
            for k in range(3):
                ph = ((t - T_ENZ) * 0.5 + k / 3) % 1
                blob(d, 112 + ph * 24, 165 + int(10 * math.sin(k * 2 + ph * 6)), t, k)
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 10, 2, face="surprised" if burst > 0.5 else "neutral")
        st["part"] = "a"
        return img, st
    if t < S3C:
        img = BG["purple"].copy(); d = ImageDraw.Draw(img)
        for k in range(3):
            ph = ((t - S3B) * 0.6 + k / 3) % 1
            blob(d, 26 + ph * 40, 170 + k * 4 - 4, t, k)
        if t > T_SEC - 0.3:
            chomper(d, gd, 84, 170, t, CYAN, 16)
        if t > T_GAS - 0.2:
            for k in range(5):
                ph = ((t - T_GAS) * 0.45 + k / 5) % 1
                puff(d, gd, 104 + ph * 30 + 6 * math.sin(t * 3 + k), 160 - ph * 70, 0.7 + ph * 0.6)
        img = add_glow(img, glow, 1.1, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 10, 2, face="surprised" if t > T_TEAR else "neutral", arm="point" if t > T_GAS else None)
        st["part"] = "b"
        return img, st
    img = BG["teal"].copy(); d = ImageDraw.Draw(img)
    cx, cy = 90, 150
    squint = ease((t - T_NERVE - 0.2) / 0.6)
    eye(d, gd, cx, cy, t, squint * 0.55)
    # gas drifts up into the eye
    for k in range(4):
        ph = ((t - S3C) * 0.5 + k / 4) % 1
        if t - S3C < 3.2:
            puff(d, gd, 50 + k * 22, 230 - ph * 70, 0.6)
    if t > T_NERVE - 0.1:
        for k in range(3):
            x0 = cx - 30 + k * 30
            if int(t * 10 + k) % 3:
                pts = [(x0, cy - 30), (x0 + 5, cy - 40), (x0 - 3, cy - 48), (x0 + 4, cy - 58)]
                d.line(pts, fill=YEL, width=2); gd.line(pts, fill=YEL, width=3)
    if t > T_TEARS - 0.2:
        for k in range(6):
            ph = ((t - T_TEARS) * 1.4 + k / 6) % 1
            x = cx - 36 + (k * 15) % 72; y = cy + 20 + ph * 60
            d.polygon([(x, y - 5), (x - 3, y + 1), (x + 3, y + 1)], fill=CYAN); d.ellipse([x - 3, y - 2, x + 3, y + 4], fill=CYAN)
            gd.ellipse([x - 5, y - 5, x + 5, y + 5], fill=CYAN)
    img = add_glow(img, glow, 1.0, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 10, 2, face="hic" if t > T_TEARS else "neutral")
    st["part"] = "c"
    return img, st

EYE_Y = 112
def scene4(t):
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    d.line([(90, 74), (90, 236)], fill=MINT); gd.line([(90, 74), (90, 236)], fill=MINT)
    # eye-level dashed line
    for x in range(2, W, 8):
        d.line([(x, EYE_Y), (x + 4, EYE_Y)], fill=CORAL)
    for (ex) in (4, 164):
        d.ellipse([ex, EYE_Y - 12, ex + 12, EYE_Y - 4], fill=WHITE, outline=K); d.rectangle([ex + 5, EYE_Y - 10, ex + 7, EYE_Y - 6], fill=K)
    for side, x0 in ((0, 45), (1, 135)):
        d.rectangle([x0 - 36, 214, x0 + 36, 224], fill=WOOD, outline=K)
        onion_half(d, gd, x0, 212, 22)
    # left: dull + fast (frequent chops, high fast droplets)
    if t > T_DULL - 0.3:
        per = 0.55
        c = T_DULL - 0.3 + per * int((t - T_DULL + 0.3) / per)
        ky = 150 + 30 * (1 - abs(((t - c) / per) * 2 - 1))
        knife(d, 49, ky, dull=True)
        for i in range(int((t - T_DULL + 0.3) / per) + 1):
            cc = T_DULL - 0.3 + per * i
            if 0 <= t - cc < 1.3:
                droplets(d, gd, t, cc + per / 2, 40, 196, 30, 320, 40 + i, ymin=70)
    # right: sharp + slow (few low droplets)
    if t > T_SHARP - 0.3:
        per = 1.4
        c = T_SHARP - 0.3 + per * int((t - T_SHARP + 0.3) / per)
        u = (t - c) / per
        ky = 150 + 30 * (u * 2 if u < 0.5 else 2 - u * 2)
        knife(d, 139, ky, glint=(t * 1.5) % 1)
        for i in range(int((t - T_SHARP + 0.3) / per) + 1):
            cc = T_SHARP - 0.3 + per * i
            if 0 <= t - cc < 1.3:
                droplets(d, gd, t, cc + per / 2, 130, 196, 5, 110, 70 + i, ymin=70)
    img = add_glow(img, glow, 1.0, 3)
    d = ImageDraw.Draw(img)
    return img

def scene5(t):
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    # onion + knife on the left chopping; droplets bounce off big John's goggles
    d.rectangle([4, 214, 70, 224], fill=WOOD, outline=K)
    onion_half(d, gd, 34, 212, 20)
    per = 0.8
    c = 29.6 + per * int((t - 29.6) / per)
    ky = 160 + 30 * (1 - abs(((t - c) / per) * 2 - 1))
    knife(d, 38, ky)
    for i in range(int((t - 29.6) / per) + 1):
        cc = 29.6 + per * i
        if 0 <= t - cc < 1.0:
            droplets(d, gd, t, cc + per / 2, 30, 196, 12, 200, 90 + i, ymin=80)
    # big John
    jx, jy = 84, 130
    thumbs = t >= T_SAVE
    draw_john(d, jx, jy, 4, face="smile", arm="thumb" if thumbs else None)
    if t > T_GOG - 0.2:
        gd.rectangle([jx + 8, jy + 8, jx + 56, jy + 18], fill=(20, 120, 110))
        k = int(t * 6) % 2
        if k:
            d.rectangle([jx + 12, jy + 12, jx + 15, jy + 13], fill=WHITE)
            d.rectangle([jx + 44, jy + 12, jx + 47, jy + 13], fill=WHITE)
        # deflect sparks
        for s in range(3):
            ph = (t * 2 + s / 3) % 1
            d.point((jx - 4 - ph * 10, jy + 12 - s * 4 + ph * 6), fill=JUICE)
    img = add_glow(img, glow, 1.0, 4)
    d = ImageDraw.Draw(img)
    if thumbs:
        bx, by2 = 150, 120
        d.polygon([(bx, by2), (bx + 14, by2), (bx + 14, by2 + 20), (bx + 7, by2 + 14), (bx, by2 + 20)], fill=YEL, outline=K)
    z = 1.08 - 0.08 * ease((t - 29.6) / 5)
    return img, z

# ---------------- compose a full frame ----------------
def upscale_crop(img, z=1.0, cyf=0.45, shake=(0, 0)):
    if z <= 1.0001 and shake == (0, 0):
        return img.resize((FW, FH), Image.NEAREST)
    big = img.resize((int(W * S * z), int(H * S * z)), Image.NEAREST)
    bw, bh = big.size
    x0 = (bw - FW) // 2 + shake[0] * S
    y0 = int((bh - FH) * cyf) + shake[1] * S
    return big.crop((x0, y0, x0 + FW, y0 + FH))

def fit(d, text, maxw, size):
    while size > 20 and d.textlength(text, font=font(SILK, size)) > maxw:
        size -= 2
    return font(SILK, size)

def label(d, x, y, txt, col, size=40, center=False):
    f = font(SILK, size)
    if center:
        x = x - d.textlength(txt, font=f) / 2
    d.text((x, y), txt, font=f, fill=col, stroke_width=max(4, size // 7), stroke_fill=K)

def overlay_text(fr, t, si, extra):
    d = ImageDraw.Draw(fr)
    if si == 0:
        text_runs(d, FW / 2, 120, [("ONION DROPLETS", WHITE)], fit(d, "ONION DROPLETS", 980, 92), 10)
        text_runs(d, FW / 2, 225, [("FLY THIS FAST", YEL)], fit(d, "FLY THIS FAST", 1000, 110), 12)
        u = ease((t - 0.05) / 1.6)
        n = int(round(40 * u))
        label(d, FW / 2, 375, "SPEED", MINT, 36, center=True)
        label(d, FW / 2, 420, f"{n} M/S" if u < 1 else "~40 M/S", YEL if u >= 1 else WHITE, 84, center=True)
    else:
        text_runs(d, FW / 2, 165, [("PIXEL SCIENCE", MINT), ("  EP03", WHITE)], font(SILK, 40), 6)
        text_runs(d, FW / 2, 225, [("WHY ONIONS ", WHITE), ("MAKE YOU CRY", YEL)], fit(d, "WHY ONIONS MAKE YOU CRY", 1020, 54), 8)
    if si == 1:
        za = extra["za"]
        if t < T_ZOOM - 0.2:
            label(d, FW / 2, 400, "40 M/S", WHITE, 56, center=True)
            if t > T_90 - 0.1:
                label(d, FW / 2, 470, "= ~90 MPH", YEL, 64, center=True)
                if t > T_90 + 0.2:
                    label(d, FW / 2, 830, "FASTBALL SPEED", CORAL, 44, center=True)
        else:
            vals = ["10 cm", "1 cm", "1 mm", "0.1 mm"]
            val = vals[min(3, int(za * 3.999))]
            label(d, 36, 420, "VIEW", MINT, 34)
            label(d, 36, 462, val, WHITE if za < 1 else YEL, 56)
            if za > 0.9:
                label(d, FW / 2, 1300, "ONION CELLS", YEL, 54, center=True)
    if si == 2:
        p = extra["part"]
        if p == "a":
            if t > T_BURST:
                label(d, FW / 2, 400, "CELL BURSTS!", CORAL, 52, center=True)
            if t > T_SULF:
                label(d, 150, 1080, "SULFUR", YEL, 34)
            if t > T_ENZ:
                label(d, 470, 1110, "ENZYME", MINT, 34)
            if t > T_ACID - 0.1:
                label(d, 700, 1080, "ACID", CORAL, 34)
                label(d, FW / 2, 470, "UNSTABLE", CORAL, 40, center=True)
        elif p == "b":
            label(d, 320, 1150, "ENZYME #2", CYAN, 36)
            if t > T_GAS:
                label(d, 640, 900, "GAS", GAS, 44)
            if t > T_TEAR - 0.1:
                label(d, FW / 2, 400, "\"TEAR FACTOR\"", YEL, 58, center=True)
                label(d, FW / 2, 480, "(LACHRYMATORY FACTOR)", (180, 190, 220), 28, center=True)
        else:
            if t > T_NERVE - 0.1:
                label(d, FW / 2, 400, "NERVES ZAPPED", YEL, 50, center=True)
            if t > T_TEARS - 0.1:
                label(d, FW / 2, 1270, "FLUSH IT OUT", CYAN, 44, center=True)
    if si == 3:
        if t > T_DULL - 0.3:
            text_runs(d, FW * 0.25, 400, [("DULL+FAST", CORAL)], fit(d, "DULL+FAST", 480, 44), 6)
            if t > T_60 - 0.1:
                text_runs(d, FW * 0.25, 1340, [("UP TO 60 CM", YEL)], fit(d, "UP TO 60 CM", 500, 40), 6)
        if t > T_SHARP - 0.3:
            text_runs(d, FW * 0.75, 400, [("SHARP+SLOW", MINT)], fit(d, "SHARP+SLOW", 480, 44), 6)
            if t > T_DONT - 0.1:
                text_runs(d, FW * 0.75, 1340, [("BELOW EYES", MINT)], fit(d, "BELOW EYES", 500, 40), 6)
        label(d, FW / 2 - 160, 580, "EYE LEVEL", CORAL, 26, center=True)
    if si == 4:
        if T_GOG - 0.2 < t < T_SAVE - 0.1:
            label(d, FW / 2, 420, "PRO TIP: GOGGLES", MINT, 52, center=True)
        if t >= T_SAVE - 0.1:
            label(d, FW / 2, 400, "SHARP + SLOW", YEL, 56, center=True)
            label(d, FW / 2, 475, "= FEWER TEARS", WHITE, 44, center=True)
    # ---- word-synced subtitles ----
    ch = None
    for c in CHUNKS:
        if c[0][0] - 0.02 <= t < c[-1][1] + 0.35:
            ch = c
    if ch is not None:
        nxt = [c for c in CHUNKS if c[0][0] > ch[0][0]]
        if nxt and t >= nxt[0][0][0] - 0.02:
            ch = None
    if ch is not None and not os.environ.get("COVER"):
        f = font(POP, 74)
        runs = []
        for (w0, w1, w, kw, li) in ch:
            runs.append((w + " ", (YEL if kw else WHITE) if t >= w0 - 0.02 else None))
        widths = [d.textlength(r[0], font=f) for r in runs]
        x = FW / 2 - (sum(widths) - d.textlength(" ", font=f)) / 2
        y = 1400 if si != 3 else 1450
        for (w, col), wd in zip(runs, widths):
            if col is not None:
                d.text((x, y), w, font=f, fill=col, stroke_width=9, stroke_fill=K)
            x += wd
    return fr

def frame(t):
    si = scene_of(t); extra = {}
    if si == 0:
        img = scene1(t); fr = upscale_crop(img, 1.0 + 0.06 * ease(t / 3.6))
    elif si == 1:
        img, z, za = scene2(t); extra.update(z=z, za=za); fr = upscale_crop(img)
    elif si == 2:
        img, st = scene3(t); extra.update(st); fr = upscale_crop(img, 1.04)
    elif si == 3:
        img = scene4(t); fr = upscale_crop(img)
    else:
        img, z = scene5(t); fr = upscale_crop(img, z)
    fr = fr.convert("RGB")
    a = np.asarray(fr).copy()
    g = np.clip((np.arange(380) - 250) / 130.0, 0.25, 1.0)[:, None, None]
    a[:380] = (a[:380] * g + np.array(NAVY) * (1 - g)).astype(np.uint8)
    for (s0, _) in SCENES[1:] + [(S3B, 0), (S3C, 0)]:
        if 0 <= t - s0 < 0.1:
            k = 1 - (t - s0) / 0.1
            a = (a * (1 - 0.6 * k) + 255 * 0.6 * k).astype(np.uint8)
    fr = Image.fromarray(a)
    return overlay_text(fr, t, si, extra)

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
