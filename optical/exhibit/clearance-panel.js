'use strict';
const app={lang:0,example:0,mode:2,goal:120,index:0,target:null,busy:false,error:''};
let cells=GapEngine.example(0),result=GapEngine.solve(cells),worker=null;
let source=cells;
const keys=['stored','turned','tied','free'];
const T=(en,es)=>app.lang?es:en;
const num=(x,d=2)=>Number(x).toFixed(d).replace('.',T('.',','));
const gap=z=>5*Math.sqrt(z.gap2);
const measure=z=>num(gap(z))+' nm';
const signed=x=>x>0?'+'+x:x<0?'−'+(-x):'0';
const modes=()=>[app.index?T('Selected index','Índice elegido'):T('As supplied','Original'),T('All cells +90°','Giro de 90°'),T('Preserve local score','Misma puntuación local'),T('Any quarter-turn','Giros independientes')];
const line=(a,b,c,width)=>`<path d="M${a.join(' ')}L${b.join(' ')}" fill="none" stroke="${c}" stroke-width="${width}" stroke-linecap="round"/>`;
function path(c){
 let d='';
 for(let x=0;x<80;x++){
   let start=-1;
   for(let y=0;y<=80;y++){
     const set=y<80&&c[80*x+y]===1;
     if(set&&start<0)start=y;
     if(!set&&start>=0){d+=`M${x} ${80-y}h1v${y-start}h-1Z`;start=-1;}
   }
 }
 return d;
}
function drawing(r){
 const a=r.witness,i=a.i,j=a.j,paths=r.plan.map((v,k)=>path(GapEngine.place(cells[k],v)));
 const shape=(k,x,y,fill)=>`<path shape-rendering="crispEdges" fill="${fill}" transform="translate(${x} ${y})" d="${paths[k]}"/>`;
 const main=paths.map((d,k)=>{
    const hi=k===i||k===j;
    return `<rect x="${80*k}" y="0" width="80" height="80" fill="${hi?'#f7e9e3':'#e6ebeb'}" stroke="#bcc8ca" stroke-dasharray="2 2" stroke-width=".6"/>
     ${shape(k,80*k,0,hi?'#086f62':'#405b6a')}
     <text x="${80*k+40}" y="94" fill="#435b63" font-size="9" text-anchor="middle" font-family="Consolas,monospace">${k+1}</text>`;
 }).join('');
 const g=[a.a[0],80-a.a[1]],h=[a.b[0],80-a.b[1]];
 const dx=a.repeat[0],dy=-a.repeat[1];
 const arrow=line(g,h,'#b24529',1.8);
 const w=Math.max(50,Math.sqrt(a.d2)*1.8+22),x=(g[0]+h[0]-w)/2,y=(g[1]+h[1]-w)/2;
 const scope=T('Closest edge pair shown at larger scale','Detalle de la separación mínima');
 const zoom=`<svg aria-label="${scope}" role="img" class="zoom" viewBox="${x} ${y} ${w} ${w}">
 ${shape(i,0,0,'#086f62')}${shape(j,dx,dy,'#405b6a')}
 ${line(g,h,'#b24529',w/70)}
 ${[g,h].map(([u,v])=>`<circle cx="${u}" cy="${v}" r="${w/49}" fill="#b24529" stroke="#fff" stroke-width="${w/150}"/>`).join('')}</svg>`;
 const row=`<svg class="grating" role="img" aria-label="${T('Eight-cell top view','Vista superior de las ocho celdas')}" viewBox="-8 -14 656 114">
 ${main}<g transform="translate(${80*i} 0)">${dy||j===0?shape(j,dx,dy,'#a8c9c4'):''}${arrow}</g></svg>`;
 return {row,zoom};
}
function diagnosis(){
 if(!result||app.busy)return;
 const choice=result[keys[app.mode]],target=Number(app.goal);
 const status=document.getElementById('goal');
 if(!(target>0&&target<=400)){status.textContent=T('Enter a spacing from 0 to 400 nm.','Indica una separación de 0 a 400 nm.');return;}
 const ok=gap(choice)>=target;
 status.className='proof'+(ok?'':' no');
 let action='';
 if(ok)action=T('This arrangement meets the requested intercell spacing. Other feature and process limits require separate checks.','Esta disposición alcanza la separación solicitada entre celdas. Aún hay que comprobar las demás dimensiones y el proceso.');
 else if(gap(result.tied)>=target)action=T('The same local score can meet the target after rearrangement.','La reorganización con la misma puntuación local alcanza el objetivo.');
 else if(gap(result.free)>=target)action=T('Only independent quarter-turns can reach this target in the tested classes. Check their optical score separately.','Solo los giros independientes alcanzan este objetivo en las clases evaluadas. Comprueba su respuesta óptica por separado.');
 else action=T('No allowed placement reaches this target. A change to the shape, pitch, guard or lattice is needed.','Ninguna colocación permitida alcanza el objetivo. Para lograrlo hay que modificar la forma, el paso, el margen o la retícula.');
 status.innerHTML=`<b>${ok?T('Target met · ','Objetivo alcanzado · '):T('Short by ','Faltan ')}${num(Math.abs(gap(choice)-target))} nm${ok?T(' spare',' de margen'):''}</b>${action}`;
}
function explain(r){
 const rules=result.upper[keys[app.mode]];
 if(!rules)return '';
 const why=rule=>{
   const name=rule.turns.length===4?T('Independent turns','Giros independientes'):
      rule.turns[0]===0?T('No common turn','Sin giro común'):T('Common quarter-turn','Giro común de 90°');
   let note;
   if(rule.kind==='self'){
     const d=num(5*Math.sqrt(rule.self_only_upper_squared))+' nm';
     note=T('Cell ','La celda ')+(rule.cell+1)+T(' faces its own copy. No legal shift can raise that limit above ',' se enfrenta a su réplica. Ningún desplazamiento permitido supera el límite de ')+d+'.';
   }else if(rule.kind==='edge'){
     note=T('Cells ','Las celdas ')+(rule.first+1)+T(' and ',' y ')+(rule.second+1)+T(' block any improvement, even at their farthest horizontal positions. All legal relative heights were checked.',' impiden aumentar el mínimo, incluso en los extremos horizontales. Se comprobaron todas las alturas relativas permitidas.');
   }else{
     note=T('The full periodic row has no closed sequence of placements at the next squared distance.','La fila periódica no admite una secuencia cerrada de posiciones con el siguiente cuadrado de distancia.');
   }
   return `<li><b>${name}</b>. ${note}</li>`;
 };
 return `<details id="limit"><summary>${T('Why can’t the gap increase?','¿Por qué no puede aumentar la distancia?')}</summary>
  <p>${T('On a 5 nm lattice the squared distance in pixel units is an integer. The displayed placement reaches ','En una retícula de 5 nm el cuadrado de la distancia en píxeles es entero. La colocación alcanza ')}D² = ${r.gap2}. ${T('The next possible value is ','El siguiente valor posible es ')}${r.gap2+1}.</p>
  <ul>${rules.map(why).join('')}</ul>
  <p class="help">${T('These bounds concern integer-pixel placements only. The saved plan includes the numbers needed to check the stated limits.','Estas cotas corresponden a desplazamientos de píxeles enteros. El archivo guardado incluye los datos para comprobar los límites indicados.')}</p>
 </details>`;
}
function results(){
 if(app.busy)return `<div id="busy"><span>${T('Checking legal placements…','Comprobando posiciones posibles…')}</span><button class="light" data-op="cancel">${T('Cancel','Cancelar')}</button></div>`;
 const r=result[keys[app.mode]],v=r.witness,details=drawing(r);
 const delta=gap(r)-gap(result.stored);
 const title=v.i===v.j?T('Cell ','Celda ')+(v.i+1)+T(' and its repeat',' y su réplica'):T('Cells ','Celdas ')+(v.i+1)+T(' and ',' y ')+(v.j+1);
 const info=app.mode===0?(app.index?T('Selected initial orientation with the supplied positions.','Orientación elegida en las ubicaciones originales.'):T('No changes to the supplied shapes or positions.','Se conservan las formas y ubicaciones originales.')):
   app.mode===1?T('All eight shapes turn 90° in place. The row stays fixed.','Las ocho piezas giran 90° en su sitio. La fila permanece fija.'):
   app.mode===2?T('A common quarter-turn, independent half-turns and integer shifts preserve the isolated-cell score at normal incidence.','El giro común, los giros individuales de 180° y los desplazamientos enteros conservan la puntuación del modelo local a incidencia normal.'):
   T('Each cell can turn independently in 90° steps. The fixed-arrangement optical response can change.','Cada pieza admite giros independientes de 90°. La respuesta óptica de esta disposición puede cambiar.');
 return `<div class="scenes" role="group" aria-label="${T('Allowed moves','Movimientos permitidos')}">
  ${modes().map((name,k)=>`<button class="pick" data-op="mode" data-id="${k}" aria-pressed="${app.mode===k}"><span>${name}</span><b>${measure(result[keys[k]])}</b></button>`).join('')}
 </div><p class="help">${info}</p>
 ${details.row}
 <div class="where">
  <div class="closeup">${details.zoom}<div><span class="eyebrow">${T('Closest edges','Bordes más próximos')}</span>
    <h3>${title}</h3><div class="result">${measure(r)}</div>
    <p class="help">${delta===0?T('Same minimum as the input.','El mínimo coincide con el original.'):num(Math.abs(delta))+T(delta>0?' nm more than supplied.':' nm less than supplied.',delta>0?' nm más que el original.':' nm menos que el original.')}</p>
  </div></div>
  <div><label class="min">${T('Required gap','Separación requerida')}<input id="minimum" type="number" step=".1" min=".1" max="400" value="${Number(app.goal)}"> nm</label><div id="goal" class="proof" aria-live="polite"></div></div>
 </div>
 ${explain(r)}
 <div class="toolbar"><h3>${T('Placement instructions','Instrucciones de colocación')}</h3><button data-op="download" class="light">${T('Save moves as JSON','Guardar movimientos en JSON')}</button></div>
 <div class="moves">${GapEngine.moves(r.plan,app.index).map(([q,x,y],k)=>`<div class="move"><span>${T('CELL','CELDA')} ${k+1}</span><strong>${q*90}°</strong><div>x ${signed(5*x)}</div><div>y ${signed(5*y)}</div></div>`).join('')}</div>
 <p class="help">${T('Start from the original file or example. Rotate each cell counterclockwise about its center, then move by the listed nanometers. Positive x points right and positive y points up.','Parte del archivo o ejemplo original. Gira cada celda en sentido antihorario alrededor de su centro. Después aplica los desplazamientos indicados en nanómetros. El eje x apunta a la derecha y el eje y hacia arriba.')}</p>`;
}
function selector(){
 if(app.busy)return '';
 const known=app.target!==null;
 const target=known?T('This file requests a local spacing of ','El archivo pide una separación local de ')+app.target+T(' nm. The required gap below starts at that value.',' nm. Ese valor se usa como separación inicial en la casilla de abajo.'):'';
 return `${known?' <p class="help">'+target+'</p>':''}<details id="selector"><summary>${T('Initial rotation index','Índice de giro inicial')} · ${app.index}</summary>
 <p class="help">${T('Use an index from the optical evaluator if available. The file alone may omit it. Set bits rotate corresponding cells by 90°, starting with the lowest bit for cell 1. Index 0 keeps the supplied orientation. This tool evaluates spacing only. It never simulates or selects the optical index.','Si conoces el índice del evaluador óptico, puedes introducirlo aquí. A veces no figura en el archivo. Cada bit activo gira 90° la celda asociada, empezando por el bit de menor peso para la celda 1. El índice 0 mantiene la orientación original. Esta herramienta solo calcula separaciones. No simula ni elige el índice óptico.')}</p>
 <div class="toolbar"><label class="min">${T('Index','Índice')}<input id="rotation" type="number" step="1" min="0" max="127" value="${app.index}"></label>
 <button class="light" data-op="rotate">${T('Apply index','Aplicar índice')}</button></div>
 </details>`;
}
function docs(){
 return `<section class="card">
 <span class="eyebrow">${T('Assumptions','Supuestos')}</span>
 <h2>${T('What this calculation establishes','Qué garantiza este cálculo')}</h2>
 <p class="compare">${T('Eight 400 nm cells repeat as a 3.2 µm by 0.4 µm grating. Each contains 80 × 80 binary squares, 5 nm per side, with a 30 nm empty frame. The solver maximizes the smallest distance between material in distinct cells, including every periodic copy. Cell order and all shapes are fixed.','Ocho celdas de 400 nm forman una red periódica de 3,2 µm por 0,4 µm. Cada una tiene 80 × 80 píxeles binarios de 5 nm de lado y un margen vacío de 30 nm. El programa maximiza la separación mínima entre materiales de celdas distintas, incluidas las réplicas periódicas. Mantiene el orden y las formas.')}</p>
 <p class="help">${T('Gap values are exact on this integer grid and rounded for display. Internal gaps, solid width, lithographic bias, mechanical stability, etch yield and assembled optical power need separate checks. No fabrication result is implied.','Las distancias son exactas para esta retícula entera y se redondean al mostrarlas. Hay que comprobar aparte los huecos internos, la anchura del material, la litografía, la estabilidad, el grabado y la potencia óptica del conjunto. No se garantiza el resultado de fabricación.')}</p>
 <p class="help">${T('Every valid input has at least 60 nm between distinct cells because both edges retain 30 nm. A file’s own spacing request applies locally. Reusing that number for the assembled gap is an additional design choice. Moves keep this frame and may alter the original centered mirror symmetry.','Todo diseño admitido tiene al menos 60 nm entre celdas, pues ambos bordes conservan 30 nm. La separación indicada en un archivo es local. Exigir ese mismo valor al conjunto es una decisión adicional. Los movimientos mantienen el margen y pueden cambiar la simetría especular inicial respecto al centro.')}</p>
 <details id="format"><summary>${T('Supported local files','Archivos locales compatibles')}</summary>
 <p>${T('Choose an invrs-gym library solution with binary density, or a JSON object with a cells field containing eight 80 × 80 arrays ordered by x then y. Each entry must be 0 or 1. The optional pixel_nm and pitch_nm values must be 5 and 400. Each outer six-pixel frame must be empty. Maximum file size 1 MB.','Usa una solución de invrs-gym con densidad binaria o un objeto JSON con el campo cells y ocho matrices de 80 × 80 ordenadas por x y después y. Cada elemento debe ser 0 o 1. Los campos opcionales pixel_nm y pitch_nm deben valer 5 y 400. El margen exterior de seis píxeles debe estar vacío. Tamaño máximo de 1 MB.')}</p>
 <p>${T('The file stays in this tab. The saved plan contains moves and a geometric witness. No source pixels are included in the exported plan.','El archivo permanece en esta pestaña. El plan guardado incluye los movimientos y un par de puntos que verifican la distancia. No exporta los píxeles originales.')}</p>
 </details>
 <details id="proof"><summary>${T('How optimality is checked','Cómo se comprueba el óptimo')}</summary>
 <p>${T('First measure each shape against its own copy one period above. No translation can alter this distance. Then try a candidate gap. For each adjacent orientation and pair of vertical positions, the closest rows determine a lower bound on the next horizontal offset. The guard keeps the two shapes ordered from left to right.','Primero se mide cada pieza respecto a su réplica del período superior. Ninguna traslación cambia esta distancia. Después se prueba una separación. Para cada par de orientaciones y alturas vecinas, las filas más próximas fijan una cota inferior para la siguiente posición horizontal. El margen garantiza que las formas se ordenen de izquierda a derecha.')}</p>
 <p>${T('Fix one legal starting placement. At each step keep the leftmost feasible x for every orientation and y. Moving further right can only make the following constraint harder. Check the closing edge back to the start. Repeating this test for every legal start decides feasibility. Binary search over integer squared distances locates the largest attainable gap. A final direct edge check verifies a witness. The returned moves are one optimum and need not be the shortest moves.','Se fija una posición inicial válida. En cada paso se conserva la menor x factible para cada orientación y altura. Moverse a la derecha solo endurece la siguiente restricción. Se verifica el cierre del ciclo y se repite la prueba para cada posición inicial. Una búsqueda binaria sobre distancias cuadradas enteras encuentra la mayor separación alcanzable. La distancia se comprueba directamente entre los bordes. Los movimientos pueden no ser los más cortos posibles.')}</p>
 </details></section>`;
}
function problem(key){
 const errors={
  size:T('The input exceeds 1 MB.','El archivo supera 1 MB.'),
  units:T('Use 5 nm pixels and a 400 nm pitch.','Usa píxeles de 5 nm y un paso de 400 nm.'),
  binary:T('A pixel is fractional or invalid. No automatic rounding was applied.','Hay un píxel fraccionario o inválido. No se redondeó automáticamente.'),
  shape:T('Expected eight cells of 80 × 80 pixels.','Se necesitan ocho celdas de 80 × 80 píxeles.'),
  guard:T('Each outer six-pixel frame must be empty.','El margen de seis píxeles de cada celda tiene que estar vacío.'),
  empty:T('Each cell must contain material.','Cada celda debe contener material.'),
  orientation:T('Choose an integer index between 0 and 127.','Elige un índice entero entre 0 y 127.'),
  encoding:T('Only float32 and float64 source arrays are supported.','Solo se admiten matrices originales float32 y float64.'),
  solve:T('The local calculation could not finish. Previous results remain visible.','El cálculo local no terminó. Se conservan los resultados anteriores.')
 };
 return errors[key]||T('Invalid file. Check the supported format.','Archivo inválido. Comprueba el formato admitido.');
}
function render(){
 const focus=document.activeElement,open=[...document.querySelectorAll('details[open]')].map(e=>e.id);
 document.documentElement.lang=T('en','es');
 document.title=T('How much room can a mask leave?','¿Cuánto espacio puede dejar una máscara?');
 document.getElementById('brand').textContent=T('Optics  /  Spacing','Óptica  /  Separaciones');
 document.getElementById('foot').textContent=T('Offline geometric solver · No network access · Five-nanometer lattice','Cálculo geométrico local · Sin conexión a la red · Retícula de cinco nanómetros');
 document.querySelectorAll('[data-op="lang"]').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.id===app.lang)));
 document.getElementById('panel').innerHTML=`<section class="hero"><h1>${document.title}</h1>
 <p>${T('Find the largest possible gap between neighboring elements without reshaping them. Try a synthetic example or open a binary design on this device.','Calcula la mayor separación entre piezas vecinas sin cambiar su forma. Prueba un ejemplo sintético o abre un diseño binario en este dispositivo.')}</p></section>
 <section class="card"><div class="head"><div><span class="eyebrow">${app.example===-1?T('Local file','Archivo local'):T('Synthetic example','Ejemplo sintético')}</span>
 <div role="group" class="seg" aria-label="${T('Example','Ejemplo')}">${[T('Room to move','Con margen'),T('Fixed limit','Límite fijo')].map((v,i)=>`<button data-op="example" data-id="${i}" aria-pressed="${app.example===i}">${v}</button>`).join('')}</div></div>
 <button class="primary" data-op="open">${T('Open local JSON','Abrir JSON local')}</button></div>
 <p id="msg" role="status">${app.error?problem(app.error):''}</p>${selector()}${results()}</section>${docs()}`;
 for(const id of open)if(document.getElementById(id))document.getElementById(id).open=true;
 diagnosis();
 const action=focus?.dataset?.op;
 if(action){
   const code=focus.dataset.id;
   document.querySelector(`[data-op="${action}"]`+(code?`[data-id="${code}"]`:''))?.focus({preventScroll:true});
 }
}
function stop(){if(worker)worker.terminate();worker=null;app.busy=false;}
function run(original,id,index=0,target=null,keepGoal=false){
 stop();app.error='';
 const a=GapEngine.orient(original,index);
 const commit=r=>{
   result=r;cells=a;source=original;app.example=id;app.index=index;app.target=target;
   if(!keepGoal)app.goal=target??120;
 };
 if(id>=0){commit(GapEngine.solve(a));render();return;}
 app.busy=true;render();
 try{
   const program=document.getElementById('engine').textContent+'\nself.onmessage=e=>{try{self.postMessage({result:GapEngine.solve(e.data)})}catch(err){self.postMessage({error:err.message})}}';
   const url=URL.createObjectURL(new Blob([program],{type:'text/javascript'}));
   worker=new Worker(url);URL.revokeObjectURL(url);
   worker.onmessage=e=>{
     stop();
     if(e.data.error)app.error=e.data.error;
     else commit(e.data.result);
     render();
   };
   worker.onerror=()=>{stop();app.error='solve';render();};
   worker.postMessage(a);
 }catch(e){stop();app.error='solve';render();}
}
async function download(){
 const r=result[keys[app.mode]];
 const report={format_version:1,pitch_nm:400,pixel_nm:5,frame_nm:30,choice:keys[app.mode],example:app.example,
   check_scope:'fixed sequence, integer 5 nm shifts, quarter-turns, 30 nm edge guard',
   upper_bounds_zero_based_cells_in_initial_rotation_class:result.upper[keys[app.mode]]||[],
   rotation_index:app.index,local_file_spacing_target_nm:app.target,required_gap_nm:app.goal>0&&app.goal<=400?app.goal:null,
   gap_nm:gap(r),squared_gap_pixels:r.gap2,
   instructions_from_original_input:GapEngine.moves(r.plan,app.index).map(([q,x,y],i)=>({cell:i+1,ccw_degrees:90*q,x_nm:5*x,y_nm:5*y})),
   witness_zero_based_cells_in_first_cell_pixel_frame:r.witness};
 if(globalThis.crypto?.subtle){
   try{
     const bytes=new Uint8Array(8*6400);source.forEach((v,i)=>bytes.set(v,i*6400));
     const digest=await globalThis.crypto.subtle.digest('SHA-256',bytes);
     report.original_binary_sha256=Array.from(new Uint8Array(digest),x=>x.toString(16).padStart(2,'0')).join('');
   }catch{}
 }
 const u=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}));
 const a=document.createElement('a');a.href=u;a.download='placement-'+report.choice+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);
}
document.addEventListener('click',e=>{
 const b=e.target.closest('button[data-op]');if(!b)return;
 const op=b.dataset.op,n=Number(b.dataset.id);
 if(op==='lang'||op==='mode'){app[op]=n;render();}
 else if(op==='example')run(GapEngine.example(n),n);
 else if(op==='rotate'){
   const k=document.getElementById('rotation').valueAsNumber;
   if(!Number.isInteger(k)||k<0||k>=128){app.error='orientation';render();return;}
   run(source,app.example,k,app.target,true);
 }
 else if(op==='open')document.getElementById('file').click();
 else if(op==='cancel'){stop();render();}
 else if(op==='download')download();
});
document.addEventListener('input',e=>{if(e.target.id==='minimum'){app.goal=Number(e.target.value);diagnosis();}});
document.getElementById('file').addEventListener('change',async e=>{
 const file=e.target.files[0];e.target.value='';if(!file)return;
 stop();
 try{
   if(file.size>1000000)throw new Error('size');
   const r=GapEngine.record(await file.text());run(r.cells,-1,0,r.target_nm);
 }catch(err){app.error=err.message||'bad';render();}
});
render();
