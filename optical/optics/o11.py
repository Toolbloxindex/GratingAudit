"""O11 registered least-change repairs. No coupled optical calculations."""
from pathlib import Path
from functools import lru_cache
import sys,time,json,math,psutil
import numpy as np
from optics.minimum_edit import Repair
from optics.check_minimum_edit import synthetic,real
from optics.placement2d import build
from optics.o3 import direct
from optics.clearance import ruler
from optics.data import sha,stamp,REPORT,library,orient

LOCK=REPORT/'O11_lock.json'
TARGET=16**2
ROWS=[15,31,36]
def hashes():
    names=['optics/'+p+'.py' for p in ['data','o3','o3g','placement2d','minimum_edit','check_minimum_edit','o11']]
    names+=['runs/Optics/O11.md']
    return {p:sha(Path(p).read_bytes()) for p in names}
def freeze():
    if LOCK.exists():raise FileExistsError(LOCK)
    LOCK.write_text(json.dumps(dict(utc=stamp(),files=hashes()),indent=2)+'\n')
def guard():assert json.loads(LOCK.read_text())['files']==hashes()
def resource(start):
    t=time.process_time()-start
    mem=psutil.Process().memory_info()
    peak=int(getattr(mem,'peak_wset',mem.rss))
    if peak>750_000_000 or t>600:raise RuntimeError('O11 budget exceeded')
    return dict(cpu=t,peak=peak)
@lru_cache(maxsize=256)
def geometry(packed,periodic):
    v=np.unpackbits(np.frombuffer(packed,dtype='u1')).reshape(8,80,80)
    ret=dict(witness=direct(v),layout_sha256=sha(v.tobytes()))
    if periodic:
        t=ruler.minimum_length_scale(v.reshape(640,80).astype(bool),periodic=(True,True))
        ret['periodic_nm']=[int(y)*5 for y in t]
    return ret
def assess(lib,result,t,motion,rule,free):
    if result is None:return None
    plan=result['plan']
    c=result['common']
    if motion=='common':assert all((q,x,y)==(c,0,0) for q,x,y in plan)
    if motion=='rot':assert all(x==y==0 for q,x,y in plan)
    if motion=='x':assert all(y==0 for q,x,y in plan)
    assert all(q in (c,c+2) for q,x,y in plan)
    mask=build(lib,plan)
    n=int(lib.sum())
    counts=[]
    for view in (lib,np.rot90(lib,c,axes=(1,2))):
        moved=np.count_nonzero(view!=mask,axis=(1,2))
        assert np.all(moved%2==0)
        h=int(moved.sum())
        counts.append(dict(h=h,moved=h//2,fraction=h/(2*n),changed_cells=int(np.count_nonzero(moved)),
                           per_cell_h=moved.tolist()))
    chosen=counts[int(free)]
    distance=sum(abs(x)+abs(y) for _,x,y in plan)
    half=sum(int(q!=c) for q,_,_ in plan)
    expected=chosen['h'] if rule=='area' else ((chosen['changed_cells']*(2*80*8+1)+distance)*9+half)
    assert result['cost']==expected
    physical=geometry(np.packbits(mask).tobytes(),t==TARGET)
    d2=round((physical['witness']['gap_nm']/5)**2)
    assert d2>=t
    answer=dict(**result,**physical,target_squared=t,actual_squared=d2,motion=motion,rule=rule,
                free=free,as_supplied=counts[0],after_switch=counts[1],
                translation_l1_px=distance,extra_halfturns=half,
                altered_parameters=sum(int(q!=c or x!=0 or y!=0) for q,x,y in plan))
    if t==TARGET:
        qualifies=min(physical['periodic_nm'])>=80
        answer.update(ruler_pass=qualifies,small_change=qualifies and counts[1]['fraction']<=.05 and counts[1]['changed_cells']<=2)
    return answer
def choose(lib,models,t,motion,rule,free):
    results=[m.optimize(t,motion,rule,free) for m in models]
    valid=[r for r in results if r]
    if not valid:return None
    winner=min(valid,key=lambda d:(d['cost'],d['common'],d['plan']))
    required=[dict(common=j,cost=r['cost'],lower_bound=r['lower_bound']['bound']) if r else None for j,r in enumerate(results)]
    answer=assess(lib,winner,t,motion,rule,free)
    answer.update(per_common=required)
    return answer
def run_case(i,index,t0):
    lib=orient(library(i)[0],index).reshape(8,80,80)
    models=[Repair(lib,c) for c in [0,1]]
    baselines=[dict(common=c,**geometry(np.packbits(np.rot90(lib,c,axes=(1,2))).tobytes(),True)) for c in [0,1]]
    largest=max(m.model.solve()[0] for m in models)
    assert largest>=TARGET
    levels=sorted({TARGET,largest,*[n*n for n in range(17,math.isqrt(largest)+1)]})
    cases={}
    for t in levels:
        for free in [False,True]:
            tag='adjusted' if free else 'supplied'
            cases.setdefault(tag,{})
            system=cases[tag]
            if t==TARGET:
                for motion in ['common','rot','x','xy']:
                    for rule in (['area','cheap'] if motion in ('x','xy') else ['area']):
                        system[f'{motion}_{rule}']=choose(lib,models,t,motion,rule,free)
                x=system['x_area']['cost']
                v=system['xy_area']['cost']
                assert x>=v
                system['y_gain']=float(1-v/x) if x else 0.
                system['meaningful']=x>0 and 10*v<=9*x
                system['frontier']=[dict(t=t,cost=v,winner='xy_area')]
                for mode in ('x','xy'):
                    cheap=system[f'{mode}_cheap']
                    assert cheap['after_switch' if free else 'as_supplied']['h']>=system[f'{mode}_area']['cost']
            else:
                answer=choose(lib,models,t,'xy','area',free)
                assert answer is not None and answer['cost']>=system['frontier'][-1]['cost']
                system['frontier'].append(dict(t=t,cost=answer['cost'],winner=answer))
            resource(t0)
    return dict(idx=i,index=index,ordered_layout=sha(lib.tobytes()),occupied=int(lib.sum()),largest_squared=largest,
                baselines=baselines,tests=cases)
def run(registered):
    guard()
    t0=time.process_time()
    if registered:
        init=json.loads((REPORT/'O11_zero.json').read_text())
        selected=json.loads((REPORT/'O3g_score.json').read_text())['rows']
        assert [x['idx'] for x in selected]==ROWS
        to_compute=[(x['idx'],x['index']) for x in selected if not x['ambiguous'] and x['index']!=0]
        controls=dict(use_zero_sha256=sha((REPORT/'O11_zero.json').read_bytes()))
    else:
        controls=synthetic()
        controls['real_pose_checks']=real()
        selected=None
        to_compute=[(i,0) for i in ROWS]
    out=[]
    for idx,index in to_compute:
        case=run_case(idx,index,t0)
        out.append(case)
        print(idx,index,case['largest_squared'],flush=True)
        for tag,policy in case['tests'].items():
            print(tag, 'gain_y',policy['y_gain'],[(m,(v['as_supplied']['h'],v['after_switch']['h'],v.get('periodic_nm'),v.get('small_change')) if v else None)
                  for m,v in policy.items() if m.endswith('area') or m.endswith('cheap')],flush=True)
    stats=resource(t0)
    if registered:assert stats['cpu']+init['cpu']<=600
    payload=dict(utc=stamp(),controls=controls,registered=registered,selection=selected,rows=out,**stats)
    outpath=REPORT/('O11_selected.json' if registered else 'O11_zero.json')
    outpath.write_text(json.dumps(payload,indent=2,allow_nan=False)+'\n')
    print(outpath,stats)
if __name__=='__main__':
    action=sys.argv[1]
    if action=='freeze':freeze()
    elif action in ['zero','selected']:run(action=='selected')
    else:raise ValueError('unknown study')
