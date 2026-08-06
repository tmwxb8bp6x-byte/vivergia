"""Gate di riconciliazione GSE/RID su benchmark pubblico versionato."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


BENCHMARK_PATH = Path(__file__).resolve().parents[1] / "dati" / "benchmark_gse_rid_sogliano.json"


def load_sogliano_benchmark(path: Path = BENCHMARK_PATH) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def reconcile_rid_input(input_case: dict[str, Any], benchmark: dict[str, Any]) -> dict[str, Any]:
    expected = benchmark["caso_principale_RID026938"]
    incentive = expected["incentivo"]
    checks = {
        "potenza_kw": input_case.get("potenza_kw") == expected["potenza_kw"],
        "convenzione_rid": input_case.get("convenzione_rid") == expected["convenzione_rid"],
        "base_legale": input_case.get("base_legale_rid") == expected["base_legale_rid"],
        "regime_incentivante": input_case.get("regime_incentivante") == incentive["regime"],
        "corrispettivo_gse_annuo_eur": input_case.get("corrispettivo_gse_annuo_eur") == expected["corrispettivo_gse_annuo_eur"],
        "gestione_area_clienti": input_case.get("gestione_area_clienti") == "Area Clienti GSE",
    }
    ver = ["POD", "fatture GSE", "prezzi RID applicati", "convenzione integrale"]
    return {
        "stato": "GATE_OK_BENCHMARK_REALE" if all(checks.values()) else "DA_RICONCILIARE",
        "benchmark_id": benchmark["meta"]["id"],
        "fonte": benchmark["meta"]["fonte"],
        "fonte_url": benchmark["meta"]["url_fonte"],
        "checks": checks,
        "ver": ver,
        "ai_label": "Preparato da AI · DA VALIDARE · supervisione umana",
    }
