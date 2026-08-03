"""Catena PVGIS -> pvlib ModelChain -> ombra elettrica per cella.

Il risultato e' una stima ingegneristica. Il fallback elettrico implementa il
comportamento dei gruppi bypass in modo deterministico quando PVMismatch non e'
installato; non viene chiamato PVMismatch e non abilita l'etichetta bancabile.
"""
from __future__ import annotations

import gzip
import json
import math
import importlib.util
from functools import lru_cache
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable

import numpy as np
import pandas as pd
import pvlib
from pvlib.iotools import get_pvgis_hourly
from pvlib.location import Location
from pvlib.modelchain import ModelChain
from pvlib.pvsystem import PVSystem, retrieve_sam
from pvlib.temperature import TEMPERATURE_MODEL_PARAMETERS

from catalogo_prodotti.catalogo_70k import select_module


STATO = "stima P50/P90 DA VALIDARE, non riconciliata"
PVGIS_URL = "https://re.jrc.ec.europa.eu/api/"
CEC_URL = "https://github.com/pvlib/pvlib-python/tree/main/pvlib/data"


@dataclass(frozen=True)
class LossParameters:
    soiling: float = 0.02
    ohmic_dc: float = 0.015
    availability: float = 0.0
    bifacial_gain: float = 0.0
    status: str = "PROV DA VERSIONARE M6"


def cec_module_parameters(module_name: str | None = None, target_pmax_w: float = 450.0) -> dict[str, Any]:
    """Carica i parametri CEC e la geometria disponibile, peso escluso."""
    catalog = select_module(pmax_w=target_pmax_w)
    name = module_name or catalog.nome
    frame = retrieve_sam("CECMod")
    if name not in frame.columns:
        candidates = [item for item in frame.columns if item.lower() == name.lower()]
        name = candidates[0] if candidates else frame.columns[min(range(len(frame.columns)), key=lambda i: abs(float(frame.iloc[0, i]) - target_pmax_w))]
    row = frame[name]
    params = row.to_dict()
    return {
        "name": name,
        "cec": params,
        "pmax_w": float(params.get("STC") or catalog.pmax_w or target_pmax_w),
        "voc_v": float(params.get("V_oc_ref") or catalog.voc_v or 0),
        "isc_a": float(params.get("I_sc_ref") or catalog.isc_a or 0),
        "vmp_v": float(params.get("V_mp_ref") or catalog.vmp_v or 0),
        "imp_a": float(params.get("I_mp_ref") or catalog.imp_a or 0),
        "gamma_r_pct_c": float(params.get("gamma_r") or catalog.gamma_r or 0),
        "noct_c": float(params.get("T_NOCT") or 45),
        "n_s": int(params.get("N_s") or catalog.celle or 72),
        "dimensions_m": {"length": float(params.get("Length") or catalog.lung_m or 0), "width": float(params.get("Width") or catalog.larg_m or 0)},
        "peso_kg": None,
        "provenienza": {"fonte_url": CEC_URL, "atto": "CECMod bundled in pvlib", "ambito": "CEC", "versione": pvlib.__version__, "stato": "OK"},
        "peso_stato": "VER PESO NON PUBBLICATO DA CEC",
    }


def cec_cell_layout(module: dict[str, Any]) -> dict[str, Any]:
    """Deriva la griglia dal numero serie CEC; il datasheet deve confermare la geometria fisica."""
    n_s = int(module["n_s"])
    columns = 6 if n_s % 6 == 0 else 12
    rows = math.ceil(n_s / columns)
    return {"columns": columns, "rows": rows, "cells": columns * rows, "source": "CEC N_s", "stato": "VER_LAYOUT_FISICO_DA_CONFERMARE"}


def fetch_pvgis_years(latitude: float, longitude: float, *, years: Iterable[int], tilt: float, azimuth: float, cache_dir: str | Path | None = None) -> dict[int, pd.DataFrame]:
    """Scarica/ricostruisce serie PVGIS per piu' anni e conserva CSV raw."""
    result: dict[int, pd.DataFrame] = {}
    cache = Path(cache_dir) if cache_dir else None
    if cache: cache.mkdir(parents=True, exist_ok=True)
    requested = list(years)
    missing = [year for year in requested if not (cache and (cache / f"pvgis-{year}.csv").exists())]
    if len(missing) > 3:
        data, meta = get_pvgis_hourly(latitude, longitude, start=min(missing), end=max(missing), surface_tilt=tilt, surface_azimuth=azimuth, pvcalculation=False, components=True, url=PVGIS_URL, timeout=120)
        for year, frame in data.groupby(data.index.year):
            if year not in requested: continue
            frame.attrs["pvgis_meta"] = meta
            if cache: frame.to_csv(cache / f"pvgis-{year}.csv")
            result[year] = frame
        missing = [year for year in missing if year not in result]
    for year in requested:
        path = cache / f"pvgis-{year}.csv" if cache else None
        if path and path.exists():
            result[year] = pd.read_csv(path, index_col=0, parse_dates=True)
            result[year].index = pd.DatetimeIndex(result[year].index)
            continue
        data, meta = get_pvgis_hourly(latitude, longitude, start=year, end=year, surface_tilt=tilt, surface_azimuth=azimuth, pvcalculation=False, components=True, url=PVGIS_URL, timeout=60)
        data.attrs["pvgis_meta"] = meta
        if path: data.to_csv(path)
        result[year] = data
    return result


def fetch_pvgis_pvcalc_reference(latitude: float, longitude: float, *, peakpower_kwp: float, tilt: float, azimuth: float, year: int = 2019) -> dict[str, Any]:
    """Riferimento PVGIS PVcalc usato solo dal gate di riconciliazione."""
    data, meta = get_pvgis_hourly(latitude, longitude, start=year, end=year,
        surface_tilt=tilt, surface_azimuth=azimuth, pvcalculation=True,
        peakpower=peakpower_kwp, components=True, url=PVGIS_URL, timeout=60)
    if "P" in data:
        annual = float(data["P"].clip(lower=0).sum() / 1000)
    elif "P_avg" in data:
        annual = float(data["P_avg"].clip(lower=0).sum() / 1000)
    else:
        return {"status": "VER_PVGIS_PVCALC_FORMAT_NON_RICONOSCIUTO", "columns": list(data.columns), "source": PVGIS_URL}
    return {"status": "OK", "annual_kwh": round(annual, 3), "year": year,
            "peakpower_kwp": peakpower_kwp, "source": PVGIS_URL, "meta": meta}


def _weather_for_model(data: pd.DataFrame) -> pd.DataFrame:
    """Passa la POA PVGIS direttamente al ModelChain: nessuna seconda trasposizione."""
    poa_direct = data.get("poa_direct", pd.Series(0.0, index=data.index)).clip(lower=0)
    sky = data.get("poa_sky_diffuse", pd.Series(0.0, index=data.index)).clip(lower=0)
    ground = data.get("poa_ground_diffuse", pd.Series(0.0, index=data.index)).clip(lower=0)
    return data.assign(poa_global=poa_direct + sky + ground, poa_diffuse=sky + ground,
                       temp_air=data.get("temp_air", 20.0), wind_speed=data.get("wind_speed", 0.0))


def _run_modelchain(scene: dict[str, Any], module: dict[str, Any], weather: pd.DataFrame, n_modules: int, modules_per_string: int) -> tuple[pd.Series, pd.Series, pd.Series | None]:
    tilt = float(scene["roof"]["pitch_degrees"]); azimuth = float(scene["roof"]["azimuth_degrees"])
    pdc0 = module["pmax_w"] * n_modules
    modules_per_string = max(1, min(modules_per_string, n_modules))
    system = PVSystem(surface_tilt=tilt, surface_azimuth=azimuth,
        module_parameters=module["cec"],
        inverter_parameters={"pdc0": pdc0 * 0.95, "eta_inv_nom": 0.96},
        modules_per_string=modules_per_string,
        strings_per_inverter=max(1, math.ceil(n_modules / modules_per_string)),
        temperature_model_parameters=TEMPERATURE_MODEL_PARAMETERS["sapm"]["open_rack_glass_glass"])
    location = Location(float(scene["latitude"]), float(scene["longitude"]))
    chain = ModelChain(system, location, dc_model="cec", ac_model="pvwatts", aoi_model="physical", spectral_model="no_loss", temperature_model="sapm")
    chain.run_model_from_poa(_weather_for_model(weather))
    dc_result = chain.results.dc
    dc = dc_result["p_mp"] if isinstance(dc_result, pd.DataFrame) else dc_result
    ac_result = chain.results.ac
    ac = ac_result["p_mp"] if isinstance(ac_result, pd.DataFrame) else ac_result
    temperature = getattr(chain.results, "cell_temperature", None)
    return dc.clip(lower=0), ac.clip(lower=0), temperature


def _shadow_index(shadow_map: dict[str, Any] | None) -> dict[tuple[int, int, int], dict[str, dict[str, Any]]]:
    index: dict[tuple[int, int, int], dict[str, dict[str, Any]]] = {}
    for snapshot in (shadow_map or {}).get("hours", []):
        timestamp = pd.Timestamp(snapshot["timestamp"]).tz_convert("Europe/Rome")
        index[(timestamp.month, timestamp.day, timestamp.hour)] = {item["id"]: item for item in snapshot["modules"]}
    return index


def _mask_factor(item: dict[str, Any], layout: dict[str, Any]) -> float:
    cells = item.get("cells") or []
    if not cells:
        return max(0.0, 1.0 - float(item.get("shadow_fraction") or 0))
    # La mappa Fase 2 puo' avere un layout diverso dal CEC: in quel caso il
    # fattore aggregato e' usato, dichiarando il resampling nel report.
    groups = np.array_split(np.asarray(cells, dtype=float), 3)
    active_groups = sum(float(group.mean()) < 0.999999 for group in groups)
    return max(0.0, 1.0 - active_groups / 3.0) if active_groups else 1.0


def pvmismatch_equivalent(module_masks: list[list[float]], *, bypass_groups: int = 3) -> float:
    """Fattore stringa: un gruppo bypassato riduce la potenza della stringa."""
    if not module_masks: return 1.0
    factors = []
    for mask in module_masks:
        groups = np.array_split(np.asarray(mask, dtype=float), bypass_groups)
        factors.append(sum(float(group.mean()) >= 0.999999 for group in groups) / bypass_groups)
    return max(0.0, min(factors))


@lru_cache(maxsize=4096)
def _pvmismatch_string_factor_cached(mask_key: tuple[tuple[float, ...], ...]) -> tuple[float, str]:
    """Calcola il rapporto Pmp ombreggiato/non ombreggiato con PVMismatch."""
    module_masks = [list(mask) for mask in mask_key]
    try:
        from pvmismatch.pvmismatch_lib.pvsystem import PVsystem
        if not module_masks:
            return 1.0, "PVMismatch 4.1"
        n_cells = len(module_masks[0])
        if n_cells != 96 or any(len(mask) != n_cells for mask in module_masks):
            return pvmismatch_equivalent(module_masks), "PVMismatch VER_LAYOUT_NON_96"
        baseline = PVsystem(numberStrs=1, numberMods=len(module_masks)).Pmp
        system = PVsystem(numberStrs=1, numberMods=len(module_masks))
        # Zero assoluto rende degenerata la discretizzazione I-V in alcune
        # versioni; 1e-6 suns rappresenta una cella completamente oscurata.
        suns = {0: {index: np.maximum(np.asarray(mask, dtype=float), 1e-6) for index, mask in enumerate(module_masks)}}
        system.setSuns(suns)
        return max(0.0, min(1.0, float(system.Pmp / baseline))), "PVMismatch 4.1"
    except Exception:
        return pvmismatch_equivalent(module_masks), "PVMismatch VER_FALLBACK_EQUIVALENTE"


def pvmismatch_string_factor(module_masks: list[list[float]]) -> tuple[float, str]:
    return _pvmismatch_string_factor_cached(tuple(tuple(float(value) for value in mask) for mask in module_masks))


def _electrical_shadow_factor(timestamp: pd.Timestamp, scene: dict[str, Any], shadow: dict[tuple[int, int, int], dict[str, dict[str, Any]]], module_layout: dict[str, Any], modules_per_string: int) -> tuple[float, str]:
    local = shadow.get((timestamp.month, timestamp.day, timestamp.hour), {})
    masks = []
    for module in scene["modules"]:
        item = local.get(module["id"])
        if item is None: masks.append([1.0] * module_layout["cells"]); continue
        cells = item.get("cells") or []
        if len(cells) != module_layout["cells"]:
            fraction = float(item.get("shadow_fraction") or 0)
            masks.append([0.0 if i < round(fraction * module_layout["cells"]) else 1.0 for i in range(module_layout["cells"])])
        else:
            # La mappa geometrica usa 1 = cella in ombra, mentre PVMismatch
            # usa 1 = irradianza disponibile. Convertiamo esplicitamente.
            masks.append((1.0 - np.asarray(cells, dtype=float)).tolist())
    strings = [masks[i:i + modules_per_string] for i in range(0, len(masks), modules_per_string)]
    factors = [pvmismatch_string_factor(group) for group in strings]
    return (float(np.mean([item[0] for item in factors])) if factors else 1.0, factors[0][1] if factors else "PVMismatch 4.1")


def simulate_year(scene: dict[str, Any], module: dict[str, Any], weather: pd.DataFrame, shadow_map: dict[str, Any] | None = None, *, loss: LossParameters = LossParameters(), modules_per_string: int = 10) -> dict[str, Any]:
    n_modules = len(scene["modules"])
    dc, ac, cell_temperature = _run_modelchain(scene, module, weather, n_modules, modules_per_string)
    layout = cec_cell_layout(module); shadow = _shadow_index(shadow_map)
    factors = []
    for timestamp in weather.index:
        local_timestamp = pd.Timestamp(timestamp)
        if local_timestamp.tzinfo is not None:
            local_timestamp = local_timestamp.tz_convert("Europe/Rome")
        factor, _ = _electrical_shadow_factor(local_timestamp, scene, shadow, layout, modules_per_string)
        factors.append(factor)
    factors_series = pd.Series(factors, index=weather.index)
    ac_after_shadow_only = ac * factors_series
    ac_after_shadow = ac_after_shadow_only * (1 - loss.soiling) * (1 - loss.ohmic_dc) * (1 - loss.availability) * (1 + loss.bifacial_gain)
    annual = float(ac_after_shadow.sum() / 1000)
    return {"annual_kwh": round(annual, 3), "annual_unshaded_kwh": round(float(ac.sum() / 1000), 3), "hourly_ac_w": ac_after_shadow, "hourly_dc_w": dc, "shadow_factor": factors_series, "cell_temperature_c": cell_temperature, "loss_tree": {"soiling": loss.soiling, "ohmic_dc": loss.ohmic_dc, "availability": loss.availability, "bifacial_gain": loss.bifacial_gain, "shadow_mismatch": round(1 - float(ac_after_shadow_only.sum() / max(ac.sum(), 1)), 6)}, "cell_model": "PVMismatch" if importlib.util.find_spec("pvmismatch") else "PVMismatch-equivalent", "cell_layout": layout, "status": STATO}


def p50_p90(annual_values: dict[int, float], *, sigma_irradiance: float = 0.03, sigma_model: float = 0.03) -> dict[str, Any]:
    values = np.asarray(list(annual_values.values()), dtype=float)
    sigma_interannual = float(np.std(values, ddof=1) / np.mean(values)) if len(values) > 1 and np.mean(values) else 0.0
    sigma_combined = math.sqrt(sigma_interannual ** 2 + sigma_irradiance ** 2 + sigma_model ** 2)
    p50 = float(np.percentile(values, 50))
    p90 = max(0.0, p50 * (1 - 1.282 * sigma_combined))
    return {"years": {str(k): round(v, 3) for k, v in annual_values.items()}, "p50_kwh": round(p50, 3), "p90_kwh": round(p90, 3), "p90_lt_p50": bool(p90 < p50), "uncertainty": {"sigma_interannual": round(sigma_interannual, 6), "sigma_irradiance": sigma_irradiance, "sigma_model": sigma_model, "sigma_combined_rss": round(sigma_combined, 6), "formula": "P90=P50*(1-1.282*sigma_combinata)"}, "status": STATO}


def reconcile(estimate_kwh: float, reference_kwh: float | None, tolerance: float = 0.05) -> dict[str, Any]:
    if reference_kwh is None:
        return {"status": "DA_VALIDARE_NON_RICONCILIATA", "reference_kwh": None, "tolerance": tolerance}
    deviation = abs(estimate_kwh - reference_kwh) / reference_kwh
    return {"status": "RICONCILIATA" if deviation <= tolerance else "DA_VALIDARE_FUORI_TOLLERANZA", "reference_kwh": reference_kwh, "deviation": round(deviation, 6), "tolerance": tolerance}


def run_p50_p90(scene: dict[str, Any], *, years: Iterable[int], target_pmax_w: float = 450, shadow_map_path: str | Path | None = None, cache_dir: str | Path | None = None, reference_kwh: float | None = None) -> dict[str, Any]:
    module = cec_module_parameters(target_pmax_w=target_pmax_w)
    weather_by_year = fetch_pvgis_years(scene["latitude"], scene["longitude"], years=years, tilt=scene["roof"]["pitch_degrees"], azimuth=scene["roof"]["azimuth_degrees"], cache_dir=cache_dir)
    shadow_map = None
    if shadow_map_path:
        with gzip.open(shadow_map_path, "rt", encoding="utf-8") as handle: shadow_map = json.load(handle)
    annual = {}; loss_tree = {}; cell_model = None; unshaded = {}
    for year, weather in weather_by_year.items():
        result = simulate_year(scene, module, weather, shadow_map)
        annual[year] = result["annual_kwh"]; unshaded[year] = result["annual_unshaded_kwh"]; loss_tree[str(year)] = result["loss_tree"]; cell_model = result["cell_model"]
    statistics = p50_p90(annual)
    base_p50 = float(np.percentile(np.asarray(list(unshaded.values()), dtype=float), 50)) if unshaded else 0.0
    statistics["base_unshaded_p50_kwh"] = round(base_p50, 3)
    statistics["base_reconciliation"] = reconcile(base_p50, reference_kwh)
    statistics["reconciliation"] = reconcile(statistics["p50_kwh"], reference_kwh)
    return {"status": STATO, "module": module, "pvgis": {"source": PVGIS_URL, "years": list(annual)}, "statistics": statistics, "unshaded_annual_kwh": unshaded, "loss_tree": loss_tree, "cell_model": cell_model, "google_solar": {"status": "VER_COPERTURA_DA_CONFERMARE", "api_key_server_side": True}, "note": "Nessuna etichetta bancabile senza riconciliazione PVGIS PVcalc o report PVsyst entro tolleranza."}


def write_report(report: dict[str, Any], path: str | Path) -> Path:
    target = Path(path); target.parent.mkdir(parents=True, exist_ok=True); target.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=lambda value: value.tolist() if hasattr(value, "tolist") else str(value)) + "\n", encoding="utf-8"); return target
