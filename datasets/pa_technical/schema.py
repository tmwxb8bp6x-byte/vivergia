from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class TenderRecord:
    ocid: str
    cig: str | None
    ente: str | None
    buyer_id: str | None
    oggetto: str | None
    importo_eur: float | None
    anno: int | None
    fonte_url: str
    cpv: list[str] = field(default_factory=list)
    source_file: str | None = None
    official_page_url: str | None = None
    attachment_status: str = "not_checked"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Inverter:
    marca: str | None = None
    modello: str | None = None
    kW: float | None = None
    n_mppt: int | None = None


@dataclass
class Protezioni:
    DG_In_A: float | None = None
    PI_DDI_norma: str | None = None
    diff_Idn_mA: list[float] = field(default_factory=list)
    SPD: bool | None = None


@dataclass
class ProjectRecord:
    id: str
    ente: str | None = None
    comune: str | None = None
    provincia: str | None = None
    anno: int | None = None
    fonte_url: str | None = None
    cig: str | None = None
    oggetto: str | None = None
    importo_eur: float | None = None
    potenza_kWp: float | None = None
    n_moduli: int | None = None
    wp_modulo: float | None = None
    marca_modulo: str | None = None
    inverter: Inverter = field(default_factory=Inverter)
    n_inverter: int | None = None
    n_stringhe: int | None = None
    moduli_per_stringa: list[int] = field(default_factory=list)
    tensione: str | None = None
    fasi: str | None = None
    accumulo_kWh: float | None = None
    protezioni: Protezioni = field(default_factory=Protezioni)
    cavo_sezione_mmq: list[float] = field(default_factory=list)
    cadute_v_pct: list[float] = field(default_factory=list)
    norme: list[str] = field(default_factory=list)
    decreti_legislativi: list[str] = field(default_factory=list)
    elaborati: list[str] = field(default_factory=list)
    doc_paths: list[str] = field(default_factory=list)
    attachment_urls: list[str] = field(default_factory=list)
    discovery_status: str = "not_checked"
    missing_fields: list[str] = field(default_factory=list)
    extraction_confidence: dict[str, str] = field(default_factory=dict)
    privacy_note: str = "Public procurement metadata only; no personal data collected."

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
