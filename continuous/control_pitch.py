"""Earliest transverse period for simple shared-y baselines. Python standard library."""
from verify import HERE,Path,inputs,json,itertools
from verify_pitch import feasible
import argparse,math,random,time
INF=10**6
def profile(a):
    rows={}
    for x,y in a:
        lo,hi=rows.get(y,(80,-1))
        rows[y]=min(x,lo),max(x,hi)
    return ([(lo,y) for y,(lo,hi) in rows.items()],[(hi,y) for y,(lo,hi) in rows.items()])
def need(rem):
    return math.isqrt(rem-1)+2 # one pixel of square extent plus ceil(sqrt(rem))
def vertical(a,T):
    low,high=profile({(y,x) for x,y in a})
    h=80
    for y,x in high:
        for v,u in low:
            rem=T-max(0,abs(x-u)-1)**2
            if rem>0:h=max(h,y-v+need(rem))
    return h
def edge(right,left,dx,T):
    h=80
    for x,y in right:
        for u,v in left:
            rem=T-(79+u-x+dx)**2
            if rem<=0:continue
            w=need(rem)
            d=abs(v-y)
            if d<w:return INF
            h=max(h,d+w)
    return h
def cycle(V,E,S):
    # Condition on each possible first state. Keep the best required period
    # to every last state after each layer, then include the closing edge.
    best=(INF,[])
    for first in S[0]:
        paths={first:(V[0][first],[first])}
        for i in range(1,len(S)):
            paths={q:min((max(val,V[i][q],E[i-1][p,q]),path+[q])
                          for p,(val,path) in paths.items()) for q in S[i]}
        for p,(val,path) in paths.items():
            best=min(best,(max(val,E[-1][p,first]),path))
    return best
def controls():
    gen=random.Random(276714)
    changed=0
    for trial in range(60):
        S=[range(gen.randint(1,4)) for i in range(5)]
        V=[[gen.randint(80,85) for x in s] for s in S]
        E=[{(p,q):gen.choice([80,81,82,83,84,85,86,87,88,89,INF])
             for p in s for q in S[(i+1)%5]} for i,s in enumerate(S)]
        a,_=cycle(V,E,S)
        b=min(max(max(V[i][p],E[i][p,Q[(i+1)%5]]) for i,p in enumerate(Q)) for Q in itertools.product(*S))
        assert a==b
        E[-1]=dict.fromkeys(E[-1],80)
        changed+=cycle(V,E,S)[0]!=a
    assert changed>0
    print("PASS 60 exhaustive synthetic cycles,",changed,"sensitive to the closing edge")
def solve(cells,T):
    names=["pad","pad4","flip","straight1","straight2","straight4","one","two"]
    # Every displacement class contains the as-supplied case. Margins certify it.
    if T<=144:return {k:(400,[[0,0,0] for i in range(8)]) for k in names}
    V=[];profiles=[]
    for A in cells:
        v={};ps=[]
        for q,a in enumerate(A):
            ps.append(profile(a))
            u=vertical(a,T)
            x=[x for x,y in a]
            for dx in range(max(-2,6-min(x)),min(2,73-max(x))+1):
                v[q,dx]=u
        V.append(v);profiles.append(ps)
    E=[]
    for i,layer in enumerate(V):
        j=(i+1)%8
        values={};e={}
        for p in layer:
            for r in V[j]:
                q,u,d=p[0],r[0],r[1]-p[1]
                if (q-u)%2:continue
                if (q,u,d) not in values:
                    values[q,u,d]=edge(profiles[i][q][1],profiles[j][u][0],d,T)
                e[p,r]=values[q,u,d]
        E.append(e)
    def run(half,amount,count):
        def restrict(q):
            S=[[k for k in layer if (k[0]%2==q if half else k[0]==q) and abs(k[1])<=amount] for layer in V]
            return cycle(V,E,S)
        h,path=min(restrict(q) for q in range(count))
        if h>89:return None,None
        assert all(abs(x)<=amount for q,x in path)
        assert len({q%2 if half else q for q,x in path})==1
        if not half:assert path[0][0]<count
        poses=[[q,x,0] for q,x in path]
        feasible(cells,h,T,poses,"slide")
        return 5*h,poses
    return dict(zip(names,[run(False,0,2),run(False,0,4),run(True,0,2),run(False,1,2),
         run(False,2,2),run(False,2,4),run(True,1,2),run(True,2,2)],strict=True))
if __name__=="__main__":
    if not __debug__:raise SystemExit("Run without -O")
    begin=time.process_time()
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw",type=Path,default=HERE/"raw")
    parser.add_argument("--witnesses",action="store_true",help="also print each successful integer pose")
    args=parser.parse_args()
    controls()
    table={p["i"]:p for p in map(json.loads,(HERE/"pitch_proofs.jsonl").read_text().splitlines())}
    results={}
    for i,cells,binary in inputs(args.raw):
        if not binary:continue
        target=json.loads((args.raw/(str(i)+".json")).read_bytes())["density"][1]["minimum_spacing"]
        r=solve(cells,target**2)
        for key,z in (("pad","pad"),("two","slide")):
            f=table[i][z]["first_px"]
            assert r[key][0]==(None if f is None else 5*f)
        results[i]=r
        if args.witnesses:print("Witness",i,json.dumps(r,separators=(",",":")))
    keys=list(results[0])
    panel=[11,13,14,16,17,25,26,32,40]
    print("row,"+",".join(keys))
    for i,r in results.items():
        print(str(i)+","+",".join(str(r[k][0] or "none") for k in keys))
    print("Nine fixed-pitch failures",panel)
    for k in keys:
        passes=sum(results[i][k][0] is not None for i in panel)
        equal=sum(r[k][0]==r["two"][0] for r in results.values())
        print(k,"passes",passes,"of nine,",equal,"of 36 first heights match slide")
    print("CPU seconds",round(time.process_time()-begin,3))

