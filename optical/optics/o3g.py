"""Verify the role of local optical index selection in spacing recoverability."""
from optics.o3f import TESTS,build,direct,sha,library,REPORT,stamp
from optics.o9_lock import guard
from optics.clearance import ruler
import numpy as np,json
def physical(v):
    witness=direct(v)
    t=ruler.minimum_length_scale(v.reshape(640,80).astype(bool),periodic=(True,True))
    return dict(gap_nm=witness['gap_nm'],width_nm=int(t[0])*5,spacing_nm=int(t[1])*5,
        layout_sha256=sha(v.tobytes()),closest=witness)
def case(i):
    f=json.loads((REPORT/f'O3g_local_{i}.json').read_text())
    bank=json.loads((REPORT/f'O3f/{i}.json').read_text())
    index=f['mask'];target=bank['row']['space'];lib,s=library(i)
    assert sha(lib.tobytes())==f['layout']
    starts=[((index>>j)&1,0,0) for j in range(8)]
    base=physical(build(lib,starts))
    turned=physical(build(lib,[(q+1,0,0) for q,x,y in starts]))
    candidates={}
    for mode in TESTS:
        decision=bank['solutions'][mode].get(str(index))
        if decision:
            q=physical(build(lib,decision['plan']))
            assert q['layout_sha256']==decision['layout_sha256'] and q['gap_nm']>=target
            candidates[mode]=dict(plan=decision['plan'],**q)
    assert (base['gap_nm']>=target)==('representative' in candidates)
    assert (max(base['gap_nm'],turned['gap_nm'])>=target)==('either' in candidates)
    return dict(idx=i,index=index,selector_gap=f['gap'],max_error=f['max_error'],
        ambiguous=not f['within_tolerance'] or f['sensitive'],target=target,
        initial=base,turned=turned,choices=candidates,per_class=bank['row']['counts'])
def main():
    guard()
    rows=[case(i) for i in [15,31,36]]
    for r in rows:print(r['idx'],r['index'],r['initial']['gap_nm'],list(r['choices']),r['ambiguous'])
    latent=json.loads((REPORT/'O3f/21.json').read_text())['row']['counts']
    lower={k:int(latent[k]==128)+sum(not r['ambiguous'] and k in r['choices'] for r in rows) for k in TESTS}
    upper={k:lower[k]+int(0<latent[k]<128)+sum(r['ambiguous'] and r['per_class'][k]>0 for r in rows) for k in TESTS}
    summary=dict(when=stamp(),known_impossible=9,n=13,sealed_index=21,sealed_counts=latent,lower=lower,upper=upper)
    print(summary)
    (REPORT/'O3g_score.json').write_text(json.dumps(dict(summary=summary,rows=rows),indent=2))
if __name__=='__main__':main()
