"""O12 fixed-screen comparison of two repairs and the two unedited templates."""
import gc,json,sys,time
from pathlib import Path
import numpy as np
from optics.data import REPORT,library,orient,sha,stamp
from optics.o3 import direct
from optics.o0 import summarize
from optics.placement2d import build
from optics.place import margins

ROOT=REPORT/'O12'
LOCK=REPORT/'O12_lock.json'
WAVES=[450,550,630,650]
ROWS=[15,31,36]
KEYS=['base','turned','x_area','x_cheap','xy_area','xy_cheap']
RADII={4:385,5:615}
def read(p):return json.loads(Path(p).read_text())
def files():
    src=[Path('optics')/f'{name}.py' for name in ('o12','o11','o3g','o1','data','o0','benchmark','modal','o3','place','placement2d')]
    docs=[REPORT/name for name in ('O12.md','O11.md','O11_lock.json','O3g_score.json','O11_selected.json','O11_zero.json')]
    return {f.as_posix():sha(f.read_bytes()) for f in src+docs}
def layouts(i):
    g=read(REPORT/'O3g_score.json')['rows']
    assert [r['idx'] for r in g]==ROWS
    row=next(r for r in g if r['idx']==i)
    eligible=not row['ambiguous']
    idx=row['index'] if eligible else 0
    d=read(REPORT/('O11_selected.json' if idx else 'O11_zero.json'))
    case=next(r for r in d['rows'] if r['idx']==i)
    assert case['index']==idx and row['target']==80
    source,s=library(i)
    lib=orient(source,idx).reshape(8,80,80)
    assert sha(lib.tobytes())==case['ordered_layout']
    a={}
    summary={}
    for k in KEYS:
        if k in ('base','turned'):
            q=int(k=='turned')
            plan=[[q,0,0]]*8
            ref=case['baselines'][q]
            mask=np.rot90(lib,q,axes=(1,2))
        else:
            ref=case['tests']['adjusted'][k]
            q,plan=ref['common'],ref['plan']
            mask=build(lib,plan)
        assert all(rot in [q,q+2] for rot,x,y in plan)
        assert all(min(margins(b))>=6 for b in mask)
        v=np.ascontiguousarray(mask).reshape(640,80)
        fingerprint=sha(v.tobytes())
        assert fingerprint==ref['layout_sha256']
        gap=direct(mask)['gap_nm']
        assert abs(gap-ref['witness']['gap_nm'])<1.e-10 and gap>=60
        if k not in ('base','turned'):assert gap>=80
        summary[k]=dict(turn=q,layout_sha256=fingerprint,gap_nm=gap,periodic_nm=ref['periodic_nm'],plan=plan)
        a[k]=v
    return dict(idx=i,selector=idx,eligible=eligible,source_selector=row['index'],thickness=s['thickness'],geometry=summary),a
def freeze():
    if LOCK.exists() or (ROOT.exists() and list(ROOT.glob('*.json'))):raise FileExistsError('O12 already locked')
    reg=dict(utc=stamp(),files=files(),waves=WAVES,cases=[layouts(i)[0] for i in ROWS])
    LOCK.write_text(json.dumps(reg,indent=2,allow_nan=False)+'\n')
    print('frozen',sha(LOCK.read_bytes()))
    for r in reg['cases']:
        print(r['idx'],r['selector'],r['eligible'],[(k,v['turn'],v['layout_sha256'][:7]) for k,v in r['geometry'].items()])
def guard():
    reg=read(LOCK)
    assert reg['waves']==WAVES and reg['files']==files() and reg['cases']==[layouts(i)[0] for i in ROWS]
    return reg
def control(x,terms):
    z=np.array(x['absolute']+x['relative']+[x['balance']])
    if not (x['terms']==terms and np.isfinite(z).all() and z.min()>=-1.e-7 and z.max()<=1.001 and z[-1]<=.001):
        raise ArithmeticError('energy, power range or mode count failure')
    if x['peak']>1_900_000_000:raise MemoryError(x['peak'])
def evaluate(case,mask,rad,nm):
    h=case['thickness'];i=case['idx'];d=sha(mask.tobytes())
    f=ROOT/f'{i}_{d[:20]}_{rad}_{nm}.json'
    settings=dict(idx=i,thickness=h,layout_sha256=d,radius=rad,wavelength_nm=nm,precision='f32',subdivision=1,method='normal')
    if f.exists():
        row=read(f)
        assert settings==row['settings']
        control(row,RADII[rad])
        return row
    from optics.o1 import independent,resident
    start=time.process_time();wall=time.perf_counter()
    x=independent(mask,nm/1000.,h,rad,precision='f32')
    row=dict(utc=stamp(),settings=settings,terms=x['terms'],balance=x['balance'],absolute=x['absolute'],relative=x['relative'],
             cpu=time.process_time()-start,wall=time.perf_counter()-wall,peak=resident())
    control(row,RADII[rad])
    f.write_text(json.dumps(row,allow_nan=False)+'\n')
    del x
    gc.collect()
    return row
def aggregate(rows):
    assert [v['settings']['wavelength_nm'] for v in rows]==WAVES
    assert len({v['settings']['layout_sha256'] for v in rows})==1
    stats=summarize([r['relative'] for r in rows],[r['absolute'] for r in rows])
    return dict(**stats,terms=rows[0]['terms'],balance=max(r['balance'] for r in rows))
def damage(ref,b):
    def diff(key):return np.array(b[key])-np.array(ref[key])
    z=diff('absolute')
    metrics=('min_rel','mean_rel','min_abs','mean_abs','unpol_min_abs')
    return dict(rmse=float(np.sqrt((z*z).mean())),max_absolute=float(abs(z).max()),
        max_relative=float(abs(diff('relative')).max()),delta={k:b[k]-ref[k] for k in metrics},
        by_color_unpol=z.mean(axis=1).tolist())
def scoring(case,measurements):
    g=case['geometry']
    for k,v in measurements.items():
        template='turned' if g[k]['turn'] else 'base'
        v['same_template']=damage(measurements[template],v)
        v['initial']=damage(measurements['base'],v)
    summaries={}
    for axis in ['x','xy']:
        area,cheap=(f'{axis}_{rule}' for rule in ['area','cheap'])
        d=measurements[cheap]['same_template']['rmse']-measurements[area]['same_template']['rmse']
        summaries[axis]=dict(cheap_minus_area=d,same_turn=g[area]['turn']==g[cheap]['turn'],
              identical=g[area]['layout_sha256']==g[cheap]['layout_sha256'])
        if summaries[axis]['identical']:assert abs(d)<1.e-12
    return dict(measurements=measurements,differences=summaries)
def selection(case,series):
    out={}
    for axis in ['x','xy']:
        checks=[series[r]['differences'][axis] for r in RADII]
        d=[v['cheap_minus_area'] for v in checks]
        comparable=case['eligible'] and all(v['same_turn'] and not v['identical'] for v in checks)
        gate=comparable and (min(d)>=.005 or max(d)<=-.005)
        out[axis]=dict(cheap_minus_area=d,comparable=comparable,promote=gate)
    return out
def screen():
    t0=time.process_time();t1=time.perf_counter()
    reg=guard()
    ledger={}
    ROOT.mkdir(exist_ok=True)
    stats={i:{} for i in ROWS}
    for rad in RADII:
        for case in reg['cases']:
            i=case['idx'];g=case['geometry'];a=layouts(i)[1]
            measurements={}
            for k in KEYS:
                rows=[]
                for nm in WAVES:
                    sig=(i,g[k]['layout_sha256'],rad,nm)
                    if sig not in ledger:
                        if sum(v['cpu'] for v in ledger.values())>3575 or time.process_time()-t0>3575:
                            raise TimeoutError('screen cap near')
                        ledger[sig]=evaluate(case,a[k],rad,nm)
                    rows.append(ledger[sig])
                measurements[k]=aggregate(rows)
                print('screen',rad,i,k,len(ledger),round(sum(v['cpu'] for v in ledger.values()),2),flush=True)
            stats[i][rad]=scoring(case,measurements)
            print(rad,i,stats[i][rad]['differences'],flush=True)
    promote={c['idx']:selection(c,stats[c['idx']]) for c in reg['cases']}
    output=dict(utc=stamp(),cases=reg['cases'],waves=WAVES,results=stats,follow_up=promote,
                solves=len(ledger),peak=max(v['peak'] for v in ledger.values()),
                cpu=sum(v['cpu'] for v in ledger.values()),wall=sum(v['wall'] for v in ledger.values()),
                final_call_cpu=time.process_time()-t0,final_call_wall=time.perf_counter()-t1)
    if max(output['cpu'],output['final_call_cpu'])>3600:raise TimeoutError('O12 cap reached')
    (REPORT/'O12_score.json').write_text(json.dumps(output,indent=2,allow_nan=False)+'\n')
    print('follow up',promote,flush=True)
    print({k:v for k,v in output.items() if k not in ('cases','results','follow_up')})
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    if sys.argv[1:]==['freeze']:freeze()
    elif sys.argv[1:]==['screen']:screen()
    else:raise ValueError('use freeze or screen')

