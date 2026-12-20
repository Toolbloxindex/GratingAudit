"""Independent single-layer, lossless, vector Fourier-modal calculation.

Field convention exp(i k·r - i omega t).  Propagation is along positive z
from glass into vacuum.  Use tangential field E=(Ex,Ey), G=(Hy,-Hx) with
free-space impedance absorbed into H.  Lengths and wavelengths in microns.
"""
import numpy as np
from scipy import linalg as la,ndimage as ndi
from dataclasses import dataclass
from optics.data import eps_tio2,substrate

CIRCULAR=np.array([[1.,1.],[-1j,1j]])/np.sqrt(2.)
def solve(a,b):
    return la.solve(a,b,check_finite=False,assume_a='gen')
def reciprocal(tiles,radius):
    g=int(np.floor(radius*tiles+1.e-9))
    k=int(np.floor(radius+1.e-9))
    x,y=np.mgrid[-g:g+1,-k:k+1]
    sel=(x/tiles)**2+y*y<=radius**2+1e-8
    return np.column_stack([x[sel],y[sel]])
def convolution(arr,orders,exact=True):
    """Truncated product operator, including the finite binary voxel aperture."""
    nx,ny=arr.shape
    u=orders[:,None,0]-orders[None,:,0]
    v=orders[:,None,1]-orders[None,:,1]
    if np.max(np.abs(u))>=nx//2 or np.max(np.abs(v))>=ny//2:raise ValueError("undersampled binary array")
    h=np.fft.fft2(arr,norm='forward')[u%nx,v%ny]
    if exact:
        h*=np.sinc(u/nx)*np.sinc(v/ny)
    return h

def admittance(eps,kx,ky):
    q=np.sqrt(eps-kx*kx-ky*ky+0j)
    if np.any(np.abs(q)<1e-8):raise ValueError('Rayleigh cutoff needs limiting procedure')
    v=kx*ky/q
    return np.block([[np.diag(q+kx*kx/q),np.diag(v)],[np.diag(v),np.diag(q+ky*ky/q)]])

def operators(arr,orders,wl,eps,tiles,method='direct'):
    n=len(orders)
    kx=orders[:,0]*wl/(.4*tiles)
    ky=orders[:,1]*wl/.4
    Id=np.eye(n)
    f=convolution(arr,orders)
    E=Id+(eps-1.)*f
    Einv=la.inv(E,check_finite=False)
    P=np.block([[Id-Einv*kx[:,None]*kx[None,:],-Einv*kx[:,None]*ky[None,:]],
                [-Einv*ky[:,None]*kx[None,:],Id-Einv*ky[:,None]*ky[None,:]]])
    Q=np.block([[E-np.diag(ky*ky),np.diag(kx*ky)],[np.diag(kx*ky),E-np.diag(kx*kx)]])
    if method=='normal':
        # Hermitian normal-vector inverse rule. All multiplications apply the same
        # finite-dimensional convolution basis on both sides of the discontinuity.
        sigma=1.6*arr.shape[1]/80
        l=ndi.gaussian_filter(arr.astype('f8'),sigma=sigma,mode='wrap')
        gx=np.roll(l,-1,axis=0)-np.roll(l,1,axis=0)
        gy=np.roll(l,-1,axis=1)-np.roll(l,1,axis=1)
        g=np.sqrt(gx*gx+gy*gy+1e-9)
        N=np.vstack([convolution(t/g,orders) for t in (gx,gy)])
        D=E-la.inv(Id+(1./eps-1.)*f,check_finite=False)
        Q-=(N@D)@N.conj().T
    elif method!='direct':raise ValueError(method)
    return P,Q,kx,ky

def eigen(P,Q,Y0,Y1,inc,phase):
    ev,W=la.eig(P@Q,check_finite=False)
    # P and Q are separately Hermitian but indefinite. Complex-conjugate
    # eigenvalue pairs may be physical. Take the decaying root for those
    # evanescent modes, and positive real roots for the propagating branch.
    real=np.abs(ev.imag)<1e-10*np.maximum(1.,np.abs(ev))
    q=np.sqrt(np.where(real,ev.real+0j,ev))
    q=np.where(q.imag<0,-q,q)
    if np.min(np.abs(q))<1e-9:raise ValueError('threshold mode')
    Z=np.exp(1j*q*phase)
    V=(Q@W)/q
    Va=Y1@W
    back=solve(V+Va,(V-Va)*Z)
    U=Y0@W
    f=solve((U+V)+((U-V)*Z)@back,2*Y0@inc)
    b=back@f
    ref=W@(f+Z[:,None]*b)-inc
    trans=W@(Z[:,None]*f+b)
    return ref,trans
def double(P,Q,Y0,Y1,inc,phase,k=12):
    """Independent stable small-step transfer followed by repeated slab doubling.

    A fourth-order [2/2] Pade step is converted to a scattering matrix using
    an artificial unit-admittance reference on both sides, then doubled k times.
    Exterior admittances are matched only after obtaining the slab two-port.
    """
    n=len(P)
    eye=np.eye(n,dtype='c16')
    h=phase*(2.**-k)
    A=eye-(h*h/12)*(P@Q)
    B=-.5j*h*P; C=-.5j*h*Q
    # Boundary equations L[out_R, out_L] = R[in_L,in_R]. Despite A22 != A,
    # use the same physical flux coordinates on both faces.
    D=eye-(h*h/12)*(Q@P)
    L=np.block([[A+B,-A-B],[C+D,C+D]])
    R=np.block([[A-B,-A+B],[-C+D,-C+D]])
    S=solve(L,R)
    T=S[:n,:n];R=S[n:,:n]
    if max(np.max(np.abs(S[n:,n:]-T)),np.max(np.abs(S[:n,n:]-R)))>1.e-9:raise ArithmeticError('slab parity')
    for _ in range(k):
        U=solve(eye-R@R,T)
        R=R+(T@R)@U
        T=T@U
    # in_L = (I+Y0)/2 inc + (I-Y0)/2 ref
    # out_L = (I-Y0)/2 inc + (I+Y0)/2 ref
    # in_R = (I-Y1)/2 trans, out_R = (I+Y1)/2 trans
    p0,m0=(eye+Y0)*.5,(eye-Y0)*.5
    p1,m1=(eye+Y1)*.5,(eye-Y1)*.5
    m=np.block([[p0-R@m0,-T@m1],[-T@m0,p1-R@m1]])
    rhs=np.vstack([R@(p0@inc)-m0@inc,T@(p0@inc)])
    y=solve(m,rhs)
    return y[:n],y[n:]

def power(a,y):
    n=len(a)//2
    q=np.real(a.conj()*(y@a))
    return q[:n]+q[n:]

def forward(arr,wl,thickness,radius,method='direct',solver='eig',tin=None,eps=None,tout=1.,steps=12):
    tiles=arr.shape[0]//arr.shape[1]
    if arr.shape[0]!=arr.shape[1]*tiles or tiles<1:raise ValueError("layout shape")
    orders=reciprocal(tiles,radius)
    n=len(orders)
    n0=substrate(wl) if tin is None else float(tin)
    eps=eps_tio2(wl) if eps is None else float(eps)
    P,Q,kx,ky=operators(arr,orders,wl,eps,tiles,method)
    Y0=admittance(n0*n0,kx,ky);Y1=admittance(tout*tout,kx,ky)
    inc=np.zeros((2*n,2),dtype='c16')
    center=np.flatnonzero(np.all(orders==0,axis=1))[0]
    rows=np.array([center,center+n])
    inc[rows]=np.eye(2)
    if solver=='eig':ref,trans=eigen(P,Q,Y0,Y1,inc,2*np.pi*thickness/wl)
    elif solver=='double':ref,trans=double(P,Q,Y0,Y1,inc,2*np.pi*thickness/wl,steps)
    else:raise ValueError(solver)
    R=power(ref@CIRCULAR,Y0)/n0
    T=power(trans@CIRCULAR,Y1)/n0
    index=np.flatnonzero(np.all(orders==[1,0],axis=1))
    target=T[index[0]] if len(index)>0 else np.zeros(2)
    energy=R.sum(axis=0)+T.sum(axis=0)
    return dict(orders=orders,terms=n,reflect=R,transmit=T,absolute=target,relative=target/T.sum(axis=0),
        joint=energy,balance=float(np.max(np.abs(energy-1.))),jones0=trans[rows],full=trans)

