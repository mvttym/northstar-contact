import json, os, sys, numpy as np
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); sys.path.insert(0,'.')
from jj_engine import Timeline, load_audio, energy_db, SR
J='..'
def segs_of(file, end_marker):
    src=open(file).read(); ns={}; exec(src[src.index('SEGS = ['):src.index(end_marker)+1], ns); return ns['SEGS']
jobs=[('ep1', load_audio(f'{J}/episode-01/narration_raw.mp3'), segs_of('render_episode.py',']\nLEAD'), json.load(open(f'{J}/episode-01/timing.json'))['words'], 0.6),
      ('ep2', load_audio(f'{J}/episode-02/narration_raw.mp3'), segs_of('render_ep02.py',']\ntl ='), json.load(open(f'{J}/episode-02/timing.json'))['words'], 0.6)]
src=open('render_shorts.py').read(); ns={}; exec(src[src.index('SHORTS = {'):src.index('COLOR_WORD')], ns)
sn=load_audio(f'{J}/shorts/narration_raw.mp3'); sw=json.load(open(f'{J}/shorts/timing.json'))['words']
jobs+= [(f'short{k}', sn, c['segs'], sw, 0.35) for k,c in ns['SHORTS'].items()]
allok=True
for label, narr, segs, words, lead in jobs:
    tl=Timeline(narr, segs, lead=lead, words=words)
    al=tl.aligner; problems=[]
    # A: membership check, raw plan vs corrected+snapped
    for w,fw in zip(words, tl.fixed_words):
        if w['text'].startswith('['): continue
        raw=[n for s,e,_,n in segs if s<=w['start']<e]
        new=[n for (s,e,_,n) in tl.segs_used if s<=fw['start']<e]
        if raw!=new: problems.append(f"'{w['text']}' {raw}->{new}")
    # B: every join in the edited voice track is quiet (energy within +/-20 ms of each join)
    ev=energy_db(tl.voice)
    for name,a,b in tl.scenes:
        for t in (a,):
            i=int(t*100)
            if i>1 and max(ev[i-2:i+2])>al.thr: problems.append(f'join@{t:.2f} loud {max(ev[i-2:i+2]):.0f}dB')
    # C: segment ends: last 20 ms of each segment's audio are quiet
    for s,e,_,n in tl.segs_used:
        tail=narr[int((e-0.02)*SR):int(e*SR)]; head=narr[int(s*SR):int((s+0.02)*SR)]
        for lab,x in (('head',head),('tail',tail)):
            db=20*np.log10(np.sqrt(np.mean(x**2))+1e-9) if len(x) else -99
            if db>al.thr and s>0.01: problems.append(f'{n}.{lab} {db:.0f}dB')
    shifts=max(abs(a-b) for a,b,*_ in tl.cut_report) if tl.cut_report else 0
    ok=not problems; allok&=ok
    print(f"{label:8s} lag {al.lag:+.2f}s onsets matched {al.matched}/{al.n_words} words  max cut move {shifts:.2f}s  {'OK' if ok else 'PROBLEMS: '+'; '.join(problems[:6])}")
print('ALL OK' if allok else 'FAIL')
