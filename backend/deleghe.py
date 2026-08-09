"""Deleghe/mandati server-side per depositi per conto del cliente.

La procura documentale e' una prova caricata e verificata da un umano. IT-
Wallet e' solo un'interfaccia non configurata: non fa rete e non attesta nulla
finche' Vivergia non e' accreditata come verifier.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Protocol
from uuid import uuid4


DELEGA_ATTIVA = "attiva"
DELEGA_REVOCATA = "revocata"
DELEGA_SCADUTA = "scaduta"
FONTE_PROCURA = "procura_documentale"
FONTE_IT_WALLET = "it_wallet"
AI_LABEL = "Preparato da AI · DA VALIDARE · supervisione umana"


def _now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class DelegaMandato:
    delegante_id: str
    delegato_id: str
    ente: str
    tipi_pratica: tuple[str, ...]
    valida_da: datetime
    valida_a: datetime
    fonte: str
    riferimento: str | None = None
    documento_ref: str | None = None
    id: str = field(default_factory=lambda: str(uuid4()))
    stato: str = DELEGA_ATTIVA
    verificata_umanamente: bool = False
    created_by: str | None = None
    revoked_at: datetime | None = None
    audit: list[dict[str, Any]] = field(default_factory=list)

    def _audit(self, action: str, before: str, after: str, actor: str | None, **payload: Any) -> None:
        self.audit.append({
            "azione": action,
            "stato_prima": before,
            "stato_dopo": after,
            "delega_id": self.id,
            "attore": actor,
            "timestamp": _now().isoformat(),
            "ai_label": AI_LABEL,
            "payload": payload,
        })

    def verifica_umana(self, actor: str | None = None) -> None:
        self.verificata_umanamente = True
        self._audit("DELEGA_VERIFICA_UMANA", self.stato, self.stato, actor, fonte=self.fonte)

    def revoca(self, actor: str | None = None, motivo: str | None = None) -> None:
        before = self.stato
        self.stato = DELEGA_REVOCATA
        self.revoked_at = _now()
        self._audit("DELEGA_REVOCA", before, self.stato, actor, motivo=motivo)

    def valida_per(self, delegante_id: str, delegato_id: str, ente: str, tipo_pratica: str, at: datetime | None = None) -> bool:
        at = at or _now()
        if self.stato != DELEGA_ATTIVA or not self.verificata_umanamente:
            return False
        if not (self.valida_da <= at <= self.valida_a):
            return False
        return (
            self.delegante_id == delegante_id
            and self.delegato_id == delegato_id
            and self.ente.casefold() == ente.casefold()
            and ("*" in self.tipi_pratica or tipo_pratica in self.tipi_pratica)
        )


class DelegaVerifier(Protocol):
    def verifica(self, *, delegante_id: str, delegato_id: str, ente: str, tipo_pratica: str) -> DelegaMandato | None:
        ...


class DelegaStore:
    """Repository in-memory used by the connector layer and deterministic tests."""

    def __init__(self) -> None:
        self._items: dict[str, DelegaMandato] = {}

    def aggiungi(self, delega: DelegaMandato, actor: str | None = None) -> DelegaMandato:
        delega._audit("DELEGA_CREATA", "inesistente", delega.stato, actor, fonte=delega.fonte, ente=delega.ente, tipi_pratica=delega.tipi_pratica)
        self._items[delega.id] = delega
        return delega

    def verifica(self, *, delegante_id: str, delegato_id: str, ente: str, tipo_pratica: str) -> DelegaMandato | None:
        for delega in self._items.values():
            if delega.valida_per(delegante_id, delegato_id, ente, tipo_pratica):
                return delega
        return None

    def usa(self, delega: DelegaMandato, actor: str | None = None, pratica_id: int | None = None) -> None:
        delega._audit("DELEGA_USATA_PER_INVIO", delega.stato, delega.stato, actor, pratica_id=pratica_id, ente=delega.ente)

    def revoca(self, delega_id: str, actor: str | None = None, motivo: str | None = None) -> None:
        self._items[delega_id].revoca(actor, motivo)


class ProcuraDocumentaleProvider:
    code = FONTE_PROCURA

    def status(self) -> dict[str, str]:
        return {"code": self.code, "stato": "ATTIVO_CON_VERIFICA_UMANA", "nota": "Documento e metadati devono essere caricati e verificati."}

    def crea(self, *, delegante_id: str, delegato_id: str, ente: str, tipi_pratica: tuple[str, ...], documento_ref: str, riferimento: str | None, valida_da: datetime, valida_a: datetime) -> DelegaMandato:
        if not documento_ref:
            raise ValueError("La procura documentale richiede un riferimento al documento caricato.")
        return DelegaMandato(delegante_id, delegato_id, ente, tipi_pratica, valida_da, valida_a, self.code, riferimento, documento_ref)


class ItWalletDelegaProvider:
    """Hook OpenID4VP/VC; nessuna chiamata esterna e nessuna attestazione finta."""

    code = FONTE_IT_WALLET

    def status(self) -> dict[str, str]:
        return {"code": self.code, "stato": "NON_CONFIGURATO", "nota": "Verifier IPZS/AgID e metadata OpenID4VP da accreditare/configurare."}

    def verifica_credential(self, credential: dict[str, Any]) -> DelegaMandato:
        raise NotImplementedError("IT-Wallet stub: verifier non accreditato; nessuna chiamata reale eseguita.")


def delega_adm_energia(*, delegante_id: str, delegato_id: str, documento_ref: str, riferimento: str | None, valida_da: datetime, valida_a: datetime) -> DelegaMandato:
    """Convenience factory for the ADM sottoscrittore/procura mandate."""
    return ProcuraDocumentaleProvider().crea(
        delegante_id=delegante_id,
        delegato_id=delegato_id,
        ente="ADM",
        tipi_pratica=("ADM_ENERGIA_ELETTRICA",),
        documento_ref=documento_ref,
        riferimento=riferimento,
        valida_da=valida_da,
        valida_a=valida_a,
    )
