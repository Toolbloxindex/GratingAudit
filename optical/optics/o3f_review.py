"""Follow-up to O3f after checking actual centered mirror axes."""
from functools import lru_cache
from pathlib import Path
import numpy as np,json,time,csv,sys
from optics.o3f import (REPORT,ROOT,TESTS,stamp,sha,library,checkaxis,state,Edge,Chain,build,
                        axes,direct,capped)
from optics.o9_lock import guard
LOCK=REPORT/'O3f_review_lock.json'
def files():
    return {p.as_posix():sha(p.read_bytes()) for p in (Path('optics/o3f_review.py'),REPORT/'O3f_review.md',REPORT/'O9_lock.json')}
def freeze():
    guard()
    assert not LOCK.exists() and not list(ROOT.glob('*.json')) and not (REPORT/'O3f_score.json').exists()
    LOCK.write_text(json.dumps(dict(when=stamp(),files=files(),prior='centered axis assertion stopped on row 11'),indent=2))
    print('locked',sha(LOCK.read_bytes()))
def solve_mask(lib,observed,literal,space,mode,remember,expiry):
    def mirror(i):return observed[i] if mode=='turn_mirror' else literal
    @lru_cache(None)
    def node(i,q):return state(lib[i],q,mode,mirror(i))
    @lru_cache(None)
    def edge(i,q,p):return Edge(node(i,q),node((i+1)%8,p))
    required=(space//5)**2
    decisions={}
    for mask in range(128):
        if time.process_time()>expiry:raise TimeoutError("review")
        for extra in range(1 if mode=='representative' else 2):
            qs=[int(((mask>>i)&1)+extra) for i in range(8)]
            states=[node(i,q) for i,q in enumerate(qs)]
            if any(s is None or s.cap.max()<required for s in states):continue
            edges=[edge(i,q,qs[(i+1)%8]) for i,q in enumerate(qs)]
            sol=Chain(states,edges).feasible(required)
            if sol is None:continue
            assert all((q-c)%2==0 for c,(q,x,y) in zip(qs,sol))
            if mode in ('representative','either'):assert qs==[q for q,x,y in sol]
            if mode in ('representative','either','half'):assert all(x==0 for q,x,y in sol)
            if mode in ('representative','either','half','x'):assert all(y==0 for q,x,y in sol)
            z=build(lib,sol)
            if mode.endswith('mirror'):
                assert all(checkaxis(v,j) for i,(v,(q,x,y)) in enumerate(zip(z,sol)) for j in axes(q,mirror(i),mode))
            k=sha(z.tobytes())
            if k not in remember:
                w=direct(z)
                assert w['gap_nm']>=space
                remember[k]=w
            decisions[mask]=dict(extra=extra,plan=sol,layout_sha256=k)
            break
        capped()
    return decisions
def run():
    guard()
    assert json.loads(LOCK.read_text())['files']==files()
    with (REPORT/'O3e_rows.csv').open() as f:
        rows=[r for r in csv.DictReader(f) if r['binary']=='True']
    assert len(rows)==36
    allrows=[];b=time.process_time();symmetry=[]
    for r in rows:
        i=int(r['idx']);space=int(r['space_target_nm'])
        q,s=library(i)
        literal=[{'reflection_n_s':0,'reflection_e_w':1}[k] for k in s['symmetries']]
        observed=[[j for j in (0,1) if checkaxis(v,j)] for v in q]
        assert all(observed)
        symmetry.append(dict(idx=i,declared=literal,axes=observed,all_declared=all(set(literal)<=set(m) for m in observed)))
        if space<=60 or r['development']=='True':continue
        if r['free_met']=='False':
            allrows.append(dict(idx=i,space=space,proof='O3c upper bound',counts={k:0 for k in TESTS}))
            continue
        required=ROOT/f'{i}.json'
        found={};remember={}
        for m in TESTS:
            found[m]=solve_mask(q,observed,literal,space,m,remember,b+300)
            print(i,m,len(found[m]),'CPU',round(time.process_time()-b,2),flush=True)
        for j,k in zip(TESTS[:4],TESTS[1:5]):assert found[j].keys()<=found[k].keys()
        assert all(found[k].keys()<=found['xy'].keys() for k in TESTS[-2:])
        assert found['half'].keys()<=found['turn_mirror'].keys()
        assert bool(found['xy']) and (0 in found['xy'])==(r['tied_met']=='True')
        assert (0 in found['representative'])==(r['stored_met']=='True')
        assert (0 in found['either'])==(r['either_met']=='True')
        record=dict(idx=i,space=space,proof='128 classes',counts={k:len(v) for k,v in found.items()},
                    index0={k:0 in v for k,v in found.items()})
        required.write_text(json.dumps(dict(protocol='O3f_review',row=record,solutions=found,witnesses=remember),separators=(',',':')))
        allrows.append(record)
    assert len(allrows)==13
    result=dict(when=stamp(),protocol='O3f_review',initial='Stopped on mirror precondition for row 11',
        symmetry=symmetry,rows=allrows,cpu=time.process_time()-b)
    (REPORT/'O3f_score.json').write_text(json.dumps(result,indent=2))
    print(len(allrows),'rows',round(result['cpu'],2))
if __name__=="__main__":
    if 'freeze' in sys.argv:freeze()
    else:run()
