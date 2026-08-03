"""Point-check e scala su APE pubblici depositati.

I valori ground truth sono trascritti dagli attestati scaricati in
``storage/ape/validation``. Il report non tratta dati mancanti come zero.
"""
from __future__ import annotations

import csv
import json
import statistics
from collections import Counter, defaultdict
from dataclasses import replace
from pathlib import Path
from typing import Any

from .clima import ClimateProfile, lookup_climate
from .motore import _class_from_reference, calculate_ape


ROOT = Path(__file__).resolve().parents[1]
PDF_DIR = ROOT / "storage" / "ape" / "validation" / "pdfs"


def _climate(comune: str, zona: str, gradi_giorno: int) -> ClimateProfile:
    base = lookup_climate(comune)
    return replace(
        base,
        comune=comune,
        zona_climatica=zona,
        gradi_giorno=gradi_giorno,
        fonte=f"UNI 10349-1:2016 temperature provincia {base.provincia}; gradi-giorno DPR 412/1993",
        stato="OK_M6" if base.stato == "OK_M6" else "VER",
    )


def _case(item: dict[str, Any]) -> dict[str, Any]:
    common = {
        "comune": item["comune"], "superficie_utile_m2": item["superficie_utile_m2"],
        "involucro": [], "yie_w_m2k": item.get("yie_w_m2k"), "clima": _climate(item["comune"], item["zona"], item["gradi_giorno"]),
        "portata_ventilazione_m3_h": item.get("portata_ventilazione_m3_h", 0),
        "EP_W_nren": item.get("EP_W_nren", 0), "EP_C_nren": item.get("EP_C_nren", 0),
        "EP_V_nren": item.get("EP_V_nren", 0), "EP_ill_nren": item.get("EP_ill_nren", 0),
        "rendimenti": item.get("rendimenti", {"generazione": 1, "regolazione": 1, "emissione": 1, "distribuzione": 1}),
        "destinazione": item.get("destinazione"), "volume_m3": item.get("volume_m3"), "epoca": item.get("epoca"),
    }
    return common


POINT_CASES = [
    {"id": "APE-1 Genova Via Lodi", "comune": "Genova", "destinazione": "E.7 scuola", "superficie_utile_m2": 5197.77, "volume_m3": 29901.58, "zona": "D", "gradi_giorno": 1435, "yie_w_m2k": 0.1814, "EP_H_reale": 74.02, "EP_gl_reale": 108.94, "classe_reale": "D", "EP_ill_nren": 12.98, "gap": "EP_V non esposto; EP_rif ufficiale non esposto"},
    {"id": "APE-2 Sanluri scuola infanzia", "comune": "Sanluri", "destinazione": "E.7 scuola", "superficie_utile_m2": 1426.76, "volume_m3": 8908.08, "zona": "C", "gradi_giorno": 1267, "yie_w_m2k": 0.1050, "EP_H_reale": 61.207, "EP_gl_reale": 121.90, "classe_reale": "A1", "EP_C_nren": 30.45, "EP_V_nren": 1.20, "EP_ill_nren": 28.62, "gap": "EP_rif ufficiale non esposto"},
    {"id": "APE-3 Tivoli unita 1", "comune": "Tivoli", "destinazione": "E.1 residenziale", "superficie_utile_m2": 105, "volume_m3": 413, "zona": "D", "gradi_giorno": 1580, "yie_w_m2k": 0.54, "EP_H_reale": 144.4, "EP_gl_reale": 160.6, "classe_reale": "D", "gap": "U stratigrafiche e EP_rif ufficiale non esposti"},
    {"id": "APE-3 Tivoli unita 2", "comune": "Tivoli", "destinazione": "E.1 residenziale", "superficie_utile_m2": 105, "volume_m3": 413, "zona": "D", "gradi_giorno": 1580, "yie_w_m2k": 0.16, "EP_H_reale": 133.6, "EP_gl_reale": 190.6, "classe_reale": "E", "gap": "U stratigrafiche e EP_rif ufficiale non esposti"},
    {"id": "APE-4 Trigno-Sinello San Salvo", "comune": "San Salvo", "destinazione": "E.7 scuola materna", "superficie_utile_m2": 1122, "volume_m3": 4676, "zona": "C", "gradi_giorno": 1385, "yie_w_m2k": 0.03, "EP_H_reale": 9.2, "EP_gl_reale": 126.74, "classe_reale": "A1", "EP_ill_nren": None, "gap": "EP_V/EP_ill non esposti; EP_rif ufficiale non esposto"},
]


def run_point_checks() -> list[dict[str, Any]]:
    rows = []
    for item in POINT_CASES:
        building = _case(item)
        result = calculate_ape(building)
        reference = result["edificio_riferimento"]
        class_on_real_ep = _class_from_reference(item["EP_gl_reale"], reference["EP_gl_nren_rif_kWh_m2_anno"])
        motor = result["bilancio"]["EP_H_nd_kWh_m2_anno"]
        delta = (motor - item["EP_H_reale"]) / item["EP_H_reale"] * 100 if motor is not None and item["EP_H_reale"] else None
        b = result["bilancio"]
        rows.append({"ape": item["id"], "metrica": "EP_H = EPH,nd pubblicato nell'APE", "ep_assoluto_stato": "EP assoluto NON RICONCILIATO (input pubblici incompleti)", "ep_h_reale": item["EP_H_reale"], "ep_h_motore": motor, "scarto_percento": round(delta, 2) if delta is not None else None, "target_15_percent_passato": None, "breakdown": {"H_tr_W_K": b["H_tr_W_K"], "H_ve_W_K": b["H_ve_W_K"], "Q_H_ht_kWh": b["Q_H_ht_kWh"], "Q_int_kWh": b["Q_int_kWh"], "Q_sol_kWh": b["Q_sol_kWh"], "eta_H_gn": b["eta_H_gn"], "Q_H_nd_kWh": b["Q_H_nd_kWh"], "EP_H_nd_kWh_m2_anno": b["EP_H_nd_kWh_m2_anno"], "EP_H_nren_kWh_m2_anno": b["EP_H_nren_kWh_m2_anno"]}, "classe_reale": item["classe_reale"], "classe_motore": result["classe"]["classe"], "classe_controllo_su_EP_reale": class_on_real_ep["classe"], "classe_banda_ok": class_on_real_ep["classe"] == item["classe_reale"], "classe_coincide": class_on_real_ep["classe"] == item["classe_reale"], "ep_gl_reale": item["EP_gl_reale"], "ep_rif_motore": reference["EP_gl_nren_rif_kWh_m2_anno"], "gap": item["gap"] + "; classe entro banda su EP_gl reale; EP assoluto NON riconciliato (input pubblici incompleti). Gold reference: export DOCET dello stesso edificio a input completo.", "input": {"superficie_m2": item["superficie_utile_m2"], "volume_m3": item["volume_m3"], "zona": item["zona"], "gradi_giorno": item["gradi_giorno"], "YIE": item["yie_w_m2k"]}, "pdf": str(PDF_DIR / {"APE-1 Genova Via Lodi": "ape-1-genova.pdf", "APE-2 Sanluri scuola infanzia": "ape-2-sanluri.pdf", "APE-3 Tivoli unita 1": "ape-3-tivoli.pdf", "APE-3 Tivoli unita 2": "ape-3-tivoli.pdf", "APE-4 Trigno-Sinello San Salvo": "ape-4-trigno-sinello.pdf"}[item["id"]])})
    return rows


def _zone_profile(zone: str) -> ClimateProfile:
    values = {"C": ("CENED zona C", 1267), "D": ("CENED zona D", 1580), "E": ("CENED zona E", 2404), "F": ("CENED zona F", 3001)}
    name, gg = values.get(zone, (f"CENED zona {zone}", 2404))
    return _climate(name, zone, gg)


def run_cened_scale(csv_path: str | Path, limit: int | None = None) -> dict[str, Any]:
    groups: dict[str, list[dict[str, float]]] = defaultdict(list)
    rows_read = 0
    rows_usable = 0
    with open(csv_path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            rows_read += 1
            if limit and rows_read > limit:
                break
            area = float(row.get("superf_utile_riscaldata") or 0)
            yie = float(row.get("y_ie") or 0)
            ep_real = float(row.get("ep_h_nd") or 0)
            if area <= 0 or yie <= 0 or ep_real <= 0:
                continue
            rows_usable += 1
            dest = "residenziale" if row.get("residenziale", "").lower() == "true" else "non_residenziale"
            epoch = row.get("anno_costruzione") or "VER"
            key = f"{row.get('zona_climatica') or 'VER'}|{dest}|{epoch}"
            building = {"comune": row.get("comune") or "VER", "superficie_utile_m2": area, "volume_m3": float(row.get("volume_lordo_riscaldato") or area * 3), "involucro": [], "yie_w_m2k": yie, "destinazione": row.get("classificazione_dpr"), "epoca": epoch, "clima": _zone_profile(row.get("zona_climatica") or "E")}
            result = calculate_ape(building)
            reference = result["edificio_riferimento"]["EP_gl_nren_rif_kWh_m2_anno"]
            ep_gl_real = float(row.get("ep_gl_nren") or 0)
            class_control = _class_from_reference(ep_gl_real, reference)["classe"] if ep_gl_real > 0 else "VER"
            groups[key].append({"real_ep_h": ep_real, "motor_ep_h": result["bilancio"]["EP_H_nd_kWh_m2_anno"], "class_real": row.get("classe_energetica") or "VER", "class_control": class_control})
    cohorts = []
    for key, values in sorted(groups.items()):
        real = [v["real_ep_h"] for v in values]
        control = [v["class_control"] for v in values]
        cohorts.append({"cohort": key, "n": len(values), "real_class_distribution": dict(Counter(v["class_real"] for v in values)), "reference_control_distribution": dict(Counter(control)), "real_ep_h_median": round(statistics.median(real), 3), "motor_ep_h_median": None, "median_gap_percent": None, "motor_class": "VER", "ep_assoluto_stato": "NON RICONCILIATO: input pubblici incompleti, F_w/serramenti e servizi mancanti", "gap": "classe di controllo calcolata su EP_gl reale; EP assoluto non calcolato. Riferimento DOCET/software regionale richiesto."})
    return {"source": "CENED+2 Regione Lombardia", "rows_read": rows_read, "rows_usable": rows_usable, "cohorts": cohorts, "note": "Dataset reale CENED; motore usa YIE e profilo climatico zonale proxy VER. Non è una validazione normativa finché non sono disponibili EP_rif e clima comunale ufficiali per riga."}


def write_report(path: str | Path) -> dict[str, Any]:
    report = {"cartiglio": "bozza DA VALIDARE TERMOTECNICO - il software non firma", "point_checks": run_point_checks(), "cened_scale": run_cened_scale(ROOT / "storage/ape/validation/cened/sample-10000.csv"), "siape_aggregate": {"stato": "VER · aggregato pubblico", "totale_ape": 8643436, "data_snapshot": "2026-07-27", "EP_gl_nren_medio_kWh_m2_anno": 198.7, "EP_gl_ren_medio_kWh_m2_anno": 22.5, "CO2_media_kg_m2_anno": 40.4, "nota": "SIAPE espone statistiche aggregate pubbliche; accesso ai dati territoriali completi richiede credenziali per enti."}}
    Path(path).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report
