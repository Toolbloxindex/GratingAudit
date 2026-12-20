"""Independent all-order optical ranking and spacing certificate for row 26."""
import numpy as np
import csv,time,json,math,psutil
from itertools import permutations,combinations,product
from optics.data import REPORT,STORE,sha,stamp
from optics.plan_verify import read_file,source_bytes,Shape,rotate,pair_upper
def geometry():
    raw=source_bytes(read_file(STORE/'26.json'))
    all_shapes=[]
    for i in range(8):
        pts={divmod(j,80) for j,v in enumerate(raw[i*6400:(i+1)*6400]) if v}
        all_shapes.append([Shape(rotate(pts,q)) for q in range(4)])
    self2=[[u.bound for u in row] for row in all_shapes]
    spare=[[v.x1-v.x0+12 for v in group] for group in all_shapes]
    assert all(min(row)>=256 for row in self2[:6])
    assert all(min(row)>=26 for row in spare[:6])
    assert all([v>=256 for v in row]==[True,False,True,False] for row in self2[6:])
    assert all(min(row)>=12 for row in spare[6:])
    pair=[[pair_upper(all_shapes[i][q],all_shapes[j][r]) for q,r in product((0,2),repeat=2)]
          for i,j in [(6,7),(7,6)]]
    assert pair==[[200,145,145,200]]*2
    return dict(source=sha(raw),self_squared=self2,horizontal_spare=spare,pair_squared=pair)
def verify():
    started=time.process_time()
    info=geometry()
    source=read_file(REPORT/'O9_local_26.json');score=read_file(REPORT/'O9_score.json')
    assert source['layout']==info['source']
    jones=np.array(source['real'])+1j*np.array(source['imag'])
    with (REPORT/'O9_orders.csv').open() as f:records=list(csv.DictReader(f))
    assert len(records)==5040
    swaps=set()
    for i,j in combinations(range(8),2):
        a=list(range(8));a[i],a[j]=a[j],a[i]
        p=a.index(0);swaps.add(tuple(a[p:]+a[:p]))
    assert len(swaps)==28
    classes=np.array([[(k>>j)&1 for j in range(8)] for k in range(128)])
    signs=(1-2*classes)[:,None,:]
    cases=0;direct_count=0;discrepancy=0.;best={};n_nonadjacent=0
    def retain(key,rank,i,k):
        if key not in best or rank>best[key][0]+1e-10:best[key]=(float(rank),int(i),int(k))
    for i,tail in enumerate(permutations(range(1,8))):
        order=(0,*tail);line=records[i]
        assert list(order)==[int(v) for v in line['order_0_based'].split()]
        assert (order in swaps)==bool(int(line['simple']))
        a,b=order.index(6),order.index(7)
        nonadjacent=(a-b)%8 not in (1,7)
        n_nonadjacent+=int(nonadjacent)
        allowed=(classes[:,a]==classes[:,b])&nonadjacent
        cases+=int(allowed.sum())
        # Full discrete transforms of all output orders. No Parseval shortcut.
        fields=jones[:,order]
        diag=np.abs(np.fft.fft(np.stack((fields[:,:,0,0],fields[:,:,1,1]),axis=2),axis=1)/8)**2
        cross=np.stack((fields[:,:,1,0],fields[:,:,0,1]),axis=2)
        converted=np.abs(np.fft.fft(cross[None]*signs[:,:,:,None],axis=2)/8)**2
        both=diag[None]+converted
        ratios=both[:,:,1]/both.sum(axis=2)
        means=ratios.mean(axis=(1,2));mins=ratios.min(axis=(1,2))
        k=int(np.flatnonzero(means>=means.max()-1.e-10)[0])
        assert k==int(line['rotation'])
        assert bool(allowed[k])==bool(int(line['feasible']))
        discrepancy=max(discrepancy,abs(float(line['minimum'])-mins[k]),abs(float(line['mean_rel'])-means[k]),
            abs(float(line['mean_abs'])-both[k,:,1].mean()))
        retain('uncapped',mins[k],i,k)
        if allowed[k]:
            direct_count+=1
            retain('feasible',mins[k],i,k)
            if order in swaps:retain('simple',mins[k],i,k)
        if allowed.any():
            u=int(np.flatnonzero(allowed&(mins>=mins[allowed].max()-1.e-10))[0])
            retain('alternative',mins[u],i,u)
            if order in swaps:retain('alternative_simple',mins[u],i,u)
        if i%200==0:
            if time.process_time()-started>150 or psutil.Process().memory_info().rss>750_000_000:raise TimeoutError('review')
    assert discrepancy<1e-10 and cases==230400 and n_nonadjacent==3600
    assert direct_count==score['count']['feasible']
    for label,(v,i,k) in best.items():
        w=score['winners'][label]
        assert w['order_idx']==i and w['index']==k and abs(w['minimum']-v)<1.e-10
    result=dict(when=stamp(),geometry=info,nonadjacent=n_nonadjacent,classes=cases,eligible=direct_count,
        all_orders=5040,checked_optima=best,max_error=float(discrepancy),cpu=time.process_time()-started)
    (REPORT/'O9_verify.json').write_text(json.dumps(result,indent=2))
    print(cases,direct_count,'FFT delta',discrepancy,best,'CPU',result['cpu'])
if __name__=='__main__':verify()
