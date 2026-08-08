"""Registro incassi e scadenzario forfettario in modalita bozza.

Il modulo conserva solo una struttura di lavoro: non invia comunicazioni, non
dispone pagamenti e rinvia al commercialista ogni soglia o scadenza non
presente nel dataset versionato.
"""
from __future__ import annotations

from datetime import date
from pathlib import Path
import re
from typing import Any

from .forfettario_calcolo import load_specifiche
from .forfettario_gate import load_gate_config


_ROOT = Path(__file__).resolve().parents[1]
_SPEC_PATH = _ROOT / "dati" / "forfettario" / "specifiche_moduli_2026.json"


def _gate_ok(calcolo: dict[str, Any] | None) -> bool:
    if calcolo is None:
        return True
    gate = calcolo.get("gate") or {}
    return gate.get("zona") == "VERDE" and gate.get("forfettario_abilitato") is True and calcolo.get("zona") == "VERDE"


def _blocked(anno: int, motivo: str) -> dict[str, Any]:
    return {
        "stato": "BLOCCATO_GATE_FORFETTARIO",
        "zona": "GIALLO",
        "human_gate": "DA_VALIDARE_COMMERCIALISTA",
        "anno": int(anno),
        "incassi": [],
        "scadenze": [],
        "motivi": [motivo],
        "invio_reale": False,
        "pagamento_reale": False,
        "cartiglio": "BOZZA DA VALIDARE",
    }


def _parse_date(value: Any) -> date:
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value))


def _date_from_calendar(text: str, month: str) -> str | None:
    match = re.search(rf"(\d{{1,2}})\s+{month}\s+(\d{{4}})", text.lower())
    if not match:
        return None
    months = {"giugno": 6, "luglio": 7, "novembre": 11}
    return date(int(match.group(2)), months[month], int(match.group(1))).isoformat()


def genera_registro_incassi_bozza(
    incassi: list[dict[str, Any]],
    anno: int,
    calcolo: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Ordina gli incassi e calcola il progressivo annuale."""
    if not _gate_ok(calcolo):
        return _blocked(anno, "Il risultato non supera il gate forfettario VERDE.")
    soglia = float(load_gate_config()["zone"]["GIALLO"]["condizioni"]["ricavi_soglia_uscita_anno_successivo_eur"])
    righe = []
    progressivo = 0.0
    for raw in sorted(incassi, key=lambda row: str(row.get("data_incasso", ""))):
        data_incasso = _parse_date(raw["data_incasso"])
        if data_incasso.year != int(anno):
            raise ValueError("ogni incasso deve appartenere all'anno del registro")
        importo = round(float(raw.get("importo_eur") or 0), 2)
        progressivo = round(progressivo + importo, 2)
        righe.append({
            "data_incasso": data_incasso.isoformat(),
            "numero_fattura": raw.get("numero_fattura"),
            "data_fattura": raw.get("data_fattura"),
            "controparte": raw.get("controparte"),
            "importo_eur": importo,
            "totale_progressivo_anno_eur": progressivo,
            "stato": "BOZZA_DA_VALIDARE",
        })
    allerta = progressivo >= soglia
    return {
        "stato": "BOZZA_DA_VALIDARE",
        "zona": "GIALLO" if allerta else "VERDE",
        "human_gate": "COMMERCIALISTA_OBBLIGATORIO" if allerta else "DA_VALIDARE_COMMERCIALISTA",
        "anno": int(anno),
        "incassi": righe,
        "totale_ricavi_progressivo_eur": progressivo,
        "soglia_ricavi_eur": soglia,
        "allerta_soglia_85k": allerta,
        "motivi": ["Ricavi pari o oltre 85.000 EUR: attivare il gate giallo." ] if allerta else [],
        "fonte_soglia": "dati/forfettario/gate_forfettario_2026.json",
        "invio_reale": False,
        "pagamento_reale": False,
        "cartiglio": "BOZZA DA VALIDARE",
    }


def _importi_fiscali(calcolo: dict[str, Any] | None, f24: dict[str, Any] | None) -> dict[str, float | None]:
    if calcolo:
        acconti = calcolo.get("acconti") or {}
        return {
            "saldo": acconti.get("saldo_eur"),
            "prima": acconti.get("prima_rata_giugno_eur"),
            "seconda": acconti.get("seconda_rata_novembre_eur"),
        }
    if f24:
        rows = next((section.get("righe", []) for section in f24.get("sezioni", []) if section.get("codice") == "ERARIO"), [])
        by_code = {str(row.get("codice_tributo")): row.get("importo_eur") for row in rows}
        return {"saldo": by_code.get("1792"), "prima": by_code.get("1790"), "seconda": by_code.get("1791")}
    return {"saldo": None, "prima": None, "seconda": None}


def genera_scadenzario_2026_bozza(
    calcolo: dict[str, Any] | None = None,
    f24: dict[str, Any] | None = None,
    cassa: str | None = None,
) -> dict[str, Any]:
    """Genera le scadenze note dal calendario versionato, lasciando VER il resto."""
    if not _gate_ok(calcolo) or (f24 and f24.get("stato") != "BOZZA_DA_VALIDARE"):
        return _blocked(2026, "Il calcolo/F24 non supera il gate forfettario VERDE.")
    specifiche = load_specifiche()
    cfg = specifiche["f24_2026"]
    scadenze_cfg = cfg["scadenze_2026"]
    importi = _importi_fiscali(calcolo, f24)
    calendario = scadenze_cfg.get("saldo_2025_primo_acconto_2026", "")
    data_saldo = _date_from_calendar(calendario, "giugno")
    data_rateazione = _date_from_calendar(calendario, "luglio")
    data_seconda = _date_from_calendar(scadenze_cfg.get("secondo_acconto_2026", ""), "novembre")
    scadenze = [
        {"data": data_saldo, "cosa": "Saldo imposta sostitutiva e primo acconto 2026", "importo_eur": importi["saldo"], "codici": ["1792", "1790"], "stato": "OK_M1" if data_saldo else "VER_DATA_CALENDARIO", "fonte": scadenze_cfg["fonte"]},
        {"data": data_rateazione, "cosa": "Rateazione saldo/primo acconto secondo condizioni applicabili", "importo_eur": None, "codici": ["1792", "1790"], "stato": "VER_RATEAZIONE_DA_CALCOLARE", "fonte": scadenze_cfg["fonte"]},
        {"data": data_seconda, "cosa": "Secondo acconto imposta sostitutiva", "importo_eur": importi["seconda"], "codici": ["1791"], "stato": "OK_M1" if data_seconda else "VER_DATA_CALENDARIO", "fonte": scadenze_cfg["fonte"]},
        {"data": None, "cosa": f"Contributi {cassa or 'previdenziali'}", "importo_eur": (calcolo or {}).get("contributi", {}).get("importo_eur"), "codici": [], "stato": "VER_SCADENZA_INPS_DA_POSIZIONE", "fonte": cfg.get("causali_inps", {}).get("fonte_da_verificare")},
    ]
    return {
        "stato": "BOZZA_DA_VALIDARE",
        "zona": "VERDE",
        "human_gate": "DA_VALIDARE_COMMERCIALISTA",
        "anno": 2026,
        "scadenze": scadenze,
        "comunicazioni": [],
        "comunicazioni_stato": "VER_NESSUNA_COMUNICAZIONE_CONFIGURATA",
        "fonte_config": str(_SPEC_PATH.relative_to(_ROOT)),
        "calendario_originale": scadenze_cfg,
        "invio_reale": False,
        "pagamento_reale": False,
        "cartiglio": "BOZZA DA VALIDARE",
    }


__all__ = ["genera_registro_incassi_bozza", "genera_scadenzario_2026_bozza"]
