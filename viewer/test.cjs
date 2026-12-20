/* Offline tests for the shipped choices and export path. No network or browser. */
"use strict";
const fs=require("node:fs"), path=require("node:path"), assert=require("node:assert/strict");
const vm=require("node:vm");
const core=require("./viewer.js");
const file=path.resolve(__dirname,"..","GratingAudit.html");
const page=fs.readFileSync(file,"utf8");
assert(!page.match(/<(script|iframe|img|link)\b[^>]*\b(src|href)\s*=/i));
const content=page.match(/<script id="data" type="application\/json">([\s\S]+?)<\/script>/)[1];
const program=page.match(/<script>([\s\S]+?)<\/script>/)[1];
new vm.Script(program,{filename:"embedded.js"});
const ids=[...page.matchAll(/ id="([a-zA-Z0-9_-]+)"/g)].map(x=>x[1]);
const staticIds=page.slice(0,page.indexOf("<script")).matchAll(/ id="([a-zA-Z0-9_-]+)"/g);
const unique=Array.from(staticIds,x=>x[1]);
assert.equal(new Set(unique).size,unique.length);
for(const [,name] of program.matchAll(/(?:byId|text)\("([^"]+)"/g))assert(ids.includes(name),name);
const data=JSON.parse(content);
const stored=JSON.parse(fs.readFileSync(path.join(__dirname,'records.json')));
assert.deepEqual({methods:data.methods,items:data.items},stored);
assert.equal(data.items.length,36);
let total=0,passes=0,failed=0;
for(const r of data.items)for(const m of data.methods.keys())for(let p=400;p<=445;p+=5) {
 const z=core.choose(data,r.id,p,m);
 const out=JSON.parse(JSON.stringify(core.report(z)));
 assert.equal(z.row,r);
 assert.equal(z.first,r.first[m]);
 assert.equal(out.feasible,z.first!=null&&z.first<=p);
 assert.equal(out.feasible,out.directGapNm>=out.requestedTargetNm);
 assert.equal(out.libraryIndex,r.id);
 assert.equal(out.motionIndex,m);
 assert.equal(out.pitchNm,p);
 assert.equal(out.sha256,r.sha256);
 assert.equal(out.witness.moves.length,8);
 assert.equal(z.changed,out.witness.moves.filter(a=>a.some(x=>x!==0)).length);
 assert(core.say(z).length>=50);
 if(!out.feasible){
   assert.equal(z.changed,0);
   assert.equal(z.fallback,m!==0);
   failed++;
 }else passes++;
 if(process.argv.includes("--stream"))process.stdout.write(JSON.stringify(out)+"\n");
 total++;
}
assert.equal(total,1800);
for(const args of [[-1,400,0],[11,401,0],[11,395,0],[11,450,0],[11,400,-1],[11,400,5],[11,NaN,2],[11,"400",2]])
 assert.throws(()=>core.choose(data,...args));
for(const d of data.power){
 assert.equal(d.curves.length,2);
 for(const c of d.curves)for(const y of [c.absolute,c.relative]){
   assert.equal(y.length,11);
   assert(y.every(x=>Number.isFinite(x)&&x>=0&&x<=1));
 }
}
const [a,b]=data.power[0].curves;
const gains=a.absolute.map((v,k)=>(b.absolute[k]-v)*100);
assert.equal(gains.filter(x=>x<0).length,7);
assert.equal(gains[9].toFixed(2),"14.43");
assert.equal(gains[10].toFixed(2),"-6.86");
assert.equal(((Math.min(...b.relative)-Math.min(...a.relative))*100).toFixed(2),"5.50");
if(!process.argv.includes("--stream"))console.log({total,passes,failed,spectra:data.power.length,invalid:8});
