import json, re, numpy as np, sys
import os; __file__=os.path.join(os.path.dirname(os.path.abspath(__file__)),'x.py')
exec(open(os.path.join(os.path.dirname(__file__),'precheck.py')).read().split('allok=True')[0])
S=json.load(open(os.path.join(os.path.dirname(__file__),'..','..','qa','transcripts.json')))
norm=lambda t: re.sub(r'[^a-z0-9]','',t.lower()).replace('jellybeans','jellybean')
num={'1':'one','2':'two','3':'three','4':'four','5':'five','6':'six','7':'seven','8':'eight','9':'nine','10':'ten'}
offs={'short%d'%(i+1):o for i,o in enumerate([0,18.27,32.91,48.40,62.27,78.33,93.19,112.11,125.70,138.90])}
for label,narr,segs,words,lead in jobs:
    key='ep1' if label=='ep1' else 'ep2' if label=='ep2' else 'shorts'
    tl=Timeline(narr,segs,lead=lead,words=words); used=[(a,b) for a,b,*_ in tl.segs_used]
    mine=[w for w in tl.words if any(a<=w['start']<b for a,b in used)]
    sc=S[key]; o=offs.get(label,0)
    sc=[dict(t=num.get(norm(w['text']),norm(w['text'])),s=w['start']-o) for w in sc if -0.5<w['start']-o<tl.dur+0.5]
    # merge "jelly bean" splits in scribe
    m2=[]; 
    for w in sc:
        if m2 and m2[-1]['t']=='jelly' and w['t']=='bean': m2[-1]['t']='jellybean'; continue
        m2.append(w)
    a=[norm(w['text']).replace('jellybeans','jellybean') for w in mine]; b=[w['t'] for w in m2]
    import difflib
    sm=difflib.SequenceMatcher(None,a,b); d=[]
    for tag,i1,i2,j1,j2 in sm.get_opcodes():
        if tag=='equal':
            for k in range(i2-i1): d.append(m2[j1+k]['s']-mine[i1+k]['t0'])
    d=np.array(d); med=np.median(d); bad=np.sum(abs(d-med)>0.2)
    print(f"{label:8s} matched {len(d)}/{len(a)} words  scribe-minus-cue median {med:+.2f}s  spread(p10..p90) {np.percentile(d,10)-med:+.2f}..{np.percentile(d,90)-med:+.2f}  >0.2s off: {bad}  max {np.max(abs(d-med)):.2f}")
