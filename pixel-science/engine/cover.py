"""Pixel Science cover composer (grid-safe).
Usage: python3 cover.py <still.png> <out.jpg> "<SMALL TOP LINE>" "<BIG HOOK LINE>" [EPNN]
  still.png = a hook-moment frame rendered with COVER=1 (python3 render.py x <hook-time>).
Why: Instagram's profile grid shows only the centre 3:4 (y 240-1680 of 1080x1920). Old covers put the title at
y~110-300, so it was cut off in the grid, and the art was small. This keeps EVERYTHING inside the 3:4 zone:
badge + 2-line big title on top, the hook art (cropped from the still, title area removed, scaled up) below."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

src, out, top, big = sys.argv[1:5]
ep = sys.argv[5] if len(sys.argv) > 5 else ""
HERE = os.path.dirname(os.path.abspath(__file__))
SILK = os.path.join(HERE, "Silkscreen-Regular.ttf")
NAVY, K, WHITE, YEL, MINT = (11, 16, 38), (5, 7, 15), (244, 244, 248), (255, 217, 61), (95, 242, 200)
FW, FH = 1080, 1920
SAFE0, SAFE1 = 240, 1680

im = Image.open(src).convert("RGB").resize((FW, FH), Image.NEAREST)
a = np.asarray(im).astype(int)
# background = the still itself, darkened (keeps the episode's own colour mood)
base = np.median(np.concatenate([a[400:1600, :12], a[400:1600, -12:]]).reshape(-1, 3), axis=0)
# keep the backdrop dark whatever the still's edges hold (EP09's grass made it bright green)
base = np.minimum(base * 0.35 + np.array(NAVY) * 0.65, 60)
yy, xx = np.mgrid[0:FH, 0:FW]
glow = np.clip(1 - np.sqrt(((xx - FW / 2) / 700) ** 2 + ((yy - 1150) / 900) ** 2), 0, 1)[..., None]
bg = Image.fromarray(np.clip(base * (1.0 + 0.35 * glow), 0, 255).astype(np.uint8))
# art band: everything below the old title zone; find the bbox of non-background pixels
y0b, y1b = 370, 1760
band = a[y0b:y1b]
ref = np.median(band.reshape(-1, 3), axis=0)
diff = np.abs(band - ref).sum(axis=2) > 60
rows = np.where(diff.sum(axis=1) > 6)[0]; cols = np.where(diff.sum(axis=0) > 6)[0]
if len(rows) and len(cols):
    bx0, bx1 = max(0, cols[0] - 24), min(FW, cols[-1] + 24)
    by0, by1 = y0b + max(0, rows[0] - 24), y0b + min(y1b - y0b, rows[-1] + 24)
else:
    bx0, by0, bx1, by1 = 0, y0b, FW, y1b
art = im.crop((bx0, by0, bx1, by1))
# fit art into the box under the title, inside the grid-safe zone
BOX_T, BOX_B = 650, SAFE1 - 50
k = min(1040 / art.width, (BOX_B - BOX_T) / art.height, 1.6)
art = art.resize((max(1, int(art.width * k)), max(1, int(art.height * k))), Image.NEAREST)
cv = bg.copy()
cv.paste(art, ((FW - art.width) // 2, BOX_T + (BOX_B - BOX_T - art.height) // 2))
d = ImageDraw.Draw(cv)

def fit(txt, maxw, size):
    while size > 30 and d.textlength(txt, font=ImageFont.truetype(SILK, size)) > maxw:
        size -= 4
    return ImageFont.truetype(SILK, size)

def line(y, txt, col, size, stroke):
    f = fit(txt, 1010, size)
    w = d.textlength(txt, font=f)
    d.text(((FW - w) / 2, y), txt, font=f, fill=col, stroke_width=stroke, stroke_fill=K)
    return y + f.size * 1.18

# top dark plate so the title always reads
y = SAFE0 + 30
badge = "PIXEL SCIENCE" + (f"  {ep}" if ep else "")
y = line(y, badge, MINT, 44, 6) + 10
y = line(y, top.upper(), WHITE, 92, 10)
line(y, big.upper(), YEL, 132, 12)
cv.save(out, "JPEG", quality=92)
print("cover ->", out)
