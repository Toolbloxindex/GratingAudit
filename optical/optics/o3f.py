"""Feasibility across every local orientation class and optional mirror constraints."""
from pathlib import Path
from functools import lru_cache
import time,sys,psutil,json,csv,math
import numpy as np
from optics.data import library,stamp,sha,REPORT
from optics.place import margins
from optics.o3 import direct
from optics.placement2d import Placement,State,Edge,build
ROOT=REPORT/'O3f';ROOT.mkdir(exist_ok=True)
TESTS=('representative','either','half','x','xy','turn_mirror','fixed_mirror')
def capped():
    if psutil.Process().memory_info().rss>750_000_000:raise MemoryError('budget')
def checkaxis(v,axis):return bool(np.array_equal(v,np.flip(v,axis=axis)))
def axes(q,mirror,kind):
    return [int(j^((q%2) if kind=='turn_mirror' else 0)) for j in mirror]
def centered(v,axis):
    # A finite nonempty mask symmetric about the fixed center must have
    # equal leading/trailing void margins. This fixes one integer offset.
    l,r=margins(v)[axis*2:axis*2+2]
    if (r-l)%2:return None
    d=(r-l)//2
    if not checkaxis(np.roll(v,d,axis=axis),axis):return None
    return d
def state(a,base,mode,mirror):
    turns=(base,) if mode in ('representative','either') else (base,(base+2)%4)
    s=State(a,turns,6)
    restrictions=[]
    for q in s.angles:
        fixed={}
        if mode in ('representative','either','half'):fixed.update({0:0,1:0})
        if mode=='x':fixed[1]=0
        if mode.endswith('mirror'):
            fixed={j:centered(np.rot90(a,q),j) for j in axes(q,mirror,mode)}
        restrictions.append(fixed)
    options=[]
    for k,y,l,h,cap in s.options:
        f=restrictions[k]
        if None in f.values() or 1 in f and y!=f[1]:continue
        if 0 in f:
            if not l<=f[0]<=h:continue
            l=h=f[0]
        options.append((k,y,l,h,cap))
    if not options:return None
    s.options=options
    s.ori,s.y,s.lo,s.hi,s.cap=np.asarray(options,dtype='i4').T
    s.count=int(np.sum(s.hi-s.lo+1))
    s.order=sorted(range(len(s.y)),key=lambda i:(s.ori[i],abs(s.y[i]),s.y[i]))
    return s
class Chain(Placement):
    def __init__(self,states,edges):
        self.P=80;self.F=6;self.evals=0
        self.start=min(range(len(states)),key=lambda i:states[i].count)
        self.states=states[self.start:]+states[:self.start]
        self.edges=edges[self.start:]+edges[:self.start]
        self.limit=min(int(s.cap.max()) for s in self.states)
def solve_mask(lib,mirror,space,mode,remember,expiry):
    @lru_cache(None)
    def node(i,q):return state(lib[i],q,mode,mirror)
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
                assert all(checkaxis(v,j) for v,(q,x,y) in zip(z,sol) for j in axes(q,mirror,mode))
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
    with (REPORT/'O3e_rows.csv').open() as f:
        rows=[r for r in csv.DictReader(f) if r['binary']=='True' and r['development']=='False' and int(r['space_target_nm'])>60]
    assert len(rows)==13
    allrows=[];b=time.process_time()
    for r in rows:
        i=int(r['idx']);space=int(r['space_target_nm'])
        q,s=library(i)
        mirror=[{'reflection_n_s':0,'reflection_e_w':1}[k] for k in s['symmetries']]
        assert all(checkaxis(v,j) for v in q for j in mirror)
        if r['free_met']=='False':
            allrows.append(dict(idx=i,space=space,proof='O3c upper bound',counts={k:0 for k in TESTS}))
            continue
        required=ROOT/f'{i}.json'
        found={};remember={}
        for m in TESTS:
            found[m]=solve_mask(q,mirror,space,m,remember,b+300)
            print(i,m,len(found[m]),'CPU',round(time.process_time()-b,2),flush=True)
        for j,k in zip(TESTS[:4],TESTS[1:5]):assert found[j].keys()<=found[k].keys()
        assert all(found[k].keys()<=found['xy'].keys() for k in TESTS[-2:])
        assert bool(found['xy']) and (0 in found['xy'])==(r['tied_met']=='True')
        assert (0 in found['representative'])==(r['stored_met']=='True')
        assert (0 in found['either'])==(r['either_met']=='True')
        record=dict(idx=i,space=space,proof='128 classes',counts={k:len(v) for k,v in found.items()},
                    index0={k:0 in v for k,v in found.items()})
        required.write_text(json.dumps(dict(row=record,solutions=found,witnesses=remember),separators=(',',':')))
        allrows.append(record)
    result=dict(when=stamp(),rows=allrows,cpu=time.process_time()-b)
    (REPORT/'O3f_score.json').write_text(json.dumps(result,indent=2))
    print(len(allrows),'rows',round(result['cpu'],2))
if __name__=="__main__":run()
