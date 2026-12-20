# Post-render check on the FINAL mp4 audio: every word of the edited voice is present
# at the right place, nothing truncated at the end, no clicks at the joins.
import json, os, sys, subprocess, numpy as np
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); sys.path.insert(0,'.')
from jj_engine import Timeline, load_audio, SR
exec(open(''+os.path.join(os.path.dirname(os.path.abspath(__file__)),'precheck.py')+'').read().split('allok=True')[0])
files={'ep1':['../episode-01/episode-01-landscape.mp4','../episode-01/episode-01-portrait.mp4'],'ep2':['../episode-02/episode-02-count-to-10.mp4']}
import glob
for k in range(1,11): files[f'short{k}']=sorted(glob.glob(f'../shorts/short-{k:02d}-*.mp4'))
def dec(f):
    r=subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True)
    return np.frombuffer(r.stdout,np.float32)
bad=0
for label,narr,segs,words,lead in jobs:
    tl=Timeline(narr,segs,lead=lead,words=words); v=tl.voice
    for f in files[label]:
        x=dec(f); probs=[]
        # global lag via cross-correlation on first 8 s
        n=min(len(v),len(x),8*SR); c=np.correlate(x[:n],v[:n][2000:n-2000],'valid'); lag=int(np.argmax(c))-2000
        x=np.roll(x,-lag)
        if len(x)/SR < tl.dur-0.05: probs.append(f'truncated {len(x)/SR:.2f}<{tl.dur:.2f}')
        cs=[]; gs=[]
        used=[(a,b) for (a,b,*_) in tl.segs_used]
        ws=[w for w in tl.words if not w['text'].startswith('[') and any(a<=w['start']<b for a,b in used)]
        for w in ws:
            a,b=int(max(0,w['t0']-0.02)*SR),int((w['t1']+0.02)*SR)
            if b>len(x): probs.append(f"'{w['text']}' past end"); continue
            vv,xx=v[a:b],x[a:b]; r=np.dot(vv,xx)/np.sqrt(np.dot(vv,vv)*np.dot(xx,xx)+1e-12); cs.append(r)
            gs.append((np.dot(vv,xx)/np.dot(vv,vv), w))
        G=np.median([g for g,_ in gs])
        for r,(g,w) in zip(cs,gs):
            if r<0.4: probs.append(f"'{w['text']}'@{w['t0']:.2f} corr {r:.2f}")
        # timing: every phrase-start word must have speech in its first 150 ms in the edited voice
        from jj_engine import energy_db
        ev=energy_db(v); thr=tl.aligner.thr
        prevp=None
        for w in tl.words:
            if prevp is None or prevp in '.!?,…':
                i=int(w['t0']*100)
                if i < len(ev) and ev[i:i+15].max() < thr+10 and any(a<=w['start']<b for a,b in used):
                    probs.append(f"timing '{w['text']}'@{w['t0']:.2f} no speech")
            prevp=w['text'].rstrip()[-1:]
        # clicks: at each join, max 1st-difference within 10 ms vs the file's 99.9th pct
        d=np.abs(np.diff(x)); ref=np.percentile(d,99.9)
        for name,a,b in tl.scenes:
            i=int(a*SR); j=d[max(0,i-441):i+441].max()
            if j>ref*1.5: probs.append(f'click? join {name}@{a:.2f}')
        bad+=bool(probs)
        print(f"{os.path.basename(f):34s} lag {lag/SR*1000:+.0f}ms words {len(cs)} gain range {min(g for g,_ in gs)/G:.2f}-{max(g for g,_ in gs)/G:.2f} min corr {min(cs):.2f} median {np.median(cs):.2f} {'OK' if not probs else 'PROBLEMS '+'; '.join(probs[:6])}")
print('FINAL ALL OK' if not bad else f'{bad} FILES WITH PROBLEMS')
