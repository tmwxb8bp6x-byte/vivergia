"""42 Definizioni Tecniche Uniformi (RET, DPCM 20/10/2016) come base condivisa.

Vocabolario ufficiale e COGENTE delle misure edilizie: il motore parla la stessa
lingua di ogni comune. Le comunali aggiungono solo i VALORI-LIMITE; la definizione
(cosa e' la SUL, l'altezza dell'edificio, la distanza...) e' identica ovunque.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

_DATASET = Path(__file__).resolve().parents[1] / "dati" / "definizioni-uniformi" / "definizioni_tecniche_uniformi_ret.json"


def _load() -> dict[str, Any]:
    return json.loads(_DATASET.read_text(encoding="utf-8"))


def definizioni() -> list[dict[str, Any]]:
    """Le 42 DTU ufficiali (numero, nome, sigla, dimensionale)."""
    return _load()["definizioni"]


def dimensionali() -> list[dict[str, Any]]:
    """Le DTU che pesano sui controlli dimensionali (SUL, altezze, distanze, volume...)."""
    return [d for d in definizioni() if d.get("dimensionale")]


def dtu_per_parametro(chiave: str | None) -> dict[str, Any] | None:
    """Data una chiave-parametro (del progetto o del ruleset comunale), ritorna la DTU ufficiale."""
    if not chiave:
        return None
    data = _load()
    voci = data["mappa_parametri"]["voci"]
    if chiave in voci:
        n = voci[chiave]["dtu_n"]
        return next((x for x in data["definizioni"] if x["n"] == n), None)
    k = str(chiave).lower()
    for x in data["definizioni"]:
        if k in [a.lower() for a in x.get("alias_motore", [])]:
            return x
    return None


def cogenza() -> str:
    return _load()["manifest"]["cogenza"]
