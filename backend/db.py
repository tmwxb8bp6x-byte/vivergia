from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

from .config import DATABASE_URL


connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, future=True)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, future=True)
Base = declarative_base()


def _ensure_sqlite_column(table_name: str, column_name: str, sql_definition: str) -> None:
    if not DATABASE_URL.startswith("sqlite"):
        return
    inspector = inspect(engine)
    columns = {column["name"] for column in inspector.get_columns(table_name)}
    if column_name in columns:
        return
    with engine.begin() as connection:
        connection.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {sql_definition}"))


def init_db() -> None:
    from . import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    _ensure_sqlite_column(
        "impianti",
        "regime_fiscale",
        "VARCHAR DEFAULT 'rinnovabili_uso_esente' NOT NULL",
    )
    _ensure_sqlite_column(
        "dichiarazioni",
        "regime_fiscale",
        "VARCHAR DEFAULT 'rinnovabili_uso_esente' NOT NULL",
    )
    _ensure_sqlite_column("utenti", "regime_fiscale_dichiarato", "VARCHAR")
    _ensure_sqlite_column("utenti", "forma_soggetto_dichiarata", "VARCHAR")
    _ensure_sqlite_column("audit_events", "hash_prev", "VARCHAR")
    _ensure_sqlite_column("audit_events", "hash_self", "VARCHAR")


def get_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
