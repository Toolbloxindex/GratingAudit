/* Summaries are computed from absolute first-order efficiencies, one entry per input. */
"use strict";
const GratingRepair=(()=>{
 const avg=a=>a.reduce((s,v)=>s+v,0)/a.length;
 const labels=["Template","Least area","Fewest cells"];
 function select(dataset,id,series,grid){
   const rec=dataset[id];
   if(!rec||!["new","repeated","all"].includes(series)||![885,1207].includes(Number(grid)))throw new RangeError("Unknown repair comparison");
   const idx=rec.waves.map((nm,i)=>i).filter(i=>series==="all"||rec.fresh.includes(rec.waves[i])===(series==="new"));
   const base=rec.methods[0].curves[grid];
   const totals=rec.methods.map((m,i)=>{
     const values=idx.map(j=>m.curves[grid][j]);
     const diff=idx.map(j=>m.curves[grid][j].map((x,k)=>100*(x-base[j][k])));
     return {label:labels[i],gap:m.gap,area:100*m.displaced/m.pixels,values,change:diff.map(avg),
      rms:Math.sqrt(avg(diff.flat().map(n=>n*n))),eff:100*avg(values.flat())};
   });
   const [start,a,b]=totals;
   const near=a.rms<b.rms?a:b;
   const high=a.eff>b.eff?a:b;
   const delta=Math.abs(b.eff-a.eff).toFixed(2);
   const decision=near.label+" preserves the spectrum more closely. "+high.label+" delivers "+delta+" percentage points more light on average than the other repair.";
   return {id,series,grid,waves:idx.map(i=>rec.waves[i]),totals,decision};
 }
 function chart(state,focus,compact){
   const width=compact?380:900,step=compact?35:30,font=compact?14:15;
   const left=compact?76:108,right=width-(compact?20:32),zero=(left+right)/2;
   const limit=5, x=v=>zero+v*(right-left)/(2*limit);
   const bottom=step*state.waves.length+14,height=bottom+32;
   const out=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 '+width+' '+height+'" role="img" aria-label="Change in mean absolute efficiency by wavelength. The table and wavelength selector give numerical values." fill="#476374" font-size="'+font+'">'];
   const i0=state.waves.indexOf(Number(focus));
   if(i0>=0)out.push('<rect x="0" y="'+(step*i0+7)+'" width="'+width+'" height="'+(step-1)+'" rx="4" fill="#eef5f5"/>');
   for(const v of [-5,-2.5,0,2.5,5]){
      const px=x(v);
      out.push('<path d="M'+px+' 4V'+bottom+'" stroke="'+(v===0?'#889da7':'#dce4e7')+'"/>');
      out.push('<text x="'+px+'" text-anchor="middle" y="'+(bottom+21)+'">'+(v>0?'+':'')+v+'</text>');
   }
   state.waves.forEach((nm,j)=>{
     const y=7+step*(j+.5);
     out.push('<text x="3" y="'+(y+5)+'">'+nm+' nm</text>');
     for(const k of [1,2]){
       const v=state.totals[k].change[j],px=x(v),py=y+(k===1?-5:5);
       if(!Number.isFinite(px)||Math.abs(v)>limit)throw new RangeError("Change beyond axis");
       const color=k===1?"#00746e":"#ac5125";
       out.push('<g fill="'+color+'"><title>'+nm+' nm · '+labels[k]+' · '+v.toFixed(3)+' points</title><path d="M'+zero+' '+py+'H'+px+'" stroke="'+color+'" stroke-width="2.7"/>');
       out.push(k===1?'<circle cx="'+px+'" cy="'+py+'" r="4.3"/>':'<path d="M'+px+' '+(py-5)+'l5 5 -5 5 -5 -5Z"/>');
       out.push('</g>');
     }
   });
   return out.join("")+"</svg>";
 }
 function table(s){
   return s.totals.map((v,i)=>"<tr><td>"+v.label+"</td><td>"+v.gap.toFixed(2)+"</td><td>"+(i?v.area.toFixed(2)+"%":"—")+"</td><td>"+(i?v.rms.toFixed(3):"—")+'</td><td>'+v.eff.toFixed(2)+'%</td></tr>').join("");
 }
 function detail(s,nm){
   const j=s.waves.indexOf(Number(nm));
   if(j===-1)throw new RangeError("Unknown wavelength");
   return s.totals.map(t=>t.label+"  ·  "+t.values[j].map(v=>(v*100).toFixed(2)+"%").join("  /  ")).join("\n");
 }
 function show(dataset){
   const elm=id=>document.getElementById(id);
   const row=elm("repRow"),set=elm("repSet"),grid=elm("repGrid"),wave=elm("repWave"),compact=window.matchMedia("(max-width:680px)");
   let state;
   function showColor(){
     elm("repPlot").innerHTML=chart(state,wave.value,compact.matches);
     elm("repChannels").textContent=detail(state,wave.value);
   }
   function refresh(){
     state=select(dataset,row.value,set.value,grid.value);
     elm("repTotals").innerHTML=table(state);
     elm("repDecision").textContent=state.decision;
     const last=Number(wave.value||470);
     wave.replaceChildren(...state.waves.map(n=>new Option(n+" nm",String(n))));
     wave.value=state.waves.includes(last)?String(last):String(state.waves[0]);
     showColor();
   }
   for(const input of [row,set,grid])input.addEventListener("change",refresh);
   wave.addEventListener("change",showColor);
   compact.addEventListener("change",showColor);
   refresh();
 }
 return {select,chart,table,detail,show};
})();
if(typeof module!=="undefined"&&module.exports)module.exports=GratingRepair;
