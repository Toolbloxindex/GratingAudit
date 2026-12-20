"""Measure in-plane binary feature and border margins on actual periodic assemblies."""
from pathlib import Path
import numpy as np
import sys,json,time
from scipy import ndimage as ndi
from optics.data import library,orient,REPORT,stamp,sha
sys.path.insert(0,str(Path("vendor").resolve()))
sys.path.insert(0,str(Path("vendor/rules").resolve()))
import cv2 as cv
cv.setNumThreads(1)
import imageruler as ruler

def boundary(a):
    mask=a.astype(bool)
    return np.column_stack(np.where(mask&~ndi.binary_erosion(mask,structure=np.ones((3,3),bool))))
def gap(left,right,shift):
    dist=left[:,None,:]-right[None,:,:]-shift
    # Closed 5 nm pixel squares. Their center difference overstates clearance.
    r=np.maximum(np.abs(dist)-1,0)
    squared=np.sum(r*r,axis=2)
    i,j=np.unravel_index(np.argmin(squared),squared.shape)
    return float(5*np.sqrt(squared[i,j])),left[i].tolist(),(right[j]+shift).tolist()

def measure(index,mask,turn,half=0):
    lib,source=library(index)
    arr=orient(lib,mask,turn,half).astype(bool)
    atoms=arr.reshape(8,80,80)
    assert np.all(atoms.sum(axis=(1,2))==lib.sum(axis=(1,2)))
    points=[boundary(a) for a in atoms]
    widths=[ruler.minimum_length_scale(a,periodic=(False,False)) for a in atoms]
    full=ruler.minimum_length_scale(arr,periodic=(True,True))
    closest=[]
    for i,edge in enumerate(points):
        # Also compare diagonal neighbors. More distant cell centers cannot
        # be nearest, since all eight cells have a central structure.
        near=[]
        for x,y in [(0,1),(1,-1),(1,0),(1,1)]:
            j=(i+x)%len(points)
            g,a,b=gap(edge,points[j],np.array([80*x,80*y]))
            near.append((g,dict(cell=i,other=j,offset=[x,y],gap_nm=g,point_a=a,point_b=b)))
        closest.append(min(near,key=lambda t:t[0])[1])
    return dict(idx=index,mask=mask,all90=turn,half=half,sha256=sha(arr.astype('u1').tobytes()),height_nm=1000*source['thickness'],
        occupied_pixels=[int(q) for q in atoms.sum(axis=(1,2))],unchanged180=[bool(np.array_equal(a,a[::-1,::-1])) for a in atoms],
        source_width_space_nm=[float(source['rec'][k])*5 for k in ('minimum_width','minimum_spacing')],
        local_min_nm=[int(min(k)*5) for k in zip(*widths)],periodic_nm=[int(k*5) for k in full],
        intercell_gap_nm=min(d['gap_nm'] for d in closest),neighbors=closest)
def main():
    report={}
    for idx,mask in [(0,30),(27,2),(24,0)]:
        cases=[measure(idx,mask,u) for u in [0,1]]
        for r in cases:print(idx,r['all90'],r['local_min_nm'],r['periodic_nm'],round(r['intercell_gap_nm'],2),sum(r['unchanged180']))
        assert cases[0]['occupied_pixels']==cases[1]['occupied_pixels']
        report[str(idx)]=cases
    (REPORT/'clearance.json').write_text(json.dumps(dict(when=stamp(),cases=report),indent=2))
if __name__=="__main__":main()
