"""Exact integer placement under conservative intercell projection bounds.

The 8-cell periodic chain has no lateral shape changes. For cell i let L_i and
R_i count the blank columns on the left and right, S_i=L_i+R_i, and let z_i
be the blank columns placed on the left. The empty guard frame is F pixels.
We require F <= z_i <= S_i-F and S_i-z_i+z_(i+1) >= t, cyclically.
Summing around the cycle and along each proper path bounds the largest t.
The lower-bound graph is feasible at the minimum of those bounds: relax
the edges on all simple paths starting at z_i=F. Any longer path contains
a full cycle with nonpositive weight, so can never increase the maximum.
The dynamic program selects a feasible solution minimizing intervention.
"""
import numpy as np
from optics.data import orient

def margins(cell):
    x,y=np.where(cell)
    return int(x.min()),int(cell.shape[0]-x.max()-1),int(y.min()),int(cell.shape[1]-y.max()-1)
def lower_bound(lib):
    m=[margins(a) for a in lib]
    return min(min(x[2]+x[3] for x in m),min(v[1]+m[(i+1)%len(m)][0] for i,v in enumerate(m)))
def feasible_bound(m,F=6):
    S=[p+q for p,q,_,_ in m];n=len(S)
    if min(min(v) for v in m)<F:raise ValueError("insufficient initial frame")
    upper=min(sum(S)//n,min(v[2]+v[3] for v in m))
    for k in range(1,n):
        for i in range(n):
            upper=min(upper,sum((S+S)[i:i+k+1])//k if F==0 else (sum((S+S)[i:i+k+1])-2*F)//k)
    return upper
def construct(m,F=6,t=None,flip=True):
    bound=feasible_bound(m,F)
    if t is None:t=bound
    if t>bound:raise ValueError("infeasible target")
    options=[]
    for a,b,_,_ in m:
        row=[]
        for z in range(F,a+b-F+1):
            # Cost in pixel units. A half-turn has a 2-pixel tie penalty.
            # Remaining ties prefer fewer rotated and displaced cells.
            p=min([(abs(z-a),0,z-a)]+([(abs(z-b)+2,1,z-b)] if flip else []))
            cost=p[0]*1000+100*p[1]+int(p[2]!=0)
            row.append((z,a+b-z,cost,p[1],p[2]))
        options.append(row)
    start=min(range(len(m)),key=lambda i:len(options[i]))
    sequence=options[start:]+options[:start]
    best=None
    for initial in sequence[0]:
        prior=[(initial[2],[initial])]
        for row in sequence[1:]:
            nexts=[]
            for choice in row:
                valid=[(cost,path) for cost,path in prior if path[-1][1]+choice[0]>=t]
                if not valid:continue
                expense,path=min(valid)
                nexts.append((expense+choice[2],path+[choice]))
            prior=nexts
            if not prior:break
        for expense,path in prior:
            if path[-1][1]+initial[0]<t:continue
            if best is None or (expense,path)<best:best=(expense,path)
    if best is None:raise AssertionError("constructive bound")
    expense,path=best
    records=path[-start:]+path[:-start] if start else path
    return dict(bound=t,cost=expense,half=[p[3] for p in records],delta=[p[4] for p in records])
def build(lib,turn,plan,F=6):
    raw=np.rot90(lib,int(turn),axes=(1,2))
    cells=np.stack([np.roll(np.rot90(a,2*flip),d,axis=0) for a,flip,d in zip(raw,plan['half'],plan['delta'])])
    assert np.all(lib.sum(axis=(1,2))==cells.sum(axis=(1,2)))
    assert min(min(margins(s)) for s in cells)>=F
    return cells
def layouts(lib,F=6):
    variants={};best=[]
    for q in (0,1):
        m=[margins(np.rot90(a,q)) for a in lib]
        base=dict(delta=[0]*8,half=[0]*8,cost=0)
        center=dict(delta=[(b-a)//2 for a,b,_,_ in m],half=[0]*8)
        center['cost']=sum(abs(i)*1000+int(i!=0) for i in center['delta'])
        regular=construct(m,F,flip=False)
        primary=construct(m,F)
        for tag,plan in [('stored',base),('center',center),('shift',regular),('full',primary)]:
            cells=build(lib,q,plan,F)
            bound=lower_bound(cells)
            if tag in ('shift','full'):assert bound==plan['bound']
            variants[tag+str(q)]=(cells,dict(**plan,quarter=q,lower_nm=bound*5))
        best.append((-primary['bound'],primary['cost'],q))
    q=min(best)[2]
    return variants,'full'+str(q)
def verify_small():
    from itertools import product
    rng=np.random.default_rng(20261220)
    for n in [2,3,4,5]:
        for _ in range(32):
            m=[tuple(map(int,v)) for v in rng.integers(1,5,size=(n,4))]
            S=[a+b for a,b,_,_ in m]
            brute=max(min(S[i]-z[i]+z[(i+1)%n] for i in range(n)) for z in product(*(range(1,x) for x in S)))
            brute=min(brute,min(a+b for _,_,a,b in m))
            d=construct(m,F=1)
            assert d['bound']==brute
            z=[m[i][d['half'][i]]+d['delta'][i] for i in range(n)]
            assert all(S[i]-z[i]+z[(i+1)%n]>=brute for i in range(n))
    print("128 independent small-chain exhaustive controls passed")
if __name__=="__main__":verify_small()

