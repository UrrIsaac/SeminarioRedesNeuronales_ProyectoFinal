"""Dibuja en el navegador los cuadros de visualizaciones.py y las trazas de trazador.py."""

import json
from pathlib import Path

import streamlit as st

PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.26.4/full/"


def _js(obj):
    """JSON seguro para meter dentro de <script>."""
    return json.dumps(obj, ensure_ascii=False).replace("<", "\\u003c")


def _mostrar(html, alto):
    if hasattr(st, "iframe"):  # Streamlit 1.56 o posterior
        st.iframe(html, height=alto)
    else:
        import streamlit.components.v1 as components

        components.html(html, height=alto, scrolling=True)


BASE = """<!doctype html><meta charset="utf-8"><style>
body{font-family:system-ui,sans-serif;margin:0;padding:8px;background:#fff;color:#1c2430}
button{padding:6px 12px;margin-right:4px;cursor:pointer}
pre{background:#f3f5f8;padding:8px;overflow:auto;font-size:13px}
.on{background:#ffe08a;display:block}.fila{display:flex;gap:4px;flex-wrap:wrap;align-items:flex-end}
.c{min-width:30px;height:30px;border:1px solid #aab;text-align:center;line-height:30px;font-size:12px}
.comparando{background:#ffe08a}.activo{background:#8ec5ff}.intercambio{background:#ff9d8a}
.listo,.camino{background:#9be3a5}.pivote,.destino{background:#d7b3ff}.cola,.visitado{background:#dcebff}
.rango{background:#eef}.descartado{opacity:.3}.obstaculo{background:#445}.fuente{background:#ffb066}
svg text{font-size:13px;text-anchor:middle;dominant-baseline:middle}circle{fill:#fff;stroke:#445}
circle.activo{fill:#8ec5ff}circle.comparando{fill:#ffe08a}circle.listo,circle.camino{fill:#9be3a5}
circle.cola,circle.visitado{fill:#dcebff}line{stroke:#99a;stroke-width:2}
line.activo{stroke:#f08c00;stroke-width:4}line.camino{stroke:#2f9e44;stroke-width:4}
</style>
<div><button id="a">◀ Anterior</button><button id="s">Siguiente ▶</button><button id="p">Reproducir</button>
<span id="n"></span></div><input id="r" type="range" min="0" value="0" style="width:100%">
"""

CONTROLES = """
let i=0,T=null,total=1;const $=id=>document.getElementById(id);
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function ir(k){i=Math.max(0,Math.min(total-1,k));$('r').value=i;$('r').max=total-1;
 $('n').textContent=`Paso ${i+1} de ${total}`;dibujar(i)}
function parar(){clearInterval(T);T=null;$('p').textContent='Reproducir'}
$('a').onclick=()=>{parar();ir(i-1)};$('s').onclick=()=>{parar();ir(i+1)};
$('r').oninput=e=>{parar();ir(+e.target.value)};
$('p').onclick=()=>{if(T)return parar();if(i>=total-1)ir(0);$('p').textContent='Pausa';
 T=setInterval(()=>i<total-1?ir(i+1):parar(),900)};
"""

ANIMACION = """<p id="nota"></p><div id="e"></div><div id="x"></div><pre id="c"></pre>
<script>const D=__DATOS__;__CONTROLES__
function caja(t,cl,h){return `<div class="c ${cl||''}" ${h?`style="height:${h}px;line-height:${h}px"`:''}>${esc(t)}</div>`}
function dibujar(k){const f=D.frames[k],E=f.estados||{};let h='';$('nota').textContent=f.nota;
 if(f.escena==='arreglo'){const m=Math.max(...f.valores.map(Math.abs),1);
  h='<div class="fila">'+f.valores.map((v,j)=>'<div>'+caja(v,E[j],f.estilo==='barras'?30+120*v/m:0)+
  `<small>${j} ${esc(Object.keys(f.punteros).filter(p=>f.punteros[p]===j).join(','))}</small></div>`).join('')+'</div>'}
 else if(f.escena==='cuadricula'){const F=f.filas_etq,C=f.cols_etq;
  if(C)h+='<div class="fila">'+caja('')+C.map(x=>caja(x)).join('')+'</div>';
  h+=f.celdas.map((r,a)=>'<div class="fila">'+(F?caja(F[a]):'')+r.map((v,b)=>caja(v,E[a+','+b])).join('')+'</div>').join('')}
 else if(f.escena==='lista'){h='<div class="fila">'+f.items.map((v,j)=>caja(v,E[j])).join('')+'</div>'}
 else{let N,L,W=600,H=320;const EA=f.estados_aristas||{};
  if(f.escena==='grafo'){N=f.grafo.nodos.map(n=>({...n,txt:n.id}));const P=Object.fromEntries(N.map(n=>[n.id,n]));
   L=f.grafo.aristas.map(q=>({a:P[q.a],b:P[q.b],k:q.k,peso:q.peso,dir:f.grafo.dirigido}))}
  else{N=f.arbol.nodos.map(n=>({...n,x:30+n.x*55,y:30+n.y*55}));const P=Object.fromEntries(N.map(n=>[n.id,n]));
   L=N.filter(n=>n.p!==null).map(n=>({a:P[n.p],b:n,k:n.p+'>'+n.id}));
   W=Math.max(300,...N.map(n=>n.x+40));H=Math.max(...N.map(n=>n.y+40))}
  h=`<svg viewBox="0 0 ${W} ${H}" style="width:100%;max-height:340px">`+L.map(l=>{
   const dx=l.b.x-l.a.x,dy=l.b.y-l.a.y,d=Math.hypot(dx,dy)||1,x=l.b.x-dx/d*22,y=l.b.y-dy/d*22;
   return `<line class="${EA[l.k]||''}" x1="${l.a.x}" y1="${l.a.y}" x2="${l.b.x}" y2="${l.b.y}"/>`+
   (l.dir?`<circle cx="${x}" cy="${y}" r="4" style="fill:#445"/>`:'')+
   (l.peso!=null?`<text x="${l.a.x+dx*.4}" y="${l.a.y+dy*.4-8}">${l.peso}</text>`:'')}).join('')+
  N.map(n=>`<circle class="${E[n.id]||''}" cx="${n.x}" cy="${n.y}" r="${f.escena==='arbol'?24:18}"/>`+
   `<text x="${n.x}" y="${n.y}">${esc(n.txt)}</text>`+
   ((f.etiquetas||{})[n.id]!==undefined?`<text x="${n.x}" y="${n.y-27}" style="fill:#c2410c">${esc(f.etiquetas[n.id])}</text>`:'')).join('')+'</svg>'}
 $('e').innerHTML=h;
 $('x').innerHTML=(f.aux||[]).map(p=>`<p><b>${esc(p.nombre)}:</b> ${p.items.map((v,j)=>j===p.destacar?`<mark>${esc(v)}</mark>`:esc(v)).join(' | ')||'vacío'}</p>`).join('')+
  Object.entries(f.vars||{}).map(([a,b])=>`<code>${esc(a)} = ${esc(b)}</code> `).join('');
 $('c').innerHTML=D.pseudo.map((l,j)=>`<span class="${j===f.linea?'on':''}">${esc(l)||' '}</span>`).join('\\n')}
total=D.frames.length;ir(0);</script>"""

TRAZA = """<p id="nota">Cargando Python en tu navegador (la primera vez tarda)...</p>
<pre id="c"></pre><div id="v"></div><b>Salida</b><pre id="o"></pre>
<script>__CONTROLES__
const C=__CODIGO__,IN=__ENTRADA__,SRC=__TRAZADOR__,URL_PY=__PYODIDE__;let R={pasos:[]};
const W=`importScripts('${URL_PY}pyodide.js');onmessage=async e=>{try{const py=await loadPyodide({indexURL:'${URL_PY}'});
py.runPython(e.data.src);postMessage({listo:1});
postMessage({res:py.globals.get('trazar')(e.data.c,e.data.i)})}catch(x){postMessage({fallo:String(x)})}}`;
const w=new Worker(URL.createObjectURL(new Blob([W])));let reloj;
w.onmessage=e=>{const m=e.data;
 if(m.listo){reloj=setTimeout(()=>{w.terminate();$('nota').textContent='Se detuvo: tardó más de 10 s (¿ciclo infinito?).'},10000);return}
 clearTimeout(reloj);w.terminate();if(m.fallo){$('nota').textContent=m.fallo;return}
 R=JSON.parse(m.res);total=Math.max(1,R.pasos.length);ir(0)};
w.postMessage({src:SRC,c:C,i:IN});
function val(v){if(!v)return'';if(v.t==='none')return'None';if(v.t==='bool')return v.v?'True':'False';
 if(v.t==='str')return`"${v.v}"`;if(v.t==='ref')return'#'+v.id;
 if(v.t==='dict')return'{'+v.items.map(([k,x])=>val(k)+': '+val(x)).join(', ')+'} #'+v.id;
 if(v.t==='obj')return v.clase+'('+v.attrs.map(([k,x])=>k+'='+val(x)).join(', ')+') #'+v.id;
 if(v.items)return'['+v.items.map(val).join(', ')+(v.mas?', …':'')+`] ${v.t} #${v.id}`;return String(v.v)}
function dibujar(k){const p=R.pasos[k],E=R.error;
 $('c').innerHTML=C.split('\\n').map((l,j)=>`<span class="${p&&p.l===j+1?'on':''}">${j+1}  ${esc(l)}</span>`).join('\\n');
 $('nota').textContent=(E&&(!p||k===total-1)?`${E.tipo} en la línea ${E.linea}: ${E.msg}`:
  p?'Línea '+p.l+(p.k==='retorno'?' (retorna '+val(p.ret)+')':''):'')+(R.truncado?' (traza recortada)':'');
 $('v').innerHTML=p?p.pila.map(m=>`<p><b>${esc(m.f)}</b><br>${Object.entries(m.vars).map(([a,b])=>`<code>${esc(a)} = ${esc(val(b))}</code>`).join('<br>')}</p>`).join(''):'';
 $('o').textContent=p?R.salida.slice(0,p.s):R.salida}
</script>"""


def mostrar_animacion(datos, alto=750):
    cuerpo = ANIMACION.replace("__CONTROLES__", CONTROLES).replace("__DATOS__", _js(datos))
    _mostrar(BASE + cuerpo, alto)


def mostrar_traza(codigo, entrada="", alto=750):
    fuente = Path(__file__).with_name("trazador.py").read_text(encoding="utf-8")
    cuerpo = TRAZA.replace("__CONTROLES__", CONTROLES)
    for marca, valor in (("__TRAZADOR__", fuente), ("__PYODIDE__", PYODIDE),
                         ("__ENTRADA__", entrada), ("__CODIGO__", codigo)):
        cuerpo = cuerpo.replace(marca, _js(valor))
    _mostrar(BASE + cuerpo, alto)