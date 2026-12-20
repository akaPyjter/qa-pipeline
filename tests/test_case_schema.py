import pytest
from pydantic import ValidationError

from step_2_test_cases_creation.case_schema import QATestCase, QATestCaseList

VALID = {
    "test_type": "E2E",
    "description": "User adds a product",
    "steps": ["Open the form", "Click 'Add product'"],
    "expected_results": ["Product appears in the list"],
}


def test_valid_case_roundtrips_to_expected_keys():
    case = QATestCase(**VALID)
    assert set(case.model_dump()) == {"test_type", "description", "steps", "expected_results"}


@pytest.mark.parametrize("test_type", ["E2E", "API", "INTEGRATION"])
def test_allowed_types(test_type):
    assert QATestCase(**{**VALID, "test_type": test_type}).test_type == test_type


def test_unknown_type_rejected():
    with pytest.raises(ValidationError):
        QATestCase(**{**VALID, "test_type": "UNIT"})


def test_missing_field_rejected():
    data = {k: v for k, v in VALID.items() if k != "steps"}
    with pytest.raises(ValidationError):
        QATestCase(**data)


def test_list_wrapper():
    assert len(QATestCaseList(test_cases=[VALID, VALID]).test_cases) == 2


def test_items_are_numbered_from_one():
    case = QATestCase(**VALID)
    assert case.steps == ["1. Open the form", "2. Click 'Add product'"]
    assert case.expected_results == ["1. Product appears in the list"]


def test_existing_numbering_is_normalised_not_doubled():
    case = QATestCase(
        **{**VALID, "steps": ["1. Open the form", "3) Click", "  2 .  Confirm"]},
    )
    assert case.steps == ["1. Open the form", "2. Click", "3. Confirm"]


def test_non_string_step_rejected():
    with pytest.raises(ValidationError):
        QATestCase(**{**VALID, "steps": [{"number": 1, "action": "x"}]})
