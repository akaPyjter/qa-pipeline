# qa-pipeline

## Setup

    uv sync

## LLM provider

`LLM_PROVIDER` in `.env` selects the provider: `ollama` or `anthropic`. The models and settings of
each provider are in its own file. These files are ignored by git; create them from the examples
(you only need the file of the provider you use) and fill in the keys:

    cp .env.example .env
    cp .env-ollama.example .env-ollama
    cp .env-anthropic.example .env-anthropic

`.env` - the switch and shared settings (LangSmith, Tavily):

    LLM_PROVIDER=ollama

`.env-ollama`:

    CREATOR_MODEL=qwen3.5:9b
    FIXER_MODEL=qwen3.5:9b
    REVIEWER_MODEL=gemma4:12b

`.env-anthropic`:

    ANTHROPIC_API_KEY=<your key>
    CREATOR_MODEL=claude-opus-5-6
    FIXER_MODEL=claude-opus-5-6
    REVIEWER_MODEL=claude-opus-5-6
    # low | medium | high | xhigh | max
    ANTHROPIC_EFFORT=medium

Variables set in the shell win over `.env-<provider>`, which wins over `.env`. To switch for one
PowerShell session: `$env:LLM_PROVIDER="anthropic"; uv run step-2`.

To add a provider, add a `_make_<provider>()` function to `PROVIDERS` in `src/qa_common/llm.py`
and create its `.env-<provider>` and `.env-<provider>.example` files.

## Generate test cases

    uv run step-2

Run it from the project root. Equivalent: `uv run python -m step_2_test_cases_creation.step_2_main`.
Do not run the file by its path (`python src/.../step_2_main.py`) - the package imports
would not resolve.

The script takes no arguments. The inputs are constants at the top of
`src/step_2_test_cases_creation/step_2_main.py` (default: `tune-data/step2`):

- `STORY_FILE` - the story / requirements, passed to the agent in the prompt,
- `STANDARDS_FILE` - the team's test standards (test types, split, required coverage),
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

    src/qa_common/llm.py                LLM provider selection: load_env(), make_llm(), make_response_format()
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
