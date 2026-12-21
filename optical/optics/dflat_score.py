"""D1. Execute independent finite spectral tests with frozen probes."""
from pathlib import Path
import json,itertools,sys,time
import numpy as np
from optics.data import sha,stamp,REPORT
from optics.dflat_source import load,unlock,read
from optics.dflat_sampling import adaptive,decision,distribution,greedy,orbits,schedules,ANCHOR,BAND,BUDGET

def quick_check():
    rng=np.random.default_rng(20261220)
    t=rng.integers(30,101,size=(4,2,201))/100.
    # A slow direct implementation of the adaptive policies sees only observations.
    for name in ['steep','low']:
        selected=adaptive(t,name)
        for i,row in enumerate(t):
            known=set(map(int,ANCHOR))
            for choice in selected[i]:
                order=sorted(known)
                def priority(edge):
                    a,b=edge
                    score=(float(np.max(np.abs(row[:,a]-row[:,b]))) if name=='steep'
                           else -float(np.min(row[:,[a,b]])))
                    return score,b-a,-a
                a,b=max(((a,b) for a,b in itertools.pairwise(order) if b-a>1),key=priority)
                assert choice==(a+b)//2
                known.add(int(choice))
    t=np.ones((4,2,201))*.85
    t[0,1,1]=.70
    t[1,0,2]=.70
    t[2,0,2]=.76
    t[3,1,0]=.6
    schedule=greedy(t)
    assert schedule[:2]==[2,1]
    d=decision(t,2,np.tile([2,1],(4,1)),.80)
    assert (d['coarse_pass'],d['false_pass'],d['severe'],d['remaining_pass'])==(3,3,2,0)
    assert d['early_stop']==d['safe_escalation']==4
    for _,_,ix in schedules(t,schedule,511.6006962398193):
        decision(t,ix.shape[1],ix,.8)
    return True

def benchmark(t,schedule,cutoff):
    from scipy.interpolate import interp1d
    linear=interp1d(ANCHOR,t[:,:,ANCHOR],axis=2)(BAND)
    errors=linear-t
    diag=dict(maximum_overestimate=distribution(errors.max(axis=(1,2))),
              maximum_underestimate=distribution(-errors.min(axis=(1,2))),
              maximum_absolute_error=distribution(np.abs(errors).max(axis=(1,2))))
    results={str(q):{'anchors':decision(t,0,None,q)} for q in [.6,.8,.9]}
    for k,name,ix in schedules(t,schedule,cutoff):
        for q in [.6,.8,.9]:
            d=decision(t,k,ix,q)
            d['wavelength_indices_sha256']=sha(ix.astype('<i4').tobytes())
            results[str(q)][f'{name}_{k}']=d
    primary=results['0.8']
    candidate=primary['rectangle_4']
    controls=[primary[m+'_4'] for m in ['equal','bisect','low','steep']]
    passed=False
    advantage=None
    if candidate['severe']:
        advantage=candidate['recall']-max(d['recall'] for d in controls)
        passed=candidate['severe']>=20 and candidate['recall']>=.95 and advantage>=.10-1e-12
    return dict(interpolation=diag,results=results,advantage=advantage,bar_met=passed)

def run(key):
    if key=='ellipse':unlock()
    start=time.process_time()
    assert quick_check()
    info=json.loads((REPORT/f'D0_{key}.json').read_text())
    assert info['sha256']==sha(read(key))
    cutoff=info['materials']['cutoff_nm']
    t=load(key)
    upper=orbits(t)
    schedule=greedy(upper) if key=='fin' else json.loads((REPORT/'D1_fin.json').read_text())['schedule']
    d=dict(utc=stamp(),library=key,source_sha256=info['sha256'],schedule=schedule,cutoff_nm=cutoff,
           upper=benchmark(upper,schedule,cutoff),lower=benchmark(orbits(t,True),schedule,cutoff),
           quick_check=True,cpu=time.process_time()-start)
    assert d['cpu']<240
    print(key,'schedule nm',[j+450 for j in schedule],d['cpu'])
    print('upper triangle')
    for threshold,methods in d['upper']['results'].items():
        print('threshold',threshold,'anchors',methods['anchors'])
        for k in BUDGET:
            print(k,{name:v['detected'] for name,v in methods.items() if v['budget']==k})
    print('advantage',d['upper']['advantage'],'bar_met',d['upper']['bar_met'])
    (REPORT/f'D1_{key}.json').write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')

def lock():
    names=['runs/Optics/'+k for k in ('D0.md','D1.md','D0_fin.json','D1_fin.json')]
    names+=['optics/'+k for k in ('dflat_source.py','dflat_sampling.py','dflat_score.py')]
    file=REPORT/'D1_lock.json'
    if file.exists():raise FileExistsError(file)
    file.write_text(json.dumps(dict(utc=stamp(),files={key:sha(Path(key).read_bytes()) for key in names}),indent=2)+'\n')
    unlock()

if __name__=='__main__':
    action=sys.argv[1]
    if action=='lock':lock()
    elif action in ['fin','ellipse']:run(action)
    else:raise ValueError('unknown action')
