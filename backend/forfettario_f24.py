"""Generatore della bozza F24 del perimetro forfettario.

Il modulo prepara dati da riportare nel modello F24, ma non compila portali,
non paga e non trasmette. Richiede un risultato prodotto dal motore
``forfettario_calcolo`` e ne verifica il gate verde prima di procedere.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .forfettario_calcolo import load_specifiche


_ROOT = Path(__file__).resolve().parents[1]
_SPEC_PATH = _ROOT / "dati" / "forfettario" / "specifiche_moduli_2026.json"


def _money(value: Any) -> float:
    return round(float(value or 0), 2)


def _code_for(codici: dict[str, Any], description: str) -> str:
    for code, configured_description in codici.items():
        if configured_description == description:
            return str(code)
    raise ValueError(f"codice F24 non presente nella configurazione: {description}")


def _gate_ok(calcolo: dict[str, Any]) -> bool:
    gate = calcolo.get("gate") or {}
    return (
        gate.get("zona") == "VERDE"
        and gate.get("forfettario_abilitato") is True
        and calcolo.get("zona") == "VERDE"
    )


def _blocked(calcolo: dict[str, Any], anno_imposta: int, cassa: str, motivo: str) -> dict[str, Any]:
    return {
        "stato": "BLOCCATO_GATE_FORFETTARIO",
        "zona": "GIALLO",
        "human_gate": "DA_VALIDARE_COMMERCIALISTA",
        "motivi": [motivo],
        "anno_imposta": int(anno_imposta),
        "cassa": cassa,
        "sezioni": [],
        "bozza": True,
        "pagamento_reale": False,
        "invio_reale": False,
        "firma_automatica": False,
        "cartiglio": "BOZZA DA VALIDARE",
    }


def genera_f24_bozza(calcolo: dict[str, Any], anno_imposta: int, cassa: str) -> dict[str, Any]:
    """Genera una struttura F24 bozza a partire dal risultato del calcolo."""
    if not isinstance(calcolo, dict):
        raise TypeError("calcolo deve essere il dizionario prodotto da calcola_forfettario")
    if not _gate_ok(calcolo):
        return _blocked(calcolo, anno_imposta, cassa, "Il risultato non supera il gate forfettario VERDE.")

    specifiche = load_specifiche()
    f24 = specifiche["f24_2026"]
    codici = f24["codici_imposta_sostitutiva"]
    acconti = calcolo.get("acconti") or {}
    erario = [
        {
            "codice_tributo": _code_for(codici, "saldo"),
            "descrizione": "saldo imposta sostitutiva forfettari",
            "anno_riferimento": int(anno_imposta),
            "importo_eur": _money(acconti.get("saldo_eur")),
            "stato": "OK_DA_CALCOLO",
        },
        {
            "codice_tributo": _code_for(codici, "acconto prima rata"),
            "descrizione": "acconto imposta sostitutiva prima rata",
            "anno_riferimento": int(anno_imposta),
            "importo_eur": _money(acconti.get("prima_rata_giugno_eur")),
            "stato": "OK_DA_CALCOLO",
        },
        {
            "codice_tributo": _code_for(codici, "acconto seconda rata o acconto in unica soluzione"),
            "descrizione": "acconto imposta sostitutiva seconda rata",
            "anno_riferimento": int(anno_imposta),
            "importo_eur": _money(acconti.get("seconda_rata_novembre_eur")),
            "stato": "OK_DA_CALCOLO",
        },
    ]

    causali_cfg = f24.get("causali_inps") or {}
    contributi = calcolo.get("contributi") or {}
    causale_ver = causali_cfg.get("stato") == "VER"
    inps = {
        "gestione": cassa,
        "importo_eur": contributi.get("importo_eur"),
        "causale_contributiva": None if causale_ver else causali_cfg.get(cassa),
        "stato": "VER_CAUSALE_INPS" if causale_ver else "CONFIG_CAUSALE_DA_VALIDARE",
        "fonte": causali_cfg.get("fonte_da_verificare") or "dati/forfettario/specifiche_moduli_2026.json",
        "nota": "La causale non e' inventata: va verificata per gestione e posizione nel cassetto previdenziale.",
    }
    scadenze = f24.get("scadenze_2026") or {}
    return {
        "stato": "BOZZA_DA_VALIDARE",
        "zona": "VERDE",
        "human_gate": "DA_VALIDARE_COMMERCIALISTA",
        "anno_imposta": int(anno_imposta),
        "cassa": cassa,
        "sezioni": [
            {"codice": "ERARIO", "righe": erario},
            {"codice": "INPS_PREVIDENZA", "righe": [inps]},
        ],
        "scadenze_2026": scadenze,
        "fonte_config": str(_SPEC_PATH.relative_to(_ROOT)),
        "bozza": True,
        "pagamento_reale": False,
        "invio_reale": False,
        "firma_automatica": False,
        "cartiglio": "BOZZA DA VALIDARE",
        "nota": "Il cliente paga in proprio dopo verifica professionale; nessun pagamento o invio e' eseguito dal sistema.",
    }


genera = genera_f24_bozza


__all__ = ["genera_f24_bozza", "genera"]
