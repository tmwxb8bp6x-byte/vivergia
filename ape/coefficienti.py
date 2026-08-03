"""Loader per i dati APE versionati M6.

I JSON sono dati, non codice: ogni dataset deve avere un manifest con fonte,
edizione, citazione e data di estrazione. Un record assente non viene stimato.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


M6_DIR = Path(__file__).resolve().parents[1] / "storage" / "ape" / "coefficienti"


def load_dataset(filename: str) -> dict[str, Any]:
    path = M6_DIR / filename
    if not path.exists():
        return {"manifest": {"stato": "VER_FALLBACK_DATASET_ASSENTE", "file": filename}, "valori": {}}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data.get("manifest"), dict):
        raise ValueError(f"Dataset M6 senza manifest: {path}")
    return data


def load_all() -> dict[str, dict[str, Any]]:
    return {path.name: load_dataset(path.name) for path in sorted(M6_DIR.glob("*.json"))}


def record(filename: str, key: str) -> tuple[Any | None, dict[str, Any]]:
    """Legge un record e restituisce anche lo stato di provenienza/fallback."""
    dataset = load_dataset(filename)
    values = dataset.get("valori", dataset.get("records", {}))
    value = values.get(key) if isinstance(values, dict) else None
    if value is None:
        return None, {"stato": "VER_FALLBACK_VALORE_MANCANTE", "dataset": filename, "chiave": key}
    manifest = dataset["manifest"]
    return value, {"stato": manifest.get("stato", "VER"), "dataset": filename, "manifest": manifest}


def manifest(filename: str) -> dict[str, Any]:
    return load_dataset(filename).get("manifest", {})
