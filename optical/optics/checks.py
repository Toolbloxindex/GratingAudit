"""Sanity checks for O0. No photonic helper repository is executed here."""
from pathlib import Path
import numpy as np
import json,time,sys,psutil
from optics.modal import forward
from optics.data import library,substrate,eps_tio2,stamp,REPORT
def maxdiff(a,b):return float(np.max(np.abs(a-b)))
def fresnel(n0,n,n1,h,wl):
    r0=(n0-n)/(n0+n);r1=(n-n1)/(n+n1)
    z=np.exp(2j*np.pi*n*h/wl)
    t=((2*n0)/(n0+n))*(2*n/(n+n1))*z/(1+r0*r1*z*z)
    return t,abs(t)**2*n1/n0
def run():
    start=time.perf_counter();cpu=time.process_time();cases=[]
    arr,record=library(0)
    wl=.55
    h=record['thickness']
    for value in (0,1):
        a=np.full((80,80),value)
        t,p=fresnel(substrate(wl),np.sqrt(eps_tio2(wl)) if value else 1.,1.,h,wl)
        x=forward(a,wl,h,2.)
        cases.append(('film_'+str(value),max(maxdiff(x['jones0'],np.eye(2)*t),maxdiff(x['transmit'].sum(axis=0),p)),1e-8))
    # A non-centrosymmetric layout makes a per-cell rotation a nontrivial control.
    data,info=library(27)
    a=data[np.argmax(np.sum(np.abs(data.astype('f8')-data[:,::-1,::-1]),axis=(1,2)))]
    R=np.array([[0.,-1.],[1.,0.]])
    for method in ('direct','normal'):
        x=forward(a,wl,h,4.,method=method)
        y=forward(np.rot90(a,2),wl,h,4.,method=method)
        z=forward(np.rot90(a),wl,h,4.,method=method)
        cases.append(('rot180_'+method,maxdiff(x['jones0'],y['jones0']),1e-6))
        cases.append(('rot90_'+method,maxdiff(R@x['jones0']@R.T,z['jones0']),1e-6))
        # Two unequal adjacent cells retain a nonzero grating order. Check the
        # complex translation phase and not only its power.
        pair=np.concatenate([a,np.rot90(arr[3])])
        p=forward(pair,wl,h,2.4,method=method)
        u=forward(np.roll(pair,19,axis=0),wl,h,2.4,method=method)
        d=forward(pair,wl,h,2.4,method=method,solver='double')
        phases=np.exp(-2j*np.pi*19*p['orders'][:,0]/pair.shape[0])
        cases.append(('translation_'+method,maxdiff(np.tile(phases,2)[:,None]*p['full'],u['full']),1e-7))
        cases.append(('doubling_'+method,maxdiff(p['transmit'],d['transmit']),1e-4))
        cases.append(('transmission_amplitude_'+method,maxdiff(p['full'],d['full']),1e-4))
        cases.append(('balance_'+method,max(q['balance'] for q in (x,y,z,p,u,d)),1e-6))
    result=dict(when=stamp(),passed=all(val<lim for _,val,lim in cases),cases=cases,seconds=time.perf_counter()-start,
        cpu=time.process_time()-cpu,peak=getattr(psutil.Process().memory_info(),'peak_wset',None))
    (REPORT/'O0_checks.json').write_text(json.dumps(result,indent=2))
    print(result)
if __name__=="__main__":run()

