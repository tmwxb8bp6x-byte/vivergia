"""Adapter PVGIS indipendente, server-side.

PVGIS e' usato solo per meteo/produzione; il benchmark PVsyst entra soltanto
nel confronto finale. Coordinate e output sono sempre tracciati.
"""
from __future__ import annotations

import json
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable

PVGIS_VERSION = "5.3"
PVGIS_API_VERSION = PVGIS_VERSION.replace(".", "_")
PVGIS_URL = f"https://re.jrc.ec.europa.eu/api/v{PVGIS_API_VERSION}/PVcalc"
TOLLERANZA_INDIPENDENTE = 0.05
ROOT = Path(__file__).resolve().parents[1]
LOCATION = ROOT / "dati" / "solare" / "pvgis_pontecorvo_location.json"


def _payload_from_response(body: dict[str, Any]) -> dict[str, Any]:
    totals = body.get("outputs", {}).get("totals", {})
    series = totals.get("fixed") or next(iter(totals.values()), {})
    if series.get("E_y") is None:
        raise ValueError("Risposta PVGIS senza outputs.totals.*.E_y")
    return {"energia_kwh_anno": float(series["E_y"]), "irradianza_piano_kwh_m2_anno": series.get("H(i)_y"), "raw_totals": totals}


def fetch_pvgis_pvcalc(*, lat: float, lon: float, kwp: float, tracker_type: int = 1, system_loss_percent: float = 14.0, opener: Callable[..., Any] | None = None, timeout: int = 40) -> dict[str, Any]:
    params = {"lat": lat, "lon": lon, "peakpower": kwp, "pvtechchoice": "crystSi", "mountingplace": "free", "trackingtype": tracker_type, "angle": 0, "aspect": 0, "loss": system_loss_percent, "usehorizon": 1, "raddatabase": "PVGIS-SARAH3", "outputformat": "json"}
    url = f"{PVGIS_URL}?{urllib.parse.urlencode(params)}"
    opener = opener or urllib.request.urlopen
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "Vivergia-PVGIS/1.0"})
        with opener(request, timeout=timeout) as response:
            body = json.loads(response.read())
        parsed = _payload_from_response(body)
        return {"stato": "OK_PVGIS", "fonte": PVGIS_URL, "versione": PVGIS_VERSION, "data_query": "2026-08-06", "parametri": params, **parsed}
    except Exception as exc:
        return {"stato": "VER_PVGIS_NON_DISPONIBILE", "fonte": PVGIS_URL, "versione": PVGIS_VERSION, "parametri": params, "errore": f"{type(exc).__name__}: {exc}"}


def riconcilia_indipendente(pvgis: dict[str, Any], benchmark_kwh: float, *, tolleranza: float = TOLLERANZA_INDIPENDENTE) -> dict[str, Any]:
    p50 = pvgis.get("energia_kwh_anno")
    if p50 is None or not benchmark_kwh:
        return {"stato": "DA_TARARE", "bancabilita": "DISABILITATA", "scarto_percento": None, "tolleranza_percento": tolleranza * 100}
    scarto = (float(p50) - benchmark_kwh) / benchmark_kwh
    passa = abs(scarto) <= tolleranza
    return {"stato": "VALIDATO_INDIPENDENTE" if passa else "DA_TARARE", "bancabilita": "ABILITATA_SOLO_GATE_PASSATO" if passa else "DISABILITATA", "p50_kwh_anno": p50, "benchmark_kwh_anno": benchmark_kwh, "scarto_percento": round(scarto * 100, 3), "tolleranza_percento": tolleranza * 100}


def pontecorvo_inputs() -> dict[str, Any]:
    return json.loads(LOCATION.read_text(encoding="utf-8"))
