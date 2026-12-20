"""Windowed red-channel follow-up. Stop on any failed fine-grid guard."""
from optics.taper import *
from optics.data import sha
WINDOWS=[(15.,60.),(15.,75.)]
def calc(mesh,pol,turn=None,uniform=None):
    name=f'film_{uniform}' if turn is None else f'{pol}_{turn}'
    file=REPORT/f'O2b_{mesh}_{name}.json'
    if file.exists():return json.loads(file.read_text())
    lib,source=library(24)
    mask=orient(lib,0,turn) if turn is not None else np.full((80,80),uniform,dtype='u1')
    r=simulation(mask,source['thickness'],d=mesh/1000.,pol=pol,end=75.,windows=WINDOWS)
    a,b=r['measurements']
    r.update(mask=sha(mask.tobytes()),turn=turn,drift=abs(a['target']-b['target']),
        energy_error=abs(b['balance']),unexpected=max(b['extra_exit'],b['extra_incidence']),
        target=b['target'])
    if uniform is not None:
        _,expected=fresnel(substrate(.65),np.sqrt(eps_tio2(.65)) if uniform else 1.,1.,source['thickness'],.65)
        r.update(uniform=uniform,expected=expected,error=abs(expected-b['zero']))
    file.write_text(json.dumps(r,indent=2))
    print(mesh,name,{k:round(r[k],6) for k in ('target','drift','energy_error','unexpected','cpu','seconds','error') if k in r},r['peak'],flush=True)
    if r['peak']>1_800_000_000:raise MemoryError("peak")
    return r
def forecast():
    f=REPORT/'O2b_timing.json'
    if f.exists():return json.loads(f.read_text())['forecast']
    lib,s=library(24)
    r=simulation(orient(lib,0,1),s['thickness'],d=.01,pol=1,end=1.5,windows=[(1.5,1.5)])
    r['forecast']=r['cpu']*50
    print('forecast',r['forecast'],r['peak'],flush=True)
    f.write_text(json.dumps(r,indent=2))
    return r['forecast']
def main():
    flats=[calc(mesh,0,uniform=op) for mesh in (20,10) for op in (0,1)]
    for q in flats:
        if q['uniform']==0 and q['error']>.01:raise ValueError("interface")
        if q['d']==.01 and q['uniform']==1 and q['error']>.03:raise ValueError("layer")
    if forecast()>600:raise TimeoutError("forecast too long")
    data=[]
    for mesh in (20,10):
        records=[]
        for k in [1,0]:
            for p in [1,0]:
                r=calc(mesh,p,turn=k)
                records.append(r)
                if r['energy_error']>.015 or r['drift']>.005 or r['unexpected']>.001:raise ValueError('failed grating guard')
        u,v=np.mean([r['target'] for r in records[2:]]),np.mean([r['target'] for r in records[:2]])
        data.append(dict(mesh=mesh,baseline=float(u),turn=float(v),effect=float(v-u),cpu=sum(r['cpu'] for r in records),
                max_drift=max(r['drift'] for r in records),energy=max(r['energy_error'] for r in records),
                unexpected=max(r['unexpected'] for r in records),peak=max(r['peak'] for r in records)))
    ref=json.loads((REPORT/'O1_score.json').read_text())['summary']['red_gain'][-1]
    fine=data[1]
    outcome=dict(when=stamp(),data=data,reference=ref,mesh_sensitive=bool(abs(data[0]['effect']-data[1]['effect'])>.02),
        passed=bool(fine['effect']<=-.04 and abs(fine['effect']-ref)<.02))
    (REPORT/'O2b_score.json').write_text(json.dumps(outcome,indent=2))
    print(outcome)
if __name__=="__main__":main()
