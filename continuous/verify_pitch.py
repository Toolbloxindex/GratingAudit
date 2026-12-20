"""Verify the transverse-height decisions without a solver. Keep beside verify.py."""
from verify import HERE,Path,inputs,sq,json,itertools
import argparse,hashlib,time,csv
def feasible(cells,H,T,poses,key):
    assert len(poses)==8
    if key=="pad":assert len({tuple(x) for x in poses})==1 and poses[0][0] in (0,1)
    if key=="slide":
        assert len({q%2 for q,x,y in poses})==1
        assert all(abs(x)<=2 and y==0 for q,x,y in poses)
    z=[]
    for A,(q,dx,dy) in zip(cells,poses,strict=True):
        assert all(type(u)==int for u in [q,dx,dy]) and 0<=q<=3
        a={(x+dx,y+dy) for x,y in A[q]}
        assert all(6<=x<=73 and 6<=y<=H-7 for x,y in a)
        z.append(a)
    for i,a in enumerate(z):
        for b,axis in ((z[(i+1)%8],0),(a,1)):
            # Use only the guard to discard pixel pairs that cannot violate the rule.
            period=[80,H][axis]
            first=[p for p in a if (period+5-p[axis])**2<T]
            if not first:continue
            second=[p for p in b if (6+p[axis])**2<T]
            for x,y in first:
                for u,v in second:
                    if axis:d=sq(u-x,H+v-y)
                    else:d=sq(80+u-x,min(abs(v-y),H-abs(v-y)))
                    assert d>=T,(i,(x,y),(u,v),axis,d,T)
def reject(cells,H,T,proof,key):
    # For slide, prove infeasibility in the larger class with common parity
    # and arbitrary real x and y displacements. Pad needs uniform moves only.
    allowed=[set(range(4)) for i in range(8)]
    for i,q,x,y,u,v in proof["vertical"]:
        assert all(type(t)==int for t in (i,q,x,y,u,v))
        assert 0<=i<8 and 0<=q<=3
        a=cells[i][q]
        assert (x,y) in a and (u,v) in a and sq(u-x,H+v-y)<T
        allowed[i].remove(q)
    blocked=set()
    for i,q,r,segments in proof["blocks"]:
        assert all(type(t)==int for t in (i,q,r))
        assert 0<=i<8 and 0<=q<=3 and 0<=r<=3
        a,b=cells[i][q],cells[(i+1)%8][r]
        if key=="pad":
            dx=low=high=0
        else:
            X,Y=zip(*a)
            U,V=zip(*b)
            dx=(73-max(U))-(6-min(X))
            low=(6-min(V))-(H-7-max(Y))
            high=(H-7-max(V))-(6-min(Y))
        for left,right,x,y,u,v,copy in segments:
            assert all(type(t)==int for t in (left,right,x,y,u,v,copy))
            assert left==low and right>=left
            assert copy in (-1,0,1) and (x,y) in a and (u,v) in b
            for dy in (left,right):
                assert sq(80+u-x+dx,H*copy+v-y+dy)<T
            low=right
        assert segments and low==high
        blocked.add((i,q,r))
    for Q in itertools.product(*allowed):
        if key=="pad" and (Q[0]>1 or len(set(Q))!=1):continue
        if key=="slide" and len({q%2 for q in Q})!=1:continue
        assert any((i,q,Q[(i+1)%8]) in blocked for i,q in enumerate(Q)),(H,T,Q)
def replay(directory,proofs):
    src=inputs(directory)
    table=[]
    for i,cells,binary in src:
        if not binary:continue
        p=proofs[len(table)]
        assert p["i"]==i
        target=json.loads((directory/(str(i)+".json")).read_bytes())["density"][1]["minimum_spacing"]
        assert target==p["target_px"] and 0<target<=80
        row=[i,target*5]
        for k in ("pad","slide","free"):
            info=p[k]
            first=info["first_px"]
            assert first is None or (type(first)==int and 80<=first<=89)
            if first is not None:feasible(cells,first,target**2,info["poses"],k)
            if first!=80:reject(cells,89 if first is None else first-1,target**2,info,k)
            row.append(None if first is None else first*5)
            if k=="slide":row.append(row[-1]) # bracketed common-parity optimum
        table.append(row)
    assert len(table)==len(proofs)==36
    return table
if __name__=="__main__":
    if not __debug__:raise SystemExit("Run without -O")
    begin=time.process_time()
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw",type=Path,default=HERE/"raw")
    directory=parser.parse_args().raw
    proofs=list(map(json.loads,(HERE/"pitch_proofs.jsonl").read_text().splitlines()))
    table=replay(directory,proofs)
    print("index,declared_nm,pad,slide,tied,free")
    for row in table:print(",".join("none" if x is None else str(x) for x in row))
    n=[sum((450-r[k])//5 for r in table if r[k] is not None) for k in range(2,6)]
    print("PASS 36 x 4 x 10 decisions via monotonicity")
    print("Feasible counts",n)
    print("CPU seconds",round(time.process_time()-begin,3))

