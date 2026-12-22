# Step 2: test case creation

`step_2_main.py` orchestrates (inputs, retries, loop, saving). Each `agent_testcases_*.py` holds
one agent: its prompt, a `build_*` function and a `run_*` function for a single run.

| Agent    | Can read                                    | Answer schema                       |
|----------|---------------------------------------------|-------------------------------------|
| creator  | any text file in `CODE_DIR`; standards are in its prompt | `QATestCaseList` (`case_schema.py`) |
| fixer    | only `.md` files under `INPUT_DIR`          | `FixedTestCases` (`fix_schema.py`)  |
| reviewer | only `.md` files under `INPUT_DIR`          | `TestCaseReview` (`review_schema.py`) |

## Behaviour to preserve

- `run_*` returns `None` when the agent gives no valid structured answer or hits the recursion
  limit; `step_2_main.py` retries up to `MAX_ATTEMPTS`. Other exceptions propagate.
- The fixer runs before the reviewer. In the first iteration `review` is `None` and the fixer
  checks the test cases itself.
- A fix that keeps fewer than `MIN_KEPT_RATIO` of the test cases is rejected and the previous file
  stays. If that file has already been reviewed, the loop ends.
- The loop reads test cases back from the saved files, validated by `load_test_cases()`.
- Agent tools are read-only, resolve every path with `resolve_in_dir()`, and return `"Error: ..."`
  strings instead of raising, so that the model can recover.

## Easy to miss

- `Field(description=...)` texts in the schemas are sent to the model: editing them is a prompt
  change.
- `QATestCase` renumbers `steps` and `expected_results` itself; do not add numbering elsewhere.
- The split between test types is defined in `tune-data/step2/test-standards.md`; the prompts only
  refer to it, so do not repeat numbers there. `knowledge_base.md` (section on quality) also
  mentions the split: keep it consistent.
- Any `.md` file added under `tune-data/step2/` becomes visible to the fixer and reviewer, so do
  not put notes or a `CLAUDE.md` there.
- A run does not clean `output/`: `*-round<N>.json` files from an earlier, longer run stay there.
- `input_discovery.py` is unused (only its tests call it). The `--story`, `--standards` and
  `--code-dir` flags in its error messages do not exist; inputs are constants in `step_2_main.py`.
