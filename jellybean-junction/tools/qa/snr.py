import numpy as np, glob, os, wave
exec(open(''+os.path.join(os.path.dirname(os.path.abspath(__file__)),'precheck.py')+'').read().split('allok=True')[0])
wavs={'ep1':'../episode-01/_mix_landscape.wav','ep2':'../episode-02/_mix.wav'}
for k in range(1,11): wavs[f'short{k}']=glob.glob(f'../shorts/short-{k:02d}-*_mix.wav')[0]
def rd(p):
    with wave.open(p) as f: return np.frombuffer(f.readframes(f.getnframes()),np.int16)/32767.
for label,narr,segs,words,lead in jobs:
    tl=Timeline(narr,segs,lead=lead,words=words); m=rd(wavs[label]); v=tl.voice[:len(m)]
    k=np.dot(m,v)/np.dot(v,v); rest=m-k*v
    used=[(a,b) for a,b,*_ in tl.segs_used]
    from jj_engine import energy_db, speech_threshold
    THR=speech_threshold(energy_db(v))+10
    out=[]
    for w in tl.words:
        if not any(a<=w['start']<b for a,b in used): continue
        a,b=int(w['t0']*SR),int(max(w['t1'],w['t0']+0.15)*SR)
        vv=v[a:b]; rr=rest[a:b]; nf=len(vv)//441
        fe=20*np.log10(np.sqrt(np.mean(vv[:nf*441].reshape(nf,441)**2,1))+1e-9)
        act=np.repeat(fe>THR,441)
        if act.sum()<441*3: continue
        snr=10*np.log10(np.sum((k*vv[:nf*441][act])**2)/(np.sum(rr[:nf*441][act]**2)+1e-12))
        out.append((snr,w['text'],w['t0']))
    out.sort()
    tot=10*np.log10(np.sum((k*v)**2)/np.sum(rest**2))
    print(f"{label:8s} k {k:.2f} overall voice/bed {tot:+.1f}dB  worst words:", ', '.join(f"{t}@{s:.1f}s {x:+.1f}" for x,t,s in out[:5]))
