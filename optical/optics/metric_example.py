"""Recheck a two-witness example supplied by the independent reviewer."""
import json
from optics.data import REPORT,library,sha,stamp
from optics.placement2d import build
from optics.o3 import direct
from optics.clearance import ruler

def run():
    lib,s=library(26)
    rows=[]
    for i in [0,1]:
        plan=[(0,0,0)]*8
        plan[6]=(0,0,12);plan[7]=(0,0,-4)
        if i:plan[5]=(0,4,5)
        v=build(lib,plan)
        t=direct(v)
        dims=[int(x)*5 for x in ruler.minimum_length_scale(v.reshape(640,80).astype(bool),periodic=(True,True))]
        rows.append(dict(plan=plan,layout_sha256=sha(v.tobytes()),direct=t,periodic_nm=dims))
        assert round((t['gap_nm']/5)**2)==200
        assert dims==[85,80-5*i]
        print(i,t['gap_nm'],dims)
    result=dict(when=stamp(),idx=26,source_mask_sha256=s['mask_sha256'],rows=rows)
    (REPORT/'O3_counterexample.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':run()
