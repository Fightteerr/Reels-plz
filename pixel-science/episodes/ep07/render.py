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
DUR = 28.6
VO = [  # id, start, subtitle words, keyword set
    ("N1-1", 0.20, "Wrinkly fingers grip wet things about 12% faster.", {"Wrinkly", "12%"}),
    ("N1-2", 3.40, "So, is it soggy skin? Or is your body doing it on purpose? Guess.", {"soggy", "purpose?", "Guess."}),
    ("N2-1", 6.70, "Zoom in under the skin. It's on purpose.", {"Zoom", "purpose."}),
    ("N3-1", 8.70, "Your nerves tell tiny blood vessels to squeeze.", {"nerves", "squeeze."}),
    ("N3-2", 11.20, "The fingertip shrinks a bit, so the skin folds into ridges.", {"shrinks", "ridges."}),
    ("N3-3", 14.40, "Proof: fingers with nerve damage don't wrinkle.", {"Proof:", "damage", "wrinkle."}),
    ("N4-1", 16.90, "Scientists think the ridges work like rain treads on tires.", {"rain", "treads"}),
    ("N4-2", 20.05, "Wet marbles moved 12% faster. Dry ones? No difference.", {"Wet", "12%", "Dry", "difference."}),
    ("N5-1", 23.60, "Your fingers grow rain tires.", {"rain", "tires."}),
    ("N5-2", 25.45, "Save this for your next trivia night.", {"Save", "trivia"}),
]
DURS = json.load(open("vo/durs.json"))
SPOKEN_LEN = {"12%": 15}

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

T_DIP = 0.15
T_SOGGY = word_time("N1-2", "soggy")
T_ORB = word_time("N1-2", "Or")
T_GUESS = word_time("N1-2", "Guess.")
T_ZOOM = word_time("N2-1", "Zoom")
T_PURP = word_time("N2-1", "It's")
T_NERVE = word_time("N3-1", "nerves")
T_SQZ = word_time("N3-1", "squeeze.")
T_SHRINK = word_time("N3-2", "shrinks")
T_FOLD = word_time("N3-2", "folds")
T_PROOF = word_time("N3-3", "Proof:")
T_DMG = word_time("N3-3", "damage")
T_TREAD = word_time("N4-1", "treads")
T_WET = word_time("N4-2", "Wet")
T_12 = word_time("N4-2", "12%")
T_DRY = word_time("N4-2", "Dry")
T_NODIFF = word_time("N4-2", "difference.")
T_TIRES = word_time("N5-1", "tires.")
T_SAVE = word_time("N5-2", "Save")

S3B, S3C, S4B, S5B = 11.05, 14.25, 19.95, 25.35
SCENES = [(0.0, 6.6), (6.6, 8.6), (8.6, 16.75), (16.75, 23.5), (23.5, DUR)]
def scene_of(t):
    for i, (a, b) in enumerate(SCENES):
        if a <= t < b:
            return i
    return 4

# ---------------- scenes (art helpers) ----------------
SKIND = (214, 160, 120)    # wrinkle shadow
SKINL = (255, 226, 196)
NAIL = (255, 214, 214)
WATER = (20, 70, 120); WATERD = (12, 40, 80)
VESSEL = (220, 60, 80); VESSELD = (150, 30, 50)
NERVE = YEL

def finger(d, x0, y0, w, h, wrinkle, nail=True, ridges=7):
    """vertical finger, tip at top. wrinkle 0..1"""
    r = w // 2
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=r, fill=SKIN, outline=K, width=2)
    d.rectangle([x0 + 3, y0 + r, x0 + 5, y0 + h - 2], fill=SKINL)
    d.rectangle([x0 + w - 6, y0 + r // 2, x0 + w - 3, y0 + h - 2], fill=SKIND)
    if nail:
        nx0, nx1 = x0 + w * 0.25, x0 + w * 0.75
        d.rounded_rectangle([nx0, y0 + 4, nx1, y0 + 4 + w * 0.45], radius=4, fill=NAIL, outline=K)
        d.rectangle([nx0 + 2, y0 + 6, nx0 + 4, y0 + 10], fill=WHITE)
    if wrinkle > 0:
        n = ridges
        for k in range(n):
            yy = y0 + r + 4 + k * (h - r - 8) / n
            amp = 2.6 * wrinkle
            pts = []
            for xi in range(int(x0 + 3), int(x0 + w - 2)):
                pts.append((xi, yy + amp * math.sin((xi - x0) * 0.55 + k)))
            if wrinkle > 0.15:
                d.line(pts, fill=mix(SKIN, (170, 110, 80), min(1, wrinkle * 1.4)), width=1)
            if wrinkle > 0.5:
                d.line([(p[0], p[1] + 1) for p in pts], fill=SKINL, width=1)

def water_over(img, y0, y1, x0=0, x1=W, alpha=0.45, t=0.0, dither=True):
    a = np.asarray(img).astype(np.float32)
    reg = a[y0:y1, x0:x1]
    a[y0:y1, x0:x1] = reg * (1 - alpha) + np.array(WATER, np.float32) * alpha
    yy, xx = np.mgrid[y0:y1, x0:x1]
    dith = dither & (BAYER[yy % 4, xx % 4] < 0.2) & (((yy - y0) / max(1, (y1 - y0))) > BAYER[yy % 4, xx % 4] * 2)
    a[y0:y1, x0:x1][dith] = np.array(WATERD, np.float32)
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(img)
    for x in range(x0, x1):
        d.point((x, y0 + (1 if (x + int(t * 10)) % 6 < 2 else 0)), fill=CYAN)
    return img

def qmark(d, gd, qx, qy, col, sc=3):
    pts = [(0, 0), (1, 0), (2, 0), (3, 1), (3, 2), (2, 3), (1, 4), (1, 5), (1, 7)]
    for (u_, v_) in pts:
        d.rectangle([qx + u_ * sc, qy + v_ * sc, qx + u_ * sc + sc - 1, qy + v_ * sc + sc - 1], fill=col)
    if gd is not None:
        gd.rectangle([qx - 2, qy - 2, qx + 4 * sc + 1, qy + 8 * sc + 1], fill=mix((0, 0, 0), col, 0.35))

WL1 = 122   # water line scene 1

def scene1(t):
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    # bowl
    d.rectangle([22, WL1 - 4, 158, 248], fill=(16, 24, 52))
    u = ease((t - T_DIP) / 0.3) if t >= T_DIP else 0
    fy = int(98 + 36 * u) + (int(round(math.sin(t * 2.0))) if u >= 1 else 0)
    wr = ease((t - 0.55) / 1.6)
    finger(d, 66, fy, 48, 246 - fy, wr)
    img = water_over(img, WL1, 246, 24, 157, 0.15, t, dither=False)
    d = ImageDraw.Draw(img)
    d.rectangle([22, WL1 - 4, 158, 248], outline=SHADE, width=2)
    # splash
    ts = T_DIP + 0.3
    if 0 <= t - ts < 0.7:
        v = (t - ts) / 0.7
        for k in range(12):
            ang = math.pi * (0.08 + 0.84 * k / 11)
            r = 10 + 50 * v
            px_ = 90 - math.cos(ang) * r; py_ = WL1 - math.sin(ang) * r * 0.9 + 60 * v * v
            d.rectangle([px_, py_, px_ + 2, py_ + 2], fill=CYAN if k % 2 else WHITE)
    # time-lapse clock (wrinkles forming)
    if 0.5 < t < 2.4:
        cx, cy = 34, 116
        d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=NAVY, outline=WHITE, width=2)
        an = (t - 0.5) * 9
        d.line([(cx, cy), (cx + 7 * math.sin(an), cy - 7 * math.cos(an))], fill=YEL, width=2)
        gd.ellipse([cx - 11, cy - 11, cx + 11, cy + 11], fill=(40, 40, 20))
    # question marks during the guess
    if t > T_SOGGY - 0.1:
        for k, (qx, qy) in enumerate(((30, 112), (140, 120), (28, 140), (146, 146))):
            ph = (t * 1.3 + k * 0.25) % 1
            if ph < 0.75:
                qmark(d, gd, qx, qy - int(ph * 6), YEL if k % 2 == 0 else MINT)
    img = add_glow(img, glow, 1.0, 3)
    d = ImageDraw.Draw(img)
    face = "surprised" if T_SOGGY - 0.1 < t < T_ORB + 0.8 else "neutral"
    draw_john(d, JX + 6, JY + 10, 2, face=face, arm="point" if t > T_GUESS - 0.2 else None)
    return img

# cross-section of the fingertip
def skin_section(t, sq=0.0, sig=None, fold=0.0, shrink=0.0):
    """sq: vessel squeeze 0..1, sig: nerve pulse phase 0..1 or None, fold: surface ridge amp, shrink: tissue volume loss"""
    img = BG["purple"].copy(); d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    top = 112 + int(10 * shrink)
    # surface with folds
    pts = []
    for x in range(0, W + 1, 2):
        pts.append((x, top + fold * 7 * math.sin(x * 0.18)))
    poly = pts + [(W, 236), (0, 236)]
    d.polygon(poly, fill=(236, 170, 150))
    d.line(pts, fill=K, width=2)
    epi = [(p[0], p[1] + 8) for p in pts]
    d.line(epi, fill=SKIND, width=1)
    # tissue dots
    rng = np.random.default_rng(5)
    for _ in range(40):
        x, y = rng.uniform(4, 176), rng.uniform(top + 16, 232)
        d.point((x, y), fill=(210, 140, 130))
    # blood vessels (horizontal tubes)
    for k, vy in enumerate((158 + int(6 * shrink), 196 + int(4 * shrink))):
        th = int(round(10 - 6 * sq))
        d.rectangle([0, vy - th // 2, W, vy + th // 2], fill=VESSEL, outline=K)
        d.line([(0, vy - th // 2 + 2), (W, vy - th // 2 + 2)], fill=CORAL)
        # flowing cells
        for j in range(8):
            cx = (j * 26 + t * (40 - 25 * sq) + k * 13) % (W + 10) - 5
            d.rectangle([cx, vy - 1, cx + 3, vy + 1], fill=VESSELD)
        gd.rectangle([0, vy - th // 2 - 1, W, vy + th // 2 + 1], fill=(80, 20, 25))
    # nerve: diagonal yellow line from bottom-left
    npts = [(0, 228), (40, 214), (80, 206), (120, 184), (176, 176)]
    d.line(npts, fill=NERVE, width=2)
    gd.line(npts, fill=(110, 95, 20), width=4)
    if sig is not None:
        for off in (0.0, 0.33, 0.66):
            ph = (sig + off) % 1
            seg = ph * (len(npts) - 1); i = min(int(seg), len(npts) - 2); f = seg - i
            px_ = npts[i][0] + (npts[i + 1][0] - npts[i][0]) * f; py_ = npts[i][1] + (npts[i + 1][1] - npts[i][1]) * f
            d.rectangle([px_ - 2, py_ - 2, px_ + 2, py_ + 2], fill=WHITE)
            gd.rectangle([px_ - 5, py_ - 5, px_ + 5, py_ + 5], fill=(150, 150, 60))
    img = add_glow(img, glow, 1.0, 3)
    return img

def scene2(t):
    if t < T_ZOOM + 0.9:
        img = BG["navy"].copy(); d = ImageDraw.Draw(img)
        za = ease((t - SCENES[1][0]) / 0.9)
        z = math.exp(math.log(6) * za)
        def cam(p):
            return ((p[0] - 90) * z + 90, (p[1] - 150) * z + 150)
        a = cam((66, 136)); b = cam((114, 300))
        d.rounded_rectangle([a[0], a[1], b[0], b[1]], radius=int(24 * z), fill=SKIN, outline=K, width=max(2, int(z)))
        for k in range(7):
            yy = 136 + 28 + k * 16
            p0 = cam((69, yy)); p1 = cam((111, yy))
            d.line([p0, p1], fill=SKIND, width=max(1, int(z * 0.7)))
        d = ImageDraw.Draw(img)
        if za < 0.3:
            draw_john(d, JX + 6, JY + 10, 2)
        return img, za, "zoom"
    img = skin_section(t, sq=0.0, fold=0.4)
    d = ImageDraw.Draw(img)
    if t > T_PURP - 0.05:
        # big check stamp
        k = min(1.0, (t - T_PURP + 0.05) / 0.15)
        s = int(3 + 2 * (1 - k))
        pts = [(0, 3), (1, 4), (2, 5), (3, 4), (4, 3), (5, 2), (6, 1), (7, 0)]
        for (u_, v_) in pts:
            d.rectangle([62 + u_ * s * 2, 124 + v_ * s * 2, 62 + u_ * s * 2 + s * 2, 124 + v_ * s * 2 + s * 2], fill=MINT, outline=K)
    draw_john(d, JX + 6, JY + 10, 2, face="surprised" if t > T_PURP else "neutral")
    return img, 1.0, "section"

def side_tip(d, x0, y0, w, h, fold, shrink):
    """finger in side profile, tip at top; fold makes a ridged outline"""
    ww = w - int(6 * shrink)
    xc = x0 + w / 2
    pts = []
    for yy in range(int(y0), int(y0 + h)):
        rel = (yy - y0) / 22.0
        half = ww / 2 * (math.sqrt(max(0, 1 - (1 - min(1, rel)) ** 2)))
        amp = fold * 4.0 * (math.sin(yy * 0.7) if yy > y0 + 10 else 0)
        pts.append((xc - half - amp, xc + half + amp, yy))
    for (l, r, yy) in pts:
        d.line([(l, yy), (r, yy)], fill=SKIN)
    for (l, r, yy) in pts:
        d.point((l, yy), fill=K); d.point((r, yy), fill=K)
    d.line([(xc - ww / 2, y0 + h), (xc + ww / 2, y0 + h)], fill=K)
    if fold > 0.2:
        for k in range(6):
            yy = y0 + 20 + k * (h - 26) / 6
            d.line([(xc - ww / 2 + 5, yy), (xc + ww / 2 - 5, yy + 1)], fill=mix(SKIN, (170, 110, 80), fold))

def scene3(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    if t < S3B:
        sq = ease((t - T_SQZ + 0.1) / 0.6)
        img = skin_section(t, sq=sq, sig=((t - T_NERVE) * 1.6) % 1 if t > T_NERVE - 0.1 else None, fold=0.4 + 0.3 * sq)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 10, 2, face="surprised" if t > T_SQZ else "neutral")
        return img, {"part": "a", "sq": sq}
    if t < S3C:
        img = BG["teal"].copy(); d = ImageDraw.Draw(img)
        sh = ease((t - T_SHRINK) / 0.8)
        fo = ease((t - T_FOLD) / 0.8)
        # ghost of the original size
        side_tip(d, 50, 100, 80, 130, 0.0, 0.0)
        a = np.asarray(img).astype(np.float32)
        a = a * 0.45 + np.asarray(BG["teal"], np.float32) * 0.55
        img = Image.fromarray(a.astype(np.uint8)); d = ImageDraw.Draw(img)
        finger(d, 50 + int(5 * sh), 100 + int(5 * sh), 80 - int(10 * sh), 130 - int(5 * sh), fo, nail=False, ridges=8)
        # inward arrows
        if t > T_SHRINK and t < T_FOLD + 0.4:
            for (ax, sg) in ((40, 1), (140, -1)):
                for k in range(3):
                    yy = 140 + k * 26
                    d.polygon([(ax, yy - 4), (ax + 6 * sg, yy), (ax, yy + 4)], fill=CORAL)
                    gd.rectangle([ax - 3, yy - 6, ax + 3, yy + 6], fill=(100, 40, 40))
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 10, 2, face="smile" if t > T_FOLD + 0.3 else "neutral")
        return img, {"part": "b"}
    # split: nerve OK vs nerve damage, both soaked
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    d.line([(90, 96), (90, 236)], fill=MINT); gd.line([(90, 96), (90, 236)], fill=MINT)
    w1 = ease((t - S3C - 0.2) / 1.0)
    finger(d, 24, 118, 42, 118, w1, ridges=6)
    finger(d, 114, 118, 42, 118, 0.0, ridges=6)
    # nerves
    d.line([(45, 236), (45, 170)], fill=NERVE, width=2); gd.line([(45, 236), (45, 170)], fill=(110, 95, 20), width=4)
    d.line([(135, 236), (135, 214)], fill=NERVE, width=2); d.line([(135, 200), (135, 170)], fill=NERVE, width=2)
    if t > T_DMG - 0.1:
        for k in range(-3, 4):
            d.rectangle([135 + k * 2 - 1, 207 + k * 2 - 1, 135 + k * 2 + 1, 207 + k * 2 + 1], fill=CORAL)
            d.rectangle([135 + k * 2 - 1, 207 - k * 2 - 1, 135 + k * 2 + 1, 207 - k * 2 + 1], fill=CORAL)
        gd.rectangle([125, 197, 145, 217], fill=(120, 40, 40))
    img = water_over(img, 196, 236, 4, 176, 0.3, t, dither=False)
    img = add_glow(img, glow, 1.0, 3)
    return img, {"part": "c", "w1": w1}

def tire(d, cx, cy, r, ang):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(40, 42, 56), outline=K, width=2)
    for k in range(12):
        a = ang + k * math.pi / 6
        x0, y0 = cx + math.cos(a) * (r - 1), cy + math.sin(a) * (r - 1)
        x1, y1 = cx + math.cos(a + 0.12) * (r - 7), cy + math.sin(a + 0.12) * (r - 7)
        d.line([(x0, y0), (x1, y1)], fill=(90, 94, 120), width=2)
    d.ellipse([cx - r * 0.5, cy - r * 0.5, cx + r * 0.5, cy + r * 0.5], fill=SHADE, outline=K)
    d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=PANTS)

def scene4(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    if t < S4B:
        img = BG["navy"].copy(); d = ImageDraw.Draw(img)
        # wet road
        d.rectangle([0, 200, W, 236], fill=(30, 36, 60))
        for x in range(0, W, 6):
            d.point(((x + int(t * 60)) % W, 202), fill=CYAN)
        # rain
        for k in range(24):
            rx = (k * 37) % W; ry = (k * 53 + t * 220) % 110 + 92
            d.line([(rx, ry), (rx - 2, ry + 5)], fill=(90, 150, 220))
        tire(d, 64, 170, 30, t * 6)
        # spray from the treads
        for k in range(8):
            ph = (t * 2.5 + k / 8) % 1
            sx = 96 + ph * 40; sy = 196 - math.sin(ph * math.pi) * 18 - k % 3 * 3
            d.rectangle([sx, sy, sx + 2, sy + 2], fill=CYAN)
            gd.rectangle([sx - 1, sy - 1, sx + 3, sy + 3], fill=(20, 80, 110))
        # small wrinkly fingertip compared
        if t > T_TREAD - 0.3:
            finger(d, 126, 128, 30, 64, 1.0, ridges=4)
            d.rectangle([110, 150, 120, 152], fill=WHITE); d.rectangle([110, 156, 120, 158], fill=WHITE)
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 10, 2, face="smile" if t > T_TREAD else "neutral")
        return img, {"part": "a"}
    # race: wrinkled vs smooth moving wet marbles
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    d.line([(90, 96), (90, 236)], fill=MINT); gd.line([(90, 96), (90, 236)], fill=MINT)
    dry = t > T_DRY - 0.1
    p_l = clamp01((t - S4B - 0.1) / 2.2)
    p_r = clamp01((t - S4B - 0.1) / (2.2 * 1.12 if not dry else 2.2))
    if dry:
        p_l = p_r = clamp01((t - T_DRY + 0.1) / 1.0)
    for side, (bx, p, wr) in enumerate(((10, p_l, 1.0), (100, p_r, 0.0))):
        # two bowls
        d.rectangle([bx, 206, bx + 28, 222], fill=(16, 24, 52) if dry else WATER, outline=SHADE)
        d.rectangle([bx + 44, 206, bx + 72, 222], fill=(16, 24, 52), outline=SHADE)
        n_moved = int(p * 5)
        for k in range(5 - n_moved):
            d.ellipse([bx + 3 + (k % 3) * 8, 200 + (k // 3) * 6, bx + 9 + (k % 3) * 8, 206 + (k // 3) * 6], fill=[CORAL, MINT, YEL, CYAN, CORAL][k], outline=K)
        for k in range(n_moved):
            d.ellipse([bx + 47 + (k % 3) * 8, 200 + (k // 3) * 6, bx + 53 + (k % 3) * 8, 206 + (k // 3) * 6], fill=[CORAL, MINT, YEL, CYAN, CORAL][k], outline=K)
        # finger hopping between bowls
        ph = (p * 5) % 1
        fx = bx + 20 + 34 * math.sin(ph * math.pi / 2 if ph < 0.5 else (1 - ph) * math.pi) ** 1
        fx = bx + 8 + 40 * (0.5 - 0.5 * math.cos(ph * 2 * math.pi)) if p < 1 else bx + 46
        finger(d, fx, 128, 24, 66, wr, nail=False, ridges=4)
        # progress bar
        d.rectangle([bx, 108, bx + 72, 116], outline=WHITE)
        d.rectangle([bx + 1, 109, bx + 1 + 70 * p, 115], fill=YEL if side == 0 else SHADE)
        if not dry and p >= 1 and side == 0:
            gd.rectangle([bx - 2, 106, bx + 74, 118], fill=(110, 95, 20))
    if not dry:
        img = water_over(img, 207, 222, 11, 38, 0.3, t)
        img = water_over(img, 207, 222, 101, 128, 0.3, t)
    img = add_glow(img, glow, 1.0, 3)
    return img, {"part": "b", "dry": dry}

def scene5(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    if t < S5B:
        img = BG["teal"].copy(); d = ImageDraw.Draw(img)
        # finger wearing a tire-tread pattern + rain
        for k in range(20):
            rx = (k * 41) % W; ry = (k * 29 + t * 200) % 130 + 92
            d.line([(rx, ry), (rx - 2, ry + 5)], fill=(90, 150, 220))
        finger(d, 66, 112, 48, 124, 1.0, ridges=8)
        tire(d, 138, 140, 16, t * 5)
        tire(d, 38, 190, 14, -t * 5)
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 10, 2, face="smile")
        return img, 1.0
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    jx, jy = 40, 120
    thumbs = t >= T_SAVE - 0.05
    draw_john(d, jx, jy, 4, face="smile", arm="thumb" if thumbs else None)
    finger(d, 122, 128, 30, 76, 1.0, ridges=5)
    if thumbs:
        bx, by2 = 128, 96
        d.polygon([(bx, by2), (bx + 16, by2), (bx + 16, by2 + 24), (bx + 8, by2 + 17), (bx, by2 + 24)], fill=YEL, outline=K)
        gd.rectangle([bx - 3, by2 - 3, bx + 19, by2 + 27], fill=(120, 100, 20))
    img = add_glow(img, glow, 1.2, 3)
    z = 1.06 - 0.06 * ease((t - S5B) / 3)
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
    COVER = os.environ.get("COVER")
    if si == 0:
        u = 1.0 if COVER else ease((t - 0.2) / 1.6)
        n = int(round(12 * u))
        text_runs(d, FW / 2, 110, [("WRINKLY FINGERS", WHITE)], fit(d, "WRINKLY FINGERS", 1000, 96), 10)
        text_runs(d, FW / 2, 215, [("WET GRIP ", WHITE), (f"+{n}%", YEL)], fit(d, "WET GRIP +12%", 1000, 110), 12)
        if t > T_SOGGY - 0.05 or COVER:
            k = 1.0 if COVER else min(1.0, (t - T_SOGGY + 0.05) / 0.15)
            label(d, FW / 2, 390, "SOGGY SKIN?", CORAL, int(36 + 22 * k), center=True)
        if t > T_ORB - 0.05 or COVER:
            k = 1.0 if COVER else min(1.0, (t - T_ORB + 0.05) / 0.15)
            label(d, FW / 2, 465, "OR ON PURPOSE?", MINT, int(36 + 22 * k), center=True)
    else:
        text_runs(d, FW / 2, 165, [("PIXEL SCIENCE", MINT), ("  EP07", WHITE)], font(SILK, 40), 6)
        text_runs(d, FW / 2, 225, [("WHY FINGERS ", WHITE), ("WRINKLE", YEL)], fit(d, "WHY FINGERS WRINKLE", 1020, 62), 8)
    if si == 1:
        if extra["mode"] == "zoom":
            za = extra["za"]
            vals = ["1 CM", "1 MM", "0.1 MM"]
            label(d, 36, 400, "SCALE", MINT, 34)
            label(d, 36, 442, vals[min(2, int(za * 2.999))], WHITE if za < 1 else YEL, 56)
        else:
            label(d, FW / 2, 395, "UNDER THE SKIN", WHITE, 50, center=True)
            if t > T_PURP - 0.05:
                label(d, FW / 2, 465, "ON PURPOSE!", MINT, 64, center=True)
    if si == 2:
        p = extra["part"]
        if p == "a":
            label(d, FW / 2, 390, "NERVE SIGNAL", YEL, 64, center=True)
            if t > T_SQZ - 0.1:
                label(d, FW / 2, 470, "BLOOD VESSELS SQUEEZE", CORAL, 40, center=True)
        elif p == "b":
            if t > T_SHRINK - 0.1:
                label(d, FW / 2, 390, "TIP SHRINKS", CORAL, 64, center=True)
            if t > T_FOLD - 0.1:
                label(d, FW / 2, 470, "SKIN FOLDS = RIDGES", YEL, 44, center=True)
        else:
            label(d, FW / 2, 390, "PROOF", WHITE, 64, center=True)
            label(d, FW * 0.25, 600, "NERVE OK", MINT, 36, center=True)
            if t > T_DMG - 0.2:
                label(d, FW * 0.75, 600, "NERVE DAMAGE", CORAL, 32, center=True)
                label(d, FW * 0.25, 470, "WRINKLES", YEL, 40, center=True)
                label(d, FW * 0.75, 470, "NO WRINKLES", WHITE, 40, center=True)
    if si == 3:
        if extra["part"] == "a":
            label(d, FW / 2, 390, "SCIENTISTS THINK:", WHITE, 40, center=True)
            if t > T_TREAD - 0.3:
                label(d, FW / 2, 455, "RAIN TREADS", YEL, 76, center=True)
        else:
            label(d, FW * 0.25, 560, "WRINKLED", YEL, 36, center=True)
            label(d, FW * 0.75, 560, "SMOOTH", SHADE, 36, center=True)
            if not extra["dry"]:
                label(d, FW / 2, 385, "WET MARBLES", CYAN, 52, center=True)
                if t > T_12 - 0.2:
                    g = ease((t - T_12 + 0.2) / 0.6)
                    label(d, FW / 2, 450, f"+{int(round(12 * g))}% FASTER", YEL, 70, center=True)
            else:
                label(d, FW / 2, 385, "DRY MARBLES", WHITE, 52, center=True)
                if t > T_NODIFF - 0.3:
                    label(d, FW / 2, 450, "NO DIFFERENCE", MINT, 62, center=True)
    if si == 4:
        if t < S5B:
            if t > T_TIRES - 0.6:
                label(d, FW / 2, 400, "RAIN TIRES", YEL, 76, center=True)
                label(d, FW / 2, 490, "FOR FINGERS", WHITE, 48, center=True)
        else:
            if t < T_SAVE - 0.1:
                label(d, FW / 2, 400, "+12% WET GRIP", YEL, 64, center=True)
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
        t_hit = T_DIP + 0.3
        sh = ([2, -2, 1, -1][int((t - t_hit) * 30) % 4], 0) if 0 <= t - t_hit < 0.2 else (0, 0)
        fr = upscale_crop(img, 1.02 + 0.06 * ease(t / 6.6), shake=sh)
    elif si == 1:
        img, za, mode = scene2(t); extra.update(za=za, mode=mode); fr = upscale_crop(img)
    elif si == 2:
        img, st = scene3(t); extra.update(st); fr = upscale_crop(img, 1.03 if st["part"] != "c" else 1.0)
    elif si == 3:
        img, st = scene4(t); extra.update(st); fr = upscale_crop(img, 1.0)
    else:
        img, z = scene5(t); fr = upscale_crop(img, z)
    fr = fr.convert("RGB")
    a = np.asarray(fr).copy()
    g = np.clip((np.arange(380) - 250) / 130.0, 0.25, 1.0)[:, None, None]
    a[:380] = (a[:380] * g + np.array(NAVY) * (1 - g)).astype(np.uint8)
    for s0 in [s for (s, _) in SCENES[1:]] + [S3B, S3C, S4B, S5B, T_ZOOM + 0.9, T_DRY - 0.1]:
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
