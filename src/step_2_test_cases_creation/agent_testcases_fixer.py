"""Step 2b: a fixer agent that corrects the test cases, using the reviewer's findings if any.

Like the reviewer, it can only read Markdown files (story, test standards, knowledge base).
"""

import json
from pathlib import Path

from langchain.agents import create_agent
from langchain.agents.structured_output import StructuredOutputError
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.errors import GraphRecursionError

from qa_common.llm import make_response_format
from step_2_test_cases_creation.docs_tools import build_docs_tools
from step_2_test_cases_creation.fix_schema import FixedTestCases
from step_2_test_cases_creation.review_schema import TestCaseReview

RECURSION_LIMIT = 50

FIXER_SYSTEM_PROMPT = (
    "You are a Senior QA engineer fixing test cases. You get the user story, the current test "
    "cases (numbered from 1) and, except in the first iteration, the reviewer's findings "
    "(issues and missing_scenarios). You have read-only access to Markdown documents via "
    "list_md_files, search_md_files and read_md_file. Before fixing, read the team's test "
    "standards (e.g. test-standards.md) - do not guess what they say.\n\n"
    "If there is no review yet, check the test cases yourself against the story and the "
    "standards (wrong test_type, duplicates, unclear steps, invented behaviour, checks of "
    "implementation details, missing scenarios) and fix the problems you find.\n\n"
    "Rules:\n"
    "- Resolve every 'critical' and 'major' issue. Resolve 'minor' issues when it is cheap.\n"
    "- Add test cases that cover every item in missing_scenarios.\n"
    "- Do not remove or rewrite test cases that have no issues; do not invent behaviour that is "
    "not in the story.\n"
    "- Keep the structured format and follow the test standards (test_type, the split between "
    "test types, the coverage rules).\n"
    "- Your answer must contain the COMPLETE corrected list of test cases (unchanged ones "
    "included), not only the changed ones, and a short changelog in 'changes'.\n"
    "Your final answer is in the requested structured format."
)


def build_fixer_agent(llm, docs_dir: Path):
    return create_agent(
        llm,
        tools=build_docs_tools(docs_dir),
        system_prompt=SystemMessage(FIXER_SYSTEM_PROMPT),
        response_format=make_response_format(llm, FixedTestCases),
    )


def run_fixer_agent(
    agent, story_name: str, story: str, test_cases: list[dict], review: TestCaseReview | None
):
    """One fix run (``review`` is None before the first review); returns FixedTestCases or None."""
    numbered = [{"index": i, **case} for i, case in enumerate(test_cases, 1)]
    if review is None:
        task, review_part = "There is no review yet: check them yourself.", ""
    else:
        task = "Fix them according to the review."
        review_part = f"\n\n<review>\n{review.model_dump_json(indent=2)}\n</review>"
    message = (
        f"Fix the test cases for the story from file {story_name}. {task}\n\n"
        f"<story>\n{story}\n</story>\n\n"
        f"<test_cases>\n{json.dumps(numbered, indent=2, ensure_ascii=False)}\n</test_cases>"
        f"{review_part}"
    )
    try:
        result = agent.invoke(
            {"messages": [HumanMessage(content=message)]},
            config={"recursion_limit": RECURSION_LIMIT},
        )
    except (StructuredOutputError, GraphRecursionError) as exc:
        print(f"Fixer run failed: {type(exc).__name__}: {exc}")
        return None
    return result.get("structured_response")
