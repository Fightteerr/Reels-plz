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
DUR = 27.8
VO = [  # id, start, subtitle words, keyword set
    ("N1-1", 0.20, "Up to 60% of people catch a yawn just by seeing one.", {"60%", "yawn"}),
    ("N1-2", 3.75, "Try not to yawn.", {"not", "yawn."}),
    ("N2-1", 4.85, "Your eyes spot the yawn, and your brain hits copy.", {"eyes", "brain", "copy."}),
    ("N3-1", 7.75, "The big clue? It's social.", {"social."}),
    ("N3-2", 9.25, "You catch yawns most from family, then friends, then strangers.", {"family,", "friends,", "strangers."}),
    ("N4-1", 13.15, "In one study, yawning videos set off yawns about 42% of the time.", {"yawning", "42%"}),
    ("N4-2", 17.65, "Laughing videos? About 9%.", {"Laughing", "9%."}),
    ("N5-1", 20.15, "And most kids don't catch yawns until about age 4.", {"kids", "4."}),
    ("N5-2", 23.20, "Yawned yet? You're in good company.", {"Yawned", "company."}),
    ("N5-3", 25.00, "Save this for your next trivia night.", {"Save", "trivia"}),
]
DURS = json.load(open("vo/durs.json"))
SPOKEN_LEN = {"60%": 13, "42%": 17, "9%.": 12, "4.": 4}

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

T_Y0 = 0.15
T_WAVE = [0.15, 0.85, 1.45]
T_TRY = word_time("N1-2", "Try")
T_JY = word_time("N1-2", "yawn.") + 0.15   # John fails the challenge
T_EYES = word_time("N2-1", "eyes")
T_BRAIN = word_time("N2-1", "brain")
T_COPY = word_time("N2-1", "copy.")
T_SOCIAL = word_time("N3-1", "social.")
T_FAM = word_time("N3-2", "family,")
T_FRI = word_time("N3-2", "friends,")
T_STR = word_time("N3-2", "strangers.")
T_YV = word_time("N4-1", "yawning")
T_42 = word_time("N4-1", "42%")
T_LAUGH = word_time("N4-2", "Laughing")
T_9 = word_time("N4-2", "9%.")
T_KIDS = word_time("N5-1", "kids")
T_AGE = word_time("N5-1", "age")
T_YAWNED = word_time("N5-2", "Yawned")
T_COMP = word_time("N5-2", "company.")
T_SAVE = word_time("N5-3", "Save")

SCENES = [(0.0, 4.7), (4.7, 7.6), (7.6, 13.0), (13.0, 20.0), (20.0, DUR)]
S3B, S5B = 9.2, 23.05
def scene_of(t):
    for i, (a, b) in enumerate(SCENES):
        if a <= t < b:
            return i
    return 4

# ---------------- scenes (low-res art) ----------------
MOUTH = (120, 28, 52); TONGUE = (230, 100, 110)
SKINS = [(242, 201, 160), (198, 140, 100), (150, 98, 66), (232, 180, 140), (250, 214, 180)]
HAIRS = [(60, 40, 30), (20, 20, 30), (200, 120, 50), (110, 70, 40), (230, 200, 90)]
BRAINC = (255, 150, 190); BRAIND = (200, 90, 140)

def yawn_amt(t, t0, hold=1.3):
    if t < t0:
        return 0.0
    u = t - t0
    if u < 0.35:
        return ease(u / 0.35)
    if u < 0.35 + hold:
        return 1.0 - 0.06 * math.sin(u * 9)
    return max(0.0, 1 - (u - 0.35 - hold) / 0.5)

def head(d, cx, cy, r, skin, hair, yawn=0.0, laugh=False, baby=False, wide=False):
    r = int(r)
    if not baby:
        d.ellipse([cx - r - 1, cy - r - 3, cx + r + 1, cy + r * 0.3], fill=hair, outline=K)
    d.ellipse([cx - r, cy - r + 2, cx + r, cy + r], fill=skin, outline=K)
    if not baby:
        d.chord([cx - r, cy - r + 1, cx + r, cy - r * 0.1], 180, 360, fill=hair)
    else:
        d.arc([cx - 3, cy - r - 2, cx + 3, cy - r + 6], 180, 360, fill=K)
    ey = cy - r * 0.05
    ex = r * 0.38
    er = max(1, int(r * 0.09))
    if yawn > 0.45 or laugh:
        for sx in (-1, 1):
            if laugh:
                d.line([(cx + sx * ex - er - 1, ey + 1), (cx + sx * ex, ey - er), (cx + sx * ex + er + 1, ey + 1)], fill=K, width=1)
            else:
                d.line([(cx + sx * ex - er - 1, ey), (cx + sx * ex + er + 1, ey)], fill=K, width=1)
    else:
        er2 = er + (1 if wide or baby else 0)
        for sx in (-1, 1):
            d.rectangle([cx + sx * ex - er2, ey - er2 - 1, cx + sx * ex + er2, ey + er2], fill=K)
            d.point((cx + sx * ex - er2 + 1, ey - er2), fill=WHITE)
    d.rectangle([cx - r * 0.62, cy + r * 0.22, cx - r * 0.42, cy + r * 0.32], fill=BLUSH)
    d.rectangle([cx + r * 0.42, cy + r * 0.22, cx + r * 0.62, cy + r * 0.32], fill=BLUSH)
    my = cy + r * 0.42
    if laugh:
        d.chord([cx - r * 0.42, my - r * 0.22, cx + r * 0.42, my + r * 0.36], 0, 180, fill=MOUTH, outline=K)
        d.rectangle([cx - r * 0.3, my + 1, cx + r * 0.3, my + max(2, r * 0.06)], fill=WHITE)
    elif yawn > 0.03:
        mh = r * 0.62 * yawn
        mw = r * (0.22 + 0.14 * yawn)
        d.ellipse([cx - mw, my - mh * 0.45, cx + mw, my + mh * 0.55], fill=MOUTH, outline=K)
        if yawn > 0.5:
            d.ellipse([cx - mw * 0.55, my + mh * 0.15, cx + mw * 0.55, my + mh * 0.5], fill=TONGUE)
    else:
        d.line([(cx - r * 0.18, my), (cx + r * 0.18, my)], fill=K, width=1)

def zzz(d, x, y, t, col=CYAN):
    for k in range(3):
        ph = (t * 0.8 + k / 3) % 1
        yy = y - ph * 22; xx = x + ph * 8 + k
        s = 2 + k
        d.line([(xx, yy), (xx + s, yy), (xx, yy + s), (xx + s, yy + s)], fill=mix(col, NAVY, ph * 0.8))

def scene1(t):
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    xs = [20, 54, 90, 126, 160]
    order = {2: T_WAVE[0], 1: T_WAVE[1], 3: T_WAVE[2]}
    for i, x in enumerate(xs):
        big = i == 2
        r = 24 if big else 14
        y = 160 if big else 172
        ya = yawn_amt(t, order[i], 1.9) if i in order else 0.0
        if ya > 0.4:
            gd.ellipse([x - r - 6, y - r - 6, x + r + 6, y + r + 6], fill=(30, 110, 90))
        head(d, x, y, r, SKINS[i], HAIRS[i], ya, wide=(i not in order and t > 1.6))
        if i in order and ya > 0.6:
            zzz(d, x + r - 2, y - r, t)
    # "catch" waves from the big yawn
    for k in range(2):
        ph = ((t - T_Y0) * 1.2 + k / 2) % 1
        if t > T_Y0 and t < 2.2:
            rr = 26 + ph * 60
            d.ellipse([90 - rr, 160 - rr * 0.6, 90 + rr, 160 + rr * 0.6], outline=mix(MINT, NAVY, ph), width=1)
    img = add_glow(img, glow, 1.2, 3)
    d = ImageDraw.Draw(img)
    face = "yawn" if T_JY <= t < T_JY + 0.9 else ("surprised" if T_TRY - 0.1 < t < T_JY else "neutral")
    draw_john(d, JX + 6, JY + 10, 2, face=face)
    return img

def eye(d, gd, cam, z, t):
    cx, cy = 90, 160
    def E(x0, y0, x1, y1, **k):
        a = cam((x0, y0)); b = cam((x1, y1)); d.ellipse([a[0], a[1], b[0], b[1]], **k)
    E(cx - 46, cy - 24, cx + 46, cy + 24, fill=WHITE, outline=K, width=max(1, int(2 * z)))
    E(cx - 18, cy - 18, cx + 18, cy + 18, fill=CYAN, outline=K, width=max(1, int(z)))
    E(cx - 13, cy - 13, cx + 13, cy + 13, fill=(20, 120, 160))
    E(cx - 9, cy - 9, cx + 9, cy + 9, fill=K)
    a = cam((cx + 4, cy - 10)); b = cam((cx + 8, cy - 6)); d.rectangle([a[0], a[1], b[0], b[1]], fill=WHITE)
    # tiny reflected yawning face in the pupil
    p = cam((cx, cy + 1))
    rr = 5.5 * z
    if rr > 4:
        head(d, p[0], p[1], rr, SKINS[2], HAIRS[2], yawn_amt(t, 4.75, 3))
    # lashes
    for k in range(5):
        x = cx - 30 + k * 15
        a = cam((x, cy - 22 - (4 if k == 2 else 2))); b = cam((x + (k - 2) * 2, cy - 30))
        d.line([a, b], fill=K, width=max(1, int(2 * z)))

def scene2(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    if t < T_BRAIN - 0.05:
        img = BG["teal"].copy(); d = ImageDraw.Draw(img)
        za = ease((t - T_EYES) / 1.2)
        z = math.exp(math.log(4.5) * za)
        def cam(p):
            return ((p[0] - 90) * z + 90, (p[1] - 161) * z + 160)
        eye(d, gd, cam, z, t)
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        if za < 0.4:
            draw_john(d, JX + 6, JY + 10, 2, face="neutral", arm="point")
        return img, za, "eye"
    img = BG["purple"].copy(); d = ImageDraw.Draw(img)
    # brain icon
    bx, by = 90, 128
    gd.ellipse([bx - 40, by - 28, bx + 40, by + 28], fill=(120, 50, 90))
    for (dx, dy, rx, ry) in ((-16, -4, 20, 18), (14, -6, 22, 18), (-6, 10, 26, 14), (20, 8, 16, 13)):
        d.ellipse([bx + dx - rx, by + dy - ry, bx + dx + rx, by + dy + ry], fill=BRAINC, outline=K)
    for (x0, y0, x1, y1) in ((-26, -6, -8, -10), (-4, -14, 10, -8), (6, 6, 26, 2), (-22, 10, -2, 14), (0, -2, 4, 14)):
        d.line([(bx + x0, by + y0), (bx + x1, by + y1)], fill=BRAIND, width=1)
    d.rectangle([bx - 3, by + 22, bx + 3, by + 34], fill=BRAINC, outline=K)
    # pulse signal down to two faces: seen yawn -> copied yawn
    on = t > T_COPY - 0.15
    head(d, 48, 200, 17, SKINS[2], HAIRS[2], yawn_amt(t, T_BRAIN - 0.05, 3))
    head(d, 132, 200, 17, SKINS[0], HAIRS[0], yawn_amt(t, T_COPY - 0.1, 3))
    for k in range(5):
        x = 70 + k * 9
        lit = on and int((t - T_COPY) * 12) % 5 >= k
        d.rectangle([x, 198, x + 5, 202], fill=YEL if lit else (80, 70, 120))
        if lit:
            gd.rectangle([x - 2, 196, x + 7, 204], fill=(120, 100, 20))
    d.polygon([(112, 194), (118, 200), (112, 206)], fill=YEL if on else (80, 70, 120))
    if on:
        for k in range(4):
            ph = ((t - T_COPY) * 1.5 + k / 4) % 1
            a_ = k * math.pi / 2 + 0.4
            d.rectangle([bx + math.cos(a_) * (34 + ph * 20), by + math.sin(a_) * (26 + ph * 14), bx + math.cos(a_) * (34 + ph * 20) + 1, by + math.sin(a_) * (26 + ph * 14) + 1], fill=YEL)
    img = add_glow(img, glow, 1.1, 3)
    return img, 1.0, "brain"

ROWS = [(116, T_FAM, 112, CORAL, 4), (162, T_FRI, 72, YEL, 1), (208, T_STR, 30, CYAN, 3)]

def scene3(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    if t < S3B:
        img = BG["teal"].copy(); d = ImageDraw.Draw(img)
        cx, cy = 90, 160
        pts = [(cx + 58 * math.cos(k * 2 * math.pi / 5 - math.pi / 2), cy + 54 * math.sin(k * 2 * math.pi / 5 - math.pi / 2)) for k in range(5)]
        lit = t > T_SOCIAL - 0.1
        for k, p in enumerate(pts):
            d.line([(cx, cy), p], fill=MINT if lit else (40, 80, 90), width=2 if lit else 1)
            if lit:
                gd.line([(cx, cy), p], fill=(40, 140, 110), width=4)
                ph = ((t - T_SOCIAL) * 1.4 + k * 0.2) % 1
                q = (cx + (p[0] - cx) * ph, cy + (p[1] - cy) * ph)
                d.rectangle([q[0] - 1, q[1] - 1, q[0] + 1, q[1] + 1], fill=YEL)
        for k, p in enumerate(pts):
            head(d, p[0], p[1], 12, SKINS[k], HAIRS[k], yawn_amt(t, T_SOCIAL + 0.15 * k, 2) if lit else 0)
        head(d, cx, cy, 18, SKINS[1], HAIRS[1], yawn_amt(t, 7.65, 2))
        if lit:  # heart
            hx, hy = cx, cy - 30
            d.polygon([(hx - 6, hy - 2), (hx, hy + 5), (hx + 6, hy - 2), (hx + 4, hy - 5), (hx, hy - 3), (hx - 4, hy - 5)], fill=CORAL, outline=K)
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 10, 2, face="smile" if lit else "neutral")
        return img, {"part": "a"}
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    for i, (y, t0, L, col, si) in enumerate(ROWS):
        on = t > t0 - 0.1
        head(d, 24, y, 13, SKINS[si], HAIRS[si], yawn_amt(t, t0, 4) * (1.0 - 0.3 * i) if on else 0)
        d.rectangle([44, y - 4, 44 + 118, y + 6], outline=(50, 60, 100))
        if on:
            g = ease((t - t0 + 0.1) / 0.6)
            d.rectangle([45, y - 3, 45 + int(L * g), y + 5], fill=col)
            gd.rectangle([43, y - 5, 47 + int(L * g), y + 7], fill=mix((0, 0, 0), col, 0.45))
            if i == 0:
                hx, hy = 40, y - 12
                d.polygon([(hx - 4, hy - 1), (hx, hy + 3), (hx + 4, hy - 1), (hx + 3, hy - 3), (hx, hy - 2), (hx - 3, hy - 3)], fill=CORAL, outline=K)
    img = add_glow(img, glow, 1.0, 3)
    return img, {"part": "b"}

def tv(d, gd, x0, y0, col):
    d.rectangle([x0 - 2, y0 - 2, x0 + 62, y0 + 48], fill=(40, 44, 70), outline=K)
    d.rectangle([x0 + 3, y0 + 3, x0 + 57, y0 + 43], fill=mix(NAVY, col, 0.25))
    gd.rectangle([x0, y0, x0 + 60, y0 + 46], fill=mix((0, 0, 0), col, 0.35))
    d.line([(x0 + 20, y0 - 2), (x0 + 12, y0 - 12)], fill=SHADE); d.line([(x0 + 40, y0 - 2), (x0 + 48, y0 - 12)], fill=SHADE)

def scene4(t):
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    d.line([(90, 70), (90, 236)], fill=MINT); gd.line([(90, 70), (90, 236)], fill=MINT)
    tv(d, gd, 14, 100, MINT); tv(d, gd, 106, 100, YEL)
    head(d, 44, 124, 15, SKINS[3], HAIRS[3], yawn_amt(t, T_YV - 0.1, 2.5) if (t - T_YV) % 3.2 < 2.4 or t < T_YV else 0)
    bounce = 1 if int(t * 8) % 2 and t > T_LAUGH - 0.1 else 0
    head(d, 136, 124 - bounce, 15, SKINS[4], HAIRS[4], laugh=t > T_LAUGH - 0.1)
    # audience reaction bars
    base = 226
    g1 = ease((t - T_42 + 0.3) / 0.9)
    h1 = int(42 * 1.25 * g1)
    d.rectangle([28, base - 60, 60, base], outline=(50, 60, 100))
    d.rectangle([120, base - 60, 152, base], outline=(50, 60, 100))
    if h1 > 0:
        d.rectangle([29, base - h1, 59, base - 1], fill=MINT); gd.rectangle([26, base - h1 - 2, 62, base + 1], fill=(30, 110, 90))
    g2 = ease((t - T_9 + 0.2) / 0.5)
    h2 = int(9 * 1.25 * g2)
    if h2 > 0:
        d.rectangle([121, base - h2, 151, base - 1], fill=YEL)
    img = add_glow(img, glow, 1.0, 3)
    return img

def scene5(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    if t < S5B:
        img = BG["teal"].copy(); d = ImageDraw.Draw(img)
        head(d, 52, 150, 22, SKINS[1], HAIRS[1], yawn_amt(t, 20.0, 1.6) if (t - 20.0) % 2.4 < 2.2 else 0)
        # baby: unimpressed
        head(d, 128, 172, 17, SKINS[4], HAIRS[4], 0, baby=True, wide=True)
        d.rectangle([124, 182, 132, 186], fill=CYAN, outline=K)  # pacifier
        img = add_glow(img, glow, 1.0, 3)
        return img, 1.0
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    jx, jy = 58, 120
    face = "yawn" if T_YAWNED - 0.05 < t < T_YAWNED + 1.2 else "smile"
    thumbs = t >= T_SAVE - 0.05
    draw_john(d, jx, jy, 4, face=face, arm="thumb" if thumbs else None)
    if face == "yawn":
        zzz(d, jx + 62, jy - 2, t, MINT)
    if thumbs:
        bx, by2 = 140, 104
        d.polygon([(bx, by2), (bx + 16, by2), (bx + 16, by2 + 24), (bx + 8, by2 + 17), (bx, by2 + 24)], fill=YEL, outline=K)
        gd.rectangle([bx - 3, by2 - 3, bx + 19, by2 + 27], fill=(120, 100, 20))
    img = add_glow(img, glow, 1.2, 3)
    z = 1.06 - 0.06 * ease((t - S5B) / 4)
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
        text_runs(d, FW / 2, 110, [("THIS YAWN IS", WHITE)], fit(d, "THIS YAWN IS", 980, 96), 10)
        text_runs(d, FW / 2, 215, [("CONTAGIOUS", YEL)], fit(d, "CONTAGIOUS", 1000, 116), 12)
        u = ease((t - 0.1) / 1.6)
        n = int(round(60 * u))
        label(d, FW / 2, 368, "CATCH RATE", MINT, 36, center=True)
        label(d, FW / 2, 412, f"UP TO {n}%", YEL if u >= 1 else WHITE, 84, center=True)
        if t > T_TRY - 0.05 or os.environ.get("COVER"):
            k = 1.0 if os.environ.get("COVER") else min(1.0, (t - T_TRY + 0.05) / 0.15)
            label(d, FW / 2, 600, "TRY NOT TO YAWN", CORAL, int(40 + 26 * k), center=True)
        if t > T_JY:
            label(d, 760, 1290, "OOPS", CORAL, 40)
    else:
        text_runs(d, FW / 2, 165, [("PIXEL SCIENCE", MINT), ("  EP05", WHITE)], font(SILK, 40), 6)
        text_runs(d, FW / 2, 225, [("WHY YAWNS ", WHITE), ("SPREAD", YEL)], fit(d, "WHY YAWNS SPREAD", 1020, 62), 8)
    if si == 1:
        if extra["mode"] == "eye":
            za = extra["za"]
            vals = ["10 CM", "3 CM", "1 CM"]
            label(d, 36, 420, "VIEW", MINT, 34)
            label(d, 36, 462, vals[min(2, int(za * 2.999))], WHITE if za < 1 else YEL, 56)
            if t > T_EYES - 0.1:
                label(d, FW - 40 - d.textlength("1. SEE IT", font=font(SILK, 46)), 440, "1. SEE IT", WHITE, 46)
        else:
            label(d, FW / 2, 400, "1. SEE IT", WHITE, 50, center=True)
            if t > T_COPY - 0.15:
                label(d, FW / 2, 470, "2. COPY IT", YEL, 62, center=True)
    if si == 2:
        if extra["part"] == "a":
            if t > T_SOCIAL - 0.1:
                label(d, FW / 2, 400, "IT'S SOCIAL", MINT, 72, center=True)
        else:
            label(d, FW / 2, 395, "WHO YOU CATCH IT FROM", WHITE, 40, center=True)
            names = ["FAMILY", "FRIENDS", "STRANGERS"]
            for i, (y, t0, L, col, _) in enumerate(ROWS):
                if t > t0 - 0.1:
                    label(d, 44 * S, (y - 22) * S + 6, names[i], col, 40)
            if t > T_STR + 0.4:
                label(d, FW / 2, 1300, "CLOSER = MORE CATCHY", YEL, 44, center=True)
    if si == 3:
        label(d, FW * 0.25, 400, "YAWN VIDEO", MINT, 42, center=True)
        label(d, FW * 0.75, 400, "LAUGH VIDEO", YEL, 42, center=True)
        if t > T_42 - 0.3:
            g = ease((t - T_42 + 0.3) / 0.9)
            label(d, FW * 0.25, 860, f"~{int(round(42 * g))}%", MINT, 64, center=True)
        if t > T_9 - 0.2:
            label(d, FW * 0.75, 860, "~9%", YEL, 64, center=True)
        if t > T_9 + 0.5:
            label(d, FW / 2, 455, "x4+ MORE YAWNS", WHITE, 44, center=True)
    if si == 4:
        if t < S5B:
            label(d, FW / 2, 400, "MOST KIDS", WHITE, 56, center=True)
            if t > T_AGE - 0.1:
                label(d, FW / 2, 470, "CATCH YAWNS ~AGE 4+", YEL, 50, center=True)
            if t > T_KIDS:
                label(d, 850, 880 - 8 * (int(t * 3) % 2), "?", YEL, 80)
            label(d, 768, 1160, "AGE <4", CYAN, 36, center=True)
        else:
            if t < T_SAVE - 0.1:
                label(d, FW / 2, 400, "YAWNED YET?", YEL, 76, center=True)
                if t > T_COMP - 0.2:
                    label(d, FW / 2, 500, "UP TO 60% DO", WHITE, 52, center=True)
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
    if ch is not None and not os.environ.get("COVER"):
        f = font(POP, 74)
        runs = []
        for (w0, w1, w, kw, li) in ch:
            runs.append((w + " ", (YEL if kw else WHITE) if t >= w0 - 0.02 else None))
        widths = [d.textlength(r[0], font=f) for r in runs]
        x = FW / 2 - (sum(widths) - d.textlength(" ", font=f)) / 2
        y = 1400 if si != 3 else 1460
        for (w, col), wd in zip(runs, widths):
            if col is not None:
                d.text((x, y), w, font=f, fill=col, stroke_width=9, stroke_fill=K)
            x += wd
    return fr

def frame(t):
    si = scene_of(t); extra = {}
    if si == 0:
        img = scene1(t)
        sh = ([2, -2, 1, -1][int((t - T_Y0) * 30) % 4], 0) if 0 <= t - T_Y0 < 0.2 or 0 <= t - T_JY < 0.2 else (0, 0)
        fr = upscale_crop(img, 1.02 + 0.06 * ease(t / 4.7), shake=sh)
    elif si == 1:
        img, za, mode = scene2(t); extra.update(za=za, mode=mode); fr = upscale_crop(img)
    elif si == 2:
        img, st = scene3(t); extra.update(st); fr = upscale_crop(img, 1.03)
    elif si == 3:
        img = scene4(t); fr = upscale_crop(img)
    else:
        img, z = scene5(t); fr = upscale_crop(img, z)
    fr = fr.convert("RGB")
    a = np.asarray(fr).copy()
    g = np.clip((np.arange(380) - 250) / 130.0, 0.25, 1.0)[:, None, None]
    a[:380] = (a[:380] * g + np.array(NAVY) * (1 - g)).astype(np.uint8)
    for s0 in [s for (s, _) in SCENES[1:]] + [S3B, S5B, T_BRAIN - 0.05]:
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
