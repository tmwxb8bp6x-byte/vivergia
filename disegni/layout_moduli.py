"""Layout parametrico dei moduli su falde da geodati D4.

Google Solar e' la sorgente primaria. OSM/DSM puo' alimentare lo stesso schema
di dati, ma non viene confuso con una misura esecutiva del tetto.
"""
from __future__ import annotations

import math
import urllib.parse
import urllib.request
from html import escape
from pathlib import Path
from typing import Any


STATO = "bozza DA VALIDARE PERITO"


def roof_segments_from_google(payload: dict[str, Any]) -> list[dict[str, Any]]:
    stats = payload.get("roofSegments") or payload.get("solarPotential", {}).get("roofSegmentStats") or []
    segments = []
    for index, item in enumerate(stats, 1):
        segments.append({
            "id": str(item.get("id") or item.get("segmentId") or f"R{index}"),
            "pitch_degrees": item.get("pitchDegrees"),
            "azimuth_degrees": item.get("azimuthDegrees"),
            "area_m2": item.get("areaMeters2"),
            "source_status": "VER",
        })
    return segments


def roof_segments_from_osm(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Converte edifici Overpass in candidate footprint; pendenza resta VER."""
    segments = []
    for index, element in enumerate(payload.get("elements", []), 1):
        geometry = element.get("geometry") or []
        if len(geometry) < 3:
            continue
        lat0 = float(geometry[0]["lat"])
        lon0 = float(geometry[0]["lon"])
        xy = [((float(point["lon"]) - lon0) * 111320 * math.cos(math.radians(lat0)), (float(point["lat"]) - lat0) * 110540) for point in geometry]
        area = abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(xy, xy[1:] + xy[:1])) / 2)
        if area <= 0:
            continue
        segments.append({"id": f"OSM-{element.get('id', index)}", "pitch_degrees": None, "azimuth_degrees": None, "area_m2": round(area, 2), "source_status": "VER", "osm_tags": element.get("tags", {}), "polygon_m": [[round(x, 3), round(y, 3)] for x, y in xy]})
    return segments


def google_solar_url(latitude: float, longitude: float, api_key: str) -> str:
    params = urllib.parse.urlencode({"location.latitude": latitude, "location.longitude": longitude, "requiredQuality": "HIGH", "key": api_key})
    return f"https://solar.googleapis.com/v1/buildingInsights:findClosest?{params}"


def fetch_google_solar(latitude: float, longitude: float, api_key: str, timeout: int = 30) -> dict[str, Any]:
    """Adapter API-first; richiede una chiave Google non inclusa nel repository."""
    with urllib.request.urlopen(google_solar_url(latitude, longitude, api_key), timeout=timeout) as response:
        import json
        return json.loads(response.read())


def build_layout(project: dict[str, Any], roof_segments: list[dict[str, Any]], module: dict[str, Any], source: str = "Google Solar buildingInsights") -> dict[str, Any]:
    length_m = float(module.get("length_mm") or 0) / 1000
    width_m = float(module.get("width_mm") or 0) / 1000
    if length_m <= 0 or width_m <= 0:
        raise ValueError("Il modulo deve avere length_mm e width_mm nel DB prodotti")
    requested = int(project.get("n_moduli") or 0)
    total_area = sum(float(segment.get("area_m2") or 0) for segment in roof_segments)
    if not roof_segments or total_area <= 0:
        raise ValueError("Servono roofSegments con area_m2 positiva")
    module_area = length_m * width_m
    target = requested or max(1, math.floor(total_area / (module_area * 1.35)))
    setback = float(project.get("setback_m", 0.5))
    layouts: list[dict[str, Any]] = []
    remaining = target
    for index, segment in enumerate(roof_segments):
        area = float(segment["area_m2"])
        count = remaining if index == len(roof_segments) - 1 else max(1, round(target * area / total_area))
        count = min(count, remaining)
        polygon = segment.get("polygon_m")
        if polygon:
            min_x = min(point[0] for point in polygon)
            max_x = max(point[0] for point in polygon)
            min_y = min(point[1] for point in polygon)
            max_y = max(point[1] for point in polygon)
            roof_width, roof_length = max_x - min_x, max_y - min_y
        else:
            aspect = max(1.2, length_m / width_m)
            roof_width = math.sqrt(area * aspect)
            roof_length = area / roof_width
            min_x = min_y = 0.0
            max_x, max_y = roof_width, roof_length

        def inside(point: tuple[float, float]) -> bool:
            if not polygon:
                return True
            x, y = point
            result = False
            for (x1, y1), (x2, y2) in zip(polygon, polygon[1:] + polygon[:1]):
                if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / ((y2 - y1) or 1e-12) + x1:
                    result = not result
            return result

        candidates: list[tuple[float, float]] = []
        step_x, step_y = width_m + 0.02, length_m + 0.4
        max_x0, max_y0 = max_x - setback - width_m, max_y - setback - length_m
        y = min_y + setback
        while y <= max_y0 + 1e-9:
            x = min_x + setback
            while x <= max_x0 + 1e-9:
                corners = [(x, y), (x + width_m, y), (x, y + length_m), (x + width_m, y + length_m)]
                if all(inside(point) for point in corners):
                    candidates.append((x, y))
                x += step_x
            y += step_y
        capacity = len(candidates)
        count = min(count, capacity)
        modules: list[dict[str, Any]] = []
        for local, (x, y) in enumerate(candidates[:count]):
            modules.append({
                "id": f"{segment['id']}-M{local + 1}",
                "x_m": round(x, 3),
                "y_m": round(y, 3),
                "width_m": round(width_m, 3),
                "length_m": round(length_m, 3),
            })
        layouts.append({
            "id": segment["id"],
            "pitch_degrees": segment.get("pitch_degrees"),
            "azimuth_degrees": segment.get("azimuth_degrees"),
            "area_m2": area,
            "roof_width_m": round(roof_width, 3),
            "roof_length_m": round(roof_length, 3),
            "polygon_m": polygon,
            "setback_m": setback,
            "modules": modules,
            "status": "VER",
        })
        remaining -= count
        if remaining <= 0:
            break
    return {
        "stato": STATO,
        "source": source,
        "source_status": "VER",
        "project": project,
        "module": module,
        "module_count_requested": target,
        "module_count_placed": sum(len(item["modules"]) for item in layouts),
        "segments": layouts,
        "warnings": ["Pendenza, azimut e match edificio: VER da Google Solar/DSM e perito.", "Ostacoli, distanze, ombreggiamenti, vincoli e fissaggi: validare con il perito."],
    }


def _layout_svg(layout: dict[str, Any], title: str) -> str:
    width, height = 1200, 820
    margin = 70
    available_w, available_h = width - 2 * margin, height - 180
    max_roof_w = max((segment["roof_width_m"] for segment in layout["segments"]), default=1)
    max_roof_h = max((segment["roof_length_m"] for segment in layout["segments"]), default=1)
    scale = min(available_w / max_roof_w, available_h / max_roof_h)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" font-family="Arial,Helvetica,sans-serif">', '<rect width="100%" height="100%" fill="white"/>']
    out.append(f'<text x="30" y="32" font-size="20" font-weight="700">{escape(title)}</text>')
    out.append(f'<text x="30" y="54" font-size="11" fill="#555">{escape(STATO)} · sorgente: {escape(layout["source"])} · dati geodati VER</text>')
    x_cursor = margin
    y_cursor = 95
    for segment in layout["segments"]:
        roof_w = segment["roof_width_m"] * scale
        roof_h = segment["roof_length_m"] * scale
        if x_cursor + roof_w > width - margin:
            x_cursor = margin
            y_cursor += 310
        polygon = segment.get("polygon_m")
        origin_x = min((point[0] for point in polygon), default=0.0) if polygon else 0.0
        origin_y = min((point[1] for point in polygon), default=0.0) if polygon else 0.0
        if polygon:
            points = " ".join(f"{x_cursor + (point[0] - origin_x) * scale:.1f},{y_cursor + (point[1] - origin_y) * scale:.1f}" for point in polygon)
            clip_id = f"clip-{segment['id']}"
            out.append(f'<defs><clipPath id="{clip_id}"><polygon points="{points}"/></clipPath></defs>')
            bbox_x = x_cursor + (min(point[0] for point in polygon) - origin_x) * scale
            bbox_y = y_cursor + (min(point[1] for point in polygon) - origin_y) * scale
            bbox_w = (max(point[0] for point in polygon) - min(point[0] for point in polygon)) * scale
            bbox_h = (max(point[1] for point in polygon) - min(point[1] for point in polygon)) * scale
            out.append(f'<polygon data-q100-type="roof:{segment["id"]}" data-q100-bbox="{bbox_x:.1f},{bbox_y:.1f},{bbox_w:.1f},{bbox_h:.1f}" points="{points}" fill="#eef3f5" stroke="#394b59" stroke-width="2"/>')
        else:
            clip_id = ""
            out.append(f'<rect data-q100-type="roof:{segment["id"]}" data-q100-bbox="{x_cursor:.1f},{y_cursor:.1f},{roof_w:.1f},{roof_h:.1f}" x="{x_cursor:.1f}" y="{y_cursor:.1f}" width="{roof_w:.1f}" height="{roof_h:.1f}" fill="#eef3f5" stroke="#394b59" stroke-width="2"/>')
        out.append(f'<text x="{x_cursor:.1f}" y="{y_cursor - 10:.1f}" font-size="11" font-weight="700">{escape(segment["id"])} · {segment["area_m2"]} m² · az {segment.get("azimuth_degrees", "VER")}° · pendenza {segment.get("pitch_degrees", "VER")}°</text>')
        if clip_id:
            out.append(f'<g clip-path="url(#{clip_id})">')
        for obstacle in segment.get("obstacles_m", []):
            clearance = obstacle.get("clearance_m", 0.0)
            ox = x_cursor + (obstacle["x_m"] - origin_x) * scale
            oy = y_cursor + (obstacle["y_m"] - origin_y) * scale
            ow = obstacle["width_m"] * scale
            oh = obstacle["length_m"] * scale
            cx = x_cursor + (obstacle["x_m"] - clearance - origin_x) * scale
            cy = y_cursor + (obstacle["y_m"] - clearance - origin_y) * scale
            cw = (obstacle["width_m"] + clearance * 2) * scale
            ch = (obstacle["length_m"] + clearance * 2) * scale
            out.append(f'<rect data-q100-type="obstacle-clearance:{obstacle["id"]}" data-q100-bbox="{cx:.1f},{cy:.1f},{cw:.1f},{ch:.1f}" x="{cx:.1f}" y="{cy:.1f}" width="{cw:.1f}" height="{ch:.1f}" fill="#fff1d6" stroke="#c56a1d" stroke-width="1" stroke-dasharray="4 3"/>')
            out.append(f'<rect data-q100-type="obstacle:{obstacle["id"]}" data-q100-bbox="{ox:.1f},{oy:.1f},{ow:.1f},{oh:.1f}" x="{ox:.1f}" y="{oy:.1f}" width="{ow:.1f}" height="{oh:.1f}" fill="#e8702a" fill-opacity="0.55" stroke="#8c3b14" stroke-width="1"/>')
        for module in segment["modules"]:
            mx = x_cursor + (module["x_m"] - origin_x) * scale
            my = y_cursor + (module["y_m"] - origin_y) * scale
            mw = module["width_m"] * scale
            mh = module["length_m"] * scale
            out.append(f'<rect data-q100-type="module:{module["id"]}" data-q100-bbox="{mx:.1f},{my:.1f},{mw:.1f},{mh:.1f}" x="{mx:.1f}" y="{my:.1f}" width="{mw:.1f}" height="{mh:.1f}" fill="#1e78a8" stroke="#0d3851" stroke-width="1"/>')
        if clip_id:
            out.append('</g>')
    out.append(f'<text x="30" y="{height - 42}" font-size="10" fill="#555">Moduli posati: {layout["module_count_placed"]}/{layout["module_count_requested"]} · dimensioni da DB prodotti</text>')
    out.append(f'<text x="30" y="{height - 22}" font-size="10" fill="#555">{escape(STATO)} · il software non firma.</text></svg>')
    return "".join(out)


def layout_to_svg(layout: dict[str, Any]) -> str:
    return _layout_svg(layout, "D4 · Layout moduli")


def planimetria_to_svg(layout: dict[str, Any]) -> str:
    return _layout_svg(layout, "D4 · Planimetria fotovoltaica")


def export_pdf(svg: str, path: str | Path) -> None:
    from weasyprint import HTML
    HTML(string=svg).write_pdf(str(path))
