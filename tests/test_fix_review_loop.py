import json

import pytest

from step_2_test_cases_creation import step_2_main
from step_2_test_cases_creation.agent_testcases_fixer import run_fixer_agent
from step_2_test_cases_creation.fix_schema import FixedTestCases
from step_2_test_cases_creation.review_schema import TestCaseReview


def make_cases(label, count=2):
    return [
        {
            "test_type": "E2E",
            "description": f"{label}-{i}",
            "steps": ["1. open"],
            "expected_results": ["1. ok"],
        }
        for i in range(count)
    ]


def make_fix(label, count=2):
    return FixedTestCases(test_cases=make_cases(label, count), changes=[label])


def make_review(verdict):
    return TestCaseReview(verdict=verdict, summary=verdict, issues=[], missing_scenarios=[])


@pytest.fixture
def run_loop(tmp_path, monkeypatch):
    """Run the loop with scripted fixer/reviewer answers; returns its result and the calls made."""
    monkeypatch.setattr(step_2_main, "OUTPUT_DIR", tmp_path)

    def run(fixes, reviews):
        fixes, reviews, calls = iter(fixes), iter(reviews), []

        def fake_fix(llm, story, test_cases, review):
            calls.append(("fix", test_cases[0]["description"], review and review.summary))
            return next(fixes)

        def fake_review(llm, story, test_cases):
            calls.append(("review", test_cases[0]["description"]))
            return next(reviews)

        monkeypatch.setattr(step_2_main, "fix_test_cases", fake_fix)
        monkeypatch.setattr(step_2_main, "review_test_cases", fake_review)
        created = step_2_main.save_test_cases("test-cases", make_cases("created"))
        return *step_2_main.run_fix_review_loop(None, None, "story", created), calls

    return run


def test_fixer_runs_first_and_reviewer_checks_its_file(run_loop):
    path, review, changes, calls = run_loop(
        [make_fix("fix1"), make_fix("fix2")],
        [make_review("needs_changes"), make_review("approved")],
    )
    assert calls == [
        ("fix", "created-0", None),
        ("review", "fix1-0"),
        ("fix", "fix1-0", "needs_changes"),
        ("review", "fix2-0"),
    ]
    assert path.name.endswith("-test-cases-round2.json")
    assert json.loads(path.read_text(encoding="utf-8")) == make_cases("fix2")
    assert review.verdict == "approved"
    assert [c["round"] for c in changes] == [1, 2]


def test_stops_after_max_iterations(run_loop):
    path, review, _, calls = run_loop(
        [make_fix(f"fix{i}") for i in range(1, 5)], [make_review("needs_changes")] * 4
    )
    assert len(calls) == 6
    assert path.name.endswith("-round3.json")
    assert review.verdict == "needs_changes"


def test_failed_first_fix_still_gets_the_created_file_reviewed(run_loop):
    path, _, _, calls = run_loop(
        [None, make_fix("fix2")], [make_review("needs_changes"), make_review("approved")]
    )
    assert calls[1] == ("review", "created-0")
    assert calls[2] == ("fix", "created-0", "needs_changes")
    assert path.name.endswith("-round2.json")


def test_fix_that_drops_too_many_cases_is_rejected(run_loop):
    path, _, changes, calls = run_loop(
        [make_fix("fix1"), make_fix("fix2", count=1)], [make_review("needs_changes")]
    )
    assert path.name.endswith("-round1.json")
    assert len(changes) == 1
    assert calls[-1][0] == "fix"


def test_fixer_message_contains_review_only_when_there_is_one():
    class FakeAgent:
        def invoke(self, payload, config):
            self.message = payload["messages"][0].content
            return {}

    agent = FakeAgent()
    run_fixer_agent(agent, "s.md", "story", make_cases("a"), None)
    assert "<review>" not in agent.message
    run_fixer_agent(agent, "s.md", "story", make_cases("a"), make_review("needs_changes"))
    assert "<review>" in agent.message
