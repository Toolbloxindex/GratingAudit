"""Frozen audit of geometrical degeneracies in nominally equivalent grating designs.

Run locally in this order
    python -m optics.o3 verify
    python -m optics.o3 freeze
    python -m optics.o3 fetch
    python -m optics.o3 audit
"""
from itertools import product
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
import sys,time,json,math,psutil,csv
from optics import data
from optics.data import sha,stamp,DEV,STORE,REPORT,leaderboard,library
from optics.place import layouts,verify_small,lower_bound
from optics.clearance import boundary,gap,ruler
ROOT=REPORT/'O3';ROOT.mkdir(exist_ok=True)
LOCK=REPORT/'O3_lock.json'
SOURCE=REPORT/'O3_fetch.jsonl'
def digest():
    return {str(p.as_posix()):sha(p.read_bytes()) for p in [
        Path('optics/data.py'), Path('optics/place.py'),Path('optics/clearance.py'),Path('optics/o3.py'),
        REPORT/'O3.md',STORE/'leaderboard.txt']}
def held():return [i for i in range(len(leaderboard())) if i not in DEV]
def freeze():
    if LOCK.exists():raise FileExistsError(LOCK)
    assert not any((STORE/f'{i}.json').exists() for i in held())
    LOCK.write_text(json.dumps(dict(when=stamp(),dev=DEV,held=held(),files=digest()),indent=2))
    print('frozen',len(held()),sha(LOCK.read_bytes()))
def guard():
    reg=json.loads(LOCK.read_text())
    assert reg['held']==held() and reg['files']==digest()
def acquire():
    guard()
    # Gate aggregate de-compressed bytes using the downloader's hard ceiling
    # for any response without a complete receipt. No automatic retries.
    ledger=[json.loads(line) for line in SOURCE.read_text().splitlines()] if SOURCE.exists() else []
    byidx={r['idx']:r for r in ledger}
    used=sum(r['allowance'] for r in byidx.values())
    failures=0
    for i in held():
        if i in byidx:continue
        if used+1_000_001>20_000_000 or failures>=3:break
        row=dict(idx=i,when=stamp(),allowance=1_000_001,ok=False)
        try:
            data.fetch(i)
            rec=json.loads((REPORT/'transfer.jsonl').read_text().splitlines()[-1])
            assert rec['url']==data.SOURCE+leaderboard()[i]['path']
            row.update(allowance=rec['bytes'],ok=True,transfer=rec)
            failures=0
        except Exception as e:
            row.update(error=str(e));failures+=1
        used+=row['allowance']
        with SOURCE.open('a') as f:f.write(json.dumps(row)+'\n')
        print(i,used,row['ok'],flush=True)
def corners(cell):
    # For closed unit pixel squares on an integer lattice, a closest point
    # pair can be chosen at corners. No interior pixel can be closer than
    # every boundary pixel when comparing two disjoint masked cells.
    p=boundary(cell)
    delta=np.array([[0,0],[1,0],[0,1],[1,1]])
    return np.unique((p[:,None,:]+delta[None,:,:]).reshape(-1,2),axis=0)
def direct(lib):
    c=[corners(a) for a in lib]
    trees=[cKDTree(a) for a in c]
    nearest=None
    for i in range(len(c)):
        for x,y in [(0,1),(1,-1),(1,0),(1,1)]:
            j=(i+x)%len(c)
            shifted=c[i]-np.array([x*80,y*80])
            d,b=trees[j].query(shifted,k=1,workers=1)
            a=int(np.argmin(d))
            score=(float(d[a]),i,j,x,y,a,int(b[a]))
            if nearest is None or score<nearest:nearest=score
    val,i,j,x,y,a,b=nearest
    # Every more distant cell has an empty interval of at least one pitch.
    # A copy of any occupied cell in y is at most 79 blank pixel intervals.
    assert 0<val<80
    return dict(gap_nm=val*5,cell=i,other=j,offset=[x,y],corner_a=c[i][a].tolist(),
        corner_b=(c[j][b]+[80*x,80*y]).tolist())
def verify():
    verify_small()
    ref=json.loads((REPORT/'clearance.json').read_text())['cases']
    for i,angle in [(0,30),(27,2),(24,0)]:
        lib,rec=library(i)
        for t in (0,1):
            v=data.orient(lib,angle,t).reshape(8,80,80)
            d=direct(v)
            assert abs(d['gap_nm']-ref[str(i)][t]['intercell_gap_nm'])<1e-8
        variants,best=layouts(lib)
        assert len(variants)==8
        for key,(a,plan) in variants.items():
            assert np.all(a.sum(axis=(1,2))==lib.sum(axis=(1,2)))
            d=direct(a)
            assert d['gap_nm']>=5*lower_bound(a)
            i,j=d['cell'],d['other']
            g,_,_=gap(boundary(a[i]),boundary(a[j]),np.array(d['offset'])*80)
            assert abs(g-d['gap_nm'])<1e-8
    print('6 original gaps and 24 transformed witnesses agree with dense square comparisons')
def measure(i):
    t0=time.perf_counter();cpu=time.process_time()
    lib,source=library(i);rec=source['rec']
    nominal=[float(rec[k])*5 for k in ('minimum_width','minimum_spacing')]
    local=[ruler.minimum_length_scale(a.astype(bool),periodic=(False,False)) for a in lib]
    cells=[int(min(v)*5) for v in zip(*local)]
    variants,best=layouts(lib)
    measurements={};seen={}
    for key,(a,plan) in variants.items():
        arr=a.reshape(640,80)
        this=sha(arr.tobytes())
        if this not in seen:
            solid,space=[5*int(u) for u in ruler.minimum_length_scale(arr.astype(bool),periodic=(True,True))]
            witness=direct(a)
            assert witness['gap_nm']>=plan['lower_nm']
            seen[this]=dict(sha256=this,witness=witness,solid=solid,void=space,minimum=min(solid,space))
        measurements[key]=seen[this]|dict(plan=plan)
    def val(k):return measurements[k]['minimum']
    base=val('stored0')
    glob=max(val('stored0'),val('stored1'))
    center=max(val('center0'),val('center1'))
    shift=max(val('shift0'),val('shift1'))
    def gapval(k):return measurements[k]['witness']['gap_nm']
    gap_control=max(gapval(k) for k in ('stored0','stored1','center0','center1'))
    bestgap=gapval(best)
    flat=dict(idx=i,sha256=source['mask_sha256'],height_nm=1000*source['thickness'],
        half_symmetries=sum(np.array_equal(a,a[::-1,::-1]) for a in lib),
        nominal=min(nominal),local=min(cells),stored=base,turned=val('stored1'),global_best=glob,center_best=center,
        shift_best=shift,chosen=best,placed=val(best),deficit=min(nominal)-base,
        global_deficit=min(nominal)-glob,gain=val(best)-max(glob,center),
        shift_gain=val(best)-max(glob,center,shift),stored_gap=gapval('stored0'),
        control_gap=gap_control,placed_gap=bestgap,gap_gain=bestgap-gap_control)
    return dict(when=stamp(),summary=flat,nominal=nominal,local=cells,variants=measurements,
        source_blob=source['sha'],seconds=time.perf_counter()-t0,cpu=time.process_time()-cpu,
        memory=psutil.Process().memory_info().rss)
def summarize(records,missing):
    rows=[r['summary'] for r in records]
    if not rows:raise ValueError('no eligible rows')
    with (REPORT/'O3_rows.csv').open('w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=rows[0]);out.writeheader();out.writerows(rows)
    def stats(r):
        total=len(r)
        unique=lambda k:len({d['sha256'] for d in r if d[k]>=10})
        count=lambda k:sum(d[k]>=10 for d in r)
        return dict(n=total,distinct=len({d['sha256'] for d in r}),local_mismatch=sum(d['nominal']!=d['local'] for d in r),
            deficit=count('deficit'),distinct_deficit=unique('deficit'),both_deficit=count('global_deficit'),
            gap_deficit=sum(d['nominal']-d['stored_gap']>=10 for d in r),
            gain=count('gain'),distinct_gain=unique('gain'),beats_shift=count('shift_gain'),
            direct_gain=count('gap_gain'),worse=sum(d['gain']<0 for d in r),
            all_half_invariant=sum(d['half_symmetries']==8 for d in r))
    all_designs=stats(rows);high=stats([r for r in rows if r['nominal']>=70])
    summary=dict(when=stamp(),seen=len(held()),missing=missing,available=all_designs,high=high,
        material=bool(high['distinct_deficit']>=3 and high['deficit']>=high['n']/4),
        repair=bool(all_designs['distinct_gain']>=3),
        cpu_total=sum(r['cpu'] for r in records),peak=max(r['memory'] for r in records))
    (REPORT/'O3_score.json').write_text(json.dumps(summary,indent=2))
    print(summary)
def audit():
    guard();records=[];missing=[]
    for i in held():
        if not (STORE/f'{i}.json').exists():missing.append(dict(idx=i,reason='missing'));continue
        file=ROOT/f'{i}.json'
        try:
            if file.exists():r=json.loads(file.read_text())
            else:
                r=measure(i);file.write_text(json.dumps(r,indent=2))
        except (ValueError,TypeError) as e:
            missing.append(dict(idx=i,reason=str(e)));print('unsupported',i,e,flush=True);continue
        records.append(r)
        q=r['summary']
        print(i,q['nominal'],q['local'],q['stored'],q['placed'],q['gain'],round(r['cpu'],2),flush=True)
        if r['memory']>1_000_000_000:raise MemoryError('budget')
    summarize(records,missing)
if __name__=="__main__":{'verify':verify,'freeze':freeze,'fetch':acquire,'audit':audit}[sys.argv[1]]()
