import json

from sqlalchemy import update

from backend import models
from backend.audit import audit_event, verify_audit_chain
from backend.db import SessionLocal, init_db


def test_audit_chain_integrita():
    init_db()
    with SessionLocal() as session:
        for index in range(3):
            audit_event(session, "AuditChainTest", index + 1, "CREA", None, {"index": index})
        session.flush()
        ok, broken_id = verify_audit_chain(session)
        assert (ok, broken_id) == (True, None)

        target = session.query(models.AuditEvent).filter_by(entita="AuditChainTest").order_by(models.AuditEvent.id.asc()).first()
        tampered = json.dumps({"index": "manomesso"}, ensure_ascii=False)
        session.execute(update(models.AuditEvent).where(models.AuditEvent.id == target.id).values(payload_json=tampered))
        session.flush()

        ok, broken_id = verify_audit_chain(session)
        assert ok is False
        assert broken_id == target.id
        session.rollback()
