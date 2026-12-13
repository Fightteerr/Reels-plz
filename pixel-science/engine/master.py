"""Audio mastering for Pixel Science.
Usage: python3 master.py in.m4a out.m4a
Brings the mix to about -14 LUFS integrated (Reels/Shorts/TikTok level; old episodes were ~-18 and clipped at +0.2 dBTP)
with true peak under about -1.5 dBTP: high-pass 70 Hz, soften harsh square-wave top end, gain, 15 kHz low-pass, limiter.
If anything fails it copies the input unchanged, so it can never break a build."""
import re, shutil, subprocess, sys

src, dst = sys.argv[1], sys.argv[2]
PRE = "highpass=f=70,treble=g=-2:f=7000"

def integrated(path, af):
    r = subprocess.run(["ffmpeg", "-nostats", "-i", path, "-af", af + ",ebur128", "-f", "null", "-"],
                       capture_output=True, text=True, check=True).stderr
    return float(re.search(r"I:\s+(-?[\d.]+) LUFS", r[r.rindex("Summary"):]).group(1))

try:
    i0 = integrated(src, PRE)
    gain = max(-6.0, min(12.0, -14.0 - i0 + 0.4))   # +0.4 dB: the limiter eats a little loudness
    af = PRE + f",volume={gain:.2f}dB,lowpass=f=15000,alimiter=limit=0.79:attack=1:level=false"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-af", af, "-ar", "48000", "-c:a", "aac", "-b:a", "192k", dst],
                   check=True)
    print(f"mastered: {i0:.1f} LUFS -> {integrated(dst, 'anull'):.1f} LUFS (gain {gain:+.1f} dB)")
except Exception as e:
    print("master.py failed, using unmastered mix:", e)
    shutil.copy(src, dst)
