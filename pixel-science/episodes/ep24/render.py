# Pixel Science EP24 (v2, engine D CUTAWAY) - "How Does a Thermos Keep Coffee Hot?"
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

# ---------------- narration timing & subtitles ----------------
# <<< EPISODE: v2 narration is optional but this channel keeps it: <= 35 words, one sentence per stage,
# nothing over the hook/replay (0-3 s: visuals + SFX only). Start times are absolute seconds.
DUR = 26.0
VO = [  # id, start, subtitle words, keyword set
    ("N1", 5.30, "Between two walls: empty space. Heat can't cross.", {"empty", "space."}),
    ("N2", 9.30, "Mirror walls bounce heat rays back in.", {"Mirror", "bounce"}),
    ("N3", 13.30, "A tight stopper traps the warm air.", {"stopper"}),
    ("N4", 17.70, "So it stays hot for hours. Cold too.", {"hours.", "Cold"}),
    ("N5", 22.20, "Save the three layers.", {"Save", "layers."}),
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

T_HIT = 0.45                 # the cap pops off and steam bursts
HOOK_END, REW_END, SLOW_END = 1.5, 2.1, 3.0
KEY = (0.25, 0.75)
T_SLOWHIT = REW_END + (T_HIT - KEY[0]) / (KEY[1] - KEY[0]) * (SLOW_END - REW_END)
ENTER_END = 5.0
ST = [5.0, 9.0, 13.0]        # VACUUM -> MIRROR -> STOPPER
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
    d.rectangle([110, 40, 166, 92], fill=SKY, outline=K)            # window (bg 1)
    d.line([(138, 40), (138, 92)], fill=K); d.line([(110, 66), (166, 66)], fill=K)
    d.ellipse([116, 46, 128, 58], fill=YEL)
    d.rectangle([0, 232, W, 244], fill=WOOD, outline=K)              # table top (bg 2)
    d.line([(0, 238), (W, 238)], fill=WOOD2)
    d.rectangle([0, 244, W, H], fill=FLOOR)
    for x in range(0, W, 24):
        d.line([(x, 244), (x - 10, H)], fill=FLOOR2)
    return img
KIT = kitchen_bg()

def steam(d, t, x0, y0, amt, spread=1.0):
    for i in range(7):
        ph = (t * 0.8 + i / 7.0) % 1.0
        r = int((3 + 7 * ph) * amt)
        if r < 1:
            continue
        x = x0 + int(math.sin(ph * 6 + i) * 8 * spread) + (i % 3 - 1) * 4
        y = y0 - int(70 * ph * (0.6 + 0.4 * amt))
        d.ellipse([x - r, y - r, x + r, y + r], fill=mix(STEAM, CREAM, ph * 0.8), outline=mix(SHADE, CREAM, ph))

def kitchen(t, cap_up=0.0, twist=0.0, steam_amt=0.0, cap_off=False, john=None):
    img = KIT.copy()
    d = ImageDraw.Draw(img)
    # thermos body
    d.rounded_rectangle([66, 128, 114, 232], radius=8, fill=SHELL, outline=K)
    d.rectangle([72, 134, 77, 224], fill=mix(SHELL, WHITE, 0.4))      # shine
    d.rectangle([104, 134, 108, 226], fill=SHELL2)
    d.rectangle([66, 196, 114, 202], fill=SHELL2, outline=K)          # band
    d.rectangle([74, 120, 106, 128], fill=SILV, outline=K)             # neck ring
    if cap_off:
        # cap sits on the table as a cup, steam from the open neck
        d.rounded_rectangle([126, 212, 154, 232], radius=3, fill=CAPC, outline=K)
        d.rectangle([129, 214, 151, 218], fill=COF)
        d.ellipse([84, 117, 96, 123], fill=COF, outline=K)
    else:
        L = int(round(cap_up))
        d.rounded_rectangle([70, 104 - L, 110, 122 - L], radius=4, fill=CAPC, outline=K)
        for k in range(5):
            gx = 72 + int((k * 8 + twist * 40) % 38)
            d.line([(gx, 106 - L), (gx, 120 - L)], fill=CAPC2)
        if cap_up > 2:
            d.ellipse([84, 117, 96, 123], fill=COF, outline=K)
    if steam_amt > 0:
        steam(d, t, 90, 112, steam_amt)
    if twist > 0 and cap_up < 1:
        for a in (0, 1):
            yy = 108 + a * 8
            d.line([(60, yy), (66, yy - 2)], fill=K); d.line([(114, yy - 2), (120, yy)], fill=K)
    if john:
        draw_john(d, 22, 192, 2, john)
    return img

def cap_pop(src):
    if src < T_HIT:
        return 0.0
    k = src - T_HIT
    return 16.0 * min(1.0, k / 0.08)

def scene_hook(src):
    up = cap_pop(src)
    st = 0.0 if src < T_HIT else min(1.6, 0.4 + (src - T_HIT) * 3)
    return kitchen(src, up, src * 1.4 if src < T_HIT else 0.0, st, False, "surprised" if src >= T_HIT else "neutral")

# ---- inside: cross-section of the flask ----
def thermos_cut(t, gap_glow=0.0, silver_glow=0.0, cork_glow=0.0):
    img = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(img)
    for y in range(0, 226, 10):
        for x in range((y // 10) % 2 * 5, W, 10):
            d.point((x, y), fill=CREAM2)
    d.rectangle([0, 226, W, 236], fill=WOOD, outline=K)
    d.rectangle([0, 236, W, H], fill=FLOOR)
    # outer shell
    d.rounded_rectangle([40, 112, 140, 226], radius=10, fill=SHELL, outline=K)
    d.rectangle([58, 100, 122, 114], fill=SHELL, outline=K)
    # vacuum gap (empty space)
    vc = mix(VAC, MINT, 0.6 * gap_glow)
    d.rounded_rectangle([44, 116, 136, 222], radius=8, fill=vc)
    d.rectangle([62, 104, 118, 116], fill=vc)
    for y in range(120, 220, 8):
        d.point((47, y), fill=VAC2); d.point((133, y), fill=VAC2)
    # inner silvered wall
    sc = mix(SILV, WHITE, silver_glow)
    d.rounded_rectangle([50, 118, 130, 216], radius=6, fill=sc, outline=K)
    d.rectangle([66, 106, 114, 120], fill=sc, outline=K)
    if silver_glow > 0.05:
        for i in range(6):
            ph = (t * 1.5 + i / 6) % 1.0
            yy = 122 + int(90 * ph)
            d.point((51, yy), fill=WHITE); d.point((129, 216 - (yy - 122)), fill=WHITE)
    # warm air + coffee
    d.rounded_rectangle([53, 121, 127, 213], radius=4, fill=AIRW)
    d.rectangle([69, 109, 111, 121], fill=AIRW)
    d.rounded_rectangle([53, 134, 127, 213], radius=4, fill=COF)
    for x in range(56, 126, 10):
        d.line([(x + int(2 * math.sin(t * 3 + x)), 136), (x + 5, 136)], fill=COF2)
    # stopper + cap
    cc = mix(CORK, YEL, 0.6 * cork_glow)
    d.rectangle([66, 96, 114, 110], fill=cc, outline=K)
    d.line([(66, 103), (114, 103)], fill=CORK2)
    return img, d

DOTS = [(60 + (i * 37) % 62, 142 + (i * 23) % 66, i) for i in range(12)]
def heat_dots(d, t, bounce=False):
    for x0, y0, i in DOTS:
        if bounce:
            ph = (t * 0.55 + i / 12) % 1.0
            tri_ = 2 * abs(2 * ph - 1) - 1         # -1..1
            x = 90 + tri_ * 34
            y = y0 + 2 * math.sin(t * 5 + i)
        else:
            x = x0 + 3 * math.sin(t * 4 + i * 1.7); y = y0 + 3 * math.cos(t * 3.3 + i)
        d.rectangle([x - 2, y - 2, x + 2, y + 2], fill=HEAT, outline=K)
        if bounce and (x < 59 or x > 121):
            xx = 48 if x < 90 else 132
            d.line([(xx - 2, y - 3), (xx + 2, y + 1)], fill=CORAL); d.line([(xx + 2, y - 3), (xx - 2, y + 1)], fill=CORAL)

def zig(d, x0, y0, x1, y1, col):
    n = 6
    pts = []
    for k in range(n + 1):
        u = k / n
        x = x0 + (x1 - x0) * u; y = y0 + (y1 - y0) * u
        off = 3 if k % 2 else -3
        pts.append((x, y + off) if abs(x1 - x0) > abs(y1 - y0) else (x + off, y))
    d.line(pts, fill=K, width=4); d.line(pts, fill=col, width=2)

def scene_inside(t):
    s1 = ST[0] <= t < ST[1]; s2 = ST[1] <= t < ST[2]; s3 = ST[2] <= t < PAY + 0.6
    g1 = (0.5 + 0.5 * math.sin(t * 6)) if s1 else 0.0
    g2 = (0.5 + 0.5 * math.sin(t * 6)) if s2 else 0.0
    g3 = (0.5 + 0.5 * math.sin(t * 6)) if s3 else 0.0
    img, d = thermos_cut(t, g1, g2, g3)
    heat_dots(d, t, bounce=s1)
    if s2:   # heat rays go out, hit the mirror wall, come straight back
        for j, yy in enumerate((150, 172, 194)):
            for side in (-1, 1):
                ph = ((t - ST[1]) * 0.9 + j * 0.27 + (side > 0) * 0.5) % 1.0
                xa = 90 + side * 36 * (ph / 0.5 if ph < 0.5 else (1 - ph) / 0.5)
                col = RAY if ph < 0.5 else YEL
                zig(d, xa - side * 16, yy, xa, yy, col)
    if s3:   # warm air rises, hits the stopper, turns back; a thin wisp leaks at the edge
        for j in range(5):
            ph = ((t - ST[2]) * 0.7 + j / 5) % 1.0
            x = 74 + j * 8
            y = 132 - 22 * (ph / 0.6) if ph < 0.6 else 110 + 22 * ((ph - 0.6) / 0.4)
            r = 3
            d.ellipse([x - r, y - r, x + r, y + r], fill=mix(AIRW, HEAT, 0.5), outline=K)
        ph = ((t - ST[2]) * 0.5) % 1.0
        d.line([(116, 98 - 10 * ph), (119, 92 - 10 * ph), (117, 86 - 10 * ph)], fill=SHADE)
    return img

# ---------------- camera ----------------
def view(img, z=1.0, c=(90, 160)):
    if z <= 1.0001:
        return img.resize((FW, FH), Image.NEAREST)
    w, h = W / z, H / z
    x0 = min(max(c[0] - w / 2, 0), W - w); y0 = min(max(c[1] - h / 2, 0), H - h)
    return img.resize((FW, FH), Image.NEAREST, box=(x0, y0, x0 + w, y0 + h))

THERMO_PT = (90, 170)
KZ, KC = 1.35, (84, 176)
def frame_img(t):
    src = fx.replay_src(t, HOOK_END, REW_END, SLOW_END, KEY)
    if src is not None:
        return view(scene_hook(src), KZ + 0.03 * ease(t / 1.5), KC), None
    if t < ENTER_END:
        u = (t - SLOW_END) / (ENTER_END - SLOW_END)
        outside = view(kitchen(t, 0, 0, 0.0, False, None), KZ + 3.0 * ease(min(1, u / 0.62)) ** 1.6, THERMO_PT)
        if u < 0.5:
            return outside, None
        inside = view(scene_inside(t), 1.6 - 0.6 * ease((u - 0.5) / 0.5), (90, 160))
        return Image.blend(outside, inside, ease((u - 0.5) / 0.2)), None
    if t < PAY:
        st = max(i for i, s in enumerate(ST) if t >= s)
        return view(scene_inside(t), 1.0 + 0.04 * ease((t - ST[st]) / 4)), st
    if t < SAVE:   # payoff: same kitchen framing, hours later, cap off, still steaming
        u = clamp01((t - PAY) / 1.2)
        ins = view(scene_inside(t), 1.0 + 0.6 * ease(u / 0.5), (90, 160))
        out = view(kitchen(t, 0, 0, 1.3, True, None), KZ + 3.0 * (1 - ease((u - 0.2) / 0.5)) ** 1.6, THERMO_PT)
        if u < 0.2:
            return ins, None
        return Image.blend(ins, out, ease((u - 0.2) / 0.25)), None
    if t < LOOP:
        return Image.new("RGB", (FW, FH), CREAM), None
    lt = t - LOOP
    return view(kitchen(lt, 0, max(0.0, DUR - t) * 0 + (t - DUR) * 1.4 + 0.0001, 0.0, False, "neutral"), KZ, KC), None

# ---------------- overlays ----------------
def overlay(fr, t, st):
    d = ImageDraw.Draw(fr)
    if COVER:
        return fr
    if T_HIT <= t < HOOK_END:   # hook word (kept from EP23: skip 60% -> 46%)
        f = font(SILK, 112); txt = "STILL HOT?!"
        k = ease((t - T_HIT) / 0.12); w = d.textlength(txt, font=f)
        y = 410 - int(40 * (1 - k))
        d.text(((FW - w) / 2, y), txt, font=f, fill=YEL, stroke_width=10, stroke_fill=K)
    if SLOW_END + 1.1 <= t < ENTER_END:
        fx.callout(d, t, SLOW_END + 1.1, "TWO WALLS", (246, 1000), (330, 900), SILK, 60)
    if st == 0:
        fx.time_tag(d, t, ST[0], "LAYER 1", SILK, "NOTHING IN THE GAP")
        fx.callout(d, t, ST[0] + 0.5, "VACUUM GAP", (282, 1110), (330, 900), SILK, 60, MINT)
    elif st == 1:
        fx.time_tag(d, t, ST[1], "LAYER 2", SILK, "HEAT RAYS BOUNCE")
        fx.callout(d, t, ST[1] + 0.6, "MIRROR WALL", (306, 1180), (380, 900), SILK, 60, YEL)
    elif st == 2:
        fx.time_tag(d, t, ST[2], "LAYER 3", SILK, "WARM AIR STAYS")
        fx.callout(d, t, ST[2] + 0.6, "STOPPER", (540, 620), (400, 900), SILK, 60, CORK)
    if PAY + 1.4 <= t < SAVE:
        fx.time_tag(d, t, PAY + 1.4, "HOURS LATER", SILK, "STILL STEAMING")
    if SAVE <= t < LOOP:
        fx.stage_map(fr, d, t, SAVE, "HOW A THERMOS WORKS", [
            ([MINT], "1  NO CONDUCTION", "VACUUM GAP"),
            ([YEL], "2  BOUNCES HEAT", "MIRROR WALL"),
            ([CORK], "3  TRAPS WARM AIR", "TIGHT STOPPER"),
        ], SILK, footer="WORKS FOR COLD TOO")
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
