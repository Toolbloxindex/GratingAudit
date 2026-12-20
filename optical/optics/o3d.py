"""Independent certificate from a single self-copy or neighboring pair."""
from functools import lru_cache
from itertools import product
import numpy as np
from scipy.spatial import cKDTree
import json,time
from optics.data import library,REPORT,stamp
from optics.o3 import corners,direct
from optics.place import margins

def independently_check(i):
    cells,_=library(i)
    receipt=json.loads((REPORT/'O3c'/f'{i}.json').read_text())
    t=time.process_time()
    @lru_cache(maxsize=32)
    def geometry(j,q):
        a=np.rot90(cells[j],q)
        left,right,down,up=margins(a)
        c=corners(a)
        v=cKDTree(c).query(c+[0,80],workers=1)[0].min()
        return dict(c=c,tree=cKDTree(c),lo=6-left,hi=right-6,d=6-down,u=up-6,
                    self2=int(round(v*v)))
    def isolate(record,turns):
        used=record['score']
        result=dict(used=used,turns=turns,optimal=False)
        # Rebuild placements directly, independently of the optimizer's build routine.
        tested=np.stack([np.roll(np.rot90(a,q),[x,y],axis=[0,1]) for a,(q,x,y) in zip(cells,record['plan'])])
        assert all(min(margins(a))>=6 for a in tested)
        assert abs(direct(tested)['gap_nm']-5*np.sqrt(used))<1e-8
        valid=[]
        for j in range(len(cells)):
            keep=[q for q in turns if geometry(j,q)['self2']>used]
            if not keep:
                return result|dict(kind='self',cell=j,optimal=True)
            valid.append(keep)
        pair_receipts=[]
        for j in range(len(cells)):
            k=(j+1)%len(cells)
            feasible=False;n=0;limit=-1;example=None
            for p,q in product(valid[j],valid[k]):
                left=geometry(j,p);right=geometry(k,q)
                x=80+right['hi']-left['lo']
                # Distinct integer y offsets modulo 80. Tile enough copies
                # that all nearest neighbors occur within the tested cloud.
                vals=sorted(set((v+40)%80-40 for v in range(right['d']-left['u'],right['u']-left['d']+1)),key=abs)
                for y in vals:
                    cloud=np.concatenate([right['c']+[x,y+80*s] for s in (-1,0,1)])
                    distance=left['tree'].query(cloud,workers=1)[0].min()
                    val=int(round(distance*distance))
                    n+=1
                    if val>limit:limit=val;example=(p,q,x,y)
                    if val>used:feasible=True;break
                if feasible:break
            pair_receipts.append(dict(cell=j,other=k,trials=n,possible=feasible,max2_seen=limit,example=example))
            if not feasible:
                return result|dict(kind='pair',cell=j,optimal=True,probes=pair_receipts)
        return result|dict(kind='not certified',probes=pair_receipts)
    entries=[]
    for q,r in enumerate(receipt['per_turn']):entries.append(isolate(r,(q,q+2)))
    entries.append(isolate(receipt['unrestricted'],(0,1,2,3)))
    certified=entries[2]['optimal'] and entries[2]['used']==max(e['used'] for e in entries[:2])
    return dict(idx=i,cases=entries,global_certified=certified or all(e['optimal'] for e in entries[:2]),
                unrestricted_certified=entries[2]['optimal'],cpu=time.process_time()-t)
def main():
    records=json.loads((REPORT/'O3b_score.json').read_text())['results']
    results=[]
    for item in records:
        i=item['row']['idx']
        r=independently_check(i)
        r['development']=item['row']['development']
        results.append(r)
        if any(e['kind']!='self' for e in r['cases']):print(i,[e['kind'] for e in r['cases']],round(r['cpu'],2),flush=True)
    eligible=[r for r in results if not r['development']]
    score=dict(when=stamp(),n=len(eligible),global_certified=sum(r['global_certified'] for r in eligible),
        all_rotations_certified=sum(r['unrestricted_certified'] for r in eligible),cpu=sum(r['cpu'] for r in results))
    (REPORT/'O3d_score.json').write_text(json.dumps(dict(summary=score,results=results),indent=2))
    print(score)
if __name__=="__main__":main()
