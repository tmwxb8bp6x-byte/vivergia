"""Generatore della bozza di ricorso contro verbale CdS.

Il cittadino seleziona la via e deposita in proprio. Il modulo non invia,
non deposita e non valuta la fondatezza dei motivi; prepara solo una bozza.
"""
from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path
from typing import Any


_SPEC_PATH = Path(__file__).resolve().parents[1] / "dati" / "legale" / "specifiche_stragiudiziale_2026.json"


def load_specifiche() -> dict[str, Any]:
    return json.loads(_SPEC_PATH.read_text(encoding="utf-8"))


def _date(value: date | str) -> date:
    return value if isinstance(value, date) else date.fromisoformat(str(value))


def _via(value: str) -> str:
    normalized = str(value or "").strip().lower().replace(" ", "_")
    aliases = {
        "prefetto": "prefetto",
        "ricorso_al_prefetto": "prefetto",
        "giudice_di_pace": "giudice_di_pace",
        "gdp": "giudice_di_pace",
    }
    if normalized not in aliases:
        raise ValueError("via ammessa: prefetto o giudice_di_pace")
    return aliases[normalized]


def _base(data: dict[str, Any], cfg: dict[str, Any], via: str, notifica: date, termine: int, rappresentanza: bool) -> dict[str, Any]:
    scadenza = notifica + timedelta(days=termine)
    confine = cfg["confini_operativi"]["verde_in_proprio"]
    return {
        "tipo": "ricorso_verbale_cds",
        "stato": "BOZZA_DA_VALIDARE",
        "zona": "GIALLO_AVVOCATO" if rappresentanza else "VERDE_IN_PROPRIO",
        "human_gate": "DA_VALIDARE_AVVOCATO" if rappresentanza else "DA_VALIDARE_CITTADINO_IN_PROPRIO",
        "via": via,
        "data_notifica": notifica.isoformat(),
        "termine_giorni": termine,
        "termine_deposito": scadenza.isoformat(),
        "termine_stato": "OK_FONTE" if via == "prefetto" else "OK_FONTE_DA_VERIFICARE_SU_ART_7_D_LGS_150_2011",
        "destinatario": data.get("destinatario") or cfg["moduli"]["ricorso_verbale_cds"][via]["destinatario" if via == "prefetto" else "base"],
        "verbale": {key: data.get(key) for key in ("numero_verbale", "data_verbale", "targa", "importo_sanzione_eur")},
        "firma_invio": "Il cittadino firma e deposita in proprio; nessuna firma o trasmissione dal sistema.",
        "rappresentanza": rappresentanza,
        "confine": confine["human_gate"],
        "invio_reale": False,
        "deposito_reale": False,
        "firma_automatica": False,
        "cartiglio": "BOZZA DA VALIDARE",
        "fonte_config": "dati/legale/specifiche_stragiudiziale_2026.json",
    }


def genera_ricorso_multa_bozza(
    *,
    via: str,
    data_notifica: date | str,
    motivi_selezionati: list[str] | None = None,
    rappresentanza: bool = False,
    **dati: Any,
) -> dict[str, Any]:
    specifiche = load_specifiche()
    cfg = specifiche["moduli"]["ricorso_verbale_cds"]
    via = _via(via)
    notifica = _date(data_notifica)
    via_cfg = cfg[via]
    termine = int(via_cfg["termine_giorni"])
    result = _base(dati, specifiche, via, notifica, termine, rappresentanza)

    motivo_cfg = cfg["giudice_di_pace"]["motivi_tipici"]
    opzioni = motivo_cfg["voci"]
    selezionati = set(motivi_selezionati or [])
    sconosciuti = selezionati.difference(opzioni)
    if sconosciuti:
        raise ValueError(f"motivi non presenti in config: {', '.join(sorted(sconosciuti))}")
    result["motivi_opzioni"] = [
        {
            "motivo": motivo,
            "selezionato": motivo in selezionati,
            "stato": "DA_VERIFICARE_DOCUMENTALMENTE",
            "nota": "Opzione dichiarativa: non costituisce affermazione automatica di fondatezza.",
        }
        for motivo in opzioni
    ]
    result["riferimenti_normativi"] = [
        "Codice della Strada art. 203" if via == "prefetto" else "Codice della Strada art. 204-bis",
        "D.Lgs. 150/2011 art. 7" if via == "giudice_di_pace" else "",
    ]
    result["riferimenti_normativi"] = [item for item in result["riferimenti_normativi"] if item]
    if via == "giudice_di_pace":
        result["contributo_unificato"] = cfg["giudice_di_pace"]["contributo_unificato"]
        result["pagamento_contributo"] = "Da verificare e assolvere in proprio; nessun pagamento dal sistema."
    else:
        result["contributo_unificato"] = None
    result["pagamento_misura_ridotta"] = cfg["giudice_di_pace"]["pagamento_misura_ridotta"]
    result["testo"] = "\n\n".join([
        "OGGETTO: Bozza di ricorso avverso verbale del Codice della Strada",
        f"Via scelta: {via}. Termine calcolato dalla notifica: {result['termine_deposito']}.",
        "Il ricorrente espone i fatti e seleziona, dopo verifica documentale, i motivi sotto indicati.",
        "Motivi selezionati: " + ("; ".join(sorted(selezionati)) if selezionati else "[NESSUNO: DA SELEZIONARE]"),
        "La presente è una bozza da completare e verificare. Il cittadino firma e deposita in proprio.",
    ])
    return result


genera = genera_ricorso_multa_bozza


__all__ = ["genera_ricorso_multa_bozza", "genera", "load_specifiche"]
