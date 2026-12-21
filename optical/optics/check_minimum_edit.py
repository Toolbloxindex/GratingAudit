"""Small independent exhaustive check of area and lexicographic movement costs."""
from itertools import product
import numpy as np
from optics.minimum_edit import Repair
from optics.placement2d import dense2
from optics.data import library

def enumerated(lib,f,common):
    n=len(lib)
    P=len(lib[0])
    options=[]
    for a in lib:
        op=[]
        for q in (common,common+2):
            u=np.rot90(a,q)
            if q>=2 and np.array_equal(u,np.rot90(a,common)):continue
            occupied=np.argwhere(u)
            for x in range(f-occupied[:,0].min(),P-f-occupied[:,0].max()):
                for y in range(f-occupied[:,1].min(),P-f-occupied[:,1].max()):
                    z=np.roll(u,(x,y),axis=(0,1))
                    costs=[int(np.count_nonzero(z!=np.rot90(a,common*free))) for free in [0,1]]
                    op.append(((q,x,y),costs,z))
        options.append(op)
    mats=[]
    for j,left in enumerate(options):
        right=options[(j+1)%n]
        matrix=[]
        for _,_,u in left:
            selfgap=dense2(u,u,[0,P])
            matrix.append([min(selfgap,*(dense2(u,v,[P,k*P]) for k in (-1,0,1))) for _,_,v in right])
        mats.append(np.asarray(matrix))
    candidates=[]
    for chosen in product(*(range(len(op)) for op in options)):
        d=min(int(mats[i][chosen[i],chosen[(i+1)%n]]) for i in range(n))
        states=[op[j] for op,j in zip(options,chosen)]
        plan=tuple(s[0] for s in states)
        shift=sum(abs(x)+abs(y) for _,x,y in plan)
        half=sum(int(q>=2) for q,_,_ in plan)
        for free in [0,1]:
            changes=sum(int(s[1][free]>0) for s in states)
            area=sum(s[1][free] for s in states)
            candidates.append((free,d,plan,area,(changes,shift,half)))
    return candidates

def compare(lib,f,common,t):
    candidates=enumerated(lib,f,common)
    model=Repair(lib,common,f)
    n=len(lib)
    checked=0
    for target in [t,max(q[1] for q in candidates),max(q[1] for q in candidates)+1]:
        for motion in ['rot','x','xy']:
            for free in [0,1]:
                options=[]
                for fr,d,plan,h,cheap in candidates:
                    if fr!=free or d<target:continue
                    if motion=='rot' and any(x!=0 or y!=0 for q,x,y in plan):continue
                    if motion=='x' and any(y!=0 for q,x,y in plan):continue
                    options.append((plan,h,cheap))
                for rule in ['area','cheap']:
                    v=model.optimize(target,motion,rule,free)
                    assert (v is not None)==bool(options)
                    if options:
                        if rule=='area':
                            value,plan=min((s[1],s[0]) for s in options)
                        else:
                            (count,distance,half),plan=min((s[2],s[0]) for s in options)
                            value=(count*(2*len(lib[0])*n+1)+distance)*(n+1)+half
                        assert v['cost']==value,(v,value)
                        assert tuple(v['plan'])==plan,(v,plan)
                        assert v['lower_bound']['bound']<=value
                    checked+=1
    return checked

def synthetic():
    rng=np.random.default_rng(20261221)
    checked=0
    rows=0
    for common in [0,1]:
        for i in range(12):
            lib=np.zeros((3,8,8),dtype='u1')
            for j,a in enumerate(lib):
                x,y=map(int,rng.integers(1,3,size=2))
                a[x:x+5,y:y+5]=rng.integers(0,2,size=(5,5))
                a[x,y]=1
                a[x+4,y+4]=1
                if i%3==j:a[1,1]=1;a[-2,-2]=1
            checked+=compare(lib,1,common,4+i%6)
            rows+=1
    return dict(synthetic_masks=rows,comparisons=checked)

def real():
    rng=np.random.default_rng(20261221)
    controls=[]
    for i,common in product([15,31,36],[0,1]):
        lib=library(i)[0]
        model=Repair(lib,common)
        j=int(rng.integers(0,8))
        item=next(a for a in model.poses if a.index==j)
        for pos,(q,x,y) in enumerate(item.pose):
            z=np.roll(np.rot90(lib[j],q),(x,y),axis=(0,1))
            for free in [0,1]:
                assert int(item.h[free,pos])==np.count_nonzero(z!=np.rot90(lib[j],common*free))
        controls.append(dict(idx=i,common=common,cell=j,n_poses=len(item.pose)))
    return controls

if __name__=='__main__':print(synthetic())
