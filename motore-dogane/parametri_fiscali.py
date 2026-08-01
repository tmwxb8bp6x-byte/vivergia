"""
Parametri fiscali Dogane.

PLACEHOLDER - confermare con doganalista prima del go-live.
Questo file e' l'unica fonte dei valori fiscali usati dal motore Dogane.
"""
from decimal import Decimal

ALIQUOTA_ACCISA_EUR_MWH = Decimal("12.50")
DIRITTO_LICENZA_ANNUO_EUR = Decimal("23.24")
ESENZIONE_AUTOCONSUMO_KWH = Decimal("0.0")

PARAMETRI_FISCALI_PLACEHOLDER = True
NOTA_PARAMETRI_FISCALI = (
    "Parametri fiscali provvisori: aliquota, diritto licenza ed eventuale "
    "esenzione autoconsumo FV devono essere confermati dal doganalista."
)
