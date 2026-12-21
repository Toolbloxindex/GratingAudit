/* Offline behavioral checks, requires only Node. Run from the project root. */
'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync('demo/Grating.html','utf8');
const parts=[...html.matchAll(/<script(?: [^>]*)?>([\s\S]*?)<\/script>/g)];
assert.equal(parts.length,2);
assert.ok(!html.includes('@@'));
assert.ok(!/<(?:link|script|img|object|iframe)[^>]+(?:src|href)=/i.test(html));
const components={data:{textContent:parts[0][1]},panel:{},brand:{},footer:{}},events={};
const doc={documentElement:{},getElementById:id=>components[id],
  querySelectorAll:()=>[],addEventListener:(name,fn)=>events[name]=fn};
const context=vm.createContext({document:doc});
const run=code=>vm.runInContext(code,context,{timeout:1000});
run(parts[1][1]);
assert.match(components.panel.innerHTML,/quarter-turn/);
events.click({target:{closest:()=>({dataset:{op:'lang',id:'1'}})}});
assert.equal(doc.documentElement.lang,'es');
assert.match(components.panel.innerHTML,/cuarto de vuelta/);
events.change({target:{dataset:{option:'m'},value:'0'}});
assert.equal(run('state.m'),0);
let n=0;
for(let lang=0;lang<2;lang++)for(let q=0;q<2;q++)for(let w=0;w<3;w++)for(let unit=0;unit<2;unit++)for(let p=0;p<3;p++)for(let m=0;m<3;m++){
  const state={lang,q,w,unit,p,m};
  const v=run('Object.assign(state,'+JSON.stringify(state)+');render();ev(data.pair[state.m][state.q],state.w)');
  assert.ok(v.power>0&&v.power<=v.throughput&&v.throughput<=1);
  assert.ok(Math.abs((unit?v.power/v.throughput:v.power)-v.value)<1e-12);
  const x=components.panel.innerHTML;
  assert.ok(!/(NaN|undefined|Infinity|@@|\[object Object\])/.test(x));
  assert.equal((x.match(/class="wave"/g)||[]).length,3);
  assert.equal((x.match(/class="shape"/g)||[]).length,16);
  assert.match(x,/<div class="energy"/);
  assert.ok(x.includes(q?'60 nm':'65 nm'));
  assert.ok(x.includes(run('pct(ev(data.pair[state.m][state.q],state.w).value)')));
  n++;
}
if(run('Boolean(data.band)')){
  const toggle=id=>events.click({target:{closest:()=>({dataset:{op:'full',id:String(id)}})}});
  toggle(1);
  assert.equal(run('state.w'),10);
  for(let lang=0;lang<2;lang++)for(let q=0;q<2;q++)for(let w=0;w<11;w++)for(let unit=0;unit<2;unit++)for(let p=0;p<3;p++)for(let m=0;m<3;m++){
    const state={lang,q,w,unit,p,m,full:1};
    const v=run('Object.assign(state,'+JSON.stringify(state)+');render();ev(coupledPair()[state.q],state.w)');
    assert.ok(v.power>0&&v.power<=v.throughput&&v.throughput<=1);
    assert.ok(Math.abs((unit?v.power/v.throughput:v.power)-v.value)<1e-12);
    const x=components.panel.innerHTML;
    assert.ok(!/(NaN|undefined|Infinity|@@|\[object Object\])/.test(x));
    assert.equal((x.match(/class="wave"/g)||[]).length,11);
    assert.ok(x.includes('<div class="mono">'+(450+20*w)+' nm'));
    assert.ok(x.includes(run('pct(ev(coupledPair()[state.q],state.w).value)')));
    if(w%5===0)assert.ok(Math.abs(v.value-run('ev(data.pair[state.m][state.q],state.w/5).value'))<1e-12);
    n++;
  }
  toggle(0);
  assert.equal(run('state.w'),2);
}
const R=run('data.pair[2].map(x=>unpol(x,2))');
assert.ok(Math.abs(R[1]-R[0]+.0686315)<.00001);
console.log(n,'interactive states checked, two action handlers, energy and fine-grid red contrast verified.');
if(run('Boolean(data.extra)')){
  let probes=0;
  for(let lang=0;lang<2;lang++)for(let q=0;q<2;q++)for(let probe=0;probe<4;probe++)for(let m=0;m<3;m++)for(let p=0;p<3;p++)for(let unit=0;unit<2;unit++){
    const v=run('Object.assign(state,'+JSON.stringify({lang,q,probe,m,p,unit})+'); render(); extraPoint()');
    assert.ok(v.w>v.lo&&v.w<v.hi);
    assert.ok(Math.abs(v.delta-(v.observed-v.prediction))<1e-12);
    if(probe===0&&q===1&&p===0&&unit===0)assert.ok(Math.abs(v.delta+run('data.extra.miss[state.m]'))<1.e-10);
    const x=components.panel.innerHTML;
    assert.ok(!/(NaN|undefined|Infinity|@@|\[object Object\])/.test(x));
    assert.ok(x.includes(run('points(extraPoint().delta)')));
    assert.ok(x.includes(lang?'Sensibilidad al proceso':'Process sensitivity'));
    probes++;
  }
  console.log(probes+' additional wavelength controls, stress rows and interpolation deficits checked.');
}
