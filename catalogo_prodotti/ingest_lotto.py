"""Ingestione ripetibile del lotto datasheet in un catalogo locale."""
from __future__ import annotations

import re
from pathlib import Path

from pypdf import PdfReader

from .datasheet_lotto import DATASHEET_LOTTO
from .parser import ParseResult, parse_datasheet_text
from .schema import create_catalog, upsert_product


def _empty_fields(kind: str) -> dict:
    if kind == "module":
        return {"pmax_w": None, "vmpp_v": None, "impp_a": None, "voc_v": None, "isc_a": None,
                "efficiency_pct": None, "temp_coefficients": {"Pmax": None, "Voc": None, "Isc": None},
                "length_mm": None, "width_mm": None, "thickness_mm": None, "weight_kg": None}
    if kind == "inverter":
        return {"pac_w": None, "pdc_w": None, "smax_va": None, "n_mppt": None, "n_dc_inputs": None,
                "mppt_vmin": None, "mppt_vmax": None, "vmax_dc_v": None, "imax_mppt_a": None,
                "iscmax_mppt_a": None, "efficiency_pct": None}
    return {"capacities_kwh": [], "module_kwh": None, "chemistry": None, "voltage_min_v": None,
            "voltage_max_v": None, "nominal_voltage_v": None, "continuous_a": None, "peak_a": None,
            "dod_pct": None}


def parse_downloaded(path: Path, kind: str, brand: str, model: str, source: str) -> ParseResult:
    try:
        text = "\n".join(page.extract_text() or "" for page in PdfReader(str(path)).pages)
    except Exception as exc:  # corrupt/encrypted/unsupported PDF stays reviewable
        return ParseResult(brand, model, kind, _empty_fields(kind), "REVIEW_REQUIRED", source, {"reason": type(exc).__name__})
    if not text.strip():
        return ParseResult(brand, model, kind, _empty_fields(kind), "REVIEW_REQUIRED", source, {"reason": "no_extractable_text"})
    result = parse_datasheet_text(text, kind, brand, model, source)
    # A product table with multiple power bins needs a human selection even if
    # the PDF text happens to expose one representative row.
    if kind == "module" and (result.status == "REVIEW_REQUIRED" or len(re.findall(r"(?:Pmax|Maximum Power|POWER RANGE)", text, re.I)) > 2):
        result.status = "REVIEW_REQUIRED"
        result.raw["reason"] = "multi_bin_or_repeated_power_table"
    if kind == "module" and result.fields.get("pmax_w") is None:
        result.status = "REVIEW_REQUIRED"
        result.raw["reason"] = result.raw.get("reason", "missing_pmax")
    if kind == "inverter" and result.fields.get("pac_w") is None:
        result.status = "REVIEW_REQUIRED"
        result.raw["reason"] = result.raw.get("reason", "missing_pac")
    if not any(value is not None for key, value in result.fields.items() if key != "temp_coefficients"):
        result.status = "REVIEW_REQUIRED"
        result.raw["reason"] = "no_structured_fields"
    return result


def ingest_downloaded_lotto(download_dir: str | Path, db_url: str = "sqlite:///storage/catalogo_prodotti_lotto.sqlite") -> list[ParseResult]:
    """Ingerisce i file `01-...` secondo l'ordine del manifest; i mancanti saltano."""
    root = Path(download_dir)
    engine = create_catalog(db_url)
    results: list[ParseResult] = []
    for index, (kind, brand, model, source) in enumerate(DATASHEET_LOTTO, 1):
        path = next(iter(root.glob(f"{index:02d}-*.pdf")), None)
        if path is None:
            continue
        result = parse_downloaded(path, kind, brand, model, source)
        upsert_product(engine, result)
        results.append(result)
    return results
