"""Schema of the fixer agent's final answer: the corrected list of test cases plus a changelog."""

from pydantic import BaseModel, Field

from step_2_test_cases_creation.case_schema import QATestCase


class FixedTestCases(BaseModel):
    test_cases: list[QATestCase] = Field(
        description="The COMPLETE corrected list of test cases (unchanged ones included)."
    )
    changes: list[str] = Field(
        description="Short changelog: one entry per change, e.g. 'TC 3: added missing 403 check'."
    )
