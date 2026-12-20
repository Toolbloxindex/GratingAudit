"""Measured 11-color extension and explicit perturbation controls."""
import gc,json,sys,time
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from optics.data import library,orient,stamp,sha,REPORT
from optics.o1 import resident,independent
from optics.o0 import summarize

OUT=REPORT/'O5';OUT.mkdir(exist_ok=True)
ANCHORS=[450,550,650]
PALETTE=list(range(450,651,20))
SETTINGS=[(5,'f64',0),(6,'f64',3),(7,'f32',4)]
def layout(case,q):
    lib,s=library(24)
    a=orient(lib,0,q)
    h=s['thickness']
    if case=='short':h-=.01
    elif case=='tall':h+=.01
    elif case=='thin':a=ndi.binary_erosion(a,structure=ndi.generate_binary_structure(2,1)).astype('u1')
    elif case=='wide':a=ndi.binary_dilation(a,structure=ndi.generate_binary_structure(2,1)).astype('u1')
    elif case!='nominal':raise ValueError(case)
    return a,h
def read(p):return json.loads(Path(p).read_text())
def solve(case,rad,precision,oid,q,nm):
    a,h=layout(case,q)
    digest=sha(a.tobytes())
    if case=='nominal' and nm in ANCHORS:
        prev=read(REPORT/'O1_score.json')['pairs'][oid][q]
        assert prev['layout_sha256']==digest and prev['precision']==precision and prev['radius']==rad
        kk=ANCHORS.index(nm)
        return dict(nm=nm,case=case,terms=prev['terms'],turn=q,source='O1',layout_sha256=digest,h=h,precision=precision,
            absolute=prev['absolute'][kk],relative=prev['relative'][kk],balance=prev['balance'],cpu=0.,seconds=0.,peak=prev['peak'])
    file=OUT/f'{case}_{rad}_{q}_{nm}.json'
    if file.exists():
        r=read(file)
        assert r['precision']==precision and r['layout_sha256']==digest and r['h']==h
        return r
    cpu=time.process_time();t0=time.perf_counter()
    r=independent(a,nm/1000.,h,rad,method='normal',precision=precision)
    power=np.array(r['absolute']+r['relative'])
    if not np.all(np.isfinite(power)) or np.any((power<0)|(power>1.001)):raise ValueError('invalid power')
    if r['balance']>(1.e-6 if precision=='f64' else 1.e-3):raise ArithmeticError('energy mismatch')
    p=dict(when=stamp(),nm=nm,case=case,radius=rad,precision=precision,terms=r['terms'],turn=q,source='SPECTRA 1.7.4 CPU',
           layout_sha256=digest,occupied_pixels=int(a.sum()),h=h,absolute=r['absolute'],relative=r['relative'],
           balance=r['balance'],cpu=time.process_time()-cpu,seconds=time.perf_counter()-t0,peak=resident())
    file.write_text(json.dumps(p,indent=2))
    print(case,rad,q,nm,round(float(np.mean(p['absolute'])),5),round(p['cpu'],2),p['peak'],flush=True)
    del r;gc.collect()
    return p
def metrics(rows):
    a=[x['absolute'] for x in rows];r=[x['relative'] for x in rows]
    m=summarize(r,a)
    m.update(terms=rows[0]['terms'],peak=max(x['peak'] for x in rows),balance=max(x['balance'] for x in rows),
             cpu=sum(x['cpu'] for x in rows),wavelengths=[x['nm'] for x in rows],layout_sha256=rows[0]['layout_sha256'])
    return m
def diff(p):
    u,v=p
    d=np.array(v['absolute'])-np.array(u['absolute'])
    return dict(terms=u['terms'],relative=v['min_rel']-u['min_rel'],mean=v['mean_abs']-u['mean_abs'],
            absolute=v['unpol_min_abs']-u['unpol_min_abs'],worst_single=float(d.min()),red=float(np.mean(d[-1])),
            unpolarized_changes=d.mean(axis=1).tolist(),cpu=u['cpu']+v['cpu'],peak=max(u['peak'],v['peak']))
def run(perturb=False):
    wavelengths=ANCHORS if perturb else PALETTE
    conditions=['short','tall','thin','wide'] if perturb else ['nominal']
    settings=SETTINGS[:2] if perturb else SETTINGS
    name='O5b' if perturb else 'O5'
    pairs={c:[] for c in conditions}
    cost=0.;limit=2100 if perturb else 2700
    for rad,precision,oid in settings:
        for c in conditions:
            pair=[]
            for q in (0,1):
                measured=[]
                for nm in wavelengths:
                    if cost>limit:raise TimeoutError("CPU budget")
                    record=solve(c,rad,precision,oid,q,nm)
                    cost+=record['cpu'];measured.append(record)
                pair.append(metrics(measured))
            pairs[c].append(pair)
            print(c,diff(pair),flush=True)
    change={c:[diff(pair) for pair in series] for c,series in pairs.items()}
    if perturb:
        robust=all(max(x['red'] for x in series)<=-.04 and series[-1]['relative']>.02 for series in change.values())
        verdict=dict(robust=robust)
    else:
        d=change['nominal']
        rel=min(x['relative'] for x in d)>.02 and abs(d[-1]['relative']-d[-2]['relative'])<.015
        red=max(x['red'] for x in d)<-.04 and abs(d[-1]['red']-d[-2]['red'])<.015
        broad=rel and all(x['mean']>=.01 and x['worst_single']>=-.01 for x in d)
        verdict=dict(relative_consistent=rel,red_consistent=red,broadband=broad)
    out=dict(when=stamp(),cpu=cost,verdict=verdict,effects=change,pairs=pairs)
    (REPORT/f'{name}_score.json').write_text(json.dumps(out,indent=2))
    print(verdict,'seconds',cost,flush=True)
if __name__=="__main__":run('stress' in sys.argv)
