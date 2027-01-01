import threading
import time
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.api.auth import Principal, bearer_token, current_user
from app.core.config import Settings, get_settings
from app.core.database import get_session
from app.core.errors import AppError
from app.core.security import hash_password, new_token, token_hash, verify_password
from app.models.user import AuthToken, User

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])

MAX_FAILURES, LOCK_SECONDS = 5, 15 * 60
# Per process. Put a shared rate limiter in front when running several workers.
_failures: dict[str, tuple[int, float]] = {}
_lock = threading.Lock()
_DUMMY_HASH = hash_password("not-a-real-account")


class Login(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


@router.get("/status")
def status(settings: Settings = Depends(get_settings)):
    return {"auth_required": settings.auth_required}


@router.post("/login")
def login(body: Login, session: Session = Depends(get_session), settings: Settings = Depends(get_settings)):
    name = body.username.strip().lower()
    with _lock:
        count, since = _failures.get(name, (0, 0.0))
        if time.monotonic() - since > LOCK_SECONDS:
            count = 0
        if count >= MAX_FAILURES:
            raise AppError(429, "too_many_attempts", "Too many attempts. Try again later.")
        # Count before checking so parallel guesses cannot all slip through.
        if len(_failures) > 10_000:
            _failures.clear()
        _failures[name] = (count + 1, time.monotonic())
    user = session.scalar(select(User).where(User.username == name))
    # Always hash, so response time does not reveal whether the account exists.
    valid = verify_password(body.password, user.password_hash if user else _DUMMY_HASH)
    if not (user and valid):
        raise AppError(401, "wrong_credentials", "Wrong username or password.")
    with _lock:
        _failures.pop(name, None)
    now = datetime.now(UTC)
    session.execute(delete(AuthToken).where(AuthToken.expires_at <= now))
    token, expires = new_token(), now + timedelta(hours=settings.token_ttl_hours)
    session.add(AuthToken(token_hash=token_hash(token), user_id=user.id, expires_at=expires))
    session.commit()
    return {"token": token, "expires_at": expires, "username": user.username, "role": user.role}


@router.post("/logout", status_code=204)
def logout(request: Request, session: Session = Depends(get_session), _: Principal | None = Depends(current_user)):
    session.execute(delete(AuthToken).where(AuthToken.token_hash == token_hash(bearer_token(request))))
    session.commit()
    return Response(status_code=204)
