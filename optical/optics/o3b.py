"""Translation-independent bounds on closed-pixel clearance in a periodic assembly."""
from optics.o3 import ROOT,guard,corners,cKDTree,boundary,gap,layouts,held,direct
from optics.data import stamp,library,STORE,REPORT,DEV,sha
import numpy as np,json,csv,time

def vertical(mask):
    c=corners(mask)
    d,b=cKDTree(c).query(c-[0,80],workers=1)
    i=int(np.argmin(d))
    x,y=c[i],c[b[i]]+[0,80]
    return dict(nm=5*float(d[i]),corner_a=x.tolist(),corner_b=y.tolist())
def bound(i):
    lib,source=library(i)
    limits=[];wit=[]
    for q in (0,1):
        m=np.rot90(lib,q,axes=(1,2))
        v=[vertical(a) for a in m]
        j=min(range(len(m)),key=lambda k:v[k]['nm'])
        edge=boundary(m[j])
        g,_,_=gap(edge,edge,np.array([0,80]))
        assert abs(g-v[j]['nm'])<1e-8
        limits.append([u['nm'] for u in v])
        wit.append(v[j]|dict(cell=j,quarter=q))
    qmat=np.asarray(limits)
    byquarter=qmat.min(axis=1)
    upper=float(byquarter.max());optimistic=float(qmat.max(axis=0).min())
    assert upper<=optimistic+1e-8
    nominal=5*min(float(source['rec'][k]) for k in ('minimum_width','minimum_spacing'))
    if i in DEV:
        variants={k:dict(witness=direct(v[0])) for k,v in layouts(lib)[0].items()}
    else:
        stored=json.loads((ROOT/f'{i}.json').read_text())
        assert stored['summary']['sha256']==source['mask_sha256']
        variants=stored['variants']
    exact={k:d['witness']['gap_nm'] for k,d in variants.items()}
    for k,g in exact.items():
        assert g<=byquarter[int(k[-1])]+1e-8
    base=max(exact[k] for k in ('stored0','stored1'))
    centered=max(base,max(exact[k] for k in ('center0','center1')))
    best=max(exact.values())
    result=dict(idx=i,development=i in DEV,minimum=nominal,as_stored=exact['stored0'],
        best_switch=base,best_simple=centered,best_any=best,
        upper_stored=byquarter[0],upper_turned=byquarter[1],upper=upper,optimistic=optimistic,
        shortage=nominal-upper,optimistic_shortage=nominal-optimistic)
    return dict(row=result,limits=limits,witnesses=wit)
def main():
    guard();t0=time.process_time()
    results=[bound(i) for i in [*DEV,*held()] if (STORE/f'{i}.json').exists()]
    rows=[d['row'] for d in results]
    with (REPORT/'O3b_rows.csv').open('w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=rows[0]);out.writeheader();out.writerows(rows)
    def score(data):
        return dict(n=len(data),shortage=sum(d['shortage']>=10 for d in data),
            optimistic_shortage=sum(d['optimistic_shortage']>=10 for d in data),
            switch_tight=sum(abs(d['upper']-d['best_switch'])<1e-8 for d in data),
            simple_tight=sum(abs(d['upper']-d['best_simple'])<1e-8 for d in data),
            explored_tight=sum(abs(d['upper']-d['best_any'])<1e-8 for d in data))
    eligible=[d for d in rows if not d['development']]
    summary=dict(when=stamp(),all=score(eligible),high=score([d for d in eligible if d['minimum']>=70]),
        cpu=time.process_time()-t0)
    print(summary)
    for d in rows:
        if d['minimum']>=70:print(d['idx'],*[round(d[k],2) for k in ('minimum','best_switch','best_simple','best_any','upper','optimistic')])
    (REPORT/'O3b_score.json').write_text(json.dumps(dict(summary=summary,results=results),indent=2))
if __name__=="__main__":main()
