"""Server-side WebAuthn ceremonies for PR2."""
from __future__ import annotations

import json
import secrets
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy.orm import Session
from webauthn import (
    generate_authentication_options,
    generate_registration_options,
    verify_authentication_response,
    verify_registration_response,
)
from webauthn.helpers import base64url_to_bytes, bytes_to_base64url, options_to_json
from webauthn.helpers.structs import (
    AuthenticatorAttachment,
    AuthenticatorSelectionCriteria,
    PublicKeyCredentialDescriptor,
    ResidentKeyRequirement,
    UserVerificationRequirement,
)

from . import models
from .config import WEBAUTHN_ORIGINS, WEBAUTHN_RP_ID, WEBAUTHN_RP_NAME


CHALLENGE_TTL = timedelta(minutes=5)


def _challenge(session: Session, purpose: str, user_id: int | None, value: bytes) -> models.WebAuthnChallenge:
    item = models.WebAuthnChallenge(
        id=secrets.token_urlsafe(18), user_id=user_id, purpose=purpose,
        challenge=bytes_to_base64url(value), expires_at=datetime.utcnow() + CHALLENGE_TTL,
    )
    session.add(item)
    session.flush()
    return item


def _json_options(options: Any) -> dict[str, Any]:
    return json.loads(options_to_json(options))


def registration_options(session: Session, user: models.Utente) -> tuple[str, dict[str, Any]]:
    challenge = secrets.token_bytes(32)
    existing = [
        PublicKeyCredentialDescriptor(id=base64url_to_bytes(item.credential_id))
        for item in user.webauthn_credentials
    ]
    options = generate_registration_options(
        rp_id=WEBAUTHN_RP_ID,
        rp_name=WEBAUTHN_RP_NAME,
        user_name=user.email,
        user_id=str(user.id).encode("utf-8"),
        user_display_name=user.email,
        challenge=challenge,
        authenticator_selection=AuthenticatorSelectionCriteria(
            authenticator_attachment=AuthenticatorAttachment.PLATFORM,
            resident_key=ResidentKeyRequirement.PREFERRED,
            user_verification=UserVerificationRequirement.REQUIRED,
        ),
        exclude_credentials=existing or None,
    )
    item = _challenge(session, "registration", user.id, challenge)
    return item.id, _json_options(options)


def verify_registration(session: Session, user: models.Utente, challenge_id: str, credential: dict[str, Any]) -> models.WebAuthnCredential:
    item = session.get(models.WebAuthnChallenge, challenge_id)
    if not item or item.purpose != "registration" or item.user_id != user.id or item.used_at or item.expires_at <= datetime.utcnow():
        raise ValueError("Challenge WebAuthn scaduta, usata o non associata all'utente.")
    verified = verify_registration_response(
        credential=credential,
        expected_challenge=base64url_to_bytes(item.challenge),
        expected_rp_id=WEBAUTHN_RP_ID,
        expected_origin=list(WEBAUTHN_ORIGINS),
    )
    item.used_at = datetime.utcnow()
    stored = models.WebAuthnCredential(
        user_id=user.id,
        credential_id=bytes_to_base64url(verified.credential_id),
        public_key=bytes_to_base64url(verified.credential_public_key),
        sign_count=verified.sign_count,
        device_type=str(verified.credential_device_type),
        backed_up=verified.credential_backed_up,
    )
    session.add(stored)
    return stored


def authentication_options(session: Session, email: str | None) -> tuple[str, dict[str, Any]]:
    user = None
    if email:
        user = session.query(models.Utente).filter(models.Utente.email == email.strip().lower()).first()
    credentials = []
    if user:
        credentials = [PublicKeyCredentialDescriptor(id=base64url_to_bytes(item.credential_id)) for item in user.webauthn_credentials]
    challenge = secrets.token_bytes(32)
    options = generate_authentication_options(
        rp_id=WEBAUTHN_RP_ID,
        challenge=challenge,
        allow_credentials=credentials or None,
        user_verification=UserVerificationRequirement.REQUIRED,
    )
    item = _challenge(session, "authentication", user.id if user else None, challenge)
    return item.id, _json_options(options)


def verify_authentication(session: Session, challenge_id: str, credential: dict[str, Any]) -> models.Utente:
    item = session.get(models.WebAuthnChallenge, challenge_id)
    if not item or item.purpose != "authentication" or item.used_at or item.expires_at <= datetime.utcnow():
        raise ValueError("Challenge WebAuthn scaduta o usata.")
    credential_id = credential.get("id")
    stored = session.query(models.WebAuthnCredential).filter(models.WebAuthnCredential.credential_id == credential_id).first()
    if not stored or (item.user_id is not None and stored.user_id != item.user_id):
        raise ValueError("Credenziale WebAuthn non riconosciuta.")
    verified = verify_authentication_response(
        credential=credential,
        expected_challenge=base64url_to_bytes(item.challenge),
        expected_rp_id=WEBAUTHN_RP_ID,
        expected_origin=list(WEBAUTHN_ORIGINS),
        credential_public_key=base64url_to_bytes(stored.public_key),
        credential_current_sign_count=stored.sign_count,
    )
    item.used_at = datetime.utcnow()
    stored.sign_count = verified.new_sign_count
    stored.last_used_at = datetime.utcnow()
    return stored.user
