"""Development test of a symmetry-aware half-turn screen on one local tie."""
from pathlib import Path
import numpy as np,json,sys,time,itertools,psutil,gc
from optics.data import stamp,library,REPORT,sha,orient,WAVES
from optics.place import margins,lower_bound
from optics.symmetry import states,choose,assess,grades
from optics.o0 import summarize

OUT=REPORT/'O6';OUT.mkdir(exist_ok=True)
LOCK=REPORT/'O6_lock.json'
SEED=20261220
def group(q):
    lib,_=library(24)
    return states(np.rot90(lib,q,axes=(1,2)))
def protocol():
    src=['runs/Optics/O6.md','optics/symmetry.py','optics/o6.py','optics/benchmark.py','optics/o0.py','optics/data.py','optics/place.py']
    groups=[]
    for q in (0,1):
        g=group(q);reps=g['reps']
        groups.append(dict(turn=q,**g,selected=[reps[i] for i in choose(g)],checks=[reps[0],reps[len(reps)//2],reps[-1]]))
    return dict(files={p:sha(Path(p).read_bytes()) for p in src},groups=groups,seed=SEED)
def freeze():
    if LOCK.exists() or any(OUT.iterdir()):raise FileExistsError(LOCK)
    g=protocol()
    LOCK.write_text(json.dumps(dict(when=stamp(),plan=g),indent=2))
    print([(d['swap'],len(d['reps']),len(d['selected'])) for d in g['groups']])
def verify_lock():
    plan=read(LOCK)['plan']
    assert protocol()==plan
    return plan
def read(p):return json.loads(Path(p).read_text())
def solve(q,turn,rad):
    f=OUT/f'{rad}_{q}_{turn}.json'
    if f.exists():return read(f)
    from optics.benchmark import independent
    lib,s=library(24)
    a=orient(lib,0,q,turn)
    cells=a.reshape(8,80,80)
    assert np.all(cells.sum(axis=(1,2))==lib.sum(axis=(1,2)))
    assert min(min(margins(b)) for b in cells)>=6
    assert lower_bound(cells)*5>=60
    t=time.perf_counter();cpu=time.process_time();measure=[]
    for wl in WAVES:
        r=independent(a,wl,s['thickness'],rad,method='normal',precision='f32')
        if not np.all(np.isfinite(r['absolute']+r['relative'])) or r['balance']>.001:raise ArithmeticError('energy failure')
        measure.append(r)
    p=summarize([r['relative'] for r in measure],[r['absolute'] for r in measure])
    mem=psutil.Process().memory_info()
    p.update(when=stamp(),idx=24,turn=q,half=turn,layout_sha256=sha(a.tobytes()),precision='f32',radius=rad,
        solver='SPECTRA 1.7.4 CPU',terms=r['terms'],balance=max(z['balance'] for z in measure),
        peak=max(mem.rss,getattr(mem,'peak_wset',0)),seconds=time.perf_counter()-t,cpu=time.process_time()-cpu)
    if p['peak']>1_800_000_000:raise MemoryError('budget')
    f.write_text(json.dumps(p,indent=2))
    return p
def mirror_check(g):
    q=g['turn'];dx=g['swap']
    result=[]
    assert g['reflectable']
    for i in g['checks']:
        a=solve(q,i,3);b=solve(q,i^dx,3)
        worst=float(max(np.max(np.abs(np.array(a[k])-np.array(b[k])[:,::-1])) for k in ('absolute','relative')))
        result.append(dict(turn=q,mask=i,mirror=i^dx,error=worst))
    return result
def coarse():
    plan=verify_lock()
    checks=[r for g in plan['groups'] for r in mirror_check(g)]
    (REPORT/'O6_mirror.json').write_text(json.dumps(checks,indent=2))
    print('mirror',max(d['error'] for d in checks),flush=True)
    if max(d['error'] for d in checks)>.001:raise ArithmeticError("reflection control")
    costs={};peaks=[];groups=[]
    for g in plan['groups']:
        q=g['turn']
        order=g['selected']+[a for a in g['reps'] if a not in g['selected']]
        rows={}
        for i,k in enumerate(order):
            r=solve(q,k,3);rows[k]=r;costs[(q,k)]=r['cpu'];peaks.append(r['peak'])
            if sum(costs.values())>1500:raise TimeoutError("coarse budget")
            if i%24==0 or i==len(order)-1:
                print(q,i+1,len(order),'CPU',round(sum(costs.values()),2),'peak',max(peaks),flush=True)
        for k in g['checks']:
            r=solve(q,k^g['swap'],3);costs[(q,r['half'])]=r['cpu']
        y=np.array([rows[i]['absolute'] for i in g['reps']])
        a=assess(g,y)
        d=grades(y)
        rng=np.random.default_rng(SEED+q)
        # Match the direct common switch as one of each 40 draws.
        attempts=[]
        for _ in range(200):
            subset=np.concatenate(([0],rng.choice(np.arange(1,len(d)),size=min(len(d)-1,39),replace=False)))
            j=int(subset[np.argmax(d[subset])])
            attempts.append((float(d[j]),int(g['reps'][j])))
        attempts.sort()
        a['random']=dict(median=float(np.median([r[0] for r in attempts])),median_lower=dict(score=attempts[99][0],mask=attempts[99][1]))
        a.update(turn=q,total=g['total'],distinct=len(g['reps']),swap=g['swap'])
        groups.append(a)
    codes=lambda key:[(g['turn'],int(key(g)['mask'])) for g in groups]
    selected={k:codes(fn) for k,fn in {
        'base':lambda g:g['base'],'direct':lambda g:g['offered'],'linear':lambda g:g['linear']['chosen'],
        'pairwise':lambda g:g['pairwise']['chosen'],'exhaustive':lambda g:g['best'],'random':lambda g:g['random']['median_lower']}.items()}
    # Decide the recommended orientation by predicted score, without using the
    # exhaustive truth. Its audited regret uses the true post-selection score.
    q=max(range(2),key=lambda j:groups[j]['pairwise']['forecast'])
    recommended=selected['pairwise'][q]
    regret=max(g['best']['score'] for g in groups)-groups[q]['pairwise']['chosen']['score']
    ok=all(g['pairwise']['r2']>=.7 for g in groups) and regret<=.005
    out=dict(when=stamp(),checks=checks,groups=groups,selected=selected,recommended=recommended,regret=regret,
        passed=ok,cpu=sum(costs.values()),peak=max(peaks),solves=len(costs))
    (REPORT/'O6_score.json').write_text(json.dumps(out,indent=2))
    print('verdict',ok,regret,recommended,selected,'CPU',sum(costs.values()))
def high():
    verify_lock()
    src=read(REPORT/'O6_score.json')
    if max(x['error'] for x in src['checks'])>.001:raise ArithmeticError('reflection')
    pairs=sorted({tuple(x) for v in src['selected'].values() for x in v})
    total=0.;series=[]
    for rad in (4,5):
        cases={}
        for q,j in pairs:
            if total>1200:raise TimeoutError('high budget')
            r=solve(q,j,rad);total+=r['cpu'];cases[(q,j)]=r
            print(rad,q,j,'min',round(r['min_abs'],6),'mean',round(r['mean_abs'],6),'CPU',round(total,1),flush=True)
        base=max((cases[(q,0)] for q in (0,1)),key=lambda a:a['min_abs'])
        def comparison(pair):
            t=cases[tuple(pair)]
            delta=t['min_abs']-base['min_abs']
            mean=t['mean_abs']-base['mean_abs']
            red=float(np.mean(t['absolute'][-1])-np.mean(base['absolute'][-1]))
            return dict(code=pair,worst=t['min_abs'],minimum_relative=t['min_rel'],unpol=t['unpol_min_abs'],
                gain=delta,mean_gain=mean,red_gain=red,passes=delta>=.01 and mean>=-.005 and red>=-.01)
        ranked={tag:[comparison(pair) for pair in both] for tag,both in src['selected'].items()}
        series.append(dict(rad=rad,all=ranked,proposal=comparison(src['recommended'])))
    out=dict(when=stamp(),cpu=total,passed=all(s['proposal']['passes'] for s in series),series=series)
    (REPORT/'O6_high.json').write_text(json.dumps(out,indent=2))
    print('high result',out['passed'],total)
if __name__=="__main__":{'freeze':freeze,'coarse':coarse,'high':high}[sys.argv[1]]()
