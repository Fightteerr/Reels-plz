# Pixel Science EP27 - "Why Egg White Turns White When Cooked", engine E (TRANSFORM). Built from templates/v2.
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
# episode colours  # <<< EPISODE (EP27 egg white)
PAN = (70, 76, 96); PAN2 = (46, 50, 66); STOVE = (90, 94, 110); GLINT = (230, 248, 255)
YOLK = (255, 190, 40); SHELL = (240, 226, 200); OILSPIT = (255, 236, 150)
FLAME_B = (80, 140, 255); FLAME_O = (255, 150, 60); RED2 = (230, 70, 60)
LIQ = (196, 232, 238); WHITE2 = (248, 248, 244); WATERC = (60, 150, 230); SUN = (255, 200, 40); PURPC = (170, 110, 230)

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
# EP27 egg white: <= 35 words, one sentence per stage, nothing over 0-3 s.
DUR = 26.0
VO = [  # id, start, subtitle words, keyword set
    ("N1", 5.30, "Raw egg white: water and coiled proteins.", {"water", "coiled"}),
    ("N2", 9.30, "Around sixty degrees, heat uncoils them.", {"sixty", "uncoils"}),
    ("N3", 13.30, "They tangle into a mesh that traps water.", {"tangle", "mesh"}),
    ("N4", 18.30, "Light can't pass through, so it looks white.", {"Light", "white."}),
    ("N5", 22.20, "Save the doneness guide.", {"Save", "guide."}),
]
DURS = json.load(open("vo/durs.json"))
SPOKEN_LEN = {}
WORDS = []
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
def kitchen_bg():
    img = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(img)
    for y in range(0, 250, 8):
        for x in range((y // 8) % 2 * 4, W, 8):
            d.point((x, y), fill=CREAM2)
    d.rectangle([128, 30, 170, 84], fill=SKY, outline=K)          # window
    d.line([(149, 30), (149, 84)], fill=K); d.line([(128, 57), (170, 57)], fill=K)
    d.rectangle([0, 254, W, 262], fill=STOVE, outline=K)          # stove top
    d.rectangle([0, 262, W, H], fill=WOOD)                         # counter front
    for x in range(0, W, 30):
        d.line([(x, 262), (x, H)], fill=WOOD2)
    return img
KITCHEN = kitchen_bg()

BLOB = [(0, 0, 1.0, 1.0), (-14, 2, 0.7, 0.8), (16, -2, 0.65, 0.9), (4, 5, 0.8, 0.7)]
def draw_egg(d, cx, cy, spread, cook, yolk=True):
    """Fried egg in the pan. spread 0..1 size, cook 0..1 (clear -> white, edges first)."""
    if spread <= 0:
        return
    clear = mix(PAN, WHITE, 0.30)
    rx, ry = 44 * spread, 15 * spread
    for ring, (sc, ck) in enumerate(((1.0, clamp01(cook * 1.6)), (0.62, clamp01(cook * 1.25 - 0.1)), (0.35, clamp01(cook * 1.1 - 0.15)))):
        col = mix(clear, WHITE, ck)
        for (ox, oy, fx_, fy) in BLOB:
            ex, ey = rx * fx_ * sc, ry * fy * sc
            d.ellipse([cx + ox * spread - ex, cy + oy * spread * 0.5 - ey, cx + ox * spread + ex, cy + oy * spread * 0.5 + ey],
                      fill=col, outline=(mix(GLINT, K, 0.3) if ring == 0 else None))
    if cook < 0.5:   # wet glints = still clear
        a = 1 - cook * 2
        d.line([(cx - rx * 0.6, cy - ry * 0.4), (cx - rx * 0.3, cy - ry * 0.6)], fill=mix(clear, GLINT, a), width=2)
        d.point((cx + rx * 0.5, cy + ry * 0.2), fill=mix(clear, GLINT, a))
    if yolk:
        d.ellipse([cx - 10, cy - 9, cx + 10, cy + 4], fill=YOLK, outline=K)
        d.rectangle([cx - 5, cy - 6, cx - 2, cy - 4], fill=(255, 245, 190))

def pan_scene(src, spread, cook, john=None, falling=None, steam=0.0, sizzle=0.0):
    img = KITCHEN.copy()
    d = ImageDraw.Draw(img)
    # flames under the pan
    for i, x in enumerate(range(40, 140, 12)):
        h = 4 + int(3 * (math.sin(src * 22 + i * 1.7) + 1))
        d.polygon([(x, 254), (x + 4, 254 - h), (x + 8, 254)], fill=FLAME_B if i % 2 else FLAME_O)
    # pan body + rim + handle
    d.rectangle([150, 214, 178, 222], fill=(60, 50, 44), outline=K)
    d.polygon([(18, 214), (152, 214), (144, 248), (26, 248)], fill=PAN2, outline=K)
    d.ellipse([14, 192, 156, 236], fill=PAN2, outline=K)
    d.ellipse([20, 196, 150, 232], fill=PAN, outline=K)
    draw_egg(d, 85, 214, spread, cook)
    if sizzle > 0:   # oil spits
        for k in range(10):
            a = k * 0.63 + src * 3
            r = 30 + 30 * ((src * 4 + k * 0.37) % 1)
            x = 85 + math.cos(a) * r * 1.3; y = 210 - abs(math.sin(a)) * r * 0.9
            if random_ok(k, src):
                d.rectangle([x, y, x + 1, y + 1], fill=OILSPIT)
    if steam > 0:
        for k in range(4):
            x0 = 55 + k * 20; ph = (src * 0.8 + k * 0.27) % 1
            for j in range(6):
                y = 196 - ph * 60 - j * 6
                x = x0 + 3 * math.sin(y * 0.15 + k)
                d.point((x, y), fill=mix(CREAM, WHITE, steam))
                d.point((x + 1, y), fill=mix(CREAM, WHITE, steam))
    if falling is not None:   # the egg drop falling from the shell
        fy, shell_open = falling
        sx = 85
        d.polygon([(sx - 6 - shell_open * 10, 96), (sx - 18 - shell_open * 10, 104), (sx - 14 - shell_open * 10, 116), (sx - 2 - shell_open * 10, 112)], fill=SHELL, outline=K)
        d.polygon([(sx + 6 + shell_open * 10, 96), (sx + 18 + shell_open * 10, 104), (sx + 14 + shell_open * 10, 116), (sx + 2 + shell_open * 10, 112)], fill=SHELL, outline=K)
        if fy is not None:
            clear = mix(PAN, WHITE, 0.30)
            d.ellipse([sx - 9, fy - 14, sx + 9, fy + 6], fill=mix(CREAM, GLINT, 0.5), outline=mix(GLINT, K, 0.3))
            d.ellipse([sx - 7, fy - 6, sx + 7, fy + 6], fill=YOLK, outline=K)
            d.line([(sx - 5, fy - 12), (sx - 5, fy - 30)], fill=mix(CREAM, GLINT, 0.6), width=3)
    if john:
        draw_john(d, 16, 276, 2, john)
    return img

def random_ok(k, s):
    return (int(s * 30) + k * 7) % 3 != 0

def scene_hook(src):
    """Hook: an egg already dropping into a hot pan at frame 0; SPLAT + sizzle at T_HIT."""
    if src < T_HIT:
        u = (src + 0.6) / (T_HIT + 0.6)              # also works for negative src (loop)
        fy = 120 + (208 - 120) * clamp01(u) ** 1.6
        return pan_scene(src, 0.0, 0.0, "neutral", (fy, clamp01(u * 1.5)))
    k = src - T_HIT
    spread = 0.25 + 0.75 * ease(k / 0.25)
    img = pan_scene(src, spread, 0.04 * clamp01(k / 1.0), "surprised", (None, 1.0), sizzle=1.0)
    if k < 0.3:   # splat lines
        d = ImageDraw.Draw(img); r = int(20 + 40 * k / 0.3)
        for a in range(200, 341, 28):
            x1 = 85 + r * 1.2 * math.cos(math.radians(a)); y1 = 212 + r * 0.6 * math.sin(math.radians(a))
            d.line([(85 + 0.5 * (x1 - 85), 212 + 0.5 * (y1 - 212)), (x1, y1)], fill=YEL if a % 56 else WHITE, width=2)
    return img

# ---- inside the egg white (molecule view) ----
RNG = np.random.default_rng(27)
WATER = [(RNG.uniform(0, W), RNG.uniform(20, 270), RNG.uniform(0, 6.28)) for _ in range(70)]
PROT = [(50, 80), (128, 72), (88, 150), (40, 210), (136, 200)]
PCOL = [CORAL, MINT, YEL, PURPC, CYAN]
NP = 28
MESH = [((-10, 60), (190, 230)), ((-10, 200), (190, 40)), ((20, -10), (110, 290)), ((170, -10), (60, 290)), ((-10, 130), (190, 140))]

def protein_pts(i, t):
    cx, cy = PROT[i]
    ang0 = i * 1.3
    u1 = ease((t - ST[1] - 0.3) / 2.4)     # uncoil
    u2 = ease((t - ST[2] - 0.2) / 2.6)     # tangle into mesh
    pts = []
    (mx0, my0), (mx1, my1) = MESH[i]
    for j in range(NP):
        s = j / (NP - 1)
        a = ang0 + s * 6.28 * 2.6
        r = 3 + 9 * s
        coil = (cx + r * math.cos(a), cy + r * math.sin(a) * 0.9)
        dx, dy = math.cos(ang0), math.sin(ang0)
        L = (s - 0.5) * 80
        wav = 5 * math.sin(s * 14 + t * 3)
        line = (cx + dx * L - dy * wav, cy + dy * L + dx * wav)
        mesh = (mx0 + (mx1 - mx0) * s + 2 * math.sin(s * 20 + i), my0 + (my1 - my0) * s + 2 * math.cos(s * 17 + i))
        x = coil[0] + (line[0] - coil[0]) * u1; y = coil[1] + (line[1] - coil[1]) * u1
        x = x + (mesh[0] - x) * u2; y = y + (mesh[1] - y) * u2
        bob = 1.5 * math.sin(t * 2.5 + i) * (1 - u2)
        pts.append((x, y + bob))
    return pts

def cloud(t):
    """0 = clear liquid, 1 = opaque white."""
    return 0.45 * ease((t - ST[1] - 1.0) / 3.0) + 0.55 * ease((t - ST[2] - 0.8) / 3.0)

def scene_inside(t):
    c = cloud(t)
    img = Image.new("RGB", (W, H), mix(LIQ, WHITE2, c))
    d = ImageDraw.Draw(img)
    # hot pan bottom across the bottom + rising heat
    d.rectangle([0, 278, W, H], fill=PAN, outline=K)
    heat = clamp01((t - ST[1]) / 0.8)
    if heat > 0:
        for k in range(6):
            x0 = 15 + k * 30; ph = (t * 1.2 + k * 0.3) % 1
            for j in range(5):
                y = 274 - ph * 50 - j * 5
                d.point((x0 + 3 * math.sin(y * 0.2), y), fill=mix(FLAME_O, RED2, heat * 0.5))
    trap = ease((t - ST[2] - 0.6) / 2.4)
    for (x, y, p) in WATER:
        xx = (x + t * 8 * (1 - trap)) % W + math.sin(t * 3 + p) * (1 + 1 * trap)
        yy = y + math.cos(t * 2 + p) * 2
        d.rectangle([xx, yy, xx + 1, yy + 1], fill=WATERC)
    for i in range(len(PROT)):
        pts = protein_pts(i, t)
        d.line(pts, fill=K, width=4)
        d.line(pts, fill=PCOL[i], width=2)
    if trap > 0.3:   # bonds where strands cross
        for (bx, by) in ((88, 136), (60, 104), (116, 104), (92, 196), (70, 166), (110, 168)):
            d.rectangle([bx - 2, by - 2, bx + 2, by + 2], fill=YEL, outline=K)
    # light rays: pass straight through (raw) / bounce around (set)
    for k in range(3):
        ph = (t * 0.9 + k / 3) % 1
        x0, y0 = -10 + k * 16, 10
        x1, y1 = x0 + 200, y0 + 260
        if c < 0.55:
            for j in range(3):
                s = (ph + j * 0.05) % 1
                px, py = x0 + (x1 - x0) * s, y0 + (y1 - y0) * s
                d.rectangle([px - 1, py - 1, px + 1, py + 1], fill=mix(SUN, WHITE2, c))
        else:
            s = min(ph, 0.38)
            px, py = x0 + (x1 - x0) * s, y0 + (y1 - y0) * s
            d.rectangle([px - 1, py - 1, px + 1, py + 1], fill=SUN)
            if ph > 0.38:
                q = (ph - 0.38) * 60
                for a in (200, 280, 340):
                    d.rectangle([px + q * math.cos(math.radians(a + k * 20)) - 1, py + q * math.sin(math.radians(a + k * 20)) - 1,
                                 px + q * math.cos(math.radians(a + k * 20)) + 1, py + q * math.sin(math.radians(a + k * 20)) + 1], fill=SUN)
    return img

# ---------------- camera ----------------
def view(img, z=1.0, c=(90, 160)):
    if z <= 1.0001:
        return img.resize((FW, FH), Image.NEAREST)
    w, h = W / z, H / z
    x0 = min(max(c[0] - w / 2, 0), W - w); y0 = min(max(c[1] - h / 2, 0), H - h)
    return img.resize((FW, FH), Image.NEAREST, box=(x0, y0, x0 + w, y0 + h))

EDGE = (112, 218)
HZ = 1.35   # kitchen viewed a bit closer so the pan fills more of the frame
HC = (88, 200)
def frame_img(t):
    src = fx.replay_src(t, HOOK_END, REW_END, SLOW_END, KEY)
    if src is not None:
        return view(scene_hook(src), HZ + 0.04 * ease(t / 1.5), HC), None
    if t < ENTER_END:
        u = (t - SLOW_END) / (ENTER_END - SLOW_END)
        outside = view(scene_hook(1.5 + (t - SLOW_END) * 0.3), HZ + 7.0 * ease(min(1, u / 0.62)) ** 1.6, EDGE)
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
        cook = 0.25 + 0.75 * ease((t - PAY - 0.8) / 2.2)
        out_img = pan_scene(t, 1.0, cook, None, steam=clamp01((t - PAY - 1.5) / 1.0))
        cu = ease((u - 0.3) / 0.7)
        cc = (EDGE[0] + (HC[0] - EDGE[0]) * cu, EDGE[1] + (HC[1] - EDGE[1]) * cu)
        out = view(out_img, HZ + 7.0 * (1 - cu) ** 1.6, cc)
        if u < 0.3:
            return ins, None
        return Image.blend(ins, out, ease((u - 0.3) / 0.25)), None
    if t < LOOP:
        return Image.new("RGB", (FW, FH), CREAM), None
    # loop: the egg drop comes back from above, landing on frame 0
    return view(scene_hook((t - DUR) * 0.45), HZ, HC), None

# ---------------- overlays ----------------
def overlay(fr, t, st):
    d = ImageDraw.Draw(fr)
    if COVER:
        return fr
    if T_HIT <= t < HOOK_END:   # hook word (default since EP23)
        k = ease((t - T_HIT) / 0.12)
        for i, txt in enumerate(("CLEAR TO", "WHITE?!")):
            f = font(SILK, 112); w = d.textlength(txt, font=f)
            y = 300 + i * 130 - int(40 * (1 - k))
            d.text(((FW - w) / 2, y), txt, font=f, fill=YEL, stroke_width=10, stroke_fill=K)
    if st == 0:
        fx.time_tag(d, t, ST[0], "RAW", SILK, "MOSTLY WATER")
        fx.callout(d, t, ST[0] + 0.6, "COILED PROTEIN", (540, 900), (120, 1220), SILK, 56, MINT)
    elif st == 1:
        fx.time_tag(d, t, ST[1], "ABOUT 60 C", SILK, "GOING CLOUDY")
        fx.callout(d, t, ST[1] + 0.8, "UNCOILED", (560, 900), (140, 1220), SILK, 60, CORAL)
    elif st == 2:
        fx.time_tag(d, t, ST[2], "ABOUT 65 C", SILK, "SET")
        fx.callout(d, t, ST[2] + 0.8, "PROTEIN MESH", (528, 816), (120, 1220), SILK, 60, YEL)
    if PAY + 1.2 <= t < SAVE:
        fx.time_tag(d, t, PAY + 1.2, "MESH = WHITE", SILK, "LIGHT CAN'T PASS")
    if SAVE <= t < LOOP:
        fx.stage_map(fr, d, t, SAVE, "EGG WHITE GUIDE", [
            ([LIQ], "RAW", "CLEAR"),
            ([mix(LIQ, WHITE2, 0.5)], "ABOUT 60 C", "CLOUDY"),
            ([WHITE2], "ABOUT 65 C", "SET WHITE"),
        ], SILK, footer="CLEAR? NOT DONE YET")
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
