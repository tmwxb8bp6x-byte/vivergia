import os
import tempfile
from pathlib import Path


TEST_ROOT = Path(tempfile.mkdtemp(prefix="vivergia-dogane-tests-"))
os.environ["VIVERGIA_DATABASE_URL"] = f"sqlite:///{TEST_ROOT / 'test.sqlite3'}"
os.environ["VIVERGIA_STORAGE_DIR"] = str(TEST_ROOT / "storage")

