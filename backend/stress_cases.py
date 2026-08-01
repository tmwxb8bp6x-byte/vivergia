from __future__ import annotations

import argparse
import json
import random
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Iterable, List, Optional, Sequence

from .config import BASE_DIR, MOTORE_DOGANE_DIR
from .officina_fixtures import FV_MONTHLY_PROFILE
from .validators.adm_xml import load_energia_elettrica_schema

if str(MOTORE_DOGANE_DIR) not in sys.path:
    sys.path.insert(0, str(MOTORE_DOGANE_DIR))

from calcolo import calcola  # noqa: E402
from genera import SEMESTRALE_2026_SCHEMA_PROVVISORIO, genera_xml  # noqa: E402
from modello import Contatore, Dichiarazione, Impianto, MeseEnergia, PERIODI, Titolare  # noqa: E402
from parametri_fiscali import (  # noqa: E402
    ALIQUOTA_ACCISA_EUR_MWH,
    REGIME_FISCALE_ASSOGGETTATO,
    REGIME_FISCALE_RINNOVABILI_USO_ESENTE,
)


ANCHORS_PATH = BASE_DIR / "backend" / "fixtures" / "officina_ancore_reali.json"
CENT = Decimal("0.01")


@dataclass(frozen=True)
class StressHardware:
    fascia_kw: str
    potenza_kwp_dc: float
    potenza_kw_ac: float
    connessione_tipo: str
    tensione: str
    fase: str
    cabina_presente: bool
    trasformatore_kva: Optional[float]
    accumulo_presente: bool
    accumulo_kwh: Optional[float]
    produzione_annua_kwh: float
    autoconsumo_ratio: float


@dataclass
class StressCase:
    key: str
    fonte: str
    periodo: str
    anno_imposta: int
    regime_fiscale: str
    hardware: StressHardware
    dichiarazione: Dichiarazione
    expected_status: str = "VALIDA"
    expected_reason: str = ""

    @property
    def sotto_soglia(self) -> bool:
        return self.hardware.potenza_kw_ac <= 20.0


@dataclass
class StressFailure:
    key: str
    reason: str
    fonte: str
    periodo: str
    regime_fiscale: str
    potenza_kw_ac: float


@dataclass
class StressReport:
    seed: int
    requested_cases: int
    generated_cases: int
    passed: int = 0
    failed: int = 0
    blocked_attesi: int = 0
    validi_calcolati: int = 0
    annual_xml_validated: int = 0
    semestrale_xml_provvisorio: int = 0
    fv_esente_ok: int = 0
    assoggettati_ok: int = 0
    sotto_soglia_non_dovuta: int = 0
    anchors_loaded: int = 0
    duration_seconds: float = 0.0
    failures: List[StressFailure] = field(default_factory=list)

    @property
    def ok_totale(self) -> int:
        return self.passed + self.blocked_attesi

    def to_dict(self) -> dict:
        data = asdict(self)
        data["ok_totale"] = self.ok_totale
        return data


def fascia_from_kw(potenza_kw_ac: float) -> str:
    if potenza_kw_ac <= 20:
        return "sotto_soglia"
    if potenza_kw_ac <= 50:
        return "20-50"
    if potenza_kw_ac <= 100:
        return "50-100"
    if potenza_kw_ac <= 200:
        return "100-200"
    if potenza_kw_ac <= 500:
        return "200-500"
    return ">500"


def _codice_ditta(index: int) -> str:
    province = ("TO", "GE", "SV", "MI", "CN", "AL", "BG", "VA")
    controls = "ABCDEFGHJKLMNPQRSTUVWXYZ"
    return f"{province[index % len(province)]}E{index % 100000:05d}{controls[index % len(controls)]}"


def _pod(index: int) -> str:
    return f"IT001E{index % 10**14:014d}"


def _periodo_anno(index: int, rng: random.Random) -> tuple[str, int]:
    periodo = rng.choice(("ANNO", "SEM1", "SEM2"))
    if periodo == "ANNO":
        return periodo, 2025
    return periodo, 2026


def _months_for(periodo: str) -> Sequence[int]:
    return PERIODI[periodo]


def monthly_readings(
    produzione_annua_kwh: float,
    autoconsumo_ratio: float,
    periodo: str,
    rng: random.Random,
    *,
    missing_month: bool = False,
    immessa_gt_prodotta: bool = False,
) -> List[MeseEnergia]:
    months = list(_months_for(periodo))
    if missing_month and months:
        months.pop(len(months) // 2)

    base_period_share = sum(FV_MONTHLY_PROFILE[mese - 1] for mese in months)
    weights = [FV_MONTHLY_PROFILE[mese - 1] * rng.uniform(0.92, 1.08) for mese in months]
    weighted_share = sum(weights) or Decimal("0")
    scale = base_period_share / weighted_share if weighted_share else 0

    readings: List[MeseEnergia] = []
    target_period = round(produzione_annua_kwh * base_period_share, 2)
    running = 0.0
    for position, (mese, weight) in enumerate(zip(months, weights), start=1):
        if position == len(months):
            prodotta = max(0.0, round(target_period - running, 2))
        else:
            prodotta = round(produzione_annua_kwh * weight * scale, 2)
            running += prodotta
        immessa = round(prodotta * (1.0 - autoconsumo_ratio), 2)
        readings.append(MeseEnergia(mese=mese, prodotta_kwh=prodotta, immessa_kwh=immessa))

    if immessa_gt_prodotta and readings:
        errored = readings[0]
        errored.immessa_kwh = round(errored.prodotta_kwh + max(1.0, errored.prodotta_kwh * 0.05), 2)
    return readings


def _hardware_for_band(index: int, band: str, rng: random.Random) -> StressHardware:
    ranges = {
        "sotto_soglia": (5.0, 19.95),
        "20-50": (20.01, 50.0),
        "50-100": (50.01, 100.0),
        "100-200": (100.01, 200.0),
        "200-500": (200.01, 500.0),
        ">500": (500.01, 600.0),
    }
    potenza_kw_ac = round(rng.uniform(*ranges[band]), 2)
    potenza_kwp_dc = round(potenza_kw_ac * rng.uniform(1.05, 1.25), 2)
    specific_yield = rng.uniform(980.0, 1380.0)
    produzione_annua = round(potenza_kwp_dc * specific_yield, 2)

    if potenza_kw_ac <= 6:
        connessione_tipo = "BT"
        fase = rng.choice(("monofase", "trifase"))
        tensione = "230 V" if fase == "monofase" else "400 V"
    elif potenza_kw_ac <= 100:
        connessione_tipo = rng.choices(("BT", "MT"), weights=(8, 2))[0]
        fase = "trifase"
        tensione = "400 V" if connessione_tipo == "BT" else "15 kV / 400 V"
    else:
        connessione_tipo = "MT"
        fase = "trifase"
        tensione = rng.choice(("15 kV / 400 V", "20 kV / 400 V"))

    cabina_presente = connessione_tipo == "MT" or (potenza_kw_ac > 200 and rng.random() < 0.35)
    trasformatore_kva = round(max(50.0, potenza_kw_ac * rng.uniform(1.20, 1.60)), 0) if cabina_presente else None
    accumulo_presente = rng.random() < 0.35
    accumulo_kwh = round(potenza_kw_ac * rng.uniform(0.35, 2.25), 2) if accumulo_presente else None

    return StressHardware(
        fascia_kw=band,
        potenza_kwp_dc=potenza_kwp_dc,
        potenza_kw_ac=potenza_kw_ac,
        connessione_tipo=connessione_tipo,
        tensione=tensione,
        fase=fase,
        cabina_presente=cabina_presente,
        trasformatore_kva=trasformatore_kva,
        accumulo_presente=accumulo_presente,
        accumulo_kwh=accumulo_kwh,
        produzione_annua_kwh=produzione_annua,
        autoconsumo_ratio=round(rng.uniform(0.05, 0.92), 4),
    )


def _declaration(
    index: int,
    hardware: StressHardware,
    periodo: str,
    anno: int,
    regime_fiscale: str,
    readings: Sequence[MeseEnergia],
) -> Dichiarazione:
    return Dichiarazione(
        anno=anno,
        periodo=periodo,
        titolare=Titolare(
            codice_ditta=_codice_ditta(index),
            ragione_sociale=f"STRESS CASE {index:05d}",
            partita_iva="00000000000",
            codice_fiscale="00000000000",
            ufficio_adm="ADM Stress",
        ),
        impianto=Impianto(
            potenza_kw=hardware.potenza_kw_ac,
            pod=_pod(index),
            ubicazione=f"Comune stress {index % 97}, provincia demo",
            data_attivazione=f"01/01/{anno}",
            regime="autoconsumo+cessione",
            fonte="FV",
            regime_fiscale=regime_fiscale,
        ),
        contatori=[
            Contatore(matricola=f"M1S{index % 10**10:010d}", tipo="M1"),
            Contatore(matricola=f"M2S{index % 10**10:010d}", tipo="M2"),
        ],
        mesi=list(readings),
        acconti_versati_eur=0.0,
        regime_fiscale=regime_fiscale,
    )


def _edge_cases() -> List[StressCase]:
    rng = random.Random(20260801)
    specs = [
        ("edge-potenza-esatta-20", 20.0, 24.0, 25000.0, False, False, False, "VALIDA", ""),
        ("edge-produzione-zero", 45.0, 52.0, 0.0, False, False, False, "VALIDA", ""),
        (
            "edge-immessa-maggiore-prodotta",
            85.0,
            98.0,
            110000.0,
            False,
            True,
            False,
            "BLOCCATA",
            "immessa maggiore della prodotta",
        ),
        (
            "edge-mesi-mancanti",
            140.0,
            165.0,
            190000.0,
            True,
            False,
            False,
            "BLOCCATA",
            "mesi mancanti",
        ),
        ("edge-valori-estremi-600kwp", 560.0, 600.0, 780000.0, False, False, False, "VALIDA", ""),
        (
            "edge-accumulo-senza-produzione",
            55.0,
            65.0,
            0.0,
            False,
            False,
            True,
            "BLOCCATA",
            "accumulo presente senza produzione",
        ),
    ]
    cases: List[StressCase] = []
    for index, (key, ac_kw, dc_kwp, produzione, missing, immessa_gt, storage_no_prod, status, reason) in enumerate(specs):
        periodo = ("ANNO", "SEM1", "SEM2", "ANNO", "SEM1", "SEM2")[index]
        anno = 2025 if periodo == "ANNO" else 2026
        hardware = StressHardware(
            fascia_kw=fascia_from_kw(ac_kw),
            potenza_kwp_dc=dc_kwp,
            potenza_kw_ac=ac_kw,
            connessione_tipo="MT" if ac_kw > 100 else "BT",
            tensione="15 kV / 400 V" if ac_kw > 100 else "400 V",
            fase="trifase",
            cabina_presente=ac_kw > 100,
            trasformatore_kva=round(ac_kw * 1.4, 0) if ac_kw > 100 else None,
            accumulo_presente=storage_no_prod,
            accumulo_kwh=80.0 if storage_no_prod else None,
            produzione_annua_kwh=produzione,
            autoconsumo_ratio=0.42,
        )
        readings = monthly_readings(
            produzione,
            hardware.autoconsumo_ratio,
            periodo,
            rng,
            missing_month=missing,
            immessa_gt_prodotta=immessa_gt,
        )
        regime = REGIME_FISCALE_RINNOVABILI_USO_ESENTE
        cases.append(
            StressCase(
                key=key,
                fonte="edge",
                periodo=periodo,
                anno_imposta=anno,
                regime_fiscale=regime,
                hardware=hardware,
                dichiarazione=_declaration(index, hardware, periodo, anno, regime, readings),
                expected_status=status,
                expected_reason=reason,
            )
        )
    return cases


def _random_case(index: int, rng: random.Random) -> StressCase:
    bands = ("sotto_soglia", "20-50", "50-100", "100-200", "200-500", ">500")
    band = bands[index % len(bands)]
    hardware = _hardware_for_band(index, band, rng)
    periodo, anno = _periodo_anno(index, rng)
    if hardware.potenza_kw_ac <= 20:
        regime = REGIME_FISCALE_RINNOVABILI_USO_ESENTE
    else:
        regime = rng.choices(
            (REGIME_FISCALE_RINNOVABILI_USO_ESENTE, REGIME_FISCALE_ASSOGGETTATO),
            weights=(88, 12),
        )[0]
    readings = monthly_readings(hardware.produzione_annua_kwh, hardware.autoconsumo_ratio, periodo, rng)
    return StressCase(
        key=f"stress-{index:05d}",
        fonte="synthetic",
        periodo=periodo,
        anno_imposta=anno,
        regime_fiscale=regime,
        hardware=hardware,
        dichiarazione=_declaration(index, hardware, periodo, anno, regime, readings),
    )


def _anchor_case(payload: dict, index: int) -> StressCase:
    periodo = payload.get("periodo", "ANNO")
    anno = int(payload.get("anno_imposta", 2025 if periodo == "ANNO" else 2026))
    potenza_ac = float(payload["potenza_kw_ac"])
    produzione = float(payload["produzione_annua_kwh"])
    hardware = StressHardware(
        fascia_kw=payload.get("fascia_kw", fascia_from_kw(potenza_ac)),
        potenza_kwp_dc=float(payload["potenza_kwp_dc"]),
        potenza_kw_ac=potenza_ac,
        connessione_tipo=payload["connessione"]["tipo"],
        tensione=payload["connessione"]["tensione"],
        fase=payload["connessione"]["fase"],
        cabina_presente=bool(payload["cabina_trasformatore"]["presente"]),
        trasformatore_kva=payload["cabina_trasformatore"].get("kva"),
        accumulo_presente=bool(payload["accumulo"]["presente"]),
        accumulo_kwh=payload["accumulo"].get("kwh"),
        produzione_annua_kwh=produzione,
        autoconsumo_ratio=float(payload.get("autoconsumo_ratio_sintetico", 0.40)),
    )
    rng = random.Random(index)
    readings = monthly_readings(produzione, hardware.autoconsumo_ratio, periodo, rng)
    regime = payload.get("regime_fiscale", REGIME_FISCALE_RINNOVABILI_USO_ESENTE)
    return StressCase(
        key=payload["key"],
        fonte="anchor",
        periodo=periodo,
        anno_imposta=anno,
        regime_fiscale=regime,
        hardware=hardware,
        dichiarazione=_declaration(index, hardware, periodo, anno, regime, readings),
    )


def load_anchor_cases(path: Path = ANCHORS_PATH, start_index: int = 900000) -> List[StressCase]:
    if not path.exists():
        return []
    payload = json.loads(path.read_text(encoding="utf-8"))
    items = payload.get("casi", payload if isinstance(payload, list) else [])
    return [_anchor_case(item, start_index + index) for index, item in enumerate(items)]


def generate_stress_cases(count: int, seed: int = 20260801, anchors_path: Path = ANCHORS_PATH) -> List[StressCase]:
    rng = random.Random(seed)
    cases = _edge_cases()
    cases.extend(load_anchor_cases(anchors_path, start_index=900000))
    while len(cases) < count:
        cases.append(_random_case(len(cases), rng))
    return cases[:count]


def business_validation_errors(case: StressCase) -> List[str]:
    errors = case.dichiarazione.valida()
    if case.hardware.accumulo_presente and case.dichiarazione.tot_prodotta == 0:
        errors.append("Accumulo presente senza produzione: dati incoerenti.")
    return errors


def _expected_accisa_assoggettato(dichiarazione: Dichiarazione) -> float:
    autoconsumo = Decimal(str(dichiarazione.tot_autoconsumo))
    amount = autoconsumo / Decimal("1000.0") * ALIQUOTA_ACCISA_EUR_MWH
    return float(amount.quantize(CENT, rounding=ROUND_HALF_UP))


def _check_invariants(case: StressCase, result) -> Optional[str]:
    total = Decimal(str(result.tot_autoconsumo_kwh)) + Decimal(str(result.tot_immessa_kwh))
    produced = Decimal(str(result.tot_prodotta_kwh))
    if abs(produced - total) > Decimal("0.03"):
        return f"produzione != autoconsumo + immessa ({produced} vs {total})"

    if case.sotto_soglia and result.accisa_dovuta_eur != 0.0:
        return "sotto soglia con accisa diversa da zero"

    if result.regime_fiscale == REGIME_FISCALE_RINNOVABILI_USO_ESENTE:
        if result.accisa_dovuta_eur != 0.0:
            return "FV esente con accisa diversa da zero"
        if list(result.quadri) != ["A_produzione", "G_energia_ceduta_rete"]:
            return f"FV esente con quadri non ammessi: {list(result.quadri)}"

    if result.regime_fiscale == REGIME_FISCALE_ASSOGGETTATO:
        expected = _expected_accisa_assoggettato(case.dichiarazione)
        if result.accisa_dovuta_eur != expected:
            return f"assoggettato accisa errata: attesa {expected}, ottenuta {result.accisa_dovuta_eur}"
    return None


def _check_xml(case: StressCase, result, xml_dir: Path, annual_schema) -> Optional[str]:
    xml_path = xml_dir / f"{case.key}.xml"
    genera_xml(case.dichiarazione, result, str(xml_path))
    if case.periodo == "ANNO":
        if not annual_schema.is_valid(str(xml_path)):
            first_error = next(annual_schema.iter_errors(str(xml_path)), None)
            return f"XML annuale non valido: {first_error}"
        return None

    root = ET.parse(xml_path).getroot()
    if root.tag != "DichiarazioneSemestraleEnergiaElettricaProvvisoria":
        return f"XML semestrale root inattesa: {root.tag}"
    if root.attrib.get("schema") != SEMESTRALE_2026_SCHEMA_PROVVISORIO:
        return "XML semestrale senza schema provvisorio atteso"
    if root.attrib.get("validazione_xsd") != "NON_ESEGUITA_XSD_2026_NON_PUBBLICO":
        return "XML semestrale non marcato come provvisorio"
    return None


def run_stress_test(
    count: int,
    seed: int = 20260801,
    *,
    xml_dir: Optional[Path] = None,
    anchors_path: Path = ANCHORS_PATH,
    max_failures: int = 50,
) -> StressReport:
    start = time.perf_counter()
    cases = generate_stress_cases(count, seed=seed, anchors_path=anchors_path)
    report = StressReport(
        seed=seed,
        requested_cases=count,
        generated_cases=len(cases),
        anchors_loaded=len(load_anchor_cases(anchors_path)),
    )
    annual_schema = load_energia_elettrica_schema()

    temp_context = tempfile.TemporaryDirectory(prefix="vivergia-stress-xml-") if xml_dir is None else None
    target_dir = Path(temp_context.name) if temp_context is not None else xml_dir
    target_dir.mkdir(parents=True, exist_ok=True)

    try:
        for case in cases:
            try:
                errors = business_validation_errors(case)
                if case.expected_status == "BLOCCATA":
                    if errors:
                        report.blocked_attesi += 1
                        continue
                    raise AssertionError(f"caso limite non bloccato: {case.expected_reason}")
                if errors:
                    raise AssertionError(f"validazione inattesa: {errors}")

                diritto = 0 if case.regime_fiscale == REGIME_FISCALE_RINNOVABILI_USO_ESENTE else None
                quota_esente = case.dichiarazione.tot_autoconsumo if case.regime_fiscale == REGIME_FISCALE_RINNOVABILI_USO_ESENTE else None
                result = calcola(case.dichiarazione, quota_esente_kwh=quota_esente, diritto_licenza_eur=diritto)

                invariant_error = _check_invariants(case, result)
                if invariant_error:
                    raise AssertionError(invariant_error)

                xml_error = _check_xml(case, result, target_dir, annual_schema)
                if xml_error:
                    raise AssertionError(xml_error)

                report.validi_calcolati += 1
                if case.periodo == "ANNO":
                    report.annual_xml_validated += 1
                else:
                    report.semestrale_xml_provvisorio += 1
                if result.regime_fiscale == REGIME_FISCALE_RINNOVABILI_USO_ESENTE:
                    report.fv_esente_ok += 1
                if result.regime_fiscale == REGIME_FISCALE_ASSOGGETTATO:
                    report.assoggettati_ok += 1
                if case.sotto_soglia:
                    report.sotto_soglia_non_dovuta += 1
                report.passed += 1
            except Exception as exc:  # noqa: BLE001 - il report deve catturare ogni crash.
                report.failed += 1
                if len(report.failures) < max_failures:
                    report.failures.append(
                        StressFailure(
                            key=case.key,
                            reason=str(exc),
                            fonte=case.fonte,
                            periodo=case.periodo,
                            regime_fiscale=case.regime_fiscale,
                            potenza_kw_ac=case.hardware.potenza_kw_ac,
                        )
                    )
    finally:
        if temp_context is not None:
            temp_context.cleanup()

    report.duration_seconds = round(time.perf_counter() - start, 3)
    return report


def _print_report(report: StressReport) -> None:
    print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Stress test deterministico del motore Dogane Vivergia.")
    parser.add_argument("--cases", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=20260801)
    parser.add_argument("--xml-dir", type=Path, default=None)
    parser.add_argument("--anchors", type=Path, default=ANCHORS_PATH)
    parser.add_argument("--report", type=Path, default=None)
    args = parser.parse_args(argv)

    report = run_stress_test(args.cases, seed=args.seed, xml_dir=args.xml_dir, anchors_path=args.anchors)
    payload = json.dumps(report.to_dict(), ensure_ascii=False, indent=2)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(payload + "\n", encoding="utf-8")
    print(payload)
    return 0 if report.failed == 0 and report.ok_totale == report.generated_cases else 1


if __name__ == "__main__":
    raise SystemExit(main())
