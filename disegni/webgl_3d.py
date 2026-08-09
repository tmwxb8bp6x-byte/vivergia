"""Prototipo WebGL autocontenuto per la vista 3D FV sintetica.

Il renderer inline evita CDN e dati esterni: e' un prototipo visivo, non una
simulazione bancabile. La scena e' alimentata dal layout D4 e dal catalogo
prodotti; ombre e sole sono illustrative e restano da validare.
"""

from __future__ import annotations

import json
from datetime import datetime
from html import escape
from pathlib import Path
from typing import Any

from .modello_3d import _frame_scene, build_scene, render_frame_png


STATO = "BOZZA 3D DA VALIDARE - il software non firma"


def _layout_to_scene(layout: dict[str, Any], latitude: float, longitude: float) -> dict[str, Any]:
    scene = build_scene(layout, latitude, longitude)
    scene["status"] = STATO
    scene["engine"] = "WebGL inline · Three.js adapter-ready"
    scene["synthetic_data"] = True
    return scene


def _html(scene: dict[str, Any], frames: list[dict[str, Any]]) -> str:
    payload = json.dumps({"scene": scene, "frames": frames}, separators=(",", ":"), ensure_ascii=False)
    title = escape(STATO)
    return f'''<!doctype html>
<html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<style>
html,body{{margin:0;width:100%;height:100%;overflow:hidden;background:#09131a;color:#e9f3f5;font:13px system-ui,sans-serif}}
#view{{width:100%;height:100%;display:block;touch-action:none}}
#toolbar{{position:fixed;top:12px;left:12px;right:12px;z-index:2;display:flex;gap:9px;align-items:center;flex-wrap:wrap;padding:10px 12px;background:rgba(8,20,28,.88);border:1px solid #42616d;border-radius:6px}}
label{{display:flex;gap:5px;align-items:center}}input{{accent-color:#4dc4ed}}button,select{{background:#15303c;color:#e9f3f5;border:1px solid #5b7e8c;border-radius:4px;padding:6px 9px}}#status{{margin-left:auto;color:#b9d2d8;font-size:12px}}
#legend{{position:fixed;bottom:14px;left:14px;max-width:560px;line-height:1.45;color:#c9dce0;text-shadow:0 1px 2px #000}}
</style></head><body>
<div id="toolbar" data-q100-generator="disegni.webgl_3d._html"><strong>VIVERGIA · 3D FV</strong><label>Mese <input id="month" type="range" min="1" max="12" value="6"><output id="monthOut">6</output></label><label>Ora <input id="hour" type="range" min="6" max="20" step="0.25" value="12"><output id="hourOut">12:00</output></label><button id="shadow">Ombre: ON</button><button id="walk">Modalita camminata</button><button id="reset">Reset vista</button><span id="status">{escape(STATO)} · dati sintetici M5</span></div>
<canvas id="view" data-q100-type="canvas-scene"></canvas><div id="legend"></div>
<script>
const DATA={payload};
const canvas=document.getElementById('view'), gl=canvas.getContext('webgl',{{antialias:true,alpha:false}});
if(!gl){{document.getElementById('status').textContent='WebGL non disponibile';throw new Error('WebGL non disponibile')}}
const scene=DATA.scene; let az=-0.72, el=0.68, distance=34, panX=0, panY=0, shadows=true, walking=false, drag=null;
const vs=`attribute vec3 p;attribute vec3 c;uniform mat4 mvp;varying vec3 color;void main(){{gl_Position=mvp*vec4(p,1.0);color=c;}}`;
const fs=`precision mediump float;varying vec3 color;void main(){{gl_FragColor=vec4(color,1.0);}}`;
function shader(type,src){{const s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));return s}}
const program=gl.createProgram();gl.attachShader(program,shader(gl.VERTEX_SHADER,vs));gl.attachShader(program,shader(gl.FRAGMENT_SHADER,fs));gl.linkProgram(program);gl.useProgram(program);
const pos=gl.getAttribLocation(program,'p'), col=gl.getAttribLocation(program,'c'), mvpLoc=gl.getUniformLocation(program,'mvp');
function matMul(a,b){{const o=new Array(16).fill(0);for(let r=0;r<4;r++)for(let c=0;c<4;c++)for(let k=0;k<4;k++)o[r*4+c]+=a[r*4+k]*b[k*4+c];return o}}
function perspective(fov,aspect,n,f){{const q=1/Math.tan(fov/2),nf=1/(n-f);return[q/aspect,0,0,0,0,q,0,0,0,0,(f+n)*nf,-1,0,0,2*f*n*nf,0]}}
function look(eye,target){{let z=norm(sub(eye,target)),x=norm(cross([0,1,0],z)),y=cross(z,x);return[x[0],y[0],z[0],0,x[1],y[1],z[1],0,x[2],y[2],z[2],0,-dot(x,eye),-dot(y,eye),-dot(z,eye),1]}}
const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]),norm=a=>{{const n=Math.hypot(...a)||1;return a.map(x=>x/n)}};
function quad(a,b,c,d,color){{return {{v:[...a,...b,...c,...a,...c,...d],c:[...color,...color,...color,...color,...color,...color]}}}}
function box(x,y,z,w,d,h,color){{return [quad([x,y,z],[x+w,y,z],[x+w,y+d,z],[x,y+d,z],color),quad([x,y,z+h],[x+w,y,z+h],[x+w,y+d,z+h],[x,y+d,z+h],color),quad([x,y,z],[x+w,y,z],[x+w,y,z+h],[x,y,z+h],color),quad([x+w,y,z],[x+w,y+d,z],[x+w,y+d,z+h],[x+w,y,z+h],color),quad([x+w,y+d,z],[x,y+d,z],[x,y+d,z+h],[x+w,y+d,z+h],color),quad([x,y+d,z],[x,y,z],[x,y,z+h],[x,y+d,z+h],color)].flat()}}
function basis(){{const r=scene.roof.azimuth_degrees*Math.PI/180,p=scene.roof.pitch_degrees*Math.PI/180;return{{a:[Math.cos(r),-Math.sin(r),0],s:[Math.sin(r)*Math.cos(p),Math.cos(r)*Math.cos(p),Math.sin(p)]}}}}
function local(x,y,z){{const b=basis();return[b.a[0]*x+b.s[0]*y,b.a[1]*x+b.s[1]*y,z]}}
function roofPoint(x,y){{const b=basis();return[b.a[0]*x+b.s[0]*y,b.a[1]*x+b.s[1]*y,scene.roof.base_z_m+b.s[2]*y]}}
function solar(month,hour){{const start=new Date(2026,month-1,21,hour,0,0);const f=DATA.frames.find(f=>f.date.slice(5,7)==String(month).padStart(2,'0')&&Math.abs(f.hour-hour)<.01)||DATA.frames[0];return f}}
function draw(){{const month=+document.getElementById('month').value,hour=+document.getElementById('hour').value,F=solar(month,hour),R=scene.roof,w=R.width_m,l=R.length_m,h=scene.building.height_m;document.getElementById('monthOut').value=month;document.getElementById('hourOut').value=String(hour).padStart(2,'0')+':'+String(Math.round((hour%1)*60)).padStart(2,'0');document.getElementById('legend').textContent=`Sole 21/${{String(month).padStart(2,'0')}} · azimut ${{F.sun.azimuth_degrees.toFixed(1)}}° · elevazione ${{F.sun.elevation_degrees.toFixed(1)}}° · ombra edificio ${{F.shadow_length_m.toFixed(1)}} m · falda ${{R.pitch_degrees}}° / ${{R.azimuth_degrees}}° · moduli ${{scene.modules.length}}`;
 const aspect=innerWidth/innerHeight, eye=[Math.cos(az)*Math.cos(el)*distance+panX,Math.sin(az)*Math.cos(el)*distance+panY,Math.sin(el)*distance+8], view=look(eye,[panX,panY,scene.roof.base_z_m/2]), proj=perspective(1.0,aspect,.1,300), mvp=matMul(proj,view);gl.uniformMatrix4fv(mvpLoc,false,new Float32Array(mvp));gl.clearColor(.035,.075,.1,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.enable(gl.DEPTH_TEST);
 let parts=[];parts.push(...box(-8,-8,0,w+16,l+16,.12,[.12,.32,.22]));parts.push(...box(0,0,0,w,l,h,[.48,.30,.20]));parts.push(quad(roofPoint(0,0),roofPoint(w,0),roofPoint(w,l),roofPoint(0,l),[.30,.39,.43]));
 if(shadows&&F.sun.visible){{const sv=F.sun_vector, len=scene.building.height_m/Math.max(.08,sv[2]),dx=-sv[0]*len,dy=-sv[1]*len;parts.push(quad(local(dx,dy,.03),local(w+dx,dy,.03),local(w+dx,l+dy,.03),local(dx,l+dy,.03),[.04,.08,.09]))}}
 const b=basis();scene.modules.forEach(m=>{{const c=m.center,hw=m.width_m/2,hl=m.length_m/2;const corners=[[c[0]-b.a[0]*hw-b.s[0]*hl,c[1]-b.a[1]*hw-b.s[1]*hl,c[2]],[c[0]+b.a[0]*hw-b.s[0]*hl,c[1]+b.a[1]*hw-b.s[1]*hl,c[2]],[c[0]+b.a[0]*hw+b.s[0]*hl,c[1]+b.a[1]*hw+b.s[1]*hl,c[2]],[c[0]-b.a[0]*hw+b.s[0]*hl,c[1]-b.a[1]*hw+b.s[1]*hl,c[2]]];parts.push(quad(...corners,[.06,.47,.70]))}});
 let vertices=[],colors=[];parts.forEach(q=>{{vertices.push(...q.v);colors.push(...q.c)}});const vb=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,vb);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(vertices),gl.STATIC_DRAW);gl.enableVertexAttribArray(pos);gl.vertexAttribPointer(pos,3,gl.FLOAT,false,0,0);const cb=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,cb);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(colors),gl.STATIC_DRAW);gl.enableVertexAttribArray(col);gl.vertexAttribPointer(col,3,gl.FLOAT,false,0,0);gl.drawArrays(gl.TRIANGLES,0,vertices.length/3);}}
document.getElementById('month').oninput=draw;document.getElementById('hour').oninput=draw;document.getElementById('shadow').onclick=()=>{{shadows=!shadows;document.getElementById('shadow').textContent='Ombre: '+(shadows?'ON':'OFF');draw()}};document.getElementById('walk').onclick=()=>{{walking=!walking;document.getElementById('walk').textContent=walking?'Modalita orbit':'Modalita camminata';el=walking?.22:.68;distance=walking?16:34;draw()}};document.getElementById('reset').onclick=()=>{{az=-.72;el=.68;distance=34;panX=panY=0;draw()}};
canvas.onpointerdown=e=>drag=[e.clientX,e.clientY];canvas.onpointerup=()=>drag=null;canvas.onpointermove=e=>{{if(!drag)return;az+=(e.clientX-drag[0])*.008;el=Math.max(.12,Math.min(1.35,el+(e.clientY-drag[1])*.008));drag=[e.clientX,e.clientY];draw()}};canvas.onwheel=e=>{{distance=Math.max(8,Math.min(100,distance+e.deltaY*.04));draw()}};addEventListener('resize',()=>{{canvas.width=innerWidth*devicePixelRatio;canvas.height=innerHeight*devicePixelRatio;gl.viewport(0,0,canvas.width,canvas.height);draw()}});canvas.width=innerWidth*devicePixelRatio;canvas.height=innerHeight*devicePixelRatio;gl.viewport(0,0,canvas.width,canvas.height);draw();
</script></body></html>'''


def build_webgl_demo(layout: dict[str, Any], output_dir: str | Path, latitude: float, longitude: float) -> dict[str, Any]:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    scene = _layout_to_scene(layout, latitude, longitude)
    # Tutto il percorso annuale e' incorporato nell'HTML: lo slider non fa
    # richieste di rete e puo' muoversi a quarti d'ora tra le 06:00 e le 20:00.
    frames = []
    for month in range(1, 13):
        date_text = f"2026-{month:02d}-21"
        for step in range(57):
            frames.append(_frame_scene(scene, date_text, 6 + step * 0.25, 2.0))
    html_path = out / "modello-3d.html"
    html_path.write_text(_html(scene, frames), encoding="utf-8")
    pngs = []
    frame_samples = [next(frame for frame in frames if frame["date"] == date_text and frame["hour"] == hour) for date_text in ("2026-06-21", "2026-12-21") for hour in (9, 12, 15)]
    for frame in frame_samples[::2]:
        path = out / f"frame-{frame['date']}-{int(frame['hour']):02d}.png"
        render_frame_png(scene, frame, path)
        pngs.append(str(path))
    (out / "scene.json").write_text(json.dumps({"scene": scene, "frames": frames}, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"html": str(html_path), "png": pngs, "scene": scene, "frames": frames, "status": STATO}
