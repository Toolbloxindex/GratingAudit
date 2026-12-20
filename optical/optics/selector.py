"""Isolated optical response for registered follow-ups O3g and O9."""
import sys,json,time
from pathlib import Path
from optics.data import REPORT,library,stamp,sha
def field(idx,study):
    # Import the solver only on the numerical path. It pins a single core.
    from optics import official11 as local
    import numpy as np
    if study=='O9':assert idx==26
    else:assert study=='O3g' and idx in (15,31,36)
    file=REPORT/f'{study}_local_{idx}.json'
    if file.exists():return json.loads(file.read_text())
    a,s=library(idx)
    started=time.process_time()
    z=local.response(a,s['thickness'])
    q=local.grade(z)
    keys=('eval_metric','metagrating_average_efficiency','metagrating_average_relative_efficiency')
    ref=[float(s['rec'][k]) for k in keys]
    err=np.asarray([q['min_rel'],q['mean_abs'],q['mean_rel']])-ref
    q.update(idx=idx,when=stamp(),source=s['sha'],layout=sha(a.tobytes()),height=s['thickness'],waves=local.WAVES,
        reference=ref,errors=err.tolist(),max_error=float(np.abs(err).max()),jax=local.jax.__version__,
        fmm=local.fm.__version__,terms=local.n,cpu=time.process_time()-started,peak=local.peak())
    q.update(sensitive=q['gap']<2e-5,within_tolerance=q['max_error']<=.001)
    if study=='O9':
        q.update(real=z.real.tolist(),imag=z.imag.tolist())
    file.write_text(json.dumps(q,indent=2,allow_nan=False))
    print(study,idx,q['mask'],q['min_rel'],q['gap'],q['errors'],q['cpu'],q['peak'],flush=True)
    if q['peak']>1_000_000_000:raise MemoryError("resource review")
    return q
def run():
    from optics.o9_lock import guard
    guard()
    if sys.argv[1]=='O9':
        f=field(26,'O9')
        if f['cpu']>450:raise TimeoutError('review')
    elif sys.argv[1]=='O3g':
        assert (REPORT/'O3f_score.json').exists()
        cpu=0.
        for i in [15,31,36]:
            cpu+=field(i,'O3g')['cpu']
            if cpu>1550:raise TimeoutError('review')
    else:raise ValueError('select O9 or O3g')
if __name__=='__main__':run()
