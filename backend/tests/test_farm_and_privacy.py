from concurrent.futures import ThreadPoolExecutor

import pytest

from app.core.privacy import mask_aadhaar
from app.schemas.submission import SubmissionCreate
from app.services.extraction_service import ExtractionService

extract = ExtractionService().extract
URL = "/api/v1/submissions"
BASE = {"original_language": "kn", "full_name": "Ravi Kumar"}


@pytest.mark.parametrize("text,value", [
    ("I have two and a half acres of land.", "2.5"), ("I own 2.5 acres.", "2.5"),
    ("I have five acres.", "5"), ("I have half an acre.", "0.5"), ("I have a quarter acre.", "0.25"),
    ("I have three quarters of an acre.", "0.75"), ("I have an acre.", "1"),
    ("I have twenty five acres.", "25"), ("I have 2 1/2 acres.", "2.5"),
    ("I have 2 acres and 20 guntas.", "2.5"), ("I have 10 guntas.", "0.25"),
])
def test_land_area(text, value):
    assert extract(text).land_area_acres.value == value


@pytest.mark.parametrize("text", [
    "I have two to three acres.", "I have a hundred and five acres.", "I have 2,000 acres.",
    "My father has five acres.", "I have some land.",
])
def test_unclear_land_area_is_left_blank(text):
    assert extract(text).land_area_acres.value == ""


def test_crop_and_survey_number():
    result = extract("I grow paddy and sugarcane. My survey number is 45 by 2b.")
    assert (result.crop.value, result.survey_number.value) == ("Paddy, Sugarcane", "45/2B")
    assert result.crop.status == "needs_review"


@pytest.mark.parametrize("text", ["I like rice.", "I do not grow cotton.", "My brother grows ragi."])
def test_crop_not_invented(text):
    assert extract(text).crop.value == ""


@pytest.mark.parametrize("text,expected", [
    ("Aadhaar 2345 6789 0123.", "Aadhaar XXXX XXXX 0123."),
    ("234567890123", "XXXX XXXX 0123"),
    ("೨೩೪೫ ೬೭೮೯ ೦೧೨೩", "XXXX XXXX 0123"),
    ("+919876543210", "+919876543210"), ("919876543210", "919876543210"),
    ("phone 9876543210", "phone 9876543210"), ("1234567890123456", "1234567890123456"),
])
def test_mask_aadhaar(text, expected):
    assert mask_aadhaar(text) == expected


def test_submission_never_keeps_full_aadhaar():
    item = SubmissionCreate(**BASE, original_transcription="2345 6789 0123", english_translation="234567890123",
                            address="Card 2345-6789-0123, Main Road")
    assert "6789" not in item.model_dump_json()


def test_farm_fields_round_trip(client, database):
    created = client.post(URL, json=BASE | {"land_area_acres": "2.5", "crop": "Paddy", "survey_number": "45/2"})
    assert created.status_code == 201
    body = client.get(f"{URL}/{created.json()['id']}").json()
    assert (body["land_area_acres"], body["crop"], body["survey_number"]) == (2.5, "Paddy", "45/2")
    assert client.post(URL, json=BASE | {"land_area_acres": "-1"}).status_code == 422


def test_concurrent_retries_create_one_record(client, database):
    payload = BASE | {"idempotency_key": "3f1c2a8e-9b7d-4c55-a1e2-7d6f0b9c4e11"}
    with ThreadPoolExecutor(max_workers=8) as pool:
        responses = list(pool.map(lambda _: client.post(URL, json=payload), range(24)))
    assert sorted({r.status_code for r in responses}) in ([200, 201], [201])
    assert sum(r.status_code == 201 for r in responses) == 1
    assert len({r.json()["id"] for r in responses}) == 1
    assert client.get(URL).json()["total"] == 1
