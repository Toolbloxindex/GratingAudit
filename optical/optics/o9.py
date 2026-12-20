"""Cyclic order and physical spacing for a single geometry-nominated library.

An orientation sign affects only the two converted circular channels. Each
relative channel has a fixed denominator by Parseval. The diagonal Fourier
amplitudes therefore need one evaluation per order. The converted amplitudes
are a fixed 128 by 8 sign-weighted Fourier matrix times eight cell amplitudes.
"""
from functools import lru_cache
from itertools import permutations,combinations
import numpy as np
import csv,json,sys,time,psutil
from optics.o3f import Chain,state,Edge,build,direct,REPORT,stamp,sha,library
from optics.placement2d import Placement
from optics.clearance import ruler
from optics.o9_lock import guard
N=8
SCORE_TIE=1e-10
BITS=(np.arange(128)[:,None]>>np.arange(8)[None,:])&1
ORDERS=np.asarray([(0,*tail) for tail in permutations(range(1,8))],dtype='i4')
def swap_ids():
    lookup={tuple(r):i for i,r in enumerate(ORDERS.tolist())}
    simple={}
    for i,j in combinations(range(N),2):
        a=list(range(N))
        a[i],a[j]=a[j],a[i]
        k=a.index(0)
        q=tuple(a[k:]+a[:k])
        simple[lookup[q]]=(i,j)
    assert len(simple)==28 and 0 not in simple
    return simple
def score_group(z,p):
    # Axes of z are wavelength, cell, output hand, input hand.
    diag=np.stack([z[:,:,0,0],z[:,:,1,1]],axis=-1).transpose(1,0,2).reshape(8,-1)
    cross=np.stack([z[:,:,1,0],z[:,:,0,1]],axis=-1).transpose(1,0,2).reshape(8,-1)
    total=(abs(diag)**2+abs(cross)**2).mean(axis=0)
    assert total.min()>0
    phase=np.exp(-2j*np.pi*np.arange(8)/8)/8
    parallel=phase[None,:]@diag[p]
    rotated=(phase[None,:]*(1-2*BITS))@cross[p]
    absolute=abs(parallel)**2+abs(rotated)**2
    relative=absolute/total
    return relative.min(axis=2),relative.mean(axis=2),absolute.mean(axis=2)
def fft(z,p):
    raw=z[:,p]
    full=np.broadcast_to(raw,(128,)+raw.shape).copy()
    for i,j in ((0,1),(1,0)):full[:,:,:,i,j]*=(1-2*BITS[:,None,:])
    power=(abs(np.fft.fft(full,axis=2,norm="forward"))**2).sum(axis=-2)
    absolute=power[:,:,1]
    relative=absolute/power.sum(axis=2)
    return relative.min(axis=(1,2)),relative.mean(axis=(1,2)),absolute.mean(axis=(1,2))
def rank(z):
    all_scores=[np.zeros((len(ORDERS),128)) for _ in range(3)]
    for i in range(0,len(ORDERS),96):
        scores=score_group(z,ORDERS[i:i+96])
        for dest,part in zip(all_scores,scores):dest[i:i+len(part)]=part
    errors=[]
    for i in np.linspace(0,len(ORDERS)-1,37,dtype=int):
        for dest,ref in zip(all_scores,fft(z,ORDERS[i])):errors.append(float(np.max(np.abs(dest[i]-ref))))
    err=max(errors);assert err<1e-11
    return (*all_scores,err)
class EdgeRule:
    def __init__(self,a,b,t):self.t=t;self.need=Edge(a,b).rise(t)
    def rise(self,t):
        assert self.t==t
        return self.need
class Space:
    def __init__(self,lib,target=80):
        self.lib=lib;self.t=(target//5)**2
        assert target%5==0
        self.orbits=0;self.decisions=0
    @lru_cache(None)
    def node(self,key):
        h,q,mode=key
        return state(self.lib[h],q,mode,[])
    @lru_cache(None)
    def edge(self,a,b):return EdgeRule(self.node(a),self.node(b),self.t)
    @lru_cache(12000)
    def decision(self,i,k,mode='xy'):
        self.decisions+=1
        for extra in range(1 if mode=='representative' else 2):
            keys=[]
            for h,b in zip(ORDERS[i],BITS[k]):
                # For half and shifted tests both half-turn partners are legal.
                # Canonicalize the common turn for identical branch decisions.
                q=int(b)+extra
                if mode not in ('representative','either'):q%=2
                keys.append((int(h),q,mode))
            nodes=[self.node(key) for key in keys]
            if any(a.cap.max()<self.t for a in nodes):continue
            edges=[self.edge(a,b) for a,b in zip(keys,keys[1:]+keys[:1])]
            self.orbits+=1
            plan=Chain(nodes,edges).feasible(self.t)
            if plan is not None:
                assert all((q-int(b)-extra)%2==0 for (q,x,y),b in zip(plan,BITS[k]))
                return dict(common=extra,plan=plan)
        return None
    def verify(self,i,k):
        hit=self.decision(i,k)
        full=self.lib[ORDERS[i]]
        z=np.stack([np.rot90(a,int(b)) for a,b in zip(full,BITS[k])])
        # Fresh, unrestricted O3c optimizer, without cached graph edges.
        tight=max(Placement(z,(q,q+2)).solve()[0] for q in (0,1))
        assert (hit is not None)==(tight>=self.t)
        return tight
    def witness(self,i,k,force_initial=False):
        for mode in ('representative','either','half','x','xy'):
            pick=self.decision(i,k,mode)
            if pick is not None:break
            if force_initial:
                pick=dict(common=0,plan=[(int(b),0,0) for b in BITS[k]])
                break
        assert pick is not None
        a=self.lib[ORDERS[i]]
        b=build(a,pick['plan'])
        w=direct(b)
        if not force_initial:assert round((w['gap_nm']/5)**2)>=self.t
        local=[ruler.minimum_length_scale(v.astype(bool),periodic=(False,False)) for v in b]
        periodic=ruler.minimum_length_scale(b.reshape(640,80).astype(bool),periodic=(True,True))
        return dict(mode=mode,**pick,layout_sha256=sha(b.tobytes()),witness=w,
              local_nm=[int(min(y))*5 for y in zip(*local)],periodic_nm=[int(y)*5 for y in periodic])
def best(scores,eligible):
    if not len(eligible):return None
    threshold=max(scores[i] for i in eligible)-SCORE_TIE
    return min(i for i in eligible if scores[i]>=threshold)
def controls():
    random=np.random.default_rng(8145)
    z=random.normal(size=(11,8,2,2))+1j*random.normal(size=(11,8,2,2))
    w,m,a,err=rank(z)
    assert len(swap_ids())==28 and w.shape==m.shape==a.shape==(5040,128)
    assert best([.5,.4,.50000000001],[2,1,0])==0
    v=library(24)[0]
    opt=Space(v)
    for i,k in [(0,0),(37,5),(414,90),(3000,66)]:opt.verify(i,k)
    print('Synthetic Fourier check',err,'development geometry checks',opt.decisions)
def run():
    guard()
    clock=time.process_time()
    process=psutil.Process()
    def check_time():
        if time.process_time()-clock>600:raise TimeoutError('review ranking time')
        if process.memory_info().rss>1_000_000_000:raise MemoryError('review rank memory')
    source=json.loads((REPORT/'O9_local_26.json').read_text())
    z=np.asarray(source['real'])+1j*np.asarray(source['imag'])
    lib,meta=library(26);assert source['layout']==sha(lib.tobytes())
    assert z.shape==(11,8,2,2)
    solver=Space(lib);simple=swap_ids()
    low,avg,absolute,error=rank(z)
    ids=np.arange(len(ORDERS))
    choices=np.argmax(avg>=avg.max(axis=1,keepdims=True)-SCORE_TIE,axis=1)
    scores=low[ids,choices]
    assert int(choices[0])==source['mask'] and abs(scores[0]-source['min_rel'])<1e-10
    print('All scores',low.size,'direct FFT error',error,flush=True)
    feasible=[];directly=[];turned=[]
    for i in range(len(ORDERS)):
        k=int(choices[i])
        if i%50==0:check_time()
        if solver.decision(i,k) is not None:
            feasible.append(i)
            if solver.decision(i,k,'either') is not None:
                turned.append(i)
                if solver.decision(i,k,'representative') is not None:directly.append(i)
        if i%1000==0:print('order',i,'feasible',len(feasible),'CPU',round(time.process_time()-clock,2),flush=True)
    assert 0 not in feasible
    def top(name,group,selected=None):
        i=best(scores,group) if selected is None else selected[0]
        if i is None:return None
        k=int(choices[i]) if selected is None else selected[1]
        runner=max((v for v in range(128) if v!=k),key=lambda v:avg[i,v])
        gap=float(avg[i,k]-avg[i,runner])
        legal=solver.decision(i,k) is not None
        upper=solver.verify(i,k)
        return dict(case=name,order_idx=i,order=ORDERS[i].tolist(),swap=simple.get(i),index=k,
            selected_index=int(choices[i]),selector_matched=k==int(choices[i]),selector_gap=gap,
            selector_sensitive=abs(gap)<2.e-5,runner=runner,runner_minimum=float(low[i,runner]),
            runner_feasible=solver.decision(i,runner) is not None,
            minimum=float(low[i,k]),average=float(avg[i,k]),absolute=float(absolute[i,k]),
            feasible=legal,gap_maximum_nm=5*float(np.sqrt(upper)),
            chosen=solver.witness(i,k,force_initial=not legal))
    def alternative(name,group):
        ranked=low[group].ravel()
        queue=np.argsort(-ranked,kind='stable')
        candidate=None;best_score=-1.;tested=0
        for number in queue:
            if ranked[number]<best_score-SCORE_TIE:break
            i=group[int(number//128)];k=int(number%128)
            if tested%50==0:check_time()
            tested+=1
            if solver.decision(i,k) is not None:
                if candidate is None:best_score=ranked[number]
                if candidate is None or (i,k)<candidate:candidate=(i,k)
        if candidate is None:return None
        return top(name,group,candidate)|dict(ranked_attempts=tested)
    groups=dict(original=[0],uncapped=list(range(len(ORDERS))),feasible=feasible,
        simple=[i for i in feasible if i in simple],unshifted=directly,common_only=turned,
        simple_unshifted=[i for i in directly if i in simple])
    # Catch cached rule mistakes on selected and unselected cases.
    checks=[]
    for i in np.linspace(0,len(ORDERS)-1,19,dtype=int):
        k=int(choices[i]);v=solver.verify(int(i),k)
        checks.append((int(i),k,v))
        check_time()
    winners={key:top(key,items) for key,items in groups.items()}
    for key,items in [('alternative_simple',sorted(simple)),('alternative',list(range(len(ORDERS))))]:
        winners[key]=alternative(key,items)
    def difference(left,right):
        x,y=winners[left],winners[right]
        if x is None or y is None:return None
        return {k:x[k]-y[k] for k in ('minimum','average','absolute')}
    cmp=difference('feasible','simple')
    fee=difference('feasible','original')
    gain=cmp is not None and cmp['minimum']>=.005 and cmp['average']>=-.005
    recovered=fee is not None and min(fee['minimum'],fee['average'])>=-.05
    metric_ok=source['within_tolerance']
    results=dict(when=stamp(),layout=source['layout'],orders=len(ORDERS),representatives=128,
        count={k:len(v) for k,v in groups.items()},worst_vs_simple=cmp,feasible_vs_original=fee,
        alternative_vs_original=difference('alternative','original'),
        recovered=recovered,advantage=gain,within_tolerance=metric_ok,controls=checks,fft_error=error,
        winners=winners,decisions=solver.decisions,orbits=solver.orbits,cpu=time.process_time()-clock,
        memory=process.memory_info().rss)
    check_time()
    with (REPORT/'O9_orders.csv').open('w',newline='') as f:
        out=csv.writer(f);out.writerow(['id','order_0_based','rotation','simple','minimum','mean_rel','mean_abs','stored','common','feasible'])
        sets=[set(v) for v in [directly,turned,feasible]]
        for i,k in enumerate(choices):
            out.writerow([i,' '.join(str(v) for v in ORDERS[i]),k,int(i in simple),low[i,k],avg[i,k],absolute[i,k],*[int(i in group) for group in sets]])
    (REPORT/'O9_score.json').write_text(json.dumps(results,indent=2,allow_nan=False))
    print(results['count'],results['worst_vs_simple'],results['feasible_vs_original'])
    for k,v in winners.items():
        if v is not None:print(k,v['order_idx'],v['index'],v['feasible'],round(v['minimum'],5),round(v['average'],5))
    print('CPU',results['cpu'],'peak',results['memory'])
if __name__=="__main__":
    if 'controls' in sys.argv:controls()
    else:run()
