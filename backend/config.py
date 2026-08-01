import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]
MOTORE_DOGANE_DIR = BASE_DIR / "motore-dogane"
STORAGE_DIR = Path(os.getenv("VIVERGIA_STORAGE_DIR", str(BASE_DIR / "storage")))
DATABASE_URL = os.getenv("VIVERGIA_DATABASE_URL", f"sqlite:///{BASE_DIR / 'vivergia_dogane.sqlite3'}")
CANALE_INVIO_DEFAULT = os.getenv("CANALE_INVIO", "spid_cliente")
ALLOW_DEV_AUTH_HEADERS = os.getenv("ALLOW_DEV_AUTH_HEADERS", "false").lower() == "true"
DEV_HOST = os.getenv("VIVERGIA_DEV_HOST", "127.0.0.1")
DEV_PORT = int(os.getenv("VIVERGIA_DEV_PORT", "8765"))
