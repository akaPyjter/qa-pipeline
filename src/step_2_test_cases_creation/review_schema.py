"""Schema of the reviewer agent's final answer."""

from typing import Literal

from pydantic import BaseModel, Field

Severity = Literal["critical", "major", "minor"]
Category = Literal[
    "standards_violation",
    "requirement_mismatch",
    "missing_coverage",
    "unclear_or_untestable",
    "duplicate",
    "wrong_test_type",
]


class ReviewIssue(BaseModel):
    test_case_index: int | None = Field(
        description="1-based index of the test case the issue refers to; null for a general issue."
    )
    severity: Severity
    category: Category
    comment: str = Field(description="What is wrong, citing the story or standards rule.")
    suggestion: str = Field(description="Concrete fix.")


class TestCaseReview(BaseModel):
    __test__ = False  # not a pytest class

    verdict: Literal["approved", "needs_changes"] = Field(
        description="'approved' only if there are no critical or major issues."
    )
    summary: str = Field(description="2-4 sentences: overall quality of the test case set.")
    issues: list[ReviewIssue] = Field(description="All problems found; empty if none.")
    missing_scenarios: list[str] = Field(
        description="Scenarios required by the story/standards that no test case covers."
    )
