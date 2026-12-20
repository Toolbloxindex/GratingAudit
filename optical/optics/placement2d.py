"""Exact integer placement modulo periodic copies of a row of square cells.

A cell's vertical copy distance V limits the possible separation. For a fixed
pair A,B of neighboring orientations, write L(d) for the largest corner span
x_A - x_B among corners with y_A - y_B = d modulo the pitch P. The guard frame
ensures the true x separations remain strictly positive. To realize squared
separation t, horizontal offsets must satisfy

 dx_B - dx_A >= max_d{L(d) + ceil(sqrt(t - w(d)^2))} - P

where w is the shortest distance modulo P from d to dy_B - dy_A and only
w(d)^2 < t enters the maximum. All values are integral pixel coordinates.
Orthogonal and more distant repeats are bounded independently.
"""
from functools import lru_cache
from itertools import product
import math
import numpy as np
from scipy.spatial import cKDTree
from optics.place import margins

INF=1_000_000
def corners_all(a):
    s=len(a)
    out=np.zeros((s+1,s+1),bool)
    for x,y in product(range(2),repeat=2):
        out[x:x+s,y:y+s]|=a.astype(bool)
    return np.column_stack(np.where(out)).astype('i4')

class State:
    def __init__(self,a,turns,F):
        self.P=len(a)
        assert a.shape==(self.P,self.P) and F>=1
        self.options=[];self.edges=[];self.angles=[];self.seen=set()
        for q in turns:
            v=np.rot90(a,q)
            if v.tobytes() in self.seen:continue
            self.seen.add(v.tobytes())
            l,r,d,u=margins(v)
            if min(l,r,d,u)<F:raise ValueError("insufficient guard")
            p=corners_all(v)
            dist=cKDTree(p).query(p+[0,self.P],workers=1)[0].min()
            cap=int(round(dist*dist))
            lo=np.full(self.P,INF,dtype='i4')
            hi=np.full(self.P,-INF,dtype='i4')
            np.minimum.at(lo,p[:,1],p[:,0]);np.maximum.at(hi,p[:,1],p[:,0])
            k=len(self.edges)
            self.edges.append((lo,hi))
            self.angles.append(int(q))
            for y in range(F-d,u-F+1):
                self.options.append((k,y,F-l,r-F,cap))
        self.ori,self.y,self.lo,self.hi,self.cap=np.asarray(self.options,dtype='i4').T
        self.count=int(np.sum(self.hi-self.lo+1))
        self.order=sorted(range(len(self.y)),key=lambda i:(self.ori[i],abs(self.y[i]),self.y[i]))
    def choice(self,i,x):
        return (int(self.angles[self.ori[i]]),int(x),int(self.y[i]))

@lru_cache(maxsize=256)
def clearance_table(P,t):
    dif=np.abs(np.arange(P)[:,None]-np.arange(P)[None,:])
    w=np.minimum(dif,P-dif)
    z=t-w*w
    return np.where(z>0,np.ceil(np.sqrt(np.maximum(z,0))),-INF).astype('i4')

class Edge:
    def __init__(self,a,b):
        self.a=a;self.b=b
        self.P=a.P
        self.rel=(b.y[None,:]-a.y[:,None])%self.P
        p=np.arange(self.P)
        offset=(p[:,None]-p[None,:])%self.P
        self.spans=np.zeros((len(a.edges),len(b.edges),self.P),dtype='i4')
        for u,(_,r) in enumerate(a.edges):
            for v,(l,_) in enumerate(b.edges):
                # For each possible delta in y, enumerate all y_A.
                self.spans[u,v]=(r[:,None]-l[offset]).max(axis=0)
    def rise(self,t):
        table=clearance_table(self.P,t)
        rule=np.max(self.spans[:,:,:,None]+table[None,None,:,:],axis=2)-self.P
        rise=rule[self.a.ori[:,None],self.b.ori[None,:],self.rel]
        return np.maximum(rise,-self.P)

class Placement:
    def __init__(self,lib,turns=(0,2),F=6):
        self.lib=lib;self.F=F;self.P=lib.shape[-1]
        variants=[State(a,turns,F) for a in lib]
        self.start=min(range(len(lib)),key=lambda i:variants[i].count)
        self.states=variants[self.start:]+variants[:self.start]
        self.edges=[Edge(a,self.states[(i+1)%len(lib)]) for i,a in enumerate(self.states)]
        self.limit=min(int(s.cap.max()) for s in self.states)
        self.evals=0
    def feasible(self,t):
        self.evals+=1
        if t>self.limit:return None
        first=self.states[0]
        rise=[e.rise(t) for e in self.edges]
        for j in first.order:
            if first.cap[j]<t:continue
            for x0 in sorted(range(first.lo[j],first.hi[j]+1),key=lambda x:(abs(x),x)):
                x=np.full(len(first.lo),INF,dtype='i4')
                x[j]=x0
                trace=[]
                for b,r in zip(self.states[1:],rise[:-1]):
                    trial=x[:,None]+r
                    which=np.argmin(trial,axis=0)
                    z=np.maximum(trial[which,np.arange(len(which))],b.lo)
                    z[(z>b.hi)|(b.cap<t)]=INF
                    if np.all(z==INF):break
                    trace.append((x,which))
                    x=z
                if len(trace)<len(self.states)-1:continue
                last=x+rise[-1][:,j]
                end=int(np.argmin(last))
                if last[end]>x0:continue
                plan=[self.states[-1].choice(end,x[end])]
                for a,(prev,which) in zip(reversed(self.states[:-1]),reversed(trace)):
                    end=int(which[end])
                    plan.append(a.choice(end,prev[end]))
                plan.reverse()
                return plan[-self.start:]+plan[:-self.start] if self.start else plan
        return None
    def solve(self,floor=0):
        best=self.feasible(self.limit)
        if best is not None:return self.limit,best
        lo=int(floor);hi=self.limit
        if lo>=hi:raise ValueError("invalid lower bound")
        while hi-lo>1:
            t=(hi+lo)//2
            plan=self.feasible(t)
            if plan is not None:lo=t;best=plan
            else:hi=t
        if best is None:best=self.feasible(lo)
        assert best is not None
        return lo,best

def build(lib,plan,F=6):
    out=[]
    for a,(q,x,y) in zip(lib,plan):
        m=np.rot90(a,q)
        z=np.roll(m,(x,y),axis=(0,1))
        assert min(margins(z))>=F and a.sum()==z.sum()
        assert np.array_equal(np.argwhere(z)-[x,y],np.argwhere(m))
        out.append(z)
    return np.stack(out)

def dense2(a,b,offset):
    p=np.argwhere(a);q=np.argwhere(b)+offset
    d=np.maximum(np.abs(p[:,None,:]-q[None,:,:])-1,0)
    return int(np.min(np.sum(d*d,axis=2)))

def exhaustive(lib,turns,F):
    # Independent brute force. No use of silhouettes, corners or the DP.
    P=lib.shape[-1]
    options=[]
    for a in lib:
        op=[]
        for q in turns:
            u=np.rot90(a,q)
            p=np.argwhere(u)
            for x in range(F-p[:,0].min(),P-F-p[:,0].max()):
                for y in range(F-p[:,1].min(),P-F-p[:,1].max()):
                    z=np.roll(u,(x,y),axis=(0,1))
                    if not any(np.array_equal(z,s) for s in op):op.append(z)
        options.append(op)
    # Tabulate each direct pair with all three potentially active y periods.
    costs=[]
    for i,op in enumerate(options):
        other=options[(i+1)%len(options)]
        mat=[]
        for u in op:
            v0=dense2(u,u,[0,P])
            mat.append([min(v0,*(dense2(u,w,[P,z*P]) for z in (-1,0,1))) for w in other])
        costs.append(np.asarray(mat))
    return max(min(int(cost[p[i],p[(i+1)%len(options)]]) for i,cost in enumerate(costs)) for p in product(*(range(len(op)) for op in options)))

def verify():
    rng=np.random.default_rng(20261221)
    n=0
    for turns in ((0,2),(1,3),(0,1,2,3)):
        for _ in range(8):
            lib=np.zeros((3,8,8),dtype='u1')
            for a in lib:
                x,y=map(int,rng.integers(1,3,size=2))
                a[x:x+5,y:y+5]=rng.integers(0,2,size=(5,5))
                a[x,y]=1;a[x+4,y+4]=1
            g=Placement(lib,turns,F=1)
            t,plan=g.solve();v=build(lib,plan,F=1)
            assert t==exhaustive(lib,turns,1)
            assert g.feasible(t+1) is None
            for i,a in enumerate(v):
                assert dense2(a,a,[0,8])>=t
                assert min(dense2(a,v[(i+1)%3],[8,z*8]) for z in (-1,0,1))>=t
            n+=1
    print(n,'small exhaustive optimum controls passed',flush=True)
if __name__=="__main__":verify()
