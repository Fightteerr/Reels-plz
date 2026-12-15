# Pixel Science EP23 (v2, engine C CHAIN) - "Why You Jolt Awake as You Fall Asleep" (hypnic jerk).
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
NIGHT = (44, 52, 120); MOON = (255, 240, 170); SHEET = (244, 244, 250); SHEET2 = (206, 210, 230)
BLANK = (255, 140, 110); BLANK2 = (220, 100, 84); HAIR = (92, 56, 40); PILLOW = (236, 236, 248)
BRAIN = (246, 160, 180); BRAIN2 = (214, 110, 140); NERVE = (250, 200, 90); MUS = (214, 70, 80); MUS2 = (170, 44, 60)
RELAXC = (90, 150, 240); ALARM = (240, 40, 60)
RED = (214, 40, 48); BLUE = (60, 90, 200); PURP = (120, 50, 150); GREEN = (110, 170, 60); YELLOW = (230, 200, 60)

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
# <<< EPISODE: v2 narration is optional but this channel keeps it: <= 35 words, one sentence per stage,
# nothing over the hook/replay (0-3 s: visuals + SFX only). Start times are absolute seconds.
DUR = 26.0
VO = [  # id, start, subtitle words, keyword set
    ("N1", 5.30, "As you drift off, your muscles relax.", {"relax."}),
    ("N2", 9.20, "Your brain may misread that as falling.", {"misread", "falling."}),
    ("N3", 13.20, "So it fires a wake-up signal.", {"wake-up", "signal."}),
    ("N4", 15.00, "Every muscle jolts at once.", {"jolts"}),
    ("N5", 18.20, "Most people get these. Usually harmless.", {"Most", "harmless."}),
    ("N6", 22.20, "Save the chain.", {"Save", "chain."}),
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

# v2 fixed beats (seconds). Keep HOOK/REW/SLOW; move the rest only a little.
T_HIT = 0.45                 # the jolt inside the hook
HOOK_END, REW_END, SLOW_END = 1.5, 2.1, 3.0
KEY = (0.25, 0.75)
T_SLOWHIT = REW_END + (T_HIT - KEY[0]) / (KEY[1] - KEY[0]) * (SLOW_END - REW_END)
ENTER_END = 5.0
ST = [5.0, 9.0, 13.0]        # RELAX -> MISREAD -> SIGNAL/JOLT
PAY = 17.0
SAVE = 22.0
LOOP = 24.5
T_ZAP = 13.4                 # wake-up signal leaves the brain
T_JOLT = 14.9                # it reaches every muscle
CUTS = [SAVE, LOOP]

# ---------------- scenes ----------------
def draw_z(d, x, y, s, col):
    d.line([(x, y), (x + s, y)], fill=col); d.line([(x + s, y), (x, y + s)], fill=col); d.line([(x, y + s), (x + s, y + s)], fill=col)

def bed_bg():
    img = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(img)
    for y in range(0, 262, 8):
        for x in range((y // 8) % 2 * 4, W, 8):
            d.point((x, y), fill=CREAM2)
    d.rectangle([18, 40, 70, 96], fill=NIGHT, outline=K)          # night window (bg 1)
    d.ellipse([46, 50, 60, 64], fill=MOON); d.ellipse([51, 48, 63, 60], fill=NIGHT)
    d.line([(44, 40), (44, 96)], fill=K); d.line([(18, 68), (70, 68)], fill=K)
    d.rectangle([0, 262, W, 268], fill=WOOD2)
    d.rectangle([0, 268, W, H], fill=FLOOR)
    for x in range(0, W, 24):
        d.line([(x, 268), (x - 10, H)], fill=FLOOR2)
    d.rectangle([164, 132, 178, 268], fill=WOOD, outline=K)        # headboard (bg 2)
    d.rectangle([4, 212, 166, 246], fill=WOOD, outline=K)          # bed frame (bg 3)
    d.line([(4, 230), (166, 230)], fill=WOOD2)
    d.rectangle([8, 246, 18, 268], fill=WOOD2, outline=K)
    d.rectangle([6, 196, 166, 212], fill=SHEET, outline=K)         # mattress
    d.line([(6, 206), (166, 206)], fill=SHEET2)
    return img
BED = bed_bg()

def bedroom(lift=0.0, kick=0.0, awake=False, zs=0.0, john=None, shock=0.0, t=0.0):
    img = BED.copy()
    d = ImageDraw.Draw(img)
    L = int(round(lift))
    d.ellipse([124, 182, 164, 202], fill=PILLOW, outline=K)       # pillow
    # head (lying on back, face up, profile; hair to the right)
    hx, hy = 144, 178 - L
    d.ellipse([hx - 15, hy - 15, hx + 15, hy + 15], fill=SKIN, outline=K)
    d.chord([hx - 15, hy - 15, hx + 15, hy + 15], -60, 110, fill=HAIR, outline=K)
    d.rectangle([hx - 18, hy - 4, hx - 14, hy + 1], fill=SKIN, outline=K)   # nose (points left/up)
    if awake:
        d.rectangle([hx - 9, hy - 10, hx - 3, hy - 4], fill=WHITE, outline=K)
        d.rectangle([hx - 7, hy - 8, hx - 5, hy - 6], fill=K)
        d.ellipse([hx - 11, hy + 3, hx - 5, hy + 9], fill=(170, 60, 70), outline=K)
    else:
        d.line([(hx - 10, hy - 6), (hx - 3, hy - 6)], fill=K, width=1)
        d.line([(hx - 10, hy + 6), (hx - 6, hy + 6)], fill=(170, 60, 70))
    # blanket over the body: feet at the left; kick lifts the foot end more
    pts = [(130, 200), (128, 176), (112, 168), (92, 172), (60, 176), (44, 170), (28, 174), (14, 168), (8, 182), (8, 200)]
    def lp(x, y):
        return (x, y - lift - kick * max(0.0, (130 - x) / 122.0))
    poly = [lp(x, y) if y < 199 else (x, y) for x, y in pts]
    d.polygon(poly, fill=BLANK, outline=K)
    for x in range(20, 126, 14):
        d.line([lp(x, 182), lp(x + 6, 196)], fill=BLANK2)
    if zs > 0:
        for i in range(3):
            ph = (t * 0.7 + i / 3.0) % 1.0
            zx = 150 + int(10 * ph) + i * 2; zy = 156 - int(46 * ph)
            s = 4 + i * 2
            draw_z(d, zx, zy, s, mix(CREAM, (60, 70, 160), zs * (1 - ph * 0.6)))
    if shock > 0:
        for a in range(0, 360, 40):
            r0, r1 = 22, 22 + 16 * shock
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            d.line([(70 + r0 * 2.6 * ca, 182 + r0 * sa), (70 + r1 * 2.6 * ca, 182 + r1 * sa)], fill=YEL if a % 80 else WHITE, width=2)
    if john:
        draw_john(d, 4, 226, 2, john)
    return img

def jolt(src):
    if src < T_HIT:
        return 0.0
    k = src - T_HIT
    return 10.0 * k / 0.08 if k < 0.08 else 10.0 * math.exp(-(k - 0.08) * 4.5) * (1 + 0.2 * math.sin(k * 40))

def scene_hook(src):
    lift = jolt(src)
    awake = src >= T_HIT
    shock = clamp01(1 - (src - T_HIT) / 0.5) if awake else 0.0
    return bedroom(lift, lift * 0.9, awake, 0.0 if awake else 1.0, "surprised" if awake else "neutral", shock, src)

# ---- inside: brain -> spinal cord -> muscles (cross-section diagram) ----
MUSX = [30, 80, 130]
def scene_inside(t):
    img = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(img)
    for y in range(0, H, 10):
        for x in range((y // 10) % 2 * 5, W, 10):
            d.point((x, y), fill=CREAM2)
    # head outline + brain
    d.ellipse([46, 88, 176, 186], fill=SKIN, outline=K)
    alarm = 0.0
    if ST[1] <= t < ST[2] + 1.0:
        alarm = 0.5 + 0.5 * math.sin((t - ST[1]) * 9)
        alarm *= clamp01((t - ST[1]) / 0.4)
    bc = mix(BRAIN, ALARM, 0.75 * alarm)
    d.ellipse([58, 98, 164, 170], fill=bc, outline=K)
    for i in range(5):
        x = 70 + i * 18
        d.arc([x, 108 + (i % 2) * 8, x + 22, 132 + (i % 2) * 8], 200, 340, fill=mix(bc, BRAIN2, 0.8))
        d.arc([x - 4, 136, x + 18, 160], 20, 160, fill=mix(bc, BRAIN2, 0.8))
    # cord + nerve bus + drops
    d.rectangle([106, 168, 114, 196], fill=NERVE, outline=K)
    d.rectangle([MUSX[0], 194, MUSX[-1], 200], fill=NERVE, outline=K)
    for mx in MUSX:
        d.rectangle([mx - 2, 196, mx + 2, 208], fill=NERVE, outline=K)
    # muscles: tense at start -> relax (sag, blue) in stage 1 -> jolt (contract, flash yellow)
    rel = ease((t - ST[0] - 0.4) / 2.5) if t >= ST[0] else 0.0
    jo = 0.0
    if t >= T_JOLT:
        jo = math.exp(-(t - T_JOLT) * 1.6)
        rel = rel * (1 - clamp01((t - T_JOLT) / 0.15))
    for i, mx in enumerate(MUSX):
        sag = int(6 * rel); shr = int(6 * jo)
        sh = int(2 * jo * math.sin(t * 50 + i)) if jo > 0.05 else 0
        col = mix(MUS, RELAXC, 0.55 * rel)
        col = mix(col, YEL, 0.8 * jo)
        x0, x1 = mx - 20 + shr + sh, mx + 20 - shr + sh
        d.rounded_rectangle([x0, 208 + sag // 2, x1, 222 + sag], radius=6, fill=col, outline=K)
        for k in range(x0 + 5, x1 - 3, 6):
            d.line([(k, 211 + sag // 2), (k, 219 + sag)], fill=mix(col, K, 0.25))
    # stage 1 signal: blue "relaxed" dots travel UP to the brain
    if ST[0] + 0.8 <= t < ST[1] + 0.6:
        for j in range(6):
            ph = ((t - ST[0]) * 0.9 + j / 6) % 1.0
            if ph < 0.5:
                mx = MUSX[j % 3]; x = mx + (110 - mx) * (ph / 0.5); y = 204 - 6 * (ph / 0.5)
            else:
                x = 110; y = 198 - 34 * ((ph - 0.5) / 0.5)
            d.rectangle([x - 2, y - 2, x + 2, y + 2], fill=RELAXC, outline=K)
    # stage 2: thought bubble with a falling figure (the misread)
    if ST[1] + 0.3 <= t < ST[2] + 0.8:
        a = clamp01((t - ST[1] - 0.3) / 0.3)
        bx, by = 4, 106
        d.ellipse([bx, by, bx + int(46 * a) + 2, by + int(46 * a) + 2], fill=WHITE, outline=K)
        d.ellipse([50, 150, 56, 156], fill=WHITE, outline=K)
        if a >= 1:
            ph = ((t - ST[1]) * 1.2) % 1.0
            fy = by + 6 + int(22 * ph)
            fx0 = bx + 18
            d.ellipse([fx0, fy, fx0 + 7, fy + 7], fill=SKIN, outline=K)
            d.line([(fx0 + 3, fy + 7), (fx0 + 3, fy + 15)], fill=K, width=2)
            d.line([(fx0 - 3, fy + 4), (fx0 + 3, fy + 9), (fx0 + 10, fy + 4)], fill=K)
            d.line([(fx0 - 1, fy + 20), (fx0 + 3, fy + 15), (fx0 + 8, fy + 20)], fill=K)
            d.rectangle([bx + 36, by + 8, bx + 39, by + 24], fill=ALARM); d.rectangle([bx + 36, by + 28, bx + 39, by + 31], fill=ALARM)
    # stage 3: yellow wake-up zaps race DOWN to every muscle
    if T_ZAP <= t < T_JOLT + 0.6:
        for j in range(9):
            ph = clamp01((t - T_ZAP - 0.08 * j) / (T_JOLT - T_ZAP))
            if ph <= 0 or ph >= 1:
                continue
            mx = MUSX[j % 3]
            if ph < 0.5:
                x = 110; y = 168 + 28 * (ph / 0.5)
            else:
                x = 110 + (mx - 110) * ((ph - 0.5) / 0.5); y = 197
            d.polygon([(x - 3, y - 3), (x + 2, y - 1), (x - 1, y + 1), (x + 3, y + 4), (x - 2, y + 1), (x + 1, y - 1)], fill=YEL, outline=K)
    if jo > 0.3:
        for i, mx in enumerate(MUSX):
            d.line([(mx - 24, 206), (mx - 30, 200)], fill=YEL, width=2); d.line([(mx + 24, 206), (mx + 30, 200)], fill=YEL, width=2)
    return img

# ---------------- camera ----------------
def view(img, z=1.0, c=(90, 160)):
    if z <= 1.0001:
        return img.resize((FW, FH), Image.NEAREST)
    w, h = W / z, H / z
    x0 = min(max(c[0] - w / 2, 0), W - w); y0 = min(max(c[1] - h / 2, 0), H - h)
    return img.resize((FW, FH), Image.NEAREST, box=(x0, y0, x0 + w, y0 + h))

HEAD_PT = (140, 176)
def frame_img(t):
    src = fx.replay_src(t, HOOK_END, REW_END, SLOW_END, KEY)
    if src is not None:
        return view(scene_hook(src), 1.0 + 0.03 * ease(t / 1.5)), None
    if t < ENTER_END:
        u = (t - SLOW_END) / (ENTER_END - SLOW_END)
        outside = view(bedroom(0, 0, False, 1.0, None, 0, t), 1.0 + 6.0 * ease(min(1, u / 0.62)) ** 1.6, HEAD_PT)
        if u < 0.5:
            return outside, None
        inside = view(scene_inside(t), 1.6 - 0.6 * ease((u - 0.5) / 0.5), (110, 135))
        return Image.blend(outside, inside, ease((u - 0.5) / 0.2)), None
    if t < PAY:
        st = max(i for i, s in enumerate(ST) if t >= s)
        return view(scene_inside(t), 1.0 + 0.04 * ease((t - ST[st]) / 4)), st
    if t < SAVE:   # payoff: back to the hook framing - the jolt, then settling back to sleep
        u = clamp01((t - PAY) / 1.2)
        ins = view(scene_inside(t), 1.0 + 0.6 * ease(u / 0.5), (110, 135))
        k = t - (PAY + 0.6)
        lift = jolt(T_HIT + k) if k >= 0 else 0.0
        awake = k >= 0 and t < PAY + 2.8
        zs = clamp01((t - PAY - 3.0) / 0.6)
        out = view(bedroom(lift, lift * 0.9, awake, zs, None, clamp01(1 - k / 0.5) if k >= 0 else 0, t),
                   1.0 + 6.0 * (1 - ease((u - 0.2) / 0.5)) ** 1.6, HEAD_PT)
        if u < 0.2:
            return ins, None
        return Image.blend(ins, out, ease((u - 0.2) / 0.25)), None
    if t < LOOP:
        return Image.new("RGB", (FW, FH), CREAM), None
    return view(bedroom(0, 0, False, 1.0, "neutral", 0, (t - LOOP) * 0 + 0.0 + (t - DUR)), 1.0), None

# ---------------- overlays ----------------
HFONT = None
def overlay(fr, t, st):
    d = ImageDraw.Draw(fr)
    if COVER:
        return fr
    # variable (EP23): one hook word on screen at the jolt
    if T_HIT <= t < HOOK_END:
        f = font(SILK, 120); txt = "FALLING?!"
        k = ease((t - T_HIT) / 0.12); w = d.textlength(txt, font=f)
        y = 560 - int(40 * (1 - k))
        d.text(((FW - w) / 2, y), txt, font=f, fill=YEL, stroke_width=10, stroke_fill=K)
    if SLOW_END + 1.1 <= t < ENTER_END:
        fx.callout(d, t, SLOW_END + 1.1, "BRAIN", (660, 760), (300, 640), SILK, 60)
    if st == 0:
        fx.time_tag(d, t, ST[0], "DRIFTING OFF", SILK, "MUSCLES RELAX")
        fx.callout(d, t, ST[0] + 0.5, "LIMP MUSCLES", (480, 1290), (420, 1700 - 520), SILK)
    elif st == 1:
        fx.time_tag(d, t, ST[1], "SPLIT SECOND", SILK, "FALLING?!")
        fx.callout(d, t, ST[1] + 0.6, "MISREAD", (700, 800), (620, 1100), SILK, 60, CORAL)
    elif st == 2:
        fx.time_tag(d, t, ST[2], "ALL AT ONCE", SILK, "WAKE UP!")
        if t < T_JOLT:
            fx.callout(d, t, T_ZAP, "WAKE-UP SIGNAL", (660, 1080), (560, 1250), SILK, 54, YEL)
        else:
            fx.callout(d, t, T_JOLT, "JOLT", (480, 1290), (480, 1180 - 0), SILK, 64, YEL)
    if PAY + 2.6 <= t < SAVE:
        fx.time_tag(d, t, PAY + 2.6, "BACK TO SLEEP", SILK, "USUALLY HARMLESS")
    if SAVE <= t < LOOP:
        fx.stage_map(fr, d, t, SAVE, "THE FALLING JOLT", [
            ([RELAXC], "1  DRIFTING OFF", "MUSCLES RELAX"),
            ([ALARM], "2  SPLIT SECOND", "BRAIN: FALLING?"),
            ([YEL], "3  WAKE-UP SIGNAL", "NERVES FIRE"),
            ([MUS], "4  ALL AT ONCE", "BODY JOLTS"),
        ], SILK, footer="MOST PEOPLE GET THEM")
    if not (SAVE <= t < LOOP):
        fx.progress_bar(d, t, DUR)
    if not (SAVE <= t < LOOP):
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
