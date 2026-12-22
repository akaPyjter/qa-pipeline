# CLAUDE.md

QA pipeline built from LangChain agents. Only step 2 exists so far: it turns a user story into
reviewed test cases (creator, then a fixer/reviewer loop). `README.md` describes setup, the flow,
the output format and the file layout; keep it up to date when any of these change.

- `src/qa_common/` - code shared by all steps (LLM provider selection)
- `src/step_2_test_cases_creation/` - step 2; it has its own `CLAUDE.md`
- `tune-data/step2/` - sample inputs: story, test standards, knowledge base, application code
- `output/` - generated JSON, tracked in git

## Commands

    uv sync                                     # install
    uv run pytest                               # all tests: no network, API keys or .env files needed
    uv run pytest tests/test_llm.py -k provider # one file / matching tests
    uv run ruff check . && uv run ruff format . # lint and format (line length 100)
    uv run step-2                               # run the pipeline, from the project root

`uv run step-2` calls real models: it is slow, costs money with `LLM_PROVIDER=anthropic`, and
overwrites files in `output/`. Do not run it just to check a change; use the tests.

## LLM configuration

- `LLM_PROVIDER` picks `.env-<provider>`. Precedence: shell, then `.env-<provider>`, then `.env`.
- The `.env*` files hold secrets: do not print or commit them. Only the `.env*.example` files are
  tracked; when you add or rename a variable, update them and the README.
- Create models only with `make_llm()` and pass `response_format=make_response_format(llm, Schema)`
  to agents. Current Claude models reject `temperature` and forced tool calls, while Ollama models
  need the forced tool call; these two functions hide the difference.
- Report configuration problems as `LLMConfigError`; the entry point turns it into a clean exit.
- New provider: `_make_<provider>()` in `PROVIDERS` (`src/qa_common/llm.py`), plus its
  `.env-<provider>` and `.env-<provider>.example`.

## Conventions

- Python 3.13, managed with uv. Code, comments, prompts and docs are in English.
- No I/O, env reading or model construction at import time; the entry point does it.
- A new package under `src/` must be added to `[tool.hatch.build.targets.wheel]` in
  `pyproject.toml`, and its entry point to `[project.scripts]`.
