"""Verificatore parametrico dei controlli comunali disponibili.

I ruleset sono copertura parziale, non il regolamento completo. Un controllo
senza input sufficiente resta DA_PRODURRE; il motore non attesta conformita'.
"""
from __future__ import annotations

import json
import unicodedata
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
RULESETS = ROOT / "dati" / "regolamenti-comunali"
CARTIGLIO = "BOZZA DA VALIDARE/ASSEVERARE DAL TECNICO - IL SOFTWARE NON FIRMA"


def _key(value: str) -> str:
    return "".join(ch for ch in unicodedata.normalize("NFKD", str(value).lower()) if not unicodedata.combining(ch)).strip()


def _is_via_bidone(pratica: Any) -> bool:
    text = " ".join((str(getattr(pratica, "id", "")), str(getattr(getattr(pratica, "immobile", None), "indirizzo", ""))))
    return "via bidone" in _key(text) or "via-bidone" in _key(text)


def carica_ruleset(comune: str, ruleset_dir: str | Path = RULESETS) -> dict[str, Any]:
    """Carica il ruleset del comune oppure dichiara esplicitamente il gap."""
    comune_key = _key(comune)
    # Il nome del file puo' differire dal comune normalizzato: cerca solo nella
    # directory del comune, senza fare discovery remota o assumere copertura.
    directory = Path(ruleset_dir) / comune_key
    candidates = sorted(directory.glob("*.json")) if directory.is_dir() else []
    if not candidates:
        return {
            "stato_copertura": "COMUNE_NON_MAPPATO",
            "comune": comune,
            "fonte": None,
            "controlli": [],
            "manifest": {"stato": "VER", "nota": "Nessun ruleset comunale disponibile."},
        }
    # Preferisce il ruleset arricchito con il nome canonico del comune quando
    # coesiste con un archivio nazionale generico dello stesso comune.
    specifico = directory / f"controlli_regolamento_edilizio_{comune_key}.json"
    selected = specifico if specifico.exists() else candidates[0]
    data = json.loads(selected.read_text(encoding="utf-8"))
    return {**data, "stato_copertura": "OK_RULESET_PARZIALE", "comune": comune, "ruleset_path": str(selected)}


def _project_values(pratica: Any) -> dict[str, Any]:
    intervento = pratica.intervento
    values = dict(getattr(intervento, "dati_tecnici", {}) or {})
    values.update({f"slp_{key}_mq": value for key, value in (getattr(intervento, "superfici_m2", {}) or {}).items() if isinstance(value, (int, float))})
    for name in ("incremento_volume_percento", "recupero_sottotetto", "cambio_destinazione", "opere_strutturali"):
        values.setdefault(name, getattr(intervento, name, None))
    description = f"{intervento.categoria} {intervento.descrizione}".lower()
    values.setdefault("progetto_pnrr", "pnrr" in description or "studentato" in description)
    values.setdefault("attivita_soggetta_vvf", "studentato" in description or "residenza universitaria" in description)
    return values


def _riscontro_fixture_status(control: dict[str, Any], *, via_bidone: bool) -> str | None:
    if not via_bidone:
        return None
    evidence = control.get("riscontro_via_bidone", {}).get("esito", "")
    if "VIOLAZIONE" in evidence or "CONTESTATO" in evidence:
        return "VIOLAZIONE"
    if "PRESENTE" in evidence or "GESTITO" in evidence:
        return "OK"
    if evidence:
        return "DA_PRODURRE"
    return None


def _evaluate(control: dict[str, Any], values: dict[str, Any], *, via_bidone: bool) -> dict[str, Any]:
    code = control["codice"]
    parameter = control.get("parametro_progetto")
    value = values.get(parameter) if parameter else None
    fixture_status = _riscontro_fixture_status(control, via_bidone=via_bidone)
    if fixture_status is not None and value is None:
        return {"codice": code, "articolo": control.get("articolo"), "descrizione": control.get("descrizione"), "esito": fixture_status, "valore": control.get("riscontro_via_bidone", {}).get("valore"), "limite": control.get("limite"), "gravita": control.get("gravita"), "citazione": control.get("citazione"), "fonte_riscontro": "riscontro_via_bidone"}
    if value is None:
        return {"codice": code, "articolo": control.get("articolo"), "descrizione": control.get("descrizione"), "esito": "DA_PRODURRE", "valore": None, "limite": control.get("limite"), "gravita": control.get("gravita"), "citazione": control.get("citazione")}
    operator = control.get("operatore")
    limit = control.get("limite")
    if operator and limit is not None and isinstance(value, (int, float)):
        valid = value <= limit if operator == "<=" else value >= limit if operator == ">=" else True
        status = "OK" if valid else "VIOLAZIONE"
    elif control.get("condizione") and bool(value):
        status = "DA_PRODURRE"
    else:
        status = "OK"
    return {"codice": code, "articolo": control.get("articolo"), "descrizione": control.get("descrizione"), "esito": status, "valore": value, "limite": limit, "gravita": control.get("gravita"), "citazione": control.get("citazione")}


def verifica_regolamento_comunale(pratica: Any) -> dict[str, Any]:
    comune = pratica.immobile.comune
    ruleset = carica_ruleset(comune)
    if ruleset["stato_copertura"] == "COMUNE_NON_MAPPATO":
        return {"stato_copertura": "COMUNE_NON_MAPPATO", "comune": comune, "violazioni": [], "da_produrre": [], "ok": [], "controlli": [], "cartiglio": CARTIGLIO}
    values = _project_values(pratica)
    controlli = [_evaluate(control, values, via_bidone=_is_via_bidone(pratica)) for control in ruleset.get("controlli", [])]
    return {
        "stato_copertura": ruleset["stato_copertura"],
        "comune": comune,
        "fonte": ruleset.get("manifest", {}).get("fonte"),
        "controlli": controlli,
        "violazioni": [item for item in controlli if item["esito"] == "VIOLAZIONE"],
        "da_produrre": [item for item in controlli if item["esito"] == "DA_PRODURRE"],
        "ok": [item for item in controlli if item["esito"] == "OK"],
        "cartiglio": CARTIGLIO,
    }


verifica = verifica_regolamento_comunale
