"""Small independent SPECTRA-RCWA timing and validation probe.

Default mode prints instructions only. Supply --mode cpu for the inexpensive
local two-mask check. The CUDA path requires a live user-supplied rate and
authorization. Runtime timers cannot stop billing or disconnect a notebook.
"""
from pathlib import Path
import os,json,base64,hashlib,time,statistics,sys,dataclasses,math
from datetime import datetime,timezone
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[k]='1'

RECORD={'url': 'https://raw.githubusercontent.com/invrs-io/leaderboard/ed27c5c872940658e637ef37b6554e01785bd04c/challenges/meta_atom_library/solutions/241024_mfschubert_9796b562f3885db2952c3fbcd66b387ec160da2b40ba04c20b35438046de0fdc.json', 'blob': 'afd960493b3e41d964fcfb645483d6493ecd8ec9', 'mask': '0fd9d5be91a9ec88c331ce02049b51fbd77230e37cdfd006ce3dd3ce64e80278', 'height': 0.5280741796285056, 'silica': 1.4565349736401405, 'epsilon': 5.481605310825, '3': [{'absolute': [0.81521769990739, 0.8175715365852011], 'relative': [0.9356384041621857, 0.9364210351736111], 'terms': 211}, {'absolute': [0.7393058590400071, 0.7423753275787868], 'relative': [0.909688494351898, 0.9094312583800527], 'terms': 211}], '5': [{'absolute': [0.8184683469522885, 0.8207559299037038], 'relative': [0.9356721810244385, 0.9363040083985328], 'terms': 615}, {'absolute': [0.7482157914200949, 0.7509773086111317], 'relative': [0.9151827729393979, 0.9148167038075119], 'terms': 615}], '7': [{'absolute': [0.8180507957195853, 0.820317722493183], 'relative': [0.9349898193938075, 0.9356476103031177], 'terms': 1207, 'cpu_red': 59.40625}, {'absolute': [0.7491890176578506, 0.7519165057703847], 'relative': [0.9157269271122417, 0.9153665337424037], 'terms': 1207, 'cpu_red': 61.140625}]}
WHEEL='spectra-rcwa==1.7.4 --hash=sha256:52ac0d229d69b475f9ed7983613cb50b0f21777d4f1b362b2fd59d6d4a6ebfa4'
def load_layout(np,cache,download):
    f=Path(cache)
    if f.is_file():
        rec=json.loads(f.read_text(encoding='utf8'))
        a=np.unpackbits(np.frombuffer(base64.b64decode(rec['packed'],validate=True),dtype='u1')).reshape(8,80,80)
        h=float(rec['thickness'])
    else:
        if not download:
            raise RuntimeError('No cached layout. Allow only the public pinned mask with --public-layout.')
        import urllib.request
        with urllib.request.urlopen(RECORD['url'],timeout=20) as r:
            if r.geturl()!=RECORD['url']:raise ValueError('unexpected redirect')
            payload=r.read(500_001)
        if len(payload)>500_000:raise ValueError('layout exceeds cap')
        blob=hashlib.sha1(b'blob '+str(len(payload)).encode()+b'\0'+payload,usedforsecurity=False).hexdigest()
        if blob!=RECORD['blob']:raise ValueError('layout artifact mismatch')
        rec=json.loads(payload)
        def arr(part):
            q=rec[part][1]['array'][1]
            dt={'float32':'<f4','float64':'<f8'}[q['dtype']]
            return np.frombuffer(base64.b64decode(q['bytes'],validate=True),dtype=dt).reshape(q['shape'])
        a=arr('density');h=float(arr('thickness'))
        if a.shape!=(8,80,80) or np.any((a!=0)&(a!=1)):raise ValueError('nonbinary')
        a=a.astype('u1')
    if hashlib.sha256(a.tobytes()).hexdigest()!=RECORD['mask'] or abs(h-RECORD['height'])>1e-10:
        raise ValueError('geometry not identical to the CPU reference')
    return a,h

def evaluate(mask,h,radius,device,np,torch,sr):
    wl=.65
    n0=RECORD['silica'];eps=RECORD['epsilon']
    cfg=dataclasses.replace(sr.DEFAULT,factorization='normal',fused_kernels=device=='cuda',
                            handwritten_backward=False)
    s=sr.Stack(period_um=(3.2,.4),thickness_um=h,density_shape=mask.shape,
        fourier_orders=(8*radius,radius),eps_design=eps,eps_fill=1.,eps_in=n0*n0,
        eps_out=1.,truncation='circular')
    f=sr.RCWAForward(stack=s,rays=(sr.Ray(0.,0.,1.),),wavelengths_nm=(650.,),
                     device=device,dtype=torch.complex64,config=cfg)
    x=torch.as_tensor(mask.copy(),dtype=torch.float32,device=device)
    with torch.no_grad():t,r=f.amplitudes([(x,h)])
    C=np.asarray([[1.,1.],[-1j,1j]])/np.sqrt(2.)
    orders=np.asarray(s.order_list())
    def flux(u,n):
        ex,ey=np.split(u[0].detach().cpu().numpy()@C,2)
        kx=orders[:,0,None]*wl/3.2;ky=orders[:,1,None]*wl/.4
        kz=np.sqrt(np.clip(n*n-kx*kx-ky*ky,0.,None))
        z=np.abs(kx*ex+ky*ey)**2/np.maximum(kz,1.e-9)
        return np.where(kz>0,(kz*(np.abs(ex)**2+np.abs(ey)**2)+z)/n0,0.)
    T=flux(t,1.);R=flux(r,n0)
    a=T[s.order_list().index((1,0))]
    balance=float(np.max(np.abs(T.sum(axis=0)+R.sum(axis=0)-1.)))
    return dict(terms=len(orders),absolute=a.tolist(),relative=(a/T.sum(axis=0)).tolist(),balance=balance)

def probe(mode='inspect',cache='cache/optics/24.json',public_layout=False,
          authorized=False,cu_hour=None,cu_cap=None,seconds=300.,full_cpu=False,receipt='optics-calibration.json'):
    if mode=='inspect':
        print('No solve started. CPU quick check requires the pinned layout. CUDA also requires explicit authorization and a live CU/hour quote.')
        return
    if mode not in ('cpu','cuda'):raise ValueError('mode')
    if mode=='cuda':
        if not authorized:raise PermissionError('CUDA calibration requires authorization')
        if not cu_hour or not cu_cap or not all(math.isfinite(x) for x in (cu_hour,cu_cap,seconds)):
            raise ValueError('supply the currently displayed CU/hour rate, cap and maximum seconds')
        if not (0<cu_hour and 0<cu_cap<=5 and 0<seconds<=600):
            raise ValueError('cap must be positive and ≤5 CU, timer positive and ≤600 seconds')
        seconds=min(seconds,3600.*cu_cap/cu_hour)
        if seconds<40:raise ValueError('insufficient timing margin for calibration')
    else:
        seconds=600. if full_cpu else 90.
    started=time.perf_counter()
    report=dict(when=datetime.now(timezone.utc).isoformat(),mode=mode,rate=cu_hour,cap=cu_cap,
                time_limit=seconds,source=RECORD['blob'],status='started',samples=[])
    def save():
        report['elapsed']=time.perf_counter()-started
        if mode=='cuda':report['estimated_compute_units']=report['elapsed']*cu_hour/3600.
        Path(receipt).write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf8')
    try:
        import numpy as np
        import torch
        import spectra_rcwa as sr
        if sr.__version__.lstrip('v')!='1.7.4':raise RuntimeError('use spectra-rcwa 1.7.4')
        torch.set_num_threads(1)
        report.update(torch=torch.__version__,solver=sr.__version__,numpy=np.__version__)
        if mode=='cuda':
            if not torch.cuda.is_available():raise RuntimeError('no CUDA accelerator')
            if not hasattr(torch.cuda,'_compile_kernel'):raise RuntimeError('SPECTRA complex64 CUDA requires PyTorch 2.8+ with NVRTC support')
            report.update(gpu=torch.cuda.get_device_name(),cuda=torch.version.cuda)
            torch.backends.cuda.matmul.allow_tf32=False
            free,total=torch.cuda.mem_get_info()
            report.update(free_start=int(free),total=int(total))
            if free<4_000_000_000:raise MemoryError('less than 4 GB free for probe')
        a,h=load_layout(np,cache,public_layout)
        save()
        runlist=[(3,0),(3,1)]
        if mode=='cuda' or full_cpu:runlist.extend([(5,0),(5,1),(7,0),(7,1)])
        if mode=='cuda':runlist.extend([(7,0),(7,1),(7,0),(7,1)])
        for rad,q in runlist:
            elapsed=time.perf_counter()-started
            reserve=10. if rad<=3 else (20. if rad==5 else 30.)
            if elapsed+reserve>=seconds:raise TimeoutError('stopped before the next solve near the time limit')
            if mode=='cuda':
                torch.cuda.synchronize()
                torch.cuda.reset_peak_memory_stats()
                if torch.cuda.mem_get_info()[0]<3_000_000_000:raise MemoryError('low device memory')
            mask=np.rot90(a,q,axes=(1,2)).reshape(640,80)
            t=time.perf_counter()
            measured=evaluate(mask,h,rad,mode,np,torch,sr)
            if mode=='cuda':torch.cuda.synchronize()
            measured.update(seconds=time.perf_counter()-t,radius=rad,turn=q)
            if mode=='cuda':
                measured.update(peak_allocated=int(torch.cuda.max_memory_allocated()),peak_reserved=int(torch.cuda.max_memory_reserved()))
            ref=RECORD[str(rad)][q]
            error=float(max(np.max(np.abs(np.asarray(measured[k])-ref[k])) for k in ('absolute','relative')))
            measured['error']=error
            if not math.isfinite(error+measured['balance']):raise ArithmeticError('nonfinite field result')
            report['samples'].append(measured)
            save()
            print('terms',measured['terms'],'quarter turn',q,'seconds',round(measured['seconds'],3),'power',round(sum(measured['absolute'])/2,6),'max error',format(error,'.3g'),flush=True)
            if measured['terms']!=ref['terms'] or error>.001 or measured['balance']>.001:raise ArithmeticError('failed reference or energy check')
            if time.perf_counter()-started>seconds:raise TimeoutError('soft runtime target exceeded by a solve')
            if mode=='cuda' and measured['peak_reserved']>.75*report['total']:raise MemoryError('reserved more than 75% of device memory')
        if mode=='cuda':
            warm=[v['seconds'] for v in report['samples'] if v['radius']==7][2:]
            sec=statistics.median(warm)
            ratio=statistics.mean(r['cpu_red'] for r in RECORD['7'])/sec
            report.update(warm_median=sec,local_cpu_ratio=ratio,performance_gate=ratio>=5,
                estimate_22_red_cost=22*sec*cu_hour/3600.)
            print('Warm median',round(sec,4),'s. Ratio to measured local single-thread CPU',round(ratio,2))
            if ratio<5:print('Stop after calibration. No useful speed gate yet.')
        report['status']='complete'
    except Exception as exc:
        report['status']='stopped'
        report['reason']=str(exc)
        raise
    finally:
        save()
        if mode=='cuda':print('Disconnect and delete the runtime now. This script cannot stop notebook billing.')
    return report

def cli():
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',choices=['inspect','cpu','cuda'],default='inspect')
    p.add_argument('--cache',default='cache/optics/24.json')
    p.add_argument('--public-layout',action='store_true')
    p.add_argument('--authorized',action='store_true')
    p.add_argument('--cu-hour',type=float)
    p.add_argument('--cu-cap',type=float)
    p.add_argument('--seconds',type=float,default=300.)
    p.add_argument('--full-cpu',action='store_true')
    p.add_argument('--receipt',default='optics-calibration.json')
    probe(**vars(p.parse_args()))

if __name__=='__main__':cli()
