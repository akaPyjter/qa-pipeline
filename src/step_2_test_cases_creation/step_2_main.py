"""Step 2 entry point: creator, then fixer and reviewer in a loop until approved."""

import json
import sys
from pathlib import Path

from qa_common.llm import LLMConfigError, load_env, make_llm, require_env
from step_2_test_cases_creation.agent_testcases_creator import build_agent, run_agent
from step_2_test_cases_creation.agent_testcases_fixer import build_fixer_agent, run_fixer_agent
from step_2_test_cases_creation.agent_testcases_reviewer import (
    build_reviewer_agent,
    run_reviewer_agent,
)
from step_2_test_cases_creation.case_schema import QATestCaseList
from step_2_test_cases_creation.review_schema import TestCaseReview

PROJECT_ROOT = Path(__file__).resolve().parents[2]
INPUT_DIR = PROJECT_ROOT / "tune-data" / "step2"
STORY_FILE = INPUT_DIR / "add-remove-product-requirements.md"
STANDARDS_FILE = INPUT_DIR / "test-standards.md"
CODE_DIR = INPUT_DIR / "code_change"
OUTPUT_DIR = PROJECT_ROOT / "output"

MAX_ATTEMPTS = 3
MAX_ITERATIONS = 3  # fixer -> reviewer iterations
MODEL_VARIABLES = ("CREATOR_MODEL", "FIXER_MODEL", "REVIEWER_MODEL")
MIN_KEPT_RATIO = 0.7  # a fix that drops more test cases than this allows is rejected


def generate_test_cases(llm, story: str, standards: str) -> list[dict]:
    """Run the test-case agent (with retries); exits the program if it never succeeds."""
    agent = build_agent(llm, CODE_DIR, standards)
    for attempt in range(1, MAX_ATTEMPTS + 1):
        structured = run_agent(agent, STORY_FILE.name, story)
        if structured is not None:
            return [case.model_dump() for case in structured.test_cases]
        print(f"Attempt {attempt}/{MAX_ATTEMPTS}: the agent did not return a structured list.")
    sys.exit(f"Giving up after {MAX_ATTEMPTS} attempts.")


def review_test_cases(llm, story: str, test_cases: list[dict]) -> TestCaseReview:
    """Run the reviewer agent (with retries); exits the program if it never succeeds."""
    reviewer = build_reviewer_agent(llm, INPUT_DIR)
    for attempt in range(1, MAX_ATTEMPTS + 1):
        review = run_reviewer_agent(reviewer, STORY_FILE.name, story, test_cases)
        if review is not None:
            return review
        print(f"Review attempt {attempt}/{MAX_ATTEMPTS}: no structured review returned.")
    sys.exit(f"The reviewer did not return a structured review after {MAX_ATTEMPTS} attempts.")


def fix_test_cases(llm, story: str, test_cases: list[dict], review):
    """Run the fixer agent (with retries); returns FixedTestCases or None if it never succeeds.

    ``review`` is None in the first iteration, before anything has been reviewed.
    """
    fixer = build_fixer_agent(llm, INPUT_DIR)
    for attempt in range(1, MAX_ATTEMPTS + 1):
        fixed = run_fixer_agent(fixer, STORY_FILE.name, story, test_cases, review)
        if fixed is not None:
            return fixed
        print(f"Fix attempt {attempt}/{MAX_ATTEMPTS}: the fixer did not return a structured list.")
    return None


def save_json(name: str, text: str) -> Path:
    target = OUTPUT_DIR / f"{STORY_FILE.stem}-{name}.json"
    target.write_text(text, encoding="utf-8")
    return target


def save_test_cases(name: str, test_cases: list[dict]) -> Path:
    return save_json(name, json.dumps(test_cases, indent=2, ensure_ascii=False))


def load_test_cases(path: Path) -> list[dict]:
    """Read a test-case file, validating it against the creator's schema."""
    cases = QATestCaseList(test_cases=json.loads(path.read_text(encoding="utf-8")))
    return [case.model_dump() for case in cases.test_cases]


def run_fix_review_loop(
    fixer_llm, reviewer_llm, story: str, cases_file: Path
) -> tuple[Path, TestCaseReview, list[dict]]:
    """Up to MAX_ITERATIONS times: the fixer writes a new test-case file, the reviewer checks it.

    The first fix has no review yet; each later one gets the review of the previous file.
    Returns (latest test-case file, its review, changelog).
    """
    review: TestCaseReview | None = None
    changes: list[dict] = []
    for iteration in range(1, MAX_ITERATIONS + 1):
        print(f"\nIteration {iteration}/{MAX_ITERATIONS}")
        test_cases = load_test_cases(cases_file)
        fixed = fix_test_cases(fixer_llm, story, test_cases, review)

        problem = None
        if fixed is None:
            problem = "the fixer failed"
        elif len(fixed.test_cases) < len(test_cases) * MIN_KEPT_RATIO:
            problem = (
                f"the fixer dropped too many test cases "
                f"({len(test_cases)} -> {len(fixed.test_cases)})"
            )

        if fixed is not None and problem is None:
            new_cases = [case.model_dump() for case in fixed.test_cases]
            cases_file = save_test_cases(f"test-cases-round{iteration}", new_cases)
            changes.append({"round": iteration, "changes": fixed.changes})
            print(
                f"Fixer: saved {len(new_cases)} test cases "
                f"({len(fixed.changes)} changes) to {cases_file}"
            )
        else:
            print(f"Fixer: {problem}; keeping {cases_file.name}")
            if review is not None:  # this file has already been reviewed
                break

        review = review_test_cases(reviewer_llm, story, load_test_cases(cases_file))
        save_json(f"review-round{iteration}", review.model_dump_json(indent=2))
        print(f"Reviewer: {cases_file.name}: {review.verdict} ({len(review.issues)} issues)")
        if review.verdict == "approved":
            break
    if review is None:
        raise ValueError("MAX_ITERATIONS must be at least 1")
    return cases_file, review, changes


def make_llms() -> tuple:
    """The creator, fixer and reviewer models; exits the program if they are not configured."""
    try:
        provider = load_env()
        models = [require_env(name) for name in MODEL_VARIABLES]
        llms = tuple(make_llm(model) for model in models)
    except LLMConfigError as exc:
        sys.exit(f"LLM configuration error: {exc}")
    print("Provider: {}; creator: {}, fixer: {}, reviewer: {}".format(provider, *models))
    return llms


def main() -> None:
    creator_llm, fixer_llm, reviewer_llm = make_llms()
    story = STORY_FILE.read_text(encoding="utf-8")
    standards = STANDARDS_FILE.read_text(encoding="utf-8")
    OUTPUT_DIR.mkdir(exist_ok=True)

    test_cases = generate_test_cases(creator_llm, story, standards)
    created_file = save_test_cases("test-cases", test_cases)
    print(f"\nCreator: saved {len(test_cases)} test cases to {created_file}")

    latest_file, review, changes = run_fix_review_loop(fixer_llm, reviewer_llm, story, created_file)

    test_cases = load_test_cases(latest_file)
    final = save_test_cases("test-cases-final", test_cases)
    save_json("changes", json.dumps(changes, indent=2, ensure_ascii=False))
    if review.verdict == "approved":
        print(f"\nApproved. Final {len(test_cases)} test cases saved to {final}")
    else:
        print(
            f"\nNOT approved after {len(changes)} fix round(s) ({len(review.issues)} open issues). "
            f"Latest {len(test_cases)} test cases saved to {final}"
        )


if __name__ == "__main__":
    main()
