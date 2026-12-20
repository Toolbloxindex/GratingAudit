"""Development-only O0 source audit, orientation, and full-grating screen."""
from pathlib import Path
import json,time,sys,psutil
import numpy as np
from optics.modal import forward,CIRCULAR,reciprocal
from optics.data import stamp,library,orient,REPORT,DEV,WAVES,substrate,sha
def usage():
    m=psutil.Process().memory_info()
    p=int(max(m.rss,getattr(m,'peak_wset',0)))
    if p>1_000_000_000:raise MemoryError('budget')
    return p
def summarize(relative,absolute):
    u=np.array(relative);v=np.array(absolute)
    return dict(relative=u.tolist(),absolute=v.tolist(),min_rel=float(u.min()),mean_rel=float(u.mean()),min_abs=float(v.min()),mean_abs=float(v.mean()),
        unpol_min_abs=float(v.mean(axis=-1).min()),unpol_mean_abs=float(v.mean()))
def local(mask,h,waves,rad,method):
    jt=np.empty((len(waves),len(mask),2,2),dtype='c16')
    balance=0.
    for i,wl in enumerate(waves):
        for j,cell in enumerate(mask):
            q=forward(cell,wl,h,rad,method=method)
            if q['balance']>1.e-6:raise ArithmeticError('energy')
            balance=max(balance,q['balance'])
            jt[i,j]=CIRCULAR.conj().T@q['jones0']@CIRCULAR/np.sqrt(substrate(wl))
    # A 90 degree rotation changes sign only on helicity-flipping Jones coefficients.
    bits=(np.arange(256)[:,None]>>np.arange(8)[None,:])&1
    transformed=np.broadcast_to(jt[None],(256,)+jt.shape).copy()
    transformed[:,:,:,0,1]*=1-2*bits[:,None,:]
    transformed[:,:,:,1,0]*=1-2*bits[:,None,:]
    p=np.abs(np.fft.fft(transformed,axis=2,norm="forward"))**2
    p=p.sum(axis=-2)
    absolute=p[:,:,1]
    relative=absolute/p.sum(axis=2)
    objective=np.mean(relative,axis=(1,2))
    winner=int(np.argmax(objective[:128]))
    stats=summarize(relative[winner],absolute[winner])
    stats.update(mask=winner,term_count=q['terms'],balance=balance,tie_error=float(np.max(np.abs(relative[:128]-relative[::-1][:128]))),
        gap=float(np.sort(objective[:128])[-1]-np.sort(objective[:128])[-2]))
    return stats
def isolated(index,rad,method):
    path=REPORT/f'local_{index}_{method}_{rad}.json'
    if path.exists():return json.loads(path.read_text())
    t=time.perf_counter();cpu=time.process_time()
    lib,source=library(index)
    r=local(lib,source['thickness'],WAVES,rad,method)
    r.update(when=stamp(),layout=source,idx=index,radius=rad,method=method,official=float(source['rec']['eval_metric']),
        cpu=time.process_time()-cpu,seconds=time.perf_counter()-t,peak=usage())
    path.write_text(json.dumps(r,indent=2))
    return r
def joined(index,mask90,all90,mask180,rad,method,solver='eig',k=12,waves=WAVES):
    file=REPORT/f'joined_{index}_{mask90}_{int(all90)}_{mask180}_{method}_{solver}_{k}_{rad}.json'
    if file.exists() and waves==WAVES:return json.loads(file.read_text())
    t=time.perf_counter();cpu=time.process_time()
    lib,source=library(index)
    a=orient(lib,mask90,all90,mask180)
    results=[];balance=0.
    for wl in waves:
        q=forward(a,wl,source['thickness'],rad,method=method,solver=solver,steps=k)
        results.append((q['relative'],q['absolute']))
        balance=max(balance,q['balance'])
        if balance>1e-6:raise ArithmeticError('flux residual')
        peak=usage()
    rel,ab=zip(*results)
    r=summarize(rel,ab)
    r.update(when=stamp(),idx=index,source_sha256=source['mask_sha256'],mask=mask90,all90=bool(all90),mask180=mask180,layout_sha256=sha(a.tobytes()),radius=rad,
        method=method,solver=solver,steps=k,terms=q['terms'],balance=balance,seconds=time.perf_counter()-t,cpu=time.process_time()-cpu,peak=peak)
    if waves==WAVES:file.write_text(json.dumps(r,indent=2))
    return r
def inspect(mode):
    if mode=='local':
        for rad in [4.,6.,8.]:
            for method in ('normal','direct'):
                for idx in DEV:
                    r=isolated(idx,rad,method)
                    print(idx,rad,method,r['mask'],np.round([r['min_rel'],r['official'],r['mean_abs'],r['gap']],5),r['cpu'],r['peak'],flush=True)
    elif mode=='joined':
        for radius in (2.5,3.,3.5,4.):
            for idx in DEV:
                m=isolated(idx,8.,'normal')['mask']
                a,b=[joined(idx,m,q,0,radius,'normal') for q in (0,1)]
                print(idx,radius,a['terms'],m,np.round([a['min_rel'],b['min_rel'],b['mean_abs']-a['mean_abs']],4),round(a['cpu']+b['cpu'],2),b['peak'],flush=True)
    else:raise ValueError(mode)
if __name__=="__main__":inspect(sys.argv[1])

