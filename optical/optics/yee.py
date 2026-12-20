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
                    record[plane,i-1,0]+=osc[step]*Ex[k,j,i]
                    record[plane,i-1,1]+=osc[step]*Ey[k,j,i]

def pml(nz,width,n0,S):
    def coeff(u):
        dist=np.maximum(0,(width-np.minimum(u,nz-1-u))/width)
        r=2.*27.63*S*dist**3/(width*np.where(u<width,n0,1.))
        return np.stack([-r/(1.+r/2),1./(1.+r/2)],axis=1).astype('f4')
    return coeff(np.arange(nz,dtype=float)+.5),coeff(np.arange(nz,dtype=float))

def layer_coeffs(mask,eps,n0,h,d,k0,nz,S):
    size=int(round(d/.005))
    nx,ny=mask.shape[0]//size,mask.shape[1]//size
    if mask.shape!=(nx*size,ny*size) or size<1:raise ValueError("mesh shape")
    def eff(a):
        u,v=a.shape[0]//size,a.shape[1]//size
        # The electric component lies on the transverse edge. Average the
        # parallel microstrips after taking the series response along E.
        r=np.roll(a,size//2,axis=1)
        f=r.reshape(u,size,v,size).mean(axis=1)
        return (1/(1-f+f/eps)).mean(axis=-1)
    ex=eff(mask);ey=eff(mask.T).T
    centered=np.roll(mask,(size//2,size//2),axis=(0,1)).reshape(nx,size,ny,size).mean(axis=(1,3))
    ax,ay,az=[np.empty((nz,ny,nx),dtype='f4') for _ in range(3)]
    for k in range(nz):
        slab=np.clip(h/d-(k-k0)+.5,0.,1.)
        glass=np.clip(k0-k+.5,0.,1.)
        if glass>0:slab=min(slab,1.-glass)
        gap=1-slab-glass
        ax[k]=S/(n0*n0*glass+slab*ex.T+gap)
        ay[k]=S/(n0*n0*glass+slab*ey.T+gap)
        fraction=np.clip(h/d-(k-k0),0.,1.)
        ezsolid=1./(1.-fraction+fraction/eps)
        az[k]=S/(n0*n0 if k<k0 else 1.+(ezsolid-1.)*centered.T)
    return ax,ay,az

def decompose(record,n,wl,d,S,spacing):
    nx=record.shape[1]
    xi=np.fft.fftfreq(nx)
    m=np.rint(xi*nx).astype('i4')
    phase=np.exp(-1j*np.pi*xi)
    q0=np.sin(np.pi*S*d/wl)/S
    f=np.fft.fft(record,axis=1,norm='forward')
    f[:,:,0]*=phase
    kx=np.sin(np.pi*xi)/q0
    legal=kx*kx<n*n
    m=m[legal];f=f[:,legal];kx=kx[legal]
    q=np.sqrt(n*n-kx*kx)
    theta=2*np.arcsin(q*q0)
    z=np.exp(1j*theta[:,None]*spacing)
    if np.min(np.abs(z-z.conj()))<1e-4:raise ValueError("near singular probe spacing")
    plus=(f[1]-f[0]*z.conj())/(z-z.conj())
    minus=f[0]-plus
    y=np.column_stack([n*n/q,q])*np.cos(theta[:,None]/2)
    return m,plus,minus,y

def summarize(record,n0,wl,d,S,probe):
    mi,inc,ref,yi=decompose(record[:2],n0,wl,d,S,probe[1]-probe[0])
    mt,trans,rev,yt=decompose(record[2:],1.,wl,d,S,probe[3]-probe[2])
    def flux(f,Y):return np.sum(np.abs(f)**2*Y,axis=-1)
    i,r=flux(inc,yi),flux(ref,yi)
    t,b=flux(trans,yt),flux(rev,yt)
    p=i[mi==0][0]
    return dict(p0=float(p),zero=float(t[mt==0][0]/p),
        target=float(t[mt==1][0]/p) if np.any(mt==1) else 0.,back=float(t[mt==-1][0]/p) if np.any(mt==-1) else 0.,
        transmission=float(t.sum()/p),reflection=float(r.sum()/p),
        extra_incidence=float(i[mi!=0].sum()/p),extra_exit=float(b.sum()/p),balance=float((r.sum()+t.sum())/p-1))
def simulation(mask,thickness,d=.02,wl=.65,pol=0,end=21.,settle=16.,S=.54,checkpoints=None,taper=None):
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
    if taper is not None:
        if not 5.<taper<end:raise ValueError("invalid taper")
        osc*=0.5+0.5*np.cos(np.pi*np.clip((t-taper)/(end-taper),0.,1.))
    state=[np.zeros((nz,ny+2,nx+2),dtype='f4') for _ in range(10)]
    coef=layer_coeffs(mask,eps,n0,thickness,d,k0,nz,S)
    damp=pml(nz,width,n0,S)
    rec=np.zeros((4,nx,2),dtype='c16')
    shots=[]
    time0=time.perf_counter();cpu=time.process_time();start=0
    for target in sorted(set([min(end,settle),end]+(checkpoints or []))):
        steps=min(len(t),int(np.ceil(target/dt)))
        advance(*state,*coef,*damp,np.float32(S),src,sourceplane,pol,probe,osc,start,steps,rec)
        shots.append(summarize(rec/ny,n0,wl,d,S,probe)|dict(endpoint=target))
        start=steps
    mem=psutil.Process().memory_info()
    return dict(when=stamp(),mesh=[nx,ny,nz],d=d,h=thickness,pol=pol,length=end,steps=len(t),measurements=shots,
        seconds=time.perf_counter()-time0,cpu=time.process_time()-cpu,peak=max(mem.rss,getattr(mem,'peak_wset',0)))
def film():
    score=[]
    _,source=library(24)
    h=source['thickness']
    for d in [.02,.01]:
        for op in [0,1]:
            mask=np.full((80,80),op,dtype='u1')
            _,expected=fresnel(substrate(.65),np.sqrt(eps_tio2(.65)) if op else 1.,1.,h,.65)
            result=simulation(mask,h,d=d)
            measured=result['measurements'][-1]
            result.update(uniform=op,expected=expected,error=abs(expected-measured['zero']))
            print(d,op,round(expected,6),{k:round(measured[k],6) for k in ('zero','reflection','balance','extra_exit')},round(result['cpu'],2),flush=True)
            score.append(result)
    (REPORT/'O2_film.json').write_text(json.dumps(score,indent=2))
if __name__=="__main__":film()

