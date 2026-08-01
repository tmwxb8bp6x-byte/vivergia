import json
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from . import models


def audit_event(
    session: Session,
    entita: str,
    entita_id: int,
    azione: str,
    attore_utente_id: Optional[int],
    payload: Dict[str, Any],
) -> models.AuditEvent:
    event = models.AuditEvent(
        entita=entita,
        entita_id=entita_id,
        azione=azione,
        attore_utente_id=attore_utente_id,
        payload_json=json.dumps(payload, ensure_ascii=False, default=str),
    )
    session.add(event)
    return event

