"""Motore D6 per azioni NTC e confronto con capacita' di montaggio.

Non contiene capacita' di prodotto. K2 Base/InSun devono fornire quei valori;
il risultato e' sempre una bozza per lo strutturista.
"""
from __future__ import annotations

import math
from html import escape
from pathlib import Path
from typing import Any


STATO = "bozza DA VALIDARE STRUTTURISTA"
RHO_ARIA = 1.25
G = 9.80665
EXPOSURE = {"I": (0.17, 0.01, 2), "II": (0.19, 0.05, 4), "III": (0.20, 0.10, 5), "IV": (0.22, 0.30, 8), "V": (0.23, 0.70, 12)}


def _cr(return_period: float) -> float:
    return 0.75 * math.sqrt(1 - 0.2 * math.log(-math.log(1 - 1 / return_period)))


def _ca(altitude_m: float, a0_m: float, ks: float) -> float:
    if altitude_m <= a0_m:
        return 1.0
    return 1.0 + ks * (altitude_m / a0_m - 1.0)


def _ce(height_m: float, category: str) -> float:
    kr, z0, zmin = EXPOSURE[category]
    z = max(height_m, zmin)
    return kr**2 * math.log(z / z0) * (7 + math.log(z / z0))


def wind_action(site: dict[str, Any], geometry: dict[str, Any]) -> dict[str, Any]:
    ca = _ca(float(site.get("altitude_m", 0)), float(site["a0_m"]), float(site["ks"]))
    vb = float(site["vb0_m_s"]) * ca
    cr = _cr(float(site.get("return_period", 50)))
    vr = vb * cr
    qr_pa = 0.5 * RHO_ARIA * vr**2
    ce = _ce(float(geometry.get("height_m", 2)), str(site.get("exposure_category", "II")))
    cp = geometry.get("cp")
    pressure_pa = qr_pa * ce * float(cp) * float(geometry.get("cd", 1)) if cp is not None else None
    return {"ca": round(ca, 4), "vb_m_s": round(vb, 3), "cr": round(cr, 4), "vr_m_s": round(vr, 3), "qr_pa": round(qr_pa, 2), "ce": round(ce, 3), "cp": cp, "cp_status": "VER", "cd": geometry.get("cd", 1), "pressure_kN_m2": round(pressure_pa / 1000, 4) if pressure_pa is not None else None}


def snow_action(site: dict[str, Any], geometry: dict[str, Any]) -> dict[str, Any]:
    alpha = float(geometry.get("inclination_deg", 0))
    if alpha <= 30:
        mu1 = 0.8
    elif alpha < 60:
        mu1 = 0.8 * (60 - alpha) / 30
    else:
        mu1 = 0.0
    qsk = float(site["qsk_kN_m2"])
    ce = float(site.get("snow_exposure", 1.0))
    ct = float(site.get("thermal_coefficient", 1.0))
    return {"mu1": round(mu1, 4), "qsk_kN_m2": qsk, "ce": ce, "ct": ct, "snow_kN_m2": round(mu1 * qsk * ce * ct, 4)}


def seismic_idw(latitude: float, longitude: float, nodes: list[dict[str, float]]) -> dict[str, Any]:
    if not nodes:
        return {"status": "DATI_SISMICI_MANCANTI", "ag_g": None, "f0": None, "tc_s": None}
    weighted: dict[str, float] = {key: 0.0 for key in ("ag_g", "f0", "tc_s")}
    total = 0.0
    for node in nodes:
        distance = math.hypot((latitude - node["lat"]) * 111.0, (longitude - node["lon"]) * 111.0 * math.cos(math.radians(latitude)))
        weight = 1e9 if distance == 0 else 1 / distance
        total += weight
        for key in weighted:
            weighted[key] += float(node[key]) * weight
    return {"status": "VER", **{key: round(value / total, 6) for key, value in weighted.items()}, "method": "IDW 4-nodi / dataset MIT"}


def calculate_structural_case(case: dict[str, Any]) -> dict[str, Any]:
    site = case["site"]
    geometry = case["geometry"]
    mounting = case["mounting"]
    wind = wind_action(site, geometry)
    snow = snow_action(site, geometry)
    seismic = seismic_idw(float(site.get("latitude", 0)), float(site.get("longitude", 0)), site.get("seismic_nodes", []))
    module_area = float(case.get("module_area_m2", 1.95))
    permanent_kg = float(case.get("module_weight_kg", 0)) + float(case.get("structure_weight_kg", 0))
    g1 = permanent_kg * G / 1000 / module_area
    wind_kpa = wind["pressure_kN_m2"]
    snow_kpa = snow["snow_kN_m2"]
    uplift = max(0.0, (1.5 * abs(wind_kpa or 0)) - g1)
    combinations = {
        "SLU_vento_dominante_kN_m2": round(1.3 * g1 + 1.5 * abs(wind_kpa or 0) + 1.5 * 0.5 * (snow_kpa or 0), 4),
        "SLU_neve_dominante_kN_m2": round(1.3 * g1 + 1.5 * (snow_kpa or 0) + 1.5 * 0.6 * abs(wind_kpa or 0), 4),
        "UPLIFT_dimensionante_kN_m2": round(uplift, 4),
    }
    capacity = mounting.get("capacity_kN_m2")
    comparison = {"capacity_kN_m2": capacity, "source": mounting.get("capacity_source", "DA INSERIRE DAL CONFIGURATORE"), "status": "CAPACITA_DA_CONFIGURATORE"}
    if capacity is not None:
        comparison.update({"utilization": round(uplift / float(capacity), 4) if capacity else None, "status": "VERIFICA_INPUT_CONFIGURATORE", "passes": uplift <= float(capacity)})
    return {"stato": STATO, "case_id": case.get("id"), "mounting": mounting, "wind": wind, "snow": snow, "seismic": seismic, "permanent_load_g1_kN_m2": round(g1, 4), "combinations": combinations, "capacity_comparison": comparison, "notes": ["cp = VER: confermare su Circolare 2019/CNR-DT 207.", "La capacita' del montaggio non e' inventata: proviene da K2 Base/InSun o resta da inserire.", "Firma e validazione obbligatorie dello strutturista."]}


def report_svg(result: dict[str, Any]) -> str:
    rows = [
        ("Sistema", result["mounting"].get("system")),
        ("Vento qr", f"{result['wind']['qr_pa']} Pa"),
        ("Vento p", f"{result['wind']['pressure_kN_m2']} kN/m² · cp VER"),
        ("Neve qs", f"{result['snow']['snow_kN_m2']} kN/m²"),
        ("Sisma", f"ag {result['seismic'].get('ag_g')} g · F0 {result['seismic'].get('f0')} · Tc {result['seismic'].get('tc_s')} s"),
        ("UPLIFT", f"{result['combinations']['UPLIFT_dimensionante_kN_m2']} kN/m²"),
        ("Capacità", f"{result['capacity_comparison']['capacity_kN_m2']} kN/m² · {result['capacity_comparison']['status']}"),
    ]
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="500" viewBox="0 0 900 500" font-family="Arial,Helvetica,sans-serif"><rect width="100%" height="100%" fill="white"/>', f'<text x="30" y="35" font-size="20" font-weight="700">D6 · Relazione strutturale · {escape(STATO)}</text>', f'<text x="30" y="60" font-size="12">Caso {escape(str(result["case_id"]))}</text>']
    for index, (label, value) in enumerate(rows):
        y = 105 + index * 42
        out.append(f'<rect data-q100-type="structural-row:{escape(label)}" data-q100-bbox="30,{y - 24},840,28" x="30" y="{y - 24}" width="840" height="28" fill="#f7fafb" stroke="#d7e0e4" stroke-width="1"/>')
        out.append(f'<text x="40" y="{y}" font-size="13" font-weight="700">{escape(label)}</text><text x="230" y="{y}" font-size="13">{escape(str(value))}</text>')
    out.append(f'<text x="30" y="440" font-size="11" fill="#8a4b08">cp = VER · capacità sistema = input configuratore · {escape(STATO)}</text><text x="30" y="462" font-size="11" fill="#555">Il software non firma.</text></svg>')
    return "".join(out)


def export_pdf(svg: str, path: str | Path) -> None:
    from weasyprint import HTML
    HTML(string=svg).write_pdf(str(path))
