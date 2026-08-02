from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ParseResult:
    brand: str
    model: str
    kind: str
    fields: dict = field(default_factory=dict)
    status: str = "PARSED"
    source: str | None = None
    raw: dict = field(default_factory=dict)


def _num(pattern: str, text: str) -> float | None:
    m = re.search(pattern, text, re.I)
    return float(m.group(1).replace(",", ".")) if m else None


def _nums(pattern: str, text: str) -> list[float]:
    return [float(value.replace(",", ".")) for value in re.findall(pattern, text, re.I)]


def _weight_kg(text: str) -> float | None:
    """Legge il peso anche quando il datasheet riporta solo ``21.5kg``."""
    labelled = _num(r"(?:peso|weight)\s*[:=]?\s*([0-9]+(?:[.,][0-9]+)?)\s*kg", text)
    if labelled is not None:
        return labelled
    return _num(r"(?<![x\d])([0-9]+(?:[.,][0-9]+)?)\s*kg", text)


def _power_bins(text: str) -> list[float]:
    """Extracts a conservative set of module power bins from datasheet tables."""
    candidates: list[float] = []
    for match in re.finditer(r"(?:power\s*range|pmax|maximum\s+power|potenza\s+di\s+picco)[^\n]{0,220}", text, re.I):
        values = re.findall(r"\b([3-9][0-9]{2}(?:[.,][0-9]+)?)\s*(?:W|Wp)?\b", match.group(0), re.I)
        candidates.extend(float(value.replace(",", ".")) for value in values)
    for match in re.findall(r"\b([3-9][0-9]{2})\s*[-–/]\s*([3-9][0-9]{2})\s*W(?:p)?", text, re.I):
        candidates.extend(float(value) for value in match)
    return sorted(set(value for value in candidates if 300 <= value <= 800))


def _median(values: list[float]) -> float | None:
    if not values:
        return None
    middle = len(values) // 2
    return values[middle] if len(values) % 2 else (values[middle - 1] + values[middle]) / 2


def parse_datasheet_text(text: str, kind: str, brand: str, model: str, source: str | None = None) -> ParseResult:
    flat = re.sub(r"\s+", " ", text)
    if kind == "module":
        bin_match = re.search(r"Pmax\s*[:=]?\s*([0-9]+(?:[.,][0-9]+)?(?:\s*/\s*[0-9]+(?:[.,][0-9]+)?)+)", flat, re.I)
        bins = [float(value.replace(",", ".")) for value in bin_match.group(1).split("/")] if bin_match else []
        power_bins = bins or _power_bins(flat)
        fields = {
            "pmax_w": _num(r"(?:Pmax|Pmax\s*[:=])\s*([0-9]+(?:[.,][0-9]+)?)", flat) or _median(power_bins),
            "vmpp_v": _num(r"Vmpp\s*[:=]?\s*([0-9]+(?:[.,][0-9]+)?)", flat),
            "impp_a": _num(r"Impp\s*[:=]?\s*([0-9]+(?:[.,][0-9]+)?)", flat),
            "voc_v": _num(r"Voc\s*[:=]?\s*([0-9]+(?:[.,][0-9]+)?)", flat),
            "isc_a": _num(r"Isc\s*[:=]?\s*([0-9]+(?:[.,][0-9]+)?)", flat),
            "efficiency_pct": _num(r"eff(?:iciency)?\s*[:=]?\s*([0-9]+(?:[.,][0-9]+)?)\s*%", flat),
            "temp_coefficients": {key: _num(rf"t{key}\s*[:=]?\s*([+-]?[0-9]+(?:[.,][0-9]+)?)", flat) for key in ("Pmax", "Voc", "Isc")},
            "length_mm": _num(r"(?:dim|dimensioni)[^0-9]{0,20}([0-9]+)\s*x", flat),
            "width_mm": _num(r"(?:dim|dimensioni)[^0-9]{0,30}[0-9]+\s*x\s*([0-9]+)", flat),
            "thickness_mm": _num(r"(?:dim|dimensioni)[^0-9]{0,40}[0-9]+\s*x\s*[0-9]+\s*x\s*([0-9]+)", flat),
            "weight_kg": _weight_kg(flat),
        }
        status = "REVIEW_REQUIRED" if len(power_bins) > 1 else "PARSED"
        return ParseResult(brand, model, kind, fields, status, source, {"pmax_bins_w": power_bins, "bin_selection": "median" if power_bins else None})
    if kind == "inverter":
        fields = {
            "pac_w": _num(r"Pac\s*[:=]?\s*([0-9]+(?:[.,][0-9]+)?)\s*kW", flat),
            "pdc_w": _num(r"Pdc\s*[:=]?\s*([0-9]+(?:[.,][0-9]+)?)\s*kW", flat),
            "smax_va": _num(r"Smax\s*[:=]?\s*([0-9]+(?:[.,][0-9]+)?)\s*VA", flat),
            "n_mppt": int(_num(r"([0-9]+)\s*MPPT", flat) or 0) or None,
            "n_dc_inputs": int(_num(r"\(([0-9]+)\s*DC\)", flat) or 0) or None,
            "mppt_vmin": _num(r"MPPT\s*([0-9]+)\s*[-–]\s*[0-9]+\s*V", flat),
            "mppt_vmax": _num(r"MPPT\s*[0-9]+\s*[-–]\s*([0-9]+)\s*V", flat),
            "vmax_dc_v": _num(r"Vmax\s*([0-9]+)\s*V", flat),
            "imax_mppt_a": _num(r"Imax\s*/\s*MPPT\s*([0-9]+(?:[.,][0-9]+)?)\s*A", flat),
            "iscmax_mppt_a": _num(r"Iscmax\s*/\s*MPPT\s*([0-9]+(?:[.,][0-9]+)?)\s*A", flat),
            "efficiency_pct": _num(r"eff(?:iciency)?\s*([0-9]+(?:[.,][0-9]+)?)\s*%", flat),
        }
        if fields["n_mppt"] is not None and not 1 <= fields["n_mppt"] <= 20:
            fields["n_mppt"] = None
        fields["pac_w"] = fields["pac_w"] * 1000 if fields["pac_w"] is not None else None
        fields["pdc_w"] = fields["pdc_w"] * 1000 if fields["pdc_w"] is not None else None
        return ParseResult(brand, model, kind, fields, "PARSED", source)
    if kind == "battery":
        module_kwh = _num(r"mod\w*\s+(?:da|di)?\s*([0-9]+(?:[.,][0-9]+)?)\s*kWh", flat)
        capacity_groups = re.findall(r"([0-9]+(?:[.,][0-9]+)?(?:\s*/\s*[0-9]+(?:[.,][0-9]+)?)*)\s*kWh", flat, re.I)
        capacities = [
            float(value.replace(",", "."))
            for group in capacity_groups
            for value in re.split(r"\s*/\s*", group)
        ]
        fields = {
            # The stackable module value is not a system capacity.
            "capacities_kwh": [value for value in capacities if value != module_kwh],
            "module_kwh": module_kwh,
            "chemistry": "LFP" if re.search(r"LFP|LiFePO4", flat, re.I) else None,
            "voltage_min_v": _num(r"Vnom\s*([0-9]+(?:[.,][0-9]+)?)\s*[-–]", flat),
            "voltage_max_v": _num(r"Vnom\s*[0-9]+(?:[.,][0-9]+)?\s*[-–]\s*([0-9]+(?:[.,][0-9]+)?)", flat),
            "nominal_voltage_v": _num(r"Vnom\s*([0-9]+(?:[.,][0-9]+)?)", flat),
            "continuous_a": _num(r"([0-9]+(?:[.,][0-9]+)?)\s*A\s*cont", flat),
            "peak_a": _num(r"([0-9]+(?:[.,][0-9]+)?)\s*A\s*picco", flat),
            "dod_pct": _num(r"DoD\s*([0-9]+(?:[.,][0-9]+)?)\s*%", flat),
        }
        return ParseResult(brand, model, kind, fields, "PARSED", source)
    raise ValueError(f"Unsupported product kind: {kind}")


def parse_datasheet_file(path: str | Path, kind: str, brand: str, model: str) -> ParseResult:
    from pypdf import PdfReader
    text = "\n".join(page.extract_text() or "" for page in PdfReader(str(path)).pages)
    return parse_datasheet_text(text, kind, brand, model, str(path))
