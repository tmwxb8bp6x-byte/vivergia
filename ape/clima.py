"""Profilo climatico per comune.

Il registro locale contiene solo profili dimostrativi. I valori climatici sono
marcati VER da fonte secondaria e devono essere sostituiti/controllati sul
dataset DPR 412 + UNI 10349 prima di un APE firmato.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
import unicodedata

from .coefficienti import record


@dataclass(frozen=True)
class ClimateProfile:
    comune: str
    provincia: str
    zona_climatica: str
    gradi_giorno: int
    temperature_medie_c: tuple[float, ...]
    irraggiamento_annuo_kwh_m2: float
    fonte: str = "DPR 412/1993 + UNI 10349; valori locali provvisori da fonte secondaria"
    stato: str = "VER"
    media_annua_c: float | None = None
    gradiente_d: str | None = None

    def as_dict(self) -> dict[str, object]:
        return asdict(self)


_GENOVA = ClimateProfile("Genova", "GE", "D", 1435, (8.5, 9.0, 11.0, 13.5, 17.0, 21.0, 24.0, 24.0, 21.0, 17.0, 12.5, 9.5), 1350.0)
_MILANO = ClimateProfile("Milano", "MI", "E", 2404, (1.5, 4.0, 8.0, 12.5, 17.0, 21.0, 24.0, 23.5, 19.5, 13.5, 7.0, 2.5), 1250.0)
_ROMA = ClimateProfile("Roma", "RM", "D", 1415, (8.0, 9.0, 11.5, 14.5, 18.0, 22.0, 25.0, 25.0, 21.5, 17.0, 12.0, 9.0), 1500.0)

_COMUNE_PROVINCIA = {"genova": "GE", "milano": "MI", "roma": "RM"}


def _key(value: str) -> str:
    return "".join(ch for ch in unicodedata.normalize("NFKD", value.lower()) if not unicodedata.combining(ch)).strip()


def lookup_climate(comune: str, *, registry: dict[str, ClimateProfile] | None = None) -> ClimateProfile:
    profiles = registry or {_key(item.comune): item for item in (_GENOVA, _MILANO, _ROMA)}
    normalized = _key(comune)
    if normalized in profiles:
        fallback = profiles[normalized]
    else:
        return ClimateProfile(
            comune=comune,
            provincia="VER",
            zona_climatica="VER",
            gradi_giorno=0,
            temperature_medie_c=tuple(0.0 for _ in range(12)),
            irraggiamento_annuo_kwh_m2=0.0,
            fonte="Dataset UNI 10349-1 non disponibile per il comune richiesto",
            stato="VER_FALLBACK_COMUNE_NON_MAPPATO",
        )

    province = _COMUNE_PROVINCIA.get(normalized, fallback.provincia)
    official, source = record("clima_uni10349-1_temperature.json", province)
    if not official:
        return fallback
    temperatures = tuple(float(value) for value in official["T_mensili_C"])
    if len(temperatures) != 12:
        return ClimateProfile(**{**fallback.as_dict(), "stato": "VER_FALLBACK_TEMPERATURE_M6_NON_VALIDE"})
    manifest = source.get("manifest", {})
    return ClimateProfile(
        comune=fallback.comune,
        provincia=province,
        zona_climatica=fallback.zona_climatica,
        gradi_giorno=fallback.gradi_giorno,
        temperature_medie_c=temperatures,
        irraggiamento_annuo_kwh_m2=fallback.irraggiamento_annuo_kwh_m2,
        fonte=manifest.get("fonte", "UNI 10349-1:2016"),
        stato="OK_M6" if source.get("stato") == "OK_M6_SEED_DA_COMPLETARE" else source.get("stato", "VER"),
        media_annua_c=official.get("media_annua_C"),
        gradiente_d=official.get("gradiente_d"),
    )
