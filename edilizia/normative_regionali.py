"""Normative regionali edilizia/urbanistica da dataset versionato."""
from __future__ import annotations

import json
import unicodedata
from pathlib import Path
from typing import Any


_ROOT = Path(__file__).resolve().parents[1]
_DATASET = _ROOT / "dati" / "normative-regionali" / "normative_regionali.json"
_MAPPA_COMUNI = _ROOT / "dati" / "connettori-regionali" / "geodati_regionali.json"


def _load() -> dict[str, Any]:
    return json.loads(_DATASET.read_text(encoding="utf-8"))


def _slug(value: str) -> str:
    return unicodedata.normalize("NFKD", str(value)).encode("ascii", "ignore").decode().lower().strip()


def normativa_regione(regione: str) -> dict[str, Any] | None:
    return _load()["regioni"].get(_slug(regione))


def _regione_di_comune(comune: str) -> str | None:
    if not _MAPPA_COMUNI.exists():
        return None
    mapping = json.loads(_MAPPA_COMUNI.read_text(encoding="utf-8")).get("mappa_comune_regione", {})
    return mapping.get(_slug(comune))


def normativa_per_comune(comune: str) -> dict[str, Any]:
    regione = _regione_di_comune(comune)
    if regione is None:
        return {
            "stato_copertura": "COMUNE_NON_MAPPATO",
            "comune": comune,
            "avviso": f"{comune!r} non mappato a una delle 6 regioni: normativa da verificare manualmente.",
            "cartiglio": "BOZZA DA VALIDARE/ASSEVERARE - IL SOFTWARE NON FIRMA",
        }
    return {
        "stato_copertura": "MAPPATO",
        "comune": comune,
        "regione": regione,
        "normativa": normativa_regione(regione),
        "cartiglio": "BOZZA DA VALIDARE/ASSEVERARE - IL SOFTWARE NON FIRMA",
    }


def citazioni_validate() -> list[dict[str, Any]]:
    return _load()["validazione_citazioni_motore"]["esiti"]
