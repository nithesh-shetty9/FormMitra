from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.api.routes import auth as auth_routes
from app.core.config import get_settings
from app.core.database import get_engine
from app.core.security import hash_password, verify_password
from app.models.user import AuthToken, User

URL = "/api/v1/submissions"
BODY = {"original_language": "kn", "full_name": "Test Person"}
PASSWORD = "correct-horse-battery"


@pytest.fixture
def accounts(database, monkeypatch):
    monkeypatch.setattr(get_settings(), "auth_required", True)
    auth_routes._failures.clear()
    hashed = hash_password(PASSWORD)
    with Session(get_engine()) as session:
        for name, role in (("asha", "user"), ("bala", "user"), ("boss", "admin")):
            session.add(User(username=name, password_hash=hashed, role=role))
        session.commit()


def sign_in(client, name):
    token = client.post("/api/v1/auth/login", json={"username": name, "password": PASSWORD}).json()["token"]
    return {"Authorization": f"Bearer {token}"}


def test_password_hashing():
    stored = hash_password(PASSWORD)
    assert PASSWORD not in stored and verify_password(PASSWORD, stored) and not verify_password("x", stored)


@pytest.mark.parametrize("method,path", [("get", URL), ("post", URL), ("get", URL + "/1"), ("delete", URL + "/1")])
def test_requires_sign_in(client, accounts, method, path):
    assert client.request(method, path, json=BODY).status_code == 401
    assert client.request(method, path, json=BODY, headers={"Authorization": "Bearer nonsense"}).status_code == 401


def test_voice_requires_sign_in(client, accounts, fake_models):
    response = client.post("/api/v1/voice/process", files={"audio": ("a.wav", b"x", "audio/wav")},
                           data={"language": "kn"})
    assert response.status_code == 401


def test_users_see_only_their_own(client, accounts):
    asha, bala, boss = (sign_in(client, n) for n in ("asha", "bala", "boss"))
    mine = client.post(URL, json=BODY, headers=asha).json()
    assert client.get(URL, headers=bala).json()["total"] == 0
    assert client.get(f"{URL}/{mine['id']}", headers=bala).status_code == 404
    assert client.delete(f"{URL}/{mine['id']}", headers=bala).status_code == 404
    stolen = client.post(URL, json=BODY | {"idempotency_key": mine["idempotency_key"]}, headers=bala)
    assert stolen.status_code == 409 and "Test Person" not in stolen.text
    assert client.get(URL, headers=boss).json()["total"] == 1
    assert client.get(URL, headers=asha).json()["total"] == 1


def test_logout_and_expiry_end_the_session(client, accounts):
    first, second = sign_in(client, "asha"), sign_in(client, "asha")
    assert client.post("/api/v1/auth/logout", json={}, headers=first).status_code == 204
    assert client.get(URL, headers=first).status_code == 401
    assert client.get(URL, headers=second).status_code == 200
    with Session(get_engine()) as session:
        session.execute(update(AuthToken).values(expires_at=datetime.now(UTC) - timedelta(seconds=1)))
        session.commit()
    assert client.get(URL, headers=second).status_code == 401


def test_only_token_hashes_are_stored(client, accounts):
    token = sign_in(client, "asha")["Authorization"].split()[1]
    with Session(get_engine()) as session:
        assert token not in session.scalars(select(AuthToken.token_hash)).all()


def test_wrong_password_locks_out(client, accounts):
    wrong = {"username": "asha", "password": "nope"}
    assert [client.post("/api/v1/auth/login", json=wrong).status_code for _ in range(6)] == [401] * 5 + [429]
    assert client.post("/api/v1/auth/login", json=wrong | {"password": PASSWORD}).status_code == 429
