import json
from dataclasses import dataclass
from datetime import datetime
from io import BytesIO
from typing import Any, Dict, Optional, Protocol
from zipfile import ZIP_DEFLATED, ZipFile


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
    trasmesso: bool = False
    pacchetto_filename: Optional[str] = None


@dataclass
class StatoTrasmissione:
    stato: str
    messaggio: str
    protocollo_adm: Optional[str] = None


@dataclass
class PacchettoInvio:
    filename: str
    content_type: str
    data: bytes
    manifest: Dict[str, Any]


class InDoganaAdapter(Protocol):
    def prepara_pacchetto(self, pdf: bytes, xml: bytes, meta: DichiarazioneMeta) -> PacchettoInvio:
        ...

    def trasmetti(self, xml: bytes, meta: DichiarazioneMeta) -> EsitoTrasmissione:
        ...

    def stato(self, id_trasmissione: str) -> StatoTrasmissione:
        ...


class InvioManualeSPID:
    """Canale default: prepara pacchetto, non trasmette per conto del cliente."""

    def prepara_pacchetto(self, pdf: bytes, xml: bytes, meta: DichiarazioneMeta) -> PacchettoInvio:
        filename = f"vivergia-dogane-{meta.dichiarazione_id}-{meta.anno_imposta}-{meta.periodo}-spid.zip"
        pdf_name = f"dichiarazione-{meta.dichiarazione_id}.pdf"
        xml_name = f"dichiarazione-{meta.dichiarazione_id}.xml"
        instructions_name = "ISTRUZIONI_INVIO_SPID_PUDM.txt"
        manifest = {
            "dichiarazione_id": meta.dichiarazione_id,
            "anno_imposta": meta.anno_imposta,
            "periodo": meta.periodo,
            "titolare_denominazione": meta.titolare_denominazione,
            "codice_ditta_adm": meta.codice_ditta_adm,
            "canale_invio": meta.canale_invio,
            "trasmissione_automatica": False,
            "creato_il": datetime.utcnow().isoformat(timespec="seconds") + "Z",
            "files": [pdf_name, xml_name, instructions_name],
        }
        instructions = (
            "VIVERGIA - PACCHETTO DOGANE PER INVIO CLIENTE VIA SPID/PUDM\n\n"
            "1. Aprire e rileggere il PDF della dichiarazione.\n"
            "2. Accedere al PUDM/ADM con lo SPID del dichiarante cliente.\n"
            "3. Caricare/inviare il file XML secondo il percorso ADM previsto.\n"
            "4. Conservare la ricevuta/protocollo ADM generati dal portale.\n"
            "5. Rientrare in Vivergia e caricare la ricevuta o indicare il protocollo.\n\n"
            "Vivergia prepara il pacchetto software e non firma, non trasmette e "
            "non gestisce lo SPID del cliente.\n"
        )
        buffer = BytesIO()
        with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
            archive.writestr(pdf_name, pdf)
            archive.writestr(xml_name, xml)
            archive.writestr(instructions_name, instructions)
            archive.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
        return PacchettoInvio(
            filename=filename,
            content_type="application/zip",
            data=buffer.getvalue(),
            manifest=manifest,
        )

    def trasmetti(self, xml: bytes, meta: DichiarazioneMeta) -> EsitoTrasmissione:
        return EsitoTrasmissione(
            stato="DA_INVIARE_CLIENTE",
            messaggio=(
                "Pacchetto pronto: il cliente scarica PDF/XML, rivede e invia "
                "sul PUDM con il proprio SPID."
            ),
            pacchetto_filename=f"vivergia-dogane-{meta.dichiarazione_id}-{meta.anno_imposta}-{meta.periodo}-spid.zip",
        )

    def stato(self, id_trasmissione: str) -> StatoTrasmissione:
        return StatoTrasmissione(
            stato="MANUALE",
            messaggio="Stato non interrogabile: ricevuta caricata manualmente dal cliente.",
        )


class AdmWebServiceS2S:
    """Stub API-first: da abilitare solo dopo documentazione e sandbox inDogana."""

    def prepara_pacchetto(self, pdf: bytes, xml: bytes, meta: DichiarazioneMeta) -> PacchettoInvio:
        raise NotImplementedError(
            "Pacchetto S2S ADM non implementato: servono credenziali sandbox, "
            "certificato, firma XAdES-BES, delega e gestione ricevute."
        )

    def trasmetti(self, xml: bytes, meta: DichiarazioneMeta) -> EsitoTrasmissione:
        raise NotImplementedError(
            "S2S inDogana non implementato: servono endpoint, autenticazione, "
            "XSD ADM, firma XAdES-BES, gestione delega e ricevute."
        )

    def stato(self, id_trasmissione: str) -> StatoTrasmissione:
        raise NotImplementedError("Polling/webhook inDogana non implementato.")


InDoganaS2S = AdmWebServiceS2S


def adapter_for_channel(canale: str) -> InDoganaAdapter:
    if canale == "s2s":
        return AdmWebServiceS2S()
    if canale in {"spid_cliente", "manuale"}:
        return InvioManualeSPID()
    raise ValueError(f"Canale invio non supportato: {canale}.")
