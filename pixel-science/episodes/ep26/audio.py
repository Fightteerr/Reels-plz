import numpy as np, subprocess, json, sys
sys.argv=['x']; 
SR=44100
def load(p):
    raw=subprocess.check_output(['ffmpeg','-v','error','-i',p,'-ac','1','-ar',str(SR),'-f','f32le','-'])
    return np.frombuffer(raw,np.float32).copy()
exec(open("timing.py").read(), globals())
N=int(SR*DUR)
vo=np.zeros(N,np.float32); act=np.zeros(N,np.float32)
for vid,st,txt,kw in VO:
    a=load(f'vo/{vid}.wav'); a=a/np.max(np.abs(a))*0.85
    i=int(st*SR); vo[i:i+len(a)]+=a[:N-i]; act[i:i+len(a)]=1
# smooth activity for ducking
k=int(0.15*SR); act=np.convolve(act,np.ones(k)/k,'same')
t=np.arange(N)/SR
def sq(f,tt,duty=0.5): return np.where((tt*f)%1<duty,1.0,-1.0)
def tri(f,tt): return 2*np.abs(2*((tt*f)%1)-1)-1
def note(m): return 440*2**((m-69)/12)
bgm=np.zeros(N,np.float32)
bpm=128; beat=60/bpm; step=beat/4
chords=[[57,60,64],[53,57,60],[48,52,55],[55,59,62]]  # Am F C G
nsteps=int(DUR/step)
rng=np.random.default_rng(1)
for s in range(nsteps):
    t0=s*step; i0=int(t0*SR); L=int(step*SR); tt=np.arange(L)/SR
    bar=int(t0/(beat*4))%4; ch=chords[bar]
    m=ch[s%3]+12+(12 if (s//3)%4==3 else 0)
    env=np.exp(-tt*18)
    seg=0.10*sq(note(m),tt,0.125)*env
    if s%4==0:  # bass on beats
        bl=int(beat*SR*0.9); bt=np.arange(bl)/SR
        b=0.22*tri(note(ch[0]-12),bt)*np.minimum(1,np.exp(-bt*3))
        bgm[i0:i0+bl]+=b[:N-i0] if i0+bl>N else b
    if s%2==0:
        hl=int(0.03*SR); h=0.05*rng.uniform(-1,1,hl)*np.exp(-np.arange(hl)/SR*120)
        bgm[i0:i0+hl]+=h[:max(0,N-i0)]
    bgm[i0:i0+L]+=seg[:max(0,N-i0)]
bgm*=0.55*(1-0.7*act)   # duck music harder under narration (clearer voice)
# fade in/out
bgm*=np.clip((t-0.8)/0.4,0,1)*np.minimum(1,(DUR-t)/0.4)*0.8   # v2: chiptune enters ~0.8 s, quieter than SFX
sfx=np.zeros(N,np.float32)
def add(arr,at):
    i=int(at*SR); sfx[i:i+len(arr)]+=arr[:N-i]
def pop():
    L=int(0.12*SR); tt=np.arange(L)/SR; f=900*np.exp(-tt*25)+180
    ph=np.cumsum(f)/SR; return 0.45*np.sign(np.sin(2*np.pi*ph))*np.exp(-tt*30)
def zoom():
    L=int(0.7*SR); tt=np.arange(L)/SR; f=180*np.exp(tt*3.0)
    ph=np.cumsum(f)/SR; e=np.sin(np.pi*tt/0.7)
    return (0.18*np.sign(np.sin(2*np.pi*ph))+0.12*np.random.default_rng(2).uniform(-1,1,L))*e
def sparkle():
    out=[]
    for m in (84,88,91,96,100):
        L=int(0.06*SR); tt=np.arange(L)/SR; out.append(0.2*sq(note(m),tt,0.25)*np.exp(-tt*25))
    return np.concatenate(out)
def thunk():   # dull impact
    L=int(0.25*SR); tt=np.arange(L)/SR; f=140*np.exp(-tt*9)+45
    ph=np.cumsum(f)/SR; return 0.7*np.sin(2*np.pi*ph)*np.exp(-tt*14)+0.25*np.random.default_rng(5).uniform(-1,1,L)*np.exp(-tt*60)
def ow():      # short 8-bit "ow" blip
    L=int(0.18*SR); tt=np.arange(L)/SR; f=700-400*tt/0.18
    return 0.22*np.sign(np.sin(2*np.pi*np.cumsum(f)/SR))*np.exp(-tt*8)
def clatter():
    out=np.zeros(int(0.25*SR))
    for k,at in enumerate((0,0.07,0.13)):
        L=int(0.05*SR); i=int(at*SR); out[i:i+L]+=0.25*np.random.default_rng(9+k).uniform(-1,1,L)*np.exp(-np.arange(L)/SR*80)
    return out
def rewind(L_s):   # channel signature: fast tape-rewind warble
    L=int(L_s*SR); tt=np.arange(L)/SR; f=900+500*np.sin(2*np.pi*14*tt)+600*tt/L_s
    return 0.16*np.sign(np.sin(2*np.pi*np.cumsum(f)/SR))*np.minimum(1,tt/0.03)+0.06*np.random.default_rng(4).uniform(-1,1,L)
def whoosh():
    L=int(0.6*SR); tt=np.arange(L)/SR; n=np.random.default_rng(6).uniform(-1,1,L)
    n=np.convolve(n,np.ones(40)/40,'same'); return 0.5*n*np.sin(np.pi*tt/0.6)
def slow_thunk():
    L=int(0.5*SR); tt=np.arange(L)/SR; f=70*np.exp(-tt*4)+30
    return 0.7*np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt*6)
def zoom_out():
    return zoom()[::-1].copy()
def jingle():
    out=[]
    for m in (79,84):
        L=int(0.14*SR); tt=np.arange(L)/SR; out.append(0.22*sq(note(m),tt,0.5)*np.exp(-tt*6))
    return np.concatenate(out)
def shutter():
    L=int(0.09*SR); tt=np.arange(L)/SR
    return 0.45*np.random.default_rng(8).uniform(-1,1,L)*(np.exp(-tt*90)+0.6*np.exp(-np.abs(tt-0.05)*300))
def uhoh():
    out=[]
    for m in (76,71):
        L=int(0.12*SR); tt=np.arange(L)/SR; out.append(0.16*sq(note(m),tt,0.25)*np.exp(-tt*5))
    return np.concatenate(out)
# <<< EPISODE: SFX cues (EP26 brain freeze)
def crunch():
    L=int(0.22*SR); tt=np.arange(L)/SR; n=np.random.default_rng(11).uniform(-1,1,L)
    return 0.5*n*np.exp(-tt*18)*(1+0.5*np.sign(np.sin(2*np.pi*60*tt)))
def crackle():
    out=np.zeros(int(0.7*SR)); rng=np.random.default_rng(12)
    for k in range(14):
        i=int(rng.uniform(0,0.65)*SR); L=int(0.012*SR); out[i:i+L]+=0.3*rng.uniform(-1,1,L)
    return out
def zap():
    L=int(0.3*SR); tt=np.arange(L)/SR; f=1200+800*np.sign(np.sin(2*np.pi*30*tt))
    return 0.2*np.sign(np.sin(2*np.pi*np.cumsum(f)/SR))*np.exp(-tt*6)
def throb():
    L=int(0.18*SR); tt=np.arange(L)/SR; f=90*np.exp(-tt*6)+40
    return 0.55*np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt*12)
add(crunch(),T_HIT); add(crackle(),T_HIT+0.05); add(ow(),T_HIT+0.25)
add(rewind(REW_END-HOOK_END),HOOK_END); add(whoosh(),REW_END); add(slow_thunk()*0.6,T_SLOWHIT); add(crackle()*0.6,T_SLOWHIT)
add(zoom(),SLOW_END)
add(pop(),ST[0]); add(crackle()*0.7,ST[0]+0.5); add(pop(),ST[1]); add(throb(),ST[1]+2.4); add(throb(),ST[1]+3.1)
add(pop(),ST[2]); add(zap(),ST[2]+0.7)
add(zap(),PAY); add(thunk()*0.6,PAY+0.05); add(throb(),PAY+0.6); add(zoom_out(),PAY+1.0)
add(shutter(),SAVE); add(sparkle()*0.6,DUR-0.45)
mix=vo+bgm+sfx
mix=mix/np.max(np.abs(mix))*0.95
subprocess.run(['ffmpeg','-y','-v','error','-f','f32le','-ar',str(SR),'-ac','1','-i','-','-c:a','aac','-b:a','192k','mix.m4a'],input=mix.astype(np.float32).tobytes(),check=True)
print('ok')
