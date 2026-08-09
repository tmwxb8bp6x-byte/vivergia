"""Aggregated market-sizing proxy for the optional forfettari field.

P.IVA/CF data cannot prove the tax regime; this module reports only a
potentially addressable proxy and never returns identifiers.
"""
from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from . import models
from .forfettario_gate import aggregated_form_report

_PLACEHOLDERS = {"", "DA_COMPLETARE", "00000000000", "VER", "N/D"}


def _kind(value: str | None) -> str:
    raw = (value or "").strip().upper()
    if raw in _PLACEHOLDERS:
        return "missing_or_placeholder"
    if re.fullmatch(r"[A-Z0-9]{16}", raw) and not raw.isdigit():
        return "cf_16_persona_fisica_proxy"
    if re.fullmatch(r"\d{11}", raw):
        return "piva_11_soggetto_economico_proxy"
    return "unrecognized"


def _pct(value: int, total: int) -> float | None:
    return round(value * 100 / total, 2) if total else None


def build_overlap_report(session: Session) -> dict[str, Any]:
    users = session.query(models.Utente).order_by(models.Utente.id.asc()).all()
    counts = {
        "n_utenti_totali": len(users),
        "n_con_piva_proxy": 0,
        "n_cf_persona_fisica_proxy": 0,
        "n_piva_11_proxy": 0,
        "n_potenzialmente_forfettari_proxy": 0,
        "n_senza_identificativo_valido": 0,
    }
    for user in users:
        titolare = session.get(models.Titolare, user.titolare_id) if user.titolare_id else None
        kind = _kind(getattr(titolare, "cf_piva", None))
        if kind == "piva_11_soggetto_economico_proxy":
            counts["n_con_piva_proxy"] += 1
            counts["n_piva_11_proxy"] += 1
            counts["n_potenzialmente_forfettari_proxy"] += 1
        elif kind == "cf_16_persona_fisica_proxy":
            counts["n_cf_persona_fisica_proxy"] += 1
            counts["n_potenzialmente_forfettari_proxy"] += 1
        else:
            counts["n_senza_identificativo_valido"] += 1

    total = counts["n_utenti_totali"]
    percentages = {
        "pct_" + key[2:]: _pct(value, total)
        for key, value in counts.items()
        if key.startswith("n_")
    }
    titolari = session.query(models.Titolare).all()
    titolari_proxy_ids = {
        titolare.id
        for titolare in titolari
        if _kind(titolare.cf_piva) in {"piva_11_soggetto_economico_proxy", "cf_16_persona_fisica_proxy"}
    }
    pratiche_proxy = session.query(models.Dichiarazione).filter(
        models.Dichiarazione.titolare_id.in_(titolari_proxy_ids)
    ).count() if titolari_proxy_ids else 0
    regime_counts: dict[str, int] = {}
    forma_counts: dict[str, int] = {}
    for user in users:
        regime = user.regime_fiscale_dichiarato or "preferisco_non_dirlo"
        forma = user.forma_soggetto_dichiarata or "preferisco_non_dirlo"
        regime_counts[regime] = regime_counts.get(regime, 0) + 1
        forma_counts[forma] = forma_counts.get(forma, 0) + 1
    return {
        "tipo": "OVERLAP_CROSS_SELL_PROXY_AGGREGATO",
        "generated_at_utc": datetime.utcnow().isoformat() + "Z",
        "fonte": "database applicativo Vivergia: utenti e titolari associati",
        "stato": "PROXY_NON_PROVA_REGIME_FISCALE",
        "metodo": {
            "piva": "identificativo numerico di 11 cifre, esclusi placeholder",
            "persona_fisica": "codice fiscale alfanumerico di 16 caratteri, proxy",
            "forfettario": "NON determinabile da P.IVA/CF; popolazione potenzialmente aggredibile",
            "privacy": "solo conteggi aggregati; nessun identificativo restituito",
        },
        "conteggi": counts,
        "record_pratiche_dogane": {
            "n_pratiche_totali": session.query(models.Dichiarazione).count(),
            "n_titolari_distinti": len(titolari),
            "n_titolari_proxy": len(titolari_proxy_ids),
            "n_pratiche_con_titolare_proxy": pratiche_proxy,
        },
        "percentuali_su_utenti": percentages,
        "ateco": {"stato": "VER_NON_DISPONIBILE_NEL_MODELLO_UTENTE", "conteggi": {}},
        "dati_dichiarati_opzionali": {
            "regime_fiscale": regime_counts,
            "forma_soggetto": forma_counts,
            "stato": "DICHIARATO_OPZIONALE_AGGREGATO",
            "finalita": "dimensionamento servizi; nessun profiling",
        },
        "forme_giuridiche_classificate": aggregated_form_report(session),
        "formula_overlap": "n_potenzialmente_forfettari_proxy / n_utenti_totali",
    }
