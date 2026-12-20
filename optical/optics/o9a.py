"""Independent odd-order sign identity and feasibility check for O9."""
import numpy as np,json,time,sys,psutil
from optics.o9 import REPORT,ORDERS,BITS,library,Space,stamp,guard,sha
LOCK=REPORT/'O9a_lock.json'
def files():
    from pathlib import Path
    return {f.as_posix():sha(f.read_bytes()) for f in (Path('optics/o9a.py'),REPORT/'O9a.md',REPORT/'O9_lock.json')}
def exchange(mask,k):
    src=BITS[k]
    p=np.arange(8);tog=np.zeros(8,dtype=int)
    for j in range(1,4):
        if (mask>>(j-1))&1:
            p[j],p[j+4]=j+4,j;tog[j]=tog[j+4]=1
    raw=src[p]^tog
    change=1-2*int(raw[-1])
    raw=raw^raw[-1]
    code=int(np.sum(raw*2**np.arange(8)))
    return p,code,change
def spectrum(z,p,code):
    a=z[:,p].copy()
    for i,j in [(0,1),(1,0)]:a[:,:,i,j]*=(1-2*BITS[code])[None,:]
    field=np.fft.fft(a,axis=1,norm='forward')
    converted=np.stack((field[:,:,1,0],field[:,:,0,1]),axis=-1)
    same=np.stack((field[:,:,0,0],field[:,:,1,1]),axis=-1)
    total=(abs(converted)**2+abs(same)**2).sum(axis=1)
    c=abs(converted[:,1])**2
    s=abs(same[:,1])**2
    return converted[:,1::2],c,s,(c+s)/total,total
def test(z,k):
    d0,a0,b0,r0,t0=spectrum(z,np.arange(8),k)
    rows=[]
    for mask in range(8):
        p,code,sign=exchange(mask,k)
        d,a,b,r,t=spectrum(z,p,code)
        err=max(float(np.max(np.abs(x))) for x in [d-sign*d0,a-a0,(r-r0)-(b-b0)/t0,t-t0])
        assert err<1.e-10
        idx=int(np.flatnonzero((ORDERS==p).all(axis=1))[0])
        rows.append(dict(mask=mask,order=p.tolist(),order_idx=idx,sign=sign,index=code,error=err,
            mean_converted=float(a.mean()),mean_conserved=float(b.mean()),mean_relative=float(r.mean()),min_relative=float(r.min()),
            avg_gain=float(r.mean()-r0.mean()),worst_gain=float(r.min()-r0.min())))
    return rows
def run():
    guard();assert json.loads(LOCK.read_text())['files']==files()
    start=time.process_time()
    src=json.loads((REPORT/'O9_local_26.json').read_text())
    z=np.asarray(src['real'])+1j*np.asarray(src['imag'])
    rows=test(z,src['mask'])
    opt=Space(library(26)[0])
    import csv
    with (REPORT/'O9_orders.csv').open() as f:records=list(csv.DictReader(f))
    for r in rows:
        i,k=r['order_idx'],r['index'];entry=records[i]
        r['selected_index']=int(entry['rotation'])
        r['selected_minimum']=float(entry['minimum'])
        r['selected_average']=float(entry['mean_rel'])
        r['selected_feasible']=bool(int(entry['feasible']))
        r['feasible']=opt.decision(i,k) is not None
        r['limit_nm']=float(5*np.sqrt(opt.verify(i,k)))
        r['passes']=r['feasible'] and min(r['avg_gain'],r['worst_gain'])>=-.005
        print(r['mask'],r['index'],r['selected_index'],r['feasible'],round(r['limit_nm'],3),round(r['worst_gain'],6),r['passes'])
        if time.process_time()-start>90 or psutil.Process().memory_info().rss>750_000_000:raise TimeoutError('review')
    result=dict(when=stamp(),rows=rows,max_identity_error=max(r['error'] for r in rows),
        n_feasible=sum(r['feasible'] for r in rows),n_pass=sum(r['passes'] for r in rows),cpu=time.process_time()-start)
    (REPORT/'O9a_score.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':
    if 'freeze' in sys.argv:
        assert not LOCK.exists() and not (REPORT/'O9_local_26.json').exists()
        rng=np.random.default_rng(815)
        z=rng.normal(size=(11,8,2,2))+1j*rng.normal(size=(11,8,2,2))
        err=max(r['error'] for k in (0,86,127) for r in test(z,k))
        LOCK.write_text(json.dumps(dict(when=stamp(),files=files(),synthetic_max_error=err),indent=2))
        print('frozen',err)
    else:run()
