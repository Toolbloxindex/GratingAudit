"""Exact geometric placement after the initial O3 audit, with fresh certificates."""
from pathlib import Path
import numpy as np,json,csv,psutil,time,sys
from optics.placement2d import Placement,build,dense2,verify
from optics.o3 import guard,held,direct,ROOT
from optics.data import stamp,library,STORE,REPORT,DEV,sha
from optics.clearance import ruler
from optics.place import layouts
SAVE=REPORT/'O3c';SAVE.mkdir(exist_ok=True)
def exact_check(v,t):
    g=direct(v)
    assert abs(g['gap_nm']-5*np.sqrt(t))<1e-8
    return g
def legacy(lib):
    rows={}
    for k,(a,p) in layouts(lib)[0].items():
        sq=int(round((direct(a)['gap_nm']/5)**2))
        plan=[(int(p['quarter']+2*f),int(x),0) for f,x in zip(p['half'],p['delta'])]
        assert np.array_equal(a,build(lib,plan))
        rows[k]=(sq,plan)
    return rows
def calculate(i,row):
    start=time.process_time()
    lib,source=library(i)
    old=legacy(lib)
    def pick(keys):
        return max([old[k] for k in keys],key=lambda t:t[0])
    def solve(turns,seed):
        attempt=Placement(lib,turns)
        sq,plan=seed
        if sq<attempt.limit:
            actual,candidate=attempt.solve(sq)
            assert actual>=sq
            if actual>sq:sq=actual;plan=candidate
        assert sq<=attempt.limit
        assert attempt.feasible(sq+1) is None
        a=build(lib,plan)
        assert all(q in turns for q,x,y in plan)
        witness=exact_check(a,sq)
        return dict(score=sq,cap=attempt.limit,exact_nm=5*float(np.sqrt(sq)),width_count=attempt.states[0].count,
            queries=attempt.evals,plan=plan,witness=witness,layout_sha256=sha(a.tobytes()))
    per=[solve((q,q+2),pick([k for k in old if k.endswith(str(q))])) for q in (0,1)]
    best=max(per,key=lambda d:d['score'])
    any_q=solve((0,1,2,3),(best['score'],best['plan']))
    assert abs(max(z['cap'] for z in per)-(row['upper']/5)**2)<1e-8
    assert abs(any_q['cap']-(row['optimistic']/5)**2)<1e-8
    best_gap=best['exact_nm'];any_gap=any_q['exact_nm']
    solids={}
    for d in (best,any_q):
        key=d['layout_sha256']
        if key not in solids:
            a=build(lib,d['plan'])
            wd=ruler.minimum_length_scale(a.reshape(640,80).astype(bool),periodic=(True,True))
            solids[key]=[int(y)*5 for y in wd]
        d['feature_nm']=solids[key]
    result=dict(idx=i,development=i in DEV,minimum=row['minimum'],stored=row['as_stored'],simple=row['best_simple'],
        old=row['best_any'],certificate=best_gap,upper=row['upper'],unrestricted=any_gap,
        upper_unrestricted=row['optimistic'],gap_shortfall=row['minimum']-best_gap,
        gap_recovery=best_gap-row['best_simple'],unrestricted_gain=any_gap-best_gap,
        periodic_witness=min(best['feature_nm']),unrestricted_witness=min(any_q['feature_nm']))
    return dict(when=stamp(),summary=result,per_turn=per,unrestricted=any_q,
        cpu=time.process_time()-start,memory=psutil.Process().memory_info().rss)
def check_random():
    rng=np.random.default_rng(815)
    n=0
    for i in [*DEV,*held()]:
        if not (STORE/f'{i}.json').exists():continue
        lib,_=library(i)
        m=Placement(lib,(0,1,2,3))
        for _ in range(3):
            edge=m.edges[int(rng.integers(8))]
            picks=[];pointers=[]
            for a in [edge.a,edge.b]:
                j=int(rng.integers(len(a.y)));x=int(rng.integers(a.lo[j],a.hi[j]+1))
                picks.append(a.choice(j,x));pointers.append((j,x))
            pos=m.edges.index(edge)
            pair=np.stack([lib[(m.start+pos+k)%8] for k in (0,1)])
            a,b=build(pair,picks)
            # Direct dense comparison is on boundary pixels, independent
            # from row-wise silhouettes and the corner tree.
            from optics.clearance import gap,boundary
            left,right=boundary(a),boundary(b)
            g=min(gap(left,right,np.array([80,80*q]))[0] for q in (-1,0,1))
            sq=int(round((g/5)**2))
            (j,x),(k,y)=pointers
            assert y-x>=edge.rise(sq)[j,k] and y-x<edge.rise(sq+1)[j,k]
            n+=1
    print(n,'full-scale random boundary controls passed',flush=True)
def run():
    guard()
    bounds=json.loads((REPORT/'O3b_score.json').read_text())['results']
    results=[]
    for source in bounds:
        row=source['row'];i=row['idx']
        f=SAVE/f'{i}.json'
        if f.exists():r=json.loads(f.read_text())
        else:
            r=calculate(i,row)
            f.write_text(json.dumps(r,indent=2))
        results.append(r);u=r['summary']
        if r['memory']>1_000_000_000:raise MemoryError('budget')
        print(i,*(round(u[k],2) for k in ('simple','old','certificate','unrestricted','periodic_witness')),round(r['cpu'],2),flush=True)
    records=[r['summary'] for r in results]
    with (REPORT/'O3c_rows.csv').open('w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=records[0]);out.writeheader();out.writerows(records)
    def score(l):
        return dict(n=len(l),shortage=sum(q['gap_shortfall']>=10 for q in l),
            under_nominal=sum(q['gap_shortfall']>0 for q in l),
            no_rotation_repair=sum(q['minimum']-q['unrestricted']>=10 for q in l),
            direct_gain=sum(q['gap_recovery']>=10 for q in l),
            quarter_gain=sum(q['unrestricted_gain']>=10 for q in l),
            old_tight=sum(abs(q['old']-q['certificate'])<1e-8 for q in l),
            upper_tight=sum(abs(q['upper']-q['certificate'])<1e-8 for q in l))
    eligible=[r for r in records if not r['development']]
    summary=dict(when=stamp(),all=score(eligible),high=score([r for r in eligible if r['minimum']>=70]),
         cpu=sum(x['cpu'] for x in results),peak=max(x['memory'] for x in results))
    print(summary)
    (REPORT/'O3c_score.json').write_text(json.dumps(summary,indent=2))
if __name__=="__main__":
    if 'audit' in sys.argv:run()
    else:verify();check_random()
