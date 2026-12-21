"""Frozen coupled-field test of row 26 versus the best simple spacing repair."""
from pathlib import Path
import numpy as np
import json,time,sys,gc
from optics.data import REPORT,library,orient,stamp,sha

ROOT=REPORT/'O9b';ROOT.mkdir(exist_ok=True)
LOCK=REPORT/'O9b_lock.json'
WAVES=list(range(450,651,20))
PRIMARY=['original','feasible']
def read(p):return json.loads(Path(p).read_text())
def inputs():
    source=read(REPORT/'O9_score.json')
    assert source['within_tolerance'] and not source['advantage'] and not source['recovered']
    cases=source['winners']
    assert all(cases[k]['order_idx']==2 and cases[k]['index']==0 for k in ('simple','feasible','alternative','alternative_simple'))
    assert cases['original']['order_idx']==0 and cases['original']['index']==0
    return cases
def layout(key,q):
    lib,s=library(26)
    opt=inputs()[key]
    assert opt['chosen']['plan']==[[0,0,0]]*8
    a=orient(lib[opt['order']],0,q)
    if q==0:assert sha(a.tobytes())==opt['chosen']['layout_sha256']
    return a,s['thickness']
def files():
    src=[Path('optics')/f'{name}.py' for name in ('o9b','o1','data','o0','benchmark','modal','o3')]
    docs=[REPORT/name for name in ('O9b.md','O9.md','O9_geometry.md','O9_lock.json','O9a_lock.json')]
    return {f.as_posix():sha(f.read_bytes()) for f in src+docs}
def geometry():
    from optics.o3 import direct
    from optics.place import margins
    out=[]
    for key in PRIMARY:
        for q in (0,1):
            a,h=layout(key,q)
            cells=a.reshape(8,80,80)
            gap=direct(cells)
            assert all(min(margins(b))>=6 for b in cells)
            assert (gap['gap_nm']>=80)==(key=='feasible' and q==0)
            out.append(dict(order=inputs()[key]['order'],label=key,q=q,mask=sha(a.tobytes()),height=h,gap=gap))
    return out
def freeze():
    if LOCK.exists() or list(ROOT.glob('*.json')):raise FileExistsError('O9b files exist')
    g=geometry();f=REPORT/'O9_score.json'
    LOCK.write_text(json.dumps(dict(when=stamp(),files=files(),source_report_sha256=sha(f.read_bytes()),waves=WAVES,geometry=g),indent=2))
    print('locked',sha(LOCK.read_bytes()),[v['gap']['gap_nm'] for v in g])
def guard():
    reg=read(LOCK)
    assert reg['files']==files() and reg['waves']==WAVES and reg['geometry']==geometry()
    return reg
def evaluate(key,q,rad,nm,precision='f32',factor=1):
    f=ROOT/f'{key}_{q}_{rad}_{nm}_{precision}_{factor}.json'
    a,h=layout(key,q);digest=sha(a.tobytes())
    if f.exists():
        r=read(f)
        assert r['layout_sha256']==digest and r['height']==h and r['wavelength_nm']==nm
        return r
    from optics.o1 import independent,resident
    start=time.process_time();wall=time.perf_counter()
    x=independent(a,nm/1000,h,rad,precision=precision,subdivision=factor)
    peak=resident()
    arrays=x['absolute']+x['relative']+[x['balance']]
    err=.001 if precision=='f32' else .000001
    if not np.all(np.isfinite(arrays)) or x['balance']>err:raise ArithmeticError('energy')
    row=dict(when=stamp(),label=key,q=q,layout_sha256=digest,height=h,wavelength_nm=nm,
        precision=precision,subdivision=factor,terms=x['terms'],balance=x['balance'],absolute=x['absolute'],relative=x['relative'],
        cpu=time.process_time()-start,seconds=time.perf_counter()-wall,peak=peak)
    f.write_text(json.dumps(row,allow_nan=False))
    del x;gc.collect()
    return row
def aggregate(rows):
    from optics.o0 import summarize
    m=summarize([r['relative'] for r in rows],[r['absolute'] for r in rows])
    assert len({r['layout_sha256'] for r in rows})==1 and [r['wavelength_nm'] for r in rows]==WAVES
    return dict(**m,layout_sha256=rows[0]['layout_sha256'],terms=rows[0]['terms'],balance=max(r['balance'] for r in rows),
        peak=max(r['peak'] for r in rows),cpu=sum(r['cpu'] for r in rows))
def compare(a,b):
    keys=('min_rel','unpol_min_abs','mean_abs','mean_rel')
    d={k:b[k]-a[k] for k in keys}
    delta=np.asarray(b['absolute'])-np.asarray(a['absolute'])
    d.update(per_color_abs=delta.mean(axis=1).tolist(),worst_single_abs=float(delta.min()))
    return d
def main():
    reg=guard()
    ledger={};all_data={};changes={};turned={}
    primary_time=0.
    def measure(*args,**kwargs):
        if sum(ledger.values())>3500:raise TimeoutError('review required')
        v=evaluate(*args,**kwargs)
        k=(v['layout_sha256'],v['terms'],v['wavelength_nm'],v['precision'],v['subdivision'])
        ledger[k]=v['cpu']
        if sum(ledger.values())>3500:raise TimeoutError('review required')
        return v
    for rad in (4,5,6,7):
        a=[]
        for q in ((0,1) if rad<=5 else (0,)):
            both=[]
            for key in PRIMARY:
                rows=[]
                for nm in WAVES:
                    v=measure(key,q,rad,nm);rows.append(v)
                    print(rad,q,key,nm,round(float(np.mean(v['absolute'])),5),round(sum(ledger.values()),1),flush=True)
                both.append(aggregate(rows))
            a.append(both)
        all_data[rad]=a
        changes[rad]=compare(*a[0])
        if rad<=5:turned[rad]=compare(*a[1])
        print('change',rad,changes[rad],flush=True)
        if rad==5:
            precision_errors=[];pixel_errors=[]
            def power(v):return np.array(v['absolute']+v['relative'])
            for nm in (450,630,650):
                raw=[power(measure(key,0,5,nm)) for key in PRIMARY]
                precise=[power(measure(key,0,5,nm,precision='f64')) for key in PRIMARY]
                precision_errors.append(float(np.max(np.abs(np.asarray(raw)-precise))))
                if nm!=630:
                    fine=[power(measure(key,0,5,nm,factor=2)) for key in PRIMARY]
                    pixel_errors.append(float(np.max(np.abs((raw[1]-raw[0])-(fine[1]-fine[0])))))
            controls=dict(when=stamp(),precision=precision_errors,quadrature=pixel_errors,
                passed=max(precision_errors)<=.001 and max(pixel_errors)<=.01,cpu=sum(ledger.values()))
            (REPORT/'O9b_controls.json').write_text(json.dumps(controls,indent=2))
            if not controls['passed']:raise ArithmeticError('resolution controls failed')
            print('controls',controls,flush=True)
    loss=[changes[r]['min_rel'] for r in (5,6,7)]
    verdict=max(loss)<=-.05 and abs(loss[-2]-loss[-1])<=.015
    output=dict(when=stamp(),geometry=reg['geometry'],waves=WAVES,series=all_data,change=changes,
        ineligible_turned_control=turned,controls=controls,substantial_loss=verdict,
        solves=len(ledger),cpu=sum(ledger.values()),peak=max(v['peak'] for pairs in all_data.values() for case in pairs for v in case))
    (REPORT/'O9b_score.json').write_text(json.dumps(output,indent=2,allow_nan=False))
    print('substantial loss',verdict,'CPU',output['cpu'],'peak',output['peak'])
if __name__=='__main__':
    if 'freeze' in sys.argv:freeze()
    else:main()
