"""Generatore della bozza Quadro LM Redditi PF per il regime forfettario.

Prepara valori e provenienza per la revisione del cliente/commercialista. Non
firma, non trasmette a Fisconline e non costruisce un file dichiarativo.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .forfettario_calcolo import load_specifiche


_ROOT = Path(__file__).resolve().parents[1]
_SPEC_PATH = _ROOT / "dati" / "forfettario" / "specifiche_moduli_2026.json"


def _gate_ok(calcolo: dict[str, Any]) -> bool:
    gate = calcolo.get("gate") or {}
    return (
        gate.get("zona") == "VERDE"
        and gate.get("forfettario_abilitato") is True
        and calcolo.get("zona") == "VERDE"
    )


def _blocked(calcolo: dict[str, Any], anno_imposta: int) -> dict[str, Any]:
    return {
        "stato": "BLOCCATO_GATE_FORFETTARIO",
        "zona": "GIALLO",
        "human_gate": "DA_VALIDARE_COMMERCIALISTA",
        "anno_imposta": int(anno_imposta),
        "righi": {},
        "motivi": ["Il risultato non supera il gate forfettario VERDE."],
        "bozza": True,
        "trasmissione_reale": False,
        "firma_automatica": False,
        "cartiglio": "BOZZA DA VALIDARE",
    }


def genera_quadro_lm_bozza(calcolo: dict[str, Any], anno_imposta: int) -> dict[str, Any]:
    """Popola i righi LM configurati con i valori del calcolo verificato."""
    if not isinstance(calcolo, dict):
        raise TypeError("calcolo deve essere il dizionario prodotto da calcola_forfettario")
    if not _gate_ok(calcolo):
        return _blocked(calcolo, anno_imposta)

    specifiche = load_specifiche()
    struttura = specifiche["quadro_lm_redditi_pf_2026"]
    fonte = struttura.get("fonte", str(_SPEC_PATH.relative_to(_ROOT)))
    ricavi = round(float(calcolo.get("ricavi_annui_eur") or 0), 2)
    coefficiente = calcolo.get("coefficiente") or {}
    coefficiente_percento = float(coefficiente.get("coefficiente_percento") or 0)
    reddito_lordo = round(float(calcolo.get("reddito_lordo_eur") or 0), 2)
    reddito_lordo_atteso = round(ricavi * coefficiente_percento / 100, 2)
    contributi = round(float(calcolo.get("contributi_previdenziali_deducibili_eur") or 0), 2)
    imponibile = calcolo.get("reddito_imponibile_eur")
    imposta = calcolo.get("imposta_sostitutiva") or {}
    acconti = calcolo.get("acconti") or {}

    righi_config = struttura["sezione_III"]
    righi = {
        "LM21": {
            "descrizione": righi_config["LM21"],
            "valore": None,
            "stato": "VER_STRUTTURA_RIGO_DA_CONFRONTARE",
            "fonte": fonte,
        },
        "LM22_LM27": {
            "descrizione": righi_config["LM22_LM27"],
            "ricavi_componenti_eur": ricavi,
            "coefficiente_redditivita_percento": coefficiente_percento,
            "reddito_lordo_eur": reddito_lordo,
            "stato": "OK_DA_CALCOLO_CON_RIGO_INTERVALLARE",
            "fonte": fonte,
        },
        "LM34": {
            "descrizione": righi_config["LM34"],
            "reddito_lordo_eur": reddito_lordo,
            "stato": "OK_DA_CALCOLO",
            "fonte": fonte,
        },
        "LM35": {
            "descrizione": righi_config["LM35"],
            "contributi_previdenziali_deducibili_eur": contributi,
            "stato": "OK_DA_CALCOLO",
            "fonte": fonte,
        },
        "LM36": {
            "descrizione": righi_config["LM36"],
            "reddito_netto_imponibile_eur": imponibile,
            "stato": "OK_DA_CALCOLO",
            "fonte": fonte,
        },
        "LM38_LM39": {
            "descrizione": righi_config["LM38_LM39"],
            "aliquota_percento": imposta.get("aliquota_percento"),
            "imposta_sostitutiva_eur": imposta.get("importo_eur"),
            "stato": "OK_DA_CALCOLO_CON_RIGO_INTERVALLARE",
            "fonte": fonte,
        },
        "LM40": {
            "descrizione": righi_config["LM40"],
            "valore": None,
            "stato": "VER_CREDITI_NON_FORNITI",
            "fonte": fonte,
        },
        "LM43_LM44": {
            "descrizione": righi_config["LM43_LM44"],
            "saldo_eur": acconti.get("saldo_eur"),
            "prima_rata_acconto_eur": acconti.get("prima_rata_giugno_eur"),
            "seconda_rata_acconto_eur": acconti.get("seconda_rata_novembre_eur"),
            "stato": "OK_DA_CALCOLO_CON_RIGO_INTERVALLARE",
            "fonte": fonte,
        },
    }
    return {
        "stato": "BOZZA_DA_VALIDARE",
        "zona": "VERDE",
        "human_gate": "DA_VALIDARE_COMMERCIALISTA",
        "anno_imposta": int(anno_imposta),
        "righi": righi,
        "controlli_coerenza": {
            "reddito_lordo_atteso_eur": reddito_lordo_atteso,
            "reddito_lordo_da_calcolo_eur": reddito_lordo,
            "reddito_lordo_coerente": reddito_lordo == reddito_lordo_atteso,
            "imposta_da_calcolo_eur": imposta.get("importo_eur"),
            "imposta_formula": "aliquota sostitutiva x reddito imponibile",
        },
        "fonte_config": str(_SPEC_PATH.relative_to(_ROOT)),
        "bozza": True,
        "trasmissione_reale": False,
        "firma_automatica": False,
        "destinatario_trasmissione": "cliente con proprie credenziali Fisconline",
        "confine_rosso": "La trasmissione per conto terzi resta riservata agli intermediari ex art. 3 DPR 322/98.",
        "cartiglio": "BOZZA DA VALIDARE",
    }


genera = genera_quadro_lm_bozza


__all__ = ["genera_quadro_lm_bozza", "genera"]
