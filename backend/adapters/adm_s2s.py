"""ADM Energia Elettrica S2S adapter.

The ADM public Web Service is an HTTP(S) transport around the official
Energia Elettrica XML/tracciato Accise. The current application validates the
XML against the versioned XSD already in the repository and leaves the exact
service path, signing profile and delegation headers configurable: recent ADM
technical details are provided through the operator/test area and must not be
guessed.

Network transmission is disabled by default. A caller must explicitly enable
it, configure an endpoint path and credentials/certificate, and pass through
the connector's separate human-confirmation guard.
"""
from __future__ import annotations

import base64
import ssl
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Protocol

from ..config import (
    ADM_S2S_CA_BUNDLE,
    ADM_S2S_CLIENT_CERT,
    ADM_S2S_CLIENT_KEY,
    ADM_S2S_ENABLED,
    ADM_S2S_ENDPOINT_PROVA,
    ADM_S2S_ENDPOINT_REALE,
    ADM_S2S_PASSWORD,
    ADM_S2S_SERVICE_PATH,
    ADM_S2S_USERNAME,
    ADM_S2S_USE_PROVA,
)
from ..validators.adm_xml import XSD_CORRENTE, validate_energia_elettrica_xml
from .indogana import DichiarazioneMeta, EsitoTrasmissione, PacchettoInvio, StatoTrasmissione


@dataclass(frozen=True)
class AdmS2SConfig:
    endpoint_prova: str = ADM_S2S_ENDPOINT_PROVA
    endpoint_reale: str = ADM_S2S_ENDPOINT_REALE
    service_path: str = ADM_S2S_SERVICE_PATH
    use_prova: bool = ADM_S2S_USE_PROVA
    enabled: bool = ADM_S2S_ENABLED
    username: str = ADM_S2S_USERNAME
    password: str = ADM_S2S_PASSWORD
    client_cert: str = ADM_S2S_CLIENT_CERT
    client_key: str = ADM_S2S_CLIENT_KEY
    ca_bundle: str = ADM_S2S_CA_BUNDLE

    @classmethod
    def from_env(cls) -> "AdmS2SConfig":
        # Importing config values at module load is fine for the app, but this
        # constructor makes tests and long-lived workers refreshable.
        import os

        return cls(
            endpoint_prova=os.getenv("VIVERGIA_ADM_S2S_ENDPOINT_PROVA", ADM_S2S_ENDPOINT_PROVA),
            endpoint_reale=os.getenv("VIVERGIA_ADM_S2S_ENDPOINT_REALE", ADM_S2S_ENDPOINT_REALE),
            service_path=os.getenv("VIVERGIA_ADM_S2S_SERVICE_PATH", ADM_S2S_SERVICE_PATH),
            use_prova=os.getenv("VIVERGIA_ADM_S2S_USE_PROVA", str(ADM_S2S_USE_PROVA)).lower() == "true",
            enabled=os.getenv("VIVERGIA_ADM_S2S_ENABLED", str(ADM_S2S_ENABLED)).lower() == "true",
            username=os.getenv("VIVERGIA_ADM_USERNAME", ADM_S2S_USERNAME),
            password=os.getenv("VIVERGIA_ADM_PASSWORD", ADM_S2S_PASSWORD),
            client_cert=os.getenv("VIVERGIA_ADM_CLIENT_CERT", ADM_S2S_CLIENT_CERT),
            client_key=os.getenv("VIVERGIA_ADM_CLIENT_KEY", ADM_S2S_CLIENT_KEY),
            ca_bundle=os.getenv("VIVERGIA_ADM_CA_BUNDLE", ADM_S2S_CA_BUNDLE),
        )

    @property
    def endpoint_mode(self) -> str:
        return "prova" if self.use_prova else "reale"

    @property
    def endpoint_base(self) -> str:
        return self.endpoint_prova if self.use_prova else self.endpoint_reale

    @property
    def endpoint(self) -> str:
        return f"{self.endpoint_base.rstrip('/')}/{self.service_path.lstrip('/')}" if self.service_path else self.endpoint_base

    @property
    def missing_requirements(self) -> list[str]:
        missing: list[str] = []
        if not self.endpoint_base:
            missing.append("endpoint ADM")
        if not self.service_path:
            missing.append("path servizio ADM da documentazione sandbox")
        if not (self.username and self.password) and not (self.client_cert and self.client_key):
            missing.append("credenziali o certificato client")
        if self.client_cert and not self.client_key:
            missing.append("chiave privata certificato client")
        if self.client_key and not self.client_cert:
            missing.append("certificato client")
        if not self.enabled:
            missing.append("abilitazione esplicita VIVERGIA_ADM_S2S_ENABLED=true")
        return missing

    @property
    def ready_for_transport(self) -> bool:
        return not self.missing_requirements


@dataclass(frozen=True)
class AdmTransportResponse:
    stato: str
    messaggio: str
    id_trasmissione: str | None = None
    trasmesso: bool = False
    raw: bytes | None = None


class AdmS2STransport(Protocol):
    def send(self, payload: bytes, *, endpoint: str, config: AdmS2SConfig) -> AdmTransportResponse:
        ...


class MockAdmS2STransport:
    """Zero-network transport used by tests and local smoke checks."""

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def send(self, payload: bytes, *, endpoint: str, config: AdmS2SConfig) -> AdmTransportResponse:
        self.calls.append({"payload": payload, "endpoint": endpoint})
        return AdmTransportResponse(
            stato="AMBIENTE_PROVA_MOCK",
            messaggio="Trasporto mock: nessuna rete e nessun invio ADM reale.",
            id_trasmissione="MOCK-ADM-001",
            trasmesso=False,
        )


class UrllibAdmS2STransport:
    """HTTP(S) transport. It is unreachable until all config guards pass."""

    def send(self, payload: bytes, *, endpoint: str, config: AdmS2SConfig) -> AdmTransportResponse:
        if not config.ready_for_transport:
            return AdmTransportResponse(
                stato="AMBIENTE_PROVA_DISATTIVATO",
                messaggio="S2S ADM non trasmesso: configurazione incompleta o trasmissione disattivata.",
            )

        context = ssl.create_default_context(cafile=config.ca_bundle or None)
        context.load_cert_chain(config.client_cert, config.client_key) if config.client_cert else None
        request = urllib.request.Request(
            endpoint,
            data=payload,
            method="POST",
            headers={"Content-Type": "application/xml; charset=utf-8", "Accept": "application/xml", "User-Agent": "Vivergia-ADM-S2S/1.0"},
        )
        if config.username and config.password:
            token = base64.b64encode(f"{config.username}:{config.password}".encode()).decode()
            request.add_header("Authorization", f"Basic {token}")
        try:
            with urllib.request.urlopen(request, context=context, timeout=30) as response:
                raw = response.read()
                return AdmTransportResponse("RICEVUTO_DA_ADM", "Risposta ricevuta dal Web Service ADM.", response.headers.get("X-Transmission-Id"), True, raw)
        except urllib.error.HTTPError as exc:
            return AdmTransportResponse("ERRORE_HTTP_ADM", f"ADM ha risposto HTTP {exc.code}.", raw=exc.read())


class AdmS2SAdapter:
    """Adapter API-first for ADM Energy Electricity S2S."""

    def __init__(self, config: AdmS2SConfig | None = None, transport: AdmS2STransport | None = None) -> None:
        self.config = config or AdmS2SConfig.from_env()
        self.transport = transport or UrllibAdmS2STransport()
        self._human_confirmed = False

    def conferma_umana(self) -> None:
        """Unlock transport only after the connector records M3 confirmation."""
        self._human_confirmed = True

    def validate_xml(self, xml: bytes, meta: DichiarazioneMeta | None = None) -> dict[str, Any]:
        if meta is not None and meta.periodo != "ANNO":
            return {
                "valido": True,
                "schema": None,
                "errori": [],
                "stato": "PROVVISORIO_SEMESTRALE_2026_NON_VALIDATO",
            }
        try:
            validate_energia_elettrica_xml(xml)
        except Exception as exc:
            return {"valido": False, "schema": XSD_CORRENTE.name, "errori": [str(exc)], "stato": "XML_NON_VALIDO"}
        return {"valido": True, "schema": XSD_CORRENTE.name, "errori": [], "stato": "OK_XSD_ADM"}

    def prepara_pacchetto(self, pdf: bytes, xml: bytes, meta: DichiarazioneMeta) -> PacchettoInvio:
        validation = self.validate_xml(xml, meta)
        if not validation["valido"]:
            raise ValueError("XML Energia Elettrica non valido contro EnergiaElettrica_2021.xsd.")
        filename = f"vivergia-adm-s2s-{meta.dichiarazione_id}-{meta.anno_imposta}-{meta.periodo}.xml"
        manifest = {
            "dichiarazione_id": meta.dichiarazione_id,
            "anno_imposta": meta.anno_imposta,
            "periodo": meta.periodo,
            "canale_invio": "s2s",
            "schema_xsd": XSD_CORRENTE.name,
            "validazione_xsd": validation["stato"],
            "wire_format": "ADM_ENERGIA_ELETTRICA_XML",
            "servizio": "Servizio Telematico Doganale - Web Service Accise",
            "endpoint_mode": self.config.endpoint_mode,
            "endpoint_base": self.config.endpoint_base,
            "service_path": self.config.service_path or None,
            "service_path_stato": "DA_CONFERMARE_CON_DOCUMENTAZIONE_ADM" if not self.config.service_path else "CONFIGURATO_DA_ENV",
            "trasmissione_automatica": False,
            "stato": "PRONTO_PER_CREDENZIALI",
            "ai_label": "Preparato da AI · DA VALIDARE · supervisione umana",
            "watermark": "BOZZA DA VALIDARE - il software non firma",
            "files": [filename],
        }
        return PacchettoInvio(filename, "application/xml", xml, manifest)

    def trasmetti(self, xml: bytes, meta: DichiarazioneMeta) -> EsitoTrasmissione:
        validation = self.validate_xml(xml, meta)
        if not validation["valido"]:
            raise ValueError("Invio ADM bloccato: XML non valido contro XSD corrente.")
        if meta.periodo != "ANNO":
            return EsitoTrasmissione(
                "SEMESTRALE_PROVVISORIO_NON_TRASMISSIBILE",
                "S2S ADM bloccato: il modello semestrale 2026 e' provvisorio e non ha ancora uno XSD ADM validato.",
            )
        if not self._human_confirmed:
            return EsitoTrasmissione(
                "CONFERMA_UMANA_RICHIESTA",
                "M3: trasmissione ADM bloccata senza conferma umana esplicita.",
            )
        # The adapter itself repeats the transport guard so direct callers
        # cannot bypass the disabled-by-default policy of the connector.
        if not self.config.ready_for_transport:
            missing = ", ".join(self.config.missing_requirements)
            return EsitoTrasmissione(
                "AMBIENTE_PROVA_DISATTIVATO",
                f"S2S ADM non trasmesso: configurazione incompleta o disattivata ({missing}).",
            )
        response = self.transport.send(xml, endpoint=self.config.endpoint, config=self.config)
        return EsitoTrasmissione(response.stato, response.messaggio, response.id_trasmissione, response.trasmesso, f"vivergia-adm-s2s-{meta.dichiarazione_id}-{meta.anno_imposta}-{meta.periodo}.xml")

    def stato(self, id_trasmissione: str) -> StatoTrasmissione:
        return StatoTrasmissione("DA_POLLING_RICEVUTA", "Polling/webhook ADM da configurare con il tracciato ricevute.")


InDoganaS2S = AdmS2SAdapter
