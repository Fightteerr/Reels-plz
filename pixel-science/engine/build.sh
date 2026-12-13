#!/bin/bash
# Usage: bash build.sh <episode_dir> <output_basename>
# episode_dir must contain: lines.txt (ID|sentence per line) and render.py (episode-specific copy of engine/render.py)
set -e
EP=$(realpath "$1"); OUT=${2:-video}
ENG=$(dirname $(realpath "$0"))
VOICE=/home/claude/voice/en_US-ryan-high.onnx
if [ ! -f $VOICE ]; then
  mkdir -p /home/claude/voice
  pip install --break-system-packages -q piper-tts
  curl -sSL -o $VOICE https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/ryan/high/en_US-ryan-high.onnx
  curl -sSL -o $VOICE.json https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/ryan/high/en_US-ryan-high.onnx.json
fi
cd "$EP"; mkdir -p vo
while IFS='|' read id t; do [ -z "$id" ] && continue; echo "$t" | python3 -m piper -m $VOICE --length-scale 0.86 -f vo/$id.wav 2>/dev/null; done < lines.txt
python3 - <<'PY'
import json,subprocess
d={}
for l in open('lines.txt'):
    if '|' not in l: continue
    i=l.split('|')[0]
    d[i]=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0','vo/%s.wav'%i]))
json.dump(d,open('vo/durs.json','w'),indent=1)
print(d)
PY
python3 -c "
s=open('render.py').read(); a=s.index('# ---------------- narration timing'); b=s.index('# ---------------- scenes')
open('timing.py','w').write('import json\n'+s[a:b])"
[ -f audio.py ] || cp $ENG/audio.py ./audio.py
python3 render.py video_noaudio.mp4
python3 audio.py
# loudness mastering (~-14 LUFS, peak < -1 dBTP); falls back to the raw mix if anything fails
python3 $ENG/master.py mix.m4a mix_master.m4a
ffmpeg -y -v error -i video_noaudio.mp4 -i mix_master.m4a -c:v copy -c:a copy -shortest -movflags +faststart $OUT.mp4
echo BUILT $EP/$OUT.mp4
# QA: contact sheet + duration/loudness checks (never fails the build)
python3 $ENG/qa.py $OUT.mp4 || true
