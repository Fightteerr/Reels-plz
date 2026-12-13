"""Pixel Science pre-publish QA.  Usage: python3 qa.py <video.mp4> [cover.jpg]
Writes qa_sheet.png (12 frames, first one at 0.1 s) next to the video and prints PASS/WARN lines.
Read qa_sheet.png before publishing. WARN = fix it if you can in this run; it never blocks by itself."""
import json, os, re, subprocess, sys
from PIL import Image, ImageDraw

v = sys.argv[1]; cov = sys.argv[2] if len(sys.argv) > 2 else None
out = os.path.join(os.path.dirname(os.path.abspath(v)), "qa_sheet.png")
dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", v]))
ts = [0.1] + [dur * (i + 0.5) / 11 for i in range(11)]
sheet = Image.new("RGB", (270 * 6, 480 * 2), (30, 30, 30))
dd = ImageDraw.Draw(sheet)
for i, t in enumerate(ts):
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", v, "-frames:v", "1",
                                   "-vf", "scale=270:480", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"])
    sheet.paste(Image.frombytes("RGB", (270, 480), raw), ((i % 6) * 270, (i // 6) * 480))
    dd.text(((i % 6) * 270 + 4, (i // 6) * 480 + 4), f"{t:.1f}s", fill=(255, 80, 80))
sheet.save(out)
r = subprocess.run(["ffmpeg", "-nostats", "-i", v, "-af", "ebur128=peak=true", "-f", "null", "-"],
                   capture_output=True, text=True).stderr
s = r[r.rindex("Summary"):] if "Summary" in r else ""
I = float(re.search(r"I:\s+(-?[\d.]+)", s).group(1)) if s else -99
P = float(re.search(r"Peak:\s+(-?[\d.]+)", s).group(1)) if s else 99
def say(ok, msg): print(("PASS " if ok else "WARN ") + msg)
say(22 <= dur <= 30, f"duration {dur:.1f}s (target 24-28 s)")
say(-15.5 <= I <= -12.5, f"loudness {I:.1f} LUFS (target about -14)")
say(P <= -1.0, f"true peak {P:.1f} dBTP (target <= -1)")
if cov:
    c = Image.open(cov)
    say(c.size == (1080, 1920) and c.mode == "RGB", f"cover {c.size} {c.mode}")
print("contact sheet:", out)
