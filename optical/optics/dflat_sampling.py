"""D1 sampling policies. Zero-based integer wavelengths relative to 450 nm."""
import numpy as np
BAND=np.arange(201)
ANCHOR=BAND[::20]
BUDGET=(2,4,10,20)
POOL=np.setdiff1d(BAND,ANCHOR)

def largest_hole(test):
    s=np.sort(np.r_[ANCHOR,test].astype(int))
    i=np.argmax(np.diff(s))
    return int((s[i]+s[i+1])//2)

def fixed(cutoff,k):
    pool=list(map(int,POOL))
    equal=[]
    for z in (np.arange(k)+.5)*200/k:
        j=min(pool,key=lambda p:(abs(p-z),p))
        pool.remove(j)
        equal.append(j)
    mid=[]
    for _ in range(k):mid.append(largest_hole(mid))
    branch=sorted(map(int,POOL),key=lambda j:(abs(450+j-cutoff),j))
    return dict(equal=equal,bisect=mid,cutoff=branch[:k])

def greedy(t):
    m=t.min(axis=1)
    start=m[:,ANCHOR].min(axis=1)
    finish=m.min(axis=1)
    active=(start>=.80)&(finish<.75)
    ordinary=(start>=.80)&(finish<.80)
    deep=start-finish>=.05
    caught=m<.80
    trough=start[:,None]-m>=.05
    selected=[]
    for k in range(max(BUDGET)):
        s=np.stack([(a[:,None]&b).sum(0) for a,b in [(active,caught),(ordinary,caught),(deep,trough)]])
        s[:,ANCHOR]=-1
        s[:,selected]=-1
        j=int(np.lexsort((BAND,-s[2],-s[1],-s[0]))[0])
        if not s[:,j].any():j=largest_hole(selected)
        selected.append(j)
        active&=~caught[:,j]
        ordinary&=~caught[:,j]
        deep&=~trough[:,j]
    return selected

def adaptive(t,method,steps=max(BUDGET)):
    n=t.shape[0]
    rows=np.arange(n)
    chosen=np.broadcast_to(ANCHOR,(n,len(ANCHOR))).copy()
    out=[]
    for _ in range(steps):
        lo,hi=chosen[:,:-1],chosen[:,1:]
        width=hi-lo
        lv=t[rows[:,None],:,lo]
        rv=t[rows[:,None],:,hi]
        if method=='low':merit=-np.minimum(lv,rv).min(axis=2)
        elif method=='steep':merit=np.abs(lv-rv).max(axis=2)
        else:raise ValueError(method)
        merit[width<2]=-np.inf
        pick=np.lexsort((lo,-width,-merit),axis=1)[:,0]
        j=((lo+hi)[rows,pick])//2
        out.append(j)
        chosen=np.sort(np.c_[chosen,j],axis=1)
    return np.stack(out,axis=1)

def schedules(t,schedule,cutoff):
    a={m:adaptive(t,m) for m in ['low','steep']}
    for k in BUDGET:
        for name,f in {**fixed(cutoff,k),'rectangle':schedule[:k]}.items():
            yield k,name,np.broadcast_to(np.array(f),(len(t),k))
        for name,value in a.items():yield k,name,value[:,:k]

def orbits(t,lower=False):
    a,b=np.triu_indices(49,k=int(lower))
    if lower:a,b=b,a
    return t[:,a,b].transpose(1,0,2)

def distribution(d):
    if not len(d):return None
    return dict(zip(('min','p50','p90','p95','p99','max'),map(float,np.quantile(d,[0,.5,.9,.95,.99,1]))))

def decision(t,budget,ix,cut):
    n=len(t)
    m=t.min(axis=1)
    anchor=m[:,ANCHOR].min(axis=1)
    true=m.min(axis=1)
    if ix is not None:
        assert ix.shape==(n,budget) and np.isin(ix,POOL).all() and (np.diff(np.sort(ix,axis=1),axis=1)>0).all()
        probe=np.minimum(anchor[:,None],np.take_along_axis(m,ix,axis=1))
        sampled=probe.min(axis=1)
        crosses=probe<cut
        hit=crosses.any(axis=1)
        cost=np.where(hit,1+crosses.argmax(axis=1),budget)
    else:
        sampled=anchor
        cost=np.zeros(len(t),int)
    pass0=anchor>=cut
    pass1=sampled>=cut
    miss=pass0&(true<cut)
    strict=round(cut-.05,2)
    bad=pass0&(true<strict)
    detected=bad&~pass1
    hidden=bad&pass1
    n0=int(pass0.sum())
    full=190*n0
    early=int(cost[pass0].sum())
    exhaustive=early+int(pass1.sum())*(190-budget)
    return dict(shapes=n,threshold=cut,budget=budget,coarse_pass=n0,remaining_pass=int(pass1.sum()),
                false_pass=int(miss.sum()),uncaught=int((miss&pass1).sum()),severe=int(bad.sum()),
                detected=int(detected.sum()),strict_detected=int((bad&(sampled<strict)).sum()),
                recall=float(detected.sum()/bad.sum()) if bad.any() else None,
                remaining_severe=int(hidden.sum()),worst_uncaught=float(true[hidden].min()) if hidden.any() else None,
                deep_miss=int((sampled-true>=.05).sum()),min_loss=distribution(sampled-true),
                extra_allocated=n0*budget,early_stop=early,full_retest=full,safe_escalation=exhaustive,
                escalation_savings=float(1-exhaustive/full) if full else None)
