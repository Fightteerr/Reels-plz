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
    elif face == "yawn":
        g[6] = list("KSSSSSSSSSSSSSSK")
        g[7] = list("KSSEESSSSSSEESSK")
        g[8] = list("KSBBSKMMMMKSBBSK")
        g[9] = list(".KSSSKMMMMKSSSK.")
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
DUR = 29.8
VO = [  # id, start, subtitle words, keyword set
    ("N1-1", 0.20, "Freeze water, and it grows about 9% bigger.", {"Freeze", "9%"}),
    ("N1-2", 2.90, "Guess how much of this ice cube hides underwater.", {"Guess", "underwater."}),
    ("N2-1", 5.45, "Zoom in, and ice is a crystal of water molecules.", {"crystal", "molecules."}),
    ("N3-1", 8.65, "In liquid water, molecules tumble and pack close.", {"liquid", "close."}),
    ("N3-2", 11.75, "Freeze them, and hydrogen bonds lock them into open hexagons.", {"hydrogen", "bonds", "hexagons."}),
    ("N3-3", 15.20, "Same mass, more space. So ice is lighter than water, and it floats.", {"more", "space.", "lighter", "floats."}),
    ("N4-1", 19.50, "Your guess? About 90% stays underwater.", {"90%", "underwater."}),
    ("N4-2", 22.30, "Icebergs too. You only see the tip.", {"Icebergs", "tip."}),
    ("N5-1", 24.45, "That's why lakes freeze on top, and stay liquid below.", {"top,", "liquid"}),
    ("N5-2", 27.25, "Save this for your next trivia night.", {"Save", "trivia"}),
]
DURS = json.load(open("vo/durs.json"))
SPOKEN_LEN = {"9%": 12, "90%": 14}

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

T_DROP = 0.15
T_GUESS = word_time("N1-2", "Guess")
T_HIDES = word_time("N1-2", "hides")
T_ZOOM = word_time("N2-1", "Zoom")
T_CRYSTAL = word_time("N2-1", "crystal")
T_LIQ = word_time("N3-1", "liquid")
T_TUMBLE = word_time("N3-1", "tumble")
T_CLOSE = word_time("N3-1", "close.")
T_HB = word_time("N3-2", "hydrogen")
T_LOCK = word_time("N3-2", "lock")
T_HEX = word_time("N3-2", "hexagons.")
T_SPACE = word_time("N3-3", "space.")
T_LIGHT = word_time("N3-3", "lighter")
T_FLOAT = word_time("N3-3", "floats.")
T_YG = word_time("N4-1", "guess?")
T_90 = word_time("N4-1", "90%")
T_BERG = word_time("N4-2", "Icebergs")
T_TIP = word_time("N4-2", "tip.")
T_TOP = word_time("N5-1", "top,")
T_BELOW = word_time("N5-1", "below.")
T_SAVE = word_time("N5-2", "Save")

S3B, S3C, S4B, S5B = 11.6, 15.1, 22.2, 27.1
SCENES = [(0.0, 5.3), (5.3, 8.5), (8.5, 19.3), (19.3, 24.3), (24.3, DUR)]
def scene_of(t):
    for i, (a, b) in enumerate(SCENES):
        if a <= t < b:
            return i
    return 4

# ---------------- scenes (low-res art) ----------------
ICE = (200, 240, 255); ICED = (140, 205, 240); ICEL = (250, 255, 255)
WATER = (20, 70, 120); WATERD = (12, 40, 80)
OXY = CORAL; HYD = WHITE
GX0, GX1, GY0, GY1 = 44, 136, 104, 224   # glass
WL = 134                                   # water line
CUBE = 42

def ice_cube(d, x, y, s=CUBE):
    d.rectangle([x, y, x + s, y + s], fill=ICE, outline=K)
    d.rectangle([x + s - 6, y + 2, x + s - 1, y + s - 1], fill=ICED)
    d.rectangle([x + 3, y + 3, x + 10, y + 5], fill=ICEL)
    d.rectangle([x + 3, y + 3, x + 5, y + 12], fill=ICEL)
    d.line([(x + 14, y + 14), (x + 22, y + 22)], fill=ICED)

def glass_scene(t, murk, cube_y=None, splash_t=None, qmarks=False):
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    # back of glass + water
    d.rectangle([GX0, GY0, GX1, GY1], fill=(16, 24, 52))
    d.rectangle([GX0 + 2, WL, GX1 - 2, GY1 - 2], fill=WATER)
    cx = (GX0 + GX1) // 2 - CUBE // 2
    float_y = WL - int(CUBE * 0.1) + int(round(math.sin(t * 2.2)))
    if cube_y is None:
        cube_y = float_y
    ice_cube(d, cx, cube_y)
    img = img.copy()
    # water over the submerged part (murk 1 = hidden)
    a = np.asarray(img).astype(np.float32)
    y0, y1, x0, x1 = WL, GY1 - 2, GX0 + 2, GX1 - 1
    reg = a[y0:y1, x0:x1]
    wcol = np.array(WATER, np.float32)
    alpha = 0.28 + 0.72 * murk
    a[y0:y1, x0:x1] = reg * (1 - alpha) + wcol * alpha
    yy, xx = np.mgrid[y0:y1, x0:x1]
    dith = (BAYER[yy % 4, xx % 4] < 0.25) & (((yy - y0) / (y1 - y0)) > BAYER[yy % 4, xx % 4] * 2)
    a[y0:y1, x0:x1][dith] = np.array(WATERD, np.float32)
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(img)
    # surface line + glass outline
    for x in range(GX0 + 2, GX1 - 1):
        yy = WL + (1 if (x + int(t * 10)) % 6 < 2 else 0)
        d.point((x, yy), fill=CYAN)
    gd.line([(GX0, WL), (GX1, WL)], fill=(20, 90, 120), width=3)
    d.rectangle([GX0, GY0, GX1, GY1], outline=SHADE, width=2)
    d.line([(GX0 + 5, GY0 + 6), (GX0 + 5, GY1 - 10)], fill=WHITE)
    d.line([(GX0 + 8, GY0 + 6), (GX0 + 8, GY0 + 30)], fill=WHITE)
    if splash_t is not None and 0 <= t - splash_t < 0.7:
        u = (t - splash_t) / 0.7
        for k in range(10):
            ang = math.pi * (0.1 + 0.8 * k / 9)
            r = 8 + 40 * u
            px_ = 90 - math.cos(ang) * r; py_ = WL - math.sin(ang) * r * 0.9 + 50 * u * u
            d.rectangle([px_, py_, px_ + 2, py_ + 2], fill=CYAN if k % 2 else WHITE)
    for k in range(6):
        ph = (t * 0.5 + k / 6) % 1
        bx = GX0 + 10 + (k * 13) % (GX1 - GX0 - 20); by = GY1 - 6 - ph * (GY1 - WL - 10)
        d.rectangle([bx, by, bx + 1, by + 1], fill=mix(CYAN, WATER, ph * 0.6))
    if qmarks:
        for k, (qx, qy) in enumerate(((58, 150), (100, 168), (74, 192), (110, 142))):
            ph = (t * 1.3 + k * 0.25) % 1
            if ph < 0.75:
                fy = qy - int(ph * 6)
                col = YEL if k % 2 == 0 else MINT
                pts = [(0, 0), (1, 0), (2, 0), (3, 1), (3, 2), (2, 3), (1, 4), (1, 5), (1, 7)]
                for (u_, v_) in pts:
                    d.rectangle([qx + u_ * 3, fy + v_ * 3, qx + u_ * 3 + 2, fy + v_ * 3 + 2], fill=col)
                gd.rectangle([qx - 2, fy - 2, qx + 13, fy + 25], fill=mix((0, 0, 0), col, 0.35))
    img = add_glow(img, glow, 1.0, 3)
    return img

def scene1(t):
    if t < T_DROP + 0.32:
        u = ease((t - T_DROP) / 0.32) if t >= T_DROP else 0
        cy = int(-50 + (WL - 4 + 50) * u)
        img = glass_scene(t, 1.0, cube_y=cy)
    else:
        img = glass_scene(t, 1.0, splash_t=T_DROP + 0.32, qmarks=t > T_DROP + 0.6)
    d = ImageDraw.Draw(img)
    face = "surprised" if T_GUESS - 0.1 < t < T_GUESS + 1.6 else "neutral"
    draw_john(d, JX + 6, JY + 10, 2, face=face, arm="point" if t > T_HIDES else None)
    return img

def mol(d, x, y, a=0.0, s=1, gd=None):
    for sg in (-1, 1):
        aa = a + sg * 0.92
        hx, hy = x + math.sin(aa) * 4.2 * s, y - math.cos(aa) * 4.2 * s
        d.ellipse([hx - 1.8 * s, hy - 1.8 * s, hx + 1.8 * s, hy + 1.8 * s], fill=HYD, outline=K)
    d.ellipse([x - 3 * s, y - 3 * s, x + 3 * s, y + 3 * s], fill=OXY, outline=K)
    if gd is not None:
        gd.ellipse([x - 5 * s, y - 5 * s, x + 5 * s, y + 5 * s], fill=(90, 40, 40))

def honeycomb(x0, y0, x1, y1, L):
    pts = []
    dx = L * math.sqrt(3)
    j = 0
    y = y0
    while y < y1:
        off = (j % 2) * dx / 2
        x = x0 + off
        while x < x1:
            pts.append((x, y))
            if y + L < y1:
                pts.append((x, y + L))
            x += dx
        y += 1.5 * L * 2 / 2 * 2 if False else 1.5 * L
        j += 1
    # dedupe
    out = []
    for p in pts:
        if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 > (L * 0.5) ** 2 for q in out):
            out.append(p)
    edges = [(i, k) for i in range(len(out)) for k in range(i + 1, len(out))
             if abs(math.hypot(out[i][0] - out[k][0], out[i][1] - out[k][1]) - L) < 0.6]
    return out, edges

LAT, LAT_E = honeycomb(30, 104, 152, 222, 13)
_rng = np.random.default_rng(11)
LIQ0 = [(_rng.uniform(34, 146), _rng.uniform(118, 214)) for _ in LAT]
LIQPH = [(_rng.uniform(0, 6.28), _rng.uniform(0.8, 1.6), _rng.uniform(0, 6.28)) for _ in LAT]

def liq_pos(i, t):
    x, y = LIQ0[i]; ph, sp, ap = LIQPH[i]
    return (x + 6 * math.sin(t * sp * 2.2 + ph), y + 5 * math.cos(t * sp * 1.9 + ph * 1.3), ap + t * sp * 2)

def scene2(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    if t < T_CRYSTAL - 0.05:
        img = BG["navy"].copy(); d = ImageDraw.Draw(img)
        za = ease((t - T_ZOOM) / (T_CRYSTAL - T_ZOOM))
        z = math.exp(math.log(9) * za)
        fx, fy = 92, WL + 6
        def cam(p):
            return ((p[0] - fx) * z + 90, (p[1] - fy) * z + 165)
        a = cam((69, WL - 4)); b = cam((69 + CUBE, WL - 4 + CUBE))
        d.rectangle([a[0], a[1], b[0], b[1]], fill=ICE, outline=K, width=max(1, int(z)))
        wa = cam((GX0, WL)); wb = cam((GX1, GY1))
        d.rectangle([0, wa[1], W, H], fill=WATER)
        d.rectangle([a[0] + z, wa[1], b[0] - z, b[1] - z], fill=mix(ICE, WATER, 0.35))
        # facets sparkle pattern growing
        rr = 3 + 30 * za
        for k in range(6):
            an = k * math.pi / 3 + t * 0.6
            p = (90 + math.cos(an) * rr, 165 + math.sin(an) * rr)
            q = (90 + math.cos(an + math.pi / 3) * rr, 165 + math.sin(an + math.pi / 3) * rr)
            d.line([p, q], fill=mix(ICED, CYAN, za), width=1)
            gd.line([p, q], fill=(30, 100, 130), width=3)
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        if za < 0.3:
            draw_john(d, JX + 6, JY + 10, 2, face="neutral")
        return img, za, "zoom"
    img = BG["teal"].copy(); d = ImageDraw.Draw(img)
    zz = 1.25 - 0.25 * ease((t - T_CRYSTAL) / 1.6)
    for (i, k) in LAT_E:
        p, q = LAT[i], LAT[k]
        P = ((p[0] - 90) * zz + 90, (p[1] - 163) * zz + 163); Q = ((q[0] - 90) * zz + 90, (q[1] - 163) * zz + 163)
        d.line([P, Q], fill=YEL, width=1)
        gd.line([P, Q], fill=(110, 95, 20), width=3)
    for i, p in enumerate(LAT):
        P = ((p[0] - 90) * zz + 90, (p[1] - 163) * zz + 163)
        mol(d, P[0], P[1], (i % 3) * 2.1, 1)
    img = add_glow(img, glow, 1.0, 3)
    return img, 1.0, "crystal"

def scene3(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    if t < S3C:
        img = BG["teal" if t < S3B else "purple"].copy(); d = ImageDraw.Draw(img)
        d.rectangle([24, 98, 156, 228], outline=(50, 80, 110))
        g = ease((t - T_HB + 0.1) / 1.0) if t >= S3B else 0.0
        bonds = ease((t - T_LOCK) / 0.6) if t >= S3B else 0.0
        # compressed liquid region (packed close) then lattice
        pos = []
        for i in range(len(LAT)):
            lx, ly, la = liq_pos(i, t if t < S3B else S3B + (t - S3B) * (1 - g))
            if t >= T_CLOSE - 0.2 and t < S3B:
                c = ease((t - T_CLOSE + 0.2) / 0.6)
                ly = ly + (170 - ly) * 0.12 * c
            x = lx + (LAT[i][0] - lx) * g; y = ly + (LAT[i][1] - ly) * g
            pos.append((x, y, la * (1 - g) + (i % 3) * 2.1 * g))
        if bonds > 0:
            for (i, k) in LAT_E:
                p, q = pos[i], pos[k]
                n = int(6 * bonds) + 1
                for s_ in range(n):
                    u0 = s_ / 6; u1 = u0 + 0.09
                    d.line([(p[0] + (q[0] - p[0]) * u0, p[1] + (q[1] - p[1]) * u0),
                            (p[0] + (q[0] - p[0]) * u1, p[1] + (q[1] - p[1]) * u1)], fill=YEL)
                gd.line([p[:2], q[:2]], fill=(int(110 * bonds), int(95 * bonds), 20), width=3)
        for (x, y, a) in pos:
            mol(d, x, y, a, 1)
        if t < S3B and t > T_TUMBLE:   # motion ticks
            for i in range(0, len(pos), 4):
                x, y, _ = pos[i]
                d.point((x - 6, y), fill=MINT); d.point((x - 8, y + 1), fill=MINT)
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        if t < S3B:
            draw_john(d, JX + 6, JY + 10, 2, face="neutral")
        else:
            draw_john(d, JX + 6, JY + 10, 2, face="smile" if t > T_HEX else "surprised")
        return img, {"part": "a" if t < S3B else "b", "g": g, "bonds": bonds}
    # split screen: liquid (small) vs ice (bigger), then floating demo
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    d.line([(90, 92), (90, 182)], fill=MINT); gd.line([(90, 92), (90, 182)], fill=MINT)
    grow = ease((t - T_SPACE + 0.4) / 0.6)
    # left: 9 molecules packed
    d.rectangle([14, 120, 80, 176], outline=CYAN)
    rng = np.random.default_rng(3)
    for k in range(9):
        bx = 22 + (k % 3) * 20 + rng.uniform(-3, 3); by = 130 + (k // 3) * 17 + rng.uniform(-3, 3)
        mol(d, bx + 2 * math.sin(t * 5 + k), by + 2 * math.cos(t * 4 + k), t * 2 + k, 1)
    # right: same 9 molecules in a bigger open box
    hgt = 56 + int(round(5 * grow))
    wid = 66 + int(round(5 * grow))
    rx0, ry1 = 100, 176
    d.rectangle([rx0, ry1 - hgt, rx0 + wid, ry1], outline=YEL)
    gd.rectangle([rx0 - 1, ry1 - hgt - 1, rx0 + wid + 1, ry1 + 1], outline=(110, 95, 20), width=2)
    for k in range(9):
        bx = rx0 + 10 + (k % 3) * (wid - 20) / 2; by = ry1 - hgt + 10 + (k // 3) * (hgt - 20) / 2
        mol(d, bx, by, (k % 3) * 2.1, 1)
    # float demo tank
    if t > T_LIGHT - 0.2:
        d.rectangle([20, 190, 160, 230], fill=WATER, outline=SHADE)
        for x in range(21, 160):
            d.point((x, 196 + (1 if (x + int(t * 10)) % 6 < 2 else 0)), fill=CYAN)
        u = ease((t - T_LIGHT) / 0.9)
        cy = 222 - (222 - 193) * u + (math.sin(t * 4) if u >= 1 else 0)
        d.rectangle([80, cy - 12, 100, cy + 6], fill=ICE, outline=K)
        if t > T_FLOAT - 0.1:
            d.polygon([(58, 186), (64, 178), (70, 186)], fill=MINT)
            gd.rectangle([56, 176, 72, 188], fill=(30, 110, 90))
    img = add_glow(img, glow, 1.0, 3)
    return img, {"part": "c", "grow": grow}

def berg_world(t):
    WH = 600
    img = Image.new("RGB", (W, WH), NAVY); d = ImageDraw.Draw(img)
    img.paste(BG["navy"].crop((0, 0, W, 200)), (0, 0))
    SEA = 196
    for y in range(SEA, WH):
        c = mix((24, 90, 140), (6, 14, 40), (y - SEA) / (WH - SEA))
        d.line([(0, y), (W, y)], fill=c)
    # iceberg: tip above (~10%), the rest under
    tip = [(70, SEA), (80, SEA - 20), (88, SEA - 26), (98, SEA - 18), (108, SEA)]
    under = [(108, SEA), (138, SEA + 40), (160, SEA + 110), (150, SEA + 190), (118, SEA + 250), (78, SEA + 262),
             (40, SEA + 220), (22, SEA + 140), (36, SEA + 60), (70, SEA)]
    d.polygon(under, fill=(120, 190, 225), outline=K)
    d.polygon([(76, SEA + 6), (104, SEA + 6), (128, SEA + 60), (108, SEA + 160), (70, SEA + 200), (46, SEA + 130)], fill=(150, 210, 240))
    d.polygon(tip, fill=ICE, outline=K)
    d.line([(84, SEA - 20), (90, SEA - 8)], fill=ICEL)
    for x in range(0, W):
        d.point((x, SEA + (1 if (x + int(t * 12)) % 7 < 2 else 0)), fill=CYAN)
    draw_john(d, 80, SEA - 26 - 20, 1, face="smile")
    # fish
    for k in range(3):
        fx = (t * 18 + k * 70) % 200 - 10; fy = SEA + 300 + k * 60
        d.rectangle([fx, fy, fx + 6, fy + 3], fill=YEL); d.polygon([(fx, fy + 1), (fx - 3, fy - 1), (fx - 3, fy + 4)], fill=YEL)
    return img

def scene4(t):
    if t < S4B:
        murk = 1 - ease((t - T_YG) / 0.9)
        img = glass_scene(t, murk)
        d = ImageDraw.Draw(img)
        if t > T_90 - 0.3:
            # bracket: ~10% above, ~90% below
            x = GX1 + 6
            top = WL - 4; bot = WL - 4 + CUBE
            d.line([(x, top), (x + 3, top)], fill=WHITE); d.line([(x, WL), (x + 3, WL)], fill=WHITE)
            d.line([(x + 3, top), (x + 3, WL)], fill=WHITE)
            d.line([(x + 3, WL + 1), (x + 3, bot)], fill=YEL, width=2); d.line([(x, bot), (x + 3, bot)], fill=YEL)
        draw_john(d, JX + 6, JY + 10, 2, face="surprised" if t < T_90 + 0.8 else "smile")
        return img, 1.0, 0.45
    world = berg_world(t)
    u = ease((t - T_BERG - 0.2) / 1.6)
    oy = int(0 + 270 * u)
    return world.crop((0, oy, W, oy + H)), 1.0, 0.45

def scene5(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    if t < S5B:
        img = BG["navy"].copy(); d = ImageDraw.Draw(img)
        # lake cross-section
        d.polygon([(0, 112), (30, 112), (40, 120), (140, 120), (150, 112), (180, 112), (180, 240), (0, 240)], fill=(40, 46, 70))
        d.rectangle([30, 120, 150, 236], fill=WATER)
        icef = ease((t - SCENES[4][0]) / 1.0)
        th = int(2 + 8 * icef)
        d.rectangle([30, 120, 150, 120 + th], fill=ICE, outline=K)
        gd.rectangle([30, 118, 150, 122 + th], fill=(60, 110, 130))
        for k in range(3):
            fx = 40 + ((t * 20 + k * 37) % 100); fy = 160 + k * 22 + 3 * math.sin(t * 3 + k)
            col = [YEL, CORAL, MINT][k]
            d.rectangle([fx, fy, fx + 8, fy + 4], fill=col, outline=K)
            d.polygon([(fx, fy + 2), (fx - 4, fy - 1), (fx - 4, fy + 5)], fill=col)
            d.point((fx + 6, fy + 1), fill=K)
        for k in range(5):  # snow
            sx = (k * 41 + t * 6) % 180; sy = (k * 23 + t * 25) % 100 + 10
            d.point((sx, sy), fill=WHITE)
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 10, 2, face="smile")
        return img, 1.0
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    jx, jy = 40, 120
    thumbs = t >= T_SAVE - 0.05
    draw_john(d, jx, jy, 4, face="smile", arm="thumb" if thumbs else None)
    # ice cube buddy with 90% line
    ice_cube(d, 118, 132, 30)
    d.line([(114, 135), (152, 135)], fill=CYAN, width=1)
    d.rectangle([119, 136, 147, 161], fill=mix(ICE, WATER, 0.45))
    if thumbs:
        bx, by2 = 126, 96
        d.polygon([(bx, by2), (bx + 16, by2), (bx + 16, by2 + 24), (bx + 8, by2 + 17), (bx, by2 + 24)], fill=YEL, outline=K)
        gd.rectangle([bx - 3, by2 - 3, bx + 19, by2 + 27], fill=(120, 100, 20))
    img = add_glow(img, glow, 1.2, 3)
    z = 1.06 - 0.06 * ease((t - S5B) / 3)
    return img, z
# ---------------- compose a full frame ----------------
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
    COVER = os.environ.get("COVER")
    if si == 0:
        u = ease((t - 0.2) / 1.6)
        n = int(round(9 * u))
        text_runs(d, FW / 2, 110, [("FROZEN WATER", WHITE)], fit(d, "FROZEN WATER", 980, 96), 10)
        text_runs(d, FW / 2, 215, [("GROWS ", WHITE), (f"+{n}%", YEL)], fit(d, "GROWS +9%", 1000, 116), 12)
        if t > T_GUESS - 0.05 or COVER:
            k = 1.0 if COVER else min(1.0, (t - T_GUESS + 0.05) / 0.15)
            label(d, FW / 2, 390, "GUESS:", MINT, int(30 + 18 * k), center=True)
            label(d, FW / 2, 450, "??% UNDERWATER", CORAL, int(40 + 24 * k), center=True)
    else:
        text_runs(d, FW / 2, 165, [("PIXEL SCIENCE", MINT), ("  EP06", WHITE)], font(SILK, 40), 6)
        text_runs(d, FW / 2, 225, [("WHY ICE ", WHITE), ("FLOATS", YEL)], fit(d, "WHY ICE FLOATS", 1020, 62), 8)
    if si == 1:
        if extra["mode"] == "zoom":
            za = extra["za"]
            vals = ["1 CM", "1 MM", "1 NM"]
            label(d, 36, 400, "SCALE", MINT, 34)
            label(d, 36, 442, vals[min(2, int(za * 2.999))], WHITE if za < 1 else YEL, 56)
        else:
            label(d, FW / 2, 395, "ICE CRYSTAL", YEL, 66, center=True)
            label(d, FW / 2, 475, "WATER MOLECULES", WHITE, 40, center=True)
    if si == 2:
        p = extra["part"]
        if p == "a":
            label(d, FW / 2, 390, "LIQUID", CYAN, 72, center=True)
            if t > T_CLOSE - 0.2:
                label(d, FW / 2, 480, "PACKED CLOSE", WHITE, 44, center=True)
        elif p == "b":
            label(d, FW / 2, 385, "ICE", YEL, 66, center=True)
            if t > T_HB - 0.1:
                label(d, FW / 2, 462, "HYDROGEN BONDS", YEL, 40, center=True)
            if t > T_HEX - 0.1:
                label(d, FW / 2, 515, "OPEN HEXAGONS", MINT, 40, center=True)
        else:
            label(d, FW / 2, 390, "SAME MASS", WHITE, 52, center=True)
            label(d, FW * 0.25, 625, "LIQUID", CYAN, 40, center=True)
            label(d, FW * 0.75, 590, "ICE", YEL, 40, center=True)
            if t > T_SPACE - 0.4:
                label(d, FW * 0.75, 1078, "~9% MORE SPACE", YEL, 30, center=True)
            if t > T_LIGHT - 0.2:
                label(d, FW / 2, 465, "LIGHTER = FLOATS", MINT, 48, center=True)
    if si == 3:
        if extra.get("berg"):
            label(d, FW / 2, 395, "YOU ONLY SEE", WHITE, 50, center=True)
            if t > T_TIP - 0.3:
                label(d, FW / 2, 465, "THE TIP", YEL, 76, center=True)
        else:
            if t < T_90 - 0.3:
                label(d, FW / 2, 420, "YOUR GUESS?", CORAL, 70, center=True)
            else:
                g = ease((t - T_90 + 0.3) / 0.9)
                label(d, FW / 2, 385, "UNDERWATER", WHITE, 44, center=True)
                label(d, FW / 2, 440, f"~{int(round(90 * g))}%", YEL, 100, center=True)
                label(d, (GX1 + 11) * S, (WL - 8) * S - 10, "10%", WHITE, 32)
                label(d, (GX1 + 11) * S, (WL + 14) * S, "90%", YEL, 40)
    if si == 4:
        if t < S5B:
            if t > T_TOP - 0.25:
                label(d, FW / 2, 395, "ICE ON TOP", ICE, 60, center=True)
            if t > T_BELOW - 0.6:
                label(d, FW / 2, 475, "LIQUID BELOW", CYAN, 52, center=True)
        else:
            if t < T_SAVE - 0.1:
                label(d, FW / 2, 400, "~90% HIDDEN", YEL, 70, center=True)
            else:
                label(d, FW / 2, 400, "SAVE FOR", WHITE, 56, center=True)
                label(d, FW / 2, 470, "TRIVIA NIGHT", YEL, 66, center=True)
    # ---- word-synced subtitles ----
    ch = None
    for c in CHUNKS:
        if c[0][0] - 0.02 <= t < c[-1][1] + 0.35:
            ch = c
    if ch is not None:
        nxt = [c for c in CHUNKS if c[0][0] > ch[0][0]]
        if nxt and t >= nxt[0][0][0] - 0.02:
            ch = None
    if ch is not None and not COVER:
        f = font(POP, 74)
        runs = []
        for (w0, w1, w, kw, li) in ch:
            runs.append((w + " ", (YEL if kw else WHITE) if t >= w0 - 0.02 else None))
        widths = [d.textlength(r[0], font=f) for r in runs]
        x = FW / 2 - (sum(widths) - d.textlength(" ", font=f)) / 2
        y = 1420
        for (w, col), wd in zip(runs, widths):
            if col is not None:
                d.text((x, y), w, font=f, fill=col, stroke_width=9, stroke_fill=K)
            x += wd
    return fr

def frame(t):
    si = scene_of(t); extra = {}
    if si == 0:
        img = scene1(t)
        t_hit = T_DROP + 0.32
        sh = ([2, -2, 1, -1][int((t - t_hit) * 30) % 4], 0) if 0 <= t - t_hit < 0.2 else (0, 0)
        fr = upscale_crop(img, 1.02 + 0.06 * ease(t / 5.3), shake=sh)
    elif si == 1:
        img, za, mode = scene2(t); extra.update(za=za, mode=mode); fr = upscale_crop(img)
    elif si == 2:
        img, st = scene3(t); extra.update(st); fr = upscale_crop(img, 1.03 if st["part"] != "c" else 1.0)
    elif si == 3:
        img, z, cyf = scene4(t); extra["berg"] = t >= S4B; fr = upscale_crop(img, z, cyf)
    else:
        img, z = scene5(t); fr = upscale_crop(img, z)
    fr = fr.convert("RGB")
    a = np.asarray(fr).copy()
    g = np.clip((np.arange(380) - 250) / 130.0, 0.25, 1.0)[:, None, None]
    a[:380] = (a[:380] * g + np.array(NAVY) * (1 - g)).astype(np.uint8)
    for s0 in [s for (s, _) in SCENES[1:]] + [S3B, S3C, S4B, S5B, T_CRYSTAL - 0.05]:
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
