# Pixel Science v2 TEMPLATE (master prompt v2, 2026-12-14) - "How a Bruise Changes Color", engine A (TIME-LAPSE).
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
EPI = (252, 214, 186); DERM = (238, 150, 160); FAT = (250, 230, 150); CAP = (200, 40, 60)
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
    ("N2-1", 3.15, "Inside, tiny vessels just burst.", {"vessels", "burst."}),
    ("N3-1", 5.20, "Trapped blood loses oxygen. Blue, then purple.", {"oxygen.", "Blue,", "purple."}),
    ("N3-2", 9.20, "Immune cells break it down into green.", {"Immune", "green."}),
    ("N3-3", 13.20, "Then yellow waste that's cleared away.", {"yellow", "cleared"}),
    ("N4-1", 18.50, "Yellow means nearly done.", {"Yellow", "nearly", "done."}),
    ("N5-1", 22.20, "Save the color guide.", {"Save", "guide."}),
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
T_HIT = 0.45                 # <<< EPISODE: the key moment inside the hook (impact)
HOOK_END, REW_END, SLOW_END = 1.5, 2.1, 3.0
KEY = (0.25, 0.75)           # source window replayed in slow motion (contains T_HIT)
T_SLOWHIT = REW_END + (T_HIT - KEY[0]) / (KEY[1] - KEY[0]) * (SLOW_END - REW_END)
ENTER_END = 5.0              # end of the zoom / cutaway into the subject
ST = [5.0, 9.0, 13.0]        # stage starts  # <<< EPISODE (3-4 stages)
PAY = 17.0                   # payoff (same framing as the hook)
SAVE = 22.0                  # still stage-map save frame (>= 1.5 s)
LOOP = 24.5                  # back to the hook's start pose -> frame 0
T_GREEN = 10.8               # <<< EPISODE: colour shift moments (used for SFX)
T_PICK = 14.6
CUTS = [SAVE, LOOP]          # hard cuts get punch/flash; everything else is continuous motion

# ---------------- scenes ----------------
def leg_layer(bruise=None, alpha=1.0):
    """Side-view lower leg (front of the shin faces left), on a transparent layer, pivot at the knee."""
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    # shorts hem
    d.rectangle([80, -4, 136, 36], fill=SHORTS, outline=K)
    d.rectangle([80, 30, 136, 36], fill=(40, 56, 120))
    # shin + calf (calf bulges to the right)
    d.polygon([(86, 36), (130, 36), (136, 90), (132, 160), (122, 236), (96, 236), (88, 160), (86, 90)], fill=SKIN, outline=K)
    d.line([(90, 50), (90, 220)], fill=SKIN2)                  # shin bone shading
    d.line([(128, 70), (124, 200)], fill=SKIN2)
    # ankle + sneaker (toes point left, toward the table)
    d.rectangle([96, 236, 122, 250], fill=SKIN, outline=K)
    d.polygon([(70, 252), (124, 248), (128, 270), (66, 272), (64, 262)], fill=SHOE, outline=K)
    d.rectangle([64, 268, 128, 274], fill=SHOE2, outline=K)
    d.line([(84, 254), (104, 252)], fill=SHOE2)
    if bruise is not None:
        col, a = bruise
        if a > 0:
            patch = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            pd = ImageDraw.Draw(patch)
            pd.ellipse([86, 142, 100, 166], fill=col + (int(255 * a),))
            pd.ellipse([88, 146, 97, 161], fill=mix(col, K, 0.15) + (int(255 * a),))
            L = Image.alpha_composite(L, patch)
    return L

def room_bg():
    img = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(img)
    for y in range(0, 270, 8):                      # subtle wall dither
        for x in range((y // 8) % 2 * 4, W, 8):
            d.point((x, y), fill=CREAM2)
    d.rectangle([132, 40, 172, 92], fill=SKY, outline=K)   # window (bg element 1)
    d.line([(152, 40), (152, 92)], fill=K); d.line([(132, 66), (172, 66)], fill=K)
    d.rectangle([0, 262, W, 268], fill=WOOD2)             # skirting (bg element 2)
    d.rectangle([0, 268, W, H], fill=FLOOR)               # floor
    for x in range(0, W, 24):
        d.line([(x, 268), (x - 10, H)], fill=FLOOR2)
    # coffee table, corner pointing right at the shin (bg element 3)
    d.rectangle([0, 146, 62, 160], fill=WOOD, outline=K)
    d.rectangle([0, 160, 58, 166], fill=WOOD2, outline=K)
    d.rectangle([44, 166, 54, 268], fill=WOOD2, outline=K)
    return img
ROOM = room_bg()

def room(ang, bruise=None, john=None, clip_drop=0.0, shake=0):
    img = ROOM.copy()
    d = ImageDraw.Draw(img)
    if john:
        jx, jy = 8, 222
        draw_john(d, jx, jy, 2, john)
        # clipboard: in hand, or falling to the floor
        cy = jy + 26 + int(34 * ease(clip_drop)); cx = jx + 30 + int(6 * clip_drop)
        d.rectangle([cx, cy, cx + 9, cy + 12], fill=WOOD, outline=K)
        d.rectangle([cx + 2, cy + 3, cx + 7, cy + 9], fill=WHITE)
    leg = leg_layer(bruise).rotate(ang, resample=Image.NEAREST, center=(108, 10))
    img.paste(leg, (shake, 0), leg)
    return img

def hook_pose(src):
    """Leg angle (deg, PIL: negative = shin swings left toward the table) and bruise for the hook."""
    if src < T_HIT:
        ang = -2.0 - 7.5 * ease(src / T_HIT) ** 0.8
    else:
        k = src - T_HIT
        ang = -9.5 + 2.5 * math.exp(-k * 8) * math.sin(k * 30) * 0.4 + 1.5 * (1 - math.exp(-k * 6))
    bru = None if src < T_HIT else (mix((255, 120, 120), RED, clamp01((src - T_HIT) / 0.6)), clamp01((src - T_HIT) / 0.12))
    return ang, bru

def scene_hook(src):
    ang, bru = hook_pose(src)
    face = "surprised" if src >= T_HIT else "neutral"
    shake = (2 if int(src * 40) % 2 else -2) if T_HIT <= src < T_HIT + 0.15 else 0
    img = room(ang, bru, face, clamp01((src - T_HIT - 0.1) / 0.35), shake)
    if T_HIT <= src < T_HIT + 0.35:   # impact star
        d = ImageDraw.Draw(img); k = (src - T_HIT) / 0.35; r = int(6 + 14 * k)
        for a in range(0, 360, 45):
            x1 = 72 + r * math.cos(math.radians(a)); y1 = 154 + r * math.sin(math.radians(a))
            d.line([(72, 154), (x1, y1)], fill=YEL if a % 90 else WHITE, width=2)
    return img

# ---- cross-section (inside the skin) ----
RNG = np.random.default_rng(3)
POOL = [(RNG.normal(0, 1), RNG.normal(0, 1)) for _ in range(70)]
CELLS = [(-70, 150), (80, 120), (-60, 210), (75, 200)]   # macrophage start offsets (off-screen-ish)

def pool_color(t):          # <<< EPISODE: the visible change of each stage
    if t < ST[0]:
        return RED
    if t < ST[1]:
        u = (t - ST[0]) / (ST[1] - ST[0])
        return mix(RED, BLUE, u / 0.2) if u < 0.55 else mix(BLUE, PURP, (u - 0.55) / 0.3)
    if t < ST[2]:
        return mix(PURP, GREEN, (t - (T_GREEN - 0.6)) / 1.6)
    return mix(GREEN, YELLOW, (t - ST[2]) / 1.4)

def scene_inside(t):
    img = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 60], fill=CREAM)                 # outside air
    d.rectangle([0, 60, W, 84], fill=EPI, outline=K)       # epidermis
    for x in range(4, W, 10):
        d.line([(x, 62), (x + 4, 82)], fill=mix(EPI, SKIN2, 0.5))
    d.rectangle([0, 84, W, 232], fill=DERM)                # dermis
    d.line([(0, 84), (W, 84)], fill=K)
    d.rectangle([0, 232, W, H], fill=FAT)                  # fat
    d.line([(0, 232), (W, 232)], fill=K)
    for i in range(9):
        cx = 10 + i * 22 - (i % 2) * 6; cy = 258 + (i % 2) * 30
        d.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], outline=mix(FAT, K, 0.35))
    # capillaries with flowing red cells; the middle one is broken until stage 3 repairs it
    heal = clamp01((t - (ST[2] + 1.0)) / 1.5)
    for cy in (112, 164, 208):
        broken = cy == 164
        d.rectangle([0, cy - 3, W, cy + 3], fill=CAP, outline=K)
        if broken and heal < 1:
            gap = int(10 * (1 - heal))
            d.rectangle([90 - gap, cy - 4, 90 + gap, cy + 4], fill=DERM)
        for k in range(12):
            x = (k * 16 + t * 40) % (W + 10) - 5
            if broken and heal < 1 and abs(x - 90) < 12:
                continue
            d.rectangle([x, cy - 1, x + 2, cy + 1], fill=(255, 120, 130))
    # the pool of leaked blood
    spill = clamp01((t - 3.6) / 1.6)
    shrink = 1 - 0.65 * clamp01((t - (ST[2] + 1.2)) / 2.6)
    col = pool_color(t)
    n = int(len(POOL) * spill)
    for (gx, gy) in POOL[:n]:
        x = 90 + gx * 13 * shrink; y = 186 + gy * 8 * shrink
        d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=col, outline=mix(col, K, 0.5))
    # macrophages arrive (stage 2), then carry yellow bits down and out (stage 3)
    if t >= ST[1]:
        for i, (ox, oy) in enumerate(CELLS):
            a = ease((t - ST[1] - 0.2 * i) / 1.4)
            tx, ty = 90 + (-26 if i % 2 == 0 else 26), 186 + (-10 if i < 2 else 12)
            x = tx + ox * (1 - a); y = ty + (oy - 186 + 100) * (1 - a) * 0.3
            if t >= ST[2] + 1.0:
                out = ease((t - ST[2] - 1.0 - 0.3 * i) / 2.2)
                y += 160 * out; x += (i - 1.5) * 10 * out
            wob = math.sin(t * 6 + i) * 1.5
            d.ellipse([x - 8 + wob, y - 7, x + 8 - wob, y + 7], fill=WHITE, outline=K)
            d.rectangle([x - 1, y - 1, x + 1, y + 1], fill=K)
            if t >= ST[2] + 1.0:
                d.rectangle([x + 5, y + 3, x + 8, y + 6], fill=YELLOW, outline=K)
    return img

# ---------------- camera ----------------
def view(img, z=1.0, c=(90, 160)):
    """Crop a W/z x H/z window centred on c (canvas px), scale to 1080x1920 with chunky pixels."""
    if z <= 1.0001:
        return img.resize((FW, FH), Image.NEAREST)
    w, h = W / z, H / z
    x0 = min(max(c[0] - w / 2, 0), W - w); y0 = min(max(c[1] - h / 2, 0), H - h)
    return img.resize((FW, FH), Image.NEAREST, box=(x0, y0, x0 + w, y0 + h))

BRUISE_PT = (92, 154)
def frame_img(t):
    """Returns (1080x1920 RGB image, stage index or None)."""
    src = fx.replay_src(t, HOOK_END, REW_END, SLOW_END, KEY)
    if src is not None:
        return view(scene_hook(src), 1.0 + 0.03 * ease(t / 1.5)), None
    if t < ENTER_END:          # one continuous push-in from the shin into the skin
        u = (t - SLOW_END) / (ENTER_END - SLOW_END)
        outside = view(scene_hook(1.2), 1.0 + 7.0 * ease(min(1, u / 0.62)) ** 1.6, BRUISE_PT)
        if u < 0.5:
            return outside, None
        inside = view(scene_inside(t), 1.6 - 0.6 * ease((u - 0.5) / 0.5), (90, 180))
        k = ease((u - 0.5) / 0.2)
        return Image.blend(outside, inside, k), None
    if t < PAY:
        st = max(i for i, s in enumerate(ST) if t >= s)
        return view(scene_inside(t), 1.0 + 0.04 * ease((t - ST[st]) / 4)), st
    if t < SAVE:               # payoff: pull back out to the hook's exact framing
        u = clamp01((t - PAY) / 1.6)
        ins = view(scene_inside(t), 1.0 + 0.6 * ease(u / 0.5), (90, 180))
        fade = clamp01((t - PAY - 2.2) / 2.2)        # last yellow fades to plain skin
        healed = room(-2.0, (YELLOW, 0.75 * (1 - fade)), None)
        out = view(healed, 1.0 + 7.0 * (1 - ease((u - 0.3) / 0.7)) ** 1.6, BRUISE_PT)
        if u < 0.3:
            return ins, None
        return Image.blend(ins, out, ease((u - 0.3) / 0.25)), None
    if t < LOOP:
        return Image.new("RGB", (FW, FH), CREAM), None   # stage map is drawn in overlay
    u = clamp01((t - LOOP) / (DUR - LOOP))         # loop: leg swings back toward the table
    ang = 4.0 - 6.0 * ease(u)
    return view(room(ang, None, "neutral"), 1.0), None

# ---------------- overlays ----------------
def overlay(fr, t, st):
    d = ImageDraw.Draw(fr)
    if COVER:          # cover stills: art only (cover.py adds the title)
        return fr
    # stage tags + callouts: ONE label at a time  # <<< EPISODE
    if SLOW_END + 1.1 <= t < ENTER_END:
        fx.callout(d, t, SLOW_END + 1.1, "BROKEN CAPILLARY", (540, 980), (600, 700), SILK, 50)
    if st == 0:
        fx.time_tag(d, t, ST[0], "DAYS 1-5", SILK, "BLUE > PURPLE")
        fx.callout(d, t, ST[0] + 0.5, "HEMOGLOBIN", (600, 1120), (700, 820), SILK)
    elif st == 1:
        fx.time_tag(d, t, ST[1], "ABOUT DAY 6", SILK, "GREEN")
        if t < T_GREEN:
            fx.callout(d, t, ST[1] + 0.6, "IMMUNE CELLS", (380, 1060), (560, 760), SILK)
        else:
            fx.callout(d, t, T_GREEN, "BILIVERDIN", (600, 1120), (700, 820), SILK)
    elif st == 2:
        fx.time_tag(d, t, ST[2], "DAY 7+", SILK, "YELLOW")
        fx.callout(d, t, ST[2] + 0.5, "BILIRUBIN", (600, 1100), (700, 820), SILK)
    if PAY + 1.0 <= t < SAVE:
        fx.time_tag(d, t, PAY + 1.0, "2-3 WEEKS", SILK, "GONE")
        if t >= PAY + 2.4:
            fx.callout(d, t, PAY + 2.4, "HEALED", (560, 920), (700, 700), SILK, 60, MINT)
    if SAVE <= t < LOOP:
        fx.stage_map(fr, d, t, SAVE, "BRUISE COLOR GUIDE", [
            ([BLUE, PURP], "DAYS 1-5", "HEMOGLOBIN"),
            ([GREEN], "ABOUT DAY 6", "BILIVERDIN"),
            ([YELLOW], "DAY 7+", "BILIRUBIN"),
        ], SILK, footer="GONE IN ABOUT 2-3 WEEKS")
    if not COVER and not (SAVE <= t < LOOP):
        fx.progress_bar(d, t, DUR)
    if not COVER:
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
