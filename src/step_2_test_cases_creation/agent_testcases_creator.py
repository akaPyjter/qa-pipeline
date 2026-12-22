"""Step 2a: the agent that writes test cases from a story (prompts, tools, one agent run).

No I/O or model construction at import time; the orchestration lives in step_2_main.py.
"""

from pathlib import Path

from langchain.agents import create_agent
from langchain.agents.structured_output import StructuredOutputError
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool
from langgraph.errors import GraphRecursionError

from qa_common.llm import make_response_format
from step_2_test_cases_creation.case_schema import QATestCaseList
from step_2_test_cases_creation.code_tools import list_files, read_file_limited, search_files

RECURSION_LIMIT = 100

SYSTEM_PROMPT = (
    "You are a Senior QA engineer. You are given a user story / requirements. "
    "Write a set of test cases covering the main flows, edge cases and error handling. "
    "Your final answer is the complete list of test cases in the requested structured format."
)

STANDARDS_PROMPT = (
    " Your test cases must follow the team's test standards given below. Set test_type of every "
    "test case to 'E2E' (full flow through UI and real backend), 'API' (backend integration "
    "against the real API) or 'INTEGRATION' (UI against a mocked backend). "
    "Roughly 80% of the test cases should be E2E tests of the key business scenarios and about "
    "20% API/INTEGRATION tests of edge cases, errors and permissions. Every important test case "
    "must be covered by at least one E2E test."
)

IMPLEMENTATION_CODE_PROMPT = (
    " You also have read-only access to the source code of the application under test via "
    "list_code_files, search_code and read_code_file. Before writing test cases, explore the code "
    "related to the story (list files, search for relevant endpoints/functions, read them). "
    "Refer in the test cases to real endpoints, fields, validations and error codes found in the "
    "code. If the code is missing something the story requires, or contradicts the story, "
    "add a test case that exposes the gap."
)


def build_code_tools(code_dir: Path) -> list:
    """Read-only tools limited to ``code_dir``."""

    @tool
    def list_code_files(subdir: str = ".") -> str:
        """List source files of the application under test (relative paths).
        Optionally pass a subdirectory, relative to the code root."""
        return list_files(code_dir, subdir)

    @tool
    def read_code_file(path: str) -> str:
        """Read a source file of the application under test. The path is relative to the code
        root, as returned by list_code_files or search_code. Very long files are truncated."""
        return read_file_limited(code_dir, path)

    @tool
    def search_code(pattern: str) -> str:
        """Search the application's source code (case-insensitive regex or plain text).
        Returns matching lines as 'path:line: text'."""
        return search_files(code_dir, pattern)

    return [list_code_files, read_code_file, search_code]


def build_agent(llm, code_dir: Path | None, standards: str | None = None):
    tools = []
    system_prompt = SYSTEM_PROMPT
    if code_dir is not None:
        tools += build_code_tools(code_dir)
        system_prompt += IMPLEMENTATION_CODE_PROMPT
    if standards is not None:
        system_prompt += f"{STANDARDS_PROMPT}\n\n<test_standards>\n{standards}\n</test_standards>"
    return create_agent(
        llm,
        tools=tools,
        system_prompt=SystemMessage(system_prompt),
        response_format=make_response_format(llm, QATestCaseList),
    )


def run_agent(agent, story_name: str, story: str):
    """One agent run; returns the structured response or None if the run failed."""
    try:
        result = agent.invoke(
            {
                "messages": [
                    HumanMessage(
                        content=(
                            f"Create test cases for the following story "
                            f"(from file {story_name}):\n\n{story}"
                        )
                    )
                ]
            },
            config={"recursion_limit": RECURSION_LIMIT},
        )
    except (StructuredOutputError, GraphRecursionError) as exc:
        print(f"Agent run failed: {type(exc).__name__}: {exc}")
        return None
    return result.get("structured_response")
