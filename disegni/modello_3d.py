"""D7: modello 3D visivo del tetto, con sole e ombre illustrative.

Il risultato e' volutamente visuale: non calcola ombra per cella ne' produzione
certificata. Pitch, azimut e ostacoli arrivano dai geodati e restano marcati VER.
"""
from __future__ import annotations

import json
import math
from datetime import datetime
from html import escape
from pathlib import Path
from typing import Any


STATO = "bozza DA VALIDARE - 3D visivo, non simulazione bancabile"


def solar_position_noaa(latitude: float, longitude: float, when: datetime, tz_offset: float = 1.0) -> dict[str, float]:
    """Restituisce elevazione e azimut solari con l'algoritmo NOAA."""
    day = when.timetuple().tm_yday
    hour = when.hour + when.minute / 60 + when.second / 3600
    gamma = 2 * math.pi / 365 * (day - 1 + (hour - 12) / 24)
    eqtime = 229.18 * (0.000075 + 0.001868 * math.cos(gamma) - 0.032077 * math.sin(gamma) - 0.014615 * math.cos(2 * gamma) - 0.040849 * math.sin(2 * gamma))
    decl = 0.006918 - 0.399912 * math.cos(gamma) + 0.070257 * math.sin(gamma) - 0.006758 * math.cos(2 * gamma) + 0.000907 * math.sin(2 * gamma) - 0.002697 * math.cos(3 * gamma) + 0.00148 * math.sin(3 * gamma)
    solar_minutes = hour * 60 + eqtime + 4 * longitude - 60 * tz_offset
    true_solar = (solar_minutes % 1440) / 4 - 180
    ha = math.radians(true_solar)
    lat = math.radians(latitude)
    zenith = math.acos(max(-1, min(1, math.sin(lat) * math.sin(decl) + math.cos(lat) * math.cos(decl) * math.cos(ha))))
    elevation = 90 - math.degrees(zenith)
    azimuth = (math.degrees(math.atan2(math.sin(ha), math.cos(ha) * math.sin(lat) - math.tan(decl) * math.cos(lat))) + 180) % 360
    return {"elevation_degrees": round(elevation, 3), "azimuth_degrees": round(azimuth, 3), "visible": elevation > 0}


def _sun_vector(azimuth: float, elevation: float) -> list[float]:
    alt = math.radians(elevation)
    az = math.radians(azimuth)
    return [math.cos(alt) * math.sin(az), math.cos(alt) * math.cos(az), math.sin(alt)]


def _roof_basis(pitch: float, azimuth: float) -> tuple[list[float], list[float]]:
    direction = math.radians(azimuth)
    slope = [math.sin(direction), math.cos(direction), math.tan(math.radians(pitch))]
    length = math.sqrt(sum(value * value for value in slope))
    slope = [value / length for value in slope]
    across = [math.cos(direction), -math.sin(direction), 0.0]
    return across, slope


def build_scene(layout: dict[str, Any], latitude: float, longitude: float, pitch_default: float = 30.0, azimuth_default: float = 180.0) -> dict[str, Any]:
    """Converte il layout D4 in una scena serializzabile per HTML e PNG."""
    segment = layout["segments"][0]
    pitch = float(segment.get("pitch_degrees") if segment.get("pitch_degrees") is not None else pitch_default)
    azimuth = float(segment.get("azimuth_degrees") if segment.get("azimuth_degrees") is not None else azimuth_default)
    across, slope = _roof_basis(pitch, azimuth)
    modules = []
    for module in segment.get("modules", []):
        x = float(module["x_m"]) + float(module["width_m"]) / 2
        y = float(module["y_m"]) + float(module["length_m"]) / 2
        width = float(module["width_m"])
        length = float(module["length_m"])
        center = [across[i] * x + slope[i] * y for i in range(3)]
        modules.append({"id": module["id"], "center": [round(v, 4) for v in center], "width_m": width, "length_m": length})
    return {
        "status": STATO,
        "source": layout.get("source", "D4"),
        "source_status": "VER",
        "latitude": latitude,
        "longitude": longitude,
        "roof": {"width_m": segment["roof_width_m"], "length_m": segment["roof_length_m"], "pitch_degrees": pitch, "azimuth_degrees": azimuth, "status": "VER"},
        "modules": modules,
        "obstacles": segment.get("obstacles", []),
        "shadow_map": {"mode": "illustrative", "self_shading": True, "obstacle_shadows": bool(segment.get("obstacles")), "status": "VER da validare"},
        "notes": ["Pitch, azimut e ostacoli: VER dai geodati/DSM e perito.", "Ombre illustrative: non simulazione bancabile."]
    }


def _frame_scene(scene: dict[str, Any], date_text: str, hour: int, tz_offset: float = 1.0) -> dict[str, Any]:
    when = datetime.fromisoformat(f"{date_text}T{hour:02d}:00:00")
    sun = solar_position_noaa(scene["latitude"], scene["longitude"], when, tz_offset)
    return {"date": date_text, "hour": hour, "sun": sun, "sun_vector": _sun_vector(sun["azimuth_degrees"], sun["elevation_degrees"]) if sun["visible"] else [0, 0, 0]}


def _js_scene(scene: dict[str, Any], frames: list[dict[str, Any]]) -> str:
    return json.dumps({"scene": scene, "frames": frames}, separators=(",", ":"))


def scene_to_html(scene: dict[str, Any], frames: list[dict[str, Any]]) -> str:
    data = _js_scene(scene, frames)
    title = escape(f"D7 · 3D visivo · {STATO}")
    return f'''<!doctype html>
<html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<style>html,body{{margin:0;height:100%;background:#101820;color:#eaf2f4;font-family:Arial,sans-serif;overflow:hidden}}#bar{{position:fixed;z-index:2;left:16px;right:16px;top:12px;display:flex;gap:8px;align-items:center;flex-wrap:wrap}}button,select{{background:#20343e;color:#eaf2f4;border:1px solid #60808b;padding:7px 10px;border-radius:4px}}#note{{font-size:12px;color:#cbd9dd;margin-left:auto}}canvas{{display:block;width:100%;height:100%}}</style></head>
<body><div id="bar"><strong>D7 · 3D FV</strong><select id="frame"></select><button id="shadow">Ombre: ON</button><button id="reset">Reset vista</button><span id="note">{escape(STATO)} · pitch/azimut/ostacoli: VER</span></div><canvas id="view"></canvas>
<script>
const DATA={data}; const canvas=document.getElementById('view'), ctx=canvas.getContext('2d'); let frame=0, yaw=-0.65, pitch=-0.52, zoom=1, shadows=true, drag=null;
const deg=x=>x*Math.PI/180;
function resize(){{canvas.width=innerWidth*devicePixelRatio;canvas.height=innerHeight*devicePixelRatio;ctx.setTransform(devicePixelRatio,0,0,devicePixelRatio,0,0);draw()}} addEventListener('resize',resize);
function basis(){{const r=deg(DATA.scene.roof.azimuth_degrees), p=deg(DATA.scene.roof.pitch_degrees);const across=[Math.cos(r),-Math.sin(r),0], slope=[Math.sin(r)*Math.cos(p),Math.cos(r)*Math.cos(p),Math.sin(p)];return [across,slope]}}
function rotate(v){{let [x,y,z]=v,cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch);let a=x*cy-z*sy,b=x*sy+z*cy;return [a,b*cp-y*sp,b*sp+y*cp]}}
function project(v){{const s=Math.min(innerWidth,innerHeight)*.034*zoom, r=rotate(v);return [innerWidth/2+r[0]*s,innerHeight*.57-r[1]*s-r[2]*s]}}
function roofPoint(x,y){{const [a,s]=basis();return [a[0]*x+s[0]*y,a[1]*x+s[1]*y,a[2]*y]}}
function poly(points,fill,stroke){{ctx.beginPath();points.forEach((p,i)=>i?ctx.lineTo(p[0],p[1]):ctx.moveTo(p[0],p[1]));ctx.closePath();ctx.fillStyle=fill;ctx.fill();ctx.strokeStyle=stroke||fill;ctx.stroke()}}
function draw(){{ctx.clearRect(0,0,innerWidth,innerHeight);ctx.fillStyle='#182a32';ctx.fillRect(0,0,innerWidth,innerHeight);const R=DATA.scene.roof,w=R.width_m,l=R.length_m;const roof=[project(roofPoint(0,0)),project(roofPoint(w,0)),project(roofPoint(w,l)),project(roofPoint(0,l))];poly(roof,'#687b82','#b7cbd0');
 const F=DATA.frames[frame], sv=F.sun_vector; DATA.scene.modules.forEach((m,i)=>{{const c=m.center,hw=m.width_m/2,hl=m.length_m/2;const [a,s]=basis();const corners=[[-hw,-hl],[hw,-hl],[hw,hl],[-hw,hl]].map(([x,y])=>project([c[0]+a[0]*x+s[0]*y,c[1]+a[1]*x+s[1]*y,c[2]+a[2]*x+s[2]*y])); if(shadows&&F.sun.visible){{const lift=Math.max(.8,2.8/(Math.max(.18,sv[2])));poly(corners.map(p=>[p[0]+sv[0]*lift*8,p[1]-sv[1]*lift*8]),'rgba(20,28,32,.28)','rgba(20,28,32,.1)')}}poly(corners,'#2c91c5','#d5f1fa')}});
 ctx.fillStyle='#eaf2f4';ctx.font='14px Arial';ctx.fillText(`Sole ${{F.date}} ore ${{String(F.hour).padStart(2,'0')}}:00 · azimut ${{F.sun.azimuth_degrees.toFixed(1)}}° · elevazione ${{F.sun.elevation_degrees.toFixed(1)}}°`,18,innerHeight-42);ctx.fillStyle='#bed0d4';ctx.font='12px Arial';ctx.fillText(`${{R.width_m}} × ${{R.length_m}} m · falda ${{R.pitch_degrees}}° · orientamento ${{R.azimuth_degrees}}° · moduli ${{DATA.scene.modules.length}}`,18,innerHeight-22)}}
DATA.frames.forEach((f,i)=>{{const o=document.createElement('option');o.value=i;o.textContent=`${{f.date}} · ${{f.hour}}:00`;document.getElementById('frame').appendChild(o)}});document.getElementById('frame').onchange=e=>{{frame=+e.target.value;draw()}};document.getElementById('shadow').onclick=()=>{{shadows=!shadows;document.getElementById('shadow').textContent=`Ombre: ${{shadows?'ON':'OFF'}}`;draw()}};document.getElementById('reset').onclick=()=>{{yaw=-.65;pitch=-.52;zoom=1;draw()}};canvas.onpointerdown=e=>drag=[e.clientX,e.clientY];canvas.onpointerup=()=>drag=null;canvas.onpointermove=e=>{{if(!drag)return;yaw+=(e.clientX-drag[0])*.01;pitch+=(e.clientY-drag[1])*.01;drag=[e.clientX,e.clientY];draw()}};canvas.onwheel=e=>{{zoom=Math.max(.55,Math.min(2.4,zoom-e.deltaY*.001));draw()}};resize();
</script></body></html>'''


def render_frame_png(scene: dict[str, Any], frame: dict[str, Any], path: str | Path, size: tuple[int, int] = (1400, 900)) -> None:
    """Render statico 3D illustrativo con la stessa proiezione della scena."""
    from PIL import Image, ImageDraw
    image = Image.new("RGB", size, "#182a32")
    draw = ImageDraw.Draw(image)
    width, height = size
    roof = scene["roof"]
    scale = min(width / max(roof["width_m"], 1) * .42, height / max(roof["length_m"], 1) * .42)
    ox, oy = width * .5, height * .55
    yaw, cam_pitch = -.65, -.52
    across, slope = _roof_basis(roof["pitch_degrees"], roof["azimuth_degrees"])
    def proj(v: list[float]) -> tuple[float, float]:
        x, y, z = v; cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(cam_pitch), math.sin(cam_pitch)
        a, b = x * cy - z * sy, x * sy + z * cy
        return (ox + a * scale, oy - (b * cp - y * sp) * scale - (b * sp + y * cp) * scale)
    def point(x: float, y: float, z: float | None = None) -> list[float]:
        return [across[i] * x + slope[i] * y for i in range(3)] if z is None else [across[0] * x + slope[0] * y, across[1] * x + slope[1] * y, z]
    poly = [proj(point(0, 0)), proj(point(roof["width_m"], 0)), proj(point(roof["width_m"], roof["length_m"])), proj(point(0, roof["length_m"]))]
    draw.polygon(poly, fill="#687b82", outline="#b7cbd0")
    sun = frame["sun_vector"]
    for module in scene["modules"]:
        c = module["center"]; hw, hl = module["width_m"] / 2, module["length_m"] / 2
        corners = [proj([c[0] + across[0] * x + slope[0] * y, c[1] + across[1] * x + slope[1] * y, c[2] + across[2] * x + slope[2] * y]) for x, y in [(-hw, -hl), (hw, -hl), (hw, hl), (-hw, hl)]]
        if frame["sun"]["visible"]:
            shadow = [(x + sun[0] * 7, y - sun[1] * 7) for x, y in corners]
            draw.polygon(shadow, fill="#33444a")
        draw.polygon(corners, fill="#2c91c5", outline="#d5f1fa")
    draw.text((20, 20), STATO, fill="#eaf2f4")
    draw.text((20, height - 42), f"Sole {frame['date']} ore {frame['hour']:02d}:00 · az {frame['sun']['azimuth_degrees']:.1f}° · elev {frame['sun']['elevation_degrees']:.1f}°", fill="#eaf2f4")
    draw.text((20, height - 22), f"Falda {roof['pitch_degrees']}° · orientamento {roof['azimuth_degrees']}° · moduli {len(scene['modules'])} · geodati VER", fill="#bed0d4")
    image.save(path)


def build_d7_outputs(layout: dict[str, Any], output_dir: str | Path, latitude: float, longitude: float, date_text: str = "2026-06-21") -> dict[str, Any]:
    out = Path(output_dir); out.mkdir(parents=True, exist_ok=True)
    scene = build_scene(layout, latitude, longitude)
    hours = (9, 12, 15)
    dates = (date_text, "2026-12-21")
    frames = [_frame_scene(scene, date, hour) for date in dates for hour in hours]
    html_path = out / "modello-3d-teatro.html"
    html_path.write_text(scene_to_html(scene, frames), encoding="utf-8")
    png_paths = []
    for frame in frames:
        path = out / f"frame-{frame['hour']:02d}-{frame['date']}.png"
        render_frame_png(scene, frame, path)
        png_paths.append(str(path))
    (out / "scene.json").write_text(json.dumps({"scene": scene, "frames": frames}, indent=2), encoding="utf-8")
    return {"html": str(html_path), "png": png_paths, "scene": scene, "frames": frames}
