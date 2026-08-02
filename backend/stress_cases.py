from __future__ import annotations

import argparse
import json
import random
import sys
import tempfile
import time
import traceback
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any, Iterator, List, Optional, Sequence

from .config import BASE_DIR, MOTORE_DOGANE_DIR
from .officina_fixtures import FV_MONTHLY_PROFILE
from .validators.adm_xml import load_energia_elettrica_schema

if str(MOTORE_DOGANE_DIR) not in sys.path:
    sys.path.insert(0, str(MOTORE_DOGANE_DIR))

from calcolo import calcola  # noqa: E402
from genera import SEMESTRALE_2026_SCHEMA_PROVVISORIO, genera_xml  # noqa: E402
from modello import Contatore, Dichiarazione, Impianto, MeseEnergia, PERIODI, Titolare  # noqa: E402
from parametri_tecnici import SOGLIA_OFFICINA_KW  # noqa: E402
from parametri_fiscali import (  # noqa: E402
    ALIQUOTA_ACCISA_EUR_MWH,
    REGIME_FISCALE_ASSOGGETTATO,
    REGIME_FISCALE_RINNOVABILI_USO_ESENTE,
)


ANCHORS_PATH = BASE_DIR / "backend" / "fixtures" / "officina_ancore_reali.json"
CENT = Decimal("0.01")


@dataclass(frozen=True)
class PABuildingProfile:
    name: str
    kwp_min: float
    kwp_max: float
    carico: str
    connessione_tendenza: str
    autoconsumo_label: str
    autoconsumo_range: tuple[float, float]
    mt_threshold_kwp: float
    accumulo_probability: float


PA_BUILDING_TYPES: tuple[PABuildingProfile, ...] = (
    PABuildingProfile("Scuole", 20, 100, "diurno_estate_chiusa", "BT_MT_SE_GRANDI", "medio-basso", (0.24, 0.48), 85, 0.20),
    PABuildingProfile("Universita/poli", 100, 650, "diurno_247", "MT_CABINA", "medio-alto", (0.55, 0.78), 100, 0.32),
    PABuildingProfile("Ospedali/ASL/IRCCS", 100, 600, "alto_247", "MT_CABINA", "molto alto", (0.78, 0.96), 90, 0.40),
    PABuildingProfile("RSA/case di riposo", 50, 250, "247", "BT_MT", "alto", (0.66, 0.88), 120, 0.35),
    PABuildingProfile("Piscine comunali", 50, 250, "costante", "BT_MT", "alto", (0.70, 0.92), 100, 0.42),
    PABuildingProfile("Palazzetti/centri sportivi", 30, 200, "eventi_serale", "BT_MT", "variabile", (0.25, 0.66), 120, 0.28),
    PABuildingProfile("Depuratori/acquedotti/sollevamento idrico", 50, 400, "costante_247", "MT_CABINA", "altissimo", (0.86, 0.98), 80, 0.45),
    PABuildingProfile("Caserme/questure/VVF/Guardia di Finanza", 50, 400, "247", "MT_CABINA_SE_GRANDI", "alto", (0.65, 0.90), 140, 0.35),
    PABuildingProfile("Carceri/penitenziari", 100, 500, "247", "MT_CABINA", "alto", (0.72, 0.92), 100, 0.38),
    PABuildingProfile("Municipi/uffici/province/regioni/prefetture/tribunali/Ag.Entrate/INPS/INAIL/CCIAA", 20, 150, "diurno_lavorativo", "BT_MT", "medio", (0.38, 0.68), 110, 0.25),
    PABuildingProfile("Musei/biblioteche/teatri", 20, 150, "diurno_eventi", "BT", "medio", (0.36, 0.70), 9999, 0.22),
    PABuildingProfile("Magazzini/depositi/autorimesse/centri rifiuti/mercati", 30, 300, "misto", "BT_MT", "variabile", (0.28, 0.76), 130, 0.30),
    PABuildingProfile("Aeroporti/porti/stazioni", 100, 1200, "alto_247", "MT_AT_CABINA", "alto", (0.70, 0.93), 100, 0.48),
)


def _profile_by_name(name: str) -> PABuildingProfile:
    for profile in PA_BUILDING_TYPES:
        if profile.name == name:
            return profile
    return PABuildingProfile(name or "Ancore reali", 20, 500, "misto", "BT_MT", "variabile", (0.35, 0.75), 120, 0.30)


def _slug(value: str) -> str:
    allowed = []
    for char in value.lower():
        if char.isalnum():
            allowed.append(char)
        elif char in {"/", " ", "-", "_"}:
            allowed.append("-")
    return "-".join(part for part in "".join(allowed).split("-") if part)[:48]


@dataclass(frozen=True)
class StressHardware:
    tipo_edificio_pa: str
    carico: str
    connessione_tendenza: str
    autoconsumo_label: str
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
        return self.hardware.potenza_kw_ac <= SOGLIA_OFFICINA_KW


@dataclass
class StressFailure:
    key: str
    reason: str
    tipo_edificio_pa: str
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
    by_tipo_edificio_pa: dict[str, dict[str, int]] = field(default_factory=dict)

    @property
    def ok_totale(self) -> int:
        return self.passed + self.blocked_attesi

    def to_dict(self) -> dict:
        data = asdict(self)
        data["ok_totale"] = self.ok_totale
        return data


@dataclass
class RobustnessFailure:
    key: str
    reason: str
    input_payload: Any
    stacktrace: str


@dataclass
class RobustnessReport:
    kind: str
    seed: int
    requested_cases: int
    ok: int = 0
    blocked: int = 0
    failed: int = 0
    valid_calculated: int = 0
    annual_xml_validated: int = 0
    semestrale_xml_provvisorio: int = 0
    duration_seconds: float = 0.0
    failures: List[RobustnessFailure] = field(default_factory=list)

    @property
    def ok_totale(self) -> int:
        return self.ok + self.blocked

    def to_dict(self) -> dict:
        data = asdict(self)
        data["ok_totale"] = self.ok_totale
        return data


def fascia_from_kw(potenza_kw_ac: float) -> str:
    if potenza_kw_ac <= SOGLIA_OFFICINA_KW:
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


def _monthly_autoconsumo_ratio(base_ratio: float, carico: str, mese: int, rng: random.Random) -> float:
    if carico == "diurno_estate_chiusa":
        factor = 0.42 if mese in {7, 8} else 0.72 if mese in {6, 9} else 1.06
    elif carico == "diurno_lavorativo":
        factor = 0.68 if mese == 8 else 0.88 if mese in {7, 12} else 1.03
    elif carico == "diurno_eventi":
        factor = 0.78 if mese in {7, 8} else 1.08 if mese in {4, 5, 10, 11, 12} else 0.96
    elif carico == "eventi_serale":
        factor = 0.62 if mese in {6, 7, 8} else 1.15 if mese in {1, 2, 11, 12} else 0.92
    elif carico in {"alto_247", "costante_247", "costante"}:
        factor = 1.05 if mese in {6, 7, 8, 9} else 0.98
    elif carico == "diurno_247":
        factor = 0.95 if mese in {7, 8} else 1.04
    elif carico == "247":
        factor = 1.0
    else:
        factor = 0.86 if mese in {7, 8} else 1.04 if mese in {1, 2, 11, 12} else 0.98
    jitter = rng.uniform(0.94, 1.06)
    return max(0.02, min(0.99, round(base_ratio * factor * jitter, 4)))


def monthly_readings(
    produzione_annua_kwh: float,
    autoconsumo_ratio: float,
    periodo: str,
    rng: random.Random,
    *,
    carico: str = "misto",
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
        monthly_ratio = _monthly_autoconsumo_ratio(autoconsumo_ratio, carico, mese, rng)
        immessa = round(prodotta * (1.0 - monthly_ratio), 2)
        readings.append(MeseEnergia(mese=mese, prodotta_kwh=prodotta, immessa_kwh=immessa))

    if immessa_gt_prodotta and readings:
        errored = readings[0]
        errored.immessa_kwh = round(errored.prodotta_kwh + max(1.0, errored.prodotta_kwh * 0.05), 2)
    return readings


def _connection_for_profile(profile: PABuildingProfile, potenza_kwp_dc: float, rng: random.Random) -> tuple[str, str, str]:
    if profile.connessione_tendenza in {"MT_CABINA", "MT_AT_CABINA"}:
        connessione_tipo = "MT"
    elif profile.connessione_tendenza == "BT":
        connessione_tipo = "BT"
    elif profile.connessione_tendenza == "BT_MT_SE_GRANDI":
        connessione_tipo = "MT" if potenza_kwp_dc >= profile.mt_threshold_kwp else "BT"
    elif profile.connessione_tendenza == "MT_CABINA_SE_GRANDI":
        connessione_tipo = "MT" if potenza_kwp_dc >= profile.mt_threshold_kwp else rng.choices(("BT", "MT"), weights=(6, 4))[0]
    else:
        connessione_tipo = "MT" if potenza_kwp_dc >= profile.mt_threshold_kwp else rng.choices(("BT", "MT"), weights=(7, 3))[0]

    if connessione_tipo == "BT":
        fase = "monofase" if potenza_kwp_dc <= 8 and rng.random() < 0.45 else "trifase"
        tensione = "230 V" if fase == "monofase" else "400 V"
    else:
        fase = "trifase"
        tensione = rng.choice(("15 kV / 400 V", "20 kV / 400 V"))
    return connessione_tipo, tensione, fase


def _hardware_for_profile(index: int, profile: PABuildingProfile, rng: random.Random) -> StressHardware:
    potenza_kwp_dc = round(rng.uniform(profile.kwp_min, profile.kwp_max), 2)
    potenza_kw_ac = round(potenza_kwp_dc / rng.uniform(1.03, 1.20), 2)
    specific_yield = rng.uniform(980.0, 1380.0)
    produzione_annua = round(potenza_kwp_dc * specific_yield, 2)
    connessione_tipo, tensione, fase = _connection_for_profile(profile, potenza_kwp_dc, rng)
    cabina_presente = connessione_tipo == "MT"
    trasformatore_kva = round(max(50.0, potenza_kw_ac * rng.uniform(1.20, 1.60)), 0) if cabina_presente else None
    accumulo_presente = rng.random() < profile.accumulo_probability
    accumulo_kwh = round(potenza_kw_ac * rng.uniform(0.35, 2.25), 2) if accumulo_presente else None
    autoconsumo_ratio = round(rng.uniform(*profile.autoconsumo_range), 4)

    return StressHardware(
        tipo_edificio_pa=profile.name,
        carico=profile.carico,
        connessione_tendenza=profile.connessione_tendenza,
        autoconsumo_label=profile.autoconsumo_label,
        fascia_kw=fascia_from_kw(potenza_kw_ac),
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
        autoconsumo_ratio=autoconsumo_ratio,
    )


def _declaration(
    index: int,
    hardware: StressHardware,
    periodo: str,
    anno: int,
    regime_fiscale: str,
    readings: Sequence[MeseEnergia],
    *,
    pod: Optional[str] = None,
    ragione_sociale: Optional[str] = None,
    ubicazione: Optional[str] = None,
) -> Dichiarazione:
    return Dichiarazione(
        anno=anno,
        periodo=periodo,
        titolare=Titolare(
            codice_ditta=_codice_ditta(index),
            ragione_sociale=ragione_sociale or f"STRESS CASE {index:05d}",
            partita_iva="00000000000",
            codice_fiscale="00000000000",
            ufficio_adm="ADM Stress",
        ),
        impianto=Impianto(
            potenza_kw=hardware.potenza_kw_ac,
            pod=pod or _pod(index),
            ubicazione=ubicazione or f"Comune stress {index % 97}, provincia demo",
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
        ("edge-potenza-esatta-20", "Municipi/uffici/province/regioni/prefetture/tribunali/Ag.Entrate/INPS/INAIL/CCIAA", 20.0, 24.0, 25000.0, False, False, False, "VALIDA", ""),
        ("edge-produzione-zero", "Scuole", 45.0, 52.0, 0.0, False, False, False, "BLOCCATA", "produzione zero"),
        (
            "edge-immessa-maggiore-prodotta",
            "Palazzetti/centri sportivi",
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
            "Universita/poli",
            140.0,
            165.0,
            190000.0,
            True,
            False,
            False,
            "BLOCCATA",
            "mesi mancanti",
        ),
        ("edge-valori-estremi-600kwp", "Aeroporti/porti/stazioni", 560.0, 600.0, 780000.0, False, False, False, "VALIDA", ""),
        (
            "edge-accumulo-senza-produzione",
            "Piscine comunali",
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
    for index, (key, tipo, ac_kw, dc_kwp, produzione, missing, immessa_gt, storage_no_prod, status, reason) in enumerate(specs):
        periodo = ("ANNO", "SEM1", "SEM2", "ANNO", "SEM1", "SEM2")[index]
        anno = 2025 if periodo == "ANNO" else 2026
        profile = _profile_by_name(tipo)
        hardware = StressHardware(
            tipo_edificio_pa=profile.name,
            carico=profile.carico,
            connessione_tendenza=profile.connessione_tendenza,
            autoconsumo_label=profile.autoconsumo_label,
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
            carico=hardware.carico,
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
    profile = PA_BUILDING_TYPES[index % len(PA_BUILDING_TYPES)]
    hardware = _hardware_for_profile(index, profile, rng)
    periodo, anno = _periodo_anno(index, rng)
    if hardware.potenza_kw_ac <= SOGLIA_OFFICINA_KW:
        regime = REGIME_FISCALE_RINNOVABILI_USO_ESENTE
    else:
        regime = rng.choices(
            (REGIME_FISCALE_RINNOVABILI_USO_ESENTE, REGIME_FISCALE_ASSOGGETTATO),
            weights=(88, 12),
        )[0]
    readings = monthly_readings(hardware.produzione_annua_kwh, hardware.autoconsumo_ratio, periodo, rng, carico=hardware.carico)
    return StressCase(
        key=f"stress-{_slug(hardware.tipo_edificio_pa)}-{index:05d}",
        fonte="synthetic",
        periodo=periodo,
        anno_imposta=anno,
        regime_fiscale=regime,
        hardware=hardware,
        dichiarazione=_declaration(index, hardware, periodo, anno, regime, readings),
    )


def _none_float(value, fallback: Optional[float] = None) -> Optional[float]:
    if value is None:
        return fallback
    return float(value)


def _anchor_profile_name(payload: dict) -> str:
    raw = (payload.get("tipo_edificio_pa") or payload.get("tipo_edificio") or "").lower()
    if "scuola" in raw:
        return "Scuole"
    if "mercato" in raw or "capannone" in raw or "rifiuti" in raw or "autorim" in raw:
        return "Magazzini/depositi/autorimesse/centri rifiuti/mercati"
    if "depur" in raw or "acqued" in raw or "sollevamento" in raw:
        return "Depuratori/acquedotti/sollevamento idrico"
    if "osped" in raw or "asl" in raw or "irccs" in raw:
        return "Ospedali/ASL/IRCCS"
    if "rsa" in raw or "riposo" in raw:
        return "RSA/case di riposo"
    if "piscin" in raw:
        return "Piscine comunali"
    if "teatro" in raw or "muse" in raw or "bibliotec" in raw:
        return "Musei/biblioteche/teatri"
    if "aeroport" in raw or "porto" in raw or "stazione" in raw:
        return "Aeroporti/porti/stazioni"
    return "Municipi/uffici/province/regioni/prefetture/tribunali/Ag.Entrate/INPS/INAIL/CCIAA"


def _carico_from_anchor(payload: dict, profile: PABuildingProfile) -> str:
    profilo_carico = (payload.get("profilo_carico") or "").lower()
    if profilo_carico == "continuo_24_7":
        return "costante_247"
    if profilo_carico == "diurno_stagionale":
        return "diurno_estate_chiusa"
    if profilo_carico == "diurno":
        return "diurno_lavorativo"
    return profile.carico


def _autoconsumo_ratio_from_anchor(payload: dict, profile: PABuildingProfile) -> float:
    if payload.get("autoconsumo_ratio_sintetico") is not None:
        return float(payload["autoconsumo_ratio_sintetico"])
    profilo_carico = (payload.get("profilo_carico") or "").lower()
    if profilo_carico == "continuo_24_7":
        return 0.84
    if profilo_carico == "diurno_stagionale":
        return 0.34
    if profilo_carico == "diurno":
        return 0.52
    return sum(profile.autoconsumo_range) / 2


def _anchor_connection(payload: dict, potenza_kwp_dc: float) -> tuple[str, str, str]:
    raw = payload.get("connessione", "BT")
    if isinstance(raw, dict):
        tipo = raw.get("tipo", "BT")
        tensione = raw.get("tensione", "400 V" if tipo == "BT" else "15 kV / 400 V")
        fase = raw.get("fase", "trifase")
        return tipo, tensione, fase

    tipo = str(raw or "BT").upper()
    tensione_v = payload.get("tensione_v")
    if tensione_v:
        tensione = f"{int(tensione_v / 1000)} kV / 400 V" if int(tensione_v) >= 1000 else f"{int(tensione_v)} V"
    else:
        tensione = "400 V" if tipo == "BT" else "15 kV / 400 V"
    fase = payload.get("fasi", "trifase")
    if fase not in {"monofase", "trifase"}:
        fase = "trifase" if potenza_kwp_dc > 6 else "monofase"
    return tipo, tensione, fase


def _anchor_classification(potenza_kw_ac: float) -> str:
    if abs(potenza_kw_ac - SOGLIA_OFFICINA_KW) <= 0.01:
        return "borderline_20_kw"
    if potenza_kw_ac < SOGLIA_OFFICINA_KW:
        return "sotto_soglia"
    return "officina_sopra_soglia"


def _anchor_case(payload: dict, index: int, periodo_override: Optional[str] = None) -> StressCase:
    periodo = periodo_override or payload.get("periodo", "ANNO")
    anno = int(payload.get("anno_imposta", 2025 if periodo == "ANNO" else 2026))
    profile = _profile_by_name(_anchor_profile_name(payload))
    potenza_kwp_dc = float(payload.get("potenza_kwp_dc") or payload.get("potenza_kwp"))
    potenza_ac = _none_float(payload.get("potenza_kw_ac"), round(potenza_kwp_dc / 1.10, 2))
    produzione = _none_float(payload.get("produzione_annua_kwh"), round(potenza_kwp_dc * 1150.0, 2))
    connessione_tipo, tensione, fase = _anchor_connection(payload, potenza_kwp_dc)
    cabina = payload.get("cabina_trasformatore") if isinstance(payload.get("cabina_trasformatore"), dict) else None
    accumulo = payload.get("accumulo") if isinstance(payload.get("accumulo"), dict) else None
    cabina_presente = bool(cabina.get("presente")) if cabina else bool(payload.get("cabina"))
    trasformatore_kva = _none_float(cabina.get("kva") if cabina else payload.get("trasformatore_kva"))
    accumulo_presente = bool(accumulo.get("presente")) if accumulo else bool(payload.get("accumulo"))
    accumulo_kwh = _none_float(accumulo.get("kwh") if accumulo else payload.get("accumulo_kwh"))
    carico = _carico_from_anchor(payload, profile)
    autoconsumo_ratio = _autoconsumo_ratio_from_anchor(payload, profile)
    hardware = StressHardware(
        tipo_edificio_pa=profile.name,
        carico=carico,
        connessione_tendenza=profile.connessione_tendenza,
        autoconsumo_label=profile.autoconsumo_label,
        fascia_kw=payload.get("fascia_kw", fascia_from_kw(potenza_ac)),
        potenza_kwp_dc=potenza_kwp_dc,
        potenza_kw_ac=potenza_ac,
        connessione_tipo=connessione_tipo,
        tensione=tensione,
        fase=fase,
        cabina_presente=cabina_presente,
        trasformatore_kva=trasformatore_kva,
        accumulo_presente=accumulo_presente,
        accumulo_kwh=accumulo_kwh,
        produzione_annua_kwh=produzione,
        autoconsumo_ratio=autoconsumo_ratio,
    )
    rng = random.Random(index)
    readings = monthly_readings(produzione, hardware.autoconsumo_ratio, periodo, rng, carico=hardware.carico)
    regime = payload.get("regime_fiscale") or payload.get("regime") or REGIME_FISCALE_RINNOVABILI_USO_ESENTE
    return StressCase(
        key=payload.get("key") or payload["id"],
        fonte="anchor",
        periodo=periodo,
        anno_imposta=anno,
        regime_fiscale=regime,
        hardware=hardware,
        dichiarazione=_declaration(
            index,
            hardware,
            periodo,
            anno,
            regime,
            readings,
            pod=payload.get("pod"),
            ragione_sociale=payload.get("ente"),
            ubicazione=payload.get("ubicazione"),
        ),
    )


def load_anchor_cases(
    path: Path = ANCHORS_PATH,
    start_index: int = 900000,
    periodi: Optional[Sequence[str]] = None,
) -> List[StressCase]:
    if not path.exists():
        return []
    payload = json.loads(path.read_text(encoding="utf-8"))
    items = payload.get("casi", payload if isinstance(payload, list) else [])
    cases: List[StressCase] = []
    for index, item in enumerate(items):
        selected_periods = periodi or (item.get("periodo", "ANNO"),)
        for offset, periodo in enumerate(selected_periods):
            cases.append(_anchor_case(item, start_index + index * 10 + offset, periodo_override=periodo))
    return cases


def iter_stress_cases(count: int, seed: int = 20260801, anchors_path: Path = ANCHORS_PATH) -> Iterator[StressCase]:
    rng = random.Random(seed)
    produced = 0
    for case in [*_edge_cases(), *load_anchor_cases(anchors_path, start_index=900000)]:
        if produced >= count:
            return
        yield case
        produced += 1
    while produced < count:
        yield _random_case(produced, rng)
        produced += 1


def generate_stress_cases(count: int, seed: int = 20260801, anchors_path: Path = ANCHORS_PATH) -> List[StressCase]:
    return list(iter_stress_cases(count, seed=seed, anchors_path=anchors_path))


def business_validation_errors(case: StressCase) -> List[str]:
    errors = case.dichiarazione.valida()
    if case.dichiarazione.tot_prodotta == 0:
        errors.append("Produzione zero: caso limite da bloccare.")
    if case.hardware.accumulo_presente and case.dichiarazione.tot_prodotta == 0:
        errors.append("Accumulo presente senza produzione: dati incoerenti.")
    return errors


def _tipo_stats(report: StressReport, tipo: str) -> dict[str, int]:
    if tipo not in report.by_tipo_edificio_pa:
        report.by_tipo_edificio_pa[tipo] = {"generated": 0, "passed": 0, "failed": 0, "blocked_attesi": 0}
    return report.by_tipo_edificio_pa[tipo]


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


def _case_payload(case: StressCase) -> dict:
    return {
        "key": case.key,
        "fonte": case.fonte,
        "periodo": case.periodo,
        "anno_imposta": case.anno_imposta,
        "regime_fiscale": case.regime_fiscale,
        "hardware": asdict(case.hardware),
        "titolare": asdict(case.dichiarazione.titolare) if case.dichiarazione and case.dichiarazione.titolare else None,
        "impianto": asdict(case.dichiarazione.impianto) if case.dichiarazione and case.dichiarazione.impianto else None,
        "mesi": [
            asdict(mese) if hasattr(mese, "__dataclass_fields__") else repr(mese)
            for mese in (case.dichiarazione.mesi if case.dichiarazione else [])
        ] if isinstance(case.dichiarazione.mesi if case.dichiarazione else [], list) else repr(case.dichiarazione.mesi),
    }


def _run_safe_pipeline(case: StressCase, xml_dir: Path, annual_schema) -> tuple[str, str]:
    errors = business_validation_errors(case)
    if errors:
        return "blocked", "; ".join(errors[:6])

    diritto = 0 if case.regime_fiscale == REGIME_FISCALE_RINNOVABILI_USO_ESENTE else None
    quota_esente = case.dichiarazione.tot_autoconsumo if case.regime_fiscale == REGIME_FISCALE_RINNOVABILI_USO_ESENTE else None
    result = calcola(case.dichiarazione, quota_esente_kwh=quota_esente, diritto_licenza_eur=diritto)

    invariant_error = _check_invariants(case, result)
    if invariant_error:
        return "failed", invariant_error

    xml_error = _check_xml(case, result, xml_dir, annual_schema)
    if xml_error:
        return "failed", xml_error
    return "ok", ""


def _record_robustness_failure(
    report: RobustnessReport,
    key: str,
    reason: str,
    input_payload: Any,
    *,
    max_failures: int,
) -> None:
    report.failed += 1
    if len(report.failures) < max_failures:
        report.failures.append(
            RobustnessFailure(
                key=key,
                reason=reason,
                input_payload=input_payload,
                stacktrace=traceback.format_exc(),
            )
        )


def _mutate_adversarial_case(case: StressCase, index: int, rng: random.Random) -> None:
    d = case.dichiarazione
    mutation = index % 18
    if mutation == 0:
        d.impianto.potenza_kw = -abs(d.impianto.potenza_kw)
    elif mutation == 1:
        d.impianto.potenza_kw = "ottanta"
    elif mutation == 2:
        d.impianto.potenza_kw = 10**12
    elif mutation == 3:
        d.mesi = d.mesi[:-1]
    elif mutation == 4:
        d.mesi = [*d.mesi, d.mesi[-1]]
    elif mutation == 5:
        d.mesi[0].mese = rng.choice((0, 13, "luglio"))
    elif mutation == 6:
        d.mesi[0].prodotta_kwh = -100.0
    elif mutation == 7:
        d.mesi[0].immessa_kwh = "non-numero"
    elif mutation == 8:
        d.mesi[0].prodotta_kwh = None
    elif mutation == 9:
        d.mesi[0].immessa_kwh = d.mesi[0].prodotta_kwh + 10.0
    elif mutation == 10:
        d.titolare = None
    elif mutation == 11:
        d.impianto = None
    elif mutation == 12:
        d.impianto.data_attivazione = "31/02/2099"
    elif mutation == 13:
        d.titolare.ragione_sociale = "Comune 測試 🚧"
        d.impianto.ubicazione = "Localita' con unicode 測試"
    elif mutation == 14:
        d.mesi = "mesi-non-lista"
    elif mutation == 15:
        d.mesi[0] = {"mese": 1, "prodotta_kwh": 10, "immessa_kwh": 5}
    elif mutation == 16:
        d.mesi[0].prodotta_kwh = 10**18
    elif mutation == 17:
        d.titolare.codice_ditta = ""


def _adversarial_case(index: int, rng: random.Random) -> StressCase:
    case = _random_case(index + 50_000, rng)
    case.key = f"fuzz-{index:06d}"
    case.fonte = "fuzzer"
    _mutate_adversarial_case(case, index, rng)
    return case


def run_adversarial_fuzzer(
    count: int,
    seed: int = 20260801,
    *,
    xml_dir: Optional[Path] = None,
    max_failures: int = 50,
) -> RobustnessReport:
    start = time.perf_counter()
    rng = random.Random(seed)
    report = RobustnessReport(kind="fuzzer", seed=seed, requested_cases=count)
    annual_schema = load_energia_elettrica_schema()
    temp_context = tempfile.TemporaryDirectory(prefix="vivergia-fuzzer-xml-") if xml_dir is None else None
    target_dir = Path(temp_context.name) if temp_context is not None else xml_dir
    target_dir.mkdir(parents=True, exist_ok=True)

    broken_json_inputs = ("{", '{"anno": 2025,', "[1, 2,", '{"mese": "\\uD800"')
    try:
        for index in range(count):
            if index % 23 == 0:
                raw = broken_json_inputs[(index // 23) % len(broken_json_inputs)]
                try:
                    json.loads(raw)
                except Exception:
                    report.blocked += 1
                    continue
                _record_robustness_failure(report, f"fuzz-json-{index}", "JSON rotto non rifiutato", raw, max_failures=max_failures)
                continue

            case = _adversarial_case(index, rng)
            try:
                status, reason = _run_safe_pipeline(case, target_dir, annual_schema)
                if status == "blocked":
                    report.blocked += 1
                elif status == "ok":
                    report.ok += 1
                    report.valid_calculated += 1
                    if case.periodo == "ANNO":
                        report.annual_xml_validated += 1
                    else:
                        report.semestrale_xml_provvisorio += 1
                else:
                    _record_robustness_failure(report, case.key, reason, _case_payload(case), max_failures=max_failures)
            except Exception as exc:  # noqa: BLE001 - il fuzzer deve catturare ogni crash.
                _record_robustness_failure(report, case.key, str(exc), _case_payload(case), max_failures=max_failures)
    finally:
        if temp_context is not None:
            temp_context.cleanup()

    report.duration_seconds = round(time.perf_counter() - start, 3)
    return report


def run_property_tests(
    count: int,
    seed: int = 20260801,
    *,
    xml_dir: Optional[Path] = None,
    max_failures: int = 50,
) -> RobustnessReport:
    start = time.perf_counter()
    rng = random.Random(seed)
    report = RobustnessReport(kind="property", seed=seed, requested_cases=count)
    annual_schema = load_energia_elettrica_schema()
    temp_context = tempfile.TemporaryDirectory(prefix="vivergia-property-xml-") if xml_dir is None else None
    target_dir = Path(temp_context.name) if temp_context is not None else xml_dir
    target_dir.mkdir(parents=True, exist_ok=True)

    anchors = load_anchor_cases(ANCHORS_PATH, periodi=("ANNO", "SEM1"))
    try:
        for index in range(count):
            case = anchors[index] if index < len(anchors) else _random_case(index + 70_000, rng)
            case.key = f"property-{index:06d}-{case.key}"
            case.fonte = "property"
            try:
                status, reason = _run_safe_pipeline(case, target_dir, annual_schema)
                if status == "blocked":
                    report.blocked += 1
                elif status == "ok":
                    report.ok += 1
                    report.valid_calculated += 1
                    if case.periodo == "ANNO":
                        report.annual_xml_validated += 1
                    else:
                        report.semestrale_xml_provvisorio += 1
                else:
                    _record_robustness_failure(report, case.key, reason, _case_payload(case), max_failures=max_failures)
            except Exception as exc:  # noqa: BLE001 - property runner deve riportare stacktrace.
                _record_robustness_failure(report, case.key, str(exc), _case_payload(case), max_failures=max_failures)
    finally:
        if temp_context is not None:
            temp_context.cleanup()

    report.duration_seconds = round(time.perf_counter() - start, 3)
    return report


def run_stress_test(
    count: int,
    seed: int = 20260801,
    *,
    xml_dir: Optional[Path] = None,
    anchors_path: Path = ANCHORS_PATH,
    max_failures: int = 50,
) -> StressReport:
    start = time.perf_counter()
    anchors_loaded = len(load_anchor_cases(anchors_path))
    report = StressReport(
        seed=seed,
        requested_cases=count,
        generated_cases=0,
        anchors_loaded=anchors_loaded,
    )
    annual_schema = load_energia_elettrica_schema()

    temp_context = tempfile.TemporaryDirectory(prefix="vivergia-stress-xml-") if xml_dir is None else None
    target_dir = Path(temp_context.name) if temp_context is not None else xml_dir
    target_dir.mkdir(parents=True, exist_ok=True)

    try:
        for case in iter_stress_cases(count, seed=seed, anchors_path=anchors_path):
            report.generated_cases += 1
            tipo_stats = _tipo_stats(report, case.hardware.tipo_edificio_pa)
            tipo_stats["generated"] += 1
            try:
                errors = business_validation_errors(case)
                if case.expected_status == "BLOCCATA":
                    if errors:
                        report.blocked_attesi += 1
                        tipo_stats["blocked_attesi"] += 1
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
                tipo_stats["passed"] += 1
            except Exception as exc:  # noqa: BLE001 - il report deve catturare ogni crash.
                report.failed += 1
                tipo_stats["failed"] += 1
                if len(report.failures) < max_failures:
                    report.failures.append(
                        StressFailure(
                            key=case.key,
                            reason=str(exc),
                            tipo_edificio_pa=case.hardware.tipo_edificio_pa,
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
    parser.add_argument("--mode", choices=("stress", "fuzzer", "property"), default="stress")
    parser.add_argument("--cases", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=20260801)
    parser.add_argument("--xml-dir", type=Path, default=None)
    parser.add_argument("--anchors", type=Path, default=ANCHORS_PATH)
    parser.add_argument("--report", type=Path, default=None)
    args = parser.parse_args(argv)

    if args.mode == "fuzzer":
        report = run_adversarial_fuzzer(args.cases, seed=args.seed, xml_dir=args.xml_dir)
    elif args.mode == "property":
        report = run_property_tests(args.cases, seed=args.seed, xml_dir=args.xml_dir)
    else:
        report = run_stress_test(args.cases, seed=args.seed, xml_dir=args.xml_dir, anchors_path=args.anchors)
    payload = json.dumps(report.to_dict(), ensure_ascii=False, indent=2)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(payload + "\n", encoding="utf-8")
    print(payload)
    expected = report.generated_cases if isinstance(report, StressReport) else report.requested_cases
    return 0 if report.failed == 0 and report.ok_totale == expected else 1


if __name__ == "__main__":
    raise SystemExit(main())
