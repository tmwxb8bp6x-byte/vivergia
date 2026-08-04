"""Connettori geodati regionali da dataset versionato."""
from __future__ import annotations

import json
import unicodedata
from pathlib import Path
from typing import Any


_DATASET = Path(__file__).resolve().parents[1] / "dati" / "connettori-regionali" / "geodati_regionali.json"


def _load() -> dict[str, Any]:
    return json.loads(_DATASET.read_text(encoding="utf-8"))


def _slug(value: str) -> str:
    return unicodedata.normalize("NFKD", str(value)).encode("ascii", "ignore").decode().lower().strip()


def connettore_regione(regione: str) -> dict[str, Any] | None:
    return _load()["connettori"].get(_slug(regione))


def connettore_per_comune(comune: str) -> dict[str, Any]:
    data = _load()
    regione = data["mappa_comune_regione"].get(_slug(comune))
    if regione is None:
        return {
            "stato_copertura": "COMUNE_NON_MAPPATO",
            "comune": comune,
            "avviso": f"{comune!r} non e' tra le citta target: connettore regionale non mappato.",
            "cartiglio": "BOZZA DA VALIDARE/ASSEVERARE - IL SOFTWARE NON FIRMA",
        }
    return {
        "stato_copertura": "MAPPATO",
        "comune": comune,
        "regione": regione,
        "connettore": data["connettori"][regione],
        "nazionali": data["nazionali"],
        "nota": "Catasto nazionale AdE; vincoli/CTR/urbanistica regionali; regole comunali separate.",
        "cartiglio": "BOZZA DA VALIDARE/ASSEVERARE - IL SOFTWARE NON FIRMA",
    }


def endpoint_wms_primario(regione: str) -> str | None:
    connector = connettore_regione(regione) or {}
    for key in ("wms", "ows_base", "wms_ctr_ortofoto", "wms_ctr", "wms_dtm5", "wms_pattern"):
        if connector.get(key):
            return str(connector[key]).split("?")[0]
    return None


def verifica_live(regione: str) -> dict[str, Any]:
    """Richiede GetCapabilities usando gli helper pubblici del connettore edilizio."""
    from edilizia.connettori import capabilities_url, parse_capabilities, _request

    endpoint = endpoint_wms_primario(regione)
    if not endpoint:
        return {"regione": regione, "stato": "VER_ENDPOINT_ASSENTE"}
    try:
        parsed = parse_capabilities(_request(capabilities_url(endpoint)))
        return {"regione": regione, "stato": "OK", "endpoint": endpoint, "layer_count": parsed["layer_count"], "layers_esempio": parsed["layers"][:5]}
    except Exception as exc:
        return {"regione": regione, "stato": "VER_FETCH_FALLITA", "endpoint": endpoint, "errore": f"{type(exc).__name__}: {exc}"}
