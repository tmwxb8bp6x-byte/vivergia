"""Bozze di reclamo utility e conciliazione, sempre in proprio.

Il modulo seleziona l'ente dalla configurazione e non trasmette pratiche.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


_SPEC_PATH = Path(__file__).resolve().parents[1] / "dati" / "legale" / "specifiche_stragiudiziale_2026.json"


class ReclamoUtilityError(ValueError):
    pass


def load_specifiche() -> dict[str, Any]:
    return json.loads(_SPEC_PATH.read_text(encoding="utf-8"))


def _settore(value: str) -> str:
    normalized = str(value or "").strip().lower().replace(" ", "_").replace("-", "_")
    aliases = {
        "energia": "energia_gas",
        "gas": "energia_gas",
        "energia_gas": "energia_gas",
        "telefonia": "telefonia",
        "telefono": "telefonia",
    }
    if normalized not in aliases:
        raise ReclamoUtilityError("settore ammesso: energia_gas o telefonia")
    return aliases[normalized]


def _forma(value: str) -> str:
    normalized = str(value or "").strip().upper().replace(" ", "_")
    if normalized in {"PEC", "RACCOMANDATA_AR"}:
        return normalized
    if normalized == "RACCOMANDATA":
        return "RACCOMANDATA_AR"
    raise ReclamoUtilityError("forma ammessa: PEC o RACCOMANDATA_AR")


def _base(tipo: str, settore: str, forma: str, cfg: dict[str, Any]) -> dict[str, Any]:
    return {
        "tipo": tipo,
        "settore": settore,
        "forma": forma,
        "stato": "BOZZA_DA_VALIDARE",
        "zona": "VERDE_IN_PROPRIO",
        "human_gate": "DA_VALIDARE_CITTADINO_IN_PROPRIO",
        "firma_invio": "Il cittadino firma e invia in proprio; nessuna firma o trasmissione dal sistema.",
        "invio_reale": False,
        "deposito_reale": False,
        "firma_automatica": False,
        "cartiglio": "BOZZA DA VALIDARE",
        "fonte_config": "dati/legale/specifiche_stragiudiziale_2026.json",
        "riferimenti_config": cfg,
    }


def genera_reclamo_utility_bozza(*, settore: str, forma: str = "PEC", **dati: Any) -> dict[str, Any]:
    """Prepara un reclamo al gestore; non lo invia."""
    specifiche = load_specifiche()
    cfg = specifiche["moduli"]["reclamo_utility_conciliazione"]
    settore = _settore(settore)
    forma = _forma(forma)
    if settore == "energia_gas":
        reclamo_cfg = cfg["arera"]["reclamo_scritto_energia"]
        ente = "Gestore energia/gas"
        risposta_giorni = reclamo_cfg["risposta_giorni"]
        risposta_stato = reclamo_cfg["stato"]
        fonte = reclamo_cfg["fonte"]
    else:
        ente = "Operatore telefonico"
        risposta_giorni = None
        risposta_stato = "VER_TEMPO_RISPOSTA_DA_CONTRATTO_O_CARTA_SERVIZI"
        fonte = cfg["agcom_corecom"]["fonte"]
    result = _base("reclamo_utility", settore, forma, cfg)
    result.update({
        "ente_destinatario": ente,
        "tempo_risposta_giorni": risposta_giorni,
        "tempo_risposta_stato": risposta_stato,
        "fonte_tempo_risposta": fonte,
        "dati": dati,
        "conciliazione_successiva": "Se il reclamo non risolve la controversia, valutare la conciliazione prevista per il settore.",
    })
    result["testo"] = "\n\n".join([
        f"OGGETTO: Reclamo al {ente}",
        f"Utente: {dati.get('utente_nome', '[DA COMPILARE]')}",
        f"Contratto/utenza: {dati.get('riferimento_utenza', '[DA COMPILARE]')}",
        f"Descrizione del problema: {dati.get('descrizione', '[DA COMPILARE]')}",
        f"Tempo di risposta configurato: {risposta_giorni or '[VER: verificare contratto/carta servizi]'} giorni.",
        "La presente e' una bozza: il cittadino deve completarla, firmarla e inviarla in proprio.",
    ])
    return result


def genera_conciliazione_utility_bozza(*, settore: str, reclamo_non_risolto: bool, **dati: Any) -> dict[str, Any]:
    """Prepara la domanda di conciliazione solo dopo reclamo non risolto."""
    if not reclamo_non_risolto:
        raise ReclamoUtilityError("la conciliazione richiede un reclamo precedente non risolto")
    specifiche = load_specifiche()
    cfg = specifiche["moduli"]["reclamo_utility_conciliazione"]
    settore = _settore(settore)
    if settore == "energia_gas":
        conc_cfg = cfg["arera"]["servizio_conciliazione"]
        ente = "Servizio Conciliazione ARERA"
        fonte = conc_cfg["fonte"]
        accesso = None
        obbligatorieta = conc_cfg["condizione"]
    else:
        conc_cfg = cfg["agcom_corecom"]
        ente = "Co.Re.Com. / ConciliaWeb"
        fonte = conc_cfg["fonte"]
        accesso = conc_cfg["accesso"]
        obbligatorieta = conc_cfg["obbligatorieta"]
    result = _base("conciliazione_utility", settore, "PORTALE_ENTE", cfg)
    result.update({
        "ente_destinatario": ente,
        "gratuita": conc_cfg["gratuito"],
        "reclamo_precedente_non_risolto": True,
        "obbligatorieta_stato": "DA_VERIFICARE_CASO_CONCRETO",
        "obbligatorieta": obbligatorieta,
        "fonte": fonte,
        "accesso": accesso,
        "procedura": conc_cfg.get("procedura") if isinstance(conc_cfg, dict) else None,
        "dati": dati,
    })
    result["testo"] = "\n\n".join([
        f"OGGETTO: Bozza di avvio conciliazione presso {ente}",
        f"Utente: {dati.get('utente_nome', '[DA COMPILARE]')}",
        f"Reclamo precedente: {dati.get('riferimento_reclamo', '[DA COMPILARE]')}",
        "Il reclamo precedente non ha risolto la controversia.",
        "La procedura e' gratuita secondo la configurazione; eventuali condizioni di procedibilita' vanno verificate nel caso concreto.",
        "Il cittadino completa, firma e presenta in proprio. Il sistema non trasmette la domanda.",
    ])
    return result


__all__ = [
    "ReclamoUtilityError",
    "load_specifiche",
    "genera_reclamo_utility_bozza",
    "genera_conciliazione_utility_bozza",
]
