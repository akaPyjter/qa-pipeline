# qa-pipeline

## Setup

    uv sync

## Generate test cases

    uv run step-2

Run it from the project root. Equivalent: `uv run python -m step_2_test_cases_creation.step_2_test_cases_creation`.
Do not run the file by its path (`python src/.../step_2_test_cases_creation.py`) - the package imports
would not resolve.

The script takes no arguments. The inputs are constants at the top of
`src/step_2_test_cases_creation/step_2_test_cases_creation.py` (default: `tune-data/step2`):

- `STORY_FILE` - the story / requirements, passed to the agent in the prompt,
- `STANDARDS_FILE` - the team's test standards (80% E2E / 20% API + integration),
- `CODE_DIR` - application code the agent may explore (read-only, limited to that directory).

The agent answers with structured output; the script saves it to
`output/<story-name>-test-cases.json` and prints it. The format is an array of objects:

    [
      {
        "test_type": "E2E | API | INTEGRATION",
        "description": "what the test verifies",
        "steps": ["step 1", "step 2"],
        "expected_results": ["assertion 1", "assertion 2"]
      }
    ]

`E2E` = full flow through UI and real backend, `API` = backend integration against the real API,
`INTEGRATION` = UI against a mocked backend.

## Project layout

    src/step_2_test_cases_creation/
        step_2_test_cases_creation.py   agent, prompts, main()
        case_schema.py                  structured output schema (QATestCase)
        code_tools.py                   read-only code exploration tools for the agent
        input_discovery.py              input detection by directory convention (currently unused)
    tests/                              pytest tests
    tune-data/step2/                    story, test standards and application code
    output/                             generated test cases (JSON)

## Commands

    uv run pytest
    uv run ruff check .
    uv run ruff format .
