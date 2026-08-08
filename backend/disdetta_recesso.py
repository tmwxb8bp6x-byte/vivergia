"""Bozze di recesso e disdetta predisposte per l'invio in proprio.

Il modulo separa il diritto di ripensamento dai preavvisi di disdetta. Non
invia, firma o valuta la validita' del caso concreto.
"""
from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path
from typing import Any


_SPEC_PATH = Path(__file__).resolve().parents[1] / "dati" / "legale" / "specifiche_stragiudiziale_2026.json"


class DisdettaRecessoError(ValueError):
    pass


def load_specifiche() -> dict[str, Any]:
    return json.loads(_SPEC_PATH.read_text(encoding="utf-8"))


def _date(value: date | str) -> date:
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value))


def _forma(value: str) -> str:
    normalized = str(value or "").strip().upper().replace(" ", "_")
    aliases = {"PEC": "PEC", "RACCOMANDATA_AR": "RACCOMANDATA_AR", "RACCOMANDATA": "RACCOMANDATA_AR"}
    if normalized not in aliases:
        raise DisdettaRecessoError("forma ammessa: PEC o RACCOMANDATA_AR")
    return aliases[normalized]


def _tipo(value: str) -> str:
    normalized = str(value or "").strip().lower().replace("-", "_").replace(" ", "_")
    aliases = {
        "recesso_online": "recesso_online",
        "ripensamento": "recesso_online",
        "recesso_ripensamento": "recesso_online",
        "disdetta_servizio": "disdetta_servizio",
        "disdetta": "disdetta_servizio",
    }
    if normalized not in aliases:
        raise DisdettaRecessoError("tipo ammesso: recesso_online o disdetta_servizio")
    return aliases[normalized]


def _base(tipo: str, forma: str, cfg: dict[str, Any]) -> dict[str, Any]:
    return {
        "tipo": "recesso_online" if tipo == "recesso_online" else "disdetta_servizio",
        "stato": "BOZZA_DA_VALIDARE",
        "human_gate": "DA_VALIDARE_CITTADINO_IN_PROPRIO",
        "zona": "VERDE_IN_PROPRIO",
        "forma": forma,
        "firma_invio": "Il cittadino firma e invia in proprio; nessuna firma o trasmissione dal sistema.",
        "invio_reale": False,
        "firma_automatica": False,
        "cartiglio": "BOZZA DA VALIDARE",
        "fonte_config": "dati/legale/specifiche_stragiudiziale_2026.json",
        "confine": cfg.get("stato", "BOZZA_DA_VALIDARE"),
    }


def genera_disdetta_recesso_bozza(
    *,
    tipo: str,
    data_conclusione_o_attivazione: date | str,
    forma: str = "PEC",
    servizio: str | None = None,
    preavviso_giorni: int | None = None,
    **dati: Any,
) -> dict[str, Any]:
    """Genera una bozza di ripensamento oppure di disdetta.

    Per la disdetta il preavviso deve essere fornito o risultare dalla config:
    se manca, il risultato resta VER e non applica alcun numero inventato.
    """
    specifiche = load_specifiche()
    cfg = specifiche["moduli"]["disdetta_recesso"]
    tipo = _tipo(tipo)
    forma = _forma(forma)
    data_base = _date(data_conclusione_o_attivazione)
    result = _base(tipo, forma, cfg)
    result.update({"servizio": servizio, "dati": dati, "data_base": data_base.isoformat()})

    if tipo == "recesso_online":
        online = cfg["consumatore_online"]
        termine = int(online["termine_generale_giorni"])
        result.update({
            "regola": "RECESSO_RIPENSAMENTO_A_DISTANZA",
            "termine_giorni": termine,
            "termine_scadenza": (data_base + timedelta(days=termine)).isoformat(),
            "termine_stato": online["stato"],
            "riferimenti_normativi": ["Codice del consumo art. 52"],
            "eccezioni": "Verificare le eccezioni dell'art. 59 Codice del consumo.",
            "fonte": online["fonte"],
        })
        oggetto = "Comunicazione di recesso/ripensamento per contratto a distanza"
        spiegazione = "Il termine decorre dalla conclusione del contratto, salvo eccezioni applicabili."
    else:
        servizio_cfg = cfg.get("telefonia") if str(servizio or "").lower() == "telefonia" else cfg.get("utenze_e_abbonamenti")
        configurato = servizio_cfg.get("preavviso_giorni") if isinstance(servizio_cfg, dict) else None
        termine = preavviso_giorni if preavviso_giorni is not None else configurato
        if termine is not None and int(termine) <= 0:
            raise DisdettaRecessoError("preavviso_giorni deve essere positivo")
        fonte = servizio_cfg.get("fonte") if isinstance(servizio_cfg, dict) else None
        stato = servizio_cfg.get("stato") if isinstance(servizio_cfg, dict) else "VER"
        result.update({
            "regola": "DISDETTA_SERVIZIO_IN_CORSO",
            "termine_giorni": int(termine) if termine is not None else None,
            "termine_scadenza": (data_base + timedelta(days=int(termine))).isoformat() if termine is not None else None,
            "termine_stato": "VER_PREAVVISO_DA_CONTRATTO" if preavviso_giorni is not None else (stato or "VER"),
            "riferimenti_normativi": ["Contratto e disciplina speciale del servizio"],
            "fonte": fonte,
            "nota": "Il preavviso dei servizi non e' un termine generale di 14 giorni; verificare contratto e settore.",
        })
        if str(servizio or "").lower() == "telefonia":
            result["riferimenti_normativi"] = ["Delibera AGCOM 307/23/CONS", "AGCOM: recesso, migrazione e portabilita'"]
        oggetto = "Comunicazione di disdetta del servizio in corso"
        spiegazione = "La decorrenza dipende dal preavviso contrattuale o dalla disciplina speciale applicabile."

    result["testo"] = "\n\n".join([
        f"OGGETTO: {oggetto}",
        f"Titolare del contratto: {dati.get('titolare_nome', '[DA COMPILARE]')}",
        f"Servizio/contratto: {servizio or '[DA COMPILARE]'}",
        spiegazione,
        f"Data di riferimento: {data_base.isoformat()}.",
        f"Termine calcolato: {result['termine_scadenza'] or '[VER: PREAVVISO DA CONTRATTO/SETTORE]' }.",
        "La presente e' una bozza da completare, verificare, firmare e inviare esclusivamente dal cittadino tramite il canale scelto.",
    ])
    return result


genera = genera_disdetta_recesso_bozza

__all__ = ["DisdettaRecessoError", "load_specifiche", "genera_disdetta_recesso_bozza", "genera"]
