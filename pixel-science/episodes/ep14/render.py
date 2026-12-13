# EP14 (swallowed gum: 7 years? myth) - built from the ep13 template (engine/fx.py hooks).
import math, subprocess, sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
# shared finishing effects (punch-in cuts, karaoke subtitles, progress bar, save card) live in engine/fx.py
for _p in (os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "engine"),
           "/home/claude/reels-plz/pixel-science/engine"):
    if os.path.exists(os.path.join(_p, "fx.py")):
        sys.path.insert(0, os.path.abspath(_p)); break
import fx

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
DUR = 25.4
VO = [  # id, start, subtitle words, keyword set
    ("N1-1", 0.20, "They say swallowed gum stays in you for 7 years.", {"gum", "7", "years."}),
    ("N1-2", 3.00, "Nope. It's out in about 40 hours.", {"Nope.", "40", "hours."}),
    ("N2-1", 5.05, "Zoom in. Your gut breaks down the sugar,", {"Zoom", "sugar,"}),
    ("N2-2", 7.00, "but it has no enzyme for the rubbery gum base.", {"no", "enzyme", "base."}),
    ("N3-1", 9.45, "So it just rides along with your food, and leaves.", {"rides", "food,", "leaves."}),
    ("N4-1", 12.95, "But here's the catch. Swallow wads every day, and gum can snowball into a blockage.", {"catch.", "every", "day,", "snowball", "blockage."}),
    ("N4-2", 17.75, "Doctors have found them in kids.", {"Doctors", "kids."}),
    ("N5-1", 19.70, "One piece? Fine. A daily habit? Spit it out.", {"Fine.", "daily", "Spit"}),
    ("N5-2", 22.45, "Save this for your next trivia night.", {"Save", "trivia"}),
]
DURS = json.load(open("vo/durs.json"))
SPOKEN_LEN = {"7": 5, "40": 5}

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
        if w[2][-1] in ".!?:,":
            CHUNKS.append(cur); cur = []
    if cur:
        CHUNKS.append(cur)

T_GUM = word_time("N1-1", "gum")
T_7 = word_time("N1-1", "7")
T_NOPE = word_time("N1-2", "Nope.")
T_40 = word_time("N1-2", "40")
T_ZOOM = word_time("N2-1", "Zoom")
T_SUGAR = word_time("N2-1", "sugar,")
T_ENZ = word_time("N2-2", "no")
T_BASE = word_time("N2-2", "base.")
T_RIDES = word_time("N3-1", "rides")
T_LEAVES = word_time("N3-1", "leaves.")
T_CATCH = word_time("N4-1", "catch.")
T_EVERY = word_time("N4-1", "every")
T_SNOW = word_time("N4-1", "snowball")
T_BLOCK = word_time("N4-1", "blockage.")
T_DOC = word_time("N4-2", "Doctors")
T_KIDS = word_time("N4-2", "kids.")
T_FINE = word_time("N5-1", "Fine.")
T_DAILY = word_time("N5-1", "daily")
T_SPIT = word_time("N5-1", "Spit")
T_SAVE = word_time("N5-2", "Save")

S1E = 4.95
S2Z = S1E + 0.6          # end of the zoom-into-the-stomach shot
S4A2 = T_SNOW - 0.1      # sub-cut: wads snowball into a plug
S4B = 17.65              # sub-cut: doctors' case file
S5B = 22.35              # save card
SCENES = [(0.0, S1E), (S1E, 9.35), (9.35, 12.85), (12.85, 19.6), (19.6, DUR)]
def scene_of(t):
    for i, (a, b) in enumerate(SCENES):
        if a <= t < b:
            return i
    return 4

# ---------------- scenes (art helpers) ----------------
PINK = (255, 120, 190); PINKD = (196, 62, 136); PINKL = (255, 196, 228)
GUT = (214, 104, 120); GUTD = (160, 64, 90); GUTL = (246, 150, 160)
FOODG = (120, 200, 90); FOODB = (190, 130, 70)

def gum(d, gd, cx, cy, r, t, squash=0.0, shades=False, wob=1.0):
    """chewed gum wad: lumpy pink blob with tooth marks (+ optional pixel sunglasses)."""
    rx = r * (1 + 0.35 * squash); ry = r * (1 - 0.35 * squash)
    pts = []
    for j in range(20):
        a = j / 20 * 2 * math.pi
        k = 1 + 0.12 * math.sin(3 * a + 1) + 0.06 * math.sin(5 * a) + 0.03 * wob * math.sin(t * 7 + j)
        pts.append((cx + math.cos(a) * rx * k, cy + math.sin(a) * ry * k))
    d.polygon(pts, fill=PINK, outline=K)
    d.ellipse([cx - rx * 0.55, cy - ry * 0.6, cx - rx * 0.1, cy - ry * 0.25], fill=PINKL)
    for j in range(3):   # tooth dents
        x = cx - rx * 0.2 + j * rx * 0.3
        d.line([(x, cy + ry * 0.25), (x + 1, cy + ry * 0.45)], fill=PINKD)
    if gd is not None:
        gd.ellipse([cx - rx - 3, cy - ry - 3, cx + rx + 3, cy + ry + 3], fill=(70, 20, 50))
    if shades:
        y = cy - ry * 0.2
        d.rectangle([cx - rx * 0.75, y - 2, cx - rx * 0.1, y + 2], fill=K)
        d.rectangle([cx + rx * 0.1, y - 2, cx + rx * 0.75, y + 2], fill=K)
        d.line([(cx - rx * 0.1, y - 1), (cx + rx * 0.1, y - 1)], fill=K)
        d.point((cx - rx * 0.6, y - 1), fill=WHITE); d.point((cx + rx * 0.25, y - 1), fill=WHITE)
        d.line([(cx - rx * 0.2, cy + ry * 0.35), (cx + rx * 0.2, cy + ry * 0.35)], fill=K)

def tract(d, gd, t):
    """simple body cut-away: throat tube into a bean-shaped stomach."""
    d.rectangle([82, 60, 98, 146], fill=GUTD)
    d.rectangle([85, 60, 95, 146], fill=GUTL)
    for y in range(64, 146, 8):
        d.line([(85, y + 2 * math.sin(t * 6 + y)), (95, y + 2 * math.sin(t * 6 + y))], fill=GUT)
    d.ellipse([46, 136, 144, 214], fill=GUTD, outline=K)
    d.ellipse([52, 142, 138, 208], fill=GUT)
    d.ellipse([58, 148, 132, 202], fill=(236, 128, 140))
    d.rectangle([126, 188, 150, 200], fill=GUTD)   # exit to the gut
    d.line([(82, 60), (82, 140)], fill=K); d.line([(98, 60), (98, 138)], fill=K)

def calendar(d, x, y, t, crossed=False):
    d.rectangle([x, y, x + 30, y + 32], fill=WHITE, outline=K)
    d.rectangle([x, y, x + 30, y + 8], fill=CORAL, outline=K)
    d.rectangle([x + 7, y - 3, x + 9, y + 3], fill=K); d.rectangle([x + 21, y - 3, x + 23, y + 3], fill=K)
    flip = (t * 5) % 1
    if not crossed:
        d.polygon([(x + 30, y + 8 + 24 * flip), (x + 30, y + 32), (x + 30 - 24 * (1 - flip), y + 32)], fill=SHADE, outline=K)
    for r in range(3):
        for c in range(4):
            d.rectangle([x + 4 + c * 6, y + 12 + r * 6, x + 6 + c * 6, y + 14 + r * 6], fill=SHADE)

def cobweb(d, x, y, s):
    for a in range(0, 91, 30):
        r = math.radians(a)
        d.line([(x, y), (x + s * math.cos(r), y + s * math.sin(r))], fill=SHADE)
    for rr in (s * 0.4, s * 0.75):
        pts = [(x + rr * math.cos(math.radians(a)), y + rr * math.sin(math.radians(a))) for a in range(0, 91, 30)]
        d.line(pts, fill=SHADE)

def chomper(d, gd, x, y, t, i, s=1.0, bounce=False):
    """digestive enzyme as a tiny cyan pac-man."""
    m = abs(math.sin(t * 14 + i)) * 40
    face_left = i % 2 == 0
    st, en = (180 + m, 180 - m) if face_left else (m, 360 - m)
    r = 6 * s
    d.pieslice([x - r, y - r, x + r, y + r], st, en, fill=CYAN, outline=K)
    d.point((x, y - r * 0.5), fill=K)
    if gd is not None:
        gd.ellipse([x - r - 3, y - r - 3, x + r + 3, y + r + 3], fill=(10, 60, 80))
    if bounce:
        for j in range(3):
            a = t * 8 + j * 2.1
            d.point((x + 9 * math.cos(a), y - 8 + 3 * math.sin(a)), fill=YEL)

def intestine(d, t, y0=112, y1=196, scroll=0.0):
    d.rectangle([0, y0 - 8, W, y1 + 8], fill=GUTD)
    d.rectangle([0, y0, W, y1], fill=(236, 128, 140))
    d.line([(0, y0 - 8), (W, y0 - 8)], fill=K); d.line([(0, y1 + 8), (W, y1 + 8)], fill=K)
    for i in range(-1, 12):
        x = (i * 18 - scroll) % (W + 18) - 9
        d.arc([x - 6, y0 - 6, x + 6, y0 + 6], 0, 180, fill=GUT)
        d.arc([x - 6, y1 - 6, x + 6, y1 + 6], 180, 360, fill=GUT)

def food_bits(d, t, y, scroll, n=7):
    for i in range(n):
        x = (i * 31 + 10 + scroll) % (W + 20) - 10
        yy = y + 18 * math.sin(i * 2.1) + 2 * math.sin(t * 5 + i)
        col = FOODG if i % 2 else FOODB
        d.rectangle([x - 3, yy - 3, x + 3, yy + 3], fill=col, outline=K)

def scene1(t):
    """gum drops down the throat from frame 0 and settles in the stomach; calendar flips (the myth); NOPE -> it slides out."""
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    tract(d, gd, t)
    fall = ease(t / 0.55)
    if t < T_NOPE:
        gy = 70 + 104 * fall
        sq = 0.6 * math.exp(-(t - 0.55) * 8) * abs(math.sin((t - 0.55) * 18)) if t > 0.55 else 0.0
        gum(d, gd, 90, gy, 10, t, squash=sq)
        if t > 0.9:
            cobweb(d, 60, 150, 16 * ease((t - 0.9) / 0.6))
        calendar(d, 14, 84, t)
    else:
        k = ease((t - T_NOPE) / 0.6)
        gum(d, gd, 90 + 46 * k, 174 + 20 * k, 10 - 2 * k, t)
        calendar(d, 14, 84, t, crossed=True)
        xmark(d, 14, 84, 4, CORAL)
        if t > T_40 - 0.1:
            # hourglass/clock = hours, not years
            cx, cy = 156, 98
            d.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=WHITE, outline=K)
            a = t * 6
            d.line([(cx, cy), (cx + 8 * math.cos(a), cy + 8 * math.sin(a))], fill=K, width=2)
            d.line([(cx, cy), (cx + 5 * math.cos(a / 12), cy + 5 * math.sin(a / 12))], fill=CORAL, width=2)
            gd.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=(80, 80, 30))
    burst(d, gd, 90, 176, (t - 0.55) / 0.35, PINKL, 12)
    img = add_glow(img, glow, 1.2, 3)
    d = ImageDraw.Draw(img)
    face = "surprised" if t < 1.6 or (T_NOPE < t) else "neutral"
    draw_john(d, JX + 6, JY + 14, 2, face=face, arm="thumb" if t > T_40 else None)
    return img

def scene2(t):
    t0 = SCENES[1][0]
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    if t < S2Z:
        za = ease((t - t0) / 0.6)
        tract(d, gd, t)
        gum(d, gd, 90, 174, 10, t)
        img = add_glow(img, glow, 1.0, 3)
        return img, za, "zoom"
    # close-up inside the stomach: big gum wad with sugar crystals; enzymes eat the sugar, bounce off the base
    d.ellipse([-40, 70, W + 40, 260], fill=(236, 128, 140))
    for j in range(9):
        x = (j * 23 + 7) % W; y = 214 + 6 * math.sin(t * 3 + j)
        d.ellipse([x - 4, y - 2, x + 4, y + 2], fill=GUTL)
    cx, cy = 90, 152
    gum(d, gd, cx, cy, 30, t, wob=0.5)
    crystals = [(-18, -20), (14, -24), (26, -4), (-28, 4), (-10, 22), (18, 20), (2, -8), (-4, 8)]
    eat0 = T_ZOOM + 0.7
    for i, (ox, oy) in enumerate(crystals):
        gone = t > eat0 + i * 0.12
        if not gone:
            d.rectangle([cx + ox - 2, cy + oy - 2, cx + ox + 2, cy + oy + 2], fill=YEL, outline=K)
            gd.rectangle([cx + ox - 4, cy + oy - 4, cx + ox + 4, cy + oy + 4], fill=(80, 70, 10))
    n = 5
    for i in range(n):
        a = i / n * 2 * math.pi + 0.4
        if t < T_ENZ - 0.05:
            # swim in and nibble the crystals
            k = ease((t - S2Z) / 0.5)
            rr = 66 - 30 * k + 3 * math.sin(t * 9 + i)
            chomper(d, gd, cx + rr * math.cos(a), cy + rr * math.sin(a) * 0.9, t, i)
        else:
            # try to bite the gum base: bonk, bounce back with dizzy stars
            ph = ((t - T_ENZ) * 2.2 + i * 0.17) % 1
            rr = 36 + 22 * abs(math.sin(ph * math.pi))
            chomper(d, gd, cx + rr * math.cos(a), cy + rr * math.sin(a) * 0.9, t, i, bounce=True)
    if t > T_ENZ:
        burst(d, gd, cx + 30, cy - 18, ((t - T_ENZ) * 2.2) % 1, WHITE, 8)
    img = add_glow(img, glow, 1.2, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="surprised" if t > T_ENZ else "smile")
    return img, 1.0, "close"

def scene3(t):
    """the gum rides the gut like a raft (with sunglasses), clock runs to ~40 h, then it leaves."""
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    img = BG["teal"].copy(); d = ImageDraw.Draw(img)
    t0 = SCENES[2][0]
    sc = (t - t0) * 40
    intestine(d, t, scroll=sc)
    food_bits(d, t, 154, sc * 1.4)
    k = clamp01((t - t0) / (T_LEAVES + 0.3 - t0))
    gx = -10 + 120 * ease(k)
    if t > T_LEAVES:
        gx = 110 + 120 * ease((t - T_LEAVES) / 0.7)
    gy = 152 + 6 * math.sin(t * 5)
    gum(d, gd, gx, gy, 13, t, shades=True)
    for j in range(3):   # wake lines
        d.line([(gx - 20 - j * 6, gy + 6 + j * 3), (gx - 15 - j * 6, gy + 6 + j * 3)], fill=WHITE)
    img = add_glow(img, glow, 1.0, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="smile", arm="thumb" if t > T_LEAVES else None)
    return img, {"part": "a"}

def scene4(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    img = BG["purple"].copy(); d = ImageDraw.Draw(img)
    if t < S4B:
        intestine(d, t, scroll=0)
        t0 = SCENES[3][0]
        if t < S4A2:
            # one wad arrives every day: they stick together
            nd = int(clamp01((t - T_EVERY + 0.2) / (S4A2 - T_EVERY + 0.2)) * 7) if t > T_EVERY - 0.2 else 1
            for i in range(max(1, nd)):
                arr = ease((t - (T_EVERY + i * 0.28)) / 0.25) if i > 0 else 1.0
                x = 100 - (i % 4) * 9 - 60 * (1 - arr)
                y = 146 + (i // 4) * 12 - 8 * (i % 2)
                gum(d, gd, x, y, 9, t)
        else:
            # snowball: one big wad grows and plugs the tube; tube bulges
            k = ease((t - S4A2) / 1.4)
            R = 24 + 20 * k
            d.ellipse([92 - R - 10, 154 - R - 10, 92 + R + 10, 154 + R + 10], fill=GUTD, outline=K)
            gum(d, gd, 92, 154, R, t, wob=0.3)
            for j in range(4):
                d.line([(92 - R * 0.6 + j * R * 0.4, 154 - R * 0.5), (92 - R * 0.5 + j * R * 0.4, 154 + R * 0.5)], fill=PINKD)
            if t > T_BLOCK - 0.1 and (t * 4) % 1 < 0.6:
                # flashing warning triangle
                x, y = 30, 86
                d.polygon([(x, y - 14), (x - 14, y + 10), (x + 14, y + 10)], fill=CORAL, outline=K)
                d.rectangle([x - 1, y - 6, x + 1, y + 3], fill=K); d.rectangle([x - 1, y + 5, x + 1, y + 7], fill=K)
                gd.ellipse([x - 20, y - 20, x + 20, y + 16], fill=(110, 30, 30))
        img = add_glow(img, glow, 1.2, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6 + (shiver(t) if t > S4A2 else 0), JY + 14, 2, face="surprised" if t > T_CATCH else "neutral")
        return img, {"part": "a" if t < S4A2 else "b"}
    # doctors' case file: clipboard with a pixel scan showing a gum mass
    k = ease((t - S4B) / 0.3)
    cx, cy = 90, 152 + 30 * (1 - k)
    d.rectangle([cx - 46, cy - 58, cx + 46, cy + 62], fill=(150, 110, 70), outline=K)
    d.rectangle([cx - 40, cy - 50, cx + 40, cy + 56], fill=WHITE, outline=K)
    d.rectangle([cx - 16, cy - 64, cx + 16, cy - 52], fill=SHADE, outline=K)
    d.rectangle([cx - 32, cy - 40, cx + 32, cy + 10], fill=(20, 30, 50), outline=K)
    d.arc([cx - 26, cy - 36, cx + 26, cy + 8], 200, 340, fill=SHADE)
    d.ellipse([cx - 8, cy - 20, cx + 10, cy - 4], fill=PINK, outline=K)
    if (t * 3) % 1 < 0.6:
        d.ellipse([cx - 13, cy - 25, cx + 15, cy + 1], outline=CORAL)
    for j in range(4):
        d.line([(cx - 32, cy + 20 + j * 8), (cx + 32 - (j % 2) * 18, cy + 20 + j * 8)], fill=SHADE)
    gd.rectangle([cx - 34, cy - 42, cx + 34, cy + 12], fill=(30, 50, 70))
    img = add_glow(img, glow, 1.0, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="surprised")
    return img, {"part": "c"}

def shiver(t):
    return int(round(math.sin(t * 50)))

def scene5(t):
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    img = BG["navy"].copy(); d = ImageDraw.Draw(img)
    if t < S5B:
        k = ease((t - SCENES[4][0]) / 0.35)
        d.rectangle([0, 84, 89, 226], fill=(14, 40, 40)); d.rectangle([91, 84, W, 226], fill=(46, 16, 30))
        d.line([(90, 84), (90, 226)], fill=WHITE)
        gum(d, gd, 45, 150, 12 * k + 0.5, t)
        if t > T_DAILY - 0.1:
            m = ease((t - T_DAILY + 0.1) / 0.5)
            for i in range(int(1 + 6 * m)):
                gum(d, gd, 112 + (i % 3) * 22, 176 - (i // 3) * 18, 10, t)
        if t > T_SPIT - 0.1:
            # trash bin slides in; the pile goes in
            bx = 150
            d.rectangle([bx - 14, 190, bx + 14, 222], fill=SHADE, outline=K)
            d.rectangle([bx - 16, 186, bx + 16, 190], fill=WHITE, outline=K)
            for j in range(3):
                d.line([(bx - 8 + j * 8, 194), (bx - 8 + j * 8, 218)], fill=(140, 146, 170))
            u = ease((t - T_SPIT) / 0.5)
            gum(d, gd, 120 + 30 * u, 120 + 60 * u - 30 * math.sin(u * math.pi), 8, t)
        img = add_glow(img, glow, 1.0, 3)
        d = ImageDraw.Draw(img)
        draw_john(d, JX + 6, JY + 14, 2, face="smile" if t > T_FINE else "neutral")
        return img, 1.0
    # behind the save card: a pack of gum sticks
    d.rectangle([40, 186, 140, 216], fill=MINT, outline=K)
    d.rectangle([40, 196, 140, 206], fill=WHITE)
    for i in range(4):
        d.rectangle([52 + i * 20, 176 - 3 * math.sin(t * 3 + i), 64 + i * 20, 190], fill=PINKL, outline=K)
    img = add_glow(img, glow, 1.0, 3)
    d = ImageDraw.Draw(img)
    draw_john(d, JX + 6, JY + 14, 2, face="smile", arm="thumb" if t >= T_SAVE - 0.05 else None)
    return img, 1.0

def qmark(d, gd, qx, qy, col, sc=3):
    pts = [(0, 0), (1, 0), (2, 0), (3, 1), (3, 2), (2, 3), (1, 4), (1, 5), (1, 7)]
    for (u_, v_) in pts:
        d.rectangle([qx + u_ * sc, qy + v_ * sc, qx + u_ * sc + sc - 1, qy + v_ * sc + sc - 1], fill=col)
    if gd is not None:
        gd.rectangle([qx - 2, qy - 2, qx + 4 * sc + 1, qy + 8 * sc + 1], fill=mix((0, 0, 0), col, 0.35))

def burst(d, gd, x, y, k, col=YEL, r=9):
    if k <= 0 or k >= 1:
        return
    rr = 3 + r * math.sqrt(k)
    for j in range(8):
        a = j * math.pi / 4
        x1 = x + rr * math.cos(a); y1 = y + rr * math.sin(a)
        x0 = x + rr * 0.45 * math.cos(a); y0 = y + rr * 0.45 * math.sin(a)
        d.line([(x0, y0), (x1, y1)], fill=col if j % 2 == 0 else WHITE, width=2)
    if gd is not None:
        gd.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(90, 80, 20))

def xmark(d, x, y, s=4, col=CORAL):
    for j in range(7):
        d.rectangle([x + j * s, y + j * s, x + j * s + s, y + j * s + s], fill=col, outline=K)
        d.rectangle([x + (6 - j) * s, y + j * s, x + (6 - j) * s + s, y + j * s + s], fill=col, outline=K)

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
        text_runs(d, FW / 2, 110, [("SWALLOWED GUM", WHITE)], fit(d, "SWALLOWED GUM", 1000, 92), 10)
        if t < T_NOPE - 0.05 and not COVER:
            u = ease(t / 0.45)
            n = max(1, int(round(7 * u)))
            txt = f"STUCK {n} YEARS?"
            text_runs(d, FW / 2, 215, [(txt, YEL if u >= 1 else CORAL)], fit(d, "STUCK 7 YEARS?", 1000, 96), 12)
        elif COVER:
            text_runs(d, FW / 2, 215, [("STUCK 7 YEARS?", YEL)], fit(d, "STUCK 7 YEARS?", 1000, 96), 12)
        else:
            k = min(1.0, (t - T_NOPE + 0.05) / 0.15)
            text_runs(d, FW / 2, 215, [("NOPE: MYTH", CORAL)], fit(d, "NOPE: MYTH", 1000, int(80 + 16 * k)), 12)
            if t > T_40 - 0.1:
                k2 = min(1.0, (t - T_40 + 0.1) / 0.15)
                label(d, FW / 2, 400, "OUT IN ~40 HOURS", YEL, int(54 + 12 * k2), center=True)
    else:
        text_runs(d, FW / 2, 165, [("PIXEL SCIENCE", MINT), ("  EP14", WHITE)], font(SILK, 40), 6)
        text_runs(d, FW / 2, 225, [("GUM ", YEL), ("FOR 7 YEARS?", WHITE)], fit(d, "GUM FOR 7 YEARS?", 1020, 70), 8)
    if si == 1:
        if extra["mode"] == "zoom":
            za = extra["za"]
            vals = ["10 CM", "1 CM", "1 MM"]
            label(d, 36, 400, "ZOOM", MINT, 34)
            label(d, 36, 442, vals[min(2, int(za * 2.999))], WHITE if za < 1 else YEL, 56)
        else:
            if t < T_ENZ - 0.05:
                if t > T_SUGAR - 0.1:
                    k = min(1.0, (t - T_SUGAR + 0.1) / 0.15)
                    label(d, FW / 2, 400, "SUGAR: DIGESTED", MINT, int(50 + 10 * k), center=True)
                else:
                    label(d, FW / 2, 400, "ENZYMES vs GUM", WHITE, 56, center=True)
            else:
                k = min(1.0, (t - T_ENZ + 0.05) / 0.15)
                label(d, FW / 2, 400, "GUM BASE:", WHITE, 58, center=True)
                label(d, FW / 2, 480, "NO ENZYME FOR IT", CORAL, int(48 + 10 * k), center=True)
    if si == 2:
        t0 = SCENES[2][0]
        hrs = int(round(40 * clamp01((t - t0) / (T_LEAVES + 0.3 - t0))))
        label(d, FW / 2, 400, "RIDES ALONG", WHITE, 58, center=True)
        label(d, FW / 2, 480, f"CLOCK: ~{hrs} H", YEL if hrs >= 40 else CYAN, 56, center=True)
        if t > T_LEAVES - 0.1:
            k = min(1.0, (t - T_LEAVES + 0.1) / 0.15)
            label(d, FW / 2, 1080, "...AND OUT!", MINT, int(52 + 14 * k), center=True)
    if si == 3:
        p = extra["part"]
        if p == "a":
            label(d, FW / 2, 400, "THE CATCH", CORAL, 64, center=True)
            if t > T_EVERY - 0.2:
                days = max(1, int(clamp01((t - T_EVERY + 0.2) / (S4A2 - T_EVERY + 0.2)) * 7))
                label(d, FW / 2, 480, f"EVERY DAY: x{days}", YEL, 56, center=True)
        elif p == "b":
            label(d, FW / 2, 400, "SNOWBALL...", WHITE, 62, center=True)
            if t > T_BLOCK - 0.1:
                k = min(1.0, (t - T_BLOCK + 0.1) / 0.15)
                label(d, FW / 2, 480, "BLOCKAGE!", CORAL, int(58 + 16 * k), center=True)
        else:
            label(d, FW / 2, 400, "REAL CASES", YEL, 62, center=True)
            if t > T_KIDS - 0.1:
                k = min(1.0, (t - T_KIDS + 0.1) / 0.15)
                label(d, FW / 2, 480, "IN KIDS", CORAL, int(56 + 12 * k), center=True)
            label(d, FW / 2, 1310, "(PEDIATRICS, 1998)", SHADE, 34, center=True)
    if si == 4:
        if t < S5B:
            label(d, FW * 0.25, 540, "1 PIECE", MINT, 44, center=True)
            label(d, FW * 0.75, 540, "DAILY", CORAL, 44, center=True)
            if t > T_FINE - 0.1:
                label(d, FW * 0.25, 1120, "FINE", MINT, 50, center=True)
            if t > T_SPIT - 0.1:
                k = min(1.0, (t - T_SPIT + 0.1) / 0.15)
                label(d, FW / 2, 400, "SPIT IT OUT", YEL, int(56 + 12 * k), center=True)
            else:
                label(d, FW / 2, 400, "THE RULE", WHITE, 60, center=True)
        else:
            label(d, FW / 2, 395, "SAVE FOR TRIVIA NIGHT", WHITE, 50, center=True)
            fx.save_card(fr, d, t, S5B, "GUM CARD", ["OUT IN ~40 HOURS", "BASE = NOT DIGESTED", "DAILY WADS? SPIT IT"], SILK)
    if si > 0 and not COVER:
        fx.progress_bar(d, t, DUR)
    if not COVER:
        fx.subtitles(d, t, CHUNKS, font(POP, 74))
    return fr

def frame(t):
    si = scene_of(t); extra = {}
    if si == 0:
        img = scene1(t)
        fr = upscale_crop(img, 1.02 + 0.06 * ease(t / 4.9))
    elif si == 1:
        img, za, mode = scene2(t); extra.update(za=za, mode=mode)
        fr = upscale_crop(img, 1.0 + 2.2 * za, cyf=0.55) if mode == "zoom" else upscale_crop(img, 1.0 + 0.04 * ease((t - S2Z) / 3.0))
    elif si == 2:
        img, st = scene3(t); extra.update(st)
        fr = upscale_crop(img, 1.03)
    elif si == 3:
        img, st = scene4(t); extra.update(st)
        fr = upscale_crop(img, 1.0 + (0.08 * ease((t - S4A2) / 1.4) if extra["part"] == "b" else 0.0))
    else:
        img, z = scene5(t); fr = upscale_crop(img, z)
    fr = fr.convert("RGB")
    a = np.asarray(fr).copy()
    g = np.clip((np.arange(380) - 250) / 130.0, 0.25, 1.0)[:, None, None]
    a[:380] = (a[:380] * g + np.array(NAVY) * (1 - g)).astype(np.uint8)
    fr = Image.fromarray(a)
    CUTS = [s for (s, _) in SCENES[1:]] + [S2Z, S4A2, S4B, S5B, T_NOPE, T_ENZ]
    fr = fx.flash(fx.punch(fr, t, CUTS), t, CUTS)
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
