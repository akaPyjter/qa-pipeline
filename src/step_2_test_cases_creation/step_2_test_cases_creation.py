import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.agents.structured_output import StructuredOutputError, ToolStrategy
from langchain_core.tools import tool
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langgraph.errors import GraphRecursionError

from step_2_test_cases_creation.case_schema import QATestCaseList
from step_2_test_cases_creation.code_tools import list_files, read_file_limited, search_files

load_dotenv()
embeddings = OllamaEmbeddings(model=os.environ["EMBEDDING_MODEL"])
llm = ChatOllama(
    model=os.environ["OLLAMA_MODEL"], temperature=0, num_predict=-1, num_ctx=32768, reasoning=True
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
INPUT_DIR = PROJECT_ROOT / "tune-data" / "step2"
STORY_FILE = INPUT_DIR / "add-remove-product-requirements.md"
STANDARDS_FILE = INPUT_DIR / "test-standards.md"
CODE_DIR = INPUT_DIR / "code_change"

OUTPUT_DIR = PROJECT_ROOT / "output"
RECURSION_LIMIT = 100
MAX_ATTEMPTS = 3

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


def build_agent(code_dir: Path | None, standards: str | None = None):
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
        system_prompt=system_prompt,
        response_format=ToolStrategy(QATestCaseList),
    )


def run_agent(agent, story: str):
    """One agent run; returns the structured response or None if the run failed."""
    try:
        result = agent.invoke(
            {
                "messages": [
                    {
                        "role": "user",
                        "content": (
                            f"Create test cases for the following story "
                            f"(from file {STORY_FILE.name}):\n\n{story}"
                        ),
                    }
                ]
            },
            config={"recursion_limit": RECURSION_LIMIT},
        )
    except (StructuredOutputError, GraphRecursionError) as exc:
        print(f"Agent run failed: {type(exc).__name__}: {exc}")
        return None
    return result.get("structured_response")


def main() -> None:
    for test in range(1, 30):
        story = STORY_FILE.read_text(encoding="utf-8")
        standards = STANDARDS_FILE.read_text(encoding="utf-8")
        agent = build_agent(CODE_DIR, standards)

        structured = None
        for attempt in range(1, MAX_ATTEMPTS + 1):
            structured = run_agent(agent, story)
            if structured is not None:
                break
            print("The agent did not return a structured list of test cases.")
            print(f"Attempt {attempt + 1}/{MAX_ATTEMPTS}...")
        if structured is None:
            sys.exit(f"Giving up after {MAX_ATTEMPTS} attempts.")

        test_cases = [case.model_dump() for case in structured.test_cases]
        OUTPUT_DIR.mkdir(exist_ok=True)
        target = OUTPUT_DIR / f"{STORY_FILE.stem}-test-cases-{test}.json"
        text = json.dumps(test_cases, indent=2, ensure_ascii=False)
        target.write_text(text, encoding="utf-8")
        print(f"\nSaved {len(test_cases)} test cases to {target}")


if __name__ == "__main__":
    main()
