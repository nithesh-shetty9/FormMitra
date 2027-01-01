from dataclasses import dataclass
from datetime import UTC, datetime

from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_session
from app.core.errors import AppError
from app.core.security import token_hash
from app.models.user import AuthToken, User


@dataclass(frozen=True)
class Principal:
    id: int
    username: str
    role: str


def bearer_token(request: Request) -> str:
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    return token.strip() if scheme.lower() == "bearer" else ""


def current_user(
    request: Request,
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> Principal | None:
    """None means authentication is switched off (local development only)."""
    if not settings.auth_required:
        return None
    token = bearer_token(request)
    if token:
        row = session.execute(
            select(User.id, User.username, User.role)
            .join(AuthToken, AuthToken.user_id == User.id)
            .where(AuthToken.token_hash == token_hash(token), AuthToken.expires_at > datetime.now(UTC))
        ).first()
        if row:
            return Principal(*row)
    raise AppError(401, "not_signed_in", "Please sign in.")
