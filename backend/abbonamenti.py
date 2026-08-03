"""Listino, abbonamenti e provider pagamento: nessun dato di pagamento reale."""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Protocol

from fastapi import HTTPException
from sqlalchemy.orm import Session

from . import models


PLANS_PATH = Path(__file__).with_name("piani_abbonamento.json")
STATO_IN_ATTESA = "in_attesa_pagamento"
STATO_ATTIVO = "attivo"
STATO_SCADUTO = "scaduto"


def plans_config() -> dict[str, Any]:
    return json.loads(PLANS_PATH.read_text(encoding="utf-8"))


def plan(code: str) -> dict[str, Any]:
    item = next((row for row in plans_config()["piani"] if row["codice"] == code), None)
    if item is None:
        raise HTTPException(status_code=422, detail="Piano di abbonamento non valido.")
    return item


def fixed_price(item: dict[str, Any], periodo: str) -> float:
    if periodo not in {"mensile", "annuo"}:
        raise HTTPException(status_code=422, detail="Periodo non valido: usare mensile o annuo.")
    value = item.get("canone_mensile_eur" if periodo == "mensile" else "canone_annuo_eur")
    if value is None:
        raise HTTPException(status_code=422, detail="Il prezzo fisso di questo piano è ancora VER da confermare.")
    return float(value)


def subscription_payload(item: models.Abbonamento | None) -> dict[str, Any] | None:
    if item is None:
        return None
    if item.stato == STATO_ATTIVO and item.expires_at and item.expires_at <= datetime.utcnow():
        item.stato = STATO_SCADUTO
    return {
        "id": item.id,
        "user_id": item.user_id,
        "piano_codice": item.piano_codice,
        "periodo": item.periodo,
        "canone_mensile_eur": item.canone_mensile_eur,
        "canone_annuo_eur": item.canone_annuo_eur,
        "stato": item.stato,
        "created_at": item.created_at.isoformat() if item.created_at else None,
        "paid_at": item.paid_at.isoformat() if item.paid_at else None,
        "expires_at": item.expires_at.isoformat() if item.expires_at else None,
        "fonte_listino": plans_config()["fonte"],
    }


def current_subscription(session: Session, user_id: int) -> models.Abbonamento | None:
    item = session.query(models.Abbonamento).filter(models.Abbonamento.user_id == user_id).order_by(models.Abbonamento.id.desc()).first()
    if item and item.stato == STATO_ATTIVO and item.expires_at and item.expires_at <= datetime.utcnow():
        item.stato = STATO_SCADUTO
        session.commit()
    return item


def require_active_subscription(session: Session, user: models.Utente) -> models.Abbonamento:
    item = current_subscription(session, user.id)
    if item is None or item.stato != STATO_ATTIVO:
        raise HTTPException(status_code=402, detail="Abbonamento attivo richiesto per accedere a motori e dossier.")
    return item


class PaymentProvider(Protocol):
    mode: str

    def confirm(self, subscription: models.Abbonamento) -> dict[str, Any]: ...


class MockPaymentProvider:
    mode = "mock"

    def confirm(self, subscription: models.Abbonamento) -> dict[str, Any]:
        now = datetime.utcnow()
        subscription.stato = STATO_ATTIVO
        subscription.paid_at = now
        subscription.expires_at = now + (timedelta(days=30) if subscription.periodo == "mensile" else timedelta(days=365))
        return {"provider": self.mode, "transaction_id": f"TEST-{subscription.id}-{int(now.timestamp())}", "stato": STATO_ATTIVO}


def payment_provider() -> PaymentProvider:
    # Il provider reale verrà innestato solo con credenziali esterne al repo.
    return MockPaymentProvider()
