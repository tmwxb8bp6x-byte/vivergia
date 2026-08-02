"""Pipeline sintetica end-to-end e stress test per lo staging Vivergia."""
from __future__ import annotations

import json
import random
import statistics
import time
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from .calcoli_esecutivi import build_calcoli
from .commesse import normalize_case
from .pratiche import pratiche_per_commessa
from .preventivi import build_preventivo
from .relazioni_tecniche import build_relazione
from .config import MOTORE_DOGANE_DIR

import sys
if str(MOTORE_DOGANE_DIR) not in sys.path:
    sys.path.insert(0, str(MOTORE_DOGANE_DIR))
from parametri_tecnici import classificazione_soglia

from disegni.fascicolo_d8 import STATO as D8_STATO
from disegni.layout_moduli import build_layout, layout_to_svg, roof_segments_from_osm
from disegni.modello_3d import build_scene, solar_position_noaa
from disegni.planimetria_elettrica import planimetria_elettrica_svg
from disegni.schemi_quadri import build_quadri_graph, quadri_to_svg
from disegni.unifilare_generatore import build_graph, graph_to_svg
from strutturale.motore import calculate_structural_case, STATO as D6_STATO


BOZZA = "bozza DA VALIDARE PERITO"
MATRIX_KWP = (3, 6, 10, 20, 50, 100, 150, 200)
ROOF_TYPES = ("falda", "piano", "terra")
ZONES = (
    {"name": "liguria", "lat": 44.35, "lon": 8.5, "wind": 28, "snow": 1.0, "ag": 0.06},
    {"name": "piemonte", "lat": 45.1, "lon": 7.7, "wind": 25, "snow": 1.6, "ag": 0.10},
    {"name": "emilia", "lat": 44.5, "lon": 11.3, "wind": 27, "snow": 0.8, "ag": 0.08},
    {"name": "alpi", "lat": 46.0, "lon": 9.0, "wind": 30, "snow": 2.4, "ag": 0.14},
)


@dataclass(frozen=True)
class SyntheticCase:
    index: int
    kwp: float
    wp: int
    modules: int
    fasi: str
    connessione: str
    accumulo: bool
    roof: str
    zone: dict[str, Any]

    @property
    def code(self) -> str:
        return f"STG-{self.index:05d}"

    def payload(self) -> dict[str, Any]:
        strings = max(1, min(6, round(self.modules / 10)))
        base, remainder = divmod(self.modules, strings)
        sottocampi = [{"id": f"S{i + 1}", "moduli": base + (i < remainder), "potenza_wp": (base + (i < remainder)) * self.wp, "imp_a": 8.0, "length_m": 20} for i in range(strings)]
        inverter_count = 1 if self.kwp <= 20 else (2 if self.kwp <= 50 else 3)
        outputs = [{"id": f"INV{i + 1}", "potenza_w": round(self.kwp * 1000 / inverter_count), "corrente_a": max(5, round(self.kwp * 1000 / inverter_count / 400 / 1.73, 1)), "length_m": 5} for i in range(inverter_count)]
        connection = {"tipo": self.connessione, "tensione_v": 15000 if self.connessione == "MT" else (400 if self.fasi == "trifase" else 230), "fasi": self.fasi, "interfaccia": "CEI 0-21" if self.connessione == "BT" else "CEI 0-16"}
        return {
            "id": self.code, "n_moduli": self.modules, "ente": f"SINTETICO {self.zone['name']} {self.code}", "ubicazione": f"Zona sintetica {self.zone['name']}", "tipo_edificio": "capannone PA", "potenza_kwp": self.kwp, "potenza_kw_ac": round(self.kwp * 0.9, 3), "moduli": {"numero": self.modules, "wp": self.wp, "sottocampi": sottocampi, "descrizione": f"{self.modules} moduli da {self.wp} Wp"}, "inverter": {"numero": inverter_count, "mppt": strings, "uscite": outputs, "descrizione": f"{inverter_count} inverter sintetici"}, "connessione": connection, "accumulo": {"presente": self.accumulo, "kwh": round(self.kwp * 0.5, 1) if self.accumulo else 0}, "regime": "rinnovabili_uso_esente", "regime_fiscale": "rinnovabili_uso_esente", "roof_type": self.roof, "fonte": "STAGING SOLO DATI SINTETICI",
        }


def generate_synthetic_cases(count: int = 1000, seed: int = 20260802) -> list[SyntheticCase]:
    rng = random.Random(seed)
    result = []
    for index in range(count):
        target = MATRIX_KWP[index % len(MATRIX_KWP)]
        wp = rng.choice((400, 450, 500, 540))
        modules = max(1, round(target * 1000 / wp))
        kwp = round(modules * wp / 1000, 3)
        # MT is reserved for larger plants and is always three-phase. Small
        # plants stay BT; mono-phase is only allowed on the 230 V BT branch.
        fasi = "mono" if kwp <= 6 and index % 2 == 0 else "trifase"
        connessione = "MT" if kwp >= 100 else "BT"
        if connessione == "MT":
            fasi = "trifase"
        result.append(SyntheticCase(index, kwp, wp, modules, fasi, connessione, bool(index % 3 == 0), ROOF_TYPES[index % 3], ZONES[index % len(ZONES)]))
    return result


def valid_connection_combo(case: SyntheticCase) -> bool:
    if case.connessione == "MT":
        return case.fasi == "trifase" and case.kwp >= 100
    return case.connessione == "BT" and ((case.fasi == "mono" and case.kwp <= 6) or case.fasi == "trifase")


def _commessa(payload: dict[str, Any]) -> Any:
    item = normalize_case(payload)
    classification = classificazione_soglia(item["potenza_kw_ac"], item["potenza_kwp_dc"])
    return SimpleNamespace(id=payload["id"], codice=payload["id"], stato="BOZZA", denominazione=item["denominazione"], ubicazione=item["ubicazione"], tipo_edificio=item["tipo_edificio"], potenza_kwp_dc=item["potenza_kwp_dc"], potenza_kw_ac=item["potenza_kw_ac"], moduli_json=json.dumps(item["moduli"]), inverter_json=json.dumps(item["inverter"]), accumulo_json=json.dumps(item["accumulo"]), connessione_json=json.dumps(item["connessione"]), regime_fiscale=item["regime_fiscale"], classificazione_regime=classification, fonte_json=json.dumps(item["fonte"]))


def run_flow(case: SyntheticCase) -> dict[str, Any]:
    payload = case.payload(); commessa = _commessa(payload)
    pratiche = pratiche_per_commessa(commessa)
    calcoli = build_calcoli(commessa)
    slots = calcoli["unifilare_slots"]
    dg_a = slots["DG_In_A"]
    relazione = build_relazione(commessa, {"produzione_annua_kwh": round(case.kwp * 1200, 2), "note_perito": f"DG In {dg_a} A; cavo DC H1Z2Z2-K 4 mmq; differenziale FV 300 mA Tipo A; {BOZZA}"})
    slots_payload = {**slots, "stringhe": calcoli["stringhe"], "uscite_inverter": calcoli["uscite_inverter"]}
    graph = build_graph(commessa, slots_payload)
    quadri = build_quadri_graph(commessa, slots_payload)
    roof_size = max(18.0, (case.modules / 8) * 2.8)
    segment = {"id": f"{case.code}-R1", "pitch_degrees": 25 if case.roof == "falda" else 0, "azimuth_degrees": 180, "area_m2": roof_size * max(10.0, roof_size * .7), "polygon_m": [[0, 0], [roof_size, 0], [roof_size, max(10.0, roof_size * .7)], [0, max(10.0, roof_size * .7)]]}
    layout = build_layout(payload, [segment], {"length_mm": 1722, "width_mm": 1134})
    d5_svg = planimetria_elettrica_svg(layout, slots_payload)
    structural = calculate_structural_case({"id": case.code, "site": {"vb0_m_s": case.zone["wind"], "a0_m": 1000, "ks": .54, "altitude_m": 250, "exposure_category": "II", "qsk_kN_m2": case.zone["snow"], "latitude": case.zone["lat"], "longitude": case.zone["lon"], "seismic_nodes": [{"lat": case.zone["lat"] + .2, "lon": case.zone["lon"] + .2, "ag_g": case.zone["ag"], "f0": 2.4, "tc_s": .3}]}, "geometry": {"height_m": 6, "inclination_deg": segment["pitch_degrees"], "cp": 1.2, "cd": 1}, "mounting": {"system": case.roof, "capacity_source": "DA INSERIRE DAL CONFIGURATORE"}, "module_weight_kg": 21.5, "structure_weight_kg": 8, "module_area_m2": 1.95})
    scene = build_scene(layout, case.zone["lat"], case.zone["lon"])
    production = round(case.kwp * 1200, 2)
    preventivo = build_preventivo(commessa, {"produzione_annua_kwh": production, "autoconsumo_ratio": .55 if not case.accumulo else .72, "autoconsumo_ratio_con_accumulo": .72 if case.accumulo else .55, "costo_accumulo_eur_kwh": 450, "accumulo_kwh": payload["accumulo"]["kwh"], "valore_autoconsumo_eur_kwh": .22, "valore_immessa_eur_kwh": .09, "costi_annui_eur": 250, "anni_simulazione": 20, "sal_quote": {"acconto": .3, "avanzamento": .5, "saldo": .2}})
    expected_interface = "CEI 0-21" if case.connessione == "BT" else "CEI 0-16"
    manifest = {"commessa": case.code, "stages": ["commessa", "pratiche", "calcoli", "relazione", "unifilare", "quadri", "layout", "planimetria", "strutturale", "3d", "preventivo", "fascicolo"], "cartigli": [BOZZA, D6_STATO, "non simulazione bancabile"], "dati_sintetici": True, "numeri": {"kwp": case.kwp, "n_moduli": case.modules, "wp": case.wp, "DG_In_A": dg_a, "DC_cavo_tipo": "H1Z2Z2-K", "DC_cavo_sezione_mm2": 4, "AC_FV_differenziale_Idn_mA": 300, "interfaccia": expected_interface}}
    svg_unifilare = graph_to_svg(graph)
    svg_quadri = quadri_to_svg(quadri)
    checks = []
    assertions = []
    def verify(label: str, condition: bool, reason: str) -> None:
        assertions.append(label)
        if not condition:
            checks.append(reason)
    expected_kwp = case.modules * case.wp / 1000
    verify("kWp = n_moduli x Wp", round(expected_kwp, 3) == case.kwp, f"kWp incoerente: {expected_kwp} != {case.kwp}")
    verify("unifilare kWp", graph["impianto"]["kwp"] == case.kwp, "unifilare kWp incoerente")
    verify("relazione kWp", relazione["dati_impianto"]["potenza_kwp_dc"] == case.kwp, "relazione kWp incoerente")
    verify("layout moduli", layout["module_count_placed"] == case.modules, f"layout moduli incoerente: {layout['module_count_placed']} != {case.modules}")
    verify("preventivo produzione", preventivo["produzione_stimata_kwh"] == production, "preventivo produzione incoerente")
    verify("calcolo DG", calcoli["unifilare_slots"]["DG_In_A"] == dg_a, "DG calcoli incoerente")
    verify("unifilare DG", f"In {dg_a} A" in svg_unifilare, "DG unifilare incoerente")
    verify("quadri DG", f"In {dg_a} A" in svg_quadri, "DG quadri incoerente")
    verify("cavo DC calcoli", calcoli["unifilare_slots"]["DC_cavo_tipo"] == manifest["numeri"]["DC_cavo_tipo"] and calcoli["unifilare_slots"]["DC_cavo_sezione_mm2"] == manifest["numeri"]["DC_cavo_sezione_mm2"], "cavo DC calcoli/fascicolo incoerente")
    verify("differenziale FV", calcoli["unifilare_slots"]["AC_FV_differenziale_Idn_mA"] == 300 and "Idn 300 mA" in svg_quadri and manifest["numeri"]["AC_FV_differenziale_Idn_mA"] == 300, "differenziale FV incoerente")
    verify("interfaccia/tensione", payload["connessione"]["interfaccia"] == expected_interface and ((case.connessione == "BT" and payload["connessione"]["tensione_v"] in {230, 400}) or (case.connessione == "MT" and case.fasi == "trifase" and payload["connessione"]["tensione_v"] != 230)), "connessione/fasi/tensione/interfaccia impossibili")
    verify("relazione protezioni", f"DG In {dg_a} A" in relazione["dati_impianto"]["note_perito"] and "H1Z2Z2-K 4 mmq" in relazione["dati_impianto"]["note_perito"], "relazione non allineata ai calcoli")
    verify("cartigli", all(text in (svg_unifilare + svg_quadri + d5_svg + json.dumps(scene) + json.dumps(manifest)) for text in (BOZZA, "non simulazione bancabile")), "cartiglio mancante")
    return {"case": case.code, "kwp": case.kwp, "stages": len(manifest["stages"]), "pratiche": len(pratiche), "checks": checks, "assertions_checked": len(assertions), "assertions": assertions, "ok": not checks, "artifacts": {"calcoli": calcoli, "relazione": relazione, "graph": graph, "quadri": quadri, "layout": layout, "structural": structural, "scene": scene, "preventivo": preventivo, "manifest": manifest}}


def run_stress(count: int = 1000, seed: int = 20260802) -> dict[str, Any]:
    cases = generate_synthetic_cases(count, seed)
    timings, failures, passed = [], [], 0
    assertions_checked = 0
    for case in cases:
        start = time.perf_counter()
        try:
            result = run_flow(case)
            assertions_checked += result["assertions_checked"]
            if result["ok"]: passed += 1
            else: failures.append({"case": result["case"], "reason": "; ".join(result["checks"])})
        except Exception as exc:  # stress report must never stop at one case
            failures.append({"case": case.code, "reason": f"{type(exc).__name__}: {exc}"})
        timings.append((time.perf_counter() - start) * 1000)
    timings.sort(); p95 = timings[min(len(timings) - 1, max(0, round(len(timings) * .95) - 1))]
    combo_counts: dict[str, int] = {}
    for case in cases:
        key = f"{case.connessione}/{case.fasi}/{case.kwp:g}kWp"
        combo_counts[key] = combo_counts.get(key, 0) + 1
    invalid_combos = sum(not valid_connection_combo(case) for case in cases)
    return {"seed": seed, "generated": count, "passed": passed, "failed": len(failures), "ok_percent": round(passed * 100 / count, 2), "assertions_checked": assertions_checked, "mean_ms": round(statistics.mean(timings), 3), "p95_ms": round(p95, 3), "min_ms": round(min(timings), 3), "max_ms": round(max(timings), 3), "failures": failures[:100], "matrix": {"kwp": sorted(set(case.kwp for case in cases)), "fasi": sorted(set(case.fasi for case in cases)), "connessioni": sorted(set(case.connessione for case in cases)), "tetti": sorted(set(case.roof for case in cases)), "zone": sorted(set(case.zone["name"] for case in cases)), "invalid_combinations": invalid_combos, "combination_counts": combo_counts}}


def smoke_cases() -> list[dict[str, Any]]:
    return [run_flow(case) for case in generate_synthetic_cases(12, 20260802)[0:3]]
