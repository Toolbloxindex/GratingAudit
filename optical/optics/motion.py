"""Controls for shape-preserving discrete motion of eight photonic elements."""
from pathlib import Path
import numpy as np
from optics.place import margins

def bounds(cells,F=6,step=4):
    edges=np.asarray([margins(a) for a in cells])
    lo=F-edges[:,[0,2]]
    hi=edges[:,[1,3]]-F
    if np.any((lo>0)|(hi<0)):raise ValueError('invalid guard')
    return np.maximum(lo,-step),np.minimum(hi,step)
def moved(cells,d,F=6):
    d=np.asarray(d);assert d.shape==(8,2)
    lo,hi=bounds(cells,F,step=80)
    if np.any((d<lo)|(d>hi)):raise ValueError('infeasible proposed movement')
    v=np.stack([np.roll(a,(int(x),int(y)),axis=(0,1)) for a,(x,y) in zip(cells,d)])
    assert np.all(v.sum(axis=(1,2))==cells.sum(axis=(1,2)))
    assert all(min(margins(b))>=F for b in v)
    return v
def proposal(cells,g):
    lo,hi=bounds(cells)
    centered=g-g.mean(axis=0,keepdims=True)
    act=np.abs(centered)>=.1*np.max(np.abs(centered))
    return np.where(act,np.where(centered>0,hi,np.where(centered<0,lo,0)),0)
def phase(cells,A):
    lo,hi=bounds(cells)
    pos=np.zeros((8,2),dtype='i4')
    def score(p):
        z=np.exp(-2j*np.pi*(np.arange(8)/8+p[:,0]/640))
        return float(np.sum(np.abs(np.mean(A*z[:,None,None],axis=0))**2)/2)
    start=score(pos)
    for it in range(3):
        for i in range(8):
            options=[]
            for x in range(lo[i,0],hi[i,0]+1):
                pos[i,0]=x
                options.append((score(pos),-abs(x),-x))
            pos[i,0]=-max(options)[2]
    return pos,start,score(pos)
def projection(grad,cells):
    g=grad.reshape(8,80,80)
    a=cells.astype('f8')
    return np.stack([np.sum(g*(np.roll(a,1,axis=j)-np.roll(a,-1,axis=j))*.5,axis=(1,2)) for j in (1,2)],axis=-1)
def spectral(grad,cells):
    # Secondary diagnostic only. Spectral translation generator on the
    # periodic padded grating, applied to each shape by adjointness.
    out=[]
    for axis in (0,1):
        m=np.fft.fftfreq(grad.shape[axis])
        freq=m.reshape((-1,1) if axis==0 else (1,-1))
        z=np.fft.ifft2(2j*np.pi*freq*np.fft.fft2(grad)).real
        out.append(np.sum(z.reshape(8,80,80)*cells,axis=(1,2)))
    return np.stack(out,axis=-1)
def options(cells,A,direct,finite,q):
    lo,hi=bounds(cells)
    p0,s0,sf=phase(cells,A)
    centered=np.asarray([[(b-a)//2,(d-c)//2] for a,b,c,d in map(margins,cells)])
    choices=dict(base=np.zeros((8,2),dtype='i4'),center=np.clip(centered,lo,hi),phase=p0,
        proposed=proposal(cells,direct),finite=proposal(cells,finite))
    rng=np.random.default_rng(20261220+q)
    for i in range(8):
        choices[f'random{i}']=np.where(rng.integers(0,2,size=lo.shape),hi,lo)
    return choices,[s0,sf]
def agreement(truth,pred):
    a=truth.reshape(-1);b=pred.reshape(-1)
    index=np.abs(a)>=max(.1*np.max(np.abs(a)),1e-8)
    return dict(cosine=float(np.dot(a,b)/(np.linalg.norm(a)*np.linalg.norm(b)+1e-20)),
        active=int(index.sum()),sign=float(np.mean(np.sign(a[index])==np.sign(b[index]))) if np.any(index) else None,
        mae=float(np.mean(np.abs(a-b))),mean_truth=float(np.mean(np.abs(a))))
