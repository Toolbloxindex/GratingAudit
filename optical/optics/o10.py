"""Fixed-count optical sampling comparisons around open-order thresholds."""
from pathlib import Path
import math,time,sys,json
import numpy as np
from optics.data import REPORT,STORE,orient,library,substrate,stamp,sha
ROOT=REPORT/'O10';ROOT.mkdir(exist_ok=True)
LOCK=REPORT/'O10_lock.json'
ANCHORS=list(range(450,651,20))
SETTINGS=[(5,'f64'),(6,'f64'),(7,'f32')]
def load(p):return json.loads(Path(p).read_text())
def files():
    src=[Path('optics')/f'{name}.py' for name in ('o10','o5','o1','data','benchmark','modal')]
    # O5_lock already identifies the original O1 archive. Fresh timing and
    # memory measurements make O1_score.json machine-dependent on replay.
    docs=[REPORT/name for name in ('O10.md','O5_lock.json')]
    return {f.as_posix():sha(f.read_bytes()) for f in src+docs}
def freeze():
    if LOCK.exists() or list(ROOT.glob('*.json')):raise FileExistsError('O10 receipts already exist')
    LOCK.write_text(json.dumps(dict(when=stamp(),files=files(),grids=grids(),thresholds=edges()),indent=2))
    print('frozen',sha(LOCK.read_bytes()))
def guard():
    reg=load(LOCK)
    assert reg['files']==files() and reg['grids']==grids()
def edges():
    result={}
    for medium in ('air','silica'):
        for m in range(12):
            for l in range(2):
                if not m and not l:continue
                k=math.hypot(m/3.2,l/.4)
                def sign(w):
                    return k*w-(1. if medium=='air' else substrate(w))
                left,right=.45,.65
                if sign(left)*sign(right)>0:continue
                for _ in range(55):
                    center=(left+right)/2
                    if sign(center)>0:right=center
                    else:left=center
                nm=round((left+right)*500,8)
                result.setdefault(nm,[]).append([medium,m,l])
    assert len(result)==11 and result[640.]==[['air',5,0]]
    return dict(sorted(result.items()))
def grids():
    knots=edges()
    blocks=dict(threshold=[round(w+d,8) for w in knots for d in (-.5,.5)],
        uniform=[round(450+(j+.5)*200/22,8) for j in range(22)],
        midpoint=[x if x!=640 else 639.875 for x in range(460,641,20)])
    all_points=ANCHORS+sum(blocks.values(),[])
    # Each control has its own full count. The two uniform controls share
    # 500 and 600 nm. Their identical numerical observations are reused.
    assert len(all_points)==65 and len(set(all_points))==63
    assert set(blocks['uniform'])&set(blocks['midpoint'])=={500,600}
    assert not set(knots)&set(all_points)
    return blocks
def fifth(field,wl):
    from optics.modal import CIRCULAR
    amp=field['amplitudes']@CIRCULAR
    n0=substrate(wl);ex,ey=np.split(amp,2)
    orders=field['orders'].tolist()
    def one(m):
        j=orders.index([m,0]);kx=m*wl/3.2
        if abs(kx)>=1:return np.zeros(2)
        kz=math.sqrt(1.-kx*kx)
        return (np.abs(ex[j])**2/kz+np.abs(ey[j])**2*kz)/n0
    np.testing.assert_allclose(one(1),field['absolute'],atol=2e-6,rtol=0.)
    return np.stack((one(-5),one(5)))
def measure(rad,prec,nm,q):
    name=f'{rad}_{prec}_{float(nm):.8f}_{q}.json'
    f=ROOT/name
    if f.exists():return load(f)
    from optics.o1 import independent,resident
    lib,s=library(24)
    a=orient(lib,0,q)
    t0=time.process_time()
    z=independent(a,nm/1000,s['thickness'],rad,precision=prec)
    err=z['balance']
    if not np.isfinite(err) or err>(1e-3 if prec=='f32' else 1e-6):raise ArithmeticError('energy')
    absq=np.asarray(z['absolute']);rel=np.asarray(z['relative'])
    fm=fifth(z,nm/1000);total=absq/rel
    others=total-absq-fm.sum(axis=0)
    if np.min(others)<-1.e-5:raise ArithmeticError('order residual')
    r=dict(when=stamp(),layout=sha(a.tobytes()),nm=nm,turn=q,rad=rad,terms=z['terms'],precision=prec,
        absolute=absq.tolist(),relative=rel.tolist(),balance=err,air_minus5_plus5=fm.tolist(),
        air_other=others.tolist(),inferred_reflection=(1-total).tolist(),
        cpu=time.process_time()-t0,peak=resident())
    f.write_text(json.dumps(r,allow_nan=False))
    return r
def values(rows):
    return [float(np.mean(d['absolute'])) for d in rows]
def deficits(rows,nm,anchors):
    out=[]
    for q,r in enumerate(rows):
        knots=anchors[q];expected=float(np.interp(nm,ANCHORS,knots))
        unpol=float(np.mean(r['absolute']))
        out.append(dict(nm=nm,turn=q,abs=unpol,minimum_relative=min(r['relative']),
            linear=expected,deficit=expected-unpol,fifth=float(np.mean(np.sum(r['air_minus5_plus5'],axis=0))),
            reflection=float(np.mean(r['inferred_reflection'])),other=float(np.mean(r['air_other']))))
    return out
def run(high=False):
    guard()
    mode='high' if high else 'low'
    controls=grids()
    if high:
        screening=load(REPORT/'O10_low.json')
        picks=screening['nominated']
        chosen=sorted(set([v['nm'] for v in picks.values()]+[639.5,640.5]))
        base=load(REPORT/'O5_score.json')['pairs']['nominal']
    else:
        chosen=sorted(set(sum(controls.values(),[])))
    runs={};cost=0.;peak=0;limit=2100 if high else 900
    for i,(rad,prec) in enumerate(SETTINGS if high else [(3,'f32'),(4,'f32')]):
        def pair(nm):
            nonlocal cost,peak
            if cost>limit:raise TimeoutError('resource review')
            p=[measure(rad,prec,nm,q) for q in (0,1)]
            cost+=sum(v['cpu'] for v in p);peak=max(peak,*[v['peak'] for v in p])
            if cost>limit:raise TimeoutError('resource review')
            return p
        if high:
            a=[]
            for q in (0,1):
                m=base[i][q]
                assert m['wavelengths']==ANCHORS
                assert m['terms']==(615,885,1207)[i]
                a.append(np.mean(m['absolute'],axis=1).tolist())
        else:
            a=np.asarray([values(pair(nm)) for nm in ANCHORS]).T.tolist()
        full={}
        for j,nm in enumerate(chosen):
            r=pair(nm)
            if high:assert all(v['layout']==base[i][q]['layout_sha256'] for q,v in enumerate(r))
            full[nm]=deficits(r,nm,a)
            if j%8==0 or high:print(rad,nm,'abs',np.round(values(r),4),'CPU',round(cost,2),flush=True)
        def select(w):
            entries=[u for nm in w for u in full[nm]]
            nominee=max(entries,key=lambda r:(r['deficit'],-r['nm'],-r['turn']))
            return nominee,dict(minimum_abs=min(v['abs'] for v in entries),minimum_relative=min(v['minimum_relative'] for v in entries))
        if high:
            p={key:full[v['nm']][v['turn']] for key,v in picks.items()}
            minima=None
        else:
            tmp={k:select(w) for k,w in controls.items()}
            p={k:v[0] for k,v in tmp.items()}
            minima={k:v[1] for k,v in tmp.items()}
        runs[rad]=dict(nominated=p,powers=full,reference=a,minimum=minima,
            contrast_at_640=[float(full[nm][1]['abs']-full[nm][0]['abs']) for nm in (639.5,640.5)])
        print(rad,{k:(v['nm'],v['turn'],round(v['deficit'],5)) for k,v in p.items()},flush=True)
    if high:
        ds={k:[u['nominated'][k]['deficit'] for u in runs.values()] for k in controls}
        passed={k:bool(min(v)>=.05 and abs(v[-1]-v[-2])<=.015) for k,v in ds.items()}
        win=passed['threshold'] and all(a-b>=.01 for k in ('midpoint','uniform') for a,b in zip(ds['threshold'],ds[k]))
        result=dict(nominated=picks,deficits=ds,substantial=passed,threshold_advantage=win)
    else:result=dict(nominated=runs[4]['nominated'])
    output=dict(when=stamp(),mode=mode,series=runs,cpu=cost,peak=peak,**result)
    (REPORT/f'O10_{mode}.json').write_text(json.dumps(output,indent=2,allow_nan=False))
    print(mode,result,cost,peak)
if __name__=='__main__':{'grids':lambda:print(grids()),'freeze':freeze,'low':run,'high':lambda:run(True)}[sys.argv[1]]()
