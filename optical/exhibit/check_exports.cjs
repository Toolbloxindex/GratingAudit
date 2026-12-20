/* Exercise the exact export action against the actual self-contained local HTML.
 * Stream reports without any source pixels for an independent Python verifier.
 */
'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync('demo/Clearance.html','utf8');
const parts=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)];
assert.equal(parts.length,2);
assert.ok(!html.includes('@@')&&!html.includes('https://'));
const nodes={panel:{},file:{addEventListener(){}},brand:{},foot:{},goal:{},engine:{textContent:parts[0][1]}};
const events={};let saved;
const document={documentElement:{},querySelectorAll:()=>[],getElementById:name=>nodes[name],
  createElement:()=>({click(){}}),addEventListener:(name,fn)=>events[name]=fn};
const context=vm.createContext({document,Blob,crypto:require('node:crypto').webcrypto,atob,
  URL:{createObjectURL:v=>{saved=v;return 'blob:offline';},revokeObjectURL(){}},setTimeout:f=>f()});
function evaluate(code){return vm.runInContext(code,context,{timeout:10000});}
evaluate(parts[0][1]);evaluate(parts[1][1]);
async function write(label,modes){
  for(const mode of modes){
    saved=undefined;
    await evaluate('app.mode='+mode+';render();download()');
    assert.ok(saved instanceof Blob);
    const report=JSON.parse(await saved.text());
    assert.match(report.original_binary_sha256,/^[a-f0-9]{64}$/);
    assert.ok(!/(NaN|undefined|Infinity|@@|\[object Object\])/.test(nodes.panel.innerHTML));
    assert.ok(!JSON.stringify(report).includes('"cells"'));
    console.log(JSON.stringify({label,report}));
  }
}
async function main(){
  for(const id of [0,1]){
    for(const index of [0,86]){
      evaluate('run(GapEngine.example('+id+'),'+id+','+index+')');
      await write('example'+id,[0,1,2,3]);
    }
  }
  if(process.argv.includes('--synthetic'))return;
  for(let id=0;id<42;id++){
    const path='cache/optics/'+id+'.json';
    if(!fs.existsSync(path))continue;
    const input=JSON.parse(fs.readFileSync(path,'utf8'));
    const bytes=Buffer.from(input.packed,'base64');
    context.original=Array.from({length:8},(_,j)=>Uint8Array.from({length:6400},(_,p)=>(bytes[j*800+(p>>3)]>>(7-p%8))&1));
    evaluate('run(original,0,0)');
    await write('public'+id,[2,3]);
    if([24,26,31].includes(id)){
      evaluate('run(original,0,73)');
      await write('public'+id,[2,3]);
    }
  }
}
main().catch(e=>{console.error(e);process.exitCode=1;});
