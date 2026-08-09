import hashlib
import json
from datetime import datetime
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from . import models


def _event_hash(event: models.AuditEvent) -> str:
    """Return the canonical digest for an audit event."""
    return hashlib.sha256(
        f"{event.hash_prev or ''}|{event.entita}|{event.entita_id}|{event.azione}|"
        f"{event.attore_utente_id or ''}|{event.timestamp.isoformat()}|{event.payload_json}"
        .encode("utf-8")
    ).hexdigest()


def audit_event(
    session: Session,
    entita: str,
    entita_id: int,
    azione: str,
    attore_utente_id: Optional[int],
    payload: Dict[str, Any],
) -> models.AuditEvent:
    # SessionLocal deliberately disables autoflush, so persist prior pending
    # events before reading the chain head.
    session.flush()
    previous = session.query(models.AuditEvent).order_by(models.AuditEvent.id.desc()).first()
    timestamp = datetime.utcnow()
    payload_json = json.dumps(payload, ensure_ascii=False, default=str)
    event = models.AuditEvent(
        entita=entita,
        entita_id=entita_id,
        azione=azione,
        attore_utente_id=attore_utente_id,
        timestamp=timestamp,
        payload_json=payload_json,
        hash_prev=previous.hash_self if previous else None,
    )
    event.hash_self = _event_hash(event)
    session.add(event)
    return event


def verify_audit_chain(session: Session) -> tuple[bool, int | None]:
    """Verify hashes and links in id order.

    A removed first or middle row is detected because the next stored
    ``hash_prev`` no longer matches. A deletion of the current final row
    cannot be distinguished without an external anchor, which is why the
    database remains append-only and purge is never automatic.
    """
    events = session.query(models.AuditEvent).order_by(models.AuditEvent.id.asc()).all()
    previous_hash: str | None = None
    for event in events:
        if event.hash_prev != previous_hash or not event.hash_self or _event_hash(event) != event.hash_self:
            return False, event.id
        previous_hash = event.hash_self
    return True, None


def purge_audit_before(session: Session, before: datetime, dry_run: bool = True) -> int:
    """Count events before ``before``; delete only on explicit dry_run=False.

    No scheduler invokes this function. Retention remains the default for
    consent/legal events: relationship duration plus limitation periods.
    """
    query = session.query(models.AuditEvent).filter(models.AuditEvent.timestamp < before)
    count = query.count()
    if not dry_run:
        query.delete(synchronize_session=False)
    return count
