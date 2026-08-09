"""add tamper-evident hash chain to audit events"""

from datetime import datetime
import hashlib

from alembic import op
import sqlalchemy as sa


revision = "0003_audit_chain"
down_revision = "0002_webauthn"
branch_labels = None
depends_on = None


def _digest(hash_prev, entita, entita_id, azione, attore_utente_id, timestamp, payload_json):
    value = (
        f"{hash_prev or ''}|{entita}|{entita_id}|{azione}|{attore_utente_id or ''}|"
        f"{timestamp.isoformat()}|{payload_json}"
    )
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    columns = {column["name"] for column in inspector.get_columns("audit_events")}
    if "hash_prev" not in columns:
        op.add_column("audit_events", sa.Column("hash_prev", sa.String(), nullable=True))
    if "hash_self" not in columns:
        op.add_column("audit_events", sa.Column("hash_self", sa.String(), nullable=True))

    connection = op.get_bind()
    rows = connection.execute(
        sa.text(
            "SELECT id, entita, entita_id, azione, attore_utente_id, timestamp, payload_json "
            "FROM audit_events ORDER BY id ASC"
        )
    ).mappings().all()
    previous = None
    for row in rows:
        timestamp = row["timestamp"]
        if isinstance(timestamp, str):
            timestamp = datetime.fromisoformat(timestamp)
        current = _digest(
            previous,
            row["entita"],
            row["entita_id"],
            row["azione"],
            row["attore_utente_id"],
            timestamp,
            row["payload_json"],
        )
        connection.execute(
            sa.text("UPDATE audit_events SET hash_prev=:hash_prev, hash_self=:hash_self WHERE id=:id"),
            {"hash_prev": previous, "hash_self": current, "id": row["id"]},
        )
        previous = current

    inspector = sa.inspect(connection)
    hash_self_column = next(column for column in inspector.get_columns("audit_events") if column["name"] == "hash_self")
    if hash_self_column.get("nullable", True):
        with op.batch_alter_table("audit_events") as batch:
            batch.alter_column("hash_self", existing_type=sa.String(), nullable=False)

    index_names = {index["name"] for index in inspector.get_indexes("audit_events")}
    if "ix_audit_events_hash_self" not in index_names:
        op.create_index("ix_audit_events_hash_self", "audit_events", ["hash_self"])


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    index_names = {index["name"] for index in inspector.get_indexes("audit_events")}
    if "ix_audit_events_hash_self" in index_names:
        op.drop_index("ix_audit_events_hash_self", table_name="audit_events")
    with op.batch_alter_table("audit_events") as batch:
        batch.drop_column("hash_self")
        batch.drop_column("hash_prev")
