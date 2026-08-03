"""Ombreggiamento orario a livello di modulo e cella.

Il motore lavora server-side su geometria D4 serializzata. E' una stima
geometrica da validare: non e' una simulazione PVsyst/RADIANCE bancabile.
"""

from __future__ import annotations

import gzip
import json
import math
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

import numpy as np
import pandas as pd
import pvlib

STATO = "bozza DA VALIDARE - ombreggiamento geometrico, non bancabile"


class GoogleSolarDataLayersAdapter:
    """Punto di innesto M7; non chiama Google senza credenziali/configurazione."""

    def fetch(self, latitude: float, longitude: float, api_key: str | None = None) -> dict[str, Any]:
        return {"stato": "VER", "copertura": False, "layer": None, "messaggio": "Google Solar Data Layers non configurato o area non coperta; uso sola geometria propria."}


def derive_cell_layout(module: dict[str, Any] | None = None) -> dict[str, Any]:
    """Deriva la griglia fisica, oppure applica il fallback 6xN marcato VER."""
    module = module or {}
    explicit = module.get("cell_layout") or {}
    if explicit.get("columns") and explicit.get("rows"):
        return {"columns": int(explicit["columns"]), "rows": int(explicit["rows"]), "stato": "OK", "fonte": "catalogo prodotti"}
    ns = module.get("celle_Ns") or module.get("celle")
    if ns:
        ns = int(ns)
        return {"columns": 6, "rows": int(math.ceil(ns / 6)), "stato": "VER", "fonte": "N_s catalogo, layout fisico da confermare"}
    return {"columns": 6, "rows": 12, "stato": "VER", "fonte": "fallback standard 6x12 da confermare col datasheet"}


def hourly_solar_positions(latitude: float, longitude: float, year: int = 2026, timezone: str = "Europe/Rome", freq: str = "1h") -> pd.DataFrame:
    """Posizione solare pvlib per l'intero anno, senza dati meteo esterni."""
    times = pd.date_range(f"{year}-01-01 00:00", f"{year}-12-31 23:00", freq=freq, tz=timezone)
    position = pvlib.solarposition.get_solarposition(times, latitude, longitude)
    return pd.DataFrame({"elevation": position["apparent_elevation"], "azimuth": position["azimuth"]}, index=times)


def _local_coordinates(scene: dict[str, Any]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    roof = scene["roof"]
    pitch = math.radians(float(roof["pitch_degrees"]))
    azimuth = math.radians(float(roof["azimuth_degrees"]))
    cos_pitch = math.cos(pitch)
    centers = []
    for module in scene["modules"]:
        cx, cy, cz = (float(value) for value in module["center"])
        across = cx * math.cos(azimuth) - cy * math.sin(azimuth)
        along = (cx * math.sin(azimuth) + cy * math.cos(azimuth)) / cos_pitch
        centers.append((across, along, cz))
    return np.asarray(centers), np.asarray([float(m["width_m"]) for m in scene["modules"]]), np.asarray([float(m["length_m"]) for m in scene["modules"]])


def _sun_local(azimuth: float, elevation: float, roof_azimuth: float, pitch: float) -> tuple[float, float, float]:
    if elevation <= 0:
        return (0.0, 0.0, 0.0)
    alt = math.radians(elevation)
    az = math.radians(azimuth)
    east = math.cos(alt) * math.sin(az)
    north = math.cos(alt) * math.cos(az)
    roof_az = math.radians(roof_azimuth)
    across = east * math.cos(roof_az) - north * math.sin(roof_az)
    horizontal_along = east * math.sin(roof_az) + north * math.cos(roof_az)
    return across, horizontal_along / math.cos(math.radians(pitch)), math.sin(alt)


def _cell_centers(center: np.ndarray, width: float, length: float, layout: dict[str, Any]) -> tuple[np.ndarray, np.ndarray]:
    cols, rows = layout["columns"], layout["rows"]
    u = center[0] + (np.arange(cols) + .5) / cols * width - width / 2
    v = center[1] + (np.arange(rows) + .5) / rows * length - length / 2
    return np.repeat(u, rows), np.tile(v, cols)


def _shadow_bboxes(centers: np.ndarray, widths: np.ndarray, lengths: np.ndarray, sun: tuple[float, float, float], pitch: float, thickness: float = .055) -> list[tuple[float, float, float, float]]:
    su, sv, sz = sun
    if sz <= 0:
        return []
    denominator = sz - math.sin(math.radians(pitch)) * sv
    if denominator <= 1e-6:
        return []
    shift_u, shift_v = -su * thickness / denominator, -sv * thickness / denominator
    return [(c[0] + shift_u - w / 2, c[0] + shift_u + w / 2, c[1] + shift_v - length / 2, c[1] + shift_v + length / 2) for c, w, length in zip(centers, widths, lengths)]


def _obstacle_bboxes(obstacles: Iterable[dict[str, Any]], sun: tuple[float, float, float], pitch: float) -> list[tuple[float, float, float, float]]:
    su, sv, sz = sun
    if sz <= 0:
        return []
    result = []
    for obstacle in obstacles:
        height = float(obstacle.get("height_m") or 0)
        if height <= 0:
            continue
        denominator = sz - math.sin(math.radians(pitch)) * sv
        if denominator <= 1e-6:
            continue
        shift_u, shift_v = -su * height / denominator, -sv * height / denominator
        u, v = float(obstacle["u_m"]), float(obstacle["v_m"])
        width, length = float(obstacle["width_m"]), float(obstacle["length_m"])
        result.append((u + shift_u - width / 2, u + shift_u + width / 2, v + shift_v - length / 2, v + shift_v + length / 2))
    return result


def calculate_shadow_hour(scene: dict[str, Any], elevation: float, azimuth: float, module_meta: dict[str, Any] | None = None) -> dict[str, Any]:
    layout = derive_cell_layout(module_meta)
    centers, widths, lengths = _local_coordinates(scene)
    sun = _sun_local(azimuth, elevation, scene["roof"]["azimuth_degrees"], scene["roof"]["pitch_degrees"])
    shaded = []
    # Moduli complanari senza gap dichiarati non generano auto-ombra utile:
    # la proiezione dello spessore non deve trasformarsi in perdita energetica.
    has_real_gaps = bool(scene.get("module_gap_m") or scene.get("module_shadow_enabled"))
    module_boxes = _shadow_bboxes(centers, widths, lengths, sun, scene["roof"]["pitch_degrees"]) if has_real_gaps else []
    obstacle_boxes = _obstacle_bboxes(scene.get("obstacles", []), sun, scene["roof"]["pitch_degrees"])
    for target_index, (center, width, length) in enumerate(zip(centers, widths, lengths)):
        cell_u, cell_v = _cell_centers(center, width, length, layout)
        if elevation <= 0 or not module_boxes and not obstacle_boxes:
            values = np.ones(len(cell_u), dtype=float) if elevation <= 0 else np.zeros(len(cell_u), dtype=float)
        else:
            values = np.zeros(len(cell_u), dtype=float)
            target_box = (center[0] - width / 2, center[0] + width / 2, center[1] - length / 2, center[1] + length / 2)
            boxes = [box for index, box in enumerate(module_boxes) if index != target_index]
            boxes.extend(obstacle_boxes)
            for left, right, bottom, top in boxes:
                if right < target_box[0] or left > target_box[1] or top < target_box[2] or bottom > target_box[3]:
                    continue
                values = np.maximum(values, ((cell_u >= left) & (cell_u <= right) & (cell_v >= bottom) & (cell_v <= top)).astype(float))
        shaded.append({"id": scene["modules"][target_index]["id"], "shadow_fraction": round(float(values.mean()), 6), "cells": values.astype(float).tolist(), "cell_layout": layout})
    building_height = float(scene.get("building", {}).get("height_m", scene["roof"].get("base_z_m", 0)))
    shadow_length = round(building_height / max(math.sin(math.radians(elevation)), .08), 6) if elevation > 0 else 0.0
    return {"stato": STATO, "sun": {"elevation_degrees": elevation, "azimuth_degrees": azimuth, "visible": elevation > 0, "shadow_length_m": shadow_length}, "modules": shaded, "n_moduli": len(shaded), "n_celle_per_modulo": layout["columns"] * layout["rows"], "obstacle_boxes": len(obstacle_boxes)}


def calculate_annual_shadow_map(scene: dict[str, Any], latitude: float, longitude: float, year: int = 2026, module_meta: dict[str, Any] | None = None, freq: str = "1h") -> dict[str, Any]:
    positions = hourly_solar_positions(latitude, longitude, year, freq=freq)
    hours = []
    for timestamp, row in positions.iterrows():
        snapshot = calculate_shadow_hour(scene, float(row["elevation"]), float(row["azimuth"]), module_meta)
        snapshot["timestamp"] = timestamp.isoformat()
        hours.append(snapshot)
    return {"stato": STATO, "year": year, "frequency": freq, "latitude": latitude, "longitude": longitude, "engine": "pvlib solarposition + geometria D4", "module_cell_layout": derive_cell_layout(module_meta), "hours": hours, "google_solar": GoogleSolarDataLayersAdapter().fetch(latitude, longitude), "note": "Ostacoli Google Solar/DSM non inclusi salvo dato disponibile; nessuna etichetta bancabile."}


def write_shadow_map(shadow_map: dict[str, Any], path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(target, "wt", encoding="utf-8") as handle:
        json.dump(shadow_map, handle, ensure_ascii=False, separators=(",", ":"))
    return target
