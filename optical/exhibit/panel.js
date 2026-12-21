'use strict';
const data=JSON.parse(document.getElementById('data').textContent);
const state={lang:0,q:1,w:2,unit:0,p:0,m:2,full:0,probe:0};
const waves=[450,550,650], inks=['#3c69bb','#349062','#b9503e'];
const activeWaves=()=>state.full?data.band.waves:waves;
const localModel=()=>state.full?data.band.local:(data.official||data.anchor);
const coupledPair=()=>state.full?data.band.pairs[state.m]:data.pair[state.m];
const tint=(w,i)=>state.full?'hsl('+Math.max(1,222*(650-w)/200)+' 47% 45%)':inks[i];
const T=(en,es)=>state.lang?es:en;
const fmt=(x,k=2)=>Number(x).toFixed(k).replace('.',T('.',','));
const pct=(x,k=2)=>fmt(100*x,k)+'%';
const sign=(x,k=2)=>(x<0?'−':'+')+fmt(Math.abs(x)*100,k);
const points=(x,k=2)=>sign(x,k)+' '+T('pp','pp');
const source=(url,en,es)=>`<a href="${url}" target="_blank" rel="noopener noreferrer">${T(en,es)} ↗</a>`;
const num=(v)=>Number.isInteger(v)?String(v):fmt(v,1);
const choose=(op,labels,group,extra='')=>`<div class="seg ${extra}" role="group" aria-label="${group}">${labels.map((v,i)=>`<button data-op="${op}" data-id="${i}" aria-pressed="${state[op]===i}">${v}</button>`).join('')}</div>`;
const select=(op,labels,name)=>`<label>${name}<select data-option="${op}">${labels.map((v,i)=>`<option value="${i}" ${state[op]===i?'selected':''}>${v}</option>`).join('')}</select></label>`;
const fact=(value,label,red='')=>`<div class="fact"><b class="${red}">${value}</b><span>${label}</span></div>`;
const ev=(result,i,p=state.p)=>{
  const a=result.absolute[i], r=result.relative[i], trans=a.map((v,j)=>v/r[j]);
  const power=p?a[p-1]:(a[0]+a[1])/2;
  const throughput=p?trans[p-1]:(trans[0]+trans[1])/2;
  return {power,throughput,ratio:power/throughput,value:state.unit?power/throughput:power};
};
const relMin=result=>Math.min(...result.relative.flat());
const unpol=(result,i)=>ev(result,i,0).power;
const mean=result=>waves.reduce((total,x,i)=>total+unpol(result,i),0)/3;
const table=(heads,rows)=>`<div class="table"><table><thead><tr>${heads.map(h=>`<th scope="col">${h}</th>`).join('')}</tr></thead><tbody>${rows.map(a=>`<tr>${a.map(v=>`<td>${v}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
function shapes(q){
  const g=data.diagram[q],a=g.witness.corner_a,b=g.witness.corner_b;
  const color=q?'#086f62':'#253e52';
  const markup=g.cells.map((c,i)=>{
    const x=i*80;
    const desc=T('Cell','Celda')+' '+(i+1)+' · '+c.width+' × '+c.height+' nm · '+T('gap to its next copy','separación con su réplica')+' '+num(g.dist[i])+' nm';
    return `<g transform="translate(${x} 25)"><title>${desc}</title>
    <rect x="0" y="0" width="80" height="80" fill="${i===7?'#f8eae5':'#e5eae9'}" stroke="#bbc7c8" stroke-dasharray="2 2" stroke-width=".6"/>
    <path d="${c.path}" class="shape" transform="translate(0 -80)" opacity=".18"/>
    <path d="${c.path}" class="shape"/>
    <text x="40" y="94" fill="#435b63" text-anchor="middle" font-family="Consolas,monospace" font-size="9">${String(i+1).padStart(2,'0')}</text></g>`;
  }).join('');
  const x=560+a[0],y1=25+80-a[1],y2=25+80-b[1];
  return `<svg role="img" aria-label="${T('Top view of eight cells. The shortest repeat gap is at cell eight.','Vista superior de ocho celdas. La separación mínima está en la octava.')}" viewBox="-8 0 656 125" style="color:${color}" xmlns="http://www.w3.org/2000/svg">
  ${markup}<path d="M${x} ${y1}V${y2} M${x-4} ${y1}h8 M${x-4} ${y2}h8" stroke="#b53c29" fill="none" stroke-width="1.8"/>
  </svg>`;
}
function geometry(){
  const g=data.diagram[state.q];
  return `<section class="card">
   <div class="head"><div><span class="eyebrow">01 / ${T('Top view','Vista superior')}</span>
   <h2>${T('Turn each cell in place','Gira cada celda en su sitio')}</h2></div>
   ${choose('q',[T('As supplied','Original'),T('Quarter-turn','Giro de 90°')],T('Orientation','Orientación'),'rotate')}</div>
   <div class="fig">${shapes(state.q)}</div>
   <div class="facts">
   ${fact('400 nm',T('Cell pitch','Paso entre celdas'))}
   ${fact(fmt(data.height,1)+' nm',T('TiO₂ height','Altura del TiO₂'))}
   ${fact(g.width+' nm',T('Minimum solid width','Anchura sólida mínima'))}
   ${fact(g.witness.nm+' nm',T('Closest gap · cell 8','Separación mínima · celda 8'),'focus')}</div>
   <p class="help">${T('The faint shapes are the next row. The red line marks the distance to the eighth cell’s copy. The contours are simplified for display. Calculations use the original 5 nm pixels.','Las formas tenues pertenecen a la siguiente fila. La marca roja mide la distancia hasta la réplica de la octava celda. Los contornos se simplificaron para esta vista. Los cálculos usan los píxeles originales de 5 nm.')}</p>
  </section>`;
}
function bar(v,cls){
  return `<span class="track"><span class="fill ${cls}" style="width:${100*v}%"></span><span class="val">${pct(v,1)}</span></span>`;
}
function plot(pair){
  return `<div>
   <div class="legend"><span><i class="mark start"></i>${T('As supplied','Original')}</span><span><i class="mark rot"></i>${T('Turned','Girada')}</span><span><i class="mark eq"></i>${T('Local model','Modelo local')}</span></div>
   ${activeWaves().map((wave,i)=>{
     const v=pair.map(r=>ev(r,i).value), delta=v[1]-v[0], local=ev(localModel(),i).value;
     return `<button type="button" class="wave" data-op="w" data-id="${i}" aria-pressed="${state.w===i}" aria-label="${wave} nm · ${pct(v[0])} → ${pct(v[1])} · ${T('local','local')} ${pct(local)}"><span class="wname"><i style="background:${tint(wave,i)}" class="swatch"></i>${wave} nm</span>
      <span class="bars">${bar(v[0],'start')}${bar(v[1],'rot')}<i class="local" style="left:${100*local}%"></i></span>
      <span class="delta ${delta>=0?'up':'down'}">${points(delta)}</span></button>`;
   }).join('')}
   <div class="range"><span>0%</span><span>50%</span><span>100%</span></div>
   <p class="help">${T('Choose a wavelength to inspect its energy balance. Changes are in percentage points (pp), turned minus supplied.','Elige una longitud de onda para ver el balance de energía. La diferencia se expresa en puntos porcentuales (pp), girada menos original.')}</p>
  </div>`;
}
function energy(pair){
  const i=state.w,v=ev(pair[state.q],i);
  const a=[v.power,v.throughput-v.power,1-v.throughput];
  const hues=[state.q?'#086f62':'#233f55','#8ea8aa','#ced7d5'];
  const labels=[T('Steered to order +1','Desviada al orden +1'),T('Other transmitted orders','Otros órdenes transmitidos'),T('Reflected','Reflejada')];
  const wave=activeWaves()[i],angle=Math.asin(wave/3200)*180/Math.PI;
  const model=localModel();
  return `<div class="split">
   <div class="mono">${wave} nm · ${state.q?T('Turned','Girada'):T('As supplied','Original')}</div>
   <div class="number">${pct(v.value)}</div>
   <div class="small">${state.unit?T('of transmitted power in order +1','de la potencia transmitida en el orden +1'):T('of incident power in order +1','de la potencia incidente en el orden +1')} · ${fmt(angle,1)}°</div>
   <div class="energy" aria-hidden="true">${a.map((y,j)=>`<span style="flex:${y};background:${hues[j]}"></span>`).join('')}</div>
   <div class="vlabel">${T('Share of incident power','Fracción de la potencia incidente')}</div>
   ${a.map((y,j)=>`<div class="pair"><span><i class="mark" style="background:${hues[j]}"></i>${labels[j]}</span><b>${pct(y)}</b></div>`).join('')}
   <div class="compare">${T('Local model, either orientation','Modelo local, ambas orientaciones')} <b>${pct(ev(model,i).value)}</b></div>
  </div>`;
}
function optics(){
  const pair=coupledPair(),last=data.pair.at(-1),delta=mean(last[1])-mean(last[0]);
  return `<section class="card">
   <div class="head"><div><span class="eyebrow">02 / ${T('Diffraction','Difracción')}</span>
   <h2>${T('Power in the target beam','Potencia en el haz objetivo')}</h2></div>
   ${choose('unit',[T('Of incoming light','De la luz incidente'),T('Of transmitted light','De la luz transmitida')],T('Denominator','Denominador'))}</div>
   <div class="toolbar"><div class="controls">
   ${select('p',[T('Unpolarized','Sin polarizar'),T('Right circular','Circular derecha'),T('Left circular','Circular izquierda')],T('Input','Entrada'))}
   ${select('m',data.pair.map(x=>String(x[0].terms)+' '+T('modes','modos')),T('Fourier resolution','Resolución de Fourier'))}
   </div>${data.band?choose('full',[T('3 anchors','3 referencias'),T('All 11 colors','11 colores')],T('Wavelengths','Longitudes de onda')):''}
   <span class="tag">${T('Simulation','Simulación')} · +1</span></div>
   <div class="grid${state.full?' allwaves':''}">${plot(pair)}${energy(pair)}</div>
   <div class="tip">${T('At the finest resolution with unpolarized input, the turn steers more blue and green power but less red. The three-color average changes by just ','Con la resolución más alta y luz sin polarizar, el giro desvía más potencia azul y verde, pero menos roja. La media de los tres colores cambia solo ')}<b>${points(delta)}</b>${T(' of incident power. That tradeoff matters when choosing a design for a specific color.',' de la potencia incidente. Ese equilibrio importa al elegir un diseño para un color concreto.')}</div>
   <p class="help">${T('A relative efficiency of 90% can still produce a dim beam if most of the incident light reflects. The energy split always uses incoming power.','Una eficiencia relativa del 90% puede dejar un haz débil si se refleja la mayor parte de la luz. El reparto de energía siempre se refiere a la potencia incidente.')}</p>
   ${spectrumNote()}${betweenColors()}${validation()}
  </section>`;
}
function spectrumNote(){
  if(!data.band)return '';
  const best=data.band.pairs.at(-1),delta=data.band.waves.map((w,i)=>unpol(best[1],i)-unpol(best[0],i));
  const avg=delta.reduce((x,y)=>x+y,0)/delta.length,lower=relMin(best[1])-relMin(best[0]);
  return `<p class="compare">${T('At 1,207 modes the unpolarized change in incident power sent to +1 is ','Con 1207 modos y luz sin polarizar, el cambio de potencia incidente desviada al orden +1 es de ')}<b>${points(delta[9])}</b> ${T('at 630 nm and ','a 630 nm y de ')}<b>${points(delta[10])}</b> ${T('at 650 nm.','a 650 nm.')}</p>
  <p class="help">${T('Over the eleven sampled colors the mean incident-power change is ','En los once colores simulados, la variación media de potencia incidente es de ')}${points(avg)}. ${T('The minimum relative efficiency over all 22 circular inputs changes by ','La eficiencia relativa mínima de las 22 entradas circulares cambia en ')}${points(lower)}. ${T('These samples alone cannot establish performance between them.','Estas muestras por sí solas no determinan el rendimiento entre ellas.')}</p>`;
}
function extraPoint(){
  const row=data.band.pairs[state.m][state.q],point=data.extra.pairs[state.m][state.q];
  const w=data.extra.waves[state.probe],i=Math.floor((w-450)/20),lo=450+i*20,hi=lo+20;
  const left=ev(row,i).value,right=ev(row,i+1).value,observed=ev(point,state.probe).value;
  const phase=(w-lo)/20,prediction=left+(right-left)*phase;
  return {w,lo,hi,left,right,phase,prediction,observed,delta:observed-prediction};
}
function betweenColors(){
  if(!data.extra)return '';
  const c=extraPoint(),values=[c.left,c.right,c.observed];
  const bottom=Math.max(0,Math.floor((Math.min(...values)-.012)*20)/20);
  const top=Math.min(1,Math.ceil((Math.max(...values)+.012)*20)/20);
  const y=v=>18+145*(top-v)/(top-bottom);
  const x=56+344*c.phase,cy=y(c.observed),py=y(c.prediction);
  const color=c.delta<0?'#ab452e':'#086f62';
  const ticks=[0,1,2,3].map(i=>bottom+i*(top-bottom)/3);
  const anchor=(x,v,w)=>`<circle cx="${x}" cy="${y(v)}" r="4" fill="#28495a"/>
    <text x="${x}" y="185" text-anchor="middle">${w}</text>`;
  const name=w=>Number.isInteger(w)?String(w):fmt(w,w===522.25522409?2:1);
  const orientation=state.q?T('Turned','Girada'):T('As supplied','Original');
  const label=T('Calculated power','Potencia calculada')+' '+pct(c.observed)+', '+T('linear estimate','estimación lineal')+' '+pct(c.prediction);
  return `<div class="extra">
   <div class="head"><div><span class="eyebrow">${T('Between samples','Entre muestras')}</span>
   <h3>${T('What a straight line misses','Lo que oculta una recta')}</h3></div>
   ${choose('probe',data.extra.waves.map(w=>name(w)+' nm'),T('Extra wavelength','Longitud adicional'),'probes')}</div>
   <p class="help">${orientation} · ${[T('Unpolarized','Sin polarizar'),T('Right circular','Circular derecha'),T('Left circular','Circular izquierda')][state.p]} · ${data.pair[state.m][0].terms} ${T('modes','modos')} · ${state.unit?T('relative to transmission','respecto a la luz transmitida'):T('relative to incoming power','respecto a la luz incidente')}</p>
   <div class="extra-grid">
   <svg class="interp" viewBox="0 0 442 200" role="img" aria-label="${label}">
   ${ticks.map(v=>`<path d="M56 ${y(v)} H400" stroke="#d3dddb"/><text x="44" y="${y(v)+4}" text-anchor="end">${pct(v,1)}</text>`).join('')}
   <path d="M56 ${y(c.left)} L400 ${y(c.right)}" fill="none" stroke="#738e9b" stroke-dasharray="6 4" stroke-width="2.1"/>
   ${anchor(56,c.left,c.lo)}${anchor(400,c.right,c.hi)}
   <path d="M${x} ${py} V${cy}" stroke="${color}" stroke-width="2.25"/>
   <circle cx="${x}" cy="${py}" r="5.2" fill="#fff" stroke="#617c89" stroke-width="2"/>
   <circle cx="${x}" cy="${cy}" r="5.7" fill="${color}" stroke="#fff" stroke-width="1.5"/>
   <text x="${x}" y="185" fill="${color}" font-weight="700" text-anchor="middle">${name(c.w)} nm</text>
   </svg>
   <div>
   <div class="pair"><span>${T('Linear estimate','Estimación lineal')}</span><b>${pct(c.prediction)}</b></div>
   <div class="pair"><span>${T('Calculated at ','Cálculo a ')}${name(c.w)} nm</span><b>${pct(c.observed)}</b></div>
   <div class="extra-value" style="color:${color}">${points(c.delta)}</div>
   <p class="small">${T('Calculated minus estimated at the selected wavelength. Both neighboring dots come from the eleven-color run.','Potencia calculada menos estimada en la longitud elegida. Los puntos vecinos proceden de las once muestras iniciales.')}</p>
   </div></div>
   <p class="help">${T('At 600 nm a simple midpoint catches a dip in the turned layout. Probing near diffraction cutoffs alone missed this feature. The samples do not certify a continuous spectrum.','A 600 nm, el punto medio revela una caída en la disposición girada. El muestreo junto a los umbrales de difracción pasó por alto este efecto. Las muestras no certifican un espectro continuo.')}</p>
  </div>`;
}
function stressNote(){
  if(!data.extra)return '';
  const rowNames=[T('10 nm shorter','10 nm menos de altura'),T('10 nm taller','10 nm más de altura'),T('5 nm erosion','Erosión de 5 nm'),T('5 nm dilation','Dilatación de 5 nm')];
  return `<h3>${T('Process sensitivity','Sensibilidad al proceso')}</h3>
   <p>${T('The nominal effect fails the stress test. Removing one edge pixel reverses the relative advantage. Adding one pixel reduces the two guards to 25 nm each. The corresponding 55 and 50 nm gaps fall outside the nominal 60 nm guarantee.','El efecto nominal no supera la prueba. Eliminar un píxel del borde invierte la ventaja relativa. Añadir uno reduce cada margen a 25 nm. Las separaciones resultantes de 55 y 50 nm quedan fuera de la garantía nominal de 60 nm.')}</p>
   ${table([T('Perturbation','Perturbación'),T('Red, absolute','Rojo, absoluta'),T('Worst relative','Mínima relativa')],data.extra.stress.map((v,i)=>[rowNames[i],points(v[0]),points(v[1])]))}
   <p class="small">${T('Turned minus supplied at 885 modes and three wavelengths. The edge changes use a four-neighbor pixel grid. These are digital perturbations with no measured manufacturing probability.','Girada menos original, con 885 modos y tres longitudes de onda. Se modifican los cuatro vecinos de cada píxel. Estas pruebas digitales no estiman probabilidades de fabricación.')}</p>`;
}
function validation(){
  const head=[T('Modes','Modos'),'450 nm','550 nm','650 nm',T('Worst relative','Mínima relativa')];
  const rows=data.pair.map(p=>[p[0].terms,...waves.map((w,i)=>points(unpol(p[1],i)-unpol(p[0],i))),points(relMin(p[1])-relMin(p[0]))]);
  const summary=data.summary,yee=data.yee;
  const local=data.official?
   T('The independent FMMAX run used '+data.official.terms+' modes per cell and 11 wavelengths at 20 nm intervals. It selected the supplied arrangement. Its worst relative result was '+pct(data.official.minimum[0],3)+' against the posted '+pct(data.official.reference,3)+'. Directly rotating all eight masks gave '+pct(data.official.minimum[1],3)+'.',
     'La réplica independiente con FMMAX usó '+data.official.terms+' modos por celda y 11 longitudes de onda a intervalos de 20 nm. Seleccionó la disposición original. Su peor resultado relativo fue del '+pct(data.official.minimum[0],3)+' frente al '+pct(data.official.reference,3)+' publicado. Al girar las ocho máscaras se obtuvo un '+pct(data.official.minimum[1],3)+'.'):
   T('The gold markers use a separate 197-mode periodic-cell approximation at three wavelengths. The online leaderboard evaluates 11 wavelengths with different numerical settings.','Las marcas doradas corresponden a una aproximación periódica independiente con 197 modos por celda y tres longitudes de onda. La clasificación en línea evalúa 11 longitudes de onda con otros parámetros numéricos.');
  let check=T('An initial 20 nm time-domain run failed the energy check. Its 5.32% imbalance disqualifies that result.','La simulación inicial en el dominio temporal con malla de 20 nm falló el control de energía. Su desequilibrio del 5,32% invalida ese resultado.');
  if(yee&&yee.passed&&!yee.mesh_sensitive){
    const y=yee.data[1];
    check+=' '+T('An exploratory follow-up with a longer, tapered measurement gave a 650 nm change of '+points(y.effect)+' on a 10 nm grid, with maximum energy imbalance '+pct(y.energy)+'. It tests the red contrast only.',
      'Un control exploratorio con una medición más larga y una ventana suavizada dio un cambio de '+points(y.effect)+' a 650 nm con malla de 10 nm y un desequilibrio energético máximo del '+pct(y.energy)+'. Este control solo valida el contraste rojo.');
  }
  return `<details id="validation"><summary>${T('How stable are the results?','¿Qué estabilidad tienen los resultados?')}</summary>
   <p>${T('The first three columns show the change in steered power for unpolarized input. The final column compares the lowest relative efficiency across both circular polarizations and all three colors. Each entry is turned minus supplied, in percentage points.','Las tres primeras columnas muestran el cambio en la potencia desviada para luz sin polarizar. La última compara la eficiencia relativa mínima entre las dos polarizaciones circulares y los tres colores. Las diferencias se expresan en puntos porcentuales, girada menos original.')}</p>
   ${table(head,rows)}
   <p>${local}</p>
   <p>${T('Normal incidence from fused silica into air. The array repeats every 3.2 µm along the deflection axis and 0.4 µm across it. Each coupled result uses lossless materials and a 5 nm binary mask, with SPECTRA-RCWA in complex double precision at 615 and 885 modes and complex single precision at 1,207.','Incidencia normal desde sílice fundida hacia el aire. La matriz se repite cada 3,2 µm en el eje de desviación y cada 0,4 µm en el transversal. El cálculo acoplado usa materiales sin pérdidas y una máscara binaria de 5 nm, con SPECTRA-RCWA en doble precisión compleja a 615 y 885 modos y en precisión simple compleja a 1207.')}</p>
   <p>${T('At 615 modes, changing precision shifted any channel by at most ','Con 615 modos, cambiar la precisión alteró cada canal como máximo ')}${fmt(summary.precision*100,4)} pp. ${T('Subdividing the same pixels to 2.5 nm changed the orientation contrast by at most ','Al subdividir los mismos píxeles a 2,5 nm, la diferencia entre orientaciones cambió como máximo ')}${fmt(summary.pixel*100,3)} pp.</p>
   <p>${check}</p>
   ${stressNote()}
   <p>${T('This is a selected numerical example. It does not show measured hardware performance, superiority at every wavelength or an improvement to the published leaderboard. The other development cases had less stable effects.','Este ejemplo numérico fue seleccionado. No demuestra el rendimiento de un dispositivo fabricado, superioridad en cada longitud de onda ni una mejora de la clasificación publicada. Los demás ejemplos iniciales mostraron efectos menos estables.')}</p>
  </details>`;
}
function audit(){
  const cells=data.high.map(r=>`<span class="cell ${r[8]?'warn':'neutral'}" title="${T('Layout','Diseño')} ${r[0]} · ${T('nominal','nominal')} ${r[1]} nm · ${T('ceiling','límite')} ${num(r[7])} nm">${String(r[0]).padStart(2,'0')}</span>`).join('');
  const headers=[T('Layout','Diseño'),T('Local','Local'),T('Stored','Original'),T('Best turn','Mejor giro'),T('Self bound','Cota propia'),T('Tied max','Máx. con empate'),T('Any turn','Cualquier giro')];
  return `<section class="card">
   <span class="eyebrow">03 / ${T('Spacing audit','Control de separaciones')}</span>
   <h2>${T('Can moving a shape fix the spacing?','¿Se recupera el espacio al mover una pieza?')}</h2>
   <p class="compare">${T('The eighth shape faces its own copy across a 400 nm period. Sliding the shape also moves that copy. Their separation stays fixed. The file asks for 120 nm spacing inside each cell. Between cells, the best possible gap is only 65 nm.','La octava pieza se enfrenta a su propia réplica, a 400 nm de paso. Al desplazar la pieza también se desplaza su réplica. La distancia entre ambas permanece fija. El archivo pide una separación local de 120 nm en cada celda. Entre celdas, el máximo alcanzable es de solo 65 nm.')}</p>
   <div class="facts">
   ${fact('12 / 14',T('Lose ≥10 nm when assembled','Pierden ≥10 nm al montarse'))}
   ${fact('11 / 14',T('Still short after a common turn','Siguen por debajo con el mejor giro'))}
   ${fact('9 / 14',T('Certified gap shortfall','Déficit geométrico demostrado'),'focus')}</div>
   <div class="auditline" aria-label="${T('High-feature layout numbers','Identificadores de los diseños')}">${cells}</div>
   <p class="help">${T('The default spacing target is 60 nm. Every gap meets it. Red marks designs whose larger local minimum would overstate attainable clearance by at least 10 nm, even after independent quarter-turns and translations. The subgroup includes all fourteen held masks with a local minimum of at least 70 nm.','El objetivo de separación predeterminado es de 60 nm. Todos los huecos lo cumplen. En rojo, el mínimo local sobreestima la separación alcanzable en al menos 10 nm, incluso con giros y traslaciones independientes. Se incluyen las catorce máscaras de control con un mínimo local de al menos 70 nm.')}</p>
   <details id="targets"><summary>${T('What if the process requires each file’s own spacing target?','¿Y si el proceso exige la separación indicada en cada archivo?')}</summary>
    <p>${T('Thirteen of the 33 held binary files ask for 80–120 nm locally. All thirteen meet their local target. Requiring that distance between distinct cells is a separate engineering choice. Only one supplied arrangement meets it. Moving and turning the shapes brings that count to four. Nine remain impossible even with independent quarter-turns. Eight fail because of their own periodic copies. Design 26 is limited by its neighbors.','Trece de los 33 diseños binarios de control piden entre 80 y 120 nm localmente. Los trece lo cumplen por separado. Exigir esa distancia entre celdas es una decisión adicional de diseño. Solo una disposición original la alcanza. Con traslaciones y giros se llega a cuatro. En las nueve restantes es imposible, incluso con giros de 90° independientes. En ocho lo impiden las propias réplicas periódicas. El diseño 26 está limitado por sus vecinos.')}</p>
    ${table([T('Layout','Diseño'),T('Target','Objetivo'),T('Local space','Hueco local'),T('Initial gap','Hueco inicial'),T('Tied max','Máx. con empate'),T('Any turn','Cualquier giro')],data.targets.map(r=>r.slice(0,6).map(num)))}
    <p class="help">${T('The target and isolated spacing are cell metrics. The last three columns use direct gaps between closed 5 nm pixels at fixed cell order, in nm. The two maxima allow integer shifts. Results concern the supplied index 0, which can differ from the optical selector. The last maximum permits any index.','El objetivo y el espacio local corresponden a celdas aisladas. Las tres últimas columnas miden la distancia directa entre píxeles cerrados de 5 nm, en nm y en el mismo orden. Ambos máximos admiten desplazamientos enteros. Los cálculos parten del índice 0 del archivo, que puede diferir del óptimo del modelo local. El último máximo admite cualquier índice.')}</p>
   </details>
   <details id="audit"><summary>${T('Inspect all fourteen layouts','Consultar los catorce diseños')}</summary>
    <p>${T('Dimensions in nm. Local, stored and best common turn use the smaller of the solid and void minima measured by imageruler. The last three columns use exact closed 5 nm pixels. The self-copy bound alone identifies eight shortfalls. The tied maximum allows translations and half-turns under a common orientation. The final column allows independent quarter-turns as well. Neighbors impose a ninth obstruction on design 26.','Dimensiones en nm. Las medidas local, original y con el mejor giro común usan el menor de los mínimos sólido y vacío de imageruler. Las tres últimas columnas usan píxeles cerrados de 5 nm. La réplica periódica basta para detectar ocho déficits. El máximo con empate admite desplazamientos y giros de 180° con una orientación común. La última columna admite también giros independientes de 90°. Los vecinos imponen un noveno límite en el diseño 26.')}</p>
    ${table(headers,data.high.map(r=>[r[0],r[1],r[2],r[3],num(r[4]),num(r[6]),num(r[7])]))}
    <p>${T('Of 42 designs, three were used for development. Six of the remaining 39 had fractional pixels and were excluded. The other 33 were distinct binary layouts by the same contributor. Their individual-cell minimum matched the public figure in every case. The ≥70 nm subgroup was specified before retrieving these masks.','De 42 diseños, tres se usaron en desarrollo. Se excluyeron seis de los 39 restantes por contener píxeles fraccionarios. Los otros 33 son máscaras binarias distintas del mismo autor. En todos los casos, el mínimo de las celdas individuales coincidió con el publicado. El subgrupo de ≥70 nm se definió antes de descargar estas máscaras.')}</p>
    <p>${T('The audit concerns the supplied shapes arranged in one repeated row, which can differ from the arrangement selected by the benchmark. The local metric addresses a different question. A placement algorithm did not improve the periodic minimum by ≥10 nm beyond switching or centering in any of the 33 masks. No etch or yield model was used.','La comprobación considera las piezas originales montadas en una fila repetida. La clasificación puede seleccionar otra disposición. La métrica local responde a otra pregunta. En ninguna de las 33 máscaras el algoritmo de colocación mejoró ≥10 nm el mínimo periódico frente a girar o centrar. No se modelaron el grabado ni el rendimiento de fabricación.')}</p>
   </details>
  </section>`;
}
function evidence(){
 const base='https://github.com/invrs-io/leaderboard/blob/ed27c5c872940658e637ef37b6554e01785bd04c/';
 const gym='https://github.com/invrs-io/gym/blob/e4f4f9c9ce9de287fbe54618c8e6cce7681bc87e/src/invrs_gym/challenges/library/challenge.py';
 return `<section class="card">
   <span class="eyebrow">04 / ${T('Evidence','Evidencia')}</span>
   <h2>${T('Why the local tie is exact','Por qué hay un empate en el modelo local')}</h2>
   <p class="compare">${T('At normal incidence, turning an isolated square cell 90° leaves the circular polarization it preserves unchanged and reverses the sign of the component it converts. Applying that same sign change to every cell preserves every squared Fourier amplitude in the local model. In an assembled grating, the neighboring shapes and the direction of their row both matter.','A incidencia normal, girar una celda cuadrada aislada 90° deja intacta la componente de polarización circular conservada e invierte el signo de la convertida. Al aplicar el mismo cambio a todas las celdas, se conservan los módulos al cuadrado de las amplitudes de Fourier del modelo local. En una red montada importan las piezas vecinas y la orientación de la fila.')}</p>
   <p class="help">${T('The benchmark intentionally groups equivalent local rotations. Coupling between elements is a known effect. The comparison here measures its consequences on one public design and checks spacing across a larger set.','La clasificación agrupa deliberadamente las rotaciones locales equivalentes. El acoplamiento entre piezas es un efecto conocido. Aquí se cuantifican sus consecuencias en un diseño público y se comprueba la separación en un conjunto mayor.')}</p>
   <div class="source">
   ${source(data.source,'Mask 24','Máscara 24')}
   ${source(base+'challenges/meta_atom_library/leaderboard.txt','Published metrics','Resultados publicados')}
   ${source(gym,'Local model','Modelo local')}
   ${source(base+'src/invrs_leaderboard/utils.py','Evaluation settings','Parámetros de evaluación')}
   ${source('https://www.nature.com/articles/s41467-023-38185-2','Chen et al. 2023','Chen et al. 2023')}
   ${source('https://github.com/hyoseokp/spectra-rcwa','SPECTRA-RCWA','SPECTRA-RCWA')}
   ${source('https://nanocomp.github.io/imageruler/readme.html','imageruler','imageruler')}
   </div>
   <details id="receipts"><summary>${T('Numerical record identifiers','Identificadores del cálculo')}</summary>
   <p>Git blob · <code>${data.source_blob}</code></p>
   <p>SHA-256 · ${T('Stored array','Matriz original')}<br><code>${data.pair[2][0].layout_sha256}</code></p>
   <p>SHA-256 · ${T('Quarter-turn','Giro de 90°')}<br><code>${data.pair[2][1].layout_sha256}</code></p>
   <p>${T('Array convention. 640 × 80 unsigned bytes, x then y, C order. Public source rows are numbered from zero.','Convención de las matrices. 640 × 80 bytes sin signo, x seguida de y, orden C. Los índices de la fuente pública empiezan en cero.')}</p>
   </details>
  </section>`;
}
function render(){
  const active=document.activeElement,keep=[...document.querySelectorAll('main details[open]')].map(e=>e.id);
  document.documentElement.lang=T('en','es');
  document.title=T('A quarter-turn changes the beam','Un cuarto de vuelta cambia el haz');
  document.getElementById('brand').textContent=T('Optics  /  Layout 24','Óptica  /  Diseño 24');
  document.querySelectorAll('[data-op="lang"]').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.id===state.lang)));
  document.getElementById('panel').innerHTML=`<section class="hero"><h1>${document.title}</h1><p>${T('Eight shapes, one unchanged local score. Simulate them together and the same turn sends more blue light into the target beam while sacrificing red.','Ocho piezas y una puntuación local idéntica. Al simularlas juntas, el mismo giro dirige más luz azul hacia el haz objetivo, pero desvía menos luz roja.')}</p></section>`+geometry()+optics()+audit()+evidence();
  document.getElementById('footer').textContent=T('Design by Martin F. Schubert, invrs-gym public leaderboard. Independent simulations and simplified diagrams. All numbers are computed offline.','Diseño de Martin F. Schubert en la clasificación pública de invrs-gym. Simulaciones independientes y esquemas simplificados. Todas las cifras están precalculadas.');
  for(const id of keep)document.getElementById(id).open=true;
  const sel=active?.dataset?.op?`[data-op="${active.dataset.op}"][data-id="${active.dataset.id}"]`:active?.dataset?.option?`[data-option="${active.dataset.option}"]`:'';
  if(sel)document.querySelector(sel)?.focus({preventScroll:true});
}
document.addEventListener('click',e=>{
  const b=e.target.closest('button[data-op]');
  if(b){
    const value=Number(b.dataset.id);
    if(b.dataset.op==='full'&&state.full!==value)state.w=value?state.w*5:Math.round(state.w/5);
    state[b.dataset.op]=value;render();
  }
});
document.addEventListener('change',e=>{
  const op=e.target.dataset.option;
  if(op){state[op]=Number(e.target.value);render();}
});
render();
