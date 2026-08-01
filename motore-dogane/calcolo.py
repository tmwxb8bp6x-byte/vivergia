"""
Vivergia — Motore Dogane · CALCOLO
Autoconsumo, accisa e mappatura sui quadri della dichiarazione (A..Q).

ATTENZIONE (da confermare col doganalista):
  - l'aliquota accisa e soprattutto il REGIME DI ESENZIONE dell'autoconsumo da
    fonte rinnovabile vanno confermati per l'anno d'imposta. Qui sono PARAMETRI,
    con valori placeholder, così la pipeline è corretta e si aggancia il dato
    reale senza toccare l'architettura.
"""
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, Optional, Union
from modello import Dichiarazione, MESI
from parametri_fiscali import (
    ALIQUOTA_ACCISA_EUR_MWH,
    DIRITTO_LICENZA_ANNUO_EUR,
    DIRITTO_LICENZA_STATO,
    ESENZIONE_AUTOCONSUMO_KWH,
    PARAMETRI_FISCALI_PLACEHOLDER,
    NOTA_PARAMETRI_FISCALI,
    REGIME_FISCALE_ASSOGGETTATO,
    REGIME_FISCALE_RINNOVABILI_USO_ESENTE,
)


CENT = Decimal("0.01")
KWH = Decimal("0.01")


def _dec(value) -> Decimal:
    return value if isinstance(value, Decimal) else Decimal(str(value))


def _round_money(value: Decimal) -> float:
    return float(value.quantize(CENT, rounding=ROUND_HALF_UP))


def _round_kwh(value: Decimal) -> float:
    return float(value.quantize(KWH, rounding=ROUND_HALF_UP))


@dataclass
class RisultatoCalcolo:
    anno: int
    periodo: str
    tot_prodotta_kwh: float
    tot_immessa_kwh: float
    tot_autoconsumo_kwh: float
    quota_assoggettata_kwh: float
    aliquota_eur_mwh: float
    accisa_dovuta_eur: float
    diritto_licenza_eur: float
    diritto_licenza_in_liquidazione: bool
    acconti_versati_eur: float
    saldo_eur: float
    regime_fiscale: str
    diritto_licenza_stato: str
    parametri_placeholder: bool = True
    nota_parametri: str = ""
    quadri: Dict[str, dict] = field(default_factory=dict)

    @property
    def a_debito(self) -> bool:
        return self.saldo_eur > 0


def calcola(d: Dichiarazione,
            aliquota_eur_mwh: Optional[Union[float, Decimal]] = None,
            quota_esente_kwh: Optional[Union[float, Decimal]] = None,
            diritto_licenza_eur: Optional[Union[float, Decimal]] = None) -> RisultatoCalcolo:
    """
    Calcola la dichiarazione.
    quota_esente_kwh: quota di autoconsumo esente (regime FV da doganalista).
    """
    aliquota = _dec(aliquota_eur_mwh if aliquota_eur_mwh is not None else ALIQUOTA_ACCISA_EUR_MWH)
    regime_fiscale = d.regime_fiscale_effettivo
    acconti = _dec(d.acconti_versati_eur)
    autoconsumo = _dec(d.tot_autoconsumo)

    if regime_fiscale == REGIME_FISCALE_RINNOVABILI_USO_ESENTE:
        quota_esente = autoconsumo
        diritto = Decimal("0.00") if diritto_licenza_eur is None else _dec(diritto_licenza_eur)
    else:
        quota_esente = _dec(quota_esente_kwh if quota_esente_kwh is not None else ESENZIONE_AUTOCONSUMO_KWH)
        diritto_default = DIRITTO_LICENZA_ANNUO_EUR if d.periodo == "ANNO" else Decimal("0.00")
        diritto = _dec(diritto_licenza_eur if diritto_licenza_eur is not None else diritto_default)

    assoggettata = max(Decimal("0.0"), autoconsumo - quota_esente)
    accisa = assoggettata / Decimal("1000.0") * aliquota   # €/MWh -> €
    saldo = accisa - acconti

    # Mappatura sui quadri della dichiarazione EE (struttura documentata A..Q)
    quadri = {
        "A_produzione": {m.nome_mese: m.prodotta_kwh for m in d.mesi},
        "G_energia_ceduta_rete": {m.nome_mese: m.immessa_kwh for m in d.mesi},
    }
    if regime_fiscale == REGIME_FISCALE_ASSOGGETTATO:
        quadri["M_consumi_assoggettati_accisa"] = {m.nome_mese: m.autoconsumo_kwh for m in d.mesi}
        quadri["P_liquidazione_accisa"] = {
            "autoconsumo_totale_kwh": _round_kwh(autoconsumo),
            "quota_esente_kwh": _round_kwh(quota_esente),
            "quota_assoggettata_kwh": _round_kwh(assoggettata),
            "aliquota_eur_mwh": _round_money(aliquota),
            "accisa_dovuta_eur": _round_money(accisa),
            "acconti_versati_eur": _round_money(acconti),
            "saldo_eur": _round_money(saldo),
            "a_debito": saldo > 0,
        }
        quadri["Q_riepilogo"] = {
            "prodotta_kwh": round(d.tot_prodotta, 2),
            "immessa_kwh": round(d.tot_immessa, 2),
            "autoconsumo_kwh": _round_kwh(autoconsumo),
        }

    return RisultatoCalcolo(
        anno=d.anno,
        periodo=d.periodo,
        tot_prodotta_kwh=_round_kwh(_dec(d.tot_prodotta)),
        tot_immessa_kwh=_round_kwh(_dec(d.tot_immessa)),
        tot_autoconsumo_kwh=_round_kwh(autoconsumo),
        quota_assoggettata_kwh=_round_kwh(assoggettata),
        aliquota_eur_mwh=_round_money(aliquota),
        accisa_dovuta_eur=_round_money(accisa),
        diritto_licenza_eur=_round_money(diritto),
        diritto_licenza_in_liquidazione=False,
        acconti_versati_eur=_round_money(acconti),
        saldo_eur=_round_money(saldo),
        regime_fiscale=regime_fiscale,
        diritto_licenza_stato=DIRITTO_LICENZA_STATO,
        parametri_placeholder=PARAMETRI_FISCALI_PLACEHOLDER,
        nota_parametri=NOTA_PARAMETRI_FISCALI,
        quadri=quadri,
    )
