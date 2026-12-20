"""Normal-incidence reflection classes for in-place half-turns."""
from itertools import combinations
import numpy as np
from optics.place import margins

RIDGE=.001
def states(cells):
    free=[];swap=0;reflection=True
    for i,c in enumerate(cells):
        if min(margins(c))<6:raise ValueError("border frame")
        same=np.array_equal(c,c[::-1,::-1])
        if not same:free.append(i)
        if np.array_equal(c,c[:,::-1]):continue
        if np.array_equal(c[::-1,::-1],c[:,::-1]):swap|=(1<<i)
        else:reflection=False
    if not reflection:swap=0
    legal=[sum(1<<j for k,j in enumerate(free) if (v>>k)&1) for v in range(1<<len(free))]
    reps=[v for v in legal if v<=(v^swap)]
    return dict(free=free,reflectable=reflection,swap=swap,reps=reps,total=len(legal))
def panels(group,degree=2):
    rows=np.asarray(group['reps'])
    free=group['free']
    powers=[tuple(c) for n in range(degree+1) for c in combinations(free,n)]
    A=np.empty((len(rows),len(powers)),float)
    parity=[]
    for j,key in enumerate(powers):
        phi=np.ones(len(rows))
        for col in key:phi*=1-2*((rows>>col)&1)
        A[:,j]=phi
        parity.append(sum((group['swap']>>i)&1 for i in key)%2)
    if not group['reflectable']:return A,A.copy()
    p=np.asarray(parity)
    return A[:,p==0],A[:,p==1]
def choose(group,n=40):
    X=panels(group)
    mats=[np.eye(a.shape[1])*RIDGE for a in X]
    seen=[]
    for i in range(min(n,len(group['reps']))):
        weights=np.zeros(len(group['reps']))
        for a,b in zip(X,mats):
            if a.shape[1]:
                tmp=np.linalg.solve(b,a.T).T
                weights+=np.log1p(np.sum(tmp*a,axis=1))
        weights[seen]=-np.inf
        pick=int(np.argmax(np.round(weights,10)))
        seen.append(pick)
        for a,b in zip(X,mats):b+=np.outer(a[pick],a[pick])
    assert seen[0]==0
    return np.asarray(seen)
def fit(group,ids,observed,degree=2):
    oe=observed.mean(axis=-1)
    od=(observed[...,0]-observed[...,1])/2
    prediction=[]
    for a,y in zip(panels(group,degree),[oe,od]):
        A=a[ids]
        if A.shape[1]:
            c=np.linalg.solve(A.T@A+RIDGE*np.eye(A.shape[1]),A.T@y)
            prediction.append(a@c)
        else:prediction.append(np.zeros((len(a),y.shape[1])))
    ev,od=prediction
    return np.stack([ev+od,ev-od],axis=-1)
def grades(t):
    return np.min(t,axis=(1,2))
def assess(group,obs,n=40):
    chosen=choose(group,n)
    unseen=np.ones(len(obs),bool);unseen[chosen]=False
    held=np.flatnonzero(unseen)
    true=grades(obs)
    def details(x):
        return dict(id=int(x),mask=int(group['reps'][x]),score=float(true[x]))
    out=dict(best=details(np.argmax(true)),base=details(0),
        offered=details(chosen[np.argmax(true[chosen])]),selected_masks=[int(group['reps'][i]) for i in chosen],unseen=int(unseen.sum()))
    for degree,tag in [(1,'linear'),(2,'pairwise')]:
        pred=fit(group,chosen,obs[chosen],degree)
        pred[chosen]=obs[chosen]
        scores=grades(pred)
        pick=int(np.argmax(scores))
        errors=scores[unseen]-true[unseen]
        denom=np.sum((true[unseen]-np.mean(true[unseen]))**2) if len(held) else 0.
        values=dict(chosen=details(pick),forecast=float(scores[pick]),regret=float(true.max()-true[pick]),
            r2=float(1-np.sum(errors**2)/denom) if denom>1.e-15 else None,
            mae=float(np.abs(errors).mean()) if len(held) else None)
        if len(held):values.update(best_new=details(held[np.argmax(scores[unseen])]))
        out[tag]=values
    return out
def controls():
    for q in (0,1):
        m=np.zeros((8,80,80),dtype='u1')
        m[:,10:45,20:60]=1
        g=states(np.rot90(m,q,axes=(1,2)))
        assert (g['swap']==255)==bool(q)
        idx=choose(g)
        phi,odd=panels(g)
        truth=np.random.default_rng(814).normal(0,.01,size=(phi.shape[1],3))
        diff=np.random.default_rng(815).normal(0,.01,size=(odd.shape[1],3))
        v=.6+phi@truth;d=odd@diff
        exact=np.stack([v+d,v-d],axis=-1)
        approx=fit(g,idx,exact[idx])
        assert np.max(np.abs(approx-exact))<.001
        print('synthetic',q,g['swap'],len(g['reps']),phi.shape[1],odd.shape[1],
              np.linalg.matrix_rank(phi[idx]),round(np.max(np.abs(approx-exact)),6))
if __name__=="__main__":controls()
