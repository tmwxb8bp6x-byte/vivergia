"""Three.js vendorizzato per il prototipo 3D di produzione FV."""

from __future__ import annotations

import json
import base64
import math
from html import escape
from pathlib import Path
from typing import Any

from .modello_3d import _frame_scene, build_scene, render_frame_png


STATO = "BOZZA 3D DA VALIDARE - il software non firma"
THREE_VERSION = "0.179.1"
VENDOR = Path(__file__).with_name("vendor") / "three" / "three.module.js"
CORE_VENDOR = Path(__file__).with_name("vendor") / "three" / "three.core.js"
GLTF_LOADER = Path(__file__).resolve().parents[1] / "backend" / "static" / "GLTFLoader.js"

_TRIANGLE_DRAW_MODE_UTILITY = """
const toTrianglesDrawMode = (geometry, drawMode) => {
  if (drawMode === 4) return geometry;
  let index = geometry.getIndex();
  if (index === null) {
    const position = geometry.getAttribute('position');
    if (!position) return geometry;
    geometry.setIndex(Array.from({length: position.count}, (_, i) => i));
    index = geometry.getIndex();
  }
  const triangles = [];
  const count = index.count - 2;
  if (drawMode === 6) {
    for (let i = 1; i <= count; i++) triangles.push(index.getX(0), index.getX(i), index.getX(i + 1));
  } else {
    for (let i = 0; i < count; i++) {
      if (i % 2 === 0) triangles.push(index.getX(i), index.getX(i + 1), index.getX(i + 2));
      else triangles.push(index.getX(i + 2), index.getX(i + 1), index.getX(i));
    }
  }
  geometry.setIndex(triangles);
  geometry.clearGroups();
  return geometry;
};
"""


def _production_html(scene: dict[str, Any], frames: list[dict[str, Any]], real_asset: dict[str, Any] | None = None) -> str:
    module_source = VENDOR.read_text(encoding="utf-8")
    core_source = CORE_VENDOR.read_text(encoding="utf-8")
    core_url = "data:text/javascript;base64," + base64.b64encode(core_source.encode("utf-8")).decode("ascii")
    module_source = module_source.replace("from './three.core.js'", f"from '{core_url}'")
    module_url = "data:text/javascript;base64," + base64.b64encode(module_source.encode("utf-8")).decode("ascii")
    loader_source = GLTF_LOADER.read_text(encoding="utf-8")
    loader_source = loader_source.replace("} from 'three';", f"}} from '{module_url}';", 1)
    loader_source = loader_source.replace("import { toTrianglesDrawMode } from '../utils/BufferGeometryUtils.js';", _TRIANGLE_DRAW_MODE_UTILITY, 1)
    loader_url = "data:text/javascript;base64," + base64.b64encode(loader_source.encode("utf-8")).decode("ascii")
    data = json.dumps({"scene": scene, "frames": frames}, separators=(",", ":"), ensure_ascii=False)
    asset_data = json.dumps(real_asset or {"stato": "VER_ASSET_NON_DISPONIBILE"}, separators=(",", ":"), ensure_ascii=False)
    real_label = (real_asset or {}).get("label", "3D reale — DTM")
    initial_status = real_label if (real_asset or {}).get("stato") == "REALE_DISPONIBILE" else "M5 sintetico/VER"
    title = escape(STATO)
    app = r'''
const THREE=await import('__MODULE_URL__');
const {GLTFLoader}=await import('__LOADER_URL__');
const {WebGLRenderer,Scene,Color,Fog,PerspectiveCamera,HemisphereLight,DirectionalLight,BoxGeometry,MeshStandardMaterial,Mesh,Group,Box3,DoubleSide,Raycaster,Vector2,Vector3,Matrix4,ACESFilmicToneMapping,SRGBColorSpace,PCFSoftShadowMap}=THREE;
const DATA=__DATA__;
const ASSET=__ASSET__;
const canvas=document.getElementById('view'), overlay=document.getElementById('q100-overlay');
const renderer=new WebGLRenderer({canvas,antialias:true,preserveDrawingBuffer:false});
renderer.setPixelRatio(Math.min(devicePixelRatio,2)); renderer.shadowMap.enabled=true; renderer.shadowMap.type=PCFSoftShadowMap;
renderer.shadowMap.autoUpdate=false;
renderer.outputColorSpace=SRGBColorSpace; renderer.toneMapping=ACESFilmicToneMapping; renderer.toneMappingExposure=1.05;
const scene3d=new Scene(); scene3d.background=new Color(0x09131a); scene3d.fog=new Fog(0x09131a,80,180);
const camera=new PerspectiveCamera(48,1,.01,1000); let yaw=-.72,pitch=.62,distance=34,walking=false,drag=null;
const target=new Vector3(0,0,2.5); camera.position.set(22,-22,18); camera.lookAt(target);
const ambient=new HemisphereLight(0xc6e4ff,0x183323,1.5); scene3d.add(ambient);
const sunLight=new DirectionalLight(0xfff1cf,2.4); sunLight.castShadow=true; sunLight.shadow.mapSize.set(1024,1024); sunLight.shadow.camera.left=-50;sunLight.shadow.camera.right=50;sunLight.shadow.camera.top=50;sunLight.shadow.camera.bottom=-50; sunLight.shadow.bias=-.0003; scene3d.add(sunLight); scene3d.add(sunLight.target);
const glbFill=new HemisphereLight(0xffffff,0x526b5a,2.2); glbFill.name='GLB_FILL_LIGHT'; scene3d.add(glbFill);
const glbKey=new DirectionalLight(0xffffff,3.2); glbKey.name='GLB_KEY_LIGHT'; glbKey.position.set(40,80,30); glbKey.target.position.set(0,0,0); scene3d.add(glbKey); scene3d.add(glbKey.target);
const ground=new Mesh(new BoxGeometry(64,.15,64),new MeshStandardMaterial({color:0x315c45,roughness:1}));ground.position.y=-.15;ground.receiveShadow=true;scene3d.add(ground);
const siteSelect=document.getElementById('site-select');if(siteSelect){siteSelect.value=ASSET.site||'podenzano';siteSelect.onchange=()=>{const url=new URL(location.href);url.searchParams.set('site',siteSelect.value);location.href=url.toString()}}
const R=DATA.scene.roof,w=R.width_m,l=R.length_m,h=DATA.scene.building.height_m,pitchRad=R.pitch_degrees*Math.PI/180,azimuthRad=R.azimuth_degrees*Math.PI/180;
const modelGroup=new Group(); modelGroup.name='FV_MODEL_D4'; modelGroup.rotation.y=azimuthRad; scene3d.add(modelGroup);
const syntheticGroup=new Group(); syntheticGroup.name='M5_SYNTHETIC_FALLBACK'; modelGroup.add(syntheticGroup);
const building=new Mesh(new BoxGeometry(w,h,l*Math.cos(pitchRad)),new MeshStandardMaterial({color:0x9b765c,roughness:.86}));building.position.set(0,h/2,l*Math.cos(pitchRad)/2);building.castShadow=true;building.receiveShadow=true;syntheticGroup.add(building);
const roof=new Mesh(new BoxGeometry(w+.08,.16,l+.08),new MeshStandardMaterial({color:0x687b82,roughness:.9}));roof.position.set(0,h+Math.sin(pitchRad)*l/2,l*Math.cos(pitchRad)/2);roof.rotation.x=-pitchRad;roof.receiveShadow=true;syntheticGroup.add(roof);
const moduleGroup=new Group(); moduleGroup.name='FV_MODULES_D4'; syntheticGroup.add(moduleGroup); const moduleMeshes=[];
const moduleMaterial=new MeshStandardMaterial({color:0x1677a8,metalness:.2,roughness:.35,side:DoubleSide});
function d4ToLocal(m){const x=m.center[0]*Math.cos(azimuthRad)-m.center[1]*Math.sin(azimuthRad);const along=(m.center[0]*Math.sin(azimuthRad)+m.center[1]*Math.cos(azimuthRad))/Math.cos(pitchRad);return {x:x-w/2,y:h+Math.sin(pitchRad)*along+.07,z:Math.cos(pitchRad)*along}}
DATA.scene.modules.forEach((m,index)=>{const mesh=new Mesh(new BoxGeometry(m.width_m,.055,m.length_m),moduleMaterial.clone());const local=d4ToLocal(m);mesh.name=m.id;mesh.userData={moduleId:m.id,index,d4:true};mesh.position.set(local.x,local.y,local.z);mesh.rotation.x=-pitchRad;mesh.castShadow=true;mesh.receiveShadow=true;moduleGroup.add(mesh);moduleMeshes.push(mesh)});
const obstacleGroup=new Group(); obstacleGroup.name='FV_OBSTACLES_D4'; syntheticGroup.add(obstacleGroup);
const raycaster=new Raycaster(), pointer=new Vector2(); let selected=null, showShadows=true;
function frameFor(month,hour){return DATA.frames.find(f=>f.date.slice(5,7)===String(month).padStart(2,'0')&&Math.abs(f.hour-hour)<.01)||DATA.frames[0]}
function updateSun(){const month=+document.getElementById('month').value,hour=+document.getElementById('hour').value,F=frameFor(month,hour),sv=F.sun_vector;document.getElementById('monthOut').value=month;document.getElementById('hourOut').value=String(hour).padStart(2,'0')+':'+String(Math.round(hour%1*60)).padStart(2,'0');document.getElementById('legend').textContent=`Sole 21/${String(month).padStart(2,'0')} · ${String(hour).padStart(2,'0')}:${String(Math.round(hour%1*60)).padStart(2,'0')} · az ${F.sun.azimuth_degrees.toFixed(1)}° · elev ${F.sun.elevation_degrees.toFixed(1)}° · ombra ${F.shadow_length_m.toFixed(1)} m · moduli ${moduleMeshes.length}`;sunLight.visible=showShadows&&F.sun.visible;if(F.sun.visible){sunLight.position.set(sv[0]*45,sv[2]*45,sv[1]*45);sunLight.target.position.set(0,0,0)};renderer.shadowMap.enabled=showShadows;renderer.shadowMap.needsUpdate=true}
function resize(){const width=innerWidth,height=innerHeight;renderer.setSize(width,height,false);camera.aspect=width/height;camera.updateProjectionMatrix();updateOverlay()}
function orbit(){const e=Math.cos(pitch)*distance;camera.position.set(Math.cos(yaw)*e,target.y+Math.sin(pitch)*distance,Math.sin(yaw)*e);camera.lookAt(target);updateOverlay()}
function projectedBounds(object,type,id){object.updateWorldMatrix(true,false);const geometry=object.geometry;geometry.computeBoundingBox();const box=geometry.boundingBox;const corners=[new Vector3(box.min.x,box.min.y,box.min.z),new Vector3(box.min.x,box.min.y,box.max.z),new Vector3(box.min.x,box.max.y,box.min.z),new Vector3(box.min.x,box.max.y,box.max.z),new Vector3(box.max.x,box.min.y,box.min.z),new Vector3(box.max.x,box.min.y,box.max.z),new Vector3(box.max.x,box.max.y,box.min.z),new Vector3(box.max.x,box.max.y,box.max.z)];const points=corners.map(point=>point.applyMatrix4(object.matrixWorld).project(camera));const xs=points.map(point=>(point.x+1)*innerWidth/2),ys=points.map(point=>(1-point.y)*innerHeight/2);const minX=Math.max(0,Math.min(...xs)),maxX=Math.min(innerWidth,Math.max(...xs)),minY=Math.max(0,Math.min(...ys)),maxY=Math.min(innerHeight,Math.max(...ys));if(maxX<=minX||maxY<=minY)return;const rect=document.createElementNS('http://www.w3.org/2000/svg','rect');rect.setAttribute('data-q100-type',type+':'+id);rect.setAttribute('data-q100-bbox',`${minX.toFixed(2)},${minY.toFixed(2)},${(maxX-minX).toFixed(2)},${(maxY-minY).toFixed(2)}`);rect.setAttribute('x',minX.toFixed(2));rect.setAttribute('y',minY.toFixed(2));rect.setAttribute('width',(maxX-minX).toFixed(2));rect.setAttribute('height',(maxY-minY).toFixed(2));rect.setAttribute('fill','none');rect.setAttribute('stroke','transparent');overlay.appendChild(rect)}
function updateOverlay(){if(!overlay)return;overlay.setAttribute('viewBox',`0 0 ${innerWidth} ${innerHeight}`);overlay.setAttribute('width',innerWidth);overlay.setAttribute('height',innerHeight);overlay.replaceChildren();moduleMeshes.forEach(mesh=>projectedBounds(mesh,'module',mesh.userData.moduleId));obstacleGroup.children.forEach(mesh=>projectedBounds(mesh,'obstacle',mesh.userData.obstacleId))}
function fitToBounds(bounds){if(bounds.isEmpty())throw new Error('GLB_EMPTY_BOUNDS');const center=bounds.getCenter(new Vector3());const size=bounds.getSize(new Vector3());const maxDim=Math.max(size.x,size.y,size.z,.1);const aspect=Math.max(innerWidth/Math.max(innerHeight,1),.1);const vFov=camera.fov*Math.PI/180;const hFov=2*Math.atan(Math.tan(vFov/2)*aspect);const fitHeight=maxDim/(2*Math.tan(vFov/2));const fitWidth=maxDim/(2*Math.tan(hFov/2));target.copy(center);distance=Math.max(fitHeight,fitWidth)*1.35;camera.near=Math.max(maxDim/1000,.01);camera.far=Math.max(maxDim*10,camera.near*100);scene3d.fog.near=Math.max(maxDim*1.5,distance*.2);scene3d.fog.far=Math.max(maxDim*8,distance*2.5);camera.updateProjectionMatrix();yaw=.78;pitch=.78;orbit()}
function fitToView(){fitToBounds(new Box3().setFromObject(modelGroup))}
function animate(now){requestAnimationFrame(animate);if(walking){camera.lookAt(new Vector3(camera.position.x+Math.cos(yaw),camera.position.y,camera.position.z+Math.sin(yaw)))}renderer.render(scene3d,camera);updateOverlay();document.getElementById('fps').textContent=Math.round(1000/Math.max(1,now-(animate.last||now)))+' FPS';animate.last=now}
document.getElementById('month').oninput=updateSun;document.getElementById('hour').oninput=updateSun;document.getElementById('shadow').onclick=()=>{showShadows=!showShadows;document.getElementById('shadow').textContent='Ombre: '+(showShadows?'ON':'OFF');updateSun()};document.getElementById('walk').onclick=()=>{walking=!walking;document.getElementById('walk').textContent=walking?'Modalita orbit':'Modalita camminata';pitch=walking?.2:.62;distance=walking?16:34;orbit()};document.getElementById('reset').onclick=()=>{walking=false;document.getElementById('walk').textContent='Modalita camminata';fitToView()};
canvas.addEventListener('pointerdown',e=>{drag=[e.clientX,e.clientY];canvas.setPointerCapture(e.pointerId)});canvas.addEventListener('pointerup',()=>drag=null);canvas.addEventListener('pointermove',e=>{if(!drag)return;yaw-=(e.clientX-drag[0])*.008;pitch=Math.max(.12,Math.min(1.35,pitch+(e.clientY-drag[1])*.008));drag=[e.clientX,e.clientY];orbit()});canvas.addEventListener('wheel',e=>{distance=Math.max(7,Math.min(100,distance+e.deltaY*.04));orbit()},{passive:true});canvas.addEventListener('pointerdown',e=>{pointer.x=e.clientX/innerWidth*2-1;pointer.y=-(e.clientY/innerHeight)*2+1;raycaster.setFromCamera(pointer,camera);const hit=raycaster.intersectObjects(moduleMeshes)[0];if(selected)selected.material.emissive?.setHex(0);if(hit){selected=hit.object;selected.material.emissive?.setHex(0x153d52);document.getElementById('selected').textContent='Modulo: '+selected.userData.moduleId}else document.getElementById('selected').textContent='Nessun modulo selezionato'});
const realGroup=new Group(); realGroup.name='GLB_REAL_ASSET'; modelGroup.add(realGroup);
async function loadRealAsset(){
  if(ASSET.stato!=='REALE_DISPONIBILE' || !ASSET.url) return false;
  try{
    const gltf=await new GLTFLoader().loadAsync(ASSET.url);
    gltf.scene.rotation.x=-Math.PI/2;
    realGroup.add(gltf.scene);
    realGroup.updateMatrixWorld(true);
    const rawBounds=new Box3().setFromObject(realGroup);
    if(rawBounds.isEmpty())throw new Error('GLB_EMPTY_BOUNDS');
    const worldCenter=rawBounds.getCenter(new Vector3());
    const parentInverse=new Matrix4().copy(modelGroup.matrixWorld).invert();
    const localCenter=worldCenter.clone().applyMatrix4(parentInverse);
    gltf.scene.position.sub(localCenter);
    gltf.scene.updateMatrixWorld(true);
    const realBounds=new Box3().setFromObject(realGroup);
    if(realBounds.isEmpty())throw new Error('GLB_EMPTY_BOUNDS_AFTER_RECENTER');
    gltf.scene.traverse(object=>{if(!object.isMesh)return;object.frustumCulled=false;object.castShadow=true;object.receiveShadow=true;const source=Array.isArray(object.material)?object.material[0]:object.material;object.material=new THREE.MeshBasicMaterial({map:source?.map||null,color:source?.map?0xffffff:0x6f9f73,side:DoubleSide});});
    syntheticGroup.visible=false; ground.visible=false; overlay.style.display='none';
    document.getElementById('status').textContent='Three.js __THREE_VERSION__ · '+(ASSET.label||'3D reale · BOZZA DA VALIDARE');
    fitToBounds(realBounds); return true;
  }catch(error){
    realGroup.clear(); syntheticGroup.visible=true; ground.visible=true;
    document.getElementById('status').textContent='Three.js __THREE_VERSION__ · M5 sintetico/VER · GLB non caricabile';
    fitToView(); return false;
  }
}
const query=new URLSearchParams(location.search);if(query.has('month'))document.getElementById('month').value=query.get('month');if(query.has('hour'))document.getElementById('hour').value=query.get('hour');addEventListener('resize',()=>{resize();orbit()});resize();updateSun();fitToView();loadRealAsset();requestAnimationFrame(animate);
'''.replace('__DATA__', data).replace('__ASSET__', asset_data).replace('__MODULE_URL__', module_url).replace('__LOADER_URL__', loader_url).replace('__THREE_VERSION__', THREE_VERSION)
    return f'''<!doctype html>
<html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>
<style>html,body{{margin:0;width:100%;height:100%;overflow:hidden;background:#09131a;color:#e9f3f5;font:13px system-ui,sans-serif}}#view{{width:100%;height:100%;display:block;touch-action:none}}#toolbar{{position:fixed;z-index:2;top:12px;left:12px;right:12px;display:flex;gap:9px;align-items:center;flex-wrap:wrap;padding:10px 12px;background:rgba(8,20,28,.9);border:1px solid #42616d;border-radius:6px}}label{{display:flex;gap:5px;align-items:center}}input{{accent-color:#4dc4ed}}button{{background:#15303c;color:#e9f3f5;border:1px solid #5b7e8c;border-radius:4px;padding:6px 9px}}#status{{margin-left:auto;color:#b9d2d8;font-size:12px}}#legend{{position:fixed;left:14px;bottom:14px;color:#c9dce0;text-shadow:0 1px 2px #000}}#selected,#fps{{color:#8ddcf2}}</style></head><body>
<div id="toolbar" data-q100-generator="disegni.three_production._production_html"><strong>VIVERGIA · 3D PRODUZIONE</strong><label>Sito <select id="site-select"><option value="podenzano">Podenzano · terreno</option><option value="pontecorvo">Pontecorvo · terreno</option><option value="via-bidone">Via Bidone · edificio</option></select></label><label>Mese <input id="month" type="range" min="1" max="12" value="6"><output id="monthOut">6</output></label><label>Ora <input id="hour" type="range" min="6" max="20" step="0.25" value="12"><output id="hourOut">12:00</output></label><button id="shadow">Ombre: ON</button><button id="walk">Modalita camminata</button><button id="reset">Reset</button><span id="selected">Nessun modulo selezionato</span><span id="fps"></span><span id="status">Three.js {THREE_VERSION} · {escape(STATO)} · {escape(initial_status)}</span></div><canvas id="view" data-q100-type="canvas-scene"></canvas><svg id="q100-overlay" data-q100-generator="disegni.three_production._production_html" aria-hidden="true"></svg><div id="legend"></div>
<style>#q100-overlay{{position:fixed;inset:0;width:100%;height:100%;z-index:1;pointer-events:none}}</style><script type="module">{app}</script></body></html>'''


def validate_module_placement(scene: dict[str, Any]) -> dict[str, Any]:
    """Verifica in coordinate D4 che ogni modulo resti dentro la falda."""
    roof = scene["roof"]
    pitch = math.radians(float(roof["pitch_degrees"]))
    azimuth = math.radians(float(roof["azimuth_degrees"]))
    cos_pitch = math.cos(pitch)
    violations = []
    for module in scene["modules"]:
        cx, cy = float(module["center"][0]), float(module["center"][1])
        local_x = cx * math.cos(azimuth) - cy * math.sin(azimuth)
        along = (cx * math.sin(azimuth) + cy * math.cos(azimuth)) / cos_pitch
        half_w = float(module["width_m"]) / 2
        half_l = float(module["length_m"]) / 2
        if local_x - half_w < -1e-6 or local_x + half_w > roof["width_m"] + 1e-6 or along - half_l < -1e-6 or along + half_l > roof["length_m"] + 1e-6:
            violations.append(module["id"])
    return {"stato": "OK" if not violations else "BLOCCATA", "moduli": len(scene["modules"]), "violazioni": violations}


def build_three_production_demo(layout: dict[str, Any], output_dir: str | Path, latitude: float, longitude: float) -> dict[str, Any]:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    scene = build_scene(layout, latitude, longitude)
    scene.update({"status": STATO, "engine": f"Three.js {THREE_VERSION}", "synthetic_data": True, "module_addressable": True})
    geometry_check = validate_module_placement(scene)
    frames = []
    for month in range(1, 13):
        for step in range(57):
            frames.append(_frame_scene(scene, f"2026-{month:02d}-21", 6 + step * .25, 2.0))
    html_path = out / "modello-3d-three.html"
    html_path.write_text(_production_html(scene, frames), encoding="utf-8")
    samples = [next(frame for frame in frames if frame["date"] == date and frame["hour"] == hour) for date in ("2026-06-21", "2026-12-21") for hour in (9, 12, 15)]
    pngs = []
    for frame in samples[::2]:
        path = out / f"three-preview-{frame['date']}-{int(frame['hour']):02d}.png"
        render_frame_png(scene, frame, path)
        pngs.append(str(path))
    (out / "three-scene.json").write_text(json.dumps({"scene": scene, "frames": frames, "geometry_check": geometry_check}, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"html": str(html_path), "png": pngs, "scene": scene, "frames": frames, "three_version": THREE_VERSION, "geometry_check": geometry_check, "status": STATO}
