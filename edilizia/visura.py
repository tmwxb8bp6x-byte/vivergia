"""Connettore visura catastale via provider commerciale (OpenAPI - prodotto Catasto).

Input: SOLO identificativi catastali (foglio/particella/sub, + comune/provincia) —
il minimo che raccogliamo dal cliente. Output: rendita, categoria, classe,
consistenza, intestatari. Onesto: senza chiave API il software NON inventa dati
-> VER_CREDENZIALE_ASSENTE. Il costo della visura e' pass-through (in preventivo).
Il software non autentica su SISTER.

Endpoint OpenAPI Catasto: POST https://catasto.openapi.it/visura_catastale
(auth: Bearer token). Base/path/token configurabili via env.
"""
from __future__ import annotations

import json
import os
import urllib.request
from typing import Any

BASE = os.environ.get("VIVERGIA_VISURA_BASE", "https://catasto.openapi.it")
PATH = os.environ.get("VIVERGIA_VISURA_PATH", "/visura_catastale")
API_KEY_ENV = "VIVERGIA_VISURA_API_KEY"
CARTIGLIO = "BOZZA DA VALIDARE/ASSEVERARE DAL TECNICO - IL SOFTWARE NON FIRMA"


def _api_key() -> str | None:
    return os.environ.get(API_KEY_ENV) or None


def visura_catastale(foglio: str | None, particella: str | None, subalterno: str | None = None,
                     comune: str | None = None, provincia: str | None = None, *,
                     tipo_catasto: str = "f", tipo_visura: str = "ordinaria", timeout: int = 30) -> dict[str, Any]:
    """Visura per immobile (OpenAPI Catasto, POST). Senza identificativi o senza chiave -> VER onesto."""
    mancanti = [k for k, v in (("foglio", foglio), ("particella", particella)) if not v]
    if mancanti:
        return {"stato": "VER_IDENTIFICATIVI_MANCANTI", "mancanti": mancanti, "cartiglio": CARTIGLIO}
    payload = {
        "entita": "immobile", "tipo_catasto": tipo_catasto,
        "provincia": provincia, "comune": comune,
        "foglio": foglio, "particella": particella, "subalterno": subalterno,
        "tipo_visura": tipo_visura, "tipo_formato": "json",
    }
    key = _api_key()
    if not key:
        return {
            "stato": "VER_CREDENZIALE_ASSENTE",
            "nota": f"Imposta {API_KEY_ENV} (token OpenAPI prodotto 'Catasto'). Costo pass-through in preventivo.",
            "richiesta": payload,
            "cartiglio": CARTIGLIO,
        }
    try:
        body = json.dumps({k: v for k, v in payload.items() if v is not None}).encode("utf-8")
        req = urllib.request.Request(
            f"{BASE}{PATH}", data=body, method="POST",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json", "User-Agent": "Vivergia-edilizia/1.0"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read())
        return {"stato": "OK_VISURA_PROVIDER", "fonte": f"{BASE}{PATH}", "richiesta": payload, "dati": data, "cartiglio": CARTIGLIO}
    except Exception as exc:
        # Il tracciato esatto (campi risposta) si conferma al PRIMO test con token reale.
        return {"stato": "VER_FETCH_FALLITA", "fonte": f"{BASE}{PATH}", "richiesta": payload, "errore": f"{type(exc).__name__}: {exc}", "cartiglio": CARTIGLIO}


def visura_da_immobile(immobile: Any) -> dict[str, Any]:
    """Comodita': legge gli identificativi da un oggetto Immobile della pratica."""
    return visura_catastale(
        getattr(immobile, "foglio", None), getattr(immobile, "particella", None),
        getattr(immobile, "subalterno", None), getattr(immobile, "comune", None), getattr(immobile, "provincia", None),
    )
