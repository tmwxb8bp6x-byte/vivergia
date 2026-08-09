"""D5 planimetria elettrica sovrapposta al layout moduli D4."""
from __future__ import annotations

from html import escape
from pathlib import Path
from typing import Any

from .iec60617 import SYMBOL_CATALOG, SYMBOL_DEFS, symbol_note


STATO = "bozza DA VALIDARE PERITO"


def _text_width(text: str, size: float) -> float:
    return len(str(text)) * size * 0.58


def _symbol(out: list[str], symbol: str, x: float, y: float, label: str, detail: str = "") -> None:
    out.append(f'<use data-q100-type="symbol:{label}" data-q100-bbox="{x - 28:.1f},{y - 28:.1f},56,56" href="#{symbol}" x="{x - 28:.1f}" y="{y - 28:.1f}" width="56" height="56"/>')
    out.append(f'<text x="{x:.1f}" y="{y - 40:.1f}" text-anchor="middle" font-size="10" font-weight="700">{escape(label)}</text>')
    if detail:
        out.append(f'<text x="{x:.1f}" y="{y + 42:.1f}" text-anchor="middle" font-size="8" fill="#176b3a">{escape(detail)}</text>')
    note = symbol_note(symbol) if symbol in SYMBOL_CATALOG else ""
    if note:
        out.append(f'<text x="{x:.1f}" y="{y + 54:.1f}" text-anchor="middle" font-size="7" fill="#8a4b08">{escape(note)}</text>')


def _line(out: list[str], x1: float, y1: float, x2: float, y2: float, color: str, label: str, dash: str = "") -> None:
    extra = f' stroke-dasharray="{dash}"' if dash else ""
    out.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="2"{extra}/>')
    if label:
        out.append(f'<text x="{(x1 + x2) / 2:.1f}" y="{(y1 + y2) / 2 - 5:.1f}" text-anchor="middle" font-size="8" fill="{color}">{escape(label)}</text>')


def planimetria_elettrica_svg(layout: dict[str, Any], calcoli: dict[str, Any] | None = None) -> str:
    calcoli = calcoli or {}
    segment = layout["segments"][0]
    roof_width = segment["roof_width_m"]
    roof_length = segment["roof_length_m"]
    canvas_width, height = 1200, 900
    width = canvas_width
    margin = 70
    scale = min((canvas_width - 2 * margin) / roof_width, 480 / roof_length)
    roof_w, roof_h = roof_width * scale, roof_length * scale
    roof_x, roof_y = margin, 95
    component_y = roof_y + roof_h + 150
    dc_items = calcoli.get("stringhe") or [{"id": "S1", "cavo_tipo": "H1Z2Z2-K", "sezione_mm2": 4}]
    # Use one evenly spaced column per component. The former mixed fixed
    # coordinates put QDC labels underneath neighbouring symbols.
    component_gap = 220
    component_start = margin + 90
    dc_x = [component_start + index * component_gap for index in range(len(dc_items))]
    last_dc_x = dc_x[-1] if dc_x else component_start
    # Keep the inverter in a dedicated column after the last DC cabinet.
    # This prevents QDC S2/S3 annotations from sharing its visual column.
    inverter_x = last_dc_x + component_gap
    component_x = {
        "inverter": inverter_x,
        "qfv": inverter_x + component_gap,
        "parallelo": inverter_x + 2 * component_gap,
        "pod": inverter_x + 3 * component_gap,
    }
    content_right = component_x["pod"] + 120
    width = max(canvas_width, int(content_right + 70))
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" font-family="Arial,Helvetica,sans-serif">', SYMBOL_DEFS, '<rect width="100%" height="100%" fill="white"/>']
    out.append(f'<text x="30" y="32" font-size="20" font-weight="700">D5 · Planimetria elettrica · {escape(STATO)}</text>')
    out.append(f'<text x="30" y="54" font-size="11" fill="#555">Layout D4 + componenti e percorsi cavi · geodati e percorsi: VER</text>')
    polygon = segment.get("polygon_m")
    origin_x = min((p[0] for p in polygon), default=0.0) if polygon else 0.0
    origin_y = min((p[1] for p in polygon), default=0.0) if polygon else 0.0
    if polygon:
        points = " ".join(f"{roof_x + (x - origin_x) * scale:.1f},{roof_y + (y - origin_y) * scale:.1f}" for x, y in polygon)
        clip_id = f"d5-clip-{segment['id']}"
        out.append(f'<defs><clipPath id="{clip_id}"><polygon points="{points}"/></clipPath></defs>')
        out.append(f'<polygon data-q100-type="roof:{segment["id"]}" data-q100-bbox="{roof_x:.1f},{roof_y:.1f},{roof_w:.1f},{roof_h:.1f}" points="{points}" fill="#eef3f5" stroke="#394b59" stroke-width="2"/>')
    else:
        clip_id = ""
        out.append(f'<rect data-q100-type="roof:{segment["id"]}" data-q100-bbox="{roof_x:.1f},{roof_y:.1f},{roof_w:.1f},{roof_h:.1f}" x="{roof_x}" y="{roof_y}" width="{roof_w}" height="{roof_h}" fill="#eef3f5" stroke="#394b59" stroke-width="2"/>')
    out.append(f'<text x="{roof_x:.1f}" y="{roof_y - 10:.1f}" font-size="11" font-weight="700">{escape(segment["id"])} · moduli D4: {layout["module_count_placed"]}</text>')
    if clip_id:
        out.append(f'<g clip-path="url(#{clip_id})">')
    for module in segment["modules"]:
        mx = roof_x + (module["x_m"] - origin_x) * scale
        my = roof_y + (module["y_m"] - origin_y) * scale
        out.append(f'<rect data-q100-type="module:{module["id"]}" data-q100-bbox="{mx:.1f},{my:.1f},{module["width_m"] * scale:.1f},{module["length_m"] * scale:.1f}" x="{mx:.1f}" y="{my:.1f}" width="{module["width_m"] * scale:.1f}" height="{module["length_m"] * scale:.1f}" fill="#1e78a8" stroke="#0d3851" stroke-width="1"/>')
    if clip_id:
        out.append('</g>')

    # DC bundles: group module centres by string, then route each bundle to its DC box.
    module_centres = []
    for module in segment["modules"]:
        module_centres.append((roof_x + (module["x_m"] - origin_x + module["width_m"] / 2) * scale, roof_y + (module["y_m"] - origin_y + module["length_m"] / 2) * scale))
    cursor = 0
    for index, item in enumerate(dc_items):
        count = max(1, int(item.get("moduli") or len(module_centres) // len(dc_items) or 1))
        group = module_centres[cursor: cursor + count] or module_centres[-1:]
        cursor += count
        sx = sum(point[0] for point in group) / len(group)
        sy = sum(point[1] for point in group) / len(group)
        _symbol(out, "disconnect", dc_x[index], component_y, f"QDC {item.get('id', f'S{index + 1}')}", f"{item.get('cavo_tipo', 'H1Z2Z2-K')} · {item.get('sezione_mm2', 4)} mm²")
        _line(out, sx, sy, dc_x[index], component_y - 28, "#a34d00", f"DC {item.get('cavo_tipo', 'H1Z2Z2-K')} {item.get('sezione_mm2', 4)} mm²")
        # The cable is already labelled once on the string -> QDC route.
        # Stagger the dashed return routes so they do not form a single
        # stroke through neighbouring QDC symbols and labels.
        return_y = component_y + 28 + index * 12
        _line(out, dc_x[index], return_y, component_x["inverter"], return_y, "#a34d00", "", "5 4")

    ac = (calcoli.get("uscite_inverter") or [{}])[0]
    ac_detail = f"{ac.get('cavo_tipo', 'FG7(O)R')} · {ac.get('sezione_mm2', 2.5)} mm²"
    _symbol(out, "inverter_dcac", component_x["inverter"], component_y, "Inverter", ac_detail)
    _symbol(out, "rcd", component_x["qfv"], component_y, "Quadro FV", "Idn 300 mA · Tipo A")
    _symbol(out, "breaker", component_x["parallelo"], component_y, "Parallelo / consegna", "DG · DDI · DDG")
    _symbol(out, "meter", component_x["pod"], component_y, "M1 / POD", "rete BT")
    _line(out, component_x["inverter"] + 30, component_y, component_x["qfv"] - 30, component_y, "#176b3a", f"AC {ac_detail}")
    _line(out, component_x["qfv"] + 30, component_y, component_x["parallelo"] - 30, component_y, "#176b3a", "AC FG7(O)R")
    _line(out, component_x["parallelo"] + 30, component_y, component_x["pod"] - 30, component_y, "#176b3a", "AC verso POD")
    _symbol(out, "ground", component_x["inverter"], component_y + 105, "PE / terra", "PE · sezione da calcolo")
    _line(out, component_x["inverter"], component_y + 30, component_x["inverter"], component_y + 77, "#5b5b5b", "PE", "3 3")
    out.append(f'<text x="30" y="{height - 42}" font-size="10" fill="#555">Cavi e cadute: valori dal motore calcoli; portate/coordinamento CEI-UNEL 35024 da verificare.</text>')
    out.append(f'<text x="30" y="{height - 22}" font-size="10" fill="#555">{escape(STATO)} · il software non firma.</text></svg>')
    return "".join(out)


def export_pdf(svg: str, path: str | Path) -> None:
    from weasyprint import HTML
    HTML(string=svg).write_pdf(str(path))
