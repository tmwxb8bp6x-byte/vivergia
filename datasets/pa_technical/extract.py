from __future__ import annotations

import re
from typing import Any

from .classify import classify_document
from .schema import Inverter, ProjectRecord, Protezioni


def _number(pattern: str, text: str) -> float | None:
    match = re.search(pattern, text, re.I)
    return float(match.group(1).replace(",", ".")) if match else None


def extract_project(project: ProjectRecord, documents: list[dict[str, str]]) -> ProjectRecord:
    text = "\n".join(item.get("text", "") for item in documents)
    project.elaborati = sorted({classify_document(item.get("filename", ""), item.get("text", "")) for item in documents})
    project.potenza_kWp = _number(r"([0-9]+(?:[.,][0-9]+)?)\s*kWp", text)
    project.n_moduli = int(_number(r"(?:n(?:\.|umero)?\s*)?([0-9]+)\s*(?:moduli|modules)", text) or 0) or None
    project.wp_modulo = _number(r"([0-9]+(?:[.,][0-9]+)?)\s*Wp", text)
    project.n_stringhe = int(_number(r"([0-9]+)\s*stringhe", text) or 0) or None
    project.accumulo_kWh = _number(r"([0-9]+(?:[.,][0-9]+)?)\s*kWh", text)
    project.tensione = "MT" if re.search(r"\bMT\b|20\s*kV", text, re.I) else ("BT" if re.search(r"\bBT\b|400\s*V|230\s*V", text, re.I) else None)
    project.fasi = "mono" if re.search(r"monofase|monofase", text, re.I) else ("tri" if re.search(r"trifase", text, re.I) else None)
    project.protezioni = Protezioni(
        DG_In_A=_number(r"(?:DG|magnetotermico)[^\n]{0,60}?(?:In|32)\s*A", text),
        PI_DDI_norma=("CEI 0-21" if "CEI 0-21" in text else None),
        diff_Idn_mA=[float(x.replace(",", ".")) for x in re.findall(r"(?:differenziale|Idn)[^\n]{0,30}?([0-9]+)\s*mA", text, re.I)],
        SPD=bool(re.search(r"\bSPD\b|scaricatore", text, re.I)) if text else None,
    )
    fields = ("potenza_kWp", "n_moduli", "wp_modulo", "inverter", "n_stringhe", "tensione", "fasi", "protezioni")
    project.missing_fields = [field for field in fields if getattr(project, field, None) in (None, Inverter())]
    project.extraction_confidence = {field: ("not_found" if field in project.missing_fields else "heuristic") for field in fields}
    return project
