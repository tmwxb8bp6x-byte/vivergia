import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]
MOTORE_DOGANE_DIR = BASE_DIR / "motore-dogane"
STORAGE_DIR = Path(os.getenv("VIVERGIA_STORAGE_DIR", str(BASE_DIR / "storage")))
DATABASE_URL = os.getenv("VIVERGIA_DATABASE_URL", f"sqlite:///{BASE_DIR / 'vivergia_dogane.sqlite3'}")
_CANALE_INVIO_RAW = os.getenv("CANALE_INVIO", "spid_cliente").strip().lower()
CANALE_INVIO_DEFAULT = "spid_cliente" if _CANALE_INVIO_RAW in {"spid_cliente", "manuale"} else _CANALE_INVIO_RAW
ALLOW_DEV_AUTH_HEADERS = os.getenv("ALLOW_DEV_AUTH_HEADERS", "false").lower() == "true"
DEV_HOST = os.getenv("VIVERGIA_DEV_HOST", "127.0.0.1")
DEV_PORT = int(os.getenv("VIVERGIA_DEV_PORT", "8765"))
SEED_MODE = os.getenv("VIVERGIA_SEED_MODE", "full").strip().lower()
PORTAL_ORIGINS = tuple(
    origin.strip()
    for origin in os.getenv(
        "VIVERGIA_PORTAL_ORIGINS",
        "http://127.0.0.1:8765,http://localhost:8765",
    ).split(",")
    if origin.strip()
)
STORAGE_BACKEND = os.getenv("VIVERGIA_STORAGE_BACKEND", "local").strip().lower()
S3_BUCKET = os.getenv("VIVERGIA_S3_BUCKET", "").strip()
S3_ENDPOINT_URL = os.getenv("VIVERGIA_S3_ENDPOINT_URL", "").strip() or None
S3_REGION = os.getenv("VIVERGIA_S3_REGION", "eu-central-1").strip()
PORTAL_LINK_SECRET = os.getenv("VIVERGIA_PORTAL_LINK_SECRET", "dev-only-change-me")
WEBAUTHN_RP_ID = os.getenv("VIVERGIA_WEBAUTHN_RP_ID", "localhost").strip()
WEBAUTHN_RP_NAME = os.getenv("VIVERGIA_WEBAUTHN_RP_NAME", "Vivergia").strip()
WEBAUTHN_ORIGINS = tuple(
    origin.strip()
    for origin in os.getenv("VIVERGIA_WEBAUTHN_ORIGINS", "http://localhost:8765").split(",")
    if origin.strip()
)

# ADM Web Service S2S. Defaults are deliberately non-transmitting. The exact
# service path and signing/delegation profile are supplied with ADM sandbox
# documentation, never inferred by the application.
ADM_S2S_ENDPOINT_PROVA = os.getenv(
    "VIVERGIA_ADM_S2S_ENDPOINT_PROVA", "https://telematicoprova.adm.gov.it"
).strip()
ADM_S2S_ENDPOINT_REALE = os.getenv("VIVERGIA_ADM_S2S_ENDPOINT_REALE", "").strip()
ADM_S2S_SERVICE_PATH = os.getenv("VIVERGIA_ADM_S2S_SERVICE_PATH", "").strip()
ADM_S2S_USE_PROVA = os.getenv("VIVERGIA_ADM_S2S_USE_PROVA", "true").lower() == "true"
ADM_S2S_ENABLED = os.getenv("VIVERGIA_ADM_S2S_ENABLED", "false").lower() == "true"
ADM_S2S_USERNAME = os.getenv("VIVERGIA_ADM_USERNAME", "").strip()
ADM_S2S_PASSWORD = os.getenv("VIVERGIA_ADM_PASSWORD", "")
ADM_S2S_CLIENT_CERT = os.getenv("VIVERGIA_ADM_CLIENT_CERT", "").strip()
ADM_S2S_CLIENT_KEY = os.getenv("VIVERGIA_ADM_CLIENT_KEY", "").strip()
ADM_S2S_CA_BUNDLE = os.getenv("VIVERGIA_ADM_CA_BUNDLE", "").strip()
