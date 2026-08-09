"""Lookup server-side tessuto -> parametri per il pilota Bologna.

Il layer REST identifica il tessuto. I limiti urbanistici sono dati M6 separati:
se la fonte non e' confermata per la Variante 2, il gate resta VER.
"""
from __future__ import annotations

import json
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "dati" / "urbanistica" / "bologna" / "tessuto_indici.json"
BOLOGNA_TESSUTI_LAYER = "https://sitmappe.comune.bologna.it/arcgis/rest/services/PUG/PUG_0_PER_ORIENTARSI/MapServer/7"
CARTIGLIO = "BOZZA DA VALIDARE/ASSEVERARE DAL TECNICO - IL SOFTWARE NON FIRMA"


def carica_tessuti() -> dict[str, Any]:
    return json.loads(DATASET.read_text(encoding="utf-8"))


def _record(code: str) -> dict[str, Any] | None:
    return carica_tessuti().get("tessuti", {}).get(str(code).upper())


def query_tessuto(*, x: float | None = None, y: float | None = None, tessuto: str | None = None, timeout: int = 20) -> dict[str, Any]:
    """Identifica il tessuto da codice o punto nel CRS nativo del servizio.

    Non converte lat/lon e non deduce una particella: il chiamante deve fornire
    coordinate nel CRS esposto dal layer, oppure un codice gia' verificato.
    """
    if tessuto:
        code = str(tessuto).upper()
        rule = _record(code)
        if rule is None:
            return {"stato": "VER_TESSUTO_NON_MAPPATO", "tessuto": code, "cartiglio": CARTIGLIO}
        return {"stato": "OK_TESSUTO_DA_CODICE", "tessuto": code, "disciplina": rule, "fonte": BOLOGNA_TESSUTI_LAYER, "cartiglio": CARTIGLIO}
    if x is None or y is None:
        return {"stato": "VER_COORDINATE_MANCANTI", "nota": "Servono x/y nel CRS nativo UTMRER del layer Bologna; la particella senza geometria non viene inventata.", "fonte": BOLOGNA_TESSUTI_LAYER, "cartiglio": CARTIGLIO}
    params = urllib.parse.urlencode({"f": "json", "where": "1=1", "geometry": json.dumps({"x": x, "y": y}), "geometryType": "esriGeometryPoint", "spatialRel": "esriSpatialRelIntersects", "outFields": "COD,DESCRIZ,AZIONE", "returnGeometry": "false"})
    try:
        req = urllib.request.Request(f"{BOLOGNA_TESSUTI_LAYER}/query?{params}", headers={"User-Agent": "Vivergia-edilizia/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as response:
            body = json.loads(response.read())
        feature = (body.get("features") or [None])[0]
        attrs = feature.get("attributes", {}) if feature else {}
        code = attrs.get("COD")
        rule = _record(code) if code else None
        if not code or rule is None:
            return {"stato": "VER_TESSUTO_NON_IDENTIFICATO", "fonte": BOLOGNA_TESSUTI_LAYER, "risposta": attrs, "cartiglio": CARTIGLIO}
        return {"stato": "OK_TESSUTO_DA_QUERY", "tessuto": code, "disciplina": rule, "fonte": BOLOGNA_TESSUTI_LAYER, "risposta": attrs, "cartiglio": CARTIGLIO}
    except Exception as exc:
        return {"stato": "VER_QUERY_FALLITA", "fonte": BOLOGNA_TESSUTI_LAYER, "errore": f"{type(exc).__name__}: {exc}", "cartiglio": CARTIGLIO}


def confronta_indici(disciplina: dict[str, Any], *, indice_proposto_mc_mq: float | None = None, altezza_proposta_m: float | None = None) -> dict[str, Any]:
    checks = []
    limit = disciplina.get("indice_nuova_costruzione_mc_mq")
    if indice_proposto_mc_mq is None or limit is None:
        checks.append({"parametro": "indice_nuova_costruzione_mc_mq", "esito": "VER", "proposto": indice_proposto_mc_mq, "limite": limit})
    else:
        checks.append({"parametro": "indice_nuova_costruzione_mc_mq", "esito": "SUPERA_LIMITE" if indice_proposto_mc_mq > limit else "OK", "proposto": indice_proposto_mc_mq, "limite": limit})
    if altezza_proposta_m is not None and disciplina.get("altezza_max_m") is not None:
        h = disciplina["altezza_max_m"]
        checks.append({"parametro": "altezza_max_m", "esito": "SUPERA_LIMITE" if altezza_proposta_m > h else "OK", "proposto": altezza_proposta_m, "limite": h})
    else:
        checks.append({"parametro": "altezza_max_m", "esito": "VER", "proposto": altezza_proposta_m, "limite": disciplina.get("altezza_max_m")})
    return {"checks": checks, "stato": "SUPERA_LIMITE" if any(c["esito"] == "SUPERA_LIMITE" for c in checks) else "VER_LIMITI_NON_CONFERMATI", "citazione": disciplina.get("citazione"), "articolo": disciplina.get("articolo"), "fonte": disciplina.get("fonte")}


def verifica_bologna(*, tessuto: str | None = None, x: float | None = None, y: float | None = None, indice_proposto_mc_mq: float | None = None, altezza_proposta_m: float | None = None) -> dict[str, Any]:
    identified = query_tessuto(tessuto=tessuto, x=x, y=y)
    result = {**identified, "cartiglio": CARTIGLIO}
    if identified.get("disciplina"):
        result["confronto"] = confronta_indici(identified["disciplina"], indice_proposto_mc_mq=indice_proposto_mc_mq, altezza_proposta_m=altezza_proposta_m)
        result["gate"] = result["confronto"]["stato"]
    else:
        result["gate"] = identified["stato"]
    return result
