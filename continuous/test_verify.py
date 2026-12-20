"""Reject deliberately damaged claims. Requires the same raw files as verify.py."""
from copy import deepcopy
from verify import HERE,Path,inputs,check,json
import argparse
if __name__=="__main__":
    if not __debug__:raise SystemExit("Run without -O")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw",type=Path,default=HERE/"raw")
    directory=parser.parse_args().raw
    i,cells,_=next(x for x in inputs(directory) if x[0]==26)
    p=json.loads((HERE/"proofs.jsonl").read_text().splitlines()[i])["all"]
    check(cells,p)
    def attack(name,fn):
        t=deepcopy(p)
        fn(t)
        try:check(cells,t)
        except AssertionError:print("Rejected",name)
        else:raise ValueError(name)
    attack("too-large optimum",lambda t:t.update(D=t["D"]+1))
    attack("too-small optimum",lambda t:t.update(D=t["D"]-1))
    attack("guard breach",lambda t:t["poses"][0].__setitem__(1,80))
    attack("mixed parity",lambda t:t["poses"][0].__setitem__(0,(t["poses"][0][0]+1)%4))
    attack("uncovered cycle",lambda t:t["blocks"].pop())
    attack("phantom pixel",lambda t:t["blocks"][0][-1][0].__setitem__(2,0))
    attack("missing interval endpoint",lambda t:t["blocks"][0][-1][-1].__setitem__(1,-100))
    attack("wrong image copy",lambda t:t["blocks"][0][-1][0].__setitem__(-1,99))
    print("PASS 8 corruptions rejected")

