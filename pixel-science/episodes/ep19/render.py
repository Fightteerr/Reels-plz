# Pixel Science v2 EP01 - How a Bruise Changes Color.  Code-rendered 16-bit style, no narration.
# Usage: python3 render.py out.mp4            -> full video (no audio)
#        python3 render.py x 0.3 5 12          -> stills still_<t>.png only
import math, os, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import john as J

W, H, S = 180, 320, 6
FW, FH = W * S, H * S
FPS, DUR = 30, 30.0
SILK = os.path.join(HERE, "Silkscreen-Regular.ttf")
K = (5, 7, 15)
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
YY, XX = np.mgrid[0:H, 0:W]
BAY = BAYER[YY % 4, XX % 4]

def ease(t):
    t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t
def mixc(a, b, t):
    t = max(0.0, min(1.0, t)); return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
def seg(t, a, b): return max(0.0, min(1.0, (t - a) / (b - a)))

# ---------------- palette ----------------
WALL = (247, 236, 214); WALL2 = (236, 222, 196)
FLOOR = (206, 204, 212); FLOOR2 = (186, 184, 196); BASEB = (252, 248, 238)
OAK = (216, 170, 108); OAKL = (236, 196, 136); OAKD = (164, 116, 68)
SKIN = (244, 198, 158); SKIND = (218, 160, 120); SKINO = (120, 70, 50)
NAVYS = (40, 52, 96); NAVYL = (70, 86, 140)
SHOEW = (242, 242, 246); SOLE = (176, 176, 190)
EPI = (252, 214, 186); DERM = (242, 170, 166); DERMD = (222, 140, 140); FAT = (252, 234, 180); FATL = (226, 200, 140)
CAPW = (150, 28, 44); CAPI = (206, 70, 80)
RED = (214, 40, 52); BLUE = (58, 92, 206); PURP = (124, 48, 156); GREEN = (86, 176, 70); YELLOW = (238, 206, 54)
MAC = (250, 250, 252); MACO = (120, 120, 150); MACN = (96, 82, 130)
WHITE = (255, 255, 255)

def stage_col(t):
    if t < 5.5: return RED
    if t < 7.0: return mixc(RED, BLUE, seg(t, 5.5, 7.0))
    if t < 9.5: return mixc(BLUE, PURP, seg(t, 7.0, 9.5))
    if t < 12.0: return PURP
    if t < 14.5: return mixc(PURP, GREEN, seg(t, 12.0, 14.5))
    if t < 15.2: return GREEN
    if t < 17.5: return mixc(GREEN, YELLOW, seg(t, 15.2, 17.5))
    return YELLOW

def dither_paint(arr, mask, col, amount):
    """paint col onto arr where mask & bayer<amount (retro dither blend)."""
    m = mask & (BAY < amount)
    arr[m] = col

# ---------------- static backgrounds ----------------
def make_room():
    a = np.zeros((H, W, 3), np.uint8); a[:] = WALL
    g = (YY / 260.0) * 0.5
    a[(BAY < g) & (YY < 258) & ((YY + XX) % 2 == 0)] = WALL2
    a[258:263] = BASEB; a[262] = (200, 190, 170)
    a[263:] = FLOOR
    for y in range(270, H, 12): a[y, :] = FLOOR2
    im = Image.fromarray(a); d = ImageDraw.Draw(im)
    # picture frame (bg element 1)
    d.rectangle([12, 48, 50, 78], fill=OAKD, outline=K)
    d.rectangle([16, 52, 46, 74], fill=(120, 214, 240))
    d.polygon([(16, 74), (26, 62), (34, 68), (46, 58), (46, 74)], fill=(110, 190, 90))
    # potted plant (bg element 2)
    d.polygon([(146, 236), (166, 236), (162, 260), (150, 260)], fill=(214, 112, 70), outline=K)
    for (x, y, w) in [(150, 214, 4), (158, 206, 4), (144, 222, 4), (164, 218, 4), (154, 222, 4)]:
        d.ellipse([x - w, y - w * 2, x + w, y + w * 2], fill=(90, 168, 80), outline=(40, 90, 50))
    return im
ROOM = make_room()

def draw_table(d):
    d.rectangle([-2, 144, 80, 156], fill=OAK, outline=K)
    d.rectangle([0, 145, 79, 147], fill=OAKL)
    d.line([(0, 155), (79, 155)], fill=OAKD)
    for x0 in (8, 48):
        d.rectangle([x0, 157, x0 + 7, 260], fill=OAKD, outline=K)
        d.line([(x0 + 2, 158), (x0 + 2, 259)], fill=OAK)

FRONT = [(78, 30), (77, 60), (78, 100), (79, 125), (80, 150), (82, 180), (85, 212), (88, 232)]
BACK = [(120, 30), (124, 55), (127, 80), (125, 110), (118, 150), (110, 190), (106, 215), (106, 232)]
def front_x(y, dx=0):
    for (x0, y0), (x1, y1) in zip(FRONT, FRONT[1:]):
        if y0 <= y <= y1: return dx + x0 + (x1 - x0) * (y - y0) / (y1 - y0)
    return dx + FRONT[-1][0]
BRUISE_Y = 151

def draw_leg(img, dx, bcol=None, balpha=0.0, rewind=False):
    d = ImageDraw.Draw(img)
    poly = [(x + dx, y) for x, y in FRONT] + [(x + dx, y) for x, y in BACK[::-1]]
    d.polygon(poly, fill=SKIN)
    # dithered shading on the calf side
    sh = Image.new("L", (W, H), 0); ds = ImageDraw.Draw(sh)
    ds.polygon([(x + dx - 9, y) for x, y in BACK] + [(x + dx, y) for x, y in BACK[::-1]], fill=255)
    lm = Image.new("L", (W, H), 0); ImageDraw.Draw(lm).polygon(poly, fill=255)
    a = np.array(img); m = (np.array(sh) > 0) & (np.array(lm) > 0) & (BAY < 0.55)
    a[m] = SKIND
    # shin highlight
    hm = np.zeros((H, W), bool)
    for y in range(50, 210):
        x = int(front_x(y, dx)) + 3
        hm[y, x:x + 2] = True
    a[hm & (BAY < 0.5)] = (252, 218, 186)
    if bcol is not None and balpha > 0:
        cx = front_x(BRUISE_Y, dx) + 5
        bm = (((XX - cx) / 7.0) ** 2 + ((YY - BRUISE_Y) / 10.0) ** 2 < 1.0) & (np.array(lm) > 0)
        core = (((XX - cx) / 4.5) ** 2 + ((YY - BRUISE_Y) / 6.5) ** 2 < 1.0) & bm
        a[bm & (BAY < balpha * 0.75)] = bcol
        a[core & (BAY < balpha)] = bcol
    img.paste(Image.fromarray(a))
    d = ImageDraw.Draw(img)
    d.line(poly + [poly[0]], fill=SKINO)
    # shorts with rolled cuff
    d.polygon([(70 + dx, 0), (132 + dx, 0), (133 + dx, 40), (71 + dx, 40)], fill=NAVYS, outline=K)
    d.rectangle([70 + dx, 32, 133 + dx, 41], fill=NAVYL, outline=K)
    d.line([(100 + dx, 0), (100 + dx, 31)], fill=K)
    # sneaker, toes to the left
    sh = [(106, 226), (113, 232), (115, 250), (113, 261), (62, 261), (60, 255), (64, 247), (74, 241), (88, 233), (90, 226)]
    sh = [(x + dx, y) for x, y in sh]
    d.polygon(sh, fill=SHOEW, outline=K)
    d.rectangle([61 + dx, 256, 114 + dx, 261], fill=SOLE, outline=K)
    for i in range(3):
        d.line([(84 + dx + i * 5, 235 - i), (88 + dx + i * 5, 239 - i)], fill=(90, 100, 140))
    d.line([(90 + dx, 226), (106 + dx, 226)], fill=K)

def leg_dx_hook(t):
    if t < 0.35: return 14 * (1 - (t / 0.35) ** 2)
    if t < 0.55: return 4 * ease((t - 0.35) / 0.2)
    return 4.0

def draw_starburst(d, x, y, k):
    if k <= 0 or k >= 1: return
    r1, r2 = 3 + 10 * k, 8 + 14 * k
    for i in range(8):
        a = i * math.pi / 4 + 0.3
        col = (255, 236, 90) if i % 2 == 0 else WHITE
        d.line([(x + math.cos(a) * r1, y + math.sin(a) * r1), (x + math.cos(a) * r2, y + math.sin(a) * r2)], fill=col, width=2)

def draw_john_small(img, face="neutral", arm=None, jump=0, clip="hand", clip_k=0.0):
    d = ImageDraw.Draw(img)
    x0, y0 = 6, 221 - jump
    J.draw_john(d, x0, y0, 2, face=face, arm=arm)
    if clip == "hand":
        d.rectangle([34, 239 - jump, 41, 249 - jump], fill=OAKD, outline=K)
        d.rectangle([36, 241 - jump, 39, 246 - jump], fill=WHITE)
    else:  # falling / on floor
        k = ease(clip_k)
        y = lerp(239, 256, k)
        if k < 1:
            d.rectangle([34 + 4 * k, y, 41 + 4 * k, y + 10 - 6 * k], fill=OAKD, outline=K)
        else:
            d.rectangle([36, 256, 49, 260], fill=OAKD, outline=K); d.line([(38, 256), (47, 256)], fill=WHITE)

def side_view(dx, bcol=None, balpha=0.0, john=None, burst=0.0):
    img = ROOM.copy(); d = ImageDraw.Draw(img)
    draw_table(d)
    draw_leg(img, dx, bcol, balpha)
    if john: draw_john_small(img, **john)
    if burst: draw_starburst(ImageDraw.Draw(img), 80, BRUISE_Y, burst)
    return img

def hook_state(t):
    """side view at hook-time t (0..1.5)."""
    dx = leg_dx_hook(t)
    bal = ease(seg(t, 0.35, 0.6)) * 0.95
    face = "surprised" if t >= 0.38 else "neutral"
    jump = int(3 * math.sin(math.pi * seg(t, 0.40, 0.62)))
    clip = "hand" if t < 0.45 else "drop"
    return side_view(dx, (232, 96, 104), bal, dict(face=face, jump=jump, clip=clip, clip_k=seg(t, 0.45, 0.75)),
                     burst=seg(t, 0.35, 0.62))

# ---------------- cross-section ----------------
def make_cs_base():
    a = np.zeros((H, W, 3), np.uint8)
    a[:, :30] = WALL; a[:, 30:40] = EPI; a[:, 40:122] = DERM; a[:, 122:] = FAT
    a[:, 30] = SKINO; a[:, 31] = (236, 190, 160)
    a[(XX >= 32) & (XX < 40) & (YY % 6 == 0) & (BAY < 0.6)] = (240, 196, 170)
    a[:, 40] = (226, 150, 150); a[:, 121:123] = FATL
    im = Image.fromarray(a); d = ImageDraw.Draw(im)
    rng = np.random.default_rng(3)
    for _ in range(26):  # collagen fibres
        x, y = rng.integers(46, 116), rng.integers(0, H)
        pts = [(x + 3 * math.sin(i * 0.9), y + i * 2) for i in range(6)]
        d.line(pts, fill=DERMD)
    for yy in range(-10, H + 20, 22):  # fat cells
        for xx in range(126, 186, 22):
            ox = 11 if (yy // 22) % 2 else 0
            d.ellipse([xx + ox - 10, yy - 10, xx + ox + 10, yy + 10], outline=FATL)
    return im
CS_BASE = make_cs_base()

def cap_x(y, x0): return x0 + 3 * math.sin(y / 30.0)
BREAK = (150, 170)
def draw_capillary(d, x0, t, broken=False, sealed=0.0, flow=True, phase=0.0):
    for y in range(-2, H + 2):
        cx = cap_x(y, x0)
        gap = broken and BREAK[0] <= y <= BREAK[1]
        if gap and sealed < 1:
            d.line([(cx - 3, y), (cx - 3, y)], fill=CAPW)  # left wall stays, right wall torn
            if sealed > 0 and (y - BREAK[0]) / (BREAK[1] - BREAK[0]) < sealed:
                d.line([(cx + 3, y), (cx + 3, y)], fill=(226, 120, 132))
            continue
        d.line([(cx - 3, y), (cx + 3, y)], fill=CAPI)
        d.point((cx - 3, y), fill=CAPW); d.point((cx + 3, y), fill=CAPW)
    if flow:
        for i in range(14):
            y = (i * 24 + t * 30 + phase) % (H + 24) - 12
            cx = cap_x(y, x0)
            d.rectangle([cx - 1, y - 1, cx + 1, y + 1], fill=RED)
            d.point((cx - 1, y - 1), fill=(255, 140, 140))

POOL_C = (84, 165)
_rng = np.random.default_rng(11)
CELLS = []
while len(CELLS) < 46:
    x, y = _rng.uniform(-1, 1, 2)
    if x * x + y * y <= 1: CELLS.append((x, y))
EAT_ORDER = _rng.permutation(46)
MACS = [((200, 120), (112, 140)), ((200, 230), (111, 196)), ((150, 345), (86, 214)),
        ((70, 345), (62, 196)), ((200, 60), (104, 118))]

def draw_cell(d, x, y, col):
    x, y = int(round(x)), int(round(y))
    d.rectangle([x - 1, y - 2, x + 1, y + 2], fill=col); d.rectangle([x - 2, y - 1, x + 2, y + 1], fill=col)
    d.point((x - 1, y - 1), fill=mixc(col, WHITE, 0.55))
    d.point((x + 1, y + 1), fill=mixc(col, K, 0.35))

def draw_mac(d, x, y, t, i):
    r = 4.5 + 0.8 * math.sin(t * 5 + i)
    pts = [(x + (r + 1.2 * math.sin(a * 3 + t * 4 + i)) * math.cos(a), y + (r + 1.2 * math.cos(a * 2 + t * 3)) * math.sin(a))
           for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)]
    d.polygon(pts, fill=MAC, outline=MACO)
    d.rectangle([x - 1, y - 1, x + 1, y + 1], fill=MACN)

def cross_section(t):
    img = CS_BASE.copy(); d = ImageDraw.Draw(img)
    col = stage_col(t)
    broken = t >= 4.6
    sealed = seg(t, 15.0, 16.5)
    draw_capillary(d, 114, t, phase=9)
    # pool shrink / count
    shrink = lerp(1.0, 0.45, ease(seg(t, 16.0, 20.0)))
    alive = 46 - int(round(lerp(0, 34, seg(t, 12.0, 20.0))))
    # pool halo + visible skin tint (epidermis over the pool)
    grow = ease(seg(t, 5.0, 6.8))
    if grow > 0:
        a = np.array(img)
        rx, ry = 27 * shrink, 43 * shrink
        cx, cy = POOL_C[0], POOL_C[1]
        pm = ((XX - cx) / max(rx, 1)) ** 2 + ((YY - cy) / max(ry, 1)) ** 2 < 1.0
        dither_paint(a, pm, mixc(col, DERM, 0.45), 0.45 * grow)
        em = (XX >= 31) & (XX < 40) & (np.abs(YY - cy) < ry * 1.05)
        dither_paint(a, em, col, 0.70 * grow)
        a[(XX == 30) & (np.abs(YY - cy) < ry * 1.05) & (BAY < 0.5 * grow)] = mixc(col, K, 0.4)
        img.paste(Image.fromarray(a)); d = ImageDraw.Draw(img)
    draw_capillary(d, 56, t, broken=broken, sealed=sealed, flow=True)
    # spilled cells
    for i, (ux, uy) in enumerate(CELLS):
        ts = 4.6 + i * 0.045
        if t < ts: continue
        k = ease((t - ts) / 0.9)
        tx, ty = POOL_C[0] + ux * 25 * shrink, POOL_C[1] + uy * 40 * shrink
        x, y = lerp(60, tx, k), lerp(160, ty, k)
        rank = int(np.where(EAT_ORDER == i)[0][0])
        if rank >= alive: continue
        c = RED if t < 5.5 + i * 0.01 else col
        draw_cell(d, x + 0.6 * math.sin(t * 2 + i), y, c)
    # macrophages
    for i, (st, tg) in enumerate(MACS):
        if t < 10.0: continue
        k = ease(seg(t, 10.0 + i * 0.25, 11.8 + i * 0.1))
        x, y = lerp(st[0], tg[0], k), lerp(st[1], tg[1], k)
        lv = ease(seg(t, 15.5 + i * 0.3, 19.0 + i * 0.1))
        if lv > 0:
            x, y = lerp(tg[0], tg[0] + (12 if i % 2 else -6), lv), lerp(tg[1], 350, lv)
        if t >= 12.0:  # carried pigment
            pc = col
            d.rectangle([x - 6, y + 2, x - 4, y + 4], fill=pc); d.rectangle([x + 3, y - 5, x + 5, y - 3], fill=pc)
        draw_mac(d, x, y, t, i)
    return img

# ---------------- transitions ----------------
def zoom_img(img, z, anchor_src, anchor_dst):
    """nearest-neighbour zoom: src pixel anchor_src lands at anchor_dst."""
    sx = anchor_src[0] - anchor_dst[0] / z; sy = anchor_src[1] - anchor_dst[1] / z
    a = np.array(img)
    xs = np.clip((sx + np.arange(W) / z).astype(int), 0, W - 1)
    ys = np.clip((sy + np.arange(H) / z).astype(int), 0, H - 1)
    return Image.fromarray(a[ys][:, xs])

def dissolve(a_img, b_img, p):
    m = BAY < p
    a = np.array(a_img); b = np.array(b_img); a[m] = b[m]
    return Image.fromarray(a)

ANCHOR_DST = (35, 160)
def side_zoomed(img_side, dx, z):
    src = (front_x(BRUISE_Y, dx) + 1, BRUISE_Y)
    k = min(1.0, (z - 1) / 3.0)
    dst = (lerp(src[0], ANCHOR_DST[0], k), lerp(src[1], ANCHOR_DST[1], k))
    return zoom_img(img_side, z, src, dst)

def cs_zoomed(img_cs, z):
    return zoom_img(img_cs, z, ANCHOR_DST, ANCHOR_DST)

# ---------------- scene timeline ----------------
def lowres(t):
    """returns (lowres image, mode) mode in {'rewind','normal','card'}"""
    if t < 1.5: return hook_state(t), "normal"
    if t < 2.2:
        src = 1.5 - (t - 1.5) / 0.7 * 1.5
        return hook_state(max(0.0, src)), "rewind"
    if t < 3.0:
        src = 0.2 + (t - 2.2) / 0.8 * 0.3
        return hook_state(src), "slow"
    if t < 4.6:
        side = hook_state(1.5)
        z = 1 + 7 * ease(seg(t, 3.0, 4.2)) ** 1.6
        im = side_zoomed(side, 4.0, z)
        p = seg(t, 3.9, 4.45)
        if p > 0:
            cz = lerp(1.35, 1.0, ease(seg(t, 3.9, 4.6)))
            im = dissolve(im, cs_zoomed(cross_section(t), cz), p)
        return im, "normal"
    if t < 20.0: return cross_section(t), "normal"
    if t < 21.8:
        yel_alpha = 0.6
        side = side_view(4.0, YELLOW, yel_alpha, dict(face="smile", clip="hand"))
        cz = lerp(1.0, 1.35, ease(seg(t, 20.0, 20.7)))
        im = cs_zoomed(cross_section(20.0), cz)
        z = 1 + 7 * (1 - ease(seg(t, 20.3, 21.6))) ** 1.6
        p = seg(t, 20.25, 20.8)
        if p > 0: im = dissolve(im, side_zoomed(side, 4.0, z), p)
        return im, "normal"
    if t < 25.0:
        al = 0.6 * (1 - ease(seg(t, 22.0, 24.4)))
        thumb = "thumb" if t >= 22.6 else None
        return side_view(4.0, YELLOW, al, dict(face="smile", arm=thumb, clip="hand",
                                               jump=int(2 * math.sin(math.pi * seg(t, 22.6, 22.9))))), "normal"
    if t < 28.0: return None, "card"
    dx = lerp(4.0, 14.0, ease(seg(t, 28.0, 30.0)))
    return side_view(dx, None, 0, dict(face="neutral", clip="hand")), "normal"

# ---------------- full-res overlay ----------------
_fc = {}
def F(s):
    if s not in _fc: _fc[s] = ImageFont.truetype(SILK, s)
    return _fc[s]

def tlabel(d, text, x, y, size=66, t_in=None, t=None, col=WHITE):
    if t_in is not None and t - t_in < 0.12:
        size = int(size * (0.75 + 0.25 * (t - t_in) / 0.12))
    d.text((x, y), text, font=F(size), fill=col, stroke_width=7, stroke_fill=K)

def pointer(d, x0, y0, x1, y1):
    d.line([(x0, y0), (x1, y1)], fill=K, width=12)
    d.line([(x0, y0), (x1, y1)], fill=WHITE, width=5)
    d.rectangle([x1 - 9, y1 - 9, x1 + 9, y1 + 9], fill=K); d.rectangle([x1 - 5, y1 - 5, x1 + 5, y1 + 5], fill=WHITE)

def L(lx, ly): return (lx * S + S // 2, ly * S + S // 2)

TIME_LABELS = [(5.0, 10.0, "DAYS 1-5"), (10.0, 15.0, "ABOUT DAY 6"), (15.0, 20.0, "DAY 7+"), (20.0, 25.0, "2-3 WEEKS")]
def noun_labels(t):
    out = []
    if 4.4 <= t < 6.0: out.append(("BROKEN CAPILLARY", 4.4, (70, 560), L(58, 152)))
    if 6.2 <= t < 10.0: out.append(("HEMOGLOBIN", 6.2, (70, 560), L(80, 130)))
    if 10.5 <= t < 12.5:
        k = ease(seg(t, 10.0 + 0, 11.8))
        mx, my = lerp(200, 104, k), lerp(60, 118, k)
        out.append(("MACROPHAGES", 10.5, (70, 470), L(mx - 2, my - 3)))
    if 12.6 <= t < 15.0: out.append(("BILIVERDIN", 12.6, (70, 560), L(80, 134)))
    if 15.5 <= t < 20.0:
        sh = lerp(1.0, 0.45, ease(seg(t, 16.0, 20.0)))
        out.append(("BILIRUBIN", 15.5, (70, 560), L(82, POOL_C[1] - 30 * sh)))
    if 21.8 <= t < 25.0: out.append(("HEALED", 21.8, (70, 640), L(front_x(BRUISE_Y, 4.0) + 2, BRUISE_Y)))
    return out

def draw_rewind_icon(d, x, y, s=26):
    for i in range(2):
        ox = x + i * s
        d.polygon([(ox + s, y), (ox, y + s / 1.2), (ox + s, y + s * 1.66)], fill=WHITE, outline=K)

def card_frame(t):
    im = Image.new("RGB", (FW, FH), WALL); d = ImageDraw.Draw(im)
    # pixel border
    for i in range(0, FW, 24):
        d.rectangle([i, 0, i + 11, 11], fill=OAK); d.rectangle([i + 12, FH - 12, i + 23, FH - 1], fill=OAK)
    d.rectangle([60, 250, FW - 60, 1580], fill=(252, 246, 232), outline=K, width=8)
    d.rectangle([72, 262, FW - 72, 1568], outline=(70, 196, 210), width=5)
    NAV = (30, 34, 70)
    # bookmark + save
    bx, by = 840, 230
    d.polygon([(bx, by), (bx + 80, by), (bx + 80, by + 120), (bx + 40, by + 90), (bx, by + 120)], fill=(255, 205, 60), outline=K, width=4)
    d.text((110, 300), "SAVE THIS", font=F(40), fill=(70, 150, 170))
    d.text((110, 360), "BRUISE", font=F(96), fill=NAV)
    d.text((110, 470), "COLOR GUIDE", font=F(78), fill=NAV)
    rows = [((BLUE, PURP), "DAYS 1-5", "HEMOGLOBIN"), ((GREEN,), "ABOUT DAY 6", "BILIVERDIN"),
            ((YELLOW,), "DAY 7+", "BILIRUBIN"), ((SKIN,), "2-3 WEEKS", "FADED")]
    y0 = 640
    for i, (cols, tl, nm) in enumerate(rows):
        y = y0 + i * 205
        x = 120
        d.rectangle([x + 12, y + 12, x + 152, y + 152], fill=K)
        if len(cols) == 2:
            d.rectangle([x, y, x + 140, y + 140], fill=cols[0])
            d.polygon([(x + 140, y), (x + 140, y + 140), (x, y + 140)], fill=cols[1])
        else:
            d.rectangle([x, y, x + 140, y + 140], fill=cols[0])
        d.rectangle([x, y, x + 140, y + 140], outline=K, width=6)
        d.rectangle([x + 14, y + 14, x + 34, y + 34], fill=WHITE)
        d.text((x + 190, y + 4), tl, font=F(64), fill=NAV)
        d.text((x + 190, y + 82), nm, font=F(52), fill=(90, 96, 130))
        if i < 3:
            ax, ay = x + 70, y + 160
            d.polygon([(ax - 16, ay), (ax + 16, ay), (ax, ay + 30)], fill=NAV)
    d.text((120, 1480), "TIMING VARIES A LOT", font=F(36), fill=(110, 110, 140))
    return im

def frame(t):
    lr, mode = lowres(t)
    if mode == "card": return card_frame(t)
    im = lr.resize((FW, FH), Image.NEAREST)
    if mode == "rewind":
        a = np.array(im).astype(np.int16)
        g = a.mean(axis=2, keepdims=True); a = (a * 0.55 + g * 0.45 + 10)
        rng = np.random.default_rng(int(t * 100))
        for band in range(0, FH, 96):
            if rng.random() < 0.35:
                sh = int(rng.integers(-30, 30)); a[band:band + 24] = np.roll(a[band:band + 24], sh, axis=1)
        a[::12] *= 0.85
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    if mode == "rewind":
        draw_rewind_icon(d, 60, 232); tlabel(d, "REWIND", 140, 222, t_in=1.5, t=t)
    if mode == "slow":
        tlabel(d, "SLOW", 60, 222, t_in=2.2, t=t)
        d.rectangle([60, 300, 60 + int(300 * seg(t, 2.2, 3.0)), 312], fill=WHITE, outline=K, width=3)
    for a0, a1, txt in TIME_LABELS:
        if a0 <= t < a1:
            d.rectangle([52, 214, 66, 290], fill=(70, 196, 210), outline=K, width=3)
            tlabel(d, txt, 84, 222, t_in=a0, t=t)
    for txt, tin, (lx, ly), (px, py) in noun_labels(t):
        f = F(62); w = d.textlength(txt, font=f)
        pointer(d, lx + min(w, 300) * 0.5, ly + 74, px, py)
        tlabel(d, txt, lx, ly, size=62, t_in=tin, t=t)
    return im

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "video_noaudio.mp4"
    stills = [float(x) for x in sys.argv[2:]]
    if stills:
        for t in stills: frame(t).save(os.path.join(HERE, f"still_{t:g}.png"))
        sys.exit()
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{FW}x{FH}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
                          "-preset", "medium", out], stdin=subprocess.PIPE)
    n = int(DUR * FPS)
    for i in range(n):
        p.stdin.write(frame(i / FPS).tobytes())
        if i % 150 == 0: print("frame", i, "/", n, flush=True)
    p.stdin.close(); p.wait(); print("done", out)
