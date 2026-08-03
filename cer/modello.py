"""Modello di dominio CER, senza dipendenze da database o connettori esterni."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date
from typing import Any, Literal

PODRole = Literal["produttore", "consumatore", "prosumer"]
ConfigType = Literal["CER", "AUC", "AID"]
SplitRule = Literal["pro_rata", "equal", "custom"]


@dataclass
class CERSubject:
    id: str
    denominazione: str
    forma_giuridica: str
    referente: str
    cf_piva: str | None = None
    sede: str | None = None
    statuto_ok: bool | None = None
    mandato_gse: bool | None = None
    comune: str | None = None
    regione: str | None = None


@dataclass
class CERPOD:
    id: str
    membro_id: str
    codice_pod: str | None
    ruolo: PODRole
    indirizzo: str | None = None
    lat: float | None = None
    lon: float | None = None
    cabina_primaria: str | None = None
    tensione: Literal["BT", "MT"] | None = None


@dataclass
class CERMember:
    id: str
    denominazione: str
    pod_ids: list[str] = field(default_factory=list)
    quota_riparto: float | None = None
    dsu: bool | None = None


@dataclass
class CERPlant:
    id: str
    pod_id: str
    potenza_kw: float
    data_esercizio: date | None
    esistente: bool = False
    incentivato: bool = False
    gaudi: str | None = None
    censimp: str | None = None
    unifilare_ref: str | None = None
    tecnologia: str = "fotovoltaico"
    regione: str | None = None


@dataclass
class CERConfig:
    id: str
    tipo: ConfigType
    soggetto: CERSubject
    membri: list[CERMember]
    pod: list[CERPOD]
    impianti: list[CERPlant]
    regola_riparto: SplitRule = "pro_rata"
    popolazione_comune: int | None = None
    cabina_primaria_codice: str | None = None
    quota_custom: dict[str, float] = field(default_factory=dict)
    versione_regole: str = "CER-M6-2026-08"

    @property
    def potenza_totale_kw(self) -> float:
        return sum(p.potenza_kw for p in self.impianti)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
