"""Framework comune per connettori verso enti esterni.

I connettori sono server-side. Nessuna implementazione qui abilita invii reali:
la conferma umana e l'audit sono requisiti del ciclo, non responsabilità del
client.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

from .adapters.indogana import (
    DichiarazioneMeta,
    EsitoTrasmissione,
    InDoganaAdapter,
    InvioManualeSPID,
    PacchettoInvio,
)
from .adapters.adm_s2s import AdmS2SAdapter, AdmS2SConfig
from .adapters.gse import GSE_CACER, GSE_RID, GSE_SSP, GsePortaleAdapter
from .deleghe import DelegaMandato, DelegaVerifier


AI_LABEL = "Preparato da AI · DA VALIDARE · supervisione umana"


@dataclass
class ContestoConnettore:
    pratica_id: int
    attore_utente_id: int | None = None
    stato: str = "NUOVO"
    conferma_umana: bool = False
    audit: List[Dict[str, Any]] = field(default_factory=list)
    pacchetto: PacchettoInvio | None = None
    esito: Any = None
    audit_sink: Callable[[Dict[str, Any]], None] | None = None
    delegante_id: str | None = None
    delegato_id: str | None = None
    ente: str = "ADM"
    tipo_pratica: str = "ADM_ENERGIA_ELETTRICA"
    delega_verifier: DelegaVerifier | None = None
    delega: DelegaMandato | None = None

    def registra(self, azione: str, stato_prima: str, stato_dopo: str, **payload: Any) -> None:
        event = {
            "azione": azione,
            "stato_prima": stato_prima,
            "stato_dopo": stato_dopo,
            "pratica_id": self.pratica_id,
            "attore_utente_id": self.attore_utente_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "ai_label": AI_LABEL,
            "payload": payload,
        }
        self.audit.append(event)
        if self.audit_sink:
            self.audit_sink(event)


class Connettore(ABC):
    """Contratto unico: ogni passo è esplicito e auditabile."""

    plugin_id: str

    @abstractmethod
    def prepara(self) -> Dict[str, Any]: ...

    @abstractmethod
    def valida(self) -> Dict[str, Any]: ...

    @abstractmethod
    def pacchettizza(self) -> PacchettoInvio | Dict[str, Any]: ...

    @abstractmethod
    def richiedi_conferma_umana(self) -> Dict[str, Any]: ...

    @abstractmethod
    def invia(self) -> Any: ...

    @abstractmethod
    def registra_ricevuta(self, ricevuta: str) -> Dict[str, Any]: ...

    @abstractmethod
    def aggiorna_esito(self, esito: str, **dati: Any) -> Dict[str, Any]: ...


class AdmPudmConnettore(Connettore):
    """Plugin ADM/PUDM che delega all'adapter manuale o S2S esistente."""

    plugin_id = "adm_pudm"

    def __init__(self, adapter: InDoganaAdapter, pdf: bytes, xml: bytes, meta: DichiarazioneMeta, context: ContestoConnettore):
        self.adapter = adapter
        self.pdf = pdf
        self.xml = xml
        self.meta = meta
        self.context = context

    def _move(self, action: str, state: str, **payload: Any) -> Dict[str, Any]:
        before = self.context.stato
        self.context.stato = state
        self.context.registra(action, before, state, **payload)
        return {"stato": state, "plugin": self.plugin_id, "ai_label": AI_LABEL}

    def _delega_richiesta(self) -> bool:
        return self.meta.canale_invio == "s2s" or self.context.delegato_id is not None or self.context.delega_verifier is not None

    def _verifica_delega(self) -> DelegaMandato | None:
        if not self._delega_richiesta():
            return None
        verifier = self.context.delega_verifier
        if not verifier or not self.context.delegante_id or not self.context.delegato_id:
            before = self.context.stato
            self.context.stato = "BLOCCATO_DELEGA"
            self.context.registra(
                "DELEGA_MANCANTE",
                before,
                self.context.stato,
                ente=self.context.ente,
                tipo_pratica=self.context.tipo_pratica,
                motivo="Delegante, delegato o verificatore non configurati.",
            )
            raise PermissionError("M3: delega attiva obbligatoria per operare per conto del cliente.")
        delega = verifier.verifica(
            delegante_id=self.context.delegante_id,
            delegato_id=self.context.delegato_id,
            ente=self.context.ente,
            tipo_pratica=self.context.tipo_pratica,
        )
        if not delega:
            before = self.context.stato
            self.context.stato = "BLOCCATO_DELEGA"
            self.context.registra(
                "DELEGA_NON_VALIDA",
                before,
                self.context.stato,
                ente=self.context.ente,
                tipo_pratica=self.context.tipo_pratica,
                motivo="Nessuna delega attiva, verificata e valida per questa pratica.",
            )
            raise PermissionError("M3: delega assente, revocata, scaduta o non valida per ente/tipo pratica.")
        self.context.delega = delega
        self.context.registra(
            "DELEGA_VERIFICATA",
            self.context.stato,
            self.context.stato,
            delega_id=delega.id,
            fonte=delega.fonte,
            ente=delega.ente,
            tipo_pratica=self.context.tipo_pratica,
        )
        return delega

    def prepara(self) -> Dict[str, Any]:
        return self._move("CONNETTORE_PREPARA", "PREPARATO", canale=self.meta.canale_invio)

    def valida(self) -> Dict[str, Any]:
        if not self.pdf or not self.xml:
            self._move("CONNETTORE_VALIDAZIONE_FALLITA", "BLOCCATO", motivo="PDF/XML mancanti")
            raise ValueError("PDF e XML sono necessari per validare il pacchetto.")
        validation = getattr(self.adapter, "validate_xml", None)
        if validation:
            result = validation(self.xml, self.meta) if getattr(validation, "__name__", "") == "validate_xml" else validation(self.xml)
            if not result.get("valido"):
                self._move("CONNETTORE_VALIDAZIONE_XSD_FALLITA", "BLOCCATO", **result)
                raise ValueError("XML non valido contro lo schema ADM corrente.")
            return self._move("CONNETTORE_VALIDA", "VALIDATO", pdf_bytes=len(self.pdf), xml_bytes=len(self.xml), **result)
        return self._move("CONNETTORE_VALIDA", "VALIDATO", pdf_bytes=len(self.pdf), xml_bytes=len(self.xml))

    def pacchettizza(self) -> PacchettoInvio | Dict[str, Any]:
        try:
            package = self.adapter.prepara_pacchetto(self.pdf, self.xml, self.meta)
        except NotImplementedError as exc:
            self._move("CONNETTORE_PACCHETTIZZAZIONE_STUB_PROTETTO", "STUB_PROTETTO", motivo=str(exc))
            raise
        self.context.pacchetto = package
        self._move("CONNETTORE_PACCHETTIZZA", "PACCHETTIZZATO", filename=package.filename)
        return package

    def richiedi_conferma_umana(self) -> Dict[str, Any]:
        self._verifica_delega()
        return self._move("CONNETTORE_RICHIEDE_CONFERMA_UMANA", "IN_ATTESA_CONFERMA_UMANA")

    def conferma_umana(self, attore_utente_id: int | None = None) -> Dict[str, Any]:
        self.context.conferma_umana = True
        if attore_utente_id is not None:
            self.context.attore_utente_id = attore_utente_id
        confirm = getattr(self.adapter, "conferma_umana", None)
        if confirm:
            confirm()
        return self._move("CONNETTORE_CONFERMA_UMANA", "CONFERMATO", conferma_umana=True)

    def invia(self) -> EsitoTrasmissione:
        delega = self._verifica_delega()
        if not self.context.conferma_umana:
            self.context.registra("CONNETTORE_INVIO_BLOCCATO_M3", self.context.stato, self.context.stato, motivo="Conferma umana esplicita mancante")
            raise PermissionError("M3: invio bloccato senza conferma umana esplicita.")
        try:
            outcome = self.adapter.trasmetti(self.xml, self.meta)
        except NotImplementedError as exc:
            self.context.registra("CONNETTORE_INVIO_STUB_PROTETTO", self.context.stato, "STUB_PROTETTO", motivo=str(exc))
            self.context.stato = "STUB_PROTETTO"
            raise
        next_state = "IN_ATTESA_INVIO_CLIENTE" if not outcome.trasmesso else "INVIATO"
        self._move("CONNETTORE_INVIA", next_state, trasmesso=outcome.trasmesso, stato_adapter=outcome.stato)
        self.context.esito = outcome
        if delega and hasattr(self.context.delega_verifier, "usa"):
            self.context.delega_verifier.usa(delega, actor=str(self.context.attore_utente_id) if self.context.attore_utente_id is not None else None, pratica_id=self.context.pratica_id)
        return outcome

    def registra_ricevuta(self, ricevuta: str) -> Dict[str, Any]:
        if not ricevuta:
            raise ValueError("Ricevuta/protocollo richiesti.")
        return self._move("CONNETTORE_REGISTRA_RICEVUTA", "RICEVUTA_REGISTRATA", ricevuta=ricevuta)

    def aggiorna_esito(self, esito: str, **dati: Any) -> Dict[str, Any]:
        return self._move("CONNETTORE_AGGIORNA_ESITO", "ESITO_AGGIORNATO", esito=esito, **dati)


class GsePortaleConnettore(AdmPudmConnettore):
    """GSE portal/agent plugin reusing the common audited connector cycle."""

    plugin_id = "gse"

    def __init__(self, adapter: GsePortaleAdapter, pdf: bytes, xml: bytes, meta: DichiarazioneMeta, context: ContestoConnettore):
        context.ente = "GSE"
        context.tipo_pratica = adapter.tipo_pratica
        super().__init__(adapter, pdf, xml, meta, context)

    def prepara(self) -> Dict[str, Any]:
        return self._move("GSE_PREPARA_PRATICA", "PREPARATO", canale="portale/agente", tipo_pratica=self.context.tipo_pratica)


class ConnettoreNonConfigurato(Connettore):
    """Placeholder per un ente senza credenziali/sandbox/tracciato attivi."""

    def __init__(self, plugin_id: str):
        self.plugin_id = plugin_id

    def _fail(self, action: str) -> None:
        raise NotImplementedError(f"{self.plugin_id}: connettore non configurato; nessun invio reale.")

    def prepara(self) -> Dict[str, Any]: self._fail("prepara")
    def valida(self) -> Dict[str, Any]: self._fail("valida")
    def pacchettizza(self) -> PacchettoInvio | Dict[str, Any]: self._fail("pacchettizza")
    def richiedi_conferma_umana(self) -> Dict[str, Any]: self._fail("conferma")
    def invia(self) -> Any: self._fail("invia")
    def registra_ricevuta(self, ricevuta: str) -> Dict[str, Any]: self._fail("ricevuta")
    def aggiorna_esito(self, esito: str, **dati: Any) -> Dict[str, Any]: self._fail("esito")


@dataclass(frozen=True)
class PluginConnettore:
    plugin_id: str
    ente: str
    stato: str
    requisiti_mancanti: tuple[str, ...]


_REGISTRO = (
    PluginConnettore("adm_pudm", "ADM/PUDM", "attivo", ()),
    PluginConnettore("adm_s2s", "ADM/inDogana S2S", "pronto-per-credenziali", ("service path/WSDL ADM", "credenziali o certificato client", "firma XAdES-BES", "delega", "tracciato ricevute")),
    PluginConnettore("edistribuzione_modello_unico", "E-Distribuzione", "non-configurato", ("API/ambiente di prova", "credenziali", "tracciato Modello Unico",)),
    PluginConnettore("gse", "GSE Area Clienti (portale/agente)", "non-configurato", ("accesso Area Clienti GSE", "mandato GSE attivo", "procedura agente/sandbox",)),
    PluginConnettore("catasto_sister", "Catasto/SISTER", "non-configurato", ("credenziale professionista", "accesso SISTER",)),
    PluginConnettore("pagopa_f24", "PagoPA/F24", "non-configurato", ("ente creditore", "sandbox", "credenziali", "tracciato")),
)


def registro_connettori() -> List[Dict[str, Any]]:
    return [{"plugin_id": p.plugin_id, "ente": p.ente, "stato": p.stato, "requisiti_mancanti": list(p.requisiti_mancanti), "ai_label": AI_LABEL} for p in _REGISTRO]


def tipi_pratica_gse() -> List[Dict[str, Any]]:
    return [
        {"tipo": GSE_RID, "stato": "PREDISPOSTO", "nota": "Primo caso: Ritiro Dedicato; invio portale non configurato."},
        {"tipo": GSE_CACER, "stato": "NON_IMPLEMENTATO", "nota": "Interfaccia futura CER/CACER."},
        {"tipo": GSE_SSP, "stato": "NON_IMPLEMENTATO", "nota": "Interfaccia futura Scambio sul Posto."},
    ]


def crea_connettore(plugin_id: str, *, pdf: bytes | None = None, xml: bytes | None = None, meta: DichiarazioneMeta | None = None, context: ContestoConnettore | None = None, s2s_config: AdmS2SConfig | None = None, transport: Any = None, gse_benchmark_ref: str | None = None, gse_benchmark: dict[str, Any] | None = None, gse_input: dict[str, Any] | None = None) -> Connettore:
    if plugin_id == "adm_pudm":
        if pdf is None or xml is None or meta is None or context is None:
            raise ValueError("ADM/PUDM richiede PDF, XML, metadati e contesto.")
        return AdmPudmConnettore(InvioManualeSPID(), pdf, xml, meta, context)
    if plugin_id == "adm_s2s":
        if pdf is None or xml is None or meta is None or context is None:
            raise ValueError("ADM S2S richiede PDF, XML, metadati e contesto.")
        return AdmPudmConnettore(AdmS2SAdapter(config=s2s_config, transport=transport), pdf, xml, meta, context)
    if plugin_id == "gse":
        if pdf is None or xml is None or meta is None or context is None:
            raise ValueError("GSE richiede PDF, dati pratica, metadati e contesto.")
        tipo_pratica = context.tipo_pratica if context.tipo_pratica in {GSE_RID, GSE_CACER, GSE_SSP} else GSE_RID
        return GsePortaleConnettore(GsePortaleAdapter(tipo_pratica, benchmark_ref=gse_benchmark_ref, benchmark=gse_benchmark, input_case=gse_input), pdf, xml, meta, context)
    if any(p.plugin_id == plugin_id for p in _REGISTRO):
        return ConnettoreNonConfigurato(plugin_id)
    raise KeyError(f"Plugin connettore non registrato: {plugin_id}")
