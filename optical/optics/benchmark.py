"""Independent SPECTRA-RCWA verification on the same physical gratings."""
from pathlib import Path
import dataclasses,sys,time,json,gc,math
import numpy as np
from optics.data import stamp,library,orient,REPORT,DEV,WAVES,substrate,eps_tio2,sha
from optics.o0 import summarize,usage
from optics.modal import CIRCULAR
if Path('vendor/optical').exists():sys.path.insert(0,str(Path('vendor/optical').resolve()))
import torch
import spectra_rcwa as sr
torch.set_num_threads(1);torch.set_num_interop_threads(1)

@torch.no_grad()
def independent(arr,wl,h,rad,method='normal',device='cpu',precision='f64',subdivision=1,control=False,shape='circular'):
    """Propagate exact handed fields with a distinct implementation and pixel quadrature."""
    tiles=arr.shape[0]//arr.shape[1]
    if arr.shape[0]!=tiles*arr.shape[1]:raise ValueError(arr.shape)
    a=np.repeat(np.repeat(arr,subdivision,axis=0),subdivision,axis=1)
    cfg=dataclasses.replace(sr.DEFAULT,factorization=method,
        fused_kernels=(device=='cuda' and precision=='f32'),handwritten_backward=False)
    orders=(int(round(rad*tiles)),int(round(rad)))
    n0=substrate(wl)
    s=sr.Stack(period_um=(tiles*.4,.4),thickness_um=h,density_shape=a.shape,fourier_orders=orders,eps_design=eps_tio2(wl),
        eps_fill=1.,eps_in=n0*n0,eps_out=1.,truncation=shape)
    ray=sr.Ray(0.,0.,1.)
    dtype=torch.complex128 if precision=='f64' else torch.complex64
    real=torch.float64 if precision=='f64' else torch.float32
    f=sr.RCWAForward(stack=s,rays=(ray,),wavelengths_nm=(1000*wl,),device=device,dtype=dtype,config=cfg)
    x=torch.as_tensor(np.asarray(a,dtype='f8').copy(),dtype=real,device=device)
    o=np.array(s.order_list())
    t,r=f.amplitudes([(x,h)])
    trans=t[0].cpu().numpy();ref=r[0].cpu().numpy()
    def power(ampl,n):
        kx=o[:,0]*wl/(.4*tiles)
        ky=o[:,1]*wl/.4
        disc=n*n-kx*kx-ky*ky
        if np.any(np.abs(disc)<1.e-10):raise ValueError('cutoff')
        q=np.sqrt(np.clip(disc,0.,None))[:,None]
        ex,ey=np.split(ampl,2)
        return (q*(np.abs(ex)**2+np.abs(ey)**2)+np.where(q>0,np.abs(kx[:,None]*ex+ky[:,None]*ey)**2/np.maximum(q,1.e-9),0.))/n0
    T=power(trans@CIRCULAR,1.)
    R=power(ref@CIRCULAR,n0)
    target=s.order_list().index((1,0))
    zero=s.order_list().index((0,0))
    value=dict(terms=len(o),absolute=T[target].tolist(),relative=(T[target]/T.sum(axis=0)).tolist(),
        balance=float(np.max(np.abs(T.sum(axis=0)+R.sum(axis=0)-1.))),
        jones0=trans[[zero,zero+len(o)]],amplitudes=trans,orders=o)
    if control:
        u,v=f.efficiencies([(x,h)])
        value['flux_discrepancy']=float(max(np.max(np.abs(u[0].cpu().numpy()-power(trans,1.))),np.max(np.abs(v[0].cpu().numpy()-power(ref,n0)))))
    return value

def external(index,mask90,all90,mask180,rad,method='normal',device='cpu',precision='f64',subdivision=1,shape='circular',waves=WAVES):
    destination=REPORT/f'benchmark_{index}_{mask90}_{int(all90)}_{mask180}_{method}_{device}_{precision}_{subdivision}_{shape}_{rad}.json'
    if destination.exists() and waves==WAVES:return json.loads(destination.read_text())
    t=time.perf_counter();cpu=time.process_time()
    lib,source=library(index)
    arr=orient(lib,mask90,all90,mask180)
    results=[];balance=0.
    for wl in waves:
        q=independent(arr,wl,source['thickness'],rad,method=method,device=device,precision=precision,subdivision=subdivision,shape=shape)
        results.append((q['relative'],q['absolute']))
        balance=max(balance,q['balance'])
        if balance>(1.e-6 if precision=='f64' else 1.e-3):raise ArithmeticError('flux residual')
        peak=usage() if device=='cpu' else int(torch.cuda.max_memory_allocated())
    rel,ab=zip(*results)
    r=summarize(rel,ab)
    r.update(when=stamp(),idx=index,source_sha256=source['mask_sha256'],mask=mask90,all90=bool(all90),mask180=mask180,layout_sha256=sha(arr.tobytes()),radius=rad,
        method=method,solver='spectra-rcwa',version=sr.__version__,torch=torch.__version__,device=device,precision=precision,subdivision=subdivision,shape=shape,
        terms=q['terms'],balance=balance,seconds=time.perf_counter()-t,cpu=time.process_time()-cpu,peak=peak)
    if waves==WAVES:destination.write_text(json.dumps(r,indent=2))
    return r
def audit():
    from optics import modal
    # Compare identical discretization in the direct multiplication rule.
    # This changes the local test only. O0 uses integrated voxel coefficients.
    a,s=library(27);arr=orient(a,2)
    h=s['thickness'];wl=.55
    original=modal.convolution
    modal.convolution=lambda arr,orders:original(arr,orders,exact=False)
    try:local=modal.forward(arr,wl,h,2.,method='direct')
    finally:modal.convolution=original
    remote=independent(arr,wl,h,2.,method='laurent',control=True)
    assert np.array_equal(remote['orders'],local['orders'])
    residual=float(np.max(np.abs(remote['amplitudes']-local['full'])))
    norm=float(np.max(np.abs(local['absolute']-remote['absolute'])))
    fields=dict(when=stamp(),torch=torch.__version__,spectra=sr.__version__,amplitude_error=residual,power_error=norm,
        energy_residual=remote['balance'],flux=remote['flux_discrepancy'],peak=usage(),orders=remote['terms'])
    print(fields,flush=True)
    (REPORT/'external_audit.json').write_text(json.dumps(fields,indent=2))
    assert residual<1e-5 and norm<1e-6 and fields['flux']<1e-6
def run():
    audit()
    for rad in [3,4,5]:
        for idx in [27,24,0]:
            m={27:2,24:0,0:30}[idx]
            p,q=[external(idx,m,flag,0,rad) for flag in (0,1)]
            print(rad,idx,p['terms'],np.round([p['min_rel'],q['min_rel'],q['mean_abs']-p['mean_abs']],4),round(p['cpu']+q['cpu'],2),p['peak'],q['peak'],flush=True)
            gc.collect()
if __name__=="__main__":run()

