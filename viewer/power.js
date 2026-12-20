/* Compare observed samples. Segments join samples without implying continuity. */
 const panel=byId("powerPanel");
 const pick=node("div",null,"pick");
 const comparison=node("select"), scale=node("select");
 for(const [key,val] of data.power.entries()){
   const opt=node("option",val.title);opt.value=key;comparison.append(opt);
 }
 for(const [key,label] of [["absolute","Absolute · unpolarized"],["relative","Relative · worse handedness"]]){
   const opt=node("option",label);opt.value=key;scale.append(opt);
 }
 for(const [title,ctl] of [["Comparison",comparison],["Efficiency measure",scale]]){
   const label=node("label",title);label.append(ctl);pick.append(label);
 }
 panel.append(pick);
 const scores=node("div",null,"metrics");
 const metrics=[];
 const metricNames=["Mean change","Minimum change¹","Largest loss","Colors losing power"];
 for(const title of metricNames){
   const cell=node("div"),value=node("b");cell.append(node("p",title),value);metrics.push(value);scores.append(cell);
 }
 panel.append(scores);
 const legend=node("div",null,"key"),chart=svg("svg",{viewBox:"0 0 760 247",id:"spectrum",role:"img"});
 const color=node("input");color.type="range";color.min=0;color.max=10;color.value=9;color.step=1;
 const meter=node("output"),label=node("label"),inside=node("span","Wavelength"),readout=node("p");readout.id="readout";
 inside.append(meter);label.append(inside,color);
 const colorline=node("div",null,"colorline");colorline.append(label,readout);
 const explanation=node("p",null,"caption");explanation.id="powerCaption";
 const follow=node("p",null,"caption");follow.style.marginTop="10px";
 panel.append(legend,chart,colorline,explanation,follow);
 function delta(v){return (v>0?"+":v<0?"−":"")+Math.abs(100*v).toFixed(2)+" pp";}
 const min=a=>Math.min(...a),avg=a=>a.reduce((x,y)=>x+y,0)/a.length;
 const pct=v=>(v*100).toFixed(2)+"%";
 function showPower(){
    const pair = data.power[+comparison.value], index=+color.value, nm=450+20*index;
    const series=pair.curves.map(c=>c[scale.value]);
    const [a,b]=series, diff=b.map((value,k)=>value-a[k]);
    meter.textContent=nm+" nm";
    color.setAttribute("aria-valuetext",nm+" nanometers");
    readout.textContent=pct(a[index])+" → "+pct(b[index])+" · "+delta(diff[index]);
    metricNames[2]=min(diff)<0?"Largest loss":"Smallest gain";
    [avg(diff),min(b)-min(a),min(diff),diff.filter(x=>x<0).length].forEach((value,i)=>{
      metrics[i].textContent=i===3?value+" / 11":delta(value);
      metrics[i].previousElementSibling.textContent=metricNames[i];
      metrics[i].classList.toggle("warn",value<0);
    });
    legend.replaceChildren();
    pair.labels.forEach((value,i)=>{
       const item=node("span");item.append(node("i",null,i?"new":"old"),document.createTextNode(value));legend.append(item);
    });
    legend.append(node("span",pair.resolution+" · 11 samples"));
    chart.replaceChildren();
    const x=k=>52+k*68,y=v=>208-190*v;
    chart.setAttribute("aria-label",pair.title+", from 450 to 650 nanometers. Use the slider for exact values.");
    function line(x1,y1,x2,y2,stroke,w=1){
      chart.append(svg("line",{x1,y1,x2,y2,stroke,"stroke-width":w}));
    }
    function note(u,v,value,anchor="middle",ink="#526978"){
      chart.append(svg("text",{x:u,y:v,"text-anchor":anchor,"font-size":14,fill:ink,"font-family":"monospace"},value));
    }
    for (let k=0;k<=5;k++){
       const level=k*.2;
       line(52,y(level),732,y(level),"#dde6e8");note(45,y(level)+5,k*20+"%","end");
    }
    const selected=x(index);
    line(selected,11,selected,213,"#244a60",1.3);
    for(let i=0;i<11;i++)note(x(i),232,450+i*20,"middle",i===index?"#061c28":"#526978");
    series.forEach((values,j)=>{
      const ink=j?"#bd561e":"#226898";
      chart.append(svg("polyline",{points:values.map((v,k)=>x(k)+","+y(v)).join(" "),
                      stroke:ink,"stroke-width":2.4,"stroke-dasharray":j?"":"6 3",fill:"none"}));
      values.forEach((v,k)=>{
        const u=x(k),w=y(v),r=(k===index?6:4.4);
        const point=j?svg("rect",{x:u-r,y:w-r,width:2*r,height:2*r}):svg("circle",{cx:u,cy:w,r});
        point.setAttribute("fill",ink);point.setAttribute("stroke","white");point.setAttribute("stroke-width","1.5");
        point.append(svg("title",{},(450+k*20)+" nm · "+pct(v)));
        chart.append(point);
      });
    });
    for(let i=0;i<11;i++){
      const target=svg("rect",{x:x(i)-31,y:9,width:62,height:228,fill:"transparent",cursor:"pointer"});
      target.append(svg("title",{},(450+20*i)+" nm · "+delta(diff[i])));
      target.addEventListener("click",()=>{color.value=i;showPower();});
      chart.append(target);
    }
    explanation.textContent=pair.note;
    follow.textContent="¹ Difference between the two curves’ separate minima, in percentage points (pp). "+(scale.value==="absolute"?
      "Absolute measures the share of incoming power reaching order (+1, 0), averaged over the two incident polarizations. ":
      "Relative divides useful power by all transmitted power for each circular input and reports the lower of the two ratios at each color. This average differs from averaging both polarizations. ")+
      "Lines connect simulated samples. Behavior between them remains unmeasured.";
 }
 scale.onchange=showPower;comparison.onchange=showPower;color.oninput=showPower;showPower();
