"""Connettore pass-through per visure catastali via provider commerciale.

La cartografia catastale resta pubblica, mentre i dati di visura richiedono un
provider autorizzato e una credenziale configurata lato server. In assenza di
questi dati il connettore restituisce uno stato VER, senza inventare valori.
"""
from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
from typing import Any

BASE = os.environ.get("VIVERGIA_VISURA_BASE", "https://catasto.openapi.it")
PATH = os.environ.get("VIVERGIA_VISURA_PATH", "/richiesta/visura_catastale")
API_KEY_ENV = "VIVERGIA_VISURA_API_KEY"
CARTIGLIO = "BOZZA DA VALIDARE/ASSEVERARE DAL TECNICO - IL SOFTWARE NON FIRMA"


def _api_key() -> str | None:
    return os.environ.get(API_KEY_ENV) or None


def visura_catastale(
    foglio: str | None,
    particella: str | None,
    subalterno: str | None = None,
    comune: str | None = None,
    provincia: str | None = None,
    *,
    timeout: int = 30,
) -> dict[str, Any]:
    """Richiede una visura, oppure restituisce un esito VER esplicito."""
    mancanti = [
        nome for nome, valore in (("foglio", foglio), ("particella", particella))
        if not valore
    ]
    richiesta = {
        "foglio": foglio,
        "particella": particella,
        "subalterno": subalterno,
        "comune": comune,
        "provincia": provincia,
    }
    if mancanti:
        return {
            "stato": "VER_IDENTIFICATIVI_MANCANTI",
            "mancanti": mancanti,
            "richiesta": richiesta,
            "cartiglio": CARTIGLIO,
        }

    key = _api_key()
    if not key:
        return {
            "stato": "VER_CREDENZIALE_ASSENTE",
            "nota": (
                f"Imposta {API_KEY_ENV} per la visura reale; il costo del provider "
                "resta pass-through nel preventivo."
            ),
            "richiesta": richiesta,
            "cartiglio": CARTIGLIO,
        }

    try:
        params = {k: v for k, v in richiesta.items() if v}
        url = f"{BASE}{PATH}?{urllib.parse.urlencode(params)}"
        req = urllib.request.Request(
            url,
            headers={
                "Authorization": f"Bearer {key}",
                "User-Agent": "Vivergia-edilizia/1.0",
            },
        )
        with urllib.request.urlopen(req, timeout=timeout) as response:
            data = json.loads(response.read())
        return {
            "stato": "OK_VISURA_PROVIDER",
            "fonte": BASE,
            "richiesta": richiesta,
            "dati": data,
            "cartiglio": CARTIGLIO,
        }
    except Exception as exc:
        return {
            "stato": "VER_FETCH_FALLITA",
            "fonte": BASE,
            "richiesta": richiesta,
            "errore": f"{type(exc).__name__}: {exc}",
            "cartiglio": CARTIGLIO,
        }


def visura_da_immobile(immobile: Any) -> dict[str, Any]:
    """Legge gli identificativi catastali da un oggetto Immobile."""
    return visura_catastale(
        getattr(immobile, "foglio", None),
        getattr(immobile, "particella", None),
        getattr(immobile, "subalterno", None),
        getattr(immobile, "comune", None),
        getattr(immobile, "provincia", None),
    )
