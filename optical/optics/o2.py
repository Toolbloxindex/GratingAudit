"""O2 separate real-space check. Reuse completed records but never silently overwrite."""
from optics.yee import *
from optics.data import sha
def read(path):return json.loads(Path(path).read_text())
def film_gate():
    path=REPORT/'O2_film.json'
    if not path.exists():film()
    r=read(path)
    return all(q['error']<(.01 if q['uniform']==0 else .03) for q in r if q['d']==.01) and all(q['error']<.01 for q in r if q['uniform']==0)
def case(mesh,pol,turn):
    file=REPORT/f'O2_{mesh}_{pol}_{turn}.json'
    if file.exists():return read(file)
    cells,source=library(24)
    mask=orient(cells,0,turn,0)
    v=simulation(mask,source['thickness'],d=mesh/1000.,pol=pol)
    a,b=v['measurements']
    v.update(mask=sha(mask.tobytes()),turn=turn,drift=abs(a['target']-b['target']),
             energy_error=abs(b['balance']),backscatter=b['extra_exit'],target=b['target'])
    file.write_text(json.dumps(v,indent=2))
    print(mesh,pol,turn,{k:round(v[k],6) for k in ('target','drift','energy_error','backscatter','cpu','seconds')},v['peak'],flush=True)
    return v
def score():
    data=[]
    for mesh in (20,10):
        records=[case(mesh,p,k) for k in [0,1] for p in [0,1]]
        u,v=np.mean([r['target'] for r in records[:2]]),np.mean([r['target'] for r in records[2:]])
        data.append(dict(mesh=mesh,baseline=float(u),turn=float(v),effect=float(v-u),cpu=sum(r['cpu'] for r in records),
                max_drift=max(r['drift'] for r in records),energy=max(r['energy_error'] for r in records),
                exit=max(r['backscatter'] for r in records),peak=max(r['peak'] for r in records)))
        if data[-1]['energy']>.05:raise ValueError("unbalanced fields")
    ref=read(REPORT/'O1_score.json')['summary']['red_gain'][-1]
    fine=data[1]
    outcome=dict(when=stamp(),data=data,reference=ref,mesh_sensitive=bool(abs(data[0]['effect']-data[1]['effect'])>.02),
        passed=bool(film_gate() and fine['max_drift']<.005 and fine['energy']<.015 and fine['effect']<=-.04 and abs(fine['effect']-ref)<.02))
    (REPORT/'O2_score.json').write_text(json.dumps(outcome,indent=2))
    print(outcome)
def short():
    cells,source=library(24);mask=orient(cells)
    simulation(np.ones((80,80),'u1'),source['thickness'],d=.02,end=.2,settle=.2)
    result=[]
    for mesh in (20,10):
        v=simulation(mask,source['thickness'],d=mesh/1000.,end=.75,settle=.75)
        forecast=v['cpu']*21/.75
        v['estimated_full_seconds']=forecast
        result.append(v)
        print(mesh,v['mesh'],v['cpu'],v['peak'],round(forecast,1),flush=True)
    (REPORT/'O2_timing.json').write_text(json.dumps(result,indent=2))
def main():
    if not (REPORT/'O2_timing.json').exists():short()
    if not film_gate():raise ValueError("film screen")
    trial=read(REPORT/'O2_timing.json')
    if trial[-1]['estimated_full_seconds']>600:raise TimeoutError("forecast too long")
    score()
if __name__=="__main__":main()

