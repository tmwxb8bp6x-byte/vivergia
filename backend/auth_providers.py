"""Pluggable identity providers for the portal.

Only the local password and WebAuthn providers are active in PR2. IT-Wallet,
SPID and CIE are explicit seams, not invented integrations.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


class IdentityProvider(Protocol):
    code: str

    def status(self) -> dict[str, str]: ...


@dataclass(frozen=True)
class PasswordProvider:
    code: str = "password"

    def status(self) -> dict[str, str]:
        return {"code": self.code, "stato": "ATTIVO"}


@dataclass(frozen=True)
class WebAuthnProvider:
    code: str = "webauthn_fido2"

    def status(self) -> dict[str, str]:
        return {"code": self.code, "stato": "ATTIVO", "nota": "Biometria resta sul dispositivo."}


@dataclass(frozen=True)
class ExternalIdentityProvider:
    code: str
    stato: str = "MOCK_DA_ACCREDITARE"
    fonte: str = "metadata provider da acquisire"

    def status(self) -> dict[str, str]:
        return {"code": self.code, "stato": self.stato, "fonte": self.fonte}


def available_identity_providers() -> list[dict[str, str]]:
    return [
        PasswordProvider().status(),
        WebAuthnProvider().status(),
        ExternalIdentityProvider("it_wallet_openid4vp").status(),
        ExternalIdentityProvider("spid_cie_delega").status(),
    ]
