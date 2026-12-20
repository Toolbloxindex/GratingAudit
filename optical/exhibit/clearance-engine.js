/* Exact spacing of a periodic eight-cell row on a 5 nm lattice.
   This independent JavaScript implementation uses integer squared distances.
   No network, external code or optical field approximation is required. */
const GapEngine=(()=>{
'use strict';
const P=80, N=8, F=6, INF=1e6;
const assert=(ok,code)=>{if(!ok)throw new Error(code)};
const index=(x,y)=>x*P+y;
const same=(a,b)=>a.length===b.length&&a.every((e,j)=>e===b[j]);
const range=(a,b)=>Array.from({length:b-a+1},(_,i)=>a+i);
const atZero=(a,b)=>Math.max(a,Math.min(b,0));
const steps=(a,b)=>range(a,b).sort((x,y)=>Math.abs(x)-Math.abs(y)||x-y);
const squared=(x,y)=>x*x+y*y;

// Samples are synthetic. All dimensions below are integer pixels.
function example(id){
 const widths=id===0?[44,42,42,62,46,54,40,44]:[21,26,32,35,39,46,57,68];
 const heights=id===0?[38,36,37,42,47,38,44,40]:[21,26,32,40,48,54,60,68];
 return widths.map((w,i)=>{
   const h=heights[i], c=new Uint8Array(P*P);
   const x0=id===0?(i%2===0?P-F-w:F):Math.floor((P-w)/2);
   const y0=Math.floor((P-h)/2);
   for(let x=0;x<w;x++)for(let y=0;y<h;y++){
     const a=Math.max(0,Math.abs(x+.5-w/2)-w/2+6);
     const b=Math.max(0,Math.abs(y+.5-h/2)-h/2+6);
     const keep=id===0?squared(a,b)<=36:squared((2*x+1)/w-1,(2*y+1)/h-1)<=1;
     if(keep)c[index(x+x0,y+y0)]=1;
   }
   return c;
 });
}
function record(text){
 assert(typeof text==='string'&&text.length<=1000000,'size');
 const doc=JSON.parse(text);
 let cells;
 if(Array.isArray(doc?.cells)){
   assert(doc.cells.length===N,'shape');
   if(doc.pixel_nm!==undefined)assert(doc.pixel_nm===5,'units');
   if(doc.pitch_nm!==undefined)assert(doc.pitch_nm===400,'units');
   cells=doc.cells.map(a=>{
     assert(Array.isArray(a)&&a.length===P,'shape');
     const c=new Uint8Array(P*P);
     for(let x=0;x<P;x++){
       assert(Array.isArray(a[x])&&a[x].length===P,'shape');
       for(let y=0;y<P;y++){
         const v=a[x][y];assert(v===0||v===1||v===true||v===false,'binary');
         c[index(x,y)]=Number(v);
       }
     }
     return c;
   });
 }else{
   const a=doc?.density?.[1]?.array?.[1];
   assert(Array.isArray(a?.shape)&&same(a.shape,[8,80,80]),'shape');
   const bytes=a.dtype==='float32'?4:a.dtype==='float64'?8:0;
   assert(bytes!==0&&typeof a.bytes==='string','encoding');
   const octets=Uint8Array.from(atob(a.bytes),t=>t.charCodeAt(0));
   assert(octets.length===N*P*P*bytes,'shape');
   const data=new DataView(octets.buffer,octets.byteOffset,octets.byteLength);
   cells=range(0,N-1).map(j=>{
     const c=new Uint8Array(P*P);
     for(let i=0;i<c.length;i++){
       const k=(j*P*P+i)*bytes;
       const v=bytes===4?data.getFloat32(k,true):data.getFloat64(k,true);
       assert(v===0||v===1,'binary');
       c[i]=v;
     }
     return c;
   });
 }
 cells.forEach(shadow);
 const s=Array.isArray(doc?.cells)?null:doc?.density?.[1]?.minimum_spacing;
 const target_nm=Number.isInteger(s)&&s>0&&s<=P?5*s:null;
 return {cells,target_nm};
}
function parse(text){return record(text).cells;}
function orient(cells,index){
 assert(Number.isInteger(index)&&index>=0&&index<128,'orientation');
 return cells.map((v,i)=>rotate(v,(index>>i)&1));
}
function moves(plan,index){
 assert(Number.isInteger(index)&&index>=0&&index<128,'orientation');
 return plan.map(([q,x,y],i)=>[(q+((index>>i)&1))%4,x,y]);
}
function rotate(c,q){
 let m=c;
 for(let k=0;k<q;k++){
   const u=new Uint8Array(P*P);
   for(let x=0;x<P;x++)for(let y=0;y<P;y++)u[index(P-1-y,x)]=m[index(x,y)];
   m=u;
 }
 return m;
}
function place(c,plan){
 const a=rotate(c,plan[0]),b=new Uint8Array(P*P);
 for(let x=0;x<P;x++)for(let y=0;y<P;y++)if(a[index(x,y)]){
   const u=x+plan[1],v=y+plan[2];
   assert(u>=F&&u<P-F&&v>=F&&v<P-F,'guard');
   b[index(u,v)]=1;
 }
 return b;
}
function shadow(c){
 assert(c.length===P*P,'shape');
 let xmin=P,xmax=0,ymin=P,ymax=0,pixels=0;
 const left=new Int16Array(P).fill(1000),right=new Int16Array(P).fill(-1000);
 const bottom=new Int16Array(P).fill(1000),top=new Int16Array(P).fill(-1000);
 for(let x=0;x<P;x++)for(let y=0;y<P;y++){
   const v=c[index(x,y)];
   assert(v===0||v===1,'binary');
   if(v===0)continue;
   assert(x>=F&&x<P-F&&y>=F&&y<P-F,'guard');
   xmin=Math.min(xmin,x);xmax=Math.max(xmax,x);
   ymin=Math.min(ymin,y);ymax=Math.max(ymax,y);pixels++;
   for(let k=0;k<=1;k++){
     left[y+k]=Math.min(left[y+k],x);right[y+k]=Math.max(right[y+k],x+1);
     bottom[x+k]=Math.min(bottom[x+k],y);top[x+k]=Math.max(top[x+k],y+1);
   }
 }
 assert(pixels>0,'empty');
 let vert={d2:INF};
 for(let i=xmin;i<=xmax+1;i++)for(let j=xmin;j<=xmax+1;j++){
   const d=squared(i-j,P+bottom[j]-top[i]);
   if(d<vert.d2)vert={d2:d,a:[i,top[i]],b:[j,P+bottom[j]],repeat:[0,P]};
 }
 return {pixels,left,right,vert,lx:F-xmin,hx:P-F-1-xmax,ly:F-ymin,hy:P-F-1-ymax};
}
function measure(cells){
 assert(cells.length===N,'shape');
 const shape=cells.map(shadow);
 let witness={d2:INF};
 for(let i=0;i<N;i++){
   const j=(i+1)%N, a=shape[i], b=shape[j];
   if(a.vert.d2<witness.d2)witness={...a.vert,i,j:i};
   for(let y=0;y<P;y++)if(a.right[y]>=0)for(let v=0;v<P;v++)if(b.left[v]<P){
     const dy=(v-y+P+P/2)%P-P/2;
     const d=squared(P+b.left[v]-a.right[y],dy);
     if(d<witness.d2)witness={d2:d,i,j,a:[a.right[y],y],b:[P+b.left[v],y+dy],repeat:[P,y+dy-v]};
   }
 }
 return witness;
}
function possibilities(cell,turns){
 const variants=[],states=[];
 for(const q of turns){
   const m=rotate(cell,q);
   if(variants.some(s=>same(s.m,m)))continue;
   const o=variants.length,h=shadow(m);
   variants.push({q,m,h});
   for(const y of steps(h.ly,h.hy))states.push({q,y,o,lo:h.lx,hi:h.hx,cap:h.vert.d2});
 }
 const count=states.reduce((total,x)=>total+x.hi-x.lo+1,0);
 return {variants,states,count,cap:Math.max(...variants.map(x=>x.h.vert.d2))};
}
// At a fixed vertical difference only the rightmost and leftmost corners can
// minimize the gap. Spans are relative to the cells before their translations.
function edgeSpans(A,B){
 return A.variants.map(a=>B.variants.map(b=>{
   const span=new Int16Array(P).fill(-1000);
   for(let y=0;y<P;y++)if(a.h.right[y]>=0)for(let v=0;v<P;v++)if(b.h.left[v]<P){
     const d=(y-v+P)%P;
     span[d]=Math.max(span[d],a.h.right[y]-b.h.left[v]);
   }
   return span;
 }));
}
function jump(span,t){
 const values=new Int16Array(P);
 for(let d=0;d<P;d++){
   const w=Math.min(d,P-d);
   values[d]=w*w>=t?-1000:Math.ceil(Math.sqrt(t-w*w));
 }
 return span.map(row=>row.map(s=>{
   const r=new Int16Array(P);
   for(let offset=0;offset<P;offset++){
     let bound=-P;
     for(let d=0;d<P;d++)bound=Math.max(bound,s[d]+values[(d-offset+P)%P]-P);
     r[offset]=bound;
   }
   return r;
 }));
}
const difference=(table,u,v)=>table[u.o][v.o][(v.y-u.y+P)%P];
function applyPlan(cells,plan){
 const moved=cells.map((c,i)=>place(c,plan[i]));
 const witness=measure(moved);
 return {plan,witness,gap2:witness.d2};
}
function cost(plan){
 return plan.reduce((v,[q,x,y])=>v+10*(Math.abs(x)+Math.abs(y))+Math.min(q,4-q),0);
}
function pick(a,b){return a.gap2>b.gap2||a.gap2===b.gap2&&cost(a.plan)<=cost(b.plan)?a:b;}
function optimize(cells,turns,incumbent){
 let rows=cells.map(c=>possibilities(c,turns));
 const cap=Math.min(...rows.map(s=>s.cap));
 if(incumbent.gap2===cap)return {...incumbent,cap,probes:0};
 assert(incumbent.gap2<cap,'invariant');
 let start=0,probes=0;
 for(let i=1;i<N;i++)if(rows[i].count<rows[start].count)start=i;
 rows=rows.slice(start).concat(rows.slice(0,start));
 const spans=rows.map((r,i)=>edgeSpans(r,rows[(i+1)%N]));
 function solve(t){
   probes++;
   const states=rows.map(r=>r.states.filter(v=>v.cap>=t));
   if(states.some(s=>!s.length))return null;
   const table=spans.map(s=>jump(s,t));
   const rise=states.map((row,i)=>{
      const next=states[(i+1)%N];
      return next.map(v=>Int16Array.from(row,u=>difference(table[i],u,v)));
   });
   // Anchor one complete starting placement. For any state (angle and y)
   // each legal x greater than the least feasible value only tightens all
   // constraints on the next cell. Thus one predecessor per state suffices.
   for(let a=0;a<states[0].length;a++)for(const firstX of steps(states[0][a].lo,states[0][a].hi)){
     let prev=new Int32Array(states[0].length).fill(INF);
     prev[a]=firstX;
     const traces=[];
     for(let i=1;i<N;i++){
       const dest=states[i],next=new Int32Array(dest.length).fill(INF);
       const pred=new Int16Array(dest.length);
       let reachable=false;
       for(let v=0;v<dest.length;v++){
         let min=INF,best=-1;
         const z=dest[v],r=rise[i-1][v];
         for(let u=0;u<prev.length;u++){
           if(prev[u]===INF)continue;
           const x=prev[u]+r[u];
           if(x<min){min=x;best=u;if(x<=z.lo)break;}
         }
         if(min<=z.hi){reachable=true;next[v]=Math.max(min,z.lo);pred[v]=best;}
       }
       if(!reachable)break;
       traces.push({prev,pred});prev=next;
     }
     if(traces.length!==N-1)continue;
     let end=-1;
     for(let u=0;u<prev.length;u++)if(prev[u]+rise[N-1][a][u]<=firstX){end=u;break;}
     if(end===-1)continue;
     const plan=new Array(N);
     for(let i=N-1;i>=0;i--){
       plan[i]={...states[i][end],x:prev[end]};
       if(i){end=traces[i-1].pred[end];prev=traces[i-1].prev;}
     }
     // Cosmetic secondary choice. Reduce movement wherever possible without
     // weakening any required gap. This does not claim optimal shift cost.
     for(let k=0;k<8;k++){
       let change=false;
       for(let i=0;i<N;i++){
         const back=(i+N-1)%N,fwd=(i+1)%N,l=plan[back],r=plan[fwd];
         const penalty=z=>10*(Math.abs(z.x)+Math.abs(z.y))+Math.min(z.q,4-z.q);
         for(const z of states[i]){
           const lo=Math.max(z.lo,l.x+difference(table[back],l,z));
           const hi=Math.min(z.hi,r.x-difference(table[i],z,r));
           if(lo>hi)continue;
           const v={...z,x:atZero(lo,hi)};
           if(penalty(v)<penalty(plan[i])){plan[i]=v;change=true;}
         }
       }
       if(!change)break;
     }
     const result=range(0,N-1).map(i=>plan[(i-start+N)%N]).map(z=>[z.q,z.x,z.y]);
     const checked=applyPlan(cells,result);
     assert(checked.gap2>=t,'invariant');
     return checked;
   }
   return null;
 }
 let best=solve(cap);
 if(!best){
   let lo=incumbent.gap2,hi=cap;
   best=incumbent;
   while(hi-lo>1){
     const t=(hi+lo)>>1;
     const found=solve(t);
     if(found){lo=found.gap2;best=pick(best,found);}
     else hi=t;
   }
 }
 assert(best.gap2<=cap,'invariant');
 return {...best,cap,probes};
}
// Independent upper-bound checks before invoking the full cyclic decision.
// For an edge only, the outermost allowed x shifts maximize every pairwise
// horizontal separation. Enumerate the legal RELATIVE y shifts modulo pitch.
function upper(cells,turns,t){
 const sets=cells.map(c=>possibilities(c,turns));
 const cap=Math.min(...sets.map(b=>b.cap));
 const basic={turns,next_squared:t+1,self_only_upper_squared:cap};
 if(cap<=t)return {...basic,kind:'self',cell:sets.findIndex(z=>z.cap===cap)};
 for(let i=0;i<N;i++){
   const j=(i+1)%N,A=sets[i],B=sets[j],spans=edgeSpans(A,B);
   let best=0,pairs=0,passed=false;
   for(let a=0;a<A.variants.length&&!passed;a++)for(let b=0;b<B.variants.length&&!passed;b++){
     const l=A.variants[a].h,r=B.variants[b].h;
     if(Math.min(l.vert.d2,r.vert.d2)<=t)continue;
     pairs++;
     const h=P+r.hx-l.lx,lo=r.ly-l.hy,hi=Math.min(r.hy-l.ly,lo+P-1);
     for(let shift=lo;shift<=hi;shift++){
       let near=INF;
       for(let d=0;d<P;d++){
         const offset=(d-shift+2*P)%P;
         near=Math.min(near,squared(h-spans[a][b][d],Math.min(offset,P-offset)));
       }
       if(near>best)best=near;
       if(best>t){passed=true;break;}
     }
   }
   if(!passed)return {...basic,kind:'edge',first:i,second:j,pairs,surviving_pair_upper_squared:best};
 }
 return {...basic,kind:'cycle'};
}
function solve(cells){
 const stored=applyPlan(cells,range(0,N-1).map(()=>[0,0,0]));
 const turned=applyPlan(cells,range(0,N-1).map(()=>[1,0,0]));
 const original=optimize(cells,[0,2],stored);
 const common=optimize(cells,[1,3],turned);
 const tied=pick(original,common);
 const free=optimize(cells,[0,1,2,3],tied);
 assert(free.gap2>=tied.gap2,'invariant');
 return {stored,turned,tied,free,limits:[original.cap,common.cap,free.cap],
         checks:original.probes+common.probes+free.probes,
         upper:{tied:[upper(cells,[0,2],tied.gap2),upper(cells,[1,3],tied.gap2)],
                free:[upper(cells,[0,1,2,3],free.gap2)]}};
}
return {solve,measure,parse,record,orient,moves,example,place,rotate,shadow};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=GapEngine;
