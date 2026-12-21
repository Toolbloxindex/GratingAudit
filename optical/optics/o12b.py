"""O12b. Broadband follow-up, two fixed mask pairs. No search or retuning."""
import csv,gc,json,sys,time,psutil
from pathlib import Path
import numpy as np
from optics.o12 import read,guard,layouts,aggregate,damage,summarize,control
from optics.data import REPORT,sha,stamp

ROWS=[15,31]
MODES={5:615,6:885,7:1207}
SCREEN=[450,550,630,650]
WAVES=list(range(450,651,20))
FRESH=[n for n in WAVES if n not in SCREEN]
LABELS=['template','x_area','x_cheap']
LOCK=REPORT/'O12b_lock.json'
ROOT=REPORT/'O12b'
PAUSE=Path('tmp/hold-optics.flag')
BUDGET=7200.
def files():
    src=[Path('optics')/f'{name}.py' for name in ('o12b','o12','o1','data','o0','benchmark','modal','o3','place','placement2d')]
    docs=[REPORT/name for name in ('O12b.md','O12.md','O12_lock.json','O12_score.json','O11_zero.json','O3e_rows.csv')]
    return {f.as_posix():sha(f.read_bytes()) for f in src+docs}

def selected_masks(i):
    prev=read(REPORT/'O12_score.json')
    spec,a=layouts(i)
    assert spec in prev['cases'] and spec['eligible']
    follow=prev['follow_up'][str(i)]['x']
    assert follow['comparable'] and follow['promote']
    direction=1 if follow['cheap_minus_area'][0]>0 else -1
    assert min(direction*v for v in follow['cheap_minus_area'])>=.005
    q=spec['geometry']['x_area']['turn']
    assert q==spec['geometry']['x_cheap']['turn']
    start='turned' if q else 'base'
    with (REPORT/'O3e_rows.csv').open() as f:raw=next(x for x in csv.DictReader(f) if int(x['idx'])==i)
    names=['width_target_nm','space_target_nm','local_width_nm','local_space_nm']
    datum={k:float(raw[k]) for k in names}
    assert datum['space_target_nm']==80
    masks={'template':a[start],'x_area':a['x_area'],'x_cheap':a['x_cheap']}
    summary={}
    for k,b in masks.items():
        g=spec['geometry'][start if k=='template' else k]
        assert g['layout_sha256']==sha(b.tobytes()) and g['gap_nm']>=60
        if k!='template':assert g['gap_nm']>=80
        summary[k]=dict(**g,changed_template=int(np.count_nonzero(b!=a[start])),
                        changed_supplied=int(np.count_nonzero(b!=a['base'])),occupied=int(b.sum()))
    assert len({g['layout_sha256'] for g in summary.values()})==3
    return dict(idx=i,height=spec['thickness'],starting_template=start,local=datum,masks=summary,
                direction=direction),masks

def freeze():
    if LOCK.exists() or any(ROOT.glob('*.json')):raise FileExistsError('O12b already started')
    reg=guard()
    assert reg['waves']==SCREEN and not read(REPORT/'O12_score.json')['follow_up']['36']['x']['comparable']
    selection=[selected_masks(i)[0] for i in ROWS]
    payload=dict(utc=stamp(),files=files(),waves=WAVES,repeated=SCREEN,fresh=FRESH,cases=selection)
    LOCK.write_text(json.dumps(payload,indent=2,allow_nan=False)+'\n')
    print('locked',sha(LOCK.read_bytes()),[(q['idx'],q['starting_template'],q['direction']) for q in selection])

def check():
    guard()
    r=read(LOCK)
    assert r['files']==files() and r['cases']==[selected_masks(i)[0] for i in ROWS]
    assert (r['waves'],r['repeated'],r['fresh'])==(WAVES,SCREEN,FRESH)
    return r
def initial():
    return dict(cpu=time.process_time(),wall=time.perf_counter())
def clock(t):return dict(cpu=time.process_time()-t['cpu'],wall=time.perf_counter()-t['wall'])
def available():return int(psutil.virtual_memory().available)
def safe(ledger,t,rad,precision='f32'):
    if PAUSE.exists():raise InterruptedError('manual timing hold requested')
    if available()<3*(2**30):raise InterruptedError('available system memory under 3 GiB')
    projection={5:45.,6:55.,7:130.}[rad]
    cumulative=sum(y['cpu'] for y in ledger.values())
    if max(cumulative,clock(t)['cpu'])+projection>BUDGET:raise TimeoutError('review before further solves')
def metadata(q,k,rad,nm,precision,subdivision):
    return dict(idx=q['idx'],label=k,layout_sha256=q['masks'][k]['layout_sha256'],height=q['height'],
                radius=rad,wavelength_nm=nm,precision=precision,subdivision=subdivision,method='normal')
def read_field(q,k,a,rad,nm,precision,subdivision,ledger,t):
    opt=metadata(q,k,rad,nm,precision,subdivision)
    file=ROOT/f"{q['idx']}_{k}_{rad}_{nm}_{precision}_{subdivision}.json"
    if file.exists():
        r=read(file)
        assert r['settings']==opt
    else:
        from optics.o1 import independent,resident
        safe(ledger,t,rad,precision)
        before=available()
        start=initial()
        v=independent(a,nm/1000.,q['height'],rad,precision=precision,subdivision=subdivision)
        r=dict(utc=stamp(),settings=opt,terms=v['terms'],balance=v['balance'],absolute=v['absolute'],relative=v['relative'],
               peak=resident(),system_before=before,system_after=available(),**clock(start))
        control(r,MODES[rad])
        if precision=='f64' and r['balance']>1.e-6:raise ArithmeticError('double-precision energy')
        file.write_text(json.dumps(r,allow_nan=False)+'\n')
        del v
        gc.collect()
    control(r,MODES[rad])
    assert precision!='f64' or r['balance']<=1.e-6
    ledger[file.name]=r
    if sum(u['cpu'] for u in ledger.values())>BUDGET:raise TimeoutError('CPU cap')
    return r
def old(q,k,nm):
    i=q['idx']
    d=q['masks'][k]['layout_sha256']
    r=read(REPORT/f'O12/{i}_{d[:20]}_5_{nm}.json')
    assert r['settings']['layout_sha256']==d and r['settings']['thickness']==q['height']
    assert r['settings']['wavelength_nm']==nm and r['settings']['precision']=='f32'
    control(r,615)
    return r
def powers(d):return np.array(d['absolute']+d['relative'])
def controls(cases,masks,ledger,t):
    output=[]
    for q in cases:
        for nm in [450,650]:
            def fields(prec,sub):
                return np.stack([powers(read_field(q,k,masks[q['idx']][k],5,nm,prec,sub,ledger,t)) for k in LABELS])
            ref=np.stack([powers(old(q,k,nm)) for k in LABELS])
            precise=fields('f64',1)
            sub=fields('f32',2)
            delta=precise-ref
            quad=(sub[1:]-sub[0])-(ref[1:]-ref[0])
            pmax=float(np.abs(delta).max())
            qmax=float(np.abs(quad).max())
            status=dict(idx=q['idx'],nm=nm,precision=delta.tolist(),subdivision=quad.tolist(),precision_max=pmax,
                        subdivision_max=qmax,passed=pmax<=.001 and qmax<=.010)
            output.append(status)
            print('controls',q['idx'],nm,pmax,qmax,flush=True)
            if not status['passed']:break
        if not output[-1]['passed']:break
    path=REPORT/'O12b_controls.json'
    if path.exists():assert read(path)==output
    else:path.write_text(json.dumps(output,indent=2,allow_nan=False)+'\n')
    if len(output)!=4 or not all(v['passed'] for v in output):raise ArithmeticError('numerical controls failed')
    return output
def compare(arrays,colors):
    fields={}
    for k,by_wave in arrays.items():
        rows=[by_wave[n] for n in colors]
        m=summarize([r['relative'] for r in rows],[r['absolute'] for r in rows])
        m['balance']=max(r['balance'] for r in rows)
        fields[k]=m
    for k,m in fields.items():m['damage']=damage(fields['template'],m)
    d=fields['x_cheap']['damage']['rmse']-fields['x_area']['damage']['rmse']
    return dict(colors=colors,measurements=fields,cheap_minus_area=d)
def verdict(q,stats):
    d=[stats[k]['all']['cheap_minus_area'] for k in [6,7]]
    fresh=[stats[k]['new']['cheap_minus_area'] for k in [6,7]]
    again=[stats[k]['repeated']['cheap_minus_area'] for k in [6,7]]
    direction=q['direction']
    good=min(direction*v for v in d)>=.005 and abs(d[1]-d[0])<=.005 and min(direction*v for v in fresh)>0.
    return dict(all=d,new=fresh,repeated=again,drift=abs(d[1]-d[0]),passes=good)
def main():
    start=initial()
    reg=check()
    ROOT.mkdir(exist_ok=True)
    ledger={}
    masks={i:selected_masks(i)[1] for i in ROWS}
    tests=controls(reg['cases'],masks,ledger,start)
    data={i:{} for i in ROWS}
    for rad in [6,7]:
        for q in reg['cases']:
            i=q['idx']
            by_case={k:{} for k in LABELS}
            for nm in WAVES:
                for k in LABELS:
                    y=read_field(q,k,masks[i][k],rad,nm,'f32',1,ledger,start)
                    by_case[k][nm]=y
                    print('field',rad,i,nm,k,len(ledger),round(sum(v['cpu'] for v in ledger.values()),2),
                          y['peak'],round(available()/2**30,2),flush=True)
            data[i][rad]={label:compare(by_case,waves) for label,waves in [('all',WAVES),('repeated',SCREEN),('new',FRESH)]}
            print('contrast',i,rad,[v['cheap_minus_area'] for v in data[i][rad].values()],flush=True)
    decisions={q['idx']:verdict(q,data[q['idx']]) for q in reg['cases']}
    total=dict(cpu=sum(y['cpu'] for y in ledger.values()),wall=sum(y['wall'] for y in ledger.values()),
               peak=max(y['peak'] for y in ledger.values()),n=len(ledger),last_call=clock(start))
    assert total['n']==156 and max(total['cpu'],total['last_call']['cpu'])<=BUDGET
    output=dict(utc=stamp(),cases=reg['cases'],controls=tests,results=data,decision=decisions,
                complete_success=all(v['passes'] for v in decisions.values()),cost=total)
    (REPORT/'O12b_score.json').write_text(json.dumps(output,indent=2,allow_nan=False)+'\n')
    print('decisions',decisions,total,flush=True)
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    if sys.argv[1:]==['freeze']:freeze()
    elif sys.argv[1:]==['run']:main()
    else:raise ValueError('use freeze or run')

