import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Optional, Set, Tuple

from fastapi import Header, HTTPException
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from sqlalchemy.orm import Session

from . import models
from .config import ALLOW_DEV_AUTH_HEADERS


password_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    try:
        return password_hasher.verify(hashed, password)
    except VerifyMismatchError:
        return False


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session_token(session: Session, user: models.Utente, hours: int = 12) -> Tuple[str, models.SessionToken]:
    raw = secrets.token_urlsafe(32)
    row = models.SessionToken(
        user_id=user.id,
        token_hash=token_digest(raw),
        expires_at=datetime.utcnow() + timedelta(hours=hours),
    )
    session.add(row)
    session.flush()
    return raw, row


def user_from_bearer(session: Session, authorization: Optional[str]) -> Optional[models.Utente]:
    if not authorization:
        return None
    parts = authorization.split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(status_code=401, detail="Authorization Bearer non valido.")
    digest = token_digest(parts[1])
    token = session.query(models.SessionToken).filter(models.SessionToken.token_hash == digest).first()
    if not token or token.revoked_at is not None or token.expires_at <= datetime.utcnow():
        raise HTTPException(status_code=401, detail="Sessione scaduta o non valida.")
    return token.user


def get_current_user(
    session: Session,
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
    x_user_id: Optional[int] = Header(default=None, alias="X-User-Id"),
    x_user_role: Optional[str] = Header(default=None, alias="X-User-Role"),
) -> models.Utente:
    bearer_user = user_from_bearer(session, authorization)
    if bearer_user:
        return bearer_user

    if not ALLOW_DEV_AUTH_HEADERS and (x_user_id is not None or x_user_role is not None):
        raise HTTPException(status_code=401, detail="Header di sviluppo disabilitati. Usare /auth/login.")

    if x_user_id is not None:
        user = session.get(models.Utente, x_user_id)
        if not user:
            raise HTTPException(status_code=401, detail="Utente non trovato.")
        return user

    if x_user_role is not None:
        user = session.query(models.Utente).filter(models.Utente.ruolo == x_user_role).order_by(models.Utente.id).first()
        if user:
            return user
    raise HTTPException(status_code=401, detail="Autenticazione richiesta.")


def require_role(user: models.Utente, allowed: Set[str]) -> None:
    if user.ruolo not in allowed:
        raise HTTPException(status_code=403, detail="Ruolo non autorizzato per questa azione.")
