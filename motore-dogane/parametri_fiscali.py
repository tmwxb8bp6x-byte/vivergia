"""
Parametri fiscali Dogane.

PLACEHOLDER/DA VERIFICARE - confermare con doganalista prima del go-live.
Questo file e' l'unica fonte dei valori fiscali usati dal motore Dogane.
"""
from datetime import date
from decimal import Decimal

REGIME_FISCALE_RINNOVABILI_USO_ESENTE = "rinnovabili_uso_esente"
REGIME_FISCALE_ASSOGGETTATO = "assoggettato"
REGIMI_FISCALI = (
    REGIME_FISCALE_RINNOVABILI_USO_ESENTE,
    REGIME_FISCALE_ASSOGGETTATO,
)
REGIME_FISCALE_DEFAULT_FV = REGIME_FISCALE_RINNOVABILI_USO_ESENTE

# Aliquota assoggettato non domestico: 0,0125 EUR/kWh = 12,50 EUR/MWh.
ALIQUOTA_ACCISA_EUR_MWH = Decimal("12.50")

# DA VERIFICARE: il documento ADM letto cita un canone/abbonamento annuale,
# non conferma questo importo come dovuto per le officine rinnovabili esenti.
DIRITTO_LICENZA_ANNUO_EUR = Decimal("23.24")
DIRITTO_LICENZA_STATO = "DA VERIFICARE col doganalista - eventuale obbligo separato, non nella liquidazione"

ESENZIONE_AUTOCONSUMO_KWH = Decimal("0.0")
ESENZIONE_DOMESTICA_RESIDENZA_KWH_MESE = Decimal("150.0")

PARAMETRI_FISCALI_PLACEHOLDER = True
NOTA_PARAMETRI_FISCALI = (
    "Regime FV rinnovabile uso proprio esente applicato da riferimento ADM "
    "locale. Aliquota assoggettato parametrica; diritto licenza 23,24 EUR "
    "DA VERIFICARE col doganalista."
)

# Scadenze dichiarazioni EE. Fonte locale scaricata da ADM:
# backend/riferimenti-adm/semestrale_2026_istruzioni_officine.pdf
# backend/riferimenti-adm/chiarimenti_semestrale_2026_20.pdf
SCADENZA_ANNUALE_MESE = 3
SCADENZA_ANNUALE_GIORNO = 31
SCADENZA_SEM1_MESE = 9
SCADENZA_SEM1_GIORNO = 30
SCADENZA_SEM2_MESE = 3
SCADENZA_SEM2_GIORNO = 31
ULTIMO_ANNO_REGIME_ANNUALE = 2025
PRIMO_ANNO_REGIME_SEMESTRALE = 2026
FONTE_SCADENZE_DICHIARAZIONE = (
    "ADM semestrale 2026: istruzioni officine + chiarimenti circolare 20/2026. "
    "SEM1 entro fine settembre dell'anno corrente; SEM2 entro fine marzo "
    "dell'anno successivo; annuale entro 31 marzo dell'anno successivo."
)


def scadenza_dichiarazione(anno_imposta: int, periodo: str) -> date:
    """Restituisce la data di scadenza effettiva per il periodo dichiarativo."""
    if periodo == "ANNO":
        return date(anno_imposta + 1, SCADENZA_ANNUALE_MESE, SCADENZA_ANNUALE_GIORNO)
    if periodo == "SEM1":
        return date(anno_imposta, SCADENZA_SEM1_MESE, SCADENZA_SEM1_GIORNO)
    if periodo == "SEM2":
        return date(anno_imposta + 1, SCADENZA_SEM2_MESE, SCADENZA_SEM2_GIORNO)
    raise ValueError(f"Periodo non valido: {periodo}")


def scadenza_dichiarazione_label(anno_imposta: int, periodo: str) -> str:
    scadenza = scadenza_dichiarazione(anno_imposta, periodo)
    return scadenza.strftime("%d/%m/%Y")


def periodo_previsto_da_regime(anno_imposta: int, periodo: str) -> bool:
    if anno_imposta <= ULTIMO_ANNO_REGIME_ANNUALE:
        return periodo == "ANNO"
    if anno_imposta >= PRIMO_ANNO_REGIME_SEMESTRALE:
        return periodo in {"SEM1", "SEM2"}
    return False
