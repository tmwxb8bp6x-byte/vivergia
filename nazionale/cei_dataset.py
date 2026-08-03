"""Valori/soglie CEI codificati senza redistribuire testo normativo."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

DATA = Path(__file__).resolve().parents[1] / "data" / "nazionale" / "cei_soglie"
SOURCE = "https://www.ceinorme.it/documenti-gratuiti"


def build_cei_dataset() -> dict[str, Any]:
    # Valori gia' presenti nel modello D3; tutti restano VER fino a riscontro
    # sull'edizione ufficiale e alla conferma del perito.
    return {
        "stato": "VER_DA_RISCONTRARE_SU_PDF_UFFICIALE",
        "data_ingest": date.today().isoformat(),
        "fonte_url": SOURCE,
        "norme": [
            {"codice": "CEI 0-21", "versione": "2022-03", "ambito": "BT", "atto": "§8.5", "soglie": [
                {"funzione": "59.S1", "valore": "1.10 Vn", "tempo": "<= 3 s; media mobile 10 min", "stato": "VER"},
                {"funzione": "59.S2", "valore": "1.15 Vn", "tempo": "0.2 s", "stato": "VER"},
                {"funzione": "27.S1", "valore": "0.85 Vn", "tempo": "1.5 s", "stato": "VER"},
                {"funzione": "27.S2", "valore": "0.15 Vn", "tempo": "0.2 s", "stato": "VER"},
                {"funzione": "81>.S1", "valore": "50.2 Hz", "tempo": "0.1 s", "stato": "VER"},
                {"funzione": "81<.S1", "valore": "49.8 Hz", "tempo": "0.1 s", "stato": "VER"},
                {"funzione": "81>.S2", "valore": "51.5 Hz", "tempo": "configurabile", "stato": "VER"},
                {"funzione": "81<.S2", "valore": "47.5 Hz", "tempo": "configurabile", "stato": "VER"},
            ]},
            {"codice": "CEI 0-16", "versione": "da confermare", "ambito": "MT", "atto": "articolo da associare", "soglie": [], "stato": "VER"},
        ],
        "power_limits": [
            {"chiave": "mono_tri", "valore": "6 kW", "atto": "CEI 0-21, articolo da confermare", "stato": "VER"},
            {"chiave": "tipo_a_b", "valore": "11.08 kW", "atto": "CEI 0-21, articolo da confermare", "stato": "VER"},
            {"chiave": "rincalzo", "valore": "20 kW", "atto": "CEI 0-21, articolo da confermare", "stato": "VER"},
        ],
        "nota": "Sono valori strutturati, non una copia del testo CEI; la verifica normativa resta obbligatoria.",
    }


def save_cei_dataset(path: str | Path | None = None) -> Path:
    target = Path(path) if path else DATA / "cei-0-21_0-16_soglie.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(build_cei_dataset(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return target


def crosscheck_unifilare_slots(slots: dict[str, Any], *, connessione: str = "BT") -> dict[str, Any]:
    dataset = build_cei_dataset()
    norma = "CEI 0-16" if connessione.upper() == "MT" else "CEI 0-21"
    return {"stato": "VER", "norma": norma, "slots": slots,
            "soglie": next(item for item in dataset["norme"] if item["codice"] == norma),
            "fonte_url": SOURCE, "nota": "Cross-check informativo; nessuna attestazione di conformita'."}
