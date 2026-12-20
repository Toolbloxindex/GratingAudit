"""O1 one selected development grating, with resource and numerical guards."""
from pathlib import Path
import numpy as np
import time,sys,gc,psutil,json
from optics.benchmark import independent
from optics.data import orient,library,stamp,REPORT,WAVES,sha
from optics.o0 import summarize

def resident():
    inf=psutil.Process().memory_info()
    p=int(max(inf.rss,getattr(inf,'peak_wset',0)))
    if p>1_900_000_000:raise MemoryError(f'working set {p}')
    return p
def run_one(rad,precision,subdivision,swapped):
    if (rad,precision,subdivision)==(5,'f64',1):
        p=REPORT/f'benchmark_24_0_{swapped}_0_normal_cpu_f64_1_circular_5.json'
        if p.exists():return json.loads(p.read_text())
    p=REPORT/f'O1_{rad}_{precision}_{subdivision}_{swapped}.json'
    if p.exists():return json.loads(p.read_text())
    lib,source=library(24)
    a=orient(lib,0,swapped,0)
    t=time.perf_counter();cpu=time.process_time()
    measurements=[]
    for wl in WAVES:
        q=independent(a,wl,source['thickness'],rad,method='normal',precision=precision,subdivision=subdivision)
        if not np.all(np.isfinite(q['relative']+q['absolute'])) or q['balance']>(.001 if precision=='f32' else .000001):
            raise ArithmeticError(str(q['balance']))
        kept={key:q[key] for key in ('relative','absolute','balance','terms')}
        kept.update(wavelength=wl,peak=resident(),elapsed=time.perf_counter()-t,cpu=time.process_time()-cpu)
        with (REPORT/'O1_trace.jsonl').open('a') as f:f.write(json.dumps(dict(when=stamp(),rad=rad,precision=precision,subdivision=subdivision,swapped=swapped,**kept))+'\n')
        measurements.append(kept)
        print(rad,precision,subdivision,swapped,wl,round(float(np.mean(q['absolute'])),5),round(kept['cpu'],2),kept['peak'],flush=True)
    stats=summarize([m['relative'] for m in measurements],[m['absolute'] for m in measurements])
    stats.update(when=stamp(),idx=24,source_sha256=source['mask_sha256'],layout_sha256=sha(a.tobytes()),all90=bool(swapped),radius=rad,
        precision=precision,subdivision=subdivision,terms=measurements[0]['terms'],peak=resident(),balance=max(m['balance'] for m in measurements),
        cpu=time.process_time()-cpu,seconds=time.perf_counter()-t)
    p.write_text(json.dumps(stats,indent=2))
    gc.collect()
    return stats
def maxerr(pair,other,effect):
    vals=[]
    for field in ('absolute','relative'):
        x,y=[np.array([r[field] for r in p]) for p in (pair,other)]
        d=x-y
        if effect:d=d[1]-d[0]
        vals.append(np.max(np.abs(d)))
    return float(max(vals))
def main():
    variants=[(5,'f64',1),(5,'f32',1),(5,'f32',2),(6,'f64',1),(7,'f32',1)]
    pairs=[]
    for j,key in enumerate(variants):
        pairs.append([run_one(*key,flag) for flag in [0,1]])
        if j==1 and maxerr(pairs[0],pairs[1],False)>.001:raise ValueError('precision')
        if j==3 and resident()>1_550_000_000:raise MemoryError('conservative projection')
    exact,fast,sub,high,fine=pairs
    precision=maxerr(exact,fast,False)
    pixel=maxerr(fast,sub,True)
    cases=[exact,high,fine]
    rel=[b['min_rel']-a['min_rel'] for a,b in cases]
    red=[float(np.mean(b['absolute'][2])-np.mean(a['absolute'][2])) for a,b in cases]
    success=min(rel)>.02 and abs(rel[2]-rel[1])<.015 and max(red)<-.04 and abs(red[2]-red[1])<.015 and precision<.001 and pixel<.01
    report=dict(when=stamp(),precision=precision,pixel=pixel,relative_gain=rel,red_gain=red,passed=success,
        cpu_total=sum(z['cpu'] for pair in pairs for z in pair),peak=max(z['peak'] for pair in pairs for z in pair))
    print(report)
    (REPORT/'O1_score.json').write_text(json.dumps(dict(summary=report,variants=variants,pairs=pairs),indent=2))
if __name__=="__main__":main()

