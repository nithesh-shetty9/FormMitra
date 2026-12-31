import json

import pytest

from app.core.config import BACKEND_DIR
from app.services.extraction_service import ExtractionService

extract = ExtractionService().extract
EXAMPLES = json.loads(
    (BACKEND_DIR.parent / "examples" / "language_examples.json").read_text(encoding="utf-8")
)["examples"]


def filled(text, transcription=""):
    return {k: v["value"] for k, v in extract(text, transcription).model_dump().items() if v["value"]}


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda e: e["language"])
def test_language_examples(example):
    assert filled(example["english"], example["speech"]) == example["expected"]


@pytest.mark.parametrize("text", [
    "", "Hello, how are you?", "I am 24 years old.", "I am fine.", "I am not sure.",
    "My father's phone number is 9876543210.", "My mother is a teacher.", "My wife's name is Sita.",
    "I work at Infosys.",
])
def test_nothing_is_invented(text):
    assert filled(text) == {}


def test_birth_year_only_is_not_completed():
    field = extract("I was born in 1999.").date_of_birth
    assert (field.value, field.status) == ("", "needs_review")


def test_impossible_date():
    assert extract("My date of birth is 31/02/1999.").date_of_birth.value == ""


def test_non_birth_date_is_ignored():
    assert extract("I joined on 12/05/2020.").date_of_birth.value == ""


def test_ambiguous_numeric_date_needs_review():
    field = extract("My DOB is 03-04-1990.").date_of_birth
    assert (field.value, field.status) == ("1990-04-03", "needs_review")


def test_spoken_digits_with_double():
    assert extract("My number is double nine eight seven six five four three two one").phone_number.value == "9987654321"


def test_short_phone_number_is_kept_for_review():
    field = extract("My phone number is 98765432.").phone_number
    assert (field.value, field.status) == ("98765432", "needs_review")


def test_correction_needs_review():
    field = extract("My phone number is 9876543210. Sorry, my number is 9876543211.").phone_number
    assert (field.value, field.status) == ("9876543211", "needs_review")


def test_digits_differing_from_transcription_are_flagged():
    assert extract("My phone number is 9876543210.", "ಫೋನ್ 9876543219").phone_number.status == "needs_review"


def test_indic_digits():
    assert filled("My pin code is ೫೭೫೦೦೧.")["pin_code"] == "575001"


def test_state_is_not_inferred_from_city():
    assert "state" not in filled("I live in Mysore.")


def test_road_named_after_a_city_is_not_the_city():
    assert extract("My address is 4 Mysore Road, Bengaluru.").city.value == "Bengaluru"
