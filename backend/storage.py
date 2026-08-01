from pathlib import Path
from typing import BinaryIO

from .config import STORAGE_DIR


class LocalStorage:
    def __init__(self, root: Path = STORAGE_DIR) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def declaration_dir(self, dichiarazione_id: int) -> Path:
        path = self.root / "dichiarazioni" / str(dichiarazione_id)
        path.mkdir(parents=True, exist_ok=True)
        return path

    def path(self, ref: str) -> Path:
        path = self.root / ref
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def ref_for(self, dichiarazione_id: int, filename: str) -> str:
        return str(Path("dichiarazioni") / str(dichiarazione_id) / filename)

    def save_upload(self, dichiarazione_id: int, filename: str, src: BinaryIO) -> str:
        ref = self.ref_for(dichiarazione_id, filename)
        dst = self.path(ref)
        with dst.open("wb") as f:
            while True:
                chunk = src.read(1024 * 1024)
                if not chunk:
                    break
                f.write(chunk)
        return ref


storage = LocalStorage()
