"""
Vivergia — Motore Dogane · MODELLO DATI
Dichiarazione annuale di consumo di energia elettrica (officina elettrica FV).

Questi sono i dati che il motore raccoglie in onboarding (v. anatomia Blocco 1).
Molti campi sono importabili da GSE/DSO/contatori, non a mano.
"""
from dataclasses import dataclass, field
from typing import List, Optional

from parametri_fiscali import (
    REGIME_FISCALE_ASSOGGETTATO,
    REGIME_FISCALE_DEFAULT_FV,
    REGIME_FISCALE_RINNOVABILI_USO_ESENTE,
    REGIMI_FISCALI,
)

MESI = ["Gennaio", "Febbraio", "Marzo", "Aprile", "Maggio", "Giugno",
        "Luglio", "Agosto", "Settembre", "Ottobre", "Novembre", "Dicembre"]
PERIODI = {"ANNO": tuple(range(1, 13)), "SEM1": tuple(range(1, 7)), "SEM2": tuple(range(7, 13))}


def regime_fiscale_default(fonte: str, potenza_kw: float) -> str:
    if (fonte or "").upper() == "FV" and potenza_kw > 20:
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
        return max(0.0, self.prodotta_kwh - self.immessa_kwh)

    @property
    def nome_mese(self) -> str:
        return MESI[self.mese - 1]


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
        return self.regime_fiscale or self.impianto.regime_fiscale_effettivo

    @property
    def tot_prodotta(self) -> float:
        return sum(m.prodotta_kwh for m in self.mesi)

    @property
    def tot_immessa(self) -> float:
        return sum(m.immessa_kwh for m in self.mesi)

    @property
    def tot_autoconsumo(self) -> float:
        return sum(m.autoconsumo_kwh for m in self.mesi)

    def valida(self) -> List[str]:
        """Controlli minimi. Ritorna la lista di errori (vuota = ok)."""
        errori = []
        if self.periodo not in PERIODI:
            errori.append(f"Periodo non valido: {self.periodo}.")
            return errori
        if self.regime_fiscale_effettivo not in REGIMI_FISCALI:
            errori.append(f"Regime fiscale non valido: {self.regime_fiscale_effettivo}.")
        if self.impianto.regime == "cessione totale" and self.tot_autoconsumo > 0:
            errori.append("Regime 'cessione totale' ma risulta autoconsumo > 0: incoerenza.")
        mesi_attesi = PERIODI[self.periodo]
        mesi_presenti = sorted(m.mese for m in self.mesi)
        if mesi_presenti != list(mesi_attesi):
            attesi = f"{mesi_attesi[0]}-{mesi_attesi[-1]}"
            errori.append(f"Periodo {self.periodo}: attesi mesi {attesi}, trovati {mesi_presenti}.")
        for m in self.mesi:
            if not 1 <= m.mese <= 12:
                errori.append(f"Mese non valido: {m.mese}.")
            elif m.immessa_kwh > m.prodotta_kwh:
                errori.append(f"{m.nome_mese}: immessa ({m.immessa_kwh}) > prodotta ({m.prodotta_kwh}).")
        return errori
