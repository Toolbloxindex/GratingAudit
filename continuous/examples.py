"""Verify the row 26 examples offline. Optional --images replays the separate image test."""
import argparse,os,sys
from verify import HERE,Path,inputs,check,lower,json

def main():
    if not __debug__:raise SystemExit("Run without -O")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw",type=Path,default=HERE/"raw")
    parser.add_argument("--images",action="store_true",help="also run Imageruler 0.3.0")
    args=parser.parse_args()
    i,cells,binary=next(t for t in inputs(args.raw) if t[0]==26)
    assert binary
    p=json.loads((HERE/"proofs.jsonl").read_text().splitlines()[i])["independent"]
    if args.images:
        for k in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","VECLIB_MAXIMUM_THREADS","NUMEXPR_NUM_THREADS","BLIS_NUM_THREADS"):
            os.environ[k]="1"
        import numpy as np
        import cv2
        cv2.setNumThreads(1)
        import imageruler as ruler
        from importlib.metadata import version
        print("Imageruler",version("imageruler"),"NumPy",np.__version__,"OpenCV",cv2.__version__)
    def example(name,order,poses,D,wanted):
        layout=[cells[j] for j in order]
        lower(layout,True,D,poses)
        if name.startswith("tie"):
            assert D==p["D"]
            check(cells,dict(p,poses=poses))
        print(name,"squared intercell gap",D,"gap in nm",round(5*D**.5,6))
        if args.images:
            a=np.zeros((640,80),dtype=bool)
            for k,(A,(q,dx,dy)) in enumerate(zip(layout,poses,strict=True)):
                for x,y in A[q]:a[k*80+x+dx,y+dy]=True
            measured=[5*int(n) for n in ruler.minimum_length_scale(a,periodic=(True,True))]
            print("  periodic image width and spacing in nm",measured)
            assert measured==wanted,(name,measured,wanted)
    base=[[0,0,0] for i in range(8)]
    tie=base[:6]+[[0,0,12],[0,0,-4]]
    example("as stored",range(8),base,196,[85,75])
    example("tie A",range(8),tie,200,[85,80])
    tie[5]=[0,4,5]
    example("tie B",range(8),tie,200,[85,75])
    example("swap 5 and 6",[0,1,2,3,4,6,5,7],base,361,[85,95])
    example("swap 1 and 6",[0,6,2,3,4,5,1,7],base,500,[85,105])
    print("PASS")
if __name__=="__main__":main()

