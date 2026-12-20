"""Independent rigid-emitter control. Run separately from Torch solves."""
from optics.official11 import unit,library,grade,jnp,np,peak,stamp,REPORT,time,json,eps_tio2,substrate
def main():
    file=REPORT/'O7_phase.json'
    if file.exists():raise FileExistsError(file)
    lib,s=library(24)
    w=.45;h=s['thickness']
    args=[jnp.asarray(y) for y in (h,w,substrate(w),np.sqrt(eps_tio2(w)).item())]
    cpu=time.process_time();t=time.perf_counter()
    A=np.stack([np.asarray(unit(jnp.asarray(a),*args)) for a in lib])
    graded=grade(A[None])
    zero=graded['stated']['absolute'][0]
    ref=json.loads((REPORT/'O4b_24_0.json').read_text())['absolute'][0]
    assert np.max(np.abs(np.array(zero)-np.array(ref)))<1.e-6
    row=dict(when=stamp(),idx=24,w=w,source_sha256=s['mask_sha256'],real=A.real.tolist(),imag=A.imag.tolist(),
          anchor=zero,peak=peak(),cpu=time.process_time()-cpu,seconds=time.perf_counter()-t)
    file.write_text(json.dumps(row,indent=2))
    print(zero,row['cpu'],row['peak'])
if __name__=="__main__":main()
