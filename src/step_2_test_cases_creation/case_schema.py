"""Schema of the agent's final answer: a list of test cases."""

import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator

TestType = Literal["E2E", "API", "INTEGRATION"]

_NUMBER_PREFIX = re.compile(r"^\s*\d+\s*[.)]\s*")


class QATestCase(BaseModel):
    test_type: TestType = Field(
        description=(
            "Test layer. 'E2E' = full flow through the UI and the real backend; "
            "'API' = backend integration test against the real API (no UI, no mocks); "
            "'INTEGRATION' = UI integration test against a mocked backend."
        )
    )
    description: str = Field(description="One sentence: what this test case verifies.")
    steps: list[str] = Field(
        description=(
            "Ordered testcase steps, each prefixed with its number, "
            "e.g. '1. Open the products page'"
        )
    )
    expected_results: list[str] = Field(
        description=(
            "Ordered assertions, each prefixed with its number, e.g. '1. Response status is 200'"
        )
    )

    @field_validator("steps", "expected_results")
    @classmethod
    def _number_items(cls, items: list[str]) -> list[str]:
        """Always number the items 1., 2., ... whatever numbering (if any) the model used."""
        return [f"{i}. {_NUMBER_PREFIX.sub('', item).strip()}" for i, item in enumerate(items, 1)]


class QATestCaseList(BaseModel):
    test_cases: list[QATestCase] = Field(description="All test cases for the story.")
