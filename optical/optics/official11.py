"""Independent reproduction of invrs-gym's isolated-cell calculation via FMMAX.

The published algorithm counts degenerate rotations only once. This verifies
its chosen representative and metric. It is not a leaderboard submission.
"""
from pathlib import Path
import sys,os,psutil,time,json
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','TF_NUM_INTRAOP_THREADS','TF_NUM_INTEROP_THREADS','JAX_NUM_CPU_DEVICES'):os.environ[k]='1'
os.environ['JAX_PLATFORMS']='cpu'
os.environ['XLA_FLAGS']='--xla_cpu_multi_thread_eigen=false --xla_force_host_platform_device_count=1'
os.environ['JAX_ENABLE_COMPILATION_CACHE']='false'
ps=psutil.Process()
if hasattr(ps,'cpu_affinity'):
    cpus=ps.cpu_affinity()
    if cpus:ps.cpu_affinity([cpus[-1]])
if Path('vendor/fmm').exists():sys.path.insert(0,str(Path('vendor/fmm').resolve()))
import numpy as np
from optics.data import stamp,library,substrate,eps_tio2,WAVES,REPORT,sha,DEV
from optics.o0 import summarize
os.environ['JAX_ENABLE_X64']='true'
WAVES=tuple(float(w) for w in np.arange(.45,.66,.02))
import jax
from jax import numpy as jnp
import fmmax as fm
cell=fm.LatticeVectors(u=.4*fm.X,v=.4*fm.Y)
modes=fm.generate_expansion(primitive_lattice_vectors=cell,approximate_num_terms=300,truncation=fm.Truncation.CIRCULAR)
n=modes.num_terms
assert tuple(modes.basis_coefficients[0])==(0,0)

def peak():
    m=ps.memory_info()
    p=max(m.rss,getattr(m,'peak_wset',0))
    if p>1_800_000_000:raise MemoryError(str(p))
    return p

@jax.jit
def unit(mask,h,w,ns,nd):
    # The source material registry writes the vacuum imaginary increment
    # directly in epsilon. For tabulated dielectrics the increment is in n.
    eps_air=1.+1.e-4j
    eps_sub=(ns+1.e-4j)**2
    eps_dev=(nd+1.e-4j)**2
    def layer(e):
        return fm.eigensolve_isotropic_media(wavelength=w,in_plane_wavevector=jnp.zeros((2,)),
            primitive_lattice_vectors=cell,permittivity=e,expansion=modes,
            formulation=fm.Formulation.JONES_DIRECT_FOURIER)
    a=layer(jnp.full((1,1),eps_air))
    s=layer(jnp.full((1,1),eps_sub))
    m=layer(jnp.where(mask>0,eps_dev,eps_air))
    scat=fm.stack_s_matrix((a,m,s),(jnp.asarray(1.2),h,jnp.asarray(.2)))
    # Unit incident factors cancel in the modal-amplitude ratios. The
    # backward incident x,y linear channels are at indices n and 0.
    z=jnp.asarray([n,0])
    t=scat.s22[z[:,None],z[None,:]]
    r=jnp.asarray([[1.,1.],[-1j,1j]])/jnp.sqrt(2.)
    return jnp.sqrt(ns)*(r.conj().T@t@r)

def response(cells,h):
    jones=np.empty((len(WAVES),8,2,2),dtype='c16')
    for k,w in enumerate(WAVES):
        args=[jnp.asarray(y) for y in (h,w,substrate(w),np.sqrt(eps_tio2(w)).item())]
        for j,a in enumerate(cells):
            jones[k,j]=np.asarray(unit(jnp.asarray(a),*args))
            if not np.all(np.isfinite(jones[k,j])):raise ValueError("nonfinite")
            peak()
        print(round(w,2),round(time.process_time(),2),peak(),flush=True)
    return jones

def grade(jones):
    bits=(np.arange(128)[:,None]>>np.arange(8)[None,:])&1
    t=np.broadcast_to(jones,(128,)+jones.shape).copy()
    for i,j in [(0,1),(1,0)]:t[:,:,:,i,j]*=(1-2*bits[:,None,:])
    power=(np.abs(np.fft.fft(t,axis=2,norm="forward"))**2).sum(axis=-2)
    relative=power[:,:,1]/power.sum(axis=2)
    absolute=power[:,:,1]
    scores=relative.mean(axis=(1,2))
    i=int(np.argmax(scores))
    payload=summarize(relative[i],absolute[i])
    payload.update(mask=i,gap=float(np.sort(scores)[-1]-np.sort(scores)[-2]),
        stated=summarize(relative[0],absolute[0]))
    return payload

def measure(idx,turn):
    f=REPORT/f'O4b_{idx}_{turn}.json'
    if f.exists():return json.loads(f.read_text())
    lib,s=library(idx)
    cells=np.rot90(lib,int(turn),axes=(1,2)).copy()
    t=time.perf_counter();cpu=time.process_time()
    q=grade(response(cells,s['thickness']))
    keys=['eval_metric','metagrating_average_efficiency','metagrating_average_relative_efficiency']
    ref=[float(s['rec'][k]) for k in keys]
    error=np.array([q['min_rel'],q['mean_abs'],q['mean_rel']])-ref
    q.update(idx=idx,when=stamp(),turn=turn,source=s['sha'],layout=sha(cells.tobytes()),height=s['thickness'],waves=WAVES,
        reference=ref,errors=error.tolist(),max_error=float(np.abs(error).max()),jax=jax.__version__,
        fmm=fm.__version__,terms=n,seconds=time.perf_counter()-t,cpu=time.process_time()-cpu,peak=peak())
    f.write_text(json.dumps(q,indent=2))
    print(idx,turn,q['mask'],q['min_rel'],q['errors'],q['cpu'],q['peak'],flush=True)
    return q
def main():
    print(jax.__version__,fm.__version__,n,peak(),flush=True)
    r=[]
    for i,q in ((24,0),(24,1),(0,0),(27,0)):
        r.append(measure(i,q))
        if sum(d['cpu'] for d in r)>1200:raise TimeoutError("O4b budget")
    err=max(x['max_error'] for x in r)
    drift=max(abs(r[0][k]-r[1][k]) for k in ('min_rel','mean_rel','mean_abs'))
    score=dict(when=stamp(),max_error=err,rotation_error=drift,passed=err<=.001 and drift<=.0001,
        indices=[q['mask'] for q in r],cpu=sum(q['cpu'] for q in r),peak=max(q['peak'] for q in r))
    (REPORT/'O4b_score.json').write_text(json.dumps(score,indent=2))
    print(score)
if __name__=="__main__":main()
