"""Independent, standard-library verifier for Clearance.html reports.

Examples
    python -m optics.plan_verify placement-tied.json --source original.json
    python -m optics.plan_verify placement-free.json --example 1

The supplied source stays on the local machine. This module has no networking,
does not call the browser code and does not import the numerical solvers.
"""
import argparse,base64,hashlib,itertools,json,math,struct,time
from pathlib import Path
from functools import lru_cache

N,P,F=8,80,6
def require(valid,message):
    if not valid:raise ValueError(message)
def read_file(path):
    with Path(path).open('rb') as f:raw=f.read(1_000_001)
    require(len(raw)<=1_000_000,'file too large')
    return json.loads(raw)
def source_bytes(obj):
    if 'cells' in obj:
        require(obj.get('pixel_nm',5)==5 and obj.get('pitch_nm',400)==400,'units')
        c=obj['cells']
        require(len(c)==N and all(len(a)==P and all(len(row)==P for row in a) for a in c),'shape')
        vals=(val for a in c for row in a for val in row)
    elif 'density' in obj:
        a=obj['density'][1]['array'][1]
        require(a['shape']==[8,80,80],'density shape')
        code={'float32':'<f','float64':'<d'}[a['dtype']]
        vals=(v for v, in struct.iter_unpack(code,base64.b64decode(a['bytes'],validate=True)))
    elif 'packed' in obj:
        # Compact local audit cache produced by optics.data, if already available.
        b=base64.b64decode(obj['packed'],validate=True)
        require(len(b)==N*P*P//8,'cache size')
        vals=((k>>j)&1 for k in b for j in range(7,-1,-1))
    else:raise ValueError('unsupported file')
    buf=bytearray()
    for x in vals:
        require(x in (0,1),'fractional or invalid density')
        buf.append(int(x))
    require(len(buf)==N*P*P,'array length')
    return bytes(buf)
def example(idx):
    require(idx in (0,1),'example')
    sizes=([(44,38),(42,36),(42,37),(62,42),(46,47),(54,38),(40,44),(44,40)],
           [(21,21),(26,26),(32,32),(35,40),(39,48),(46,54),(57,60),(68,68)])[idx]
    raw=bytearray(N*P*P)
    for i,(w,h) in enumerate(sizes):
        ox=(P-F-w if i%2==0 else F) if idx==0 else (P-w)//2
        oy=(P-h)//2
        for x,y in itertools.product(range(w),range(h)):
            rx,ry=abs(2*x+1-w),abs(2*y+1-h)
            if idx==0:inside=max(0,rx-w+12)**2+max(0,ry-h+12)**2<=144
            else:inside=(rx*h)**2+(ry*w)**2<=(w*h)**2
            if inside:raw[(i*P+ox+x)*P+oy+y]=1
    return bytes(raw)
def rotate(points,q):
    for _ in range(q):points={(P-1-y,x) for x,y in points}
    return points
class Shape:
    def __init__(self,points):
        require(bool(points),'empty shape')
        self.p=points
        self.v={(x+a,y+b) for x,y in points for a,b in ((0,0),(0,1),(1,0),(1,1))}
        xs,ys=zip(*self.v)
        self.x0,self.x1=F-min(xs),P-F-max(xs)
        self.y0,self.y1=F-min(ys),P-F-max(ys)
        require(max(self.x0,self.y0)<=0<=min(self.x1,self.y1),'guard violation')
        self.left={};self.right={};upper={};lower={}
        for x,y in self.v:
            self.left[y]=min(x,self.left.get(y,P))
            self.right[y]=max(x,self.right.get(y,0))
            upper[x]=max(y,upper.get(x,0));lower[x]=min(y,lower.get(x,P))
        self.bound=min((x-z)**2+(P+v-y)**2 for x,y in upper.items() for z,v in lower.items())
    def move(self,x,y):
        require(self.x0<=x<=self.x1 and self.y0<=y<=self.y1,'shift out of bounds')
        return Shape({(u+x,v+y) for u,v in self.p})
def direct(s):
    best=min(v.bound for v in s)
    for a,b in zip(s,s[1:]+s[:1]):
        best=min(best,min((P+u-x)**2+((v-y+40)%P-40)**2
            for y,x in a.right.items() for v,u in b.left.items()))
    return best
def pair_upper(a,b):
    # This relaxation gives the two cells their most separated legal x offsets.
    # Enumerate relative y offsets directly. Group corner pairs by horizontal
    # distance and keep their shortest candidate per shift.
    jumps={}
    for y,x in a.right.items():
        for v,u in b.left.items():
            r=(v-y)%P
            jumps[r]=min(jumps.get(r,10**9),(P+u+b.x1-x-a.x0)**2)
    offsets={(dy)%P for dy in range(b.y0-a.y1,b.y1-a.y0+1)}
    return max(min(d+((r+j+40)%P-40)**2 for r,d in jumps.items()) for j in offsets)
def cycle_any(options,t,limit=20_000_000):
    """Decide if any placement improves the claimed maximum using integer inequalities."""
    started=time.perf_counter()
    states=[[(v,y) for v in row for y in range(v.y0,v.y1+1)] for row in options]
    start=min(range(N),key=lambda j:sum(a.x1-a.x0+1 for a,y in states[j]))
    states=states[start:]+states[:start]
    @lru_cache(None)
    def jump(a,b,dy):
        lo=-P
        for y,x in a.right.items():
            for v,u in b.left.items():
                rem=t-((v+dy-y+40)%P-40)**2
                if rem>=0:lo=max(lo,math.isqrt(rem)+1-P-u+x)
        return lo
    calls=0
    for first,y0 in states[0]:
        for x0 in range(first.x0,first.x1+1):
            reachable={(first,y0):x0}
            for dst in states[1:]+[[(first,y0)]]:
                if not reachable:break
                calls+=len(reachable)*len(dst)
                if calls>limit or time.perf_counter()-started>25:
                    raise RuntimeError('witness checked, cycle bound exceeds verifier resource limit')
                nxt={}
                for b,yb in dst:
                    lo=min(x+jump(a,b,(yb-ya)%P) for (a,ya),x in reachable.items())
                    if lo<=b.x1:nxt[b,yb]=max(lo,b.x0)
                reachable=nxt
            if reachable.get((first,y0),P+1)<=x0:return True
    return False
def verify(raw,report):
    require(len(raw)==N*P*P and set(raw)<={0,1},'binary source')
    digest=hashlib.sha256(raw).hexdigest()
    require(report.get('original_binary_sha256',digest)==digest,'wrong source')
    require([report[k] for k in ('format_version','pitch_nm','pixel_nm','frame_nm')]==[1,400,5,30],'format')
    idx=report['rotation_index'];mode=report['choice']
    require(type(idx) is int and 0<=idx<128 and mode in ('stored','turned','tied','free'),'mode')
    moves=report['instructions_from_original_input']
    require(len(moves)==8,'length')
    @lru_cache(None)
    def shape(i,q):
        s=raw[i*P*P:(i+1)*P*P]
        return Shape(rotate({divmod(j,P) for j,v in enumerate(s) if v},q))
    final=[];parity=set()
    for i,m in enumerate(moves):
        q,x,y=(m[k] for k in ('ccw_degrees','x_nm','y_nm'))
        require(all(type(v) is int for v in (q,x,y)) and m['cell']==i+1,'integer movement')
        require(not (x%5 or y%5 or q%90) and 0<=q<360,'non-lattice move')
        initial=(idx>>i)&1
        if mode in ('stored','turned'):
            require(x==y==0 and q//90==(initial+int(mode=='turned'))%4,'fixed mode')
        parity.add((q//90-initial)%2)
        final.append(shape(i,q//90).move(x//5,y//5))
    if mode=='tied':require(len(parity)==1,'mixed quarter-turn parity')
    d2=direct(final)
    require(d2==report['squared_gap_pixels'] and abs(5*math.sqrt(d2)-report['gap_nm'])<1e-8,'incorrect gap')
    w=report['witness_zero_based_cells_in_first_cell_pixel_frame']
    i,j=w['i'],w['j'];u,v=w['repeat']
    require(0<=i<N and 0<=j<N,'witness indices')
    require((i==j and (u,v)==(0,P)) or (j==(i+1)%N and u==P and v in (-P,0,P)),'witness repeat')
    x,y=w['a'];z,t=w['b']
    require((x,y) in final[i].v and (z-u,t-v) in final[j].v,'witness not on both shapes')
    require(w['d2']==d2==(x-z)**2+(y-t)**2,'witness distance')
    expected={'tied':[[0,2],[1,3]],'free':[[0,1,2,3]]}.get(mode,[])
    rules=report['upper_bounds_zero_based_cells_in_initial_rotation_class']
    require([r['turns'] for r in rules]==expected,'incomplete upper bound')
    for r in rules:
        require(r['next_squared']==d2+1,'wrong next distance')
        all_options=[[shape(i,(((idx>>i)&1)+q)%4) for q in r['turns']] for i in range(8)]
        caps=[max(h.bound for h in row) for row in all_options]
        require(min(caps)==r['self_only_upper_squared'],'incorrect self-copy bound')
        choices=[[v for v in row if v.bound>d2] for row in all_options]
        if r['kind']=='self':
            require(0<=r['cell']<N and caps[r['cell']]<=d2,'invalid self proof')
        elif r['kind']=='edge':
            i,j=r['first'],r['second']
            require(0<=i<N and j==(i+1)%N,'wrong adjacency')
            pairs=list(itertools.product(choices[i],choices[j]))
            require(len(pairs)>0 and max(pair_upper(a,b) for a,b in pairs)==r['surviving_pair_upper_squared']<=d2,'invalid edge proof')
        elif r['kind']=='cycle':
            require(not cycle_any(choices,d2),'a better cycle exists')
        else:raise ValueError('unknown proof')
    return dict(valid=True,mode=mode,maximum_checked=bool(expected),gap_nm=math.sqrt(d2)*5,
        proof=[q['kind'] for q in rules],source_sha256=digest)
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plan')
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--example',type=int,choices=(0,1))
    group.add_argument('--source')
    args=parser.parse_args()
    raw=example(args.example) if args.source is None else source_bytes(read_file(args.source))
    print(json.dumps(verify(raw,read_file(args.plan)),indent=2))
if __name__=='__main__':main()
