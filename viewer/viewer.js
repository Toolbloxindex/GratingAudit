/* Data-driven optical design viewer. All records are embedded and checked at build time. */
"use strict";
const PitchAudit = (() => {
  function choose(library, id, pitch, mode) {
    const row=library.items.find(r=>r.id===id);
    if(!row||!Number.isInteger(mode)||mode<0||mode>=library.methods.length||!Number.isInteger(pitch)||pitch%5||pitch<400||pitch>445) throw Error("Unknown design option");
    const slot=(pitch-400)/5, shown=row.timeline[slot][mode];
    const placement=row.views[shown??row.timeline[slot][0]];
    const gap=Math.sqrt(placement.sq)*5, possible=shown!=null && placement.sq*25>=row.target**2;
    const first=row.first[mode], changed=placement.moves.filter(z=>z.some(n=>n)).length;
    return {row,slot,mode,pitch,placement,gap,possible,first,changed,fallback:shown==null};
  }
  function say(z) {
    if(z.first==null) return "This motion rule cannot meet the target at any tested pitch. The picture shows the original shapes at the selected spacing.";
    if(z.pitch<z.first)return "The first feasible spacing is "+z.first+" nm. The picture shows the supplied shapes here, since the requested rule has no passing placement at this pitch.";
    if(z.changed===0)return "This row clears the requested gap without moving any shape. Increasing the pitch further could change its optical behavior.";
    return "This placement clears the requested gap. A witness is one layout that works. It need not maximize the gap or give the best optical performance.";
  }
 const advice=[
  "No repositioning. Only the space between repeated rows changes.",
  "Keep every angle as supplied or give the eight cells a common 90° turn.",
  "Allow the common turn and horizontal shifts of up to 5 nm per cell. No independent turns.",
  "Allow the common turn, individual half turns and horizontal shifts of up to 10 nm.",
  "Allow independent cardinal turns and every 5 nm shift within the 30 nm margins."
 ];
  function report(z){
   return {study:"Periodic intercell clearance, 5 nm grid",source:z.row.source,sha256:z.row.sha256,
      libraryIndex:z.row.id,requestedTargetNm:z.row.target,pitchNm:z.pitch,motionIndex:z.mode,rule:advice[z.mode],firstPitchNm:z.first,
      feasible:z.possible,displayed:z.fallback?"Stored for illustration only":"Calculated placement",
      directGapNm:z.gap,unit:"Closed 5 nm squares. Moves [quarter turns, x, y] in integer pixels. Contact [left index, right index, y image offset, x1, y1, x2, y2], zero-based.",
      witness:z.placement,scope:"Fixed order, 30 nm physical margins. No optical or fabrication guarantee."};
  }
  return {choose,say,report,advice};
})();
if(typeof module!=="undefined"&&module.exports)module.exports=PitchAudit;
if(typeof document!=="undefined") {
 const byId=id=>document.getElementById(id);
 const text=(id,value)=>{byId(id).textContent=value;};
 const data=JSON.parse(byId("data").textContent);
 const node=(name,str=null,css=null)=>{const n=document.createElement(name);if(str!=null)n.textContent=str;if(css)n.className=css;return n;};
 const svg=(name,attrs={},str=null)=>{
   const n=document.createElementNS("http://www.w3.org/2000/svg",name);
   for(const [k,v] of Object.entries(attrs))n.setAttribute(k,String(v));
   if(str!=null)n.textContent=str;
   return n;
 };
 const nm=v=>v==null?"None":Number(v.toFixed(2))+" nm";
 const modes=["As supplied","Common turn","Up to 5 nm","Up to 10 nm + half turns","Independent turns"];
 const advice=PitchAudit.advice;
 const signed=v=>v>0?"+"+v:String(v).replace("-","−");
 const select=byId("row"), pitch=byId("pitch"), mode=byId("motion");
 let current=null;
 function diagram(z) {
   const root=byId("layout"),w=z.pitch/5;
   const [i,j,dy,x,y,X,Y]=z.placement.contact;
   const top=Math.min(-50,Math.min(y,Y)-12),low=Math.max(w+50,Math.max(y,Y)+12);
   root.setAttribute("viewBox",[-70,top-5,780,low-top+10].join(" "));
   const title=svg("title",{id:"imgTitle"},"Library row "+z.row.id+" with "+nm(z.pitch)+" transverse pitch");
   const msg=i===j?"Cell "+(i+1)+" and its vertical copy":"Cell "+(i+1)+" and "+(j+1)+(dy===0?"":" in the next repeat");
   text("gapPair",msg+" · "+nm(z.gap));
   root.replaceChildren(title,svg("desc",{id:"imgText"},msg+" set the displayed distance of "+nm(z.gap)+"."));
   const defs=svg("defs");
   z.row.shapes.forEach((shape,k)=>defs.append(svg("path",{id:"cell"+k,d:shape,"fill-rule":"evenodd"})));
   root.append(defs);
   const guides=svg("g",{stroke:"#c7edef","stroke-width":.6,opacity:.37,"stroke-dasharray":"2 3"});
   for(let k=0;k<=8;k++)guides.append(svg("line",{x1:80*k,y1:top,x2:80*k,y2:low}));
   for(const y of [0,w])guides.append(svg("line",{x1:-70,y1:y,x2:710,y2:y}));
   root.append(guides);
   const shapes=svg("g");
   for(const r of [-1,0,1])for(let n=-1;n<=8;n++){
     const k=(n+8)%8, [q,dx,dy]=z.placement.moves[k];
     const base=r===0 && n>=0 && n<8;
     const fill=base?((q||dx||dy)?"#85eddc":"#e4f2f7"):"#91bac8";
     const use=svg("use",{href:"#cell"+k,transform:"translate("+(n*80+dx)+" "+(r*w+dy)+") rotate("+q*90+" 40 40)",fill,opacity:base?1:.19});
     shapes.append(use);
     if(base) {
       const label=svg("text",{x:n*80+40,y:-12,"text-anchor":"middle",fill:"#fff","font-size":10,"font-family":"monospace"},String(k+1));
       shapes.append(label);
     }
   }
   root.append(shapes);
   const len=Math.hypot(X-x,Y-y), a=(Y-y)/len*3,b=(x-X)/len*3;
   const g=svg("g",{stroke:"#ffb54d","stroke-width":2.1,"stroke-linecap":"round"});
   g.append(svg("line",{x1:x,y1:y,x2:X,y2:Y}));
   for(const [u,v] of [[x,y],[X,Y]])g.append(svg("line",{x1:u-a,y1:v-b,x2:u+a,y2:v+b}));
   root.append(g);
 }
 function show() {
   const z=PitchAudit.choose(data,+select.value,+pitch.value,+mode.value);
   current=z;
   text("py",nm(z.pitch));pitch.setAttribute("aria-valuetext",nm(z.pitch));
   text("need",nm(z.row.target));text("gap",nm(z.gap));text("first",nm(z.first));
   text("moved",z.changed+" / 8");
   text("drawingLabel","Row "+z.row.id+"  ·  "+(z.fallback?"Stored placement":modes[z.mode]));
   text("badge",z.possible?"Meets gap":"Below target");
   for(const id of ["badge","gap"])byId(id).classList.toggle("warn",!z.possible);
   text("story",advice[z.mode]+" "+PitchAudit.say(z));
   byId("jump").disabled=z.first==null || z.first===z.pitch;
   text("jump",z.first==null?"No passing pitch":z.first===z.pitch?"Smallest pitch selected":"Use "+nm(z.first)+" →");
   for(let i=0;i<10;i++){
     const btn=byId("options").children[i],v=400+i*5;
     const pass=z.first!=null&&v>=z.first;
     btn.className=pass?"pass":"";
     btn.setAttribute("aria-pressed",String(z.pitch===v));
     btn.replaceChildren(node("span",v),node("small",pass?"Fits":"Fails"));
     btn.setAttribute("aria-label",v+" nm, "+(pass?"fits":"fails"));
   }
   byId("motions").replaceChildren();
   z.placement.moves.forEach(([q,x,y],k)=>{
     const d=node("div",null,q||x||y?"changed":null);
     d.append(node("b","Cell "+(k+1)),node("p",q*90+"°"),node("p","x "+signed(5*x)),node("p","y "+signed(5*y)));
     byId("motions").append(d);
   });
   for(const tr of byId("matrix").children)tr.classList.toggle("active",Number(tr.dataset.id)===z.row.id);
   text("origin",[z.row.source,"Input SHA-256 "+z.row.sha256,"Mask SHA-256 "+z.row.mask,
        "400 nm upper bound with arbitrary cardinal turns "+nm(z.row.free)].join("\n"));
   diagram(z);
 }
 for(const [name,include] of [
   ["Nine prior failures",r=>r.primary],
   ["Other held layouts",r=>!r.primary&&!r.dev],
   ["Development",r=>r.dev]]){
   const group=node("optgroup");group.label=name;
   for(const r of data.items.filter(include)){
     const opt=node("option","Row "+r.id+" · "+r.target+" nm gap");opt.value=r.id;group.append(opt);
   }
   select.append(group);
 }
 for(const r of data.items.filter(x=>x.primary)){
   const tr=node("tr");tr.dataset.id=r.id;
   const td=node("td"),btn=node("button",r.id);
   btn.setAttribute("aria-label","Inspect row "+r.id);
   btn.onclick=()=>{
     select.value=r.id;mode.value="3";pitch.value=r.first[3]??445;show();
     select.focus({preventScroll:true});byId("geometry").scrollIntoView();
   };
   td.append(btn);tr.append(td,node("td",r.target));
   for(let j=1;j<=4;j++){
     const first=r.first[j];
     tr.append(node("td",first??"—",first==null?"blocked":j>1&&first<(r.first[j-1]??999)?"improved":""));
   }
   byId("matrix").append(tr);
 }
 for(let k=0;k<10;k++){
   const btn=node("button");
   btn.onclick=()=>{pitch.value=400+5*k;show();};byId("options").append(btn);
 }
 select.value="11";select.onchange=show;mode.onchange=show;pitch.oninput=show;
 byId("jump").onclick=()=>{if(current.first!=null){pitch.value=current.first;show();}};
 byId("save").onclick=()=>{
   const z=current;
   const report=PitchAudit.report(z);
   const url=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:"application/json"}));
   const a=node("a");a.href=url;a.download="GA-row"+z.row.id+"-pitch"+z.pitch+".json";a.click();
   setTimeout(()=>URL.revokeObjectURL(url),1200);
 };
 show();
 GratingRepair.show(data.repairs);
 /*POWER*/
}
