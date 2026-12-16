# Pixel Science EP28 - "What Sunscreen Does to UV", engine F (SPLIT). Built from templates/v2.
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
# episode colours  # <<< EPISODE (EP28 sunscreen)
SAND = (244, 216, 150); SAND2 = (222, 190, 120); SEA = (50, 160, 236); SEA2 = (120, 206, 250)
SUNC = (255, 214, 60); BOTTLE = (255, 150, 50); BOTTLE2 = (210, 104, 30); CAP = (250, 250, 250)
PURP = (176, 90, 255); BURN = (238, 92, 84); DERM = (236, 160, 146); FAT = (250, 226, 160)
VESSEL = (214, 50, 60); DNA = (110, 60, 170); HEAT = (255, 140, 40); FILM = (246, 248, 255)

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
# ---------------- narration timing & subtitles ----------------
# EP28 sunscreen: <= 35 words, one sentence per stage, nothing over 0-3 s.
DUR = 26.0
VO = [  # id, start, subtitle words, keyword set
    ("N1", 5.30, "Sunlight carries invisible UVB rays.", {"invisible", "UVB"}),
    ("N2", 9.30, "Sunscreen filters soak them up and release heat.", {"soak", "heat."}),
    ("N3", 13.30, "On bare skin, UVB damages the DNA in skin cells.", {"damages", "DNA"}),
    ("N4", 18.30, "Hours later, that side burns.", {"burns."}),
    ("N5", 22.20, "Reapply every two hours.", {"Reapply", "two"}),
]
DURS = json.load(open("vo/durs.json"))
SPOKEN_LEN = {"UVB": 7, "DNA": 7}
WORDS = []
for li, (vid, st, txt, kws) in enumerate(VO):
    ws = txt.split()
    wts = [SPOKEN_LEN.get(w.strip(",.!?:"), len(w.strip(",.!?:"))) + 2 for w in ws]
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

T_HIT = 0.45
HOOK_END, REW_END, SLOW_END = 1.5, 2.1, 3.0
KEY = (0.25, 0.75)
T_SLOWHIT = REW_END + (T_HIT - KEY[0]) / (KEY[1] - KEY[0]) * (SLOW_END - REW_END)
ENTER_END = 5.0
ST = [5.0, 9.0, 13.0]
PAY = 17.0
SAVE = 22.0
LOOP = 24.5
CUTS = [SAVE, LOOP]

# ---------------- scenes ----------------
def beach_bg():
    img = Image.new("RGB", (W, H), SKY)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 168, W, 226], fill=SEA)                        # sea
    for y in (176, 190, 206):
        for x in range((y * 3) % 20, W, 20):
            d.line([(x, y), (x + 7, y)], fill=SEA2)
    d.rectangle([0, 226, W, H], fill=SAND)                         # sand
    for k in range(60):
        x = (k * 53) % W; y = 232 + (k * 37) % 88
        d.point((x, y), fill=SAND2)
    return img
BEACH = beach_bg()

def draw_sun(d, t):
    cx, cy = 50, 104
    for a in range(0, 360, 45):
        r0, r1 = 18, 24 + 3 * math.sin(t * 6 + a)
        ca, sa = math.cos(math.radians(a + t * 20)), math.sin(math.radians(a + t * 20))
        d.line([(cx + r0 * ca, cy + r0 * sa), (cx + r1 * ca, cy + r1 * sa)], fill=SUNC, width=3)
    d.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=SUNC, outline=K)

def draw_arm(d, burn=0.0, blob=0.0, rubbed=0.0, divider=False):
    """Forearm lying on a towel, side view. Left half bare, right half gets the sunscreen."""
    d.rectangle([0, 222, 180, 238], fill=CORAL, outline=K)        # towel
    for x in range(6, 180, 14):
        d.rectangle([x, 223, x + 5, 237], fill=WHITE)
    left = mix(SKIN, BURN, burn)
    d.rectangle([-4, 198, 92, 222], fill=left, outline=K)
    d.rectangle([90, 198, 154, 222], fill=SKIN, outline=K)
    d.line([(90, 199), (90, 221)], fill=left)
    d.ellipse([146, 194, 178, 224], fill=SKIN, outline=K)         # fist
    for y in (202, 209, 216):
        d.line([(168, y), (176, y)], fill=SKIN2)
    d.line([(0, 203), (88, 203)], fill=mix(left, WHITE, 0.25))    # highlight
    if rubbed > 0:   # rubbed-in sunscreen: faint sheen
        d.line([(96, 203), (150, 203)], fill=mix(SKIN, WHITE, 0.55 * rubbed))
        for x in range(98, 150, 9):
            d.point((x, 210), fill=mix(SKIN, WHITE, 0.6 * rubbed))
    if blob > 0:     # fresh white blob spreading along the right half
        rx = 6 + 26 * blob
        d.ellipse([120 - rx, 193, 120 + rx, 203], fill=FILM, outline=mix(K, WHITE, 0.4))
        d.rectangle([120 - rx * 0.5, 195, 120 - rx * 0.3, 196], fill=WHITE)
    if divider:
        for y in range(190, 230, 6):
            d.line([(90, y), (90, y + 3)], fill=WHITE, width=1)

def draw_bottle(d, squeeze, x=120, y0=116):
    """Upside-down sunscreen bottle above the arm; squeeze 0..1 pinches the middle."""
    p = 5 * squeeze
    d.polygon([(x - 12, y0), (x + 12, y0), (x + 12 - p, y0 + 24), (x + 12, y0 + 46), (x - 12, y0 + 46), (x - 12 + p, y0 + 24)],
              fill=BOTTLE, outline=K)
    d.rectangle([x - 8, y0 + 12, x + 8 - p * 0.6, y0 + 32], fill=WHITE)
    d.ellipse([x - 5, y0 + 17, x + 3, y0 + 25], fill=SUNC, outline=K)
    d.rectangle([x - 6, y0 + 46, x + 6, y0 + 54], fill=CAP, outline=K)
    d.rectangle([x - 2, y0 + 54, x + 2, y0 + 58], fill=CAP, outline=K)
    if squeeze > 0.3:
        for s in (-1, 1):
            d.line([(x + s * 18, y0 + 18), (x + s * 22, y0 + 18)], fill=K)
            d.line([(x + s * 18, y0 + 28), (x + s * 23, y0 + 28)], fill=K)

def beach_scene(t, john=None, burn=0.0, blob=0.0, rubbed=0.0, bottle=None, drop=None, divider=False):
    img = BEACH.copy()
    d = ImageDraw.Draw(img)
    draw_sun(d, t)
    draw_arm(d, burn, blob, rubbed, divider)
    if bottle is not None:
        draw_bottle(d, bottle)
    else:   # bottle put down on the sand
        d.rectangle([128, 246, 172, 262], fill=BOTTLE, outline=K)
        d.rectangle([118, 250, 128, 258], fill=CAP, outline=K)
        d.ellipse([146, 250, 154, 258], fill=SUNC, outline=K)
    if drop is not None:
        d.ellipse([116, drop - 5, 124, drop + 5], fill=FILM, outline=mix(K, WHITE, 0.4))
        d.line([(120, 174), (120, drop - 4)], fill=FILM, width=3)
    if john:
        draw_john(d, 14, 274, 2, john)
    return img

def scene_hook(src):
    """Hook: the bottle is already being squeezed at frame 0; the blob SPLATs on the arm at T_HIT."""
    if src < T_HIT:
        u = clamp01((src + 0.6) / (T_HIT + 0.6))      # also works for negative src (loop)
        return beach_scene(src, "neutral", bottle=clamp01(u * 1.6), drop=176 + (196 - 176) * u ** 1.4)
    k = src - T_HIT
    img = beach_scene(src, "surprised", blob=0.3 + 0.7 * ease(k / 0.25), bottle=1.0 - 0.6 * clamp01(k / 0.4))
    if k < 0.3:   # splat lines
        d = ImageDraw.Draw(img); r = int(14 + 30 * k / 0.3)
        for a in range(190, 351, 32):
            x1 = 120 + r * 1.3 * math.cos(math.radians(a)); y1 = 198 + r * 0.6 * math.sin(math.radians(a))
            d.line([(120 + 0.5 * (x1 - 120), 198 + 0.5 * (y1 - 198)), (x1, y1)], fill=YEL if a % 64 else WHITE, width=2)
    return img

# ---- inside the skin (cross-section, split: left bare / right SPF) ----
SKIN_TOP = 122; FILM_TOP = 112; UVB_DEPTH = 186
CELLS = [(x, y) for y in range(126, 196, 18) for x in range(4 + (y // 18 % 2) * 9, 176, 18)]
HITS = [c for c in CELLS if c[0] < 80][::2]

def damage(i, t):
    return ease((t - (ST[2] + 0.3 + i * 0.35)) / 0.35)

def red_left(t):
    return 0.5 * ease((t - ST[2] - 1.0) / 3.0)

def zig(d, x0, ya, yb, col):
    if yb - ya < 2:
        return
    pts = []
    y = ya; i = 0
    while y <= yb:
        pts.append((x0 + y * 0.12 + (2 if i % 2 else -2), y)); y += 3; i += 1
    if len(pts) > 1:
        d.line(pts, fill=K, width=4)
        d.line(pts, fill=col, width=2)

def scene_inside(t):
    img = Image.new("RGB", (W, H), SKY)
    d = ImageDraw.Draw(img)
    rl = red_left(t)
    # layers: epidermis / dermis / fat
    d.rectangle([0, SKIN_TOP, W, 200], fill=SKIN)
    d.rectangle([0, SKIN_TOP, 89, 200], fill=mix(SKIN, BURN, rl * 0.6))
    d.rectangle([0, 200, W, 286], fill=DERM)
    d.rectangle([0, 286, W, H], fill=FAT)
    d.line([(0, SKIN_TOP), (W, SKIN_TOP)], fill=K)
    d.line([(0, 200), (W, 200)], fill=K); d.line([(0, 286), (W, 286)], fill=K)
    # blood vessel (widens on the burnt side = redness)
    for x0, x1, wv in ((0, 89, 4 + 4 * rl), (91, W, 4)):
        d.rectangle([x0, 240 - wv, x1, 240 + wv], fill=VESSEL, outline=K)
    # cells with DNA nuclei
    for (cx, cy) in CELLS:
        d.rectangle([cx, cy, cx + 15, cy + 14], outline=SKIN2)
        if (cx, cy) in HITS and damage(HITS.index((cx, cy)), t) > 0:
            dm = damage(HITS.index((cx, cy)), t)
            col = mix(DNA, BURN, dm)
            d.line([(cx + 4, cy + 5), (cx + 7, cy + 9), (cx + 9, cy + 4), (cx + 12, cy + 9)], fill=col, width=2)
            if dm < 0.9:
                d.rectangle([cx + 6, cy + 1, cx + 9, cy + 3], fill=YEL)
        else:
            d.rectangle([cx + 6, cy + 5, cx + 9, cy + 9], fill=DNA)
    # sunscreen film on the right half
    d.rectangle([91, FILM_TOP, W, SKIN_TOP], fill=FILM, outline=K)
    for k, x in enumerate(range(95, W, 8)):
        j = int(1.5 * math.sin(t * 5 + k))
        d.rectangle([x, FILM_TOP + 4 + j, x + 2, FILM_TOP + 6 + j], fill=CYAN if k % 2 else YEL)
    # split divider
    for y in range(0, H, 8):
        d.line([(90, y), (90, y + 4)], fill=WHITE, width=2)
    # UVB rays: left ones reach into the epidermis, right ones stop in the film
    for side, xs, stop in ((0, (8, 30, 52), UVB_DEPTH), (1, (100, 122, 144), FILM_TOP + 4)):
        for k, x0 in enumerate(xs):
            ph = (t * 0.55 + k * 0.33 + side * 0.17) % 1
            yh = -24 + ph * 260
            ya, yb = yh - 24, min(yh, stop)
            zig(d, x0, max(ya, -5), yb, PURP)
            if stop <= yh < stop + 40:    # hit
                hx = x0 + stop * 0.12
                q = (yh - stop) / 40
                if side == 1:
                    d.rectangle([hx - 2, stop - 2, hx + 2, stop + 2], fill=YEL if q < 0.4 else HEAT)
                    for w_ in range(3):   # heat wiggles rising
                        yy = stop - 6 - q * 22 - w_ * 4
                        d.point((hx - 4 + w_ * 4 + math.sin(yy * 0.6) * 2, yy), fill=mix(HEAT, SKY, q))
                        d.point((hx - 3 + w_ * 4 + math.sin(yy * 0.6) * 2, yy), fill=mix(HEAT, SKY, q))
                elif t >= ST[2]:
                    d.rectangle([hx - 1, stop - 1, hx + 1, stop + 1], fill=BURN if q < 0.5 else YEL)
    return img

# ---------------- camera ----------------
def view(img, z=1.0, c=(90, 160)):
    if z <= 1.0001:
        return img.resize((FW, FH), Image.NEAREST)
    w, h = W / z, H / z
    x0 = min(max(c[0] - w / 2, 0), W - w); y0 = min(max(c[1] - h / 2, 0), H - h)
    return img.resize((FW, FH), Image.NEAREST, box=(x0, y0, x0 + w, y0 + h))

EDGE = (96, 202)
HZ = 1.35   # beach viewed a bit closer so the arm fills more of the frame
HC = (92, 196)
def frame_img(t):
    src = fx.replay_src(t, HOOK_END, REW_END, SLOW_END, KEY)
    if src is not None:
        return view(scene_hook(src), HZ + 0.04 * ease(t / 1.5), HC), None
    if t < ENTER_END:
        u = (t - SLOW_END) / (ENTER_END - SLOW_END)
        rub = ease(u / 0.5)
        outside = view(beach_scene(t, None, blob=1 - rub, rubbed=rub, bottle=None),
                       HZ + 7.0 * ease(min(1, u / 0.62)) ** 1.6, EDGE)
        if u < 0.5:
            return outside, None
        inside = view(scene_inside(t), 1.6 - 0.6 * ease((u - 0.5) / 0.5), (90, 160))
        return Image.blend(outside, inside, ease((u - 0.5) / 0.2)), None
    if t < PAY:
        st = max(i for i, s in enumerate(ST) if t >= s)
        return view(scene_inside(t), 1.0 + 0.04 * ease((t - ST[st]) / 4)), st
    if t < SAVE:
        u = clamp01((t - PAY) / 1.6)
        ins = view(scene_inside(t), 1.0 + 0.6 * ease(u / 0.5), (90, 160))
        burn = 0.85 * ease((t - PAY - 1.2) / 2.4)
        out_img = beach_scene(t, None, burn=burn, rubbed=1.0, bottle=None, divider=True)
        cu = ease((u - 0.3) / 0.7)
        cc = (EDGE[0] + (HC[0] - EDGE[0]) * cu, EDGE[1] + (HC[1] - EDGE[1]) * cu)
        out = view(out_img, HZ + 7.0 * (1 - cu) ** 1.6, cc)
        if u < 0.3:
            return ins, None
        return Image.blend(ins, out, ease((u - 0.3) / 0.25)), None
    if t < LOOP:
        return Image.new("RGB", (FW, FH), CREAM), None
    # loop: the squeeze comes back, landing on frame 0
    return view(scene_hook((t - DUR) * 0.45), HZ, HC), None

# ---------------- overlays ----------------
def heads(d, y):
    f = font(SILK, 52)
    d.text((70, y), "BARE", font=f, fill=WHITE, stroke_width=7, stroke_fill=K)
    w = d.textlength("SPF 30", font=f)
    d.text((FW - 70 - w, y), "SPF 30", font=f, fill=WHITE, stroke_width=7, stroke_fill=K)

def overlay(fr, t, st):
    d = ImageDraw.Draw(fr)
    if COVER:
        if t >= PAY:
            heads(d, 760)
        return fr
    if T_HIT <= t < HOOK_END:   # hook: number instead of a word (EP28 variable)
        k = ease((t - T_HIT) / 0.12)
        for i, (txt, sz) in enumerate((("SPF 30 =", 96), ("97%?!", 150))):
            f = font(SILK, sz); w = d.textlength(txt, font=f)
            y = 1330 + i * 115 - int(40 * (1 - k))
            d.text(((FW - w) / 2, y), txt, font=f, fill=YEL, stroke_width=10, stroke_fill=K)
    if st is not None:
        heads(d, 590)
    if st == 0:
        fx.time_tag(d, t, ST[0], "SUNLIGHT", SILK, "UVB RAYS")
        fx.callout(d, t, ST[0] + 0.6, "UV RAY", (250, 470), (120, 1220), SILK, 60, PURP)
    elif st == 1:
        fx.time_tag(d, t, ST[1], "SPF 30", SILK, "BLOCKS ~97% UVB")
        fx.callout(d, t, ST[1] + 0.8, "UV TO HEAT", (780, 690), (380, 1220), SILK, 60, HEAT)
    elif st == 2:
        fx.time_tag(d, t, ST[2], "BARE SKIN", SILK, "NO FILTER")
        fx.callout(d, t, ST[2] + 0.8, "DAMAGED DNA", (260, 830), (120, 1220), SILK, 60, BURN)
    if PAY + 1.0 <= t < SAVE:
        heads(d, 760)
        fx.time_tag(d, t, PAY + 1.2, "HOURS LATER", SILK, "BARE SIDE BURNS")
    if SAVE <= t < LOOP:
        fx.stage_map(fr, d, t, SAVE, "SUNSCREEN GUIDE", [
            ([PURP], "UVB", "HITS SKIN DNA"),
            ([FILM], "SPF 30", "~97% BLOCKED"),
            ([YEL], "EVERY 2 H", "REAPPLY"),
        ], SILK, footer="BODY = 1 SHOT GLASS")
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
