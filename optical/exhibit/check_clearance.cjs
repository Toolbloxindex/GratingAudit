/* Independent cross-language tests on public source masks held in the local cache. */
'use strict';
const fs=require('node:fs'),assert=require('node:assert/strict');
const engine=require('./clearance-engine.js');
const read=f=>JSON.parse(fs.readFileSync(f,'utf8'));
const fmt=x=>(Math.sqrt(x)*5).toFixed(2);
function portable(v){
 return JSON.stringify({pixel_nm:5,pitch_nm:400,cells:v.map(c=>Array.from({length:80},(_,x)=>Array.from(c.slice(x*80,(x+1)*80))))});
}
function verify(cells,result){
 for(const [name,q] of Object.entries(result)){
   if(!q.plan)continue;
   const moved=q.plan.map((v,i)=>engine.place(cells[i],v));
   const g=engine.measure(moved);
   assert.equal(g.d2,q.gap2);
   const v=g.a[0]-g.b[0],w=g.a[1]-g.b[1];
   assert.equal(v*v+w*w,q.gap2);
   for(let j=0;j<8;j++)assert.equal(engine.shadow(cells[j]).pixels,engine.shadow(moved[j]).pixels);
   if(name==='tied')assert.ok(q.plan.every(t=>t[0]%2===q.plan[0][0]%2));
 }
}
for(const v of [0,1]){
 const cells=engine.example(v),t=engine.solve(cells);
 verify(cells,t);
 assert.deepEqual(engine.parse(portable(cells)),cells);
 assert.equal(engine.record(portable(cells)).target_nm,null);
 for(const index of [0,1,86,127]){
   const variant=engine.orient(cells,index);
   const p=engine.solve(variant);verify(variant,p);
   assert.equal(p.free.gap2,t.free.gap2);
   for(const name of ['stored','turned','tied','free']){
     const plan=engine.moves(p[name].plan,index);
     const final=plan.map((v,j)=>engine.place(cells[j],v));
     assert.equal(engine.measure(final).d2,p[name].gap2);
     assert.deepEqual(final,p[name].plan.map((v,j)=>engine.place(variant[j],v)));
   }
 }
 assert.throws(()=>engine.orient(cells,128),/orientation/);
 if(v===1)assert.equal(t.free.gap2,144);
 if(v===0)assert.ok(t.tied.gap2>Math.max(t.stored.gap2,t.turned.gap2));
 console.log('Synthetic',v,'stored, turned, tied, free',[t.stored,t.turned,t.tied,t.free].map(x=>fmt(x.gap2)));
}
const bad=JSON.parse(portable(engine.example(1)));
bad.cells[0][10][10]=.25;
assert.throws(()=>engine.parse(JSON.stringify(bad)),/binary/);
bad.cells[0][10][10]=1;bad.cells[0][0][0]=1;
assert.throws(()=>engine.parse(JSON.stringify(bad)),/guard/);
assert.throws(()=>engine.parse('{"cells":[]}'),/shape/);
if(process.argv.includes('--synthetic'))process.exit(0);
let n=0,queries=0;
const t0=Date.now();
for(let i=0;i<42;i++){
 const path='cache/optics/'+i+'.json';
 if(!fs.existsSync(path))continue;
 const src=read(path);
 const data=Buffer.from(src.packed,'base64');
 const cells=Array.from({length:8},(_,j)=>Uint8Array.from({length:6400},(_,p)=>(data[j*800+(p>>3)]>>(7-p%8))&1));
 const t=engine.solve(cells),r=read('runs/Optics/O3c/'+i+'.json');
 verify(cells,t);
 assert.equal(t.tied.gap2,Math.max(...r.per_turn.map(q=>q.score)),'tied '+i);
 assert.equal(t.free.gap2,r.unrestricted.score,'free '+i);
 assert.equal(t.stored.gap2,Math.round((r.summary.stored/5)**2),'stored '+i);
 if(i===24){
   const b=Buffer.alloc(8*6400*4);
   cells.forEach((v,j)=>v.forEach((u,k)=>b.writeFloatLE(u,(j*6400+k)*4)));
   const obj={density:[null,{array:[null,{dtype:'float32',shape:[8,80,80],bytes:b.toString('base64')}]}]};
   obj.density[1].minimum_spacing=24;
   assert.deepEqual(engine.parse(JSON.stringify(obj)),cells);
   assert.equal(engine.record(JSON.stringify(obj)).target_nm,120);
 }
 n++;queries+=t.checks;
}
assert.equal(n,36);
console.log('Public',n,'all exact geometry optima and witnesses match. Decisions',queries,'elapsed milliseconds',Date.now()-t0);
