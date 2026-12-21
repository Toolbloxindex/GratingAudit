"""Exact path costs for fixed-spacing repairs on a periodic row of binary masks.

For each orientation and y displacement group, legal predecessor x displacements
form a prefix. A cumulative minimum over each prefix gives an exact shortest-path
transition. Try every anchor pose to enforce ring closure. Paths of equal cost
are compared in original cell order, even when the anchor comes after cell 0.
"""
import itertools
import numpy as np
from scipy.signal import fftconvolve
from optics.placement2d import Placement

INFINITY=10**11
PACK=10**5

class Poses:
    def __init__(self,state,cell,common,index):
        self.state=state
        self.index=index
        P=state.P
        rows=[(*state.choice(j,x),j) for j in range(len(state.lo)) for x in range(state.lo[j],state.hi[j]+1)]
        rows.sort()
        self.q,self.x,self.y,self.group=np.asarray(rows,dtype='i4').T
        self.n=len(rows)
        if self.n>=PACK or P>80:raise ValueError('unsupported pitch or pose count')
        self.cap=state.cap[self.group]
        self.h=np.empty((2,self.n),dtype='i4')
        self.half=(self.q!=common).astype('i4')
        self.distance=np.abs(self.x)+np.abs(self.y)
        for q in state.angles:
            z=np.rot90(cell,q)
            use=self.q==q
            for free in [0,1]:
                ref=np.rot90(cell,common*free)
                overlap=fftconvolve(ref.astype('f8'),z[::-1,::-1].astype('f8'),mode='full')
                error=np.max(np.abs(overlap-np.rint(overlap)))
                assert error<1e-6
                count=np.rint(overlap[P-1+self.x[use],P-1+self.y[use]]).astype('i4')
                assert count.min()>=0 and count.max()<=int(cell.sum())
                self.h[free,use]=2*(int(cell.sum())-count)
        self.is_center=(self.x==0)&(self.y==0)
        self.is_baseline=self.is_center&(self.half==0)
        self.pose=[tuple(map(int,row[:3])) for row in rows]

    def weight(self,rule,free,ncells):
        h=self.h[int(free)].astype('i8')
        if rule=='area':return h
        if rule!='cheap':raise ValueError(rule)
        # One changed cell outweighs all possible translations and half turns.
        shifts=self.distance.astype('i8')
        maxshift=2*self.state.P*ncells
        return ((h>0).astype('i8')*(maxshift+1)+shifts)*(ncells+1)+self.half

    def admissible(self,t,motion):
        mask=self.cap>=t
        if motion=='common':return mask&self.is_baseline
        if motion=='rot':return mask&self.is_center
        if motion=='x':return mask&(self.y==0)
        if motion=='xy':return mask
        raise ValueError(motion)

def transition(a,b,r):
    """For each next pose j and prior group u, return maximum admissible x."""
    P=a.state.P
    return np.clip(b.x[None,:]-r[:,b.group]+P,0,2*P).astype('i4')

def predecessors(a,threshold,encoded):
    # First and last columns are sentinels. Every displacement obeys -P < x < P.
    P=a.state.P
    matrix=np.full((len(a.state.y),2*P+1),INFINITY*PACK,dtype='i8')
    matrix[a.group,a.x+P]=encoded
    np.minimum.accumulate(matrix,axis=1,out=matrix)
    return matrix[np.arange(len(a.state.y))[:,None],threshold].min(axis=0)

def disjoint_bound(weights,poses,thresholds):
    base=[int(v.min()) for v in weights]
    if max(base)>=INFINITY:return None
    extras=[]
    for j,a in enumerate(poses):
        k=(j+1)%len(poses)
        pred=predecessors(a,thresholds[j],weights[j]*PACK)//PACK
        pair=int(np.min(pred+weights[k]))
        if pair>=INFINITY:return None
        extra=pair-base[j]-base[k]
        assert extra>=0
        extras.append(extra)
    best=0
    n=len(poses)
    for mask in range(1<<n):
        if mask&((mask<<1)|(mask>>(n-1))):continue
        best=max(best,sum(v for j,v in enumerate(extras) if (mask>>j)&1))
    return dict(bound=sum(base)+best,base=sum(base),extra=best,
                edge_extra_original_order=[extras[(j-poses[0].index)%n] for j in range(n)])

def rank_paths(paths):
    # Unfilled positions are -1 for all paths. Adding the same future choices to
    # equal-cost paths at a common state preserves their lexicographic order.
    order=np.lexsort(paths[:,::-1].T)
    inverse=np.empty(len(order),dtype='i8')
    inverse[order]=np.arange(len(order))
    return order,inverse

class Repair:
    def __init__(self,lib,common,F=6):
        self.lib=lib
        self.common=common
        self.model=Placement(lib,(common,common+2),F)
        order=[(self.model.start+j)%len(lib) for j in range(len(lib))]
        self.poses=[Poses(state,lib[i],common,i) for i,state in zip(order,self.model.states)]
        self.cut=None

    def prepare(self,t):
        if self.cut==t:return
        self.rise=[edge.rise(t) for edge in self.model.edges]
        self.thresholds=[transition(a,self.poses[(j+1)%len(self.poses)],self.rise[j]) for j,a in enumerate(self.poses)]
        self.cut=t

    def optimize(self,t,motion='xy',rule='area',free=False):
        if t>self.model.limit:return None
        self.prepare(t)
        n=len(self.poses)
        weights=[np.where(a.admissible(t,motion),a.weight(rule,free,n),INFINITY) for a in self.poses]
        # Both cost and bound use independent one-edge prefix lookups.
        # The bound never needs consistency between edges sharing a vertex.
        bound=disjoint_bound(weights,self.poses,self.thresholds)
        if bound is None:return None
        best=None
        first=self.poses[0]
        last=self.poses[-1]
        for j0 in np.flatnonzero(weights[0]<INFINITY):
            if best is not None and weights[0][j0]>best[0]:continue
            val=np.full(first.n,INFINITY,dtype='i8')
            val[j0]=weights[0][j0]
            paths=np.full((first.n,n),-1,dtype='i4')
            paths[:,first.index]=np.arange(first.n)
            for k,prev in enumerate(self.poses[:-1]):
                nxt=self.poses[k+1]
                ind,rank=rank_paths(paths)
                code=np.where(val<INFINITY,val*PACK+rank,INFINITY*PACK)
                winners=predecessors(prev,self.thresholds[k],code)
                val=np.minimum(INFINITY,(winners//PACK)+weights[k+1])
                if np.all(val>=INFINITY):break
                paths=paths[ind[winners%PACK]].copy()
                paths[:,nxt.index]=np.arange(nxt.n)
            if np.all(val>=INFINITY):continue
            close=last.x+self.rise[-1][last.group,first.group[j0]]<=first.x[j0]
            val[~close]=INFINITY
            minimum=int(val.min())
            if minimum>=INFINITY:continue
            ties=paths[val==minimum]
            ordered=np.lexsort(ties[:,::-1].T)
            choice=tuple(map(int,ties[ordered[0]]))
            assert min(choice)>=0
            if best is None or (minimum,choice)<best:best=(minimum,choice)
        if best is None:return None
        value,path=best
        plan=[None]*n
        for a in self.poses:plan[a.index]=a.pose[path[a.index]]
        assert value>=bound['bound']
        return dict(cost=value,plan=plan,common=self.common,lower_bound=bound,exact_from_bound=value==bound['bound'])
