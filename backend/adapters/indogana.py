from dataclasses import dataclass
from typing import Optional, Protocol


@dataclass
class DichiarazioneMeta:
    dichiarazione_id: int
    anno_imposta: int
    periodo: str
    titolare_denominazione: str
    codice_ditta_adm: str
    canale_invio: str


@dataclass
class EsitoTrasmissione:
    stato: str
    messaggio: str
    id_trasmissione: Optional[str] = None


@dataclass
class StatoTrasmissione:
    stato: str
    messaggio: str
    protocollo_adm: Optional[str] = None


class InDoganaAdapter(Protocol):
    def trasmetti(self, xml: bytes, meta: DichiarazioneMeta) -> EsitoTrasmissione:
        ...

    def stato(self, id_trasmissione: str) -> StatoTrasmissione:
        ...


class InvioManualeSPID:
    """Canale default: prepara pacchetto, non trasmette per conto del cliente."""

    def trasmetti(self, xml: bytes, meta: DichiarazioneMeta) -> EsitoTrasmissione:
        return EsitoTrasmissione(
            stato="DA_INVIARE_CLIENTE",
            messaggio=(
                "Pacchetto pronto: il cliente scarica PDF/XML, rivede e invia "
                "sul PUDM con il proprio SPID."
            ),
        )

    def stato(self, id_trasmissione: str) -> StatoTrasmissione:
        return StatoTrasmissione(
            stato="MANUALE",
            messaggio="Stato non interrogabile: ricevuta caricata manualmente dal cliente.",
        )


class InDoganaS2S:
    """Stub API-first: da abilitare solo dopo documentazione e sandbox inDogana."""

    def trasmetti(self, xml: bytes, meta: DichiarazioneMeta) -> EsitoTrasmissione:
        raise NotImplementedError(
            "S2S inDogana non implementato: servono endpoint, autenticazione, "
            "XSD ADM, firma XAdES-BES, gestione delega e ricevute."
        )

    def stato(self, id_trasmissione: str) -> StatoTrasmissione:
        raise NotImplementedError("Polling/webhook inDogana non implementato.")


def adapter_for_channel(canale: str) -> InDoganaAdapter:
    if canale == "s2s":
        return InDoganaS2S()
    return InvioManualeSPID()
