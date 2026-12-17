(function(){
"use strict";
const D=window.DATA||[],META=window.META||{};
const PAL=["#0f766e","#f5a524","#3b6ea8","#c2410c","#7c5cbf","#2a9d8f","#b5465d","#6b7f2a","#64748b","#d4a017"];
const NODATA=/^(Sin (dato|clasificar)|s\/d)/;
const fmt=n=>Math.round(n).toLocaleString("es-MX"),pct=(a,b)=>b?(100*a/b).toFixed(1)+"%":"—";
const esc=s=>String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const cut=(s,n)=>s.length>n?s.slice(0,n-1)+"…":s;
const ST={};let cur=0,charts=[];
D.forEach((d,i)=>{ST[i]={f:{},tog:d.togd,by:d.dims[1].k,q:"",sort:"n",asc:false}});

/* ---------- tema ---------- */
function setTheme(t){
  if(t)document.documentElement.setAttribute("data-theme",t);else document.documentElement.removeAttribute("data-theme");
}
function isDark(){
  const t=document.documentElement.getAttribute("data-theme");
  return t?t==="dark":matchMedia("(prefers-color-scheme: dark)").matches;
}
try{const s=localStorage.getItem("theme");if(s)setTheme(s)}catch(e){}
document.getElementById("theme").onclick=()=>{
  const n=isDark()?"light":"dark";setTheme(n);
  try{localStorage.setItem("theme",n)}catch(e){}
  render();
};

/* ---------- datos ---------- */
function badOf(d){return new Set([...d.bad,...(d.badx||[])])}
function rowsOf(d,s){
  const bi=d.dims.findIndex(x=>x.k==d.badk),bad=badOf(d),nd=d.dims.length,out=[];
  d.rows.forEach(r=>{
    for(const k in s.f){const j=d.dims.findIndex(x=>x.k==k);if(s.f[k]!==""&&d.dims[j].v[r[j]]!==s.f[k])return}
    if(s.tog||!bad.has(d.dims[bi].v[r[bi]])){out.push(r);return}
    /* sin clasificar: se ocultan las interacciones, pero las ventas (matrícula única) se conservan */
    if(d.ventasTbl&&(r[nd+1]||0)>0){const c=r.slice();c[nd]=0;out.push(c)}
  });
  return out;
}
function vis(d,rows,k){const j=d.dims.findIndex(x=>x.k==k);return rows.filter(r=>!NODATA.test(d.dims[j].v[r[j]]))}
function vtaOf(d,r){
  return d.ventasTbl?r[d.dims.length+1]||0:0;
}
/* interacciones de origen: un grupo (mes·PC·medio·equipo·fecha·primer mensaje) cuenta una sola vez */
function gk(d,r){return d.grpk.map(k=>{const j=d.dims.findIndex(x=>x.k==k);return d.dims[j].v[r[j]]}).join("\x1f")}
function gSum(d,rows){const seen=new Set(),nd=d.dims.length;let s=0;rows.forEach(r=>{const k=gk(d,r);if(k in d.grp){if(!seen.has(k)){seen.add(k);s+=d.grp[k]}}else s+=(r[nd+2]||0)});return s}
function aggV(d,rows,k){
  const j=d.dims.findIndex(x=>x.k==k),m=new Map();
  rows.forEach(r=>{const v=d.dims[j].v[r[j]];m.set(v,(m.get(v)||0)+vtaOf(d,r))});
  return m;
}
function agg(d,rows,k){
  const j=d.dims.findIndex(x=>x.k==k),nd=d.dims.length,m=new Map();
  rows.forEach(r=>{const v=d.dims[j].v[r[j]],o=m.get(v)||{n:0,m:0};o.n+=r[nd];if(d.meas)o.m+=r[nd+1];m.set(v,o)});
  return m;
}

/* ---------- render ---------- */
function render(){
  const d=D[cur],s=ST[cur],nd=d.dims.length;
  document.querySelectorAll(".tab").forEach((b,i)=>{b.classList.toggle("on",i==cur);b.setAttribute("aria-selected",i==cur)});
  const rows=rowsOf(d,s),tot=rows.reduce((a,r)=>a+r[nd],0),mon=d.meas?rows.reduce((a,r)=>a+r[nd+1],0):0;
  const all=d.rows.reduce((a,r)=>a+r[nd],0);
  const bi=d.dims.findIndex(x=>x.k==d.badk),bad=badOf(d);
  const good=rows.filter(r=>!bad.has(d.dims[bi].v[r[bi]])).reduce((a,r)=>a+r[nd],0);

  let h=`<div class="lead"><h1>${esc(d.title)}</h1><p>${esc(d.sub)}</p></div><div class="bar">`;
  d.dims.forEach(x=>{h+=`<label>${esc(x.l)}<select data-k="${x.k}"><option value="">Todos</option>${[...x.v].sort((a,b)=>a.localeCompare(b,"es",{numeric:true})).map(v=>`<option ${s.f[x.k]===v?"selected":""} value="${esc(v)}">${esc(cut(v,60))}</option>`).join("")}</select></label>`});
  h+=`<label class="chk"><input type="checkbox" id="tog" ${s.tog?"checked":""}>&nbsp;${esc(d.tog)}</label><button class="rst" id="rst" type="button">Limpiar filtros</button></div>`;

  h+=`<div class="kpis"><div class="k"><b>${fmt(tot)}</b><span>${d.unit} (filtradas) · ${pct(tot,all)} del total</span></div>`;
  if(d.meas)h+=`<div class="k"><b>$${fmt(mon)}</b><span>Monto total (MXN)</span></div>`;
  if(!d.meas)h+=`<div class="k"><b>${pct(good,tot)}</b><span>Clasificadas como Hackathon (${fmt(good)})</span></div>`;
  else h+=`<div class="k"><b>${pct(good,tot)}</b><span>Con origen identificado (${fmt(good)})</span></div>`;
  if(d.ventasTbl){const V=rows.reduce((a,r)=>a+vtaOf(d,r),0),VT=d.rows.reduce((a,r)=>a+vtaOf(d,r),0);
    h+=`<div class="k"><b>${fmt(V)}</b><span>Ventas (matrícula única) · ${pct(V,VT)} del total</span></div>`}
  if(d.grp){const I=gSum(d,rows),IT=gSum(d,d.rows);
    h+=`<div class="k"><b>${fmt(I)}</b><span>Interacciones de origen de estas ventas · ${pct(I,IT)} del total</span></div>`}
  [d.dims[1],d.dims[2]].forEach(x=>{
    const m=agg(d,rows,x.k),top=[...m].filter(e=>!bad.has(e[0])&&!NODATA.test(e[0])&&!/^(No aplica|No encontrado)$/.test(e[0])).sort((a,b)=>b[1].n-a[1].n)[0];
    h+=`<div class="k"><b style="font-size:18px">${top?esc(cut(top[0],26)):"—"}</b><span>Principal · ${esc(x.l)}${top?" ("+pct(top[1].n,tot)+")":""}</span></div>`});
  h+=`</div><div class="grid"><div class="c wide"><h3>Evolución por mes <select id="by" aria-label="Desglosar por">${d.dims.filter(x=>x.k!="mes").map(x=>`<option value="${x.k}" ${s.by==x.k?"selected":""}>Desglosar por ${esc(x.l)}</option>`).join("")}</select></h3><div class="cv"><canvas id="c0"></canvas></div></div>`;
  d.charts.forEach((c,i)=>{const x=d.dims.find(z=>z.k==c[0]);h+=`<div class="c"><h3>${esc(x.l)}</h3><div class="cv"><canvas id="c${i+1}"></canvas></div></div>`});
  h+=`<div class="c wide"><h3>Resumen por mes</h3><div class="tw" id="mes"></div></div><div class="c wide"><h3>Conteo por medio (${d.unit})</h3><div class="tw" id="med"></div></div><div class="c wide"><h3>Detalle <input type="search" id="q" placeholder="Buscar…" aria-label="Buscar en el detalle" value="${esc(s.q)}"></h3><div class="tw" id="tw"></div></div></div>`;

  const main=document.getElementById("main");main.innerHTML=h;
  main.querySelectorAll("select[data-k]").forEach(e=>e.onchange=()=>{s.f[e.dataset.k]=e.value;render()});
  document.getElementById("tog").onchange=e=>{s.tog=e.target.checked;render()};
  document.getElementById("rst").onclick=()=>{s.f={};s.tog=d.togd;s.q="";render()};
  document.getElementById("by").onchange=e=>{s.by=e.target.value;render()};

  if(!window.Chart){document.querySelectorAll(".cv").forEach(e=>e.innerHTML='<p class="empty">No se pudo cargar la librería de gráficas. Revisa tu conexión.</p>')}
  else drawCharts(d,s,rows,tot,nd);

  const m=[...agg(d,rows,"medio")].sort((a,b)=>b[1].n-a[1].n),mx=Math.max(1,...m.map(e=>e[1].n));
  const V=aggV(d,rows,"medio"),vt=[...V.values()].reduce((a,b)=>a+b,0);
  const vh=d.ventasTbl?'<th style="text-align:right">ventas</th>':"",vc=k=>d.ventasTbl?`<td class="n"><b>${fmt(V.get(k)||0)}</b></td>`:"";
  document.getElementById("med").innerHTML=`<table><thead><tr><th>Medio</th><th style="text-align:right">${d.unit}</th><th>% filtrado</th>${vh}</tr></thead><tbody>${m.map(e=>`<tr><td>${esc(e[0])}</td><td class="n"><b>${fmt(e[1].n)}</b></td><td class="n">${pct(e[1].n,tot)}<span class="pb" style="width:${Math.round(80*e[1].n/mx)}px"></span></td>${vc(e[0])}</tr>`).join("")}<tr><td><b>Total</b></td><td class="n"><b>${fmt(tot)}</b></td><td class="n">100%</td>${d.ventasTbl?`<td class="n"><b>${fmt(vt)}</b></td>`:""}</tr></tbody></table>`;
  const MM=new Map();rows.forEach(r=>{const k=d.dims[0].v[r[0]];if(NODATA.test(k))return;const o=MM.get(k)||{n:0,v:0,m:0};o.n+=r[nd];o.v+=vtaOf(d,r);if(d.meas)o.m+=r[nd+1];MM.set(k,o)});
  const ML=[...MM].sort((a,b)=>a[0].localeCompare(b[0],"es"));
  const tn=ML.reduce((a,e)=>a+e[1].n,0),tv=ML.reduce((a,e)=>a+e[1].v,0),tm=ML.reduce((a,e)=>a+e[1].m,0);
  document.getElementById("mes").innerHTML=`<table><thead><tr><th>Mes</th><th style="text-align:right">${d.unit}</th>${d.ventasTbl?'<th style="text-align:right">Ventas (matrícula única)</th>':""}${d.meas?'<th style="text-align:right">Monto</th>':""}</tr></thead><tbody>${ML.map(([k,o])=>`<tr><td>${esc(k)}</td><td class="n"><b>${fmt(o.n)}</b></td>${d.ventasTbl?`<td class="n"><b>${fmt(o.v)}</b></td>`:""}${d.meas?`<td class="n">$${fmt(o.m)}</td>`:""}</tr>`).join("")}<tr><td><b>Total</b></td><td class="n"><b>${fmt(tn)}</b></td>${d.ventasTbl?`<td class="n"><b>${fmt(tv)}</b></td>`:""}${d.meas?`<td class="n"><b>$${fmt(tm)}</b></td>`:""}</tr></tbody></table>`+(d.ventasTbl?`<p class="note">Ventas = matrículas únicas de PAGOS HACKATHON con este PC de origen, contadas en el mes de la venta. Son las mismas que en la página Pagos.</p>`:"");
  table(d,s,rows,tot);
  document.getElementById("q").oninput=e=>{s.q=e.target.value;table(d,s,rows,tot)};
}

function drawCharts(d,s,rows,tot,nd){
  charts.forEach(c=>c.destroy());charts=[];
  const cs=getComputedStyle(document.documentElement),tx=cs.getPropertyValue("--tx").trim()||"#17212f",gr="rgba(128,128,128,.18)";
  Chart.defaults.color=tx;Chart.defaults.font.family='"Plus Jakarta Sans",system-ui,sans-serif';
  const rows2=vis(d,vis(d,rows,s.by),"mes"),j=d.dims.findIndex(x=>x.k==s.by);
  const tops=[...agg(d,rows2,s.by)].sort((a,b)=>b[1].n-a[1].n).map(e=>e[0]);
  const keep=tops.slice(0,8),meses=[...d.dims[0].v].filter(v=>!NODATA.test(v)).sort(),M={};
  rows2.forEach(r=>{let v=d.dims[j].v[r[j]];if(!keep.includes(v))v="Otros";const mm=d.dims[0].v[r[0]];(M[v]=M[v]||{})[mm]=(M[v][mm]||0)+r[nd]});
  const DS=Object.keys(M).map((v,i)=>({label:cut(v,50),data:meses.map(m=>M[v][m]||0),backgroundColor:PAL[i%10]}));
  if(d.ventasTbl){const VM={};rows.forEach(r=>{const mm=d.dims[0].v[r[0]];VM[mm]=(VM[mm]||0)+vtaOf(d,r)});
    DS.push({type:"line",label:"Ventas (matrícula única)",data:meses.map(m=>VM[m]||0),borderColor:"#c2410c",backgroundColor:"#c2410c",yAxisID:"y1",tension:.3,pointRadius:4,borderWidth:2})}
  charts.push(new Chart("c0",{type:"bar",data:{labels:meses,datasets:DS},
    options:{maintainAspectRatio:false,scales:{x:{stacked:true,grid:{display:false}},y:{stacked:true,grid:{color:gr}},y1:{display:!!d.ventasTbl,position:"right",beginAtZero:true,grid:{drawOnChartArea:false}}},plugins:{legend:{position:"bottom",labels:{boxWidth:10}}}}}));
  d.charts.forEach((c,i)=>{
    const m=[...agg(d,vis(d,rows,c[0]),c[0])].sort((a,b)=>b[1].n-a[1].n),lim=c[1]=="bar"?10:7,top=m.slice(0,lim),rest=m.slice(lim).reduce((a,e)=>a+e[1].n,0);
    if(rest)top.push(["Otros",{n:rest}]);const pie=c[1]=="doughnut";
    charts.push(new Chart("c"+(i+1),{type:c[1],data:{labels:top.map(e=>cut(e[0],pie?34:48)),datasets:[{data:top.map(e=>e[1].n),backgroundColor:pie?PAL:PAL[i%10],borderWidth:0,borderRadius:pie?0:4}]},
      options:{maintainAspectRatio:false,indexAxis:pie?"x":"y",plugins:{legend:{display:pie,position:"right",labels:{boxWidth:10}},tooltip:{callbacks:{title:it=>top[it[0].dataIndex][0],label:it=>fmt(it.raw)+" ("+pct(it.raw,tot)+")"}}},
        scales:pie?{}:{x:{grid:{color:gr}},y:{grid:{display:false}}}}}))});
}

function table(d,s,rows,tot){
  const nd=d.dims.length,ks=d.tbl,js=ks.map(k=>d.dims.findIndex(x=>x.k==k)),m=new Map();
  rows.forEach(r=>{const key=js.map(j=>r[j]).join("|"),o=m.get(key)||{v:js.map(j=>d.dims[j].v[r[j]]),n:0,m:0};o.n+=r[nd];o.vt=(o.vt||0)+vtaOf(d,r);o.i=(o.i||0)+(r[nd+2]||0);if(d.meas)o.m+=r[nd+1];m.set(key,o)});
  let L=[...m.values()];
  if(d.grp)L.forEach(o=>{const k=o.v.join("\x1f");if(k in d.grp)o.i=d.grp[k]});
  const q=s.q.toLowerCase();if(q)L=L.filter(o=>o.v.join(" ").toLowerCase().includes(q));
  const sk=s.sort;L.sort((a,b)=>(sk=="n"?a.n-b.n:sk=="m"?a.m-b.m:sk=="i"?(a.i||0)-(b.i||0):sk=="vt"?(a.vt||0)-(b.vt||0):String(a.v[+sk]).localeCompare(String(b.v[+sk]),"es",{numeric:true}))*(s.asc?1:-1));
  const mx=Math.max(1,...L.map(o=>o.n));
  let h=`<table><thead><tr>${ks.map((k,i)=>`<th data-s="${i}">${esc(d.dims[js[i]].l)}</th>`).join("")}${d.interCol?'<th data-s="i" style="text-align:right">Interacciones</th>':""}<th data-s="n" style="text-align:right">${d.unit}</th><th>% filtrado</th>${d.ventasTbl?'<th data-s="vt" style="text-align:right">ventas</th>':""}${d.meas?'<th data-s="m" style="text-align:right">Monto</th>':""}</tr></thead><tbody>`;
  L.slice(0,300).forEach(o=>{h+=`<tr>${o.v.map(v=>`<td>${esc(v)}</td>`).join("")}${d.interCol?`<td class="n">${o.i?fmt(o.i):"—"}</td>`:""}<td class="n">${fmt(o.n)}</td><td class="n">${pct(o.n,tot)}<span class="pb" style="width:${Math.round(50*o.n/mx)}px"></span></td>${d.ventasTbl?`<td class="n">${fmt(o.vt||0)}</td>`:""}${d.meas?`<td class="n">$${fmt(o.m)}</td>`:""}</tr>`});
  if(!L.length)h+=`<tr><td class="empty" colspan="9">Sin resultados. Quita algún filtro o cambia la búsqueda.</td></tr>`;
  document.getElementById("tw").innerHTML=h+`</tbody></table>`+(L.length>300?`<p class="note">Mostrando 300 de ${L.length} combinaciones; usa los filtros o la búsqueda.</p>`:"")+(d.interCol?`<p class="note">Interacciones: todas las filas del chat de origen con el mismo mes, equipo, medio, fecha y primer mensaje que la venta; son las mismas que muestran WhatsApp i6 o Calixta. Cada grupo se cuenta una vez. Si el grupo no tiene equipo, medio o primer mensaje, sólo cuentan las filas de chat de la matrícula de esa venta. “—” = venta sin chat de origen (llamada, presencial, etc.).</p>`:"");
  document.querySelectorAll("th[data-s]").forEach(t=>t.onclick=()=>{const v=t.dataset.s;s.asc=s.sort==v?!s.asc:false;s.sort=v;table(d,s,rows,tot)});
}

/* ---------- arranque ---------- */
(function init(){
  const t=document.getElementById("tabs");
  D.forEach((d,i)=>{const b=document.createElement("button");b.className="tab";b.type="button";b.setAttribute("role","tab");b.textContent=d.title;b.onclick=()=>{cur=i;render()};t.appendChild(b)});
  if(META.updated){const f=new Date(META.updated+"T12:00:00").toLocaleDateString("es-MX",{day:"numeric",month:"short",year:"numeric"});
    document.getElementById("stamp").textContent="Actualizado "+f+" · "+fmt(META.ventas)+" ventas"}
  render();
})();
})();
