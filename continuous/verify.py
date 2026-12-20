"""Verify matching exact integer lower and continuous upper bounds with standard Python.

Usage: python -B verify.py [--raw /path/to/numbered/files]
Requires source.csv, raw/<i>.json, and proofs.jsonl only. Deliberately separate
from the search, pair-envelope code, numerical distance transforms, and Imageruler.
"""
from pathlib import Path
import base64,csv,hashlib,itertools,json,struct,time,sys
HERE=Path(__file__).resolve().parent
assert __debug__ and sys.flags.optimize==0
P=80
def inputs(directory=HERE/"raw"):
    with (HERE/"source.csv").open(encoding="utf-8-sig") as f:rows=list(csv.DictReader(f))
    assert len(rows)==42
    for i,rec in enumerate(rows):
        assert int(rec["index"])==i
        raw=(directory/(str(i)+".json")).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==rec["artifact_sha256"]
        d=json.loads(raw)["density"][1]
        a=d["array"][1]
        assert a["shape"]==[8,P,P] and a["dtype"]=="float32"
        values=struct.unpack("<51200f",base64.b64decode(a["bytes"]))
        binary=all(v in (0.,1.) for v in values)
        assert binary==(rec["status"]=="binary")
        mask=bytes(v>.5 for v in values)
        if binary:assert hashlib.sha256(mask).hexdigest()==rec["mask_uint8_sha256"]
        cells=[]
        for j in range(8):
            a={divmod(k,P) for k,v in enumerate(mask[6400*j:6400*(j+1)]) if v}
            assert a and all(6<=x<=73 and 6<=y<=73 for x,y in a)
            cells.append([a,{(79-y,x) for x,y in a},{(79-x,79-y) for x,y in a},{(y,79-x) for x,y in a}])
        yield i,cells,binary
def bounds(a):
    x,y=zip(*a)
    return 6-min(x),73-max(x),6-min(y),73-max(y)
def sq(x,y):
    # Squared distance between closed unit squares whose lower corners differ by x,y.
    return max(0,abs(x)-1)**2+max(0,abs(y)-1)**2
def lower(cells,common,D,poses):
    assert len(poses)==8
    if common:assert len({q%2 for q,x,y in poses})==1
    occupied=[]
    for cell,(q,dx,dy) in zip(cells,poses,strict=True):
        assert all(type(z)==int for z in [q,dx,dy]) and 0<=q<=3
        a={(x+dx,y+dy) for x,y in cell[q]}
        assert all(6<=x<=73 and 6<=y<=73 for x,y in a)
        occupied.append(a)
    best=10**9
    for j,a in enumerate(occupied):
        # Exclude distant pixels only when the primary gap alone exceeds D.
        # This step uses no support profiles or search-derived data.
        for b,vertical in ((a,True),(occupied[(j+1)%8],False)):
            first=[p for p in a if (85-p[int(vertical)])**2<=D]
            second=[p for p in b if (6+p[int(vertical)])**2<=D]
            for x,y in first:
                for u,v in second:
                    if vertical:d=sq(u-x,80+v-y)
                    else:d=sq(80+u-x,min(abs(v-y),80-abs(v-y)))
                    best=min(d,best)
    assert best==D,(best,D)
def upper(cells,common,D,vertical,blocks):
    allowed=[set(range(4)) for i in range(8)]
    for i,q,x,y,u,v in vertical:
        assert all(type(t)==int for t in (i,q,x,y,u,v))
        a=cells[i][q]
        assert 0<=i<8 and 0<=q<=3 and (x,y) in a and (u,v) in a
        assert sq(u-x,80+v-y)<=D
        allowed[i].remove(q)
    blocked=set()
    for i,q,r,cert in blocks:
        assert all(type(t)==int for t in (i,q,r))
        assert 0<=i<8 and 0<=q<=3 and 0<=r<=3
        a=cells[i][q]
        b=cells[(i+1)%8][r]
        ax,_,ay,Ay=bounds(a)
        _,Bx,by,By=bounds(b)
        start=by-Ay
        for left,right,x,y,u,v,copy in cert:
            assert all(type(t)==int for t in (left,right,x,y,u,v,copy))
            assert left==start and right>=left
            assert copy in (-1,0,1) and (x,y) in a and (u,v) in b
            # At the most generous horizontal separation and *both* ends of
            # this interval the same material squares are too close. The squared
            # gap is convex in y for this fixed copy. Any feasible smaller x
            # separation only decreases it, since the 30 nm guards keep x ordered.
            for dy in (left,right):
                assert sq(80+u-x+Bx-ax,80*copy+v-y+dy)<=D
            start=right
        assert cert and start==By-ay
        blocked.add((i,q,r))
    for Q in itertools.product(*allowed):
        if common and len({q%2 for q in Q})!=1:continue
        assert any((i,q,Q[(i+1)%8]) in blocked for i,q in enumerate(Q)),Q
def check(cells,p):
    D=p["D"]
    assert type(D)==int and 0<D<=6400 # non-neighbor gaps are at least 92 pixels
    lower(cells,p["common"],D,p["poses"])
    upper(cells,p["common"],D,p["vertical"],p["blocks"])
if __name__=="__main__":
    if not __debug__:raise SystemExit("Run without -O")
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw",type=Path,default=HERE/"raw",help="directory with 0.json to 41.json")
    directory=parser.parse_args().raw
    begin=time.process_time()
    proofs=list(map(json.loads,(HERE/"proofs.jsonl").read_text().splitlines()))
    assert len(proofs)==42
    results=[]
    for i,cells,binary in inputs(directory):
        p=proofs[i]
        assert p["i"]==i and p["binary"] is binary
        for k,common in (("all",True),("independent",False)):
            assert p[k]["common"] is common
            check(cells,p[k])
            results.append((i,binary,k,p[k]["D"],len(p[k]["blocks"])))
        print(i,"binary" if binary else "thresholded",results[-2][3:],results[-1][3:],flush=True)
    print("PASS",len(results),"proofs,",sum(b for i,b,k,D,n in results),"binary")
    print("Proofs requiring edge certificates",[(i,k,n) for i,b,k,D,n in results if n>0])
    print("CPU seconds",round(time.process_time()-begin,3))

