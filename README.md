# qa-pipeline

## Setup

    uv sync

## Generate test cases

    uv run step-2

Run it from the project root. Equivalent: `uv run python -m step_2_test_cases_creation.step_2_main`.
Do not run the file by its path (`python src/.../step_2_main.py`) - the package imports
would not resolve.

The script takes no arguments. The inputs are constants at the top of
`src/step_2_test_cases_creation/step_2_main.py` (default: `tune-data/step2`):

- `STORY_FILE` - the story / requirements, passed to the agent in the prompt,
- `STANDARDS_FILE` - the team's test standards (80% E2E / 20% API + integration),
- `CODE_DIR` - application code the agent may explore (read-only, limited to that directory).

Flow:

1. The creator writes the test cases to `test-cases.json`.
2. Up to 3 iterations, stopping as soon as the reviewer approves:
   - the fixer corrects the latest test cases and writes a new file, `test-cases-round<N>.json`
     (in the first iteration there is no review yet, so it checks them against the story and
     standards itself; later it follows the previous review),
   - the reviewer checks that file and writes `review-round<N>.json`.
3. The latest version is saved as `test-cases-final.json`, the fixer's changelog as `changes.json`.

All files go to `output/`, prefixed with `<story-name>-`. Every test-case file has the same
format, an array of objects:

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
        step_2_main.py                  entry point: creator, then fixer/reviewer loop (max 3 iterations), saves output
        agent_testcases_creator.py   test-case agent: prompts, tools, run_agent()
        agent_testcases_reviewer.py  reviewer agent (Markdown files only)
        agent_testcases_fixer.py     fixer agent: corrects test cases, per review if any (Markdown only)
        fix_schema.py                   structured output schema of the fixer
        review_schema.py                structured output schema of the review
        docs_tools.py                   read-only Markdown tools for the fixer and reviewer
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
