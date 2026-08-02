"""Esempio verificabile di commessa alimentata dal catalogo D2 SQLite."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .catalogo_70k import bom, select_inverter, select_module, string_sizing
from disegni.layout_moduli import build_layout


def build_catalog_demo() -> dict[str, Any]:
    module = select_module(pmax_w=450, require_dimensions=True)
    inverter = select_inverter(pac_w=6000)
    n_moduli = 20
    layout = build_layout({"id": "catalogo-d2-demo", "n_moduli": n_moduli, "setback_m": 0.5}, [{"id": "FALDA-D2", "pitch_degrees": 25, "azimuth_degrees": 180, "area_m2": 108, "polygon_m": [[0, 0], [12, 0], [12, 9], [0, 9]]}], module.layout_dimensions(), source="catalogo_prodotti_70k.sqlite")
    return {"commessa": {"id": "D2-CATALOG-DEMO", "potenza_kwp": round(n_moduli * (module.pmax_w or 0) / 1000, 3), "n_moduli": n_moduli, "regime": "rinnovabili_uso_esente"}, "modulo": {**module.__dict__, "layout_dimensions": module.layout_dimensions()}, "inverter": inverter.__dict__, "string_sizing": string_sizing(module, inverter, min_modules=2, max_modules=20), "bom": bom(module, inverter, n_moduli), "layout": {"module_count_placed": layout["module_count_placed"], "module_dimensions": layout["module"], "source": layout["source"], "cartiglio": "bozza DA VALIDARE PERITO"}, "note": "Il catalogo SQLite non espone il peso del modulo in questa tabella: peso strutturale = DA COMPLETARE, non inventato."}


def write_catalog_demo(path: str | Path) -> dict[str, Any]:
    result = build_catalog_demo()
    target = Path(path); target.parent.mkdir(parents=True, exist_ok=True); target.write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
    return result
