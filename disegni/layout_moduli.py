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
        segments.append({"id": f"OSM-{element.get('id', index)}", "pitch_degrees": None, "azimuth_degrees": None, "area_m2": round(area, 2), "source_status": "VER", "osm_tags": element.get("tags", {})})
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
    layouts: list[dict[str, Any]] = []
    remaining = target
    for index, segment in enumerate(roof_segments):
        area = float(segment["area_m2"])
        count = remaining if index == len(roof_segments) - 1 else max(1, round(target * area / total_area))
        count = min(count, remaining)
        aspect = max(1.2, length_m / width_m)
        roof_width = math.sqrt(area * aspect)
        roof_length = area / roof_width
        cols = max(1, math.floor(roof_width / (width_m + 0.02)))
        rows = max(1, math.floor(roof_length / (length_m + 0.02)))
        capacity = cols * rows
        if capacity < count:
            count = min(count, capacity)
        modules: list[dict[str, Any]] = []
        for local in range(count):
            col, row = local % cols, local // cols
            modules.append({
                "id": f"{segment['id']}-M{local + 1}",
                "x_m": round(col * (width_m + 0.02), 3),
                "y_m": round(row * (length_m + 0.02), 3),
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
        "warnings": ["Geometria rettangolare approssimata se il contorno 3D non e' disponibile.", "Validare distanze, ombreggiamenti, vincoli e fissaggi con il perito."],
    }


def _layout_svg(layout: dict[str, Any], title: str) -> str:
    width, height = 1200, 820
    margin = 70
    scale = 210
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
        out.append(f'<rect x="{x_cursor:.1f}" y="{y_cursor:.1f}" width="{roof_w:.1f}" height="{roof_h:.1f}" fill="#eef3f5" stroke="#394b59" stroke-width="2"/>')
        out.append(f'<text x="{x_cursor:.1f}" y="{y_cursor - 10:.1f}" font-size="11" font-weight="700">{escape(segment["id"])} · {segment["area_m2"]} m² · az {segment.get("azimuth_degrees", "VER")}° · pendenza {segment.get("pitch_degrees", "VER")}°</text>')
        for module in segment["modules"]:
            mx = x_cursor + module["x_m"] * scale
            my = y_cursor + module["y_m"] * scale
            mw = module["width_m"] * scale
            mh = module["length_m"] * scale
            out.append(f'<rect x="{mx:.1f}" y="{my:.1f}" width="{mw:.1f}" height="{mh:.1f}" fill="#1e78a8" stroke="#0d3851" stroke-width="1"/>')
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
