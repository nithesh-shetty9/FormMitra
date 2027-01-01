import pytest
from pydantic import ValidationError

from app.core.config import get_settings
from app.schemas.submission import SubmissionCreate

URL = "/api/v1/submissions"
VALID = {
    "original_language": "kn", "original_transcription": "ನನ್ನ ಹೆಸರು ರವಿ", "english_translation": "My name is Ravi.",
    "full_name": "Ravi Kumar", "date_of_birth": "2000-01-15", "gender": "Male",
    "phone_number": "+91 98765-43210", "email": "ravi@example.com", "pin_code": "575 001", "city": "",
}


def test_schema_normalises():
    s = SubmissionCreate(**VALID)
    assert (s.phone_number, s.pin_code, s.city) == ("9876543210", "575001", None)


def test_schema_requires_canonical_idempotency_uuid():
    with pytest.raises(ValidationError):
        SubmissionCreate(**(VALID | {"idempotency_key": "not-a-uuid"}))


def test_schema_generates_idempotency_uuid():
    assert SubmissionCreate(**VALID).idempotency_key


@pytest.mark.parametrize("field,value", [
    ("full_name", "  "), ("original_language", "hi"), ("phone_number", "12345"), ("pin_code", "012345"),
    ("email", "nope"), ("gender", "x"), ("date_of_birth", "2999-01-01"), ("date_of_birth", "1999-02-30"),
])
def test_schema_rejects(field, value):
    with pytest.raises(ValidationError):
        SubmissionCreate(**VALID | {field: value})


def test_api_validation_does_not_echo_values(client):
    response = client.post(URL, json=VALID | {"phone_number": "555111"})
    assert response.status_code == 422 and "555111" not in response.text


def test_database_down_is_503(client):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    from app.core.database import get_session
    from app.main import app
    engine = create_engine("postgresql+psycopg://x@127.0.0.1:1/x")
    app.dependency_overrides[get_session] = lambda: Session(engine)
    response = client.get(URL)
    assert (response.status_code, response.json()["error"]["code"]) == (503, "database_error")


def test_create_read_list_delete(client, database):
    created = client.post(URL, json=VALID)
    assert created.status_code == 201
    item = created.json()
    assert item["phone_number"] == "9876543210" and item["created_at"]
    assert client.get(f"{URL}/{item['id']}").json()["original_transcription"] == VALID["original_transcription"]
    assert client.get(URL).json()["total"] == 1
    assert client.delete(f"{URL}/{item['id']}").status_code == 204
    assert client.get(f"{URL}/{item['id']}").status_code == 404


def test_delete_can_be_disabled(client, database, monkeypatch):
    item = client.post(URL, json=VALID).json()
    monkeypatch.setattr(get_settings(), "allow_submission_delete", False)
    assert client.delete(f"{URL}/{item['id']}").status_code == 403


def test_database_constraints(database):
    from sqlalchemy.exc import IntegrityError
    from sqlalchemy.orm import Session
    from app.core.database import get_engine
    from app.models.submission import Submission
    with Session(get_engine()) as session, pytest.raises(IntegrityError):
        session.add(Submission(original_language="xx", full_name="a"))
        session.commit()
