"""Stima P50 FV e riconciliazione con un riferimento reale.

Il modello e' volutamente trasparente: energia = irraggiamento effettivo
* potenza DC * performance ratio. I parametri meteo/performance devono avere
una fonte; il risultato non abilita la bancabilita'.
"""
from __future__ import annotations

from typing import Any


TOLLERANZA_RICONCILIAZIONE = 0.05


def stima_p50(*, kwp: float, irraggiamento_effettivo_kwh_m2: float, performance_ratio: float, moduli: int | None = None, wp_modulo: float | None = None, inverter: int | None = None, tracker: bool | None = None, azimut_gradi: float | None = None) -> dict[str, Any]:
    """Calcola una stima P50 senza leggere l'energia del benchmark."""
    energia = irraggiamento_effettivo_kwh_m2 * kwp * performance_ratio
    return {
        "p50_kwh_anno": round(energia),
        "resa_kwh_kwp_anno": round(energia / kwp, 3) if kwp else None,
        "performance_ratio": performance_ratio,
        "inputs": {
            "kwp": kwp, "irraggiamento_effettivo_kwh_m2": irraggiamento_effettivo_kwh_m2,
            "performance_ratio": performance_ratio, "moduli": moduli,
            "wp_modulo": wp_modulo, "inverter": inverter, "tracker": tracker,
            "azimut_gradi": azimut_gradi,
        },
        "stato": "STIMA_P50_DA_VALIDARE",
        "bancabilita": "DISABILITATA",
    }


def riconcilia_p50(stima: dict[str, Any], riferimento_kwh: float, *, tolleranza: float = TOLLERANZA_RICONCILIAZIONE) -> dict[str, Any]:
    p50 = float(stima["p50_kwh_anno"])
    scarto = (p50 - riferimento_kwh) / riferimento_kwh if riferimento_kwh else None
    passa = scarto is not None and abs(scarto) <= tolleranza
    return {
        "riferimento_kwh": riferimento_kwh,
        "p50_kwh_anno": p50,
        "scarto_percento": round(scarto * 100, 3) if scarto is not None else None,
        "tolleranza_percento": tolleranza * 100,
        "stato": "VALIDATO_BENCHMARK" if passa else "DA_TARARE",
        "bancabilita": "DISABILITATA",
        "fonte_riferimento": "report PVsyst reale Pontecorvo VIA-064-2024",
    }
