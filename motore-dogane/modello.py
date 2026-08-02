"""
Vivergia — Motore Dogane · MODELLO DATI
Dichiarazione annuale di consumo di energia elettrica (officina elettrica FV).

Questi sono i dati che il motore raccoglie in onboarding (v. anatomia Blocco 1).
Molti campi sono importabili da GSE/DSO/contatori, non a mano.
"""
from dataclasses import dataclass, field
from datetime import datetime
import math
from typing import List, Optional

from parametri_fiscali import (
    REGIME_FISCALE_ASSOGGETTATO,
    REGIME_FISCALE_DEFAULT_FV,
    REGIME_FISCALE_RINNOVABILI_USO_ESENTE,
    REGIMI_FISCALI,
)
from parametri_tecnici import SOGLIA_OFFICINA_KW

MESI = ["Gennaio", "Febbraio", "Marzo", "Aprile", "Maggio", "Giugno",
        "Luglio", "Agosto", "Settembre", "Ottobre", "Novembre", "Dicembre"]
PERIODI = {"ANNO": tuple(range(1, 13)), "SEM1": tuple(range(1, 7)), "SEM2": tuple(range(7, 13))}
MAX_POTENZA_KW_TECNICA = 1_000_000.0
MAX_KWH_TECNICO = 1_000_000_000_000.0


def _as_finite_float(value) -> Optional[float]:
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def regime_fiscale_default(fonte: str, potenza_kw: float) -> str:
    potenza = _as_finite_float(potenza_kw)
    if (fonte or "").upper() == "FV" and potenza is not None and potenza > SOGLIA_OFFICINA_KW:
        return REGIME_FISCALE_DEFAULT_FV
    return REGIME_FISCALE_ASSOGGETTATO


@dataclass
class Titolare:
    """Il soggetto obbligato = titolare della licenza di officina (il cliente)."""
    codice_ditta: str        # rilasciato dall'ADM con la licenza di officina
    ragione_sociale: str
    partita_iva: str
    codice_fiscale: str
    ufficio_adm: str         # ufficio Dogane competente (derivato dall'ubicazione)


@dataclass
class Impianto:
    potenza_kw: float
    pod: str
    ubicazione: str
    data_attivazione: str    # gg/mm/aaaa
    regime: str = "autoconsumo+cessione"   # oppure "cessione totale"
    fonte: str = "FV"
    regime_fiscale: Optional[str] = None

    @property
    def regime_fiscale_effettivo(self) -> str:
        return self.regime_fiscale or regime_fiscale_default(self.fonte, self.potenza_kw)


@dataclass
class Contatore:
    matricola: str
    tipo: str                # "produzione" | "scambio"


@dataclass
class MeseEnergia:
    """Dettaglio mensile: prodotta e immessa (ceduta) in rete."""
    mese: int                # 1..12
    prodotta_kwh: float
    immessa_kwh: float

    @property
    def autoconsumo_kwh(self) -> float:
        # Autoconsumo = prodotta - immessa in rete (mai negativo)
        prodotta = _as_finite_float(self.prodotta_kwh)
        immessa = _as_finite_float(self.immessa_kwh)
        if prodotta is None or immessa is None:
            return 0.0
        return max(0.0, prodotta - immessa)

    @property
    def nome_mese(self) -> str:
        if isinstance(self.mese, int) and not isinstance(self.mese, bool) and 1 <= self.mese <= 12:
            return MESI[self.mese - 1]
        return f"Mese {self.mese}"


@dataclass
class Dichiarazione:
    anno: int
    titolare: Titolare
    impianto: Impianto
    contatori: List[Contatore] = field(default_factory=list)
    mesi: List[MeseEnergia] = field(default_factory=list)
    periodo: str = "ANNO"
    acconti_versati_eur: float = 0.0
    regime_fiscale: Optional[str] = None

    @property
    def regime_fiscale_effettivo(self) -> str:
        if self.regime_fiscale:
            return self.regime_fiscale
        return self.impianto.regime_fiscale_effettivo if self.impianto else ""

    @property
    def tot_prodotta(self) -> float:
        return sum(_as_finite_float(getattr(m, "prodotta_kwh", None)) or 0.0 for m in (self.mesi or []))

    @property
    def tot_immessa(self) -> float:
        return sum(_as_finite_float(getattr(m, "immessa_kwh", None)) or 0.0 for m in (self.mesi or []))

    @property
    def tot_autoconsumo(self) -> float:
        return sum(getattr(m, "autoconsumo_kwh", 0.0) for m in (self.mesi or []))

    def valida(self) -> List[str]:
        """Controlli minimi. Ritorna la lista di errori (vuota = ok)."""
        errori = []
        if self.periodo not in PERIODI:
            errori.append(f"Periodo non valido: {self.periodo}.")
            return errori
        if self.titolare is None:
            errori.append("Titolare mancante.")
        else:
            for attr in ("codice_ditta", "ragione_sociale", "partita_iva", "codice_fiscale", "ufficio_adm"):
                if not getattr(self.titolare, attr, None):
                    errori.append(f"Titolare: campo obbligatorio mancante {attr}.")
        if self.impianto is None:
            errori.append("Impianto mancante.")
            return errori
        for attr in ("pod", "ubicazione", "data_attivazione"):
            if not getattr(self.impianto, attr, None):
                errori.append(f"Impianto: campo obbligatorio mancante {attr}.")
        data_attivazione = getattr(self.impianto, "data_attivazione", "")
        try:
            datetime.strptime(str(data_attivazione), "%d/%m/%Y")
        except ValueError:
            errori.append(f"Data attivazione non valida: {data_attivazione}.")
        potenza = _as_finite_float(getattr(self.impianto, "potenza_kw", None))
        if potenza is None:
            errori.append("Potenza impianto non numerica o non finita.")
        elif potenza < 0:
            errori.append("Potenza impianto negativa.")
        elif potenza > MAX_POTENZA_KW_TECNICA:
            errori.append("Potenza impianto oltre limite tecnico di validazione.")
        if self.regime_fiscale_effettivo not in REGIMI_FISCALI:
            errori.append(f"Regime fiscale non valido: {self.regime_fiscale_effettivo}.")
        if getattr(self.impianto, "regime", None) == "cessione totale" and self.tot_autoconsumo > 0:
            errori.append("Regime 'cessione totale' ma risulta autoconsumo > 0: incoerenza.")
        mesi_attesi = PERIODI[self.periodo]
        if not isinstance(self.mesi, list):
            errori.append("Letture mensili non in formato lista.")
            return errori
        mesi_presenti = sorted(
            m.mese for m in self.mesi
            if isinstance(getattr(m, "mese", None), int) and not isinstance(getattr(m, "mese", None), bool)
        )
        if mesi_presenti != list(mesi_attesi):
            attesi = f"{mesi_attesi[0]}-{mesi_attesi[-1]}"
            errori.append(f"Periodo {self.periodo}: attesi mesi {attesi}, trovati {mesi_presenti}.")
        for m in self.mesi:
            mese = getattr(m, "mese", None)
            prodotta = _as_finite_float(getattr(m, "prodotta_kwh", None))
            immessa = _as_finite_float(getattr(m, "immessa_kwh", None))
            if not isinstance(mese, int) or isinstance(mese, bool) or not 1 <= mese <= 12:
                errori.append(f"Mese non valido: {mese}.")
            if prodotta is None:
                errori.append(f"{getattr(m, 'nome_mese', f'Mese {mese}')}: prodotta non numerica o non finita.")
            elif prodotta < 0:
                errori.append(f"{getattr(m, 'nome_mese', f'Mese {mese}')}: prodotta negativa.")
            elif prodotta > MAX_KWH_TECNICO:
                errori.append(f"{getattr(m, 'nome_mese', f'Mese {mese}')}: prodotta oltre limite tecnico di validazione.")
            if immessa is None:
                errori.append(f"{getattr(m, 'nome_mese', f'Mese {mese}')}: immessa non numerica o non finita.")
            elif immessa < 0:
                errori.append(f"{getattr(m, 'nome_mese', f'Mese {mese}')}: immessa negativa.")
            elif immessa > MAX_KWH_TECNICO:
                errori.append(f"{getattr(m, 'nome_mese', f'Mese {mese}')}: immessa oltre limite tecnico di validazione.")
            if prodotta is not None and immessa is not None and immessa > prodotta:
                errori.append(f"{getattr(m, 'nome_mese', f'Mese {mese}')}: immessa ({immessa}) > prodotta ({prodotta}).")
        return errori
