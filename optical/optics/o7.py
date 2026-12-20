"""Development test of one-step adjoint placement under exact shape constraints."""
from pathlib import Path
import numpy as np,json,sys,time,itertools,psutil,gc,dataclasses
from optics.data import stamp,library,REPORT,sha,orient,WAVES,substrate,eps_tio2
from optics.o0 import summarize
from optics.motion import bounds,moved,projection,spectral,options,agreement
from optics.place import margins,lower_bound
OUT=REPORT/'O7';OUT.mkdir(exist_ok=True)
LOCK=REPORT/'O7_lock.json'
def read(p):return json.loads(Path(p).read_text())
def sources():
    files=['runs/Optics/O7.md','optics/o7.py','optics/motion.py','optics/phase.py','optics/benchmark.py','optics/o0.py','optics/data.py','optics/place.py']
    return {f:sha(Path(f).read_bytes()) for f in files}
def freeze():
    if LOCK.exists() or any(OUT.iterdir()):raise FileExistsError(LOCK)
    LOCK.write_text(json.dumps(dict(when=stamp(),files=sources()),indent=2))
    print('frozen',sha(LOCK.read_bytes()))
def guard():
    if read(LOCK)['files']!=sources():raise ValueError("protocol changed")
def peak():
    mem=psutil.Process().memory_info()
    p=max(mem.rss,getattr(mem,'peak_wset',0))
    if p>1_800_000_000:raise MemoryError('budget')
    return int(p)

class Field:
    def __init__(self,h):
        from optics.benchmark import torch,sr
        self.torch=torch;self.h=h
        cfg=dataclasses.replace(sr.DEFAULT,factorization='normal',fused_kernels=False,handwritten_backward=False)
        stack=sr.Stack(period_um=(3.2,.4),thickness_um=h,density_shape=(640,80),fourier_orders=(24,3),
            eps_design=eps_tio2(.45),eps_fill=1.,eps_in=substrate(.45)**2,eps_out=1.,truncation='circular')
        self.forward=sr.RCWAForward(stack=stack,rays=(sr.Ray(0.,0.,1.),),wavelengths_nm=(450.,),device='cpu',dtype=torch.complex128,config=cfg)
        self.target=stack.order_list().index((1,0))
        self.terms=len(stack.order_list())
        self.balance=0.
    def value(self,a,grad=False):
        x=self.torch.tensor(a.reshape(640,80).copy(),dtype=self.torch.float64,requires_grad=grad)
        t,r=self.forward.efficiencies([(x,self.h)])
        loss=float((t.sum(dim=1)+r.sum(dim=1)-1.).detach().abs().max())
        self.balance=max(self.balance,loss)
        if not np.isfinite(loss) or loss>1.e-6:raise ArithmeticError('energy mismatch')
        target=t[0,self.target]
        value=float(target.mean().detach())
        if not 0<=value<=1:raise ArithmeticError('power mismatch')
        out=target.detach().cpu().numpy()
        if grad:
            derivative=self.torch.autograd.grad(target.mean(),x)[0].detach().cpu().numpy()
            if not np.all(np.isfinite(derivative)):raise ArithmeticError('nonfinite gradient')
            peak()
            return value,out,derivative
        peak()
        return value,out

def gradient(q):
    file=OUT/f'gradient_{q}.json'
    if file.exists():return read(file)
    lib,s=library(24)
    cells=np.rot90(lib,q,axes=(1,2)).copy()
    a=cells.reshape(640,80).astype('f8')
    field=Field(s['thickness'])
    cpu=time.process_time();t=time.perf_counter()
    v0,u,g=field.value(a,True)
    base=read(REPORT/f'benchmark_24_0_{q}_0_normal_cpu_f64_1_circular_3.json')
    ref=float(np.mean(base['absolute'][0]))
    if abs(ref-v0)>1.e-6:raise ValueError("unpolarized linear solve mismatch")
    _,shift=field.value(np.roll(a,(2,3),axis=(0,1)))
    common=float(np.abs(shift-u).max())
    direction=np.random.default_rng(20261220+q).choice([-1.,1.],size=a.shape)
    # Strictly a numerical derivative audit at the binary field, not a realizable mask.
    projected=float(np.sum(g*direction))
    checks=[]
    for h in (1.e-4,5.e-5):
        xp,_=field.value(a+h*direction);xm,_=field.value(a-h*direction)
        est=(xp-xm)/(2*h)
        checks.append(dict(step=h,estimated=est,predicted=projected,error=abs(est-projected)))
    passed=common<1.e-5 and all(c['error']<=max(1.e-6,.01*abs(c['estimated'])) for c in checks)
    partial=dict(when=stamp(),turn=q,baseline=v0,linear=u.tolist(),common_error=common,gradient_check=checks,passed=passed)
    (OUT/f'control_{q}.json').write_text(json.dumps(partial,indent=2))
    if not passed:raise ArithmeticError('gradient control')
    raw=projection(g,cells)
    diag=spectral(g,cells)
    lo,hi=bounds(cells)
    actual=np.zeros_like(raw);experiments=[]
    for i,axis in itertools.product(range(8),range(2)):
        gain=[]
        for sign in (-1,1):
            if not lo[i,axis]<=sign<=hi[i,axis]:continue
            move=np.zeros((8,2),dtype='i4');move[i,axis]=sign
            trial=moved(cells,move)
            value,_=field.value(trial)
            gain.append((value-v0)/sign)
            experiments.append(dict(cell=i,axis=axis,sign=sign,power=value,mask_sha256=sha(trial.tobytes())))
        if gain:actual[i,axis]=np.mean(gain)
    can=lo!=hi
    corr=lambda pred:agreement(actual[can],pred[can])
    record=partial|dict(terms=field.terms,measurements=experiments,actual=actual.tolist(),raw=raw.tolist(),spectral=diag.tolist(),
        agreement=dict(raw=corr(raw),projected=corr(raw-raw.mean(axis=0)),spectral=corr(diag-diag.mean(axis=0))),
        energy=field.balance,cpu=time.process_time()-cpu,seconds=time.perf_counter()-t,peak=peak())
    file.write_text(json.dumps(record,indent=2))
    print('gradient',q,v0,checks,common,record['agreement'],record['cpu'],record['peak'],flush=True)
    return record

def solve(cells,h,rad):
    from optics.benchmark import independent
    a=cells.reshape(640,80)
    digest=sha(a.tobytes())
    file=OUT/f'coupled_{rad}_{digest[:20]}.json'
    if file.exists():
        r=read(file);assert r['mask_sha256']==digest
        return r
    cpu=time.process_time();t=time.perf_counter()
    assert lower_bound(cells)*5>=60
    measures=[]
    for wl in WAVES:
        f=independent(a,wl,h,rad,method='normal',precision='f32')
        if not np.all(np.isfinite(f['absolute']+f['relative'])) or f['balance']>.001:raise ArithmeticError("failed field")
        measures.append(f)
    r=summarize([m['relative'] for m in measures],[m['absolute'] for m in measures])
    r.update(when=stamp(),rad=rad,terms=measures[0]['terms'],mask_sha256=digest,energy=max(y['balance'] for y in measures),
        height=h,precision='f32',solver='SPECTRA-RCWA CPU 1.7.4',cpu=time.process_time()-cpu,seconds=time.perf_counter()-t,peak=peak())
    file.write_text(json.dumps(r,indent=2))
    del measures
    return r
def prepare(q):
    lib,s=library(24);A=read(REPORT/'O7_phase.json')
    assert A['source_sha256']==s['mask_sha256']
    cells=np.rot90(lib,q,axes=(1,2)).copy()
    J=np.asarray(A['real'])+1j*np.asarray(A['imag'])
    # A common rotation preserves the objective of this rigid-phase proxy,
    # including after arbitrary scalar phase corrections to each cell.
    g=gradient(q)
    plans,score=options(cells,J,np.asarray(g['raw']),np.asarray(g['actual']),q)
    return cells,plans,score,g['cpu']
def run(high=False):
    guard()
    lib,s=library(24)
    phase=read(REPORT/'O7_phase.json')
    low=read(REPORT/'O7_score.json') if high else None
    data={};cost=0. if high else phase['cpu'];limit=1200 if high else 450
    inputs={}
    for q in (0,1):
        inputs[q]=prepare(q)
        if not high:cost+=inputs[q][-1]
    charged=set()
    for rad in ((4,5) if high else (3,)):
        rows=[]
        for q in (0,1):
            cells,plans,proxy,_=inputs[q]
            for label,d in plans.items():
                if high and label.startswith('random') and label!=low['best_random'][str(q)]:continue
                if cost>limit:raise TimeoutError("resource review")
                trial=moved(cells,d)
                z=solve(trial,s['thickness'],rad)
                key=rad,z['mask_sha256']
                if key not in charged:cost+=z['cpu'];charged.add(key)
                rows.append(dict(turn=q,label=label,deltas=d.tolist(),score=z['unpol_min_abs'],mean=z['mean_abs'],
                         red=float(np.mean(z['absolute'][-1])),minimum_relative=z['min_rel'],hash=z['mask_sha256'],proxy=proxy))
                print(rad,q,label,round(rows[-1]['score'],5),round(rows[-1]['mean'],5),round(cost,1),flush=True)
        best=lambda name:max((z for z in rows if z['label']==name),key=lambda z:z['score'])
        proposed=best('proposed') if not high else next(z for z in rows if z['label']=='proposed' and z['turn']==low['orientation'])
        b=best('base');phase_best=best('phase')
        db=proposed['score']-b['score'];dp=proposed['score']-phase_best['score']
        dm=proposed['mean']-b['mean'];dr=proposed['red']-b['red']
        random=[z for z in rows if z['label'].startswith('random')]
        data[rad]=dict(rows=rows,orientation=proposed['turn'],gain=db,phase_gain=dp,mean_gain=dm,red_gain=dr,
            passes=bool(db>=.01 and dp>=.01 and dm>=-.005 and dr>=-.01),
            median_random=float(np.median([z['score'] for z in random])),best_random=max(z['score'] for z in random))
    out=dict(when=stamp(),cpu=cost,peak=peak(),series=data,passed=all(k['passes'] for k in data.values()))
    if not high:
        out.update(orientation=proposed['turn'],best_random={str(q):max([z for z in random if z['turn']==q],key=lambda x:x['score'])['label'] for q in (0,1)})
    file=REPORT/('O7_high.json' if high else 'O7_score.json')
    file.write_text(json.dumps(out,indent=2))
    print('result',out['passed'],cost)
if __name__=="__main__":{'freeze':freeze,'low':run,'high':lambda:run(True)}[sys.argv[1]]()
