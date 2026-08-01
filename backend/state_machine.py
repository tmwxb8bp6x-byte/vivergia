from typing import Dict, FrozenSet


BOZZA = "BOZZA"
CALCOLATA = "CALCOLATA"
IN_REVISIONE_CLIENTE = "IN_REVISIONE_CLIENTE"
CONFERMATA = "CONFERMATA"
INVIATA = "INVIATA"
RICEVUTA_OK = "RICEVUTA_OK"
RICEVUTA_SCARTO = "RICEVUTA_SCARTO"
BLOCCATA = "BLOCCATA"
ANNULLATA = "ANNULLATA"

STATI_DICHIARAZIONE: FrozenSet[str] = frozenset(
    {
        BOZZA,
        CALCOLATA,
        IN_REVISIONE_CLIENTE,
        CONFERMATA,
        INVIATA,
        RICEVUTA_OK,
        RICEVUTA_SCARTO,
        BLOCCATA,
        ANNULLATA,
    }
)

TRANSIZIONI_AMMESSE: Dict[str, FrozenSet[str]] = {
    BOZZA: frozenset({CALCOLATA, BLOCCATA, ANNULLATA}),
    BLOCCATA: frozenset({BOZZA, CALCOLATA, BLOCCATA, ANNULLATA}),
    CALCOLATA: frozenset({BOZZA, IN_REVISIONE_CLIENTE, CALCOLATA, ANNULLATA}),
    IN_REVISIONE_CLIENTE: frozenset({CONFERMATA, ANNULLATA}),
    CONFERMATA: frozenset({INVIATA, ANNULLATA}),
    INVIATA: frozenset({RICEVUTA_OK, RICEVUTA_SCARTO, ANNULLATA}),
    RICEVUTA_SCARTO: frozenset({ANNULLATA}),
    RICEVUTA_OK: frozenset(),
    ANNULLATA: frozenset(),
}

STATI_MODIFICABILI: FrozenSet[str] = frozenset({BOZZA, BLOCCATA, CALCOLATA})
STATI_CALCOLABILI: FrozenSet[str] = frozenset({BOZZA, BLOCCATA, CALCOLATA})


class TransizioneStatoNonValida(ValueError):
    pass


def verifica_transizione(stato_prima: str, stato_dopo: str) -> None:
    if stato_prima not in STATI_DICHIARAZIONE:
        raise TransizioneStatoNonValida(f"Stato iniziale non valido: {stato_prima}.")
    if stato_dopo not in STATI_DICHIARAZIONE:
        raise TransizioneStatoNonValida(f"Stato finale non valido: {stato_dopo}.")
    if stato_prima == stato_dopo:
        return
    if stato_dopo not in TRANSIZIONI_AMMESSE[stato_prima]:
        raise TransizioneStatoNonValida(f"Transizione non ammessa: {stato_prima} -> {stato_dopo}.")
