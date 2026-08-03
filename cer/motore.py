"""Calcoli CER e preparazione del fascicolo.

Le costanti qui presenti sono una fotografia versionata M6, non una fonte
normativa eterna. I valori soggetti a conferma ufficiale restano marcati VER.
"""

from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import asdict
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any, Protocol

from .modello import CERConfig

M6_RULES: dict[str, Any] = {
    "versione": "CER-M6-2026-08",
    "fonti": [
        {"id": "GSE-CACER-2025-07-16", "stato": "VER", "nota": "ultima fonte locale disponibile"},
        {"id": "GSE-FACILITY-2026-05-06", "stato": "VER", "nota": "finestra 2026 da riscontrare"},
        {"id": "ARERA-TIAD-727-2022", "stato": "VER", "nota": "valori annuali da aggiornare"},
        {"id": "GSE-MAPPA-CP-2024-10-28", "stato": "VER", "nota": "perimetro da rifare alla domanda"},
    ],
    "tip": {
        "fasce": [
            {"max_kw": 200, "fissa": 80, "tetto": 120},
            {"max_kw": 600, "fissa": 70, "tetto": 110},
            {"max_kw": 1000, "fissa": 60, "tetto": 100},
        ],
        "pz_riferimento": 180,
        "maggiorazione": {"nord": 10, "centro": 4, "sud_isole": 0},
        "durata_anni": 20,
        "stato": "VER",
    },
    "arera": {
        "trasmissione_eur_mwh": 10.57,
        "distribuzione_eur_mwh": 0.65,
        "perdite": {"BT": 0.026, "MT": 0.012},
        "stato": "VER",
    },
    "pnrr": {
        "percentuale": 0.40,
        "massimali_eur_kw": [
            {"max_kw": 20, "valore": 1500},
            {"max_kw": 200, "valore": 1200},
            {"max_kw": 600, "valore": 1100},
            {"max_kw": 1000, "valore": 1050},
        ],
        "popolazione_massima": 50000,
        "facility_2026": "VER",
    },
    "ammissibilita": {
        "nuovo_massimo_kw": 1000,
        "quota_esistente_massima": 0.30,
        "giorni_domanda_gse": 120,
        "stato": "VER",
    },
}


def regole_m6() -> dict[str, Any]:
    """Restituisce una copia serializzabile delle regole, per lo snapshot pratica."""
    return json.loads(json.dumps(M6_RULES))


def _status(ok: bool | None, message: str, code: str) -> dict[str, Any]:
    return {"codice": code, "stato": "OK" if ok is True else "BLOCCATA" if ok is False else "VER", "messaggio": message}


class GSECabinaPrimariaAdapter(Protocol):
    def lookup(self, pod: Any) -> dict[str, Any]: ...


class MappaGSEPlaceholder:
    """Adapter sicuro: non dichiara mai un codice CP senza risposta GSE."""

    def lookup(self, pod: Any) -> dict[str, Any]:
        return {"pod_id": pod.id, "codice": None, "stato": "VER", "fonte": "Mappa GSE da riscontrare"}


def check_primary_cabin(config: CERConfig, map_results: dict[str, dict[str, Any]] | None = None) -> dict[str, Any]:
    results = map_results or {}
    rows = []
    codes: set[str] = set()
    missing: list[str] = []
    for pod in config.pod:
        result = results.get(pod.id)
        code = (result or {}).get("codice") or pod.cabina_primaria
        state = (result or {}).get("stato", "VER")
        if code:
            codes.add(code)
        else:
            missing.append(pod.id)
        rows.append({"pod_id": pod.id, "codice": code, "stato": state})
    if missing:
        overall = "VER"
        message = "Codice cabina primaria mancante: verificare sulla mappa GSE aggiornata."
    elif len(codes) != 1:
        overall = "BLOCCATA"
        message = "I POD non risultano nella stessa cabina primaria."
    else:
        overall = "OK"
        message = "Tutti i POD risultano nella stessa cabina primaria, secondo il dato fornito."
    return {"stato": overall, "messaggio": message, "pod": rows, "codici": sorted(codes), "fonte": "GSE mappa CP · M6"}


def calculate_shared_energy(hourly: list[dict[str, Any]]) -> dict[str, Any]:
    """Calcola min(immessa, prelevata) per ogni ora e il totale."""
    by_hour: dict[str, dict[str, float]] = defaultdict(lambda: {"immessa_kwh": 0.0, "prelevata_kwh": 0.0})
    for row in hourly:
        timestamp = str(row["timestamp"])
        injected = float(row.get("immessa_kwh", 0) or 0)
        withdrawn = float(row.get("prelevata_kwh", 0) or 0)
        if injected < 0 or withdrawn < 0:
            raise ValueError("Energia oraria negativa")
        by_hour[timestamp]["immessa_kwh"] += injected
        by_hour[timestamp]["prelevata_kwh"] += withdrawn
    rows = []
    for timestamp in sorted(by_hour):
        data = by_hour[timestamp]
        rows.append({**data, "timestamp": timestamp, "condivisa_kwh": min(data["immessa_kwh"], data["prelevata_kwh"])})
    return {"ore": rows, "totale_immessa_kwh": sum(r["immessa_kwh"] for r in rows), "totale_prelevata_kwh": sum(r["prelevata_kwh"] for r in rows), "totale_condivisa_kwh": sum(r["condivisa_kwh"] for r in rows), "stato": "OK", "fonte": "misure orarie configurazione"}


def allocate_shared_energy(config: CERConfig, shared_energy_kwh: float, consumption_by_member_kwh: dict[str, float] | None = None) -> dict[str, Any]:
    """Ripartisce l'energia condivisa senza assumere una regola normativa fissa.

    ``pro_rata`` usa i prelievi forniti; se mancano, resta VER e usa una
    ripartizione uguale solo come scenario tecnico. ``custom`` richiede quote
    esplicite che sommino a 1.
    """
    member_ids = [member.id for member in config.membri]
    if not member_ids:
        return {"stato": "BLOCCATA", "messaggio": "Nessun membro configurato.", "quote": {}}
    if config.regola_riparto == "custom":
        shares = {member_id: float(config.quota_custom.get(member_id, 0)) for member_id in member_ids}
        if abs(sum(shares.values()) - 1.0) > 1e-9 or any(value < 0 for value in shares.values()):
            return {"stato": "BLOCCATA", "messaggio": "Le quote custom devono essere non negative e sommare a 1.", "quote": shares}
        status = "OK"
    elif config.regola_riparto == "pro_rata":
        consumption = {member_id: float((consumption_by_member_kwh or {}).get(member_id, 0)) for member_id in member_ids}
        total_consumption = sum(consumption.values())
        if total_consumption <= 0:
            shares = {member_id: 1 / len(member_ids) for member_id in member_ids}
            status = "VER"
        else:
            shares = {member_id: value / total_consumption for member_id, value in consumption.items()}
            status = "OK"
    else:
        shares = {member_id: 1 / len(member_ids) for member_id in member_ids}
        status = "OK"
    return {"stato": status, "regola": config.regola_riparto, "energia_condivisa_kwh": _money(shared_energy_kwh), "quote": shares, "energia_per_membro_kwh": {member_id: _money(shared_energy_kwh * share) for member_id, share in shares.items()}}


def _tip_rate(power_kw: float, pz_eur_mwh: float, region: str) -> tuple[float, float, float]:
    bands = M6_RULES["tip"]["fasce"]
    band = next((item for item in bands if power_kw <= item["max_kw"]), None)
    if band is None:
        raise ValueError("Potenza CER oltre 1 MW")
    uplift = M6_RULES["tip"]["maggiorazione"].get(region, 0)
    raw = band["fissa"] + max(0, M6_RULES["tip"]["pz_riferimento"] - pz_eur_mwh) + uplift
    return min(raw, band["tetto"]), raw, band["tetto"]


def _money(value: float | Decimal) -> float:
    return float(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def calculate_incentives(config: CERConfig, shared_energy_kwh: float, pz_eur_mwh: float, region: str = "nord", costo_investimento_eur: float | None = None) -> dict[str, Any]:
    rate, raw_rate, cap = _tip_rate(config.potenza_totale_kw, pz_eur_mwh, region)
    shared_mwh = shared_energy_kwh / 1000
    tip = shared_mwh * rate
    arera = M6_RULES["arera"]
    transmission = shared_mwh * arera["trasmissione_eur_mwh"]
    same_building = config.tipo == "AUC"
    distribution = shared_mwh * arera["distribuzione_eur_mwh"] if same_building and config.potenza_totale_kw < 1000 else 0.0
    voltage = next((p.tensione for p in config.pod if p.tensione), "BT")
    loss_restitution = shared_mwh * pz_eur_mwh * arera["perdite"][voltage]
    pnrr_cap = next((x["valore"] for x in M6_RULES["pnrr"]["massimali_eur_kw"] if config.potenza_totale_kw <= x["max_kw"]), None)
    new_kw = sum(p.potenza_kw for p in config.impianti if not p.esistente)
    pnrr_cost_cap = new_kw * pnrr_cap if pnrr_cap is not None else 0
    pnrr_amount = min(costo_investimento_eur, pnrr_cost_cap) * M6_RULES["pnrr"]["percentuale"] if costo_investimento_eur is not None else None
    return {
        "versione_regole": M6_RULES["versione"],
        "tip": {"aliquota_eur_mwh": _money(rate), "aliquota_non_cappata_eur_mwh": _money(raw_rate), "tetto_eur_mwh": cap, "energia_mwh": _money(shared_mwh), "valore_eur": _money(tip), "stato": "VER"},
        "arera": {"trasmissione_eur": _money(transmission), "distribuzione_eur": _money(distribution), "restituzione_perdite_eur": _money(loss_restitution), "tensione": voltage, "stato": "VER"},
        "pnrr": {"potenza_nuova_kw": new_kw, "massimale_costo_eur_kw": pnrr_cap, "costo_ammissibile_teorico_eur": _money(pnrr_cost_cap), "contributo_teorico_eur": _money(pnrr_amount) if pnrr_amount is not None else None, "stato": "VER", "nota": "Facility 2026 e cumulo da riscontrare sull'ultima fonte GSE"},
    }


def check_eligibility(config: CERConfig) -> dict[str, Any]:
    rules = M6_RULES["ammissibilita"]
    checks = []
    total = config.potenza_totale_kw
    too_large = [p.id for p in config.impianti if not p.esistente and p.potenza_kw > rules["nuovo_massimo_kw"]]
    checks.append(_status(not too_large, "Potenza dei nuovi impianti entro 1 MW." if not too_large else f"Nuovi impianti oltre 1 MW: {too_large}", "NUOVO_MAX_1MW"))
    existing_kw = sum(p.potenza_kw for p in config.impianti if p.esistente)
    share = existing_kw / total if total else None
    checks.append(_status(None if share is None else share <= rules["quota_esistente_massima"], "Quota impianti esistenti entro il 30% oppure dato mancante." if share is None or share <= rules["quota_esistente_massima"] else "Quota impianti esistenti oltre il 30%.", "ESISTENTI_30PCT"))
    incentivized = [p.id for p in config.impianti if p.esistente and p.incentivato]
    checks.append(_status(not incentivized, "Nessun impianto esistente incentivato." if not incentivized else f"Impianti esistenti incentivati: {incentivized}", "NO_CUMULO_ESISTENTI"))
    checks.append(_status(config.soggetto.mandato_gse, "Mandato GSE del referente da verificare." if config.soggetto.mandato_gse is None else "Referente CER configurato come dichiarante.", "REFERENTE_DICHIARANTE"))
    pnrr_ok = None if config.popolazione_comune is None else config.popolazione_comune < M6_RULES["pnrr"]["popolazione_massima"]
    checks.append(_status(pnrr_ok, "Ammissibilità PNRR da verificare." if pnrr_ok is None else "Comune sotto la soglia PNRR." if pnrr_ok else "Comune sopra la soglia PNRR.", "PNRR_COMUNE"))
    deadlines = []
    for plant in config.impianti:
        if plant.data_esercizio:
            deadlines.append({"impianto_id": plant.id, "scadenza": (plant.data_esercizio + timedelta(days=rules["giorni_domanda_gse"])).isoformat()})
    hard_fail = [c for c in checks if c["stato"] == "BLOCCATA"]
    return {"stato": "BLOCCATA" if hard_fail else "VER" if any(c["stato"] == "VER" for c in checks) else "OK", "checks": checks, "potenza_totale_kw": total, "potenza_esistente_kw": existing_kw, "quota_esistente": share, "scadenze_gse": deadlines, "nota": "Domanda GSE entro 120 giorni dall'entrata in esercizio; referente = dichiarante; il software non firma."}


def _write_package_files(output_dir: Path, config: CERConfig, report: dict[str, Any]) -> list[str]:
    from disegni.fascicolo_d8 import _preview_index, _write_report_pdf, write_docx, write_xlsx

    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / "cer-report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False, default=lambda value: value.isoformat() if isinstance(value, date) else str(value)), encoding="utf-8")
    write_docx(output_dir / "cer-relazione.docx", f"Relazione CER · {config.soggetto.denominazione}", [
        f"Configurazione: {config.tipo}", f"Referente/dichiarante: {config.soggetto.referente}", f"Potenza complessiva: {config.potenza_totale_kw:.2f} kW", f"Energia condivisa: {report['energia']['totale_condivisa_kwh']:.2f} kWh", "Perimetro cabina primaria: VER se non riscontrato sulla mappa GSE aggiornata.", "La pratica è una bozza: il software non firma.",
    ])
    write_xlsx(output_dir / "cer-computo.xlsx", "CER", [["Voce", "Valore", "Stato"], ["Potenza impianti", config.potenza_totale_kw, "VER"], ["Costi", "DA COMPLETARE", "VER"], ["Contributo PNRR", report["incentivi"]["pnrr"]["contributo_teorico_eur"], "VER"]])
    (output_dir / "cer-pratica-gse.json").write_text(json.dumps({"stato": "BOZZA", "dichiarante": config.soggetto.referente, "versione_regole": config.versione_regole, "iter": ["costituzione CER", "verifica cabina primaria", "connessione/GAUDI", "domanda GSE entro 120 giorni", "esito GSE"]}, indent=2, ensure_ascii=False), encoding="utf-8")
    _write_report_pdf(output_dir / "cer-anteprima.pdf", "Fascicolo CER · anteprima", [("Regole", config.versione_regole), ("Stato", report["stato"]), ("Energia condivisa", f"{report['energia']['totale_condivisa_kwh']:.2f} kWh"), ("Perimetro", report["cabina_primaria"]["stato"])])
    _preview_index(output_dir / "cer-indice.pdf", [{"codice": "CER-R1", "titolo": "Relazione CER", "formato": "DOCX", "stato": "bozza DA VALIDARE"}, {"codice": "CER-C1", "titolo": "Computo", "formato": "XLSX", "stato": "VER"}, {"codice": "CER-GSE", "titolo": "Pratica GSE", "formato": "JSON", "stato": "BOZZA"}])
    return [str(p) for p in sorted(output_dir.iterdir())]


def build_cer_package(config: CERConfig, hourly: list[dict[str, Any]], pz_eur_mwh: float, output_dir: str | Path | None = None, map_results: dict[str, dict[str, Any]] | None = None, region: str = "nord", costo_investimento_eur: float | None = None) -> dict[str, Any]:
    energy = calculate_shared_energy(hourly)
    report = {"versione_regole": M6_RULES["versione"], "stato": "BOZZA", "config": config.to_dict(), "cabina_primaria": check_primary_cabin(config, map_results), "ammissibilita": check_eligibility(config), "energia": energy, "incentivi": calculate_incentives(config, energy["totale_condivisa_kwh"], pz_eur_mwh, region, costo_investimento_eur)}
    if output_dir:
        report["files"] = _write_package_files(Path(output_dir), config, report)
    return report
