from __future__ import annotations

import re
from typing import Any

from .classify import classify_document
from .schema import Inverter, ProjectRecord, Protezioni


def _number(pattern: str, text: str) -> float | None:
    match = re.search(pattern, text, re.I)
    return float(match.group(1).replace(" ", "").replace(",", ".")) if match and match.lastindex else None


def _integer(value: str) -> int:
    cleaned = value.replace(" ", "")
    if "." in cleaned and "," not in cleaned:
        cleaned = cleaned.replace(".", "")
    return int(cleaned.replace(",", "."))


def _fv_scope(text: str) -> str:
    matches = list(re.finditer(r"quadro\s+(?:fotovoltaico|FV)|impianto\s+fotovoltaico", text, re.I))
    if not matches:
        return text
    chunks = []
    for match in matches:
        end = min(len(text), match.start() + 4500)
        next_section = re.search(r"\bquadro\s+(?!fotovoltaico|FV)", text[match.end():end], re.I)
        if next_section:
            end = match.end() + next_section.start()
        chunks.append(text[match.start():end])
    return "\n".join(chunks)


def _accumulo_scope(text: str) -> str:
    chunks = []
    for match in re.finditer(r"accumul\w*", text, re.I):
        chunk = text[max(0, match.start() - 180):min(len(text), match.start() + 700)]
        if not re.search(r"EV|colonnina|ricarica", chunk, re.I):
            chunks.append(chunk)
    return "\n".join(chunks)


def extract_project(project: ProjectRecord, documents: list[dict[str, str]]) -> ProjectRecord:
    text = "\n".join(item.get("text", "") for item in documents)
    flat = re.sub(r"\s+", " ", text)
    project.elaborati = sorted({classify_document(item.get("filename", ""), item.get("text", "")) for item in documents})
    project.potenza_kWp = _number(r"([0-9]+(?:[.,][0-9]+)?)\s*kWp", flat)
    project.potenza_kWp = project.potenza_kWp or _number(r"potenza totale\s+([0-9]+(?:[.,][0-9]+)?)\s*kW", flat)
    module_match = re.search(r"numero totale\s+moduli\s+([0-9][0-9.,]*)", flat, re.I)
    module_match = module_match or re.search(r"numero\s+moduli\s+([0-9][0-9.,]*)", flat, re.I)
    module_match = module_match or re.search(r"moduli\s*:\s*([0-9][0-9.,]*)", flat, re.I)
    module_match = module_match or re.search(r"n[°.]\s*([0-9][0-9.,]*)\s+moduli", flat, re.I)
    module_match = module_match or re.search(r"([0-9][0-9.,]*)\s+moduli\s+(?:ciascuno|da|che|con|x)", flat, re.I)
    module_match = module_match or re.search(r"([0-9]{1,4})\s*[x×]\s*[0-9]+\s*W", flat, re.I)
    module_match = module_match or re.search(r"derivante da\s+([0-9]{1,4})\s+moduli", flat, re.I)
    project.n_moduli = _integer(module_match.group(1)) if module_match else None
    wp_match = re.search(r"(?:potenza (?:nominale )?singolo modulo|potenza modulo)\s*([0-9]+(?:[.,][0-9]+)?)\s*Wp\b", flat, re.I)
    wp_match = wp_match or re.search(r"\(([0-9]{2,4})\s*W(?:p)?\b(?!\s*/)", flat, re.I)
    wp_match = wp_match or re.search(r"([0-9]{2,4})\s*Wp\b", flat, re.I)
    project.wp_modulo = float(wp_match.group(1).replace(",", ".")) if wp_match else None
    project.n_stringhe = int(_number(r"([0-9]+)\s*string(?:he|a)", flat) or 0) or None
    project.accumulo_kWh = _number(r"([0-9]+(?:[.,][0-9]+)?)\s*kWh", text)
    project.tensione = "MT" if re.search(r"\bMT\b|20\s*kV", text, re.I) else ("BT" if re.search(r"\bBT\b|400\s*V|230\s*V", text, re.I) else None)
    project.fasi = "mono" if re.search(r"monofase|monofase", text, re.I) else ("tri" if re.search(r"trifase", text, re.I) else None)
    fv_text = _fv_scope(text)
    scoped_protection_text = f"{fv_text}\n{_accumulo_scope(text)}"
    fv_flat = re.sub(r"\s+", " ", scoped_protection_text)
    diff_values: list[float] = []
    for match in re.finditer(r"(?:Idn\s*[=:]?\s*)([0-9]+(?:[.,][0-9]+)?)\s*(mA|A)", fv_flat, re.I):
        value = float(match.group(1).replace(",", "."))
        if match.group(2).lower() == "a":
            value *= 1000
        if value not in diff_values:
            diff_values.append(value)
    project.protezioni = Protezioni(
        DG_In_A=_number(r"(?:DG|magnetotermico)[^\n]{0,60}?(?:In|I\s*n)\s*[=:]?\s*([0-9]+(?:[.,][0-9]+)?)\s*A", text),
        PI_DDI_norma=("CEI 0-21" if re.search(r"CEI\s*0-21", flat, re.I) else None),
        diff_Idn_mA=diff_values,
        SPD=bool(re.search(r"\bSPD\b|scaricatore", scoped_protection_text, re.I)) if scoped_protection_text else None,
    )
    project.norme = sorted(set(re.findall(r"(?:CEI\s*0-21|CEI\s*64-8|CEI\s*82-25|DM\s*37/08)", flat, re.I)))
    project.decreti_legislativi = sorted(set(re.findall(r"D\.\s*Lgs\.\s*[0-9]+\s*/\s*[0-9]+|D\.Lgs\.\s*[0-9]+\s*/\s*[0-9]+", flat, re.I)))
    project.cadute_v_pct = [float(value.replace(",", ".")) for value in re.findall(r"cadut[ae][^%]{0,160}?([0-9]+(?:[.,][0-9]+)?)\s*%", flat, re.I)]
    inverter_match = re.search(r"(?:inverter|inverters)\s+(ABB|FRONIUS|SMA|HUAWEI|POWER-ONE)\s+([A-Z0-9][A-Z0-9.-]+)", flat, re.I)
    inverter_match = inverter_match or re.search(r"(?:descrizione|marca\s*[-–]\s*modello)\s+(ABB|FRONIUS|SMA|HUAWEI|POWER-ONE)\s+([A-Z0-9][A-Z0-9.-]+)", flat, re.I)
    if inverter_match:
        project.inverter.marca = inverter_match.group(1)
        project.inverter.modello = inverter_match.group(2)
        if project.inverter.modello.lower() in {"modello", "marca", "descrizione"}:
            project.inverter = Inverter()
    project.inverter.kW = _number(r"inverter[^\n]{0,100}?([0-9]+(?:[.,][0-9]+)?)\s*kW", text)
    if project.inverter.kW is None:
        power_w = _number(r"potenza nominale\s+([0-9][0-9 .]*)\s*W", flat)
        project.inverter.kW = power_w / 1000 if power_w else None
    project.inverter.n_mppt = int(_number(r"numero\s+di\s+ingressi\s+MPPT\s+([0-9]+)", flat) or 0) or None
    project.n_inverter = int(_number(r"numero\s+totale\s+inverter\s+([0-9]+)", flat) or 0) or None
    fields = ("potenza_kWp", "n_moduli", "wp_modulo", "inverter", "n_inverter", "n_stringhe", "tensione", "fasi", "protezioni", "cadute_v_pct", "norme")
    project.missing_fields = [field for field in fields if getattr(project, field, None) in (None, Inverter(), [], Protezioni())]
    project.extraction_confidence = {field: ("not_found" if field in project.missing_fields else "heuristic") for field in fields}
    return project
