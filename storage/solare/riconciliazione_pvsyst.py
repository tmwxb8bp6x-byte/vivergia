"""Runner PVsyst: il report reale è input del professionista, non un dato generato."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from produzione.solare_p50p90 import LossParameters, reconcile


DEFAULT_REPORT = Path(__file__).with_name("pvsyst-report-input-placeholder.json")
P50_NOSTRO_KWH = 26701.197


def run_pvsyst_reconciliation(
    pvsyst_report: dict[str, Any] | None = None,
    *,
    nostro_p50_kwh: float = P50_NOSTRO_KWH,
    tolerance: float = 0.05,
) -> dict[str, Any]:
    losses = LossParameters()
    if not pvsyst_report or pvsyst_report.get("p50_kwh") is None:
        return {
            "cartiglio": "bozza DA VALIDARE - il software non firma",
            "stato": "DA_VALIDARE",
            "motivo": "Serve un report PVsyst reale dello stesso impianto; nessun numero inventato.",
            "nostro_p50_kwh": nostro_p50_kwh,
            "pvsyst_input": None,
            "assunzioni_nostre": {"soiling": losses.soiling, "ohmic_dc": losses.ohmic_dc, "nota": "~3,5% soiling+ohmico; dati M6 da confermare"},
            "riconciliazione": reconcile(nostro_p50_kwh, None, tolerance),
        }
    reference = float(pvsyst_report["p50_kwh"])
    return {
        "cartiglio": "bozza DA VALIDARE - il software non firma",
        "stato": "DA_VALIDARE",
        "motivo": "Il risultato diventa PASS solo dopo controllo del report PVsyst da parte del professionista.",
        "nostro_p50_kwh": nostro_p50_kwh,
        "pvsyst_input": pvsyst_report,
        "assunzioni_nostre": {"soiling": losses.soiling, "ohmic_dc": losses.ohmic_dc, "nota": "~3,5% soiling+ohmico; allineare al breakdown PVsyst"},
        "riconciliazione": reconcile(nostro_p50_kwh, reference, tolerance),
    }


def run_from_json(path: str | Path) -> dict[str, Any]:
    return run_pvsyst_reconciliation(json.loads(Path(path).read_text(encoding="utf-8")))


if __name__ == "__main__":
    print(run_pvsyst_reconciliation())
