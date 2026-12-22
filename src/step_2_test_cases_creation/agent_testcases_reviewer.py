"""Step 2c: a reviewer agent that checks the test cases written by the fixer.

The reviewer can only read Markdown files (story, test standards, knowledge base).
"""

import json
from pathlib import Path

from langchain.agents import create_agent
from langchain.agents.structured_output import StructuredOutputError
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.errors import GraphRecursionError

from qa_common.llm import make_response_format
from step_2_test_cases_creation.docs_tools import build_docs_tools
from step_2_test_cases_creation.review_schema import TestCaseReview

RECURSION_LIMIT = 50

REVIEWER_SYSTEM_PROMPT = (
    "You are a Lead QA engineer reviewing test cases written by a colleague. "
    "You get the user story and the list of test cases (numbered from 1). "
    "You have read-only access to Markdown documents via list_md_files, search_md_files and "
    "read_md_file. Before reviewing, read the team's test standards (e.g. test-standards.md) and, "
    "if relevant, the knowledge base. Do not guess what the standards say - read them.\n\n"
    "Check every test case for:\n"
    "- compliance with the test standards (structure, numbering, test_type choice, "
    "E2E vs API/INTEGRATION ratio);\n"
    "- consistency with the story: no invented behaviour, correct expected results;\n"
    "- clear, atomic, reproducible steps and verifiable assertions;\n"
    "- testing functionality, not code: each test case must verify observable behaviour from the "
    "story (what the user or API client sees and gets), not implementation details such as class, "
    "method or variable names, internal state, or how the code happens to be structured. Report "
    "a test case that only mirrors the implementation as a 'major' issue;\n"
    "- duplicates and test cases with the wrong test_type.\n"
    "Then check the set as a whole: are all acceptance criteria, edge cases, error handling and "
    "permissions covered? List anything missing in missing_scenarios.\n"
    "Be specific and fair: cite the test case number and the rule or requirement. Do not nitpick "
    "wording. Use verdict 'approved' only if there are no critical or major issues. "
    "Your final answer is the review in the requested structured format."
)


def build_reviewer_agent(llm, docs_dir: Path):
    return create_agent(
        llm,
        tools=build_docs_tools(docs_dir),
        system_prompt=SystemMessage(REVIEWER_SYSTEM_PROMPT),
        response_format=make_response_format(llm, TestCaseReview),
    )


def run_reviewer_agent(agent, story_name: str, story: str, test_cases: list[dict]):
    """One review run; returns a TestCaseReview or None if the run failed."""
    numbered = [{"index": i, **case} for i, case in enumerate(test_cases, 1)]
    message = (
        f"Review the test cases for the story from file {story_name}.\n\n"
        f"<story>\n{story}\n</story>\n\n"
        f"<test_cases>\n{json.dumps(numbered, indent=2, ensure_ascii=False)}\n</test_cases>"
    )
    try:
        result = agent.invoke(
            {"messages": [HumanMessage(content=message)]},
            config={"recursion_limit": RECURSION_LIMIT},
        )
    except (StructuredOutputError, GraphRecursionError) as exc:
        print(f"Reviewer run failed: {type(exc).__name__}: {exc}")
        return None
    return result.get("structured_response")
