"""
Parametri fiscali Dogane.

PLACEHOLDER/DA VERIFICARE - confermare con doganalista prima del go-live.
Questo file e' l'unica fonte dei valori fiscali usati dal motore Dogane.
"""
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
DIRITTO_LICENZA_STATO = "DA_VERIFICARE"

ESENZIONE_AUTOCONSUMO_KWH = Decimal("0.0")
ESENZIONE_DOMESTICA_RESIDENZA_KWH_MESE = Decimal("150.0")

PARAMETRI_FISCALI_PLACEHOLDER = True
NOTA_PARAMETRI_FISCALI = (
    "Regime FV rinnovabile uso proprio esente applicato da riferimento ADM "
    "locale. Aliquota assoggettato parametrica; diritto licenza 23,24 EUR "
    "DA VERIFICARE col doganalista."
)
