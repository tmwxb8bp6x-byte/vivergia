"""Profilo climatico per comune con dataset M6 UNI 10349 e fallback VER."""
from __future__ import annotations

from dataclasses import dataclass, asdict
import unicodedata

from .coefficienti import record


STAGIONE_IRRAGGIAMENTO_FRAZIONI = {
    "A": {12: 1, 1: 1, 2: 1, 3: 0.484},
    "B": {12: 1, 1: 1, 2: 1, 3: 1},
    "C": {11: 0.533, 12: 1, 1: 1, 2: 1, 3: 1},
    "D": {11: 1, 12: 1, 1: 1, 2: 1, 3: 1, 4: 0.5},
    "E": {10: 0.548, 11: 1, 12: 1, 1: 1, 2: 1, 3: 1, 4: 0.5},
    "F": {month: 1 for month in range(1, 13)},
}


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

_COMUNE_PROVINCIA = {
    "genova": "GE",
    "milano": "MI",
    "roma": "RM",
    "tivoli": "RM",
    "san salvo": "CH",
    "sanluri": "VS",
}


def _key(value: str) -> str:
    return "".join(ch for ch in unicodedata.normalize("NFKD", value.lower()) if not unicodedata.combining(ch)).strip()


def lookup_climate(comune: str, *, registry: dict[str, ClimateProfile] | None = None) -> ClimateProfile:
    profiles = registry or {_key(item.comune): item for item in (_GENOVA, _MILANO, _ROMA)}
    normalized = _key(comune)
    if normalized in profiles:
        fallback = profiles[normalized]
    elif normalized in _COMUNE_PROVINCIA:
        # Per il comune non capoluogo il record termico arriva dalla provincia;
        # zona/GG restano da completare dal dato legale della pratica.
        fallback = ClimateProfile(comune, _COMUNE_PROVINCIA[normalized], "VER", 0, tuple(0.0 for _ in range(12)), 0.0)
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


def seasonal_irradiation(comune: str, orientamento: str, *, climate: ClimateProfile | dict[str, object] | None = None) -> dict[str, object]:
    """Somma l'irradiamento M6 App.C sui mesi della stagione DPR 412."""
    orientation = str(orientamento or "").upper()
    if orientation not in {"N", "E", "S", "O"}:
        return {"irraggiamento_kwh_m2": None, "stato": "VER_FALLBACK_ORIENTAMENTO_MANCANTE", "orientamento": orientation}
    profile = climate or lookup_climate(comune)
    climate_data = profile.as_dict() if hasattr(profile, "as_dict") else profile
    province = str(climate_data.get("provincia", "VER"))
    zone = str(climate_data.get("zona_climatica", "VER")).upper()
    fractions = STAGIONE_IRRAGGIAMENTO_FRAZIONI.get(zone)
    values, source = record("irraggiamento_uni10349-1.json", province)
    if not isinstance(values, dict) or orientation not in values or not fractions:
        return {
            "irraggiamento_kwh_m2": None,
            "stato": "VER_FALLBACK_IRRAGGIAMENTO_M6_MANCANTE",
            "comune": comune,
            "provincia": province,
            "orientamento": orientation,
            "zona_climatica": zone,
            "provenienza": source,
        }
    monthly = values[orientation]
    if not isinstance(monthly, list) or len(monthly) != 12:
        return {
            "irraggiamento_kwh_m2": None,
            "stato": "VER_FALLBACK_IRRAGGIAMENTO_M6_NON_VALIDO",
            "comune": comune,
            "provincia": province,
            "orientamento": orientation,
            "zona_climatica": zone,
            "provenienza": source,
        }
    total = sum(float(monthly[month - 1]) * fraction for month, fraction in fractions.items())
    return {
        "irraggiamento_kwh_m2": round(total, 3),
        "stato": source.get("stato", "VER"),
        "comune": comune,
        "provincia": province,
        "orientamento": orientation,
        "zona_climatica": zone,
        "mesi_frazioni": fractions,
        "provenienza": source,
    }
