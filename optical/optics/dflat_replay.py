"""Recheck both D-Flat reports without overwriting their frozen timestamps.

Use --public only when fetching missing MAT data from pinned source links.
"""
import json,sys
from optics.data import sha,REPORT
from optics.dflat_source import LOCAL,unlock,fetch,read,dispersion,load
from optics.dflat_score import benchmark,quick_check
from optics.dflat_sampling import orbits,greedy

def equivalent(a,b):
    if isinstance(a,dict):
        assert a.keys()==b.keys()
        for k in a:equivalent(a[k],b[k])
    elif isinstance(a,list):
        assert len(a)==len(b)
        for x,y in zip(a,b):equivalent(x,y)
    elif isinstance(a,float):assert abs(a-b)<1.e-10
    else:assert a==b

def main():
    if not __debug__:raise RuntimeError('Assertions required')
    assert set(sys.argv[1:])<={'--public'}
    unlock()
    assert quick_check()
    schedule=None
    for name in ['fin','ellipse']:
        pre=json.loads((REPORT/f'D0_{name}.json').read_text())
        d=json.loads((REPORT/f'D1_{name}.json').read_text())
        if '--public' in sys.argv:fetch(name)
        if not (LOCAL/(name+'.mat')).exists():raise FileNotFoundError('Material and spectral data are external. Use --public to read pinned files.')
        assert sha(read(name))==pre['sha256']==d['source_sha256']
        assert sha((LOCAL/'loader.txt').read_bytes())==pre['loader_sha256']
        for mat in ['TiO2','SiO2']:assert sha(read(mat))==pre['materials'][mat]['sha256']
        equivalent(pre['materials'],dispersion())
        t=load(name)
        if schedule is None:schedule=greedy(orbits(t))
        assert d['schedule']==schedule
        for direction in ['upper','lower']:
            result=benchmark(orbits(t,direction=='lower'),schedule,d['cutoff_nm'])
            equivalent(result,d[direction])
        print(name,'agrees for both size triangles, all budgets and thresholds.')

if __name__=='__main__':main()
