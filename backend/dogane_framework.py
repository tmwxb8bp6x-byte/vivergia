"""Gate del framework Dogane validato con il benchmark pubblico Sandrigo.

Questo modulo verifica esclusivamente il guscio amministrativo: soglia
officina, formato licenza, diritto annuale e canale dichiarativo. Non calcola
accise e non certifica l'AD-1 integrale.
"""
from __future__ import annotations

import json
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

_BENCHMARK_PATH = Path(__file__).resolve().parents[1] / "dati" / "benchmark_dogane_officina_sandrigo.json"
_LICENZA_RE = re.compile(r"^IT\d{2}[A-Z]{3}\d{5}[A-Z]$")
_SOGLIA_KW = Decimal("20")


def _benchmark() -> dict[str, Any]:
    return json.loads(_BENCHMARK_PATH.read_text(encoding="utf-8"))


def _money(value: Any) -> Decimal | None:
    if value is None or value == "":
        return None
    try:
        return Decimal(str(value)).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError, TypeError):
        return None


def verifica_framework(
    potenza_kw: float | int | Decimal,
    *,
    licenza_adm: str | None = None,
    diritto_licenza_eur: float | str | Decimal | None = None,
    periodo: str = "ANNO",
) -> dict[str, Any]:
    """Verifica il wrapper Dogane senza sostituire il calcolo fiscale.

    I valori di confronto sono caricati dal benchmark versionato e riportano
    fonte/stato. Gli input mancanti restano esplicitamente da completare.
    """
    benchmark = _benchmark()
    licenza_ref = benchmark["licenza_officina_elettrica"]
    dichiarazione_ref = benchmark["dichiarazione_annuale"]
    riferimento = {
        "benchmark_id": benchmark["meta"]["id"],
        "fonte": benchmark["meta"]["fonte"],
        "data_raccolta": benchmark["meta"]["data_raccolta"],
        "stato": benchmark["meta"]["stato"],
        "url": benchmark["fonti"][0]["url"],
    }
    potenza = Decimal(str(potenza_kw))
    officina = potenza > _SOGLIA_KW
    soglia = {
        "stato": "OBBLIGO_LICENZA" if officina else "NON_OFFICINA",
        "potenza_kw": float(potenza),
        "soglia_kw": float(_SOGLIA_KW),
        "regola": licenza_ref["soglia_officina"],
        "base_legale": licenza_ref["base_legale"],
        "provenienza": riferimento,
    }

    licenza = (licenza_adm or "").strip().upper()
    if not officina:
        licenza_gate = {
            "stato": "NON_RICHIESTA_SOTTO_SOGLIA",
            "valore": licenza or None,
            "formato_valido": None,
            "provenienza": riferimento,
        }
    elif not licenza:
        licenza_gate = {
            "stato": "DA_CLIENTE_LICENZA_MANCANTE",
            "valore": None,
            "formato_valido": False,
            "provenienza": riferimento,
        }
    else:
        valido = bool(_LICENZA_RE.fullmatch(licenza))
        licenza_gate = {
            "stato": "FORMATO_OK" if valido else "VER_FORMATO_LICENZA",
            "valore": licenza,
            "formato_valido": valido,
            "pattern": "IT + 2 cifre + 3 lettere + 5 cifre + lettera controllo",
            "provenienza": riferimento,
        }

    diritto_ref = _money(licenza_ref["diritto_licenza_annuale_eur"])
    diritto_input = _money(diritto_licenza_eur)
    if not officina:
        diritto_gate = {
            "stato": "NON_RICHIESTO_SOTTO_SOGLIA",
            "input_eur": float(diritto_input) if diritto_input is not None else None,
            "benchmark_eur": float(diritto_ref),
            "provenienza": riferimento,
        }
    elif diritto_input is None:
        diritto_gate = {
            "stato": "DA_CLIENTE_DIRITTO_MANCANTE",
            "input_eur": None,
            "benchmark_eur": float(diritto_ref),
            "provenienza": riferimento,
        }
    else:
        uguale = diritto_input == diritto_ref
        diritto_gate = {
            "stato": "OK_BENCHMARK" if uguale else "DIVERGENZA_BENCHMARK",
            "input_eur": float(diritto_input),
            "benchmark_eur": float(diritto_ref),
            "differenza_eur": float(diritto_input - diritto_ref),
            "provenienza": riferimento,
        }

    canale = {
        "stato": "PREVISTO_DICHIARAZIONE_ANNUALE" if periodo == "ANNO" else "DA_VERIFICARE_PERIODO",
        "cadenza": dichiarazione_ref["cadenza"],
        "portale": dichiarazione_ref["canale"],
        "invio_automatico": False,
        "provenienza": riferimento,
    }
    ad1 = {
        "stato": "VUOTO_DA_CLIENTE",
        "label": "AD-1 integrale: DA CLIENTE / DOGANALISTA",
        "include": ["quadri dichiarativi", "dati energia", "calcolo accisa", "ricevuta/protocollo"],
        "deposito_automatico": False,
        "nota": "Il benchmark non contiene un AD-1 integrale pubblico; Vivergia prepara una bozza e non deposita.",
        "provenienza": riferimento,
    }
    return {
        "stato": "GUSCIO_DA_VALIDARE",
        "soglia_officina": soglia,
        "licenza_adm": licenza_gate,
        "diritto_licenza": diritto_gate,
        "flusso_dichiarazione": canale,
        "ad1_integrale": ad1,
        "ai_label": "Preparato da AI · DA VALIDARE · supervisione umana",
        "cartiglio": "BOZZA DA VALIDARE - IL SOFTWARE NON FIRMA E NON INVIA",
    }
