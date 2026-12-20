"""Document direct and morphology-based dimensions of O5b perturbations.

Run after O5b. Only nominal masks are constrained by the 30 nm guards.
"""
import json,numpy as np
from scipy import ndimage as ndi
from optics.data import REPORT,sha,library,orient,stamp
from optics.o3 import direct
from optics.place import margins
from optics.clearance import ruler
def run():
    lib,source=library(24)
    summary=json.loads((REPORT/'O5b_score.json').read_text())
    rows=[]
    for case in ('short','tall','thin','wide'):
        for q in (0,1):
            v=orient(lib,0,q).astype(bool)
            if case in ('thin','wide'):
                fn=ndi.binary_erosion if case=='thin' else ndi.binary_dilation
                v=fn(v,structure=ndi.generate_binary_structure(2,1))
            layout=sha(v.astype('u1').tobytes())
            assert all(pair[q]['layout_sha256']==layout for pair in summary['pairs'][case])
            a=v.reshape(8,80,80)
            edge=5*min(min(margins(b)) for b in a)
            w=direct(a)
            periodic=[int(y)*5 for y in ruler.minimum_length_scale(v,periodic=(True,True))]
            local=[ruler.minimum_length_scale(b,periodic=(False,False)) for b in a]
            rows.append(dict(case=case,turn=q,minimum_frame_nm=edge,layout_sha256=layout,
                occupied_pixels=int(a.sum()),periodic_nm=periodic,local_nm=[int(min(y))*5 for y in zip(*local)],
                witness=w,gap_nm=w['gap_nm']))
            print(case,q,'frame',edge,'gap',w['gap_nm'],'periodic',periodic)
    (REPORT/'O5b_geometry.json').write_text(json.dumps(dict(when=stamp(),rows=rows),indent=2))
if __name__=='__main__':run()
