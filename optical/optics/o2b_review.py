"""Resume the unchanged O2b solver under the reported 900 s timing review."""
from optics import o2b
import numpy as np,json
from optics.data import stamp,REPORT

def main():
    flats=[o2b.calc(mesh,0,uniform=op) for mesh in (20,10) for op in (0,1)]
    for q in flats:
        if q['uniform']==0 and q['error']>.01:raise ValueError("interface")
        if q['d']==.01 and q['uniform']==1 and q['error']>.03:raise ValueError("layer")
    if o2b.forecast()>900:raise TimeoutError("forecast too long")
    data=[]
    for mesh in (20,10):
        records=[]
        for k in [1,0]:
            for p in [1,0]:
                r=o2b.calc(mesh,p,turn=k)
                records.append(r)
                if r['cpu']>900:raise TimeoutError('individual CPU time')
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
