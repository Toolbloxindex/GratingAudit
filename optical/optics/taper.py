"""Independent red-channel time-domain check, in free-space microns and c*t."""
from pathlib import Path
import numpy as np
from numba import njit
import sys,time,json,math,psutil
from optics.data import substrate,eps_tio2,orient,library,REPORT,stamp
from optics.checks import fresnel

@njit(cache=True)
def advance(Ex,Ey,Ez,Hx,Hy,Hz,U,V,W,Z,ax,ay,az,ch,ce,
            S,source,sourceplane,pol,probe,osc,start,stop,record):
    # Cell locations (i,j,k). E components are advanced half a cell in
    # their own direction, H components in the other two directions.
    nx=Ex.shape[2]-2;ny=Ex.shape[1]-2;nz=Ex.shape[0]
    for step in range(start,stop):
        for k in range(nz-1):
            # Forward periodic differences for E.
            for j in range(1,ny+1):
                Ey[k,j,nx+1]=Ey[k,j,1]
                Ez[k,j,nx+1]=Ez[k,j,1]
            for i in range(1,nx+1):
                Ex[k,ny+1,i]=Ex[k,1,i]
                Ez[k,ny+1,i]=Ez[k,1,i]
            a,b=ch[k,0],ch[k,1]
            if a==0.:
                for j in range(1,ny+1):
                    for i in range(1,nx+1):
                        Hx[k,j,i]+=S*((Ey[k+1,j,i]-Ey[k,j,i])-(Ez[k,j+1,i]-Ez[k,j,i]))
                        Hy[k,j,i]+=S*((Ez[k,j,i+1]-Ez[k,j,i])-(Ex[k+1,j,i]-Ex[k,j,i]))
                        Hz[k,j,i]+=S*((Ex[k,j+1,i]-Ex[k,j,i])-(Ey[k,j,i+1]-Ey[k,j,i]))
            else:
                for j in range(1,ny+1):
                    for i in range(1,nx+1):
                        dx=a*U[k,j,i]+b*S*(Ey[k+1,j,i]-Ey[k,j,i])
                        dy=a*V[k,j,i]-b*S*(Ex[k+1,j,i]-Ex[k,j,i])
                        U[k,j,i]+=dx;V[k,j,i]+=dy
                        Hx[k,j,i]+=dx-S*(Ez[k,j+1,i]-Ez[k,j,i])
                        Hy[k,j,i]+=dy+S*(Ez[k,j,i+1]-Ez[k,j,i])
                        Hz[k,j,i]+=S*((Ex[k,j+1,i]-Ex[k,j,i])-(Ey[k,j,i+1]-Ey[k,j,i]))
        for k in range(1,nz-1):
            for j in range(1,ny+1):
                Hy[k,j,0]=Hy[k,j,nx]
                Hz[k,j,0]=Hz[k,j,nx]
            for i in range(1,nx+1):
                Hx[k,0,i]=Hx[k,ny,i]
                Hz[k,0,i]=Hz[k,ny,i]
            a,b=ce[k,0],ce[k,1]
            if a==0.:
                for j in range(1,ny+1):
                    for i in range(1,nx+1):
                        Ex[k,j,i]+=ax[k,j-1,i-1]*((Hz[k,j,i]-Hz[k,j-1,i])-(Hy[k,j,i]-Hy[k-1,j,i]))
                        Ey[k,j,i]+=ay[k,j-1,i-1]*((Hx[k,j,i]-Hx[k-1,j,i])-(Hz[k,j,i]-Hz[k,j,i-1]))
                        Ez[k,j,i]+=az[k,j-1,i-1]*((Hy[k,j,i]-Hy[k,j,i-1])-(Hx[k,j,i]-Hx[k,j-1,i]))
            else:
                for j in range(1,ny+1):
                    for i in range(1,nx+1):
                        dx=a*W[k,j,i]-b*ax[k,j-1,i-1]*(Hy[k,j,i]-Hy[k-1,j,i])
                        dy=a*Z[k,j,i]+b*ay[k,j-1,i-1]*(Hx[k,j,i]-Hx[k-1,j,i])
                        W[k,j,i]+=dx;Z[k,j,i]+=dy
                        Ex[k,j,i]+=dx+ax[k,j-1,i-1]*(Hz[k,j,i]-Hz[k,j-1,i])
                        Ey[k,j,i]+=dy-ay[k,j-1,i-1]*(Hz[k,j,i]-Hz[k,j,i-1])
                        Ez[k,j,i]+=az[k,j-1,i-1]*((Hy[k,j,i]-Hy[k,j,i-1])-(Hx[k,j,i]-Hx[k,j-1,i]))
        for j in range(1,ny+1):
            for i in range(1,nx+1):
                if pol==0:Ex[sourceplane,j,i]+=source[step]
                else:Ey[sourceplane,j,i]+=source[step]
        for plane in range(len(probe)):
            k=probe[plane]
            for j in range(1,ny+1):
                for i in range(1,nx+1):
                    record[step,plane,i-1,0]+=Ex[k,j,i]
                    record[step,plane,i-1,1]+=Ey[k,j,i]

from optics.yee import pml,layer_coeffs,summarize
def simulation(mask,thickness,d=.02,wl=.65,pol=0,end=75.,S=.54,windows=((6,45),(8,60),(10,75))):
    if wl!=.65 or not 0<S<1/np.sqrt(3):raise ValueError('supported red normal illumination only')
    n0=substrate(wl);eps=eps_tio2(wl)
    if n0*.4>=wl:raise ValueError("unexpected propagating y orders")
    cells=lambda x:int(round(x/d))
    nx,ny=[cells(k*.005) for k in mask.shape]
    width=cells(.50)
    k0=width+cells(.73)
    layer_end=k0+int(np.ceil(thickness/d))
    nz=layer_end+cells(.55)+width+1
    sourceplane=k0-cells(.58)
    probe=np.array([k0-cells(.36),k0-cells(.36)+cells(.10),layer_end+cells(.19),layer_end+cells(.19)+cells(.14)],dtype="i4")
    dt=d*S
    t=np.arange(0.,end,dt)
    src=(np.cos(2*np.pi*(t-3.0)/wl)*np.exp(-.5*((t-3.)/.57)**2)).astype('f4')
    osc=np.exp(2j*np.pi*t/wl)
    state=[np.zeros((nz,ny+2,nx+2),dtype='f4') for _ in range(10)]
    coef=layer_coeffs(mask,eps,n0,thickness,d,k0,nz,S)
    damp=pml(nz,width,n0,S)
    rec=np.zeros((len(t),4,nx,2),dtype='f8')
    shots=[]
    time0=time.perf_counter();cpu=time.process_time()
    advance(*state,*coef,*damp,np.float32(S),src,sourceplane,pol,probe,osc,0,len(t),rec)
    for begin,finish in windows:
        if not (finish<=end and ((5.<begin<finish) or begin==finish)):raise ValueError("invalid window")
        h=(t<finish).astype('f8') if begin==finish else .5+.5*np.cos(np.pi*np.clip((t-begin)/(finish-begin),0.,1.))
        v=np.einsum('t,tijk->ijk',osc*h,rec,optimize=False)/ny
        shots.append(summarize(v,n0,wl,d,S,probe)|dict(endpoint=finish,begin=begin))
    mem=psutil.Process().memory_info()
    return dict(when=stamp(),mesh=[nx,ny,nz],d=d,h=thickness,pol=pol,length=end,steps=len(t),measurements=shots,
        seconds=time.perf_counter()-time0,cpu=time.process_time()-cpu,peak=max(mem.rss,getattr(mem,'peak_wset',0)))
def explore():
    lib,s=library(24)
    windows=[(21.,21.)]+[(b,f) for b in (6.,15.,25.) for f in (30.,45.,60.,75.,90.,105.,120.)]
    r=simulation(orient(lib,0,1),s['thickness'],d=.02,pol=1,end=120.,windows=windows)
    (REPORT/'O2_taper.json').write_text(json.dumps(r,indent=2))
    print(r['cpu'],r['peak'])
    for q in r['measurements']:print(q['begin'],q['endpoint'],round(q['target'],6),round(q['balance'],6))
if __name__=="__main__":explore()
