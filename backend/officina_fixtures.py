from dataclasses import asdict, dataclass
from typing import Dict, List, Optional, Sequence

from .config import MOTORE_DOGANE_DIR

import sys

if str(MOTORE_DOGANE_DIR) not in sys.path:
    sys.path.insert(0, str(MOTORE_DOGANE_DIR))

from parametri_fiscali import REGIME_FISCALE_RINNOVABILI_USO_ESENTE  # noqa: E402
from parametri_tecnici import SOGLIA_OFFICINA_KW  # noqa: E402


DA_COMPLETARE = "DA COMPLETARE"

# Profilo sintetico FV Italia nord/centro: somma = 1.0.
# Serve solo come fallback tecnico finche' non arrivano letture reali.
FV_MONTHLY_PROFILE = (
    0.035,
    0.050,
    0.075,
    0.095,
    0.115,
    0.125,
    0.130,
    0.115,
    0.090,
    0.070,
    0.055,
    0.045,
)


@dataclass(frozen=True)
class ModuliFV:
    numero: int
    modello: str
    watt: int


@dataclass(frozen=True)
class InverterFV:
    numero: int
    modello: str


@dataclass(frozen=True)
class ConnessioneElettrica:
    tipo: str  # BT | MT
    tensione: str
    fase: str  # monofase | trifase


@dataclass(frozen=True)
class CabinaTrasformatore:
    presente: bool
    kva: Optional[float]


@dataclass(frozen=True)
class Accumulo:
    presente: bool
    kwh: Optional[float]


@dataclass(frozen=True)
class CampiNonPubblici:
    letture_mensili_reali: str = DA_COMPLETARE
    titolare_accise: str = DA_COMPLETARE
    codice_ditta_adm: str = DA_COMPLETARE
    licenza_officina: str = DA_COMPLETARE


@dataclass(frozen=True)
class OfficinaFVFixture:
    key: str
    fascia_kw: str
    ente_edificio: str
    ubicazione: str
    potenza_kwp_dc: float
    potenza_kw_ac: float
    moduli: ModuliFV
    inverter: InverterFV
    produzione_annua_kwh: float
    connessione: ConnessioneElettrica
    cabina_trasformatore: CabinaTrasformatore
    accumulo: Accumulo
    pod: str
    riferimento_quadri_unifilare: str
    campi_non_pubblici: CampiNonPubblici
    codice_ditta_placeholder_generazione: str
    titolare_placeholder_generazione: str
    autoconsumo_ratio_sintetico: float = 0.32

    def public_payload(self) -> Dict:
        data = asdict(self)
        data.pop("codice_ditta_placeholder_generazione")
        data.pop("titolare_placeholder_generazione")
        return data


OFFICINA_FV_FIXTURES: Sequence[OfficinaFVFixture] = (
    OfficinaFVFixture(
        key="demo-officina-20-50-bt",
        fascia_kw="20-50",
        ente_edificio="DEMO - Scuola comunale BT",
        ubicazione="Comune demo, provincia GE",
        potenza_kwp_dc=32.40,
        potenza_kw_ac=30.00,
        moduli=ModuliFV(numero=72, modello="Modulo FV demo 450 W", watt=450),
        inverter=InverterFV(numero=2, modello="Inverter trifase demo 15 kW"),
        produzione_annua_kwh=39000.0,
        connessione=ConnessioneElettrica(tipo="BT", tensione="400 V", fase="trifase"),
        cabina_trasformatore=CabinaTrasformatore(presente=False, kva=None),
        accumulo=Accumulo(presente=False, kwh=None),
        pod="IT001E00DEMOBT30",
        riferimento_quadri_unifilare="schema_unifilare_demo_bt_30kw.pdf",
        campi_non_pubblici=CampiNonPubblici(),
        codice_ditta_placeholder_generazione="GOE25010A",
        titolare_placeholder_generazione="SINTETICO DEMO - Scuola comunale BT",
    ),
    OfficinaFVFixture(
        key="demo-officina-50-100-bt",
        fascia_kw="50-100",
        ente_edificio="DEMO - Palestra pubblica BT",
        ubicazione="Comune demo, provincia SV",
        potenza_kwp_dc=86.40,
        potenza_kw_ac=80.00,
        moduli=ModuliFV(numero=192, modello="Modulo FV demo 450 W", watt=450),
        inverter=InverterFV(numero=4, modello="Inverter trifase demo 20 kW"),
        produzione_annua_kwh=103000.0,
        connessione=ConnessioneElettrica(tipo="BT", tensione="400 V", fase="trifase"),
        cabina_trasformatore=CabinaTrasformatore(presente=False, kva=None),
        accumulo=Accumulo(presente=True, kwh=60.0),
        pod="IT001E00DEMOBT80",
        riferimento_quadri_unifilare="schema_unifilare_demo_bt_80kw.pdf",
        campi_non_pubblici=CampiNonPubblici(),
        codice_ditta_placeholder_generazione="SVE80010B",
        titolare_placeholder_generazione="SINTETICO DEMO - Palestra pubblica BT",
        autoconsumo_ratio_sintetico=0.42,
    ),
    OfficinaFVFixture(
        key="demo-officina-100-200-mt",
        fascia_kw="100-200",
        ente_edificio="DEMO - Magazzino multiutility MT",
        ubicazione="Area tecnica demo, provincia TO",
        potenza_kwp_dc=162.00,
        potenza_kw_ac=150.00,
        moduli=ModuliFV(numero=360, modello="Modulo FV demo 450 W", watt=450),
        inverter=InverterFV(numero=3, modello="Inverter trifase demo 50 kW"),
        produzione_annua_kwh=195000.0,
        connessione=ConnessioneElettrica(tipo="MT", tensione="15 kV / 400 V", fase="trifase"),
        cabina_trasformatore=CabinaTrasformatore(presente=True, kva=250.0),
        accumulo=Accumulo(presente=False, kwh=None),
        pod="IT001E00DEMOMT150",
        riferimento_quadri_unifilare="schema_unifilare_demo_mt_150kw.pdf",
        campi_non_pubblici=CampiNonPubblici(),
        codice_ditta_placeholder_generazione="TOE15010C",
        titolare_placeholder_generazione="SINTETICO DEMO - Magazzino multiutility MT",
    ),
    OfficinaFVFixture(
        key="demo-officina-200-500-mt",
        fascia_kw="200-500",
        ente_edificio="DEMO - Depuratore consortile MT",
        ubicazione="Impianto idrico demo, provincia MI",
        potenza_kwp_dc=378.00,
        potenza_kw_ac=350.00,
        moduli=ModuliFV(numero=840, modello="Modulo FV demo 450 W", watt=450),
        inverter=InverterFV(numero=7, modello="Inverter trifase demo 50 kW"),
        produzione_annua_kwh=455000.0,
        connessione=ConnessioneElettrica(tipo="MT", tensione="15 kV / 400 V", fase="trifase"),
        cabina_trasformatore=CabinaTrasformatore(presente=True, kva=630.0),
        accumulo=Accumulo(presente=True, kwh=250.0),
        pod="IT001E00DEMOMT350",
        riferimento_quadri_unifilare="schema_unifilare_demo_mt_350kw.pdf",
        campi_non_pubblici=CampiNonPubblici(),
        codice_ditta_placeholder_generazione="MIE35010D",
        titolare_placeholder_generazione="SINTETICO DEMO - Depuratore consortile MT",
        autoconsumo_ratio_sintetico=0.48,
    ),
)


def synthetic_monthly_readings(
    produzione_annua_kwh: float,
    autoconsumo_ratio: float,
    months: Optional[Sequence[int]] = None,
) -> List[Dict[str, float]]:
    selected = set(months or range(1, 13))
    readings: List[Dict[str, float]] = []
    for index, share in enumerate(FV_MONTHLY_PROFILE, start=1):
        if index not in selected:
            continue
        prodotta = round(produzione_annua_kwh * share, 2)
        autoconsumo = round(prodotta * autoconsumo_ratio, 2)
        immessa = round(prodotta - autoconsumo, 2)
        readings.append({"mese": index, "prodotta_kwh": prodotta, "immessa_kwh": immessa})
    return readings


def months_for_period(periodo: str) -> List[int]:
    if periodo == "SEM1":
        return list(range(1, 7))
    if periodo == "SEM2":
        return list(range(7, 13))
    return list(range(1, 13))


def fixture_to_seed_case(fixture: OfficinaFVFixture, anno_imposta: int, periodo: str) -> Dict:
    months = months_for_period(periodo)
    return {
        "key": f"{fixture.key}-{anno_imposta}-{periodo.lower()}",
        "denominazione": fixture.titolare_placeholder_generazione,
        "cf_piva": "00000000000",
        "codice_ditta_adm": fixture.codice_ditta_placeholder_generazione,
        "sede": fixture.ubicazione,
        "referente": "Seed Vivergia",
        "email": f"{fixture.key}-{anno_imposta}-{periodo.lower()}@vivergia.local",
        "ufficio_adm": "ADM Seed",
        "pod": fixture.pod,
        "potenza_kw": fixture.potenza_kw_ac,
        "tipo": "FV",
        "ubicazione": fixture.ubicazione,
        "data_attivazione": f"01/01/{anno_imposta}",
        "officina_elettrica": fixture.potenza_kw_ac > SOGLIA_OFFICINA_KW,
        "regime": "autoconsumo+cessione",
        "regime_fiscale": REGIME_FISCALE_RINNOVABILI_USO_ESENTE,
        "anno_imposta": anno_imposta,
        "periodo": periodo,
        "acconti_versati_eur": 0.0,
        "letture": synthetic_monthly_readings(
            fixture.produzione_annua_kwh,
            fixture.autoconsumo_ratio_sintetico,
            months=months,
        ),
        "fixture_officina": fixture.public_payload(),
    }
