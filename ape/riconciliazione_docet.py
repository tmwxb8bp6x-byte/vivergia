"""Runner DOCET: importa un export reale e non crea riferimenti artificiali."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .caso_riferimento_completo import build_reference_building
from .motore import calculate_ape, validate_against_docet


DOCET_EXPORT_PLACEHOLDER: dict[str, Any] = {
    "stato": "VER_DA_COMPILARE_CON_EXPORT_DOCET",
    "fonte_path": None,
    "EP_H_nren_kWh_m2_anno": None,
    "EP_gl_nren_kWh_m2_anno": None,
    "classe": None,
}


def run_docet_reconciliation(
    docet_export: dict[str, Any] | None = None,
    *,
    tolerance: float = 0.10,
) -> dict[str, Any]:
    building = build_reference_building()
    result = calculate_ape(building)
    validation = validate_against_docet(result, docet_export, tolerance=tolerance)
    if docet_export is None or docet_export.get("EP_gl_nren_kWh_m2_anno") is None:
        validation = {
            "stato": "NON ESEGUITA",
            "motivo": "DA COMPILARE CON EXPORT DOCET DELLO STESSO EDIFICIO; nessun numero inventato.",
        }
    return {
        "cartiglio": result["cartiglio"],
        "edificio_id": building["id"],
        "motore": {
            "EP_H_nd_kWh_m2_anno": result["bilancio"]["EP_H_nd_kWh_m2_anno"],
            "EP_H_nren_kWh_m2_anno": result["bilancio"]["EP_H_nren_kWh_m2_anno"],
            "EP_gl_nren_kWh_m2_anno": result["EP_gl_nren_kWh_m2_anno"],
            "classe": result["classe"]["classe"],
            "stato": result["stato"],
        },
        "docet_input": docet_export or DOCET_EXPORT_PLACEHOLDER,
        "riconciliazione": validation,
    }


def run_from_json(path: str | Path) -> dict[str, Any]:
    import json

    return run_docet_reconciliation(json.loads(Path(path).read_text(encoding="utf-8")))


if __name__ == "__main__":
    print(run_docet_reconciliation())
